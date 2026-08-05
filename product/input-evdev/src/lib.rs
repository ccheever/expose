//! Linux evdev multitouch decoding for Expose's logical input boundary.
//!
//! [`EvdevDecoder`] is a pure state machine. [`ByteStreamDecoder`] adds only
//! fixed-size byte framing, while [`EvdevReader`] and [`EvdevDevice`] contain
//! all file and syscall interaction.

use expose_input::{PointerEvent, PointerPhase};
use std::fmt;
use std::fs::{self, File};
use std::io::{self, Read};
use std::path::{Path, PathBuf};
use std::time::Duration;

#[cfg(any(target_os = "linux", test))]
use std::time::Instant;

#[cfg(target_os = "linux")]
use std::os::fd::AsRawFd;
#[cfg(target_os = "linux")]
use std::os::raw::{c_int, c_ulong};

pub const INPUT_EVENT_64_SIZE: usize = 24;
pub const MAX_SLOTS: usize = 32;

pub const EV_SYN: u16 = 0x00;
pub const EV_KEY: u16 = 0x01;
pub const EV_ABS: u16 = 0x03;

pub const SYN_REPORT: u16 = 0;
pub const SYN_MT_REPORT: u16 = 2;
pub const SYN_DROPPED: u16 = 3;

pub const BTN_TOUCH: u16 = 0x014a;

pub const ABS_X: u16 = 0x00;
pub const ABS_Y: u16 = 0x01;
pub const ABS_MT_SLOT: u16 = 0x2f;
pub const ABS_MT_POSITION_X: u16 = 0x35;
pub const ABS_MT_POSITION_Y: u16 = 0x36;
pub const ABS_MT_TRACKING_ID: u16 = 0x39;
const ABS_MT_LAST: u16 = 0x3d;

/// Default attended wait for a usable touch. One minute is long enough for an
/// operator to tap after the first frame appears, while still turning the
/// panel-notifier/quiet-IRQ risk into a bounded negative result.
///
/// @ref LLP 0157#1-tappable-counter-with-haptic-feedback — a bound touch node
/// with a silent IRQ is a named rung-1 risk, not an indefinite wait state.
pub const DEFAULT_TOUCH_WAIT_SECONDS: u64 = 60;
pub const MAX_TOUCH_WAIT_SECONDS: u64 = 3_600;

/// A `/dev/input/eventN` selected by an exact sysfs device-name match.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct DiscoveredEvdev {
    pub device_name: String,
    pub event_name: String,
    pub path: PathBuf,
}

/// Resolve an unstable evdev node number through the kernel's stable input
/// device name. Only numeric `eventN` entries participate, matches are exact,
/// and zero or multiple matches fail closed with the observed inventory.
///
/// This is deliberately separate from the decoder: resolving the device does
/// not change event framing, coordinate transforms, or timeout accounting.
///
/// @ref LLP 0157#1-tappable-counter-with-haptic-feedback — the attended rung
/// must bind the real FocalTech input device without asking the owner to guess
/// a probe-order-dependent `/dev/input/eventN`.
pub fn discover_evdev_by_name(
    sysfs_input_root: &Path,
    dev_input_root: &Path,
    expected_name: &str,
) -> io::Result<DiscoveredEvdev> {
    if expected_name.is_empty() || expected_name.contains(['\n', '\r']) {
        return Err(io::Error::new(
            io::ErrorKind::InvalidInput,
            "evdev device name must be a nonempty single line",
        ));
    }

    let entries = fs::read_dir(sysfs_input_root).map_err(|error| {
        io::Error::new(
            error.kind(),
            format!(
                "cannot enumerate input devices under {}: {error}",
                sysfs_input_root.display()
            ),
        )
    })?;
    let mut events = Vec::new();
    for entry in entries {
        let entry = entry?;
        let event_name = entry.file_name();
        let Some(event_name) = event_name.to_str() else {
            continue;
        };
        let Some(index_text) = event_name.strip_prefix("event") else {
            continue;
        };
        if index_text.is_empty() || !index_text.bytes().all(|byte| byte.is_ascii_digit()) {
            continue;
        }
        let Ok(index) = index_text.parse::<u32>() else {
            continue;
        };
        events.push((index, event_name.to_owned()));
    }
    events.sort_by_key(|(index, _)| *index);

    let mut observed = Vec::with_capacity(events.len());
    let mut matches = Vec::new();
    for (_, event_name) in events {
        let name_path = sysfs_input_root.join(&event_name).join("device/name");
        let raw_name = fs::read_to_string(&name_path).map_err(|error| {
            io::Error::new(
                error.kind(),
                format!(
                    "cannot read input device name {}: {error}",
                    name_path.display()
                ),
            )
        })?;
        let device_name = raw_name.trim_end_matches(['\n', '\r']).to_owned();
        observed.push(format!("{event_name}={device_name}"));
        if device_name == expected_name {
            matches.push(DiscoveredEvdev {
                device_name,
                path: dev_input_root.join(&event_name),
                event_name,
            });
        }
    }

    match matches.len() {
        1 => Ok(matches.remove(0)),
        0 => Err(io::Error::new(
            io::ErrorKind::NotFound,
            format!(
                "no evdev device has exact name {expected_name:?}; observed [{}]",
                observed.join(", ")
            ),
        )),
        count => Err(io::Error::new(
            io::ErrorKind::InvalidData,
            format!(
                "{count} evdev devices have exact name {expected_name:?}; matches [{}]; observed [{}]",
                matches
                    .iter()
                    .map(|device| device.event_name.as_str())
                    .collect::<Vec<_>>()
                    .join(", "),
                observed.join(", ")
            ),
        )),
    }
}

#[cfg(target_os = "linux")]
#[repr(C)]
#[derive(Default)]
struct InputAbsInfo {
    value: i32,
    minimum: i32,
    maximum: i32,
    fuzz: i32,
    flat: i32,
    resolution: i32,
}

#[cfg(target_os = "linux")]
unsafe extern "C" {
    fn ioctl(fd: c_int, request: c_ulong, ...) -> c_int;
    fn poll(fds: *mut PollFd, nfds: c_ulong, timeout: c_int) -> c_int;
}

#[cfg(target_os = "linux")]
#[repr(C)]
struct PollFd {
    fd: c_int,
    events: i16,
    revents: i16,
}

#[cfg(target_os = "linux")]
const POLLIN: i16 = 0x0001;
#[cfg(target_os = "linux")]
const POLLERR: i16 = 0x0008;
#[cfg(target_os = "linux")]
const POLLHUP: i16 = 0x0010;
#[cfg(target_os = "linux")]
const POLLNVAL: i16 = 0x0020;

fn retry_interrupted<T>(mut operation: impl FnMut() -> io::Result<T>) -> io::Result<T> {
    loop {
        match operation() {
            Err(error) if error.kind() == io::ErrorKind::Interrupted => continue,
            result => return result,
        }
    }
}

#[cfg(target_os = "linux")]
fn retry_interrupted_until<T>(
    deadline: Instant,
    operation: impl FnMut(Duration) -> io::Result<T>,
) -> io::Result<T> {
    retry_interrupted_until_with_clock(deadline, Instant::now, operation)
}

#[cfg(any(target_os = "linux", test))]
fn retry_interrupted_until_with_clock<T>(
    deadline: Instant,
    mut now: impl FnMut() -> Instant,
    mut operation: impl FnMut(Duration) -> io::Result<T>,
) -> io::Result<T> {
    loop {
        let Some(remaining) = deadline
            .checked_duration_since(now())
            .filter(|remaining| !remaining.is_zero())
        else {
            return Err(touch_deadline_elapsed());
        };
        match operation(remaining) {
            Err(error) if error.kind() == io::ErrorKind::Interrupted => continue,
            result => return result,
        }
    }
}

#[cfg(any(target_os = "linux", test))]
fn touch_deadline_elapsed() -> io::Error {
    io::Error::new(io::ErrorKind::TimedOut, "evdev touch deadline elapsed")
}

#[cfg(target_os = "linux")]
const IOC_READ: c_ulong = 2;
#[cfg(target_os = "linux")]
const IOC_DIR_SHIFT: c_ulong = 30;
#[cfg(target_os = "linux")]
const IOC_SIZE_SHIFT: c_ulong = 16;
#[cfg(target_os = "linux")]
const IOC_TYPE_SHIFT: c_ulong = 8;
#[cfg(target_os = "linux")]
const EVDEV_IOCTL_TYPE: c_ulong = b'E' as c_ulong;

#[cfg(target_os = "linux")]
fn read_ioctl_once(file: &File, number: u16, size: usize, destination: *mut u8) -> io::Result<()> {
    let request = (IOC_READ << IOC_DIR_SHIFT)
        | ((size as c_ulong) << IOC_SIZE_SHIFT)
        | (EVDEV_IOCTL_TYPE << IOC_TYPE_SHIFT)
        | c_ulong::from(number);
    // SAFETY: callers supply a writable object whose exact byte size is
    // embedded in the evdev read request. The file remains borrowed for the
    // duration of the call.
    let result = unsafe { ioctl(file.as_raw_fd(), request, destination) };
    if result < 0 {
        Err(io::Error::last_os_error())
    } else {
        Ok(())
    }
}

#[cfg(target_os = "linux")]
fn read_ioctl(
    file: &File,
    number: u16,
    size: usize,
    destination: *mut u8,
    deadline: Option<Instant>,
) -> io::Result<()> {
    let operation = || read_ioctl_once(file, number, size, destination);
    // Every request routed here is an idempotent evdev read query. Retrying
    // after EINTR cannot repeat a device mutation; deadline-bound resync
    // queries still use the attended wait's original absolute deadline.
    match deadline {
        Some(deadline) => retry_interrupted_until(deadline, |_| operation()),
        None => retry_interrupted(operation),
    }
}

#[cfg(target_os = "linux")]
fn query_abs_info(file: &File, code: u16, deadline: Option<Instant>) -> io::Result<InputAbsInfo> {
    let mut info = InputAbsInfo::default();
    read_ioctl(
        file,
        0x40_u16 + code,
        std::mem::size_of::<InputAbsInfo>(),
        (&mut info as *mut InputAbsInfo).cast(),
        deadline,
    )?;
    Ok(info)
}

#[cfg(target_os = "linux")]
fn query_mt_slot_values(
    file: &File,
    code: u16,
    slot_count: usize,
    deadline: Option<Instant>,
) -> io::Result<[i32; MAX_SLOTS]> {
    let mut request = [0_i32; MAX_SLOTS + 1];
    request[0] = i32::from(code);
    let byte_count = (slot_count + 1)
        .checked_mul(std::mem::size_of::<i32>())
        .ok_or_else(|| io::Error::new(io::ErrorKind::InvalidInput, "MT slot query overflow"))?;
    read_ioctl(
        file,
        0x0a,
        byte_count,
        request.as_mut_ptr().cast(),
        deadline,
    )?;

    let mut values = [0_i32; MAX_SLOTS];
    values[..slot_count].copy_from_slice(&request[1..=slot_count]);
    Ok(values)
}

/// The fields carried by the 64-bit Linux `input_event` ABI.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct InputEventRecord {
    pub seconds: i64,
    pub microseconds: i64,
    pub event_type: u16,
    pub code: u16,
    pub value: i32,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct RecordSizeError {
    pub expected: usize,
    pub actual: usize,
}

impl fmt::Display for RecordSizeError {
    fn fmt(&self, formatter: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(
            formatter,
            "Linux input_event record has {} bytes; expected {}",
            self.actual, self.expected
        )
    }
}

impl std::error::Error for RecordSizeError {}

/// Parse one little-endian record from the 64-bit Linux evdev wire format.
///
/// On 64-bit Linux, `struct input_event` is a `struct timeval` containing two
/// 64-bit fields, followed by `__u16 type`, `__u16 code`, and `__s32 value`:
/// 24 bytes total. The fields are copied explicitly after the length check so
/// an unaligned or partial byte slice is safe and no native-layout transmute is
/// involved. Expose's current phone target is little-endian; a big-endian or
/// 32-bit Linux target must select its own parser rather than silently reuse
/// this ABI.
pub fn parse_input_event_64_le(bytes: &[u8]) -> Result<InputEventRecord, RecordSizeError> {
    if bytes.len() != INPUT_EVENT_64_SIZE {
        return Err(RecordSizeError {
            expected: INPUT_EVENT_64_SIZE,
            actual: bytes.len(),
        });
    }

    let mut seconds = [0_u8; 8];
    seconds.copy_from_slice(&bytes[0..8]);
    let mut microseconds = [0_u8; 8];
    microseconds.copy_from_slice(&bytes[8..16]);
    let mut event_type = [0_u8; 2];
    event_type.copy_from_slice(&bytes[16..18]);
    let mut code = [0_u8; 2];
    code.copy_from_slice(&bytes[18..20]);
    let mut value = [0_u8; 4];
    value.copy_from_slice(&bytes[20..24]);

    Ok(InputEventRecord {
        seconds: i64::from_le_bytes(seconds),
        microseconds: i64::from_le_bytes(microseconds),
        event_type: u16::from_le_bytes(event_type),
        code: u16::from_le_bytes(code),
        value: i32::from_le_bytes(value),
    })
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct RawAxisRange {
    pub min: i32,
    pub max: i32,
}

impl RawAxisRange {
    pub fn new(min: i32, max: i32) -> Result<Self, TransformError> {
        if min >= max {
            return Err(TransformError::EmptyRawRange { min, max });
        }
        Ok(Self { min, max })
    }

    fn normalize(self, value: i32) -> f32 {
        let clamped = value.clamp(self.min, self.max);
        let numerator = i64::from(clamped) - i64::from(self.min);
        let denominator = i64::from(self.max) - i64::from(self.min);
        (numerator as f64 / denominator as f64) as f32
    }
}

#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub struct TransformOptions {
    pub swap_axes: bool,
    pub invert_x: bool,
    pub invert_y: bool,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum TouchConfigError {
    NonUnicode,
    InvalidBoolean,
    InvalidTimeout,
    TimeoutOutOfRange,
}

impl fmt::Display for TouchConfigError {
    fn fmt(&self, formatter: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::NonUnicode => write!(formatter, "must contain valid UTF-8"),
            Self::InvalidBoolean => {
                write!(formatter, "must be one of 1/true/yes/on or 0/false/no/off")
            }
            Self::InvalidTimeout => write!(formatter, "must be an integer number of seconds"),
            Self::TimeoutOutOfRange => write!(
                formatter,
                "must be between 1 and {MAX_TOUCH_WAIT_SECONDS} seconds"
            ),
        }
    }
}

impl std::error::Error for TouchConfigError {}

/// Parse an optional `EXPOSE_*` boolean. An absent value is false.
pub fn parse_boolean_flag(value: Option<&std::ffi::OsStr>) -> Result<bool, TouchConfigError> {
    let Some(value) = value else {
        return Ok(false);
    };
    match value.to_str().ok_or(TouchConfigError::NonUnicode)? {
        "1" | "true" | "yes" | "on" => Ok(true),
        "0" | "false" | "no" | "off" => Ok(false),
        _ => Err(TouchConfigError::InvalidBoolean),
    }
}

/// Parse the optional touch deadline in whole seconds.
pub fn parse_touch_wait_seconds(value: Option<&std::ffi::OsStr>) -> Result<u64, TouchConfigError> {
    let Some(value) = value else {
        return Ok(DEFAULT_TOUCH_WAIT_SECONDS);
    };
    let seconds = value
        .to_str()
        .ok_or(TouchConfigError::NonUnicode)?
        .parse::<u64>()
        .map_err(|_| TouchConfigError::InvalidTimeout)?;
    if !(1..=MAX_TOUCH_WAIT_SECONDS).contains(&seconds) {
        return Err(TouchConfigError::TimeoutOutOfRange);
    }
    Ok(seconds)
}

#[derive(Clone, Copy, Debug, PartialEq)]
pub struct CoordinateTransform {
    pub raw_x: RawAxisRange,
    pub raw_y: RawAxisRange,
    pub logical_width: f32,
    pub logical_height: f32,
    pub options: TransformOptions,
    pub viewport: Option<TargetViewport>,
}

/// The part of a larger physical target occupied by the logical scene.
///
/// Raw coordinates are first mapped across `device_width` × `device_height`,
/// then translated and scaled from this viewport into the transform's target
/// logical size. Coordinates outside the viewport deliberately remain outside
/// the logical scene so hit testing rejects them.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct TargetViewport {
    pub device_width: f32,
    pub device_height: f32,
    pub x: f32,
    pub y: f32,
    pub width: f32,
    pub height: f32,
}

impl TargetViewport {
    /// Describe a logical source centered without scaling in a larger target.
    pub fn centered(
        device_width: f32,
        device_height: f32,
        width: f32,
        height: f32,
    ) -> Result<Self, TransformError> {
        let viewport = Self {
            device_width,
            device_height,
            x: (device_width - width) / 2.0,
            y: (device_height - height) / 2.0,
            width,
            height,
        };
        validate_viewport(viewport)?;
        Ok(viewport)
    }
}

/// Complete platform-independent transform assembly for one evdev device.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct TouchTransformConfig {
    pub raw_x: RawAxisRange,
    pub raw_y: RawAxisRange,
    pub logical_width: f32,
    pub logical_height: f32,
    pub options: TransformOptions,
    pub viewport: Option<TargetViewport>,
}

impl TouchTransformConfig {
    pub fn build(self) -> Result<CoordinateTransform, TransformError> {
        let transform = CoordinateTransform::new(
            self.raw_x,
            self.raw_y,
            self.logical_width,
            self.logical_height,
            self.options,
        )?;
        match self.viewport {
            Some(viewport) => transform.with_viewport(viewport),
            None => Ok(transform),
        }
    }
}

#[derive(Clone, Copy, Debug, PartialEq)]
pub enum TransformError {
    EmptyRawRange { min: i32, max: i32 },
    InvalidLogicalSize { width: f32, height: f32 },
    InvalidTargetViewport,
}

impl fmt::Display for TransformError {
    fn fmt(&self, formatter: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::EmptyRawRange { min, max } => {
                write!(formatter, "raw axis range {min}..={max} is empty")
            }
            Self::InvalidLogicalSize { width, height } => write!(
                formatter,
                "logical touch target must be finite and positive, got {width}x{height}"
            ),
            Self::InvalidTargetViewport => write!(
                formatter,
                "touch viewport must be finite, positive, and contained in its device target"
            ),
        }
    }
}

impl std::error::Error for TransformError {}

fn validate_viewport(viewport: TargetViewport) -> Result<(), TransformError> {
    let values = [
        viewport.device_width,
        viewport.device_height,
        viewport.x,
        viewport.y,
        viewport.width,
        viewport.height,
    ];
    if values.iter().any(|value| !value.is_finite())
        || viewport.device_width <= 0.0
        || viewport.device_height <= 0.0
        || viewport.x < 0.0
        || viewport.y < 0.0
        || viewport.width <= 0.0
        || viewport.height <= 0.0
        || viewport.x + viewport.width > viewport.device_width
        || viewport.y + viewport.height > viewport.device_height
    {
        return Err(TransformError::InvalidTargetViewport);
    }
    Ok(())
}

impl CoordinateTransform {
    /// Build a device-independent raw-to-logical coordinate mapping.
    ///
    /// @ref LLP 0155#what-this-actually-changes — a new panel supplies a new
    /// transform instead of adding device-specific decoder behavior.
    pub fn new(
        raw_x: RawAxisRange,
        raw_y: RawAxisRange,
        logical_width: f32,
        logical_height: f32,
        options: TransformOptions,
    ) -> Result<Self, TransformError> {
        if !logical_width.is_finite()
            || !logical_height.is_finite()
            || logical_width <= 0.0
            || logical_height <= 0.0
        {
            return Err(TransformError::InvalidLogicalSize {
                width: logical_width,
                height: logical_height,
            });
        }
        Ok(Self {
            raw_x,
            raw_y,
            logical_width,
            logical_height,
            options,
            viewport: None,
        })
    }

    pub fn with_viewport(mut self, viewport: TargetViewport) -> Result<Self, TransformError> {
        validate_viewport(viewport)?;
        self.viewport = Some(viewport);
        Ok(self)
    }

    pub fn apply(self, raw_x: i32, raw_y: i32) -> (f32, f32) {
        let normalized_x = self.raw_x.normalize(raw_x);
        let normalized_y = self.raw_y.normalize(raw_y);
        let (mut logical_x, mut logical_y) = if self.options.swap_axes {
            (normalized_y, normalized_x)
        } else {
            (normalized_x, normalized_y)
        };
        if self.options.invert_x {
            logical_x = 1.0 - logical_x;
        }
        if self.options.invert_y {
            logical_y = 1.0 - logical_y;
        }
        if let Some(viewport) = self.viewport {
            logical_x = (logical_x * viewport.device_width - viewport.x) / viewport.width;
            logical_y = (logical_y * viewport.device_height - viewport.y) / viewport.height;
        }
        (
            logical_x * self.logical_width,
            logical_y * self.logical_height,
        )
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum MultitouchProtocol {
    Unknown,
    ProtocolA,
    ProtocolB,
}

#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub struct DecodeOutcome {
    pub emitted_events: u8,
    pub protocol_a_fallback: bool,
    pub resync_required: bool,
    pub malformed_events: u8,
}

#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
struct SlotState {
    tracking_id: Option<i32>,
    x: Option<i32>,
    y: Option<i32>,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
struct ReportedContact {
    slot: usize,
    tracking_id: i32,
    x: i32,
    y: i32,
}

#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
struct ProtocolAContact {
    tracking_id: Option<i32>,
    x: Option<i32>,
    y: Option<i32>,
}

impl ProtocolAContact {
    fn has_data(self) -> bool {
        self.tracking_id.is_some() || self.x.is_some() || self.y.is_some()
    }
}

#[derive(Debug)]
struct ProtocolAFrame {
    contacts: [ProtocolAContact; MAX_SLOTS],
    len: usize,
    current: ProtocolAContact,
    overflowed: bool,
}

impl Default for ProtocolAFrame {
    fn default() -> Self {
        Self {
            contacts: [ProtocolAContact::default(); MAX_SLOTS],
            len: 0,
            current: ProtocolAContact::default(),
            overflowed: false,
        }
    }
}

impl ProtocolAFrame {
    fn commit_current(&mut self) {
        if !self.current.has_data() {
            return;
        }
        if self.len < MAX_SLOTS {
            self.contacts[self.len] = self.current;
            self.len += 1;
        } else {
            self.overflowed = true;
        }
        self.current = ProtocolAContact::default();
    }

    fn clear(&mut self) {
        self.contacts = [ProtocolAContact::default(); MAX_SLOTS];
        self.len = 0;
        self.current = ProtocolAContact::default();
        self.overflowed = false;
    }
}

/// State supplied after the caller re-queries the device following
/// `SYN_DROPPED`. Omit inactive slots.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct ResyncSlot {
    pub slot: usize,
    pub tracking_id: i32,
    pub x: i32,
    pub y: i32,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum ResyncError {
    ReportBoundaryNotReached,
    SlotOutOfRange(usize),
    InvalidTrackingId(i32),
    DuplicateSlot(usize),
}

impl fmt::Display for ResyncError {
    fn fmt(&self, formatter: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::ReportBoundaryNotReached => {
                write!(formatter, "cannot resync before the next SYN_REPORT")
            }
            Self::SlotOutOfRange(slot) => write!(formatter, "resync slot {slot} is out of range"),
            Self::InvalidTrackingId(id) => write!(formatter, "resync tracking id {id} is invalid"),
            Self::DuplicateSlot(slot) => write!(formatter, "resync slot {slot} is duplicated"),
        }
    }
}

impl std::error::Error for ResyncError {}

/// Pure Protocol-B-first multitouch state machine.
///
/// The lowest active slot is exposed as the single logical pointer. Other
/// slots remain fully tracked so a later multi-pointer API can build on this
/// state instead of reconstructing contacts the decoder discarded.
///
/// @ref LLP 0157#1-tappable-counter-with-haptic-feedback — rung 1 terminates
/// Linux multitouch at the existing logical `PointerEvent` boundary.
#[derive(Debug)]
pub struct EvdevDecoder {
    transform: CoordinateTransform,
    slots: [SlotState; MAX_SLOTS],
    current_slot: Option<usize>,
    protocol: MultitouchProtocol,
    btn_touch: Option<bool>,
    reported_primary: Option<ReportedContact>,
    protocol_a_frame: ProtocolAFrame,
    resync_required: bool,
    awaiting_resync_report: bool,
}

impl EvdevDecoder {
    pub fn new(transform: CoordinateTransform) -> Self {
        Self {
            transform,
            slots: [SlotState::default(); MAX_SLOTS],
            current_slot: Some(0),
            protocol: MultitouchProtocol::Unknown,
            btn_touch: None,
            reported_primary: None,
            protocol_a_frame: ProtocolAFrame::default(),
            resync_required: false,
            awaiting_resync_report: false,
        }
    }

    pub fn protocol(&self) -> MultitouchProtocol {
        self.protocol
    }

    pub fn active_contact_count(&self) -> usize {
        self.slots
            .iter()
            .filter(|slot| slot.tracking_id.is_some())
            .count()
    }

    pub fn resync_required(&self) -> bool {
        self.resync_required
    }

    pub fn can_resynchronize(&self) -> bool {
        self.resync_required && !self.awaiting_resync_report
    }

    /// Consume one already-read record and emit zero, one, or two pointer
    /// events through the callback. Two events occur only when primary contact
    /// identity changes at a frame boundary (`Up` for the old, then `Down` for
    /// the new).
    pub fn handle_record(
        &mut self,
        record: InputEventRecord,
        mut emit: impl FnMut(PointerEvent),
    ) -> DecodeOutcome {
        if record.event_type == EV_SYN && record.code == SYN_DROPPED {
            self.resync_required = true;
            self.awaiting_resync_report = true;
            self.protocol_a_frame.clear();
            return DecodeOutcome {
                resync_required: true,
                ..DecodeOutcome::default()
            };
        }

        if self.resync_required {
            if record.event_type == EV_SYN && record.code == SYN_REPORT {
                self.awaiting_resync_report = false;
            }
            return DecodeOutcome {
                resync_required: true,
                ..DecodeOutcome::default()
            };
        }

        match record.event_type {
            EV_SYN => self.handle_syn(record.code, &mut emit),
            EV_KEY if record.code == BTN_TOUCH => {
                self.btn_touch = Some(record.value != 0);
                DecodeOutcome::default()
            }
            EV_ABS => self.handle_abs(record.code, record.value),
            _ => DecodeOutcome::default(),
        }
    }

    /// Install a device snapshot obtained after the post-`SYN_DROPPED`
    /// `SYN_REPORT`. This emits nothing: events lost by the kernel cannot be
    /// reconstructed honestly.
    pub fn resynchronize(&mut self, active_slots: &[ResyncSlot]) -> Result<(), ResyncError> {
        if !self.can_resynchronize() {
            return Err(ResyncError::ReportBoundaryNotReached);
        }

        let mut replacement = [SlotState::default(); MAX_SLOTS];
        for snapshot in active_slots {
            if snapshot.slot >= MAX_SLOTS {
                return Err(ResyncError::SlotOutOfRange(snapshot.slot));
            }
            if snapshot.tracking_id < 0 {
                return Err(ResyncError::InvalidTrackingId(snapshot.tracking_id));
            }
            if replacement[snapshot.slot].tracking_id.is_some() {
                return Err(ResyncError::DuplicateSlot(snapshot.slot));
            }
            replacement[snapshot.slot] = SlotState {
                tracking_id: Some(snapshot.tracking_id),
                x: Some(snapshot.x),
                y: Some(snapshot.y),
            };
        }

        self.slots = replacement;
        self.current_slot = Some(0);
        self.protocol = MultitouchProtocol::ProtocolB;
        self.btn_touch = None;
        self.protocol_a_frame.clear();
        self.reported_primary = self.lowest_complete_contact();
        self.resync_required = false;
        self.awaiting_resync_report = false;
        Ok(())
    }

    fn handle_abs(&mut self, code: u16, value: i32) -> DecodeOutcome {
        if code == ABS_MT_SLOT {
            self.protocol = MultitouchProtocol::ProtocolB;
            self.protocol_a_frame.clear();
            return match usize::try_from(value) {
                Ok(slot) if slot < MAX_SLOTS => {
                    self.current_slot = Some(slot);
                    DecodeOutcome::default()
                }
                _ => {
                    self.current_slot = None;
                    DecodeOutcome {
                        malformed_events: 1,
                        ..DecodeOutcome::default()
                    }
                }
            };
        }

        if self.protocol == MultitouchProtocol::ProtocolA {
            return self.handle_protocol_a_abs(code, value);
        }

        let Some(slot_index) = self.current_slot else {
            return DecodeOutcome {
                malformed_events: 1,
                ..DecodeOutcome::default()
            };
        };
        let slot = &mut self.slots[slot_index];
        match code {
            ABS_MT_TRACKING_ID => {
                if value < -1 {
                    return DecodeOutcome {
                        malformed_events: 1,
                        ..DecodeOutcome::default()
                    };
                }
                if value == -1 {
                    slot.tracking_id = None;
                } else {
                    if slot.tracking_id != Some(value) {
                        slot.x = None;
                        slot.y = None;
                    }
                    slot.tracking_id = Some(value);
                }
                self.protocol_a_frame.current.tracking_id = Some(value);
            }
            ABS_MT_POSITION_X => {
                slot.x = Some(value);
                self.protocol_a_frame.current.x = Some(value);
            }
            ABS_MT_POSITION_Y => {
                slot.y = Some(value);
                self.protocol_a_frame.current.y = Some(value);
            }
            ABS_X => self.protocol_a_frame.current.x = Some(value),
            ABS_Y => self.protocol_a_frame.current.y = Some(value),
            _ => {}
        }
        DecodeOutcome::default()
    }

    fn handle_protocol_a_abs(&mut self, code: u16, value: i32) -> DecodeOutcome {
        match code {
            ABS_MT_TRACKING_ID => {
                if value < -1 {
                    return DecodeOutcome {
                        malformed_events: 1,
                        ..DecodeOutcome::default()
                    };
                }
                self.protocol_a_frame.current.tracking_id = Some(value);
            }
            ABS_MT_POSITION_X | ABS_X => self.protocol_a_frame.current.x = Some(value),
            ABS_MT_POSITION_Y | ABS_Y => self.protocol_a_frame.current.y = Some(value),
            _ => {}
        }
        DecodeOutcome::default()
    }

    fn handle_syn(&mut self, code: u16, emit: &mut impl FnMut(PointerEvent)) -> DecodeOutcome {
        match code {
            SYN_MT_REPORT => {
                let fallback = self.protocol != MultitouchProtocol::ProtocolA;
                if self.protocol != MultitouchProtocol::ProtocolB {
                    self.protocol = MultitouchProtocol::ProtocolA;
                    self.protocol_a_frame.commit_current();
                }
                DecodeOutcome {
                    protocol_a_fallback: fallback,
                    ..DecodeOutcome::default()
                }
            }
            SYN_REPORT => {
                let mut outcome = DecodeOutcome::default();
                if self.protocol == MultitouchProtocol::ProtocolA {
                    self.protocol_a_frame.commit_current();
                    if self.protocol_a_frame.overflowed {
                        outcome.malformed_events = 1;
                    }
                    self.install_protocol_a_frame();
                } else if self.btn_touch == Some(false) {
                    for slot in &mut self.slots {
                        slot.tracking_id = None;
                    }
                } else if self.protocol == MultitouchProtocol::Unknown
                    && self.btn_touch == Some(true)
                    && self.slots[0].tracking_id.is_none()
                    && self.slots[0].x.is_some()
                    && self.slots[0].y.is_some()
                {
                    self.slots[0].tracking_id = Some(0);
                }
                outcome.emitted_events = self.emit_primary_transition(emit);
                self.protocol_a_frame.clear();
                outcome
            }
            _ => DecodeOutcome::default(),
        }
    }

    fn install_protocol_a_frame(&mut self) {
        self.slots = [SlotState::default(); MAX_SLOTS];
        if self.btn_touch == Some(false) {
            return;
        }
        for index in 0..self.protocol_a_frame.len {
            let contact = self.protocol_a_frame.contacts[index];
            let Some(x) = contact.x else {
                continue;
            };
            let Some(y) = contact.y else {
                continue;
            };
            if contact.tracking_id == Some(-1) {
                continue;
            }
            self.slots[index] = SlotState {
                tracking_id: Some(contact.tracking_id.unwrap_or(index as i32)),
                x: Some(x),
                y: Some(y),
            };
        }
    }

    fn lowest_complete_contact(&self) -> Option<ReportedContact> {
        self.slots.iter().enumerate().find_map(|(slot, state)| {
            Some(ReportedContact {
                slot,
                tracking_id: state.tracking_id?,
                x: state.x?,
                y: state.y?,
            })
        })
    }

    fn emit_primary_transition(&mut self, emit: &mut impl FnMut(PointerEvent)) -> u8 {
        let next = self.lowest_complete_contact();
        let mut emitted = 0_u8;
        match (self.reported_primary, next) {
            (None, Some(contact)) => {
                self.emit_contact(contact, PointerPhase::Down, emit);
                emitted = 1;
            }
            (Some(previous), None) => {
                self.emit_contact(previous, PointerPhase::Up, emit);
                emitted = 1;
            }
            (Some(previous), Some(contact))
                if previous.slot != contact.slot || previous.tracking_id != contact.tracking_id =>
            {
                self.emit_contact(previous, PointerPhase::Up, emit);
                self.emit_contact(contact, PointerPhase::Down, emit);
                emitted = 2;
            }
            (Some(previous), Some(contact))
                if previous.x != contact.x || previous.y != contact.y =>
            {
                self.emit_contact(contact, PointerPhase::Moved, emit);
                emitted = 1;
            }
            _ => {}
        }
        self.reported_primary = next;
        emitted
    }

    fn emit_contact(
        &self,
        contact: ReportedContact,
        phase: PointerPhase,
        emit: &mut impl FnMut(PointerEvent),
    ) {
        let (x, y) = self.transform.apply(contact.x, contact.y);
        emit(PointerEvent { x, y, phase });
    }
}

#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub struct FeedSummary {
    pub input_bytes: usize,
    pub records: usize,
    pub syn_reports: usize,
    pub contacts_seen: usize,
    pub syn_dropped: usize,
    pub saw_abs_mt: bool,
    pub saw_btn_touch: bool,
    pub pointer_events: usize,
    pub protocol_a_fallback: bool,
    pub resync_required: bool,
    pub malformed_events: usize,
    pub trailing_bytes: usize,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum TouchTimeoutReason {
    NodeSilent,
    EventsWithoutPointerDown,
    PointerDownOutsideViewport,
    UsablePointerDownNotConsumed,
}

impl TouchTimeoutReason {
    fn marker_value(self) -> &'static str {
        match self {
            Self::NodeSilent => "node-silent",
            Self::EventsWithoutPointerDown => "events-without-pointer-down",
            Self::PointerDownOutsideViewport => "pointer-down-outside-viewport",
            Self::UsablePointerDownNotConsumed => "usable-pointer-down-not-consumed",
        }
    }
}

/// Cumulative, platform-independent accounting for one bounded touch wait.
/// Per-read summaries are added rather than replacing prior values, including
/// while the decoder is discarding stale records after `SYN_DROPPED`.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub struct TouchWaitDiagnostics {
    pub input_bytes: usize,
    pub records: usize,
    pub syn_reports: usize,
    pub contacts_seen: usize,
    pub syn_dropped: usize,
    pub saw_abs_mt: bool,
    pub saw_btn_touch: bool,
    pub pointer_downs: usize,
    pub pointer_downs_in_viewport: usize,
    pub pointer_downs_outside_viewport: usize,
    pub malformed_events: usize,
    pub partial_bytes: usize,
    pub resynchronizations: usize,
    pub resync_pending: bool,
}

impl TouchWaitDiagnostics {
    pub fn observe_feed(&mut self, summary: FeedSummary) {
        self.input_bytes = self.input_bytes.saturating_add(summary.input_bytes);
        self.records = self.records.saturating_add(summary.records);
        self.syn_reports = self.syn_reports.saturating_add(summary.syn_reports);
        self.contacts_seen = self.contacts_seen.saturating_add(summary.contacts_seen);
        self.syn_dropped = self.syn_dropped.saturating_add(summary.syn_dropped);
        self.saw_abs_mt |= summary.saw_abs_mt;
        self.saw_btn_touch |= summary.saw_btn_touch;
        self.malformed_events = self
            .malformed_events
            .saturating_add(summary.malformed_events);
        self.partial_bytes = summary.trailing_bytes;
        self.resync_pending |= summary.resync_required;
    }

    /// Record one logical event and report whether it is a usable `Down`.
    pub fn observe_pointer_event(
        &mut self,
        event: PointerEvent,
        logical_width: f32,
        logical_height: f32,
    ) -> bool {
        if event.phase != PointerPhase::Down {
            return false;
        }
        self.pointer_downs = self.pointer_downs.saturating_add(1);
        let in_viewport = event.x.is_finite()
            && event.y.is_finite()
            && event.x >= 0.0
            && event.y >= 0.0
            && event.x < logical_width
            && event.y < logical_height;
        if in_viewport {
            self.pointer_downs_in_viewport = self.pointer_downs_in_viewport.saturating_add(1);
        } else {
            self.pointer_downs_outside_viewport =
                self.pointer_downs_outside_viewport.saturating_add(1);
        }
        in_viewport
    }

    /// Record the snapshot installed after `SYN_DROPPED`. Active contacts in
    /// the snapshot count as observed contacts even if their start records
    /// were among the records dropped by the kernel.
    pub fn observe_resynchronization(&mut self, active_contacts: usize) {
        self.contacts_seen = self.contacts_seen.saturating_add(active_contacts);
        self.resynchronizations = self.resynchronizations.saturating_add(1);
        self.resync_pending = false;
    }

    pub fn timeout_reason(&self) -> TouchTimeoutReason {
        if self.input_bytes == 0 {
            TouchTimeoutReason::NodeSilent
        } else if self.pointer_downs_in_viewport != 0 {
            TouchTimeoutReason::UsablePointerDownNotConsumed
        } else if self.pointer_downs_outside_viewport != 0 {
            TouchTimeoutReason::PointerDownOutsideViewport
        } else {
            TouchTimeoutReason::EventsWithoutPointerDown
        }
    }

    pub fn timeout_marker(&self, elapsed: Duration) -> String {
        format!(
            "touch=timeout reason={} elapsed_seconds={:.3} records={} syn_reports={} contacts_seen={} saw_abs_mt={} saw_btn_touch={} input_bytes={} pointer_downs={} pointer_downs_in_viewport={} pointer_downs_outside_viewport={} malformed_events={} partial_bytes={} syn_dropped={} resync_pending={} resynchronizations={}",
            self.timeout_reason().marker_value(),
            elapsed.as_secs_f64(),
            self.records,
            self.syn_reports,
            self.contacts_seen,
            self.saw_abs_mt,
            self.saw_btn_touch,
            self.input_bytes,
            self.pointer_downs,
            self.pointer_downs_in_viewport,
            self.pointer_downs_outside_viewport,
            self.malformed_events,
            self.partial_bytes,
            self.syn_dropped,
            self.resync_pending,
            self.resynchronizations,
        )
    }
}

/// Pure fixed-buffer adapter for arbitrarily split byte reads.
#[derive(Debug)]
pub struct ByteStreamDecoder {
    decoder: EvdevDecoder,
    partial: [u8; INPUT_EVENT_64_SIZE],
    partial_len: usize,
}

impl ByteStreamDecoder {
    pub fn new(decoder: EvdevDecoder) -> Self {
        Self {
            decoder,
            partial: [0; INPUT_EVENT_64_SIZE],
            partial_len: 0,
        }
    }

    pub fn decoder(&self) -> &EvdevDecoder {
        &self.decoder
    }

    pub fn decoder_mut(&mut self) -> &mut EvdevDecoder {
        &mut self.decoder
    }

    pub fn pending_bytes(&self) -> usize {
        self.partial_len
    }

    pub fn push_bytes(
        &mut self,
        mut bytes: &[u8],
        mut emit: impl FnMut(PointerEvent),
    ) -> FeedSummary {
        let mut summary = FeedSummary {
            input_bytes: bytes.len(),
            ..FeedSummary::default()
        };

        if self.partial_len != 0 {
            let needed = INPUT_EVENT_64_SIZE - self.partial_len;
            let copied = needed.min(bytes.len());
            self.partial[self.partial_len..self.partial_len + copied]
                .copy_from_slice(&bytes[..copied]);
            self.partial_len += copied;
            bytes = &bytes[copied..];
            if self.partial_len == INPUT_EVENT_64_SIZE {
                let record = parse_input_event_64_le(&self.partial);
                self.partial_len = 0;
                if let Ok(record) = record {
                    Self::consume_record(&mut self.decoder, record, &mut emit, &mut summary);
                }
            }
        }

        while bytes.len() >= INPUT_EVENT_64_SIZE {
            let (record_bytes, remainder) = bytes.split_at(INPUT_EVENT_64_SIZE);
            if let Ok(record) = parse_input_event_64_le(record_bytes) {
                Self::consume_record(&mut self.decoder, record, &mut emit, &mut summary);
            }
            bytes = remainder;
        }

        if !bytes.is_empty() {
            self.partial[..bytes.len()].copy_from_slice(bytes);
            self.partial_len = bytes.len();
        }
        summary.trailing_bytes = self.partial_len;
        summary
    }

    pub fn finish(&self) -> Result<(), TruncatedRecord> {
        if self.partial_len == 0 {
            Ok(())
        } else {
            Err(TruncatedRecord {
                bytes: self.partial_len,
            })
        }
    }

    fn consume_record(
        decoder: &mut EvdevDecoder,
        record: InputEventRecord,
        emit: &mut impl FnMut(PointerEvent),
        summary: &mut FeedSummary,
    ) {
        summary.records += 1;
        if record.event_type == EV_SYN && record.code == SYN_REPORT {
            summary.syn_reports += 1;
        }
        if record.event_type == EV_SYN && record.code == SYN_DROPPED {
            summary.syn_dropped += 1;
        }
        if record.event_type == EV_ABS && (ABS_MT_SLOT..=ABS_MT_LAST).contains(&record.code) {
            summary.saw_abs_mt = true;
        }
        if record.event_type == EV_ABS && record.code == ABS_MT_TRACKING_ID && record.value >= 0 {
            summary.contacts_seen += 1;
        }
        if record.event_type == EV_KEY && record.code == BTN_TOUCH {
            summary.saw_btn_touch = true;
        }
        let outcome = decoder.handle_record(record, emit);
        summary.pointer_events += usize::from(outcome.emitted_events);
        summary.protocol_a_fallback |= outcome.protocol_a_fallback;
        summary.resync_required |= outcome.resync_required;
        summary.malformed_events += usize::from(outcome.malformed_events);
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct TruncatedRecord {
    pub bytes: usize,
}

impl fmt::Display for TruncatedRecord {
    fn fmt(&self, formatter: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(
            formatter,
            "evdev stream ended with {} byte(s) of a {}-byte record",
            self.bytes, INPUT_EVENT_64_SIZE
        )
    }
}

impl std::error::Error for TruncatedRecord {}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum ReadBatch {
    Data(FeedSummary),
    EndOfFile { trailing_bytes: usize },
}

/// Thin `Read` wrapper; decoding remains in the pure [`ByteStreamDecoder`].
///
/// @ref LLP 0138#portability-contract — Linux input details terminate below
/// the shared logical input boundary.
#[derive(Debug)]
pub struct EvdevReader<R> {
    source: R,
    stream: ByteStreamDecoder,
}

impl<R: Read> EvdevReader<R> {
    pub fn new(source: R, decoder: EvdevDecoder) -> Self {
        Self {
            source,
            stream: ByteStreamDecoder::new(decoder),
        }
    }

    pub fn stream(&self) -> &ByteStreamDecoder {
        &self.stream
    }

    pub fn stream_mut(&mut self) -> &mut ByteStreamDecoder {
        &mut self.stream
    }

    /// Perform one underlying `Read`. `Interrupted` is deliberately returned
    /// to the caller; Linux deadline-aware consumers should use
    /// `read_once_until` so they re-poll against one deadline.
    pub fn read_once(&mut self, mut emit: impl FnMut(PointerEvent)) -> io::Result<ReadBatch> {
        let mut bytes = [0_u8; INPUT_EVENT_64_SIZE * 64];
        let count = self.source.read(&mut bytes)?;
        if count == 0 {
            return Ok(ReadBatch::EndOfFile {
                trailing_bytes: self.stream.pending_bytes(),
            });
        }
        Ok(ReadBatch::Data(
            self.stream.push_bytes(&bytes[..count], &mut emit),
        ))
    }
}

#[cfg(target_os = "linux")]
impl EvdevReader<File> {
    fn poll_once(&self, timeout: Duration) -> io::Result<bool> {
        let milliseconds = if timeout.is_zero() {
            0
        } else {
            timeout.as_millis().max(1).min(c_int::MAX as u128) as c_int
        };
        let mut descriptor = PollFd {
            fd: self.source.as_raw_fd(),
            events: POLLIN,
            revents: 0,
        };
        // SAFETY: `descriptor` is a valid single-element pollfd array for the
        // duration of the call, and poll does not retain its address.
        let result = unsafe { poll(&mut descriptor, 1, milliseconds) };
        if result < 0 {
            return Err(io::Error::last_os_error());
        }
        if result == 0 {
            return Ok(false);
        }
        if descriptor.revents & POLLNVAL != 0 {
            return Err(io::Error::new(
                io::ErrorKind::InvalidInput,
                "poll reported an invalid evdev file descriptor",
            ));
        }
        if descriptor.revents & POLLIN != 0 {
            return Ok(true);
        }
        if descriptor.revents & (POLLERR | POLLHUP) != 0 {
            return Err(io::Error::new(
                io::ErrorKind::UnexpectedEof,
                "evdev device disconnected while waiting for input",
            ));
        }
        Err(io::Error::other(format!(
            "poll returned unexpected evdev flags 0x{:x}",
            descriptor.revents
        )))
    }

    /// Block in `poll(2)` until the evdev file can be read or the absolute
    /// deadline expires. `EINTR` retries always recompute the remaining time
    /// against that same deadline.
    pub fn wait_readable_until(&self, deadline: Instant) -> io::Result<bool> {
        retry_interrupted_until(deadline, |remaining| self.poll_once(remaining))
    }

    /// Wait and perform one read under one absolute deadline. An interrupt of
    /// either syscall returns to `poll(2)` with freshly recomputed remaining
    /// time; it never starts a new relative timeout.
    pub fn read_once_until(
        &mut self,
        deadline: Instant,
        mut emit: impl FnMut(PointerEvent),
    ) -> io::Result<ReadBatch> {
        retry_interrupted_until(deadline, |remaining| {
            if !self.poll_once(remaining)? {
                return Err(touch_deadline_elapsed());
            }
            self.read_once(&mut emit)
        })
    }

    /// Re-query all Protocol B slots with `EVIOCGMTSLOTS` and install the
    /// snapshot required after `SYN_DROPPED`.
    pub fn resynchronize_from_device(&mut self) -> io::Result<usize> {
        self.resynchronize_from_device_with_deadline(None)
    }

    /// Deadline-bounded form used by an attended touch wait. Each interrupted
    /// read-only ioctl is retried only while this same deadline remains.
    pub fn resynchronize_from_device_until(&mut self, deadline: Instant) -> io::Result<usize> {
        self.resynchronize_from_device_with_deadline(Some(deadline))
    }

    fn resynchronize_from_device_with_deadline(
        &mut self,
        deadline: Option<Instant>,
    ) -> io::Result<usize> {
        if !self.stream.decoder().can_resynchronize() {
            return Err(io::Error::new(
                io::ErrorKind::WouldBlock,
                "post-SYN_DROPPED SYN_REPORT has not arrived",
            ));
        }

        let slot_info = query_abs_info(&self.source, ABS_MT_SLOT, deadline)?;
        if slot_info.minimum != 0 || slot_info.maximum < 0 {
            return Err(io::Error::new(
                io::ErrorKind::InvalidData,
                format!(
                    "unsupported ABS_MT_SLOT range {}..={}",
                    slot_info.minimum, slot_info.maximum
                ),
            ));
        }
        let slot_count = usize::try_from(slot_info.maximum)
            .ok()
            .and_then(|maximum| maximum.checked_add(1))
            .filter(|count| *count <= MAX_SLOTS)
            .ok_or_else(|| {
                io::Error::new(
                    io::ErrorKind::InvalidData,
                    format!(
                        "ABS_MT_SLOT maximum {} exceeds decoder capacity {}",
                        slot_info.maximum, MAX_SLOTS
                    ),
                )
            })?;

        let tracking_ids =
            query_mt_slot_values(&self.source, ABS_MT_TRACKING_ID, slot_count, deadline)?;
        let positions_x =
            query_mt_slot_values(&self.source, ABS_MT_POSITION_X, slot_count, deadline)?;
        let positions_y =
            query_mt_slot_values(&self.source, ABS_MT_POSITION_Y, slot_count, deadline)?;
        let mut active = [ResyncSlot {
            slot: 0,
            tracking_id: 0,
            x: 0,
            y: 0,
        }; MAX_SLOTS];
        let mut active_count = 0;
        for slot in 0..slot_count {
            if tracking_ids[slot] < 0 {
                continue;
            }
            active[active_count] = ResyncSlot {
                slot,
                tracking_id: tracking_ids[slot],
                x: positions_x[slot],
                y: positions_y[slot],
            };
            active_count += 1;
        }
        self.stream
            .decoder_mut()
            .resynchronize(&active[..active_count])
            .map_err(|error| io::Error::new(io::ErrorKind::InvalidData, error))?;
        Ok(active_count)
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum AbsoluteAxis {
    MultitouchX,
    MultitouchY,
}

impl AbsoluteAxis {
    #[cfg(target_os = "linux")]
    fn code(self) -> u16 {
        match self {
            Self::MultitouchX => ABS_MT_POSITION_X,
            Self::MultitouchY => ABS_MT_POSITION_Y,
        }
    }
}

/// Open evdev file kept separate from the pure decoder configuration.
#[derive(Debug)]
pub struct EvdevDevice {
    file: File,
}

impl EvdevDevice {
    pub fn open(path: impl AsRef<Path>) -> io::Result<Self> {
        let path = path.as_ref();
        retry_interrupted(|| File::open(path)).map(|file| Self { file })
    }

    #[cfg(target_os = "linux")]
    pub fn query_axis_range(&self, axis: AbsoluteAxis) -> io::Result<RawAxisRange> {
        let info = query_abs_info(&self.file, axis.code(), None)?;
        RawAxisRange::new(info.minimum, info.maximum)
            .map_err(|error| io::Error::new(io::ErrorKind::InvalidData, error))
    }

    #[cfg(not(target_os = "linux"))]
    pub fn query_axis_range(&self, _axis: AbsoluteAxis) -> io::Result<RawAxisRange> {
        Err(io::Error::new(
            io::ErrorKind::Unsupported,
            "EVIOCGABS is available only on Linux",
        ))
    }

    pub fn into_reader(self, decoder: EvdevDecoder) -> EvdevReader<File> {
        EvdevReader::new(self.file, decoder)
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::sync::atomic::{AtomicU64, Ordering};

    static TEMP_SEQUENCE: AtomicU64 = AtomicU64::new(0);

    struct TestTree(PathBuf);

    impl TestTree {
        fn new(label: &str) -> Self {
            let sequence = TEMP_SEQUENCE.fetch_add(1, Ordering::Relaxed);
            let path = std::env::temp_dir().join(format!(
                "expose-input-evdev-{label}-{}-{sequence}",
                std::process::id()
            ));
            fs::create_dir_all(&path).unwrap();
            Self(path)
        }

        fn add_event(&self, event_name: &str, device_name: &str) {
            let directory = self.0.join("sys").join(event_name).join("device");
            fs::create_dir_all(&directory).unwrap();
            fs::write(directory.join("name"), format!("{device_name}\n")).unwrap();
        }
    }

    impl Drop for TestTree {
        fn drop(&mut self) {
            let _ = fs::remove_dir_all(&self.0);
        }
    }

    fn transform(options: TransformOptions) -> CoordinateTransform {
        CoordinateTransform::new(
            RawAxisRange::new(0, 1000).unwrap(),
            RawAxisRange::new(0, 2000).unwrap(),
            100.0,
            200.0,
            options,
        )
        .unwrap()
    }

    fn record(event_type: u16, code: u16, value: i32) -> [u8; INPUT_EVENT_64_SIZE] {
        let mut bytes = [0_u8; INPUT_EVENT_64_SIZE];
        bytes[0..8].copy_from_slice(&123_i64.to_le_bytes());
        bytes[8..16].copy_from_slice(&456_i64.to_le_bytes());
        bytes[16..18].copy_from_slice(&event_type.to_le_bytes());
        bytes[18..20].copy_from_slice(&code.to_le_bytes());
        bytes[20..24].copy_from_slice(&value.to_le_bytes());
        bytes
    }

    fn frame(records: &[(u16, u16, i32)]) -> Vec<u8> {
        let mut bytes = Vec::with_capacity(records.len() * INPUT_EVENT_64_SIZE);
        for &(event_type, code, value) in records {
            bytes.extend_from_slice(&record(event_type, code, value));
        }
        bytes
    }

    fn feed(stream: &mut ByteStreamDecoder, bytes: &[u8], events: &mut Vec<PointerEvent>) {
        stream.push_bytes(bytes, |event| events.push(event));
    }

    fn assert_point(event: PointerEvent, x: f32, y: f32) {
        assert!((event.x - x).abs() < 0.0001);
        assert!((event.y - y).abs() < 0.0001);
    }

    #[test]
    fn interrupted_operation_retries_against_the_same_absolute_deadline() {
        let started = Instant::now();
        let deadline = started + Duration::from_secs(60);
        let mut clock = [started, started + Duration::from_secs(9)].into_iter();
        let mut attempts = 0;
        let mut observed_remaining = Vec::new();

        let value = retry_interrupted_until_with_clock(
            deadline,
            || clock.next().unwrap(),
            |remaining| {
                attempts += 1;
                observed_remaining.push(remaining);
                if attempts == 1 {
                    Err(io::Error::from(io::ErrorKind::Interrupted))
                } else {
                    Ok(17)
                }
            },
        )
        .unwrap();

        assert_eq!(value, 17);
        assert_eq!(attempts, 2);
        assert_eq!(
            observed_remaining,
            vec![Duration::from_secs(60), Duration::from_secs(51)]
        );
    }

    #[test]
    fn interrupts_cannot_extend_an_expired_deadline() {
        let started = Instant::now();
        let deadline = started + Duration::from_secs(60);
        let mut clock = [started, deadline].into_iter();
        let mut attempts = 0;

        let error = retry_interrupted_until_with_clock(
            deadline,
            || clock.next().unwrap(),
            |_| {
                attempts += 1;
                Err::<(), _>(io::Error::from(io::ErrorKind::Interrupted))
            },
        )
        .unwrap_err();

        assert_eq!(attempts, 1);
        assert_eq!(error.kind(), io::ErrorKind::TimedOut);
    }

    #[test]
    fn idempotent_operation_retries_an_interrupt_without_a_deadline() {
        let mut attempts = 0;
        let value = retry_interrupted(|| {
            attempts += 1;
            if attempts == 1 {
                Err(io::Error::from(io::ErrorKind::Interrupted))
            } else {
                Ok(23)
            }
        })
        .unwrap();

        assert_eq!(attempts, 2);
        assert_eq!(value, 23);
    }

    #[test]
    fn clean_single_tap_emits_down_then_up_at_report_boundaries() {
        let mut stream = ByteStreamDecoder::new(EvdevDecoder::new(transform(Default::default())));
        let mut events = Vec::new();

        feed(
            &mut stream,
            &frame(&[
                (EV_ABS, ABS_MT_SLOT, 0),
                (EV_ABS, ABS_MT_TRACKING_ID, 17),
                (EV_ABS, ABS_MT_POSITION_X, 250),
                (EV_ABS, ABS_MT_POSITION_Y, 1000),
                (EV_KEY, BTN_TOUCH, 1),
                (EV_SYN, SYN_REPORT, 0),
            ]),
            &mut events,
        );
        assert_eq!(
            events,
            vec![PointerEvent {
                x: 25.0,
                y: 100.0,
                phase: PointerPhase::Down,
            }]
        );

        feed(
            &mut stream,
            &frame(&[
                (EV_ABS, ABS_MT_SLOT, 0),
                (EV_ABS, ABS_MT_TRACKING_ID, -1),
                (EV_KEY, BTN_TOUCH, 0),
                (EV_SYN, SYN_REPORT, 0),
            ]),
            &mut events,
        );
        assert_eq!(events[1].phase, PointerPhase::Up);
        assert_eq!((events[1].x, events[1].y), (25.0, 100.0));
    }

    #[test]
    fn drag_emits_only_frame_coalesced_moves() {
        let mut stream = ByteStreamDecoder::new(EvdevDecoder::new(transform(Default::default())));
        let mut events = Vec::new();
        let bytes = frame(&[
            (EV_ABS, ABS_MT_SLOT, 0),
            (EV_ABS, ABS_MT_TRACKING_ID, 7),
            (EV_ABS, ABS_MT_POSITION_X, 100),
            (EV_ABS, ABS_MT_POSITION_Y, 200),
            (EV_SYN, SYN_REPORT, 0),
            (EV_ABS, ABS_MT_POSITION_X, 200),
            (EV_ABS, ABS_MT_POSITION_Y, 400),
            (EV_ABS, ABS_MT_POSITION_X, 300),
            (EV_SYN, SYN_REPORT, 0),
            (EV_ABS, ABS_MT_POSITION_Y, 800),
            (EV_SYN, SYN_REPORT, 0),
            (EV_ABS, ABS_MT_TRACKING_ID, -1),
            (EV_SYN, SYN_REPORT, 0),
        ]);
        feed(&mut stream, &bytes, &mut events);

        assert_eq!(
            events.iter().map(|event| event.phase).collect::<Vec<_>>(),
            vec![
                PointerPhase::Down,
                PointerPhase::Moved,
                PointerPhase::Moved,
                PointerPhase::Up,
            ]
        );
        assert_point(events[1], 30.0, 40.0);
        assert_point(events[2], 30.0, 80.0);
    }

    #[test]
    fn tracking_id_minus_one_releases_without_btn_touch() {
        let mut stream = ByteStreamDecoder::new(EvdevDecoder::new(transform(Default::default())));
        let mut events = Vec::new();
        feed(
            &mut stream,
            &frame(&[
                (EV_ABS, ABS_MT_SLOT, 0),
                (EV_ABS, ABS_MT_TRACKING_ID, 99),
                (EV_ABS, ABS_MT_POSITION_X, 400),
                (EV_ABS, ABS_MT_POSITION_Y, 600),
                (EV_SYN, SYN_REPORT, 0),
                (EV_ABS, ABS_MT_TRACKING_ID, -1),
                (EV_SYN, SYN_REPORT, 0),
            ]),
            &mut events,
        );
        assert_eq!(events.len(), 2);
        assert_eq!(events[1].phase, PointerPhase::Up);
        assert_eq!(stream.decoder().active_contact_count(), 0);
    }

    #[test]
    fn two_finger_interleaved_traffic_tracks_secondary_and_switches_primary() {
        let mut stream = ByteStreamDecoder::new(EvdevDecoder::new(transform(Default::default())));
        let mut events = Vec::new();
        feed(
            &mut stream,
            &frame(&[
                (EV_ABS, ABS_MT_SLOT, 0),
                (EV_ABS, ABS_MT_TRACKING_ID, 10),
                (EV_ABS, ABS_MT_POSITION_X, 100),
                (EV_ABS, ABS_MT_POSITION_Y, 200),
                (EV_SYN, SYN_REPORT, 0),
                (EV_ABS, ABS_MT_SLOT, 1),
                (EV_ABS, ABS_MT_TRACKING_ID, 11),
                (EV_ABS, ABS_MT_POSITION_X, 800),
                (EV_ABS, ABS_MT_POSITION_Y, 1600),
                (EV_ABS, ABS_MT_SLOT, 0),
                (EV_ABS, ABS_MT_POSITION_X, 200),
                (EV_SYN, SYN_REPORT, 0),
            ]),
            &mut events,
        );
        assert_eq!(stream.decoder().active_contact_count(), 2);
        assert_eq!(events.len(), 2);
        assert_eq!(events[1].phase, PointerPhase::Moved);
        assert_eq!((events[1].x, events[1].y), (20.0, 20.0));

        feed(
            &mut stream,
            &frame(&[
                (EV_ABS, ABS_MT_SLOT, 0),
                (EV_ABS, ABS_MT_TRACKING_ID, -1),
                (EV_ABS, ABS_MT_SLOT, 1),
                (EV_ABS, ABS_MT_POSITION_X, 900),
                (EV_SYN, SYN_REPORT, 0),
            ]),
            &mut events,
        );
        assert_eq!(stream.decoder().active_contact_count(), 1);
        assert_eq!(events[2].phase, PointerPhase::Up);
        assert_eq!(events[3].phase, PointerPhase::Down);
        assert_eq!((events[3].x, events[3].y), (90.0, 160.0));
    }

    #[test]
    fn partial_record_is_buffered_and_truncation_is_reported() {
        let mut stream = ByteStreamDecoder::new(EvdevDecoder::new(transform(Default::default())));
        let bytes = record(EV_SYN, SYN_REPORT, 0);
        let first = stream.push_bytes(&bytes[..11], |_| {});
        assert_eq!(first.records, 0);
        assert_eq!(first.trailing_bytes, 11);
        assert_eq!(stream.finish(), Err(TruncatedRecord { bytes: 11 }));

        let second = stream.push_bytes(&bytes[11..], |_| {});
        assert_eq!(second.records, 1);
        assert_eq!(second.trailing_bytes, 0);
        assert_eq!(stream.finish(), Ok(()));
        assert_eq!(
            parse_input_event_64_le(&bytes[..23]),
            Err(RecordSizeError {
                expected: 24,
                actual: 23,
            })
        );
    }

    #[test]
    fn unknown_event_type_is_ignored_without_disrupting_frame() {
        let mut stream = ByteStreamDecoder::new(EvdevDecoder::new(transform(Default::default())));
        let mut events = Vec::new();
        let summary = stream.push_bytes(
            &frame(&[
                (EV_ABS, ABS_MT_SLOT, 0),
                (EV_ABS, ABS_MT_TRACKING_ID, 4),
                (0x55, 0xabcd, i32::MIN),
                (EV_ABS, ABS_MT_POSITION_X, 500),
                (EV_ABS, ABS_MT_POSITION_Y, 1000),
                (EV_SYN, SYN_REPORT, 0),
            ]),
            |event| events.push(event),
        );
        assert_eq!(summary.records, 6);
        assert_eq!(summary.malformed_events, 0);
        assert_eq!(events.len(), 1);
        assert_eq!(events[0].phase, PointerPhase::Down);
    }

    #[test]
    fn syn_dropped_suppresses_stale_events_until_explicit_resync() {
        let mut stream = ByteStreamDecoder::new(EvdevDecoder::new(transform(Default::default())));
        let mut events = Vec::new();
        feed(
            &mut stream,
            &frame(&[
                (EV_ABS, ABS_MT_SLOT, 0),
                (EV_ABS, ABS_MT_TRACKING_ID, 1),
                (EV_ABS, ABS_MT_POSITION_X, 100),
                (EV_ABS, ABS_MT_POSITION_Y, 200),
                (EV_SYN, SYN_REPORT, 0),
            ]),
            &mut events,
        );
        feed(&mut stream, &record(EV_SYN, SYN_DROPPED, 0), &mut events);
        assert!(stream.decoder().resync_required());
        assert!(!stream.decoder().can_resynchronize());
        assert_eq!(
            stream.decoder_mut().resynchronize(&[]),
            Err(ResyncError::ReportBoundaryNotReached)
        );

        feed(
            &mut stream,
            &frame(&[
                (EV_ABS, ABS_MT_POSITION_X, 900),
                (EV_SYN, SYN_REPORT, 0),
                (EV_ABS, ABS_MT_POSITION_X, 950),
                (EV_SYN, SYN_REPORT, 0),
            ]),
            &mut events,
        );
        assert_eq!(events.len(), 1);
        assert!(stream.decoder().resync_required());
        assert!(stream.decoder().can_resynchronize());

        stream
            .decoder_mut()
            .resynchronize(&[ResyncSlot {
                slot: 0,
                tracking_id: 1,
                x: 900,
                y: 200,
            }])
            .unwrap();
        feed(
            &mut stream,
            &frame(&[
                (EV_ABS, ABS_MT_SLOT, 0),
                (EV_ABS, ABS_MT_POSITION_X, 950),
                (EV_SYN, SYN_REPORT, 0),
            ]),
            &mut events,
        );
        assert_eq!(events.len(), 2);
        assert_eq!(events[1].phase, PointerPhase::Moved);
        assert_eq!(events[1].x, 95.0);
    }

    #[test]
    fn coordinate_transform_supports_swap_and_inverted_axis() {
        let mut stream = ByteStreamDecoder::new(EvdevDecoder::new(transform(TransformOptions {
            swap_axes: true,
            invert_x: true,
            invert_y: false,
        })));
        let mut events = Vec::new();
        feed(
            &mut stream,
            &frame(&[
                (EV_ABS, ABS_MT_SLOT, 0),
                (EV_ABS, ABS_MT_TRACKING_ID, 8),
                (EV_ABS, ABS_MT_POSITION_X, 250),
                (EV_ABS, ABS_MT_POSITION_Y, 500),
                (EV_SYN, SYN_REPORT, 0),
            ]),
            &mut events,
        );
        assert_eq!(events.len(), 1);
        assert_eq!((events[0].x, events[0].y), (75.0, 50.0));
    }

    #[test]
    fn coordinate_transform_maps_a_letterboxed_target_viewport() {
        let viewport = TargetViewport::centered(1000.0, 2000.0, 400.0, 400.0).unwrap();
        assert_eq!((viewport.x, viewport.y), (300.0, 800.0));
        let transform = TouchTransformConfig {
            raw_x: RawAxisRange::new(0, 1000).unwrap(),
            raw_y: RawAxisRange::new(0, 2000).unwrap(),
            logical_width: 100.0,
            logical_height: 200.0,
            options: TransformOptions::default(),
            viewport: Some(viewport),
        }
        .build()
        .unwrap();
        let mut stream = ByteStreamDecoder::new(EvdevDecoder::new(transform));
        let mut events = Vec::new();
        feed(
            &mut stream,
            &frame(&[
                (EV_ABS, ABS_MT_SLOT, 0),
                (EV_ABS, ABS_MT_TRACKING_ID, 44),
                (EV_ABS, ABS_MT_POSITION_X, 500),
                (EV_ABS, ABS_MT_POSITION_Y, 1000),
                (EV_SYN, SYN_REPORT, 0),
            ]),
            &mut events,
        );
        assert_eq!(events.len(), 1);
        assert_eq!((events[0].x, events[0].y), (50.0, 100.0));
    }

    #[test]
    fn expose_flag_and_timeout_values_are_parsed_without_platform_io() {
        use std::ffi::OsStr;

        assert!(!parse_boolean_flag(None).unwrap());
        for value in ["1", "true", "yes", "on"] {
            assert!(parse_boolean_flag(Some(OsStr::new(value))).unwrap());
        }
        for value in ["0", "false", "no", "off"] {
            assert!(!parse_boolean_flag(Some(OsStr::new(value))).unwrap());
        }
        assert_eq!(
            parse_boolean_flag(Some(OsStr::new("TRUE"))),
            Err(TouchConfigError::InvalidBoolean)
        );
        assert_eq!(
            parse_touch_wait_seconds(None),
            Ok(DEFAULT_TOUCH_WAIT_SECONDS)
        );
        assert_eq!(parse_touch_wait_seconds(Some(OsStr::new("17"))), Ok(17));
        assert_eq!(
            parse_touch_wait_seconds(Some(OsStr::new("0"))),
            Err(TouchConfigError::TimeoutOutOfRange)
        );
        assert_eq!(
            parse_touch_wait_seconds(Some(OsStr::new("later"))),
            Err(TouchConfigError::InvalidTimeout)
        );
    }

    #[test]
    fn evdev_discovery_uses_exact_name_and_numeric_event_order() {
        let tree = TestTree::new("unique");
        tree.add_event("event12", "volume-buttons");
        tree.add_event("event3", "fts_ts");
        tree.add_event("event-not-numeric", "fts_ts");

        let discovered =
            discover_evdev_by_name(&tree.0.join("sys"), &tree.0.join("dev/input"), "fts_ts")
                .unwrap();
        assert_eq!(discovered.device_name, "fts_ts");
        assert_eq!(discovered.event_name, "event3");
        assert_eq!(discovered.path, tree.0.join("dev/input/event3"));
    }

    #[test]
    fn evdev_discovery_reports_inventory_when_name_is_absent() {
        let tree = TestTree::new("absent");
        tree.add_event("event7", "gpio-keys");
        tree.add_event("event2", "uinput-test");

        let error =
            discover_evdev_by_name(&tree.0.join("sys"), &tree.0.join("dev/input"), "fts_ts")
                .unwrap_err();
        assert_eq!(error.kind(), io::ErrorKind::NotFound);
        assert_eq!(
            error.to_string(),
            "no evdev device has exact name \"fts_ts\"; observed [event2=uinput-test, event7=gpio-keys]"
        );
    }

    #[test]
    fn evdev_discovery_rejects_ambiguous_exact_names() {
        let tree = TestTree::new("ambiguous");
        tree.add_event("event9", "fts_ts");
        tree.add_event("event1", "fts_ts");

        let error =
            discover_evdev_by_name(&tree.0.join("sys"), &tree.0.join("dev/input"), "fts_ts")
                .unwrap_err();
        assert_eq!(error.kind(), io::ErrorKind::InvalidData);
        assert!(error.to_string().contains("matches [event1, event9]"));
    }

    #[test]
    fn timeout_marker_distinguishes_a_silent_node() {
        let diagnostics = TouchWaitDiagnostics::default();
        assert_eq!(diagnostics.timeout_reason(), TouchTimeoutReason::NodeSilent);
        assert_eq!(
            diagnostics.timeout_marker(Duration::from_secs(60)),
            "touch=timeout reason=node-silent elapsed_seconds=60.000 records=0 syn_reports=0 contacts_seen=0 saw_abs_mt=false saw_btn_touch=false input_bytes=0 pointer_downs=0 pointer_downs_in_viewport=0 pointer_downs_outside_viewport=0 malformed_events=0 partial_bytes=0 syn_dropped=0 resync_pending=false resynchronizations=0"
        );
    }

    #[test]
    fn timeout_marker_distinguishes_traffic_without_a_pointer_down() {
        let mut stream = ByteStreamDecoder::new(EvdevDecoder::new(transform(Default::default())));
        let summary = stream.push_bytes(
            &frame(&[
                (EV_ABS, ABS_MT_SLOT, 0),
                (EV_KEY, BTN_TOUCH, 1),
                (EV_SYN, SYN_REPORT, 0),
            ]),
            |_| {},
        );
        let mut diagnostics = TouchWaitDiagnostics::default();
        diagnostics.observe_feed(summary);

        assert_eq!(
            diagnostics.timeout_reason(),
            TouchTimeoutReason::EventsWithoutPointerDown
        );
        assert_eq!(
            diagnostics.timeout_marker(Duration::from_secs(60)),
            "touch=timeout reason=events-without-pointer-down elapsed_seconds=60.000 records=3 syn_reports=1 contacts_seen=0 saw_abs_mt=true saw_btn_touch=true input_bytes=72 pointer_downs=0 pointer_downs_in_viewport=0 pointer_downs_outside_viewport=0 malformed_events=0 partial_bytes=0 syn_dropped=0 resync_pending=false resynchronizations=0"
        );
    }

    #[test]
    fn timeout_marker_distinguishes_a_down_outside_the_composed_viewport() {
        let viewport = TargetViewport::centered(1000.0, 2000.0, 400.0, 400.0).unwrap();
        let transform = TouchTransformConfig {
            raw_x: RawAxisRange::new(0, 1000).unwrap(),
            raw_y: RawAxisRange::new(0, 2000).unwrap(),
            logical_width: 100.0,
            logical_height: 200.0,
            options: TransformOptions::default(),
            viewport: Some(viewport),
        }
        .build()
        .unwrap();
        let mut stream = ByteStreamDecoder::new(EvdevDecoder::new(transform));
        let mut diagnostics = TouchWaitDiagnostics::default();
        let summary = stream.push_bytes(
            &frame(&[
                (EV_ABS, ABS_MT_SLOT, 0),
                (EV_ABS, ABS_MT_TRACKING_ID, 42),
                (EV_ABS, ABS_MT_POSITION_X, 100),
                (EV_ABS, ABS_MT_POSITION_Y, 1000),
                (EV_SYN, SYN_REPORT, 0),
            ]),
            |event| {
                assert!(!diagnostics.observe_pointer_event(event, 100.0, 200.0));
            },
        );
        diagnostics.observe_feed(summary);

        assert_eq!(
            diagnostics.timeout_reason(),
            TouchTimeoutReason::PointerDownOutsideViewport
        );
        assert_eq!(
            diagnostics.timeout_marker(Duration::from_secs(60)),
            "touch=timeout reason=pointer-down-outside-viewport elapsed_seconds=60.000 records=5 syn_reports=1 contacts_seen=1 saw_abs_mt=true saw_btn_touch=false input_bytes=120 pointer_downs=1 pointer_downs_in_viewport=0 pointer_downs_outside_viewport=1 malformed_events=0 partial_bytes=0 syn_dropped=0 resync_pending=false resynchronizations=0"
        );
    }

    #[test]
    fn wait_accounting_survives_malformed_records_and_resynchronization() {
        let mut stream = ByteStreamDecoder::new(EvdevDecoder::new(transform(Default::default())));
        let mut diagnostics = TouchWaitDiagnostics::default();
        diagnostics.observe_feed(stream.push_bytes(
            &frame(&[
                (EV_ABS, ABS_MT_SLOT, 1000),
                (EV_ABS, ABS_MT_TRACKING_ID, -2),
                (EV_ABS, ABS_MT_POSITION_X, 500),
                (EV_SYN, SYN_REPORT, 0),
            ]),
            |_| {},
        ));
        diagnostics.observe_feed(stream.push_bytes(&record(EV_SYN, SYN_DROPPED, 0), |_| {}));
        diagnostics.observe_feed(
            stream.push_bytes(&frame(&[(0x55, 1, 2), (EV_SYN, SYN_REPORT, 0)]), |_| {}),
        );
        assert!(diagnostics.resync_pending);
        assert_eq!(diagnostics.records, 7);
        assert_eq!(diagnostics.syn_reports, 2);
        assert_eq!(diagnostics.malformed_events, 3);
        assert_eq!(diagnostics.syn_dropped, 1);

        diagnostics.observe_resynchronization(2);
        assert!(!diagnostics.resync_pending);
        assert_eq!(diagnostics.contacts_seen, 2);
        assert_eq!(diagnostics.resynchronizations, 1);
    }

    #[test]
    fn protocol_a_stream_degrades_to_first_reported_contact() {
        let mut stream = ByteStreamDecoder::new(EvdevDecoder::new(transform(Default::default())));
        let mut events = Vec::new();
        let summary = stream.push_bytes(
            &frame(&[
                (EV_ABS, ABS_MT_TRACKING_ID, 31),
                (EV_ABS, ABS_MT_POSITION_X, 200),
                (EV_ABS, ABS_MT_POSITION_Y, 400),
                (EV_SYN, SYN_MT_REPORT, 0),
                (EV_ABS, ABS_MT_TRACKING_ID, 32),
                (EV_ABS, ABS_MT_POSITION_X, 800),
                (EV_ABS, ABS_MT_POSITION_Y, 1600),
                (EV_SYN, SYN_MT_REPORT, 0),
                (EV_SYN, SYN_REPORT, 0),
            ]),
            |event| events.push(event),
        );
        assert!(summary.protocol_a_fallback);
        assert_eq!(stream.decoder().protocol(), MultitouchProtocol::ProtocolA);
        assert_eq!(stream.decoder().active_contact_count(), 2);
        assert_eq!(events.len(), 1);
        assert_eq!((events[0].x, events[0].y), (20.0, 40.0));

        feed(
            &mut stream,
            &frame(&[(EV_KEY, BTN_TOUCH, 0), (EV_SYN, SYN_REPORT, 0)]),
            &mut events,
        );
        assert_eq!(events[1].phase, PointerPhase::Up);
    }

    #[test]
    fn malformed_slot_does_not_redirect_following_updates() {
        let mut stream = ByteStreamDecoder::new(EvdevDecoder::new(transform(Default::default())));
        let mut events = Vec::new();
        let summary = stream.push_bytes(
            &frame(&[
                (EV_ABS, ABS_MT_SLOT, 1000),
                (EV_ABS, ABS_MT_TRACKING_ID, 5),
                (EV_ABS, ABS_MT_POSITION_X, 500),
                (EV_ABS, ABS_MT_POSITION_Y, 500),
                (EV_SYN, SYN_REPORT, 0),
            ]),
            |event| events.push(event),
        );
        assert_eq!(summary.malformed_events, 4);
        assert!(events.is_empty());
    }
}
