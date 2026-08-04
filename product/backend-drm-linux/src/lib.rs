//! Unsafe-free, syscall-injected Linux DRM/KMS session core.
//!
//! This crate deliberately has no file-opening, device-discovery, raw ioctl,
//! `mmap`, retry, or fallback surface. A separately reviewed Linux adapter
//! implements [`KernelDrm`] and owns every raw resource. This core validates an
//! immutable profile, drives one fail-closed session, and is host-testable on
//! every Rust platform.

#![forbid(unsafe_code)]

use std::collections::BTreeSet;
use std::error::Error;
use std::fmt;

use expose_backend_drm::{
    copy_xrgb8888_to_drm_buffer, AtomicPresentRequest, BufferCopyError, ConfigError, DrmConfig,
    DrmTransport, DRM_FORMAT_XRGB8888, MAX_FRAME_BYTES,
};

pub const DRM_MODE_MODEINFO_LEN: usize = 68;
pub const DRM_FORMAT_MOD_LINEAR: u64 = 0;
pub const DRM_MODE_ATOMIC_TEST_ONLY: u32 = 0x0100;
pub const DRM_MODE_ATOMIC_NONBLOCK: u32 = 0x0200;
pub const DRM_MODE_ATOMIC_ALLOW_MODESET: u32 = 0x0400;
pub const MAX_COMPLETION_TIMEOUT_MILLIS: u32 = 5_000;
pub const MAX_BUFFER_SIZE_CEILING: u64 = (MAX_FRAME_BYTES as u64) * 2;

const DUMB_BUFFER_BITS_PER_PIXEL: u32 = 32;
const REAL_ATOMIC_FLAGS: AtomicFlags =
    AtomicFlags(DRM_MODE_ATOMIC_NONBLOCK | DRM_MODE_ATOMIC_ALLOW_MODESET);
const TEST_ONLY_ATOMIC_FLAGS: AtomicFlags =
    AtomicFlags(DRM_MODE_ATOMIC_TEST_ONLY | DRM_MODE_ATOMIC_ALLOW_MODESET);

macro_rules! kernel_id {
    ($name:ident) => {
        #[derive(Clone, Copy, Debug, PartialEq, Eq, PartialOrd, Ord)]
        pub struct $name(u32);

        impl $name {
            pub const fn from_kernel(value: u32) -> Self {
                Self(value)
            }

            pub const fn get(self) -> u32 {
                self.0
            }
        }
    };
}

kernel_id!(DumbHandle);
kernel_id!(FramebufferId);
kernel_id!(ModeBlobId);

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct CompletionSlot(u64);

impl CompletionSlot {
    pub const fn new(value: u64) -> Result<Self, CompletionSlotError> {
        if value == 0 {
            Err(CompletionSlotError::Zero)
        } else {
            Ok(Self(value))
        }
    }

    pub const fn get(self) -> u64 {
        self.0
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum CompletionSlotError {
    Zero,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct RoutePins {
    connector_id: u32,
    crtc_id: u32,
    plane_id: u32,
    width: u32,
    height: u32,
}

impl RoutePins {
    pub fn new(
        connector_id: u32,
        crtc_id: u32,
        plane_id: u32,
        width: u32,
        height: u32,
    ) -> Result<Self, ProfileError> {
        DrmConfig::new(connector_id, crtc_id, plane_id, width, height)
            .map_err(ProfileError::DrmConfig)?;
        if connector_id == crtc_id || connector_id == plane_id || crtc_id == plane_id {
            return Err(ProfileError::DuplicateRouteObjectId);
        }
        Ok(Self {
            connector_id,
            crtc_id,
            plane_id,
            width,
            height,
        })
    }

    pub const fn connector_id(self) -> u32 {
        self.connector_id
    }

    pub const fn crtc_id(self) -> u32 {
        self.crtc_id
    }

    pub const fn plane_id(self) -> u32 {
        self.plane_id
    }

    pub const fn width(self) -> u32 {
        self.width
    }

    pub const fn height(self) -> u32 {
        self.height
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct CanonicalMode([u8; DRM_MODE_MODEINFO_LEN]);

impl CanonicalMode {
    pub fn from_bytes(bytes: [u8; DRM_MODE_MODEINFO_LEN]) -> Result<Self, ProfileError> {
        Self::try_from_slice(&bytes)
    }

    pub fn try_from_slice(bytes: &[u8]) -> Result<Self, ProfileError> {
        let bytes: [u8; DRM_MODE_MODEINFO_LEN] =
            bytes.try_into().map_err(|_| ProfileError::ModeLength {
                actual: bytes.len(),
                expected: DRM_MODE_MODEINFO_LEN,
            })?;
        let mode = Self(bytes);
        mode.validate()?;
        Ok(mode)
    }

    pub const fn bytes(self) -> [u8; DRM_MODE_MODEINFO_LEN] {
        self.0
    }

    pub fn clock(self) -> u32 {
        read_u32(&self.0, 0)
    }

    pub fn hdisplay(self) -> u16 {
        read_u16(&self.0, 4)
    }

    pub fn hsync_start(self) -> u16 {
        read_u16(&self.0, 6)
    }

    pub fn hsync_end(self) -> u16 {
        read_u16(&self.0, 8)
    }

    pub fn htotal(self) -> u16 {
        read_u16(&self.0, 10)
    }

    pub fn hskew(self) -> u16 {
        read_u16(&self.0, 12)
    }

    pub fn vdisplay(self) -> u16 {
        read_u16(&self.0, 14)
    }

    pub fn vsync_start(self) -> u16 {
        read_u16(&self.0, 16)
    }

    pub fn vsync_end(self) -> u16 {
        read_u16(&self.0, 18)
    }

    pub fn vtotal(self) -> u16 {
        read_u16(&self.0, 20)
    }

    pub fn vscan(self) -> u16 {
        read_u16(&self.0, 22)
    }

    pub fn vrefresh(self) -> u32 {
        read_u32(&self.0, 24)
    }

    pub fn flags(self) -> u32 {
        read_u32(&self.0, 28)
    }

    pub fn mode_type(self) -> u32 {
        read_u32(&self.0, 32)
    }

    pub fn name_bytes(&self) -> &[u8] {
        let name = &self.0[36..68];
        let nul = name
            .iter()
            .position(|byte| *byte == 0)
            .expect("validated mode name is NUL terminated");
        &name[..nul]
    }

    fn validate(&self) -> Result<(), ProfileError> {
        validate_nonzero_mode_field("clock", u64::from(self.clock()))?;
        validate_nonzero_mode_field("hdisplay", u64::from(self.hdisplay()))?;
        validate_nonzero_mode_field("vdisplay", u64::from(self.vdisplay()))?;
        validate_nonzero_mode_field("vrefresh", u64::from(self.vrefresh()))?;
        if !(self.hdisplay() <= self.hsync_start()
            && self.hsync_start() < self.hsync_end()
            && self.hsync_end() <= self.htotal())
        {
            return Err(ProfileError::ModeHorizontalRange);
        }
        if !(self.vdisplay() <= self.vsync_start()
            && self.vsync_start() < self.vsync_end()
            && self.vsync_end() <= self.vtotal())
        {
            return Err(ProfileError::ModeVerticalRange);
        }

        let name = &self.0[36..68];
        let nul = name
            .iter()
            .position(|byte| *byte == 0)
            .ok_or(ProfileError::ModeNameNotTerminated)?;
        if nul == 0 {
            return Err(ProfileError::ModeNameEmpty);
        }
        if !name[..nul].iter().all(|byte| matches!(byte, 0x20..=0x7e)) {
            return Err(ProfileError::ModeNameNotPrintable);
        }
        if name[nul + 1..].iter().any(|byte| *byte != 0) {
            return Err(ProfileError::ModeNameTailNotZero);
        }
        Ok(())
    }
}

fn read_u16(bytes: &[u8; DRM_MODE_MODEINFO_LEN], offset: usize) -> u16 {
    u16::from_le_bytes([bytes[offset], bytes[offset + 1]])
}

fn read_u32(bytes: &[u8; DRM_MODE_MODEINFO_LEN], offset: usize) -> u32 {
    u32::from_le_bytes([
        bytes[offset],
        bytes[offset + 1],
        bytes[offset + 2],
        bytes[offset + 3],
    ])
}

fn validate_nonzero_mode_field(field: &'static str, value: u64) -> Result<(), ProfileError> {
    if value == 0 {
        Err(ProfileError::ZeroModeField { field })
    } else {
        Ok(())
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum ObjectKind {
    Connector,
    Crtc,
    Plane,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct PropertyPins {
    connector_crtc_id: u32,
    crtc_mode_id: u32,
    crtc_active: u32,
    crtc_out_fence_ptr: u32,
    plane_fb_id: u32,
    plane_crtc_id: u32,
    plane_src_x: u32,
    plane_src_y: u32,
    plane_src_w: u32,
    plane_src_h: u32,
    plane_crtc_x: u32,
    plane_crtc_y: u32,
    plane_crtc_w: u32,
    plane_crtc_h: u32,
}

impl PropertyPins {
    /// Construct the 13 admitted core property IDs plus OUT_FENCE_PTR.
    ///
    /// `crtc` is `[MODE_ID, ACTIVE, OUT_FENCE_PTR]`. `plane` is
    /// `[FB_ID, CRTC_ID, SRC_X, SRC_Y, SRC_W, SRC_H, CRTC_X, CRTC_Y,
    /// CRTC_W, CRTC_H]`.
    pub fn new(
        connector_crtc_id: u32,
        crtc: [u32; 3],
        plane: [u32; 10],
    ) -> Result<Self, ProfileError> {
        validate_property_ids(ObjectKind::Connector, &[connector_crtc_id])?;
        validate_property_ids(ObjectKind::Crtc, &crtc)?;
        validate_property_ids(ObjectKind::Plane, &plane)?;
        Ok(Self {
            connector_crtc_id,
            crtc_mode_id: crtc[0],
            crtc_active: crtc[1],
            crtc_out_fence_ptr: crtc[2],
            plane_fb_id: plane[0],
            plane_crtc_id: plane[1],
            plane_src_x: plane[2],
            plane_src_y: plane[3],
            plane_src_w: plane[4],
            plane_src_h: plane[5],
            plane_crtc_x: plane[6],
            plane_crtc_y: plane[7],
            plane_crtc_w: plane[8],
            plane_crtc_h: plane[9],
        })
    }

    pub const fn connector(self) -> [u32; 1] {
        [self.connector_crtc_id]
    }

    pub const fn crtc(self) -> [u32; 3] {
        [self.crtc_mode_id, self.crtc_active, self.crtc_out_fence_ptr]
    }

    pub const fn plane(self) -> [u32; 10] {
        [
            self.plane_fb_id,
            self.plane_crtc_id,
            self.plane_src_x,
            self.plane_src_y,
            self.plane_src_w,
            self.plane_src_h,
            self.plane_crtc_x,
            self.plane_crtc_y,
            self.plane_crtc_w,
            self.plane_crtc_h,
        ]
    }
}

fn validate_property_ids(object: ObjectKind, ids: &[u32]) -> Result<(), ProfileError> {
    let mut seen = BTreeSet::new();
    for (index, id) in ids.iter().copied().enumerate() {
        if id == 0 {
            return Err(ProfileError::ZeroPropertyId { object, index });
        }
        if !seen.insert(id) {
            return Err(ProfileError::DuplicatePropertyId { object, id });
        }
    }
    Ok(())
}

/// Bounded OUT_FENCE_PTR completion admitted by the immutable device profile.
///
/// A matching, signaled fence receipt proves only that the kernel completed
/// the submitted transaction for the pinned CRTC. It does not by itself prove
/// physical scanout, panel liveness, or visible pixels; those remain attended
/// device evidence.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum CompletionPolicy {
    OutFence { timeout_millis: u32 },
}

impl CompletionPolicy {
    pub fn out_fence(timeout_millis: u32) -> Result<Self, ProfileError> {
        if timeout_millis == 0 || timeout_millis > MAX_COMPLETION_TIMEOUT_MILLIS {
            return Err(ProfileError::InvalidCompletionTimeout {
                timeout_millis,
                max_timeout_millis: MAX_COMPLETION_TIMEOUT_MILLIS,
            });
        }
        Ok(Self::OutFence { timeout_millis })
    }

    pub const fn timeout_millis(self) -> u32 {
        match self {
            Self::OutFence { timeout_millis } => timeout_millis,
        }
    }
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct KernelAttestation {
    route: RoutePins,
    mode: CanonicalMode,
    properties: PropertyPins,
    format: u32,
    modifier: u64,
}

impl KernelAttestation {
    pub const fn new(
        route: RoutePins,
        mode: CanonicalMode,
        properties: PropertyPins,
        format: u32,
        modifier: u64,
    ) -> Self {
        Self {
            route,
            mode,
            properties,
            format,
            modifier,
        }
    }

    pub const fn route(&self) -> RoutePins {
        self.route
    }

    pub const fn mode(&self) -> CanonicalMode {
        self.mode
    }

    pub const fn properties(&self) -> PropertyPins {
        self.properties
    }

    pub const fn format(&self) -> u32 {
        self.format
    }

    pub const fn modifier(&self) -> u64 {
        self.modifier
    }
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct PinnedProfile {
    route: RoutePins,
    mode: CanonicalMode,
    properties: PropertyPins,
    buffer_size_ceiling: u64,
    completion: CompletionPolicy,
}

impl PinnedProfile {
    pub fn new(
        route: RoutePins,
        mode: CanonicalMode,
        properties: PropertyPins,
        buffer_size_ceiling: u64,
        completion: CompletionPolicy,
    ) -> Result<Self, ProfileError> {
        let mode_width = u32::from(mode.hdisplay());
        let mode_height = u32::from(mode.vdisplay());
        if mode_width != route.width || mode_height != route.height {
            return Err(ProfileError::ModeDimensions {
                pinned_width: route.width,
                pinned_height: route.height,
                mode_hdisplay: mode_width,
                mode_vdisplay: mode_height,
            });
        }
        let tight_size = u64::from(route.width)
            .checked_mul(u64::from(route.height))
            .and_then(|pixels| pixels.checked_mul(4))
            .ok_or(ProfileError::BufferSizeOverflow)?;
        if buffer_size_ceiling < tight_size || buffer_size_ceiling > MAX_BUFFER_SIZE_CEILING {
            return Err(ProfileError::InvalidBufferSizeCeiling {
                ceiling: buffer_size_ceiling,
                minimum: tight_size,
                maximum: MAX_BUFFER_SIZE_CEILING,
            });
        }
        Ok(Self {
            route,
            mode,
            properties,
            buffer_size_ceiling,
            completion,
        })
    }

    pub const fn route(&self) -> RoutePins {
        self.route
    }

    pub const fn mode(&self) -> CanonicalMode {
        self.mode
    }

    pub const fn properties(&self) -> PropertyPins {
        self.properties
    }

    pub const fn buffer_size_ceiling(&self) -> u64 {
        self.buffer_size_ceiling
    }

    pub const fn completion(&self) -> CompletionPolicy {
        self.completion
    }

    pub fn expected_attestation(&self) -> KernelAttestation {
        KernelAttestation::new(
            self.route,
            self.mode,
            self.properties,
            DRM_FORMAT_XRGB8888,
            DRM_FORMAT_MOD_LINEAR,
        )
    }
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub enum ProfileError {
    DrmConfig(ConfigError),
    DuplicateRouteObjectId,
    ModeLength {
        actual: usize,
        expected: usize,
    },
    ZeroModeField {
        field: &'static str,
    },
    ModeHorizontalRange,
    ModeVerticalRange,
    ModeNameNotTerminated,
    ModeNameEmpty,
    ModeNameNotPrintable,
    ModeNameTailNotZero,
    ZeroPropertyId {
        object: ObjectKind,
        index: usize,
    },
    DuplicatePropertyId {
        object: ObjectKind,
        id: u32,
    },
    ModeDimensions {
        pinned_width: u32,
        pinned_height: u32,
        mode_hdisplay: u32,
        mode_vdisplay: u32,
    },
    BufferSizeOverflow,
    InvalidBufferSizeCeiling {
        ceiling: u64,
        minimum: u64,
        maximum: u64,
    },
    InvalidCompletionTimeout {
        timeout_millis: u32,
        max_timeout_millis: u32,
    },
}

impl fmt::Display for ProfileError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::DrmConfig(error) => write!(f, "{error}"),
            Self::DuplicateRouteObjectId => {
                write!(f, "connector, CRTC, and plane IDs must be distinct")
            }
            Self::ModeLength { actual, expected } => {
                write!(
                    f,
                    "DRM mode has {actual} bytes, expected exactly {expected}"
                )
            }
            Self::ZeroModeField { field } => {
                write!(f, "DRM mode field {field} must be nonzero")
            }
            Self::ModeHorizontalRange => {
                write!(
                    f,
                    "DRM mode horizontal sync fields are outside admitted ranges"
                )
            }
            Self::ModeVerticalRange => {
                write!(
                    f,
                    "DRM mode vertical sync fields are outside admitted ranges"
                )
            }
            Self::ModeNameNotTerminated => write!(f, "DRM mode name is not NUL terminated"),
            Self::ModeNameEmpty => write!(f, "DRM mode name is empty"),
            Self::ModeNameNotPrintable => {
                write!(f, "DRM mode name contains non-printable bytes")
            }
            Self::ModeNameTailNotZero => {
                write!(f, "DRM mode name has nonzero bytes after its terminator")
            }
            Self::ZeroPropertyId { object, index } => {
                write!(f, "{object:?} property ID at index {index} is zero")
            }
            Self::DuplicatePropertyId { object, id } => {
                write!(f, "{object:?} property ID {id} is duplicated")
            }
            Self::ModeDimensions {
                pinned_width,
                pinned_height,
                mode_hdisplay,
                mode_vdisplay,
            } => write!(
                f,
                "canonical mode is {mode_hdisplay}x{mode_vdisplay}, not pinned \
                 {pinned_width}x{pinned_height}"
            ),
            Self::BufferSizeOverflow => write!(f, "pinned DRM buffer size overflows"),
            Self::InvalidBufferSizeCeiling {
                ceiling,
                minimum,
                maximum,
            } => write!(
                f,
                "DRM buffer ceiling {ceiling} is outside admitted range {minimum}..={maximum}"
            ),
            Self::InvalidCompletionTimeout {
                timeout_millis,
                max_timeout_millis,
            } => write!(
                f,
                "completion timeout {timeout_millis}ms is outside 1..={max_timeout_millis}ms"
            ),
        }
    }
}

impl Error for ProfileError {}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum ClientCapability {
    Atomic,
    UniversalPlanes,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct CreateDumbRequest {
    pub width: u32,
    pub height: u32,
    pub bits_per_pixel: u32,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct DumbBufferAllocation {
    pub handle: DumbHandle,
    pub pitch: u32,
    pub size: u64,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct AddFramebuffer2Request {
    pub width: u32,
    pub height: u32,
    pub format: u32,
    pub handle: DumbHandle,
    pub pitch: u32,
    pub offset: u32,
    pub modifier: u64,
    pub flags: u32,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct MapDumbRequest {
    pub handle: DumbHandle,
    pub size: u64,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct AtomicFlags(u32);

impl AtomicFlags {
    pub const fn bits(self) -> u32 {
        self.0
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum AtomicTemplate {
    Preflight { buffer_index: usize },
    InitialModeset,
    PinnedFullUpdate,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum AtomicValue {
    Object(u32),
    Framebuffer(FramebufferId),
    Blob(ModeBlobId),
    Boolean(bool),
    /// Symbolic OUT_FENCE_PTR slot, never a raw property value or address.
    CompletionSlot(CompletionSlot),
    Fixed16_16(u32),
    Signed(i32),
    Unsigned(u32),
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct AtomicProperty {
    property_id: u32,
    value: AtomicValue,
}

impl AtomicProperty {
    pub const fn property_id(self) -> u32 {
        self.property_id
    }

    pub const fn value(self) -> AtomicValue {
        self.value
    }
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct AtomicObject {
    object: ObjectKind,
    object_id: u32,
    properties: Vec<AtomicProperty>,
}

impl AtomicObject {
    pub const fn object(&self) -> ObjectKind {
        self.object
    }

    pub const fn object_id(&self) -> u32 {
        self.object_id
    }

    pub fn properties(&self) -> &[AtomicProperty] {
        &self.properties
    }
}

/// Owned, pointer-free representation of one exact atomic request.
///
/// `completion_slot` is `None` only for this profile's TEST_ONLY request, which
/// omits OUT_FENCE_PTR entirely. A real request has exactly one symbolic slot
/// and matching [`AtomicValue::CompletionSlot`]. A raw adapter must translate
/// that value into adapter-owned writable OUT_FENCE_PTR storage; the numeric
/// slot must never be submitted as an address or raw property value.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct OwnedAtomicRequest {
    template: AtomicTemplate,
    flags: AtomicFlags,
    objects: Vec<AtomicObject>,
    completion_slot: Option<CompletionSlot>,
}

impl OwnedAtomicRequest {
    pub const fn template(&self) -> AtomicTemplate {
        self.template
    }

    pub const fn flags(&self) -> AtomicFlags {
        self.flags
    }

    pub fn objects(&self) -> &[AtomicObject] {
        &self.objects
    }

    pub const fn completion_slot(&self) -> Option<CompletionSlot> {
        self.completion_slot
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct FenceReceipt {
    pub slot: CompletionSlot,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct OutFenceWait {
    pub receipt: FenceReceipt,
    pub timeout_millis: u32,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct OutFenceCompletion {
    pub slot: CompletionSlot,
}

/// Safe broker boundary implemented by a separately reviewed raw Linux owner.
///
/// There is intentionally no method for opening a node, discovering or
/// substituting objects, legacy `ADDFB`, blocking completion, retry, or
/// fallback. `Mapping` must expose exactly the bytes mapped for its allocation.
/// A future raw adapter owns all `unsafe`, fd, ioctl, and mapping mechanics and
/// must make every consuming cleanup method honest. `close_owner` is terminal:
/// after it returns, including on `Err`, the implementation must retain no
/// usable fd, DRM-master authority, or kernel-facing operation path.
///
/// `atomic_test_only` accepts this reviewed profile only when the request has
/// no completion slot and no OUT_FENCE_PTR property. It must not allocate or
/// return a fence.
///
/// `atomic_commit` submits exactly one atomic ioctl. It must never retry that
/// ioctl, including after `EINTR` or any other ambiguous result. For the one
/// symbolic completion slot, the adapter owns one writable `i32` initialized
/// to `-1`, substitutes its address only while building the raw request, and
/// admits exactly one nonnegative CLOEXEC fence fd. The slot must not already
/// have a pending fence. Every error or ambiguous submit result closes any fd
/// written into the cell and leaves no pending receipt.
///
/// `wait_out_fence` uses a bounded monotonic deadline. A raw poll succeeds only
/// with `POLLIN`; `POLLERR`, `POLLHUP`, or `POLLNVAL` is fatal even when
/// combined with `POLLIN`. An interrupted wait may resume only with the
/// remaining deadline and must never resubmit the atomic ioctl. The adapter
/// closes and removes the pending fence on success, error, or timeout.
/// `close_owner` likewise closes all still-pending fences before terminally
/// closing the DRM owner.
///
/// @ref LLP 0137#interface-and-isolation-contract — the Expose broker retains
/// DRM master and constructs, validates, and submits every KMS operation.
pub trait KernelDrm {
    type Error;
    type Mapping: AsRef<[u8]> + AsMut<[u8]>;

    fn attest(&mut self, expected: &KernelAttestation) -> Result<KernelAttestation, Self::Error>;
    fn set_master(&mut self) -> Result<(), Self::Error>;
    fn enable_client_capability(&mut self, capability: ClientCapability)
        -> Result<(), Self::Error>;
    fn create_dumb(
        &mut self,
        request: CreateDumbRequest,
    ) -> Result<DumbBufferAllocation, Self::Error>;
    fn add_framebuffer2(
        &mut self,
        request: AddFramebuffer2Request,
    ) -> Result<FramebufferId, Self::Error>;
    fn map_dumb(&mut self, request: MapDumbRequest) -> Result<Self::Mapping, Self::Error>;
    fn create_mode_blob(&mut self, mode: CanonicalMode) -> Result<ModeBlobId, Self::Error>;
    fn atomic_test_only(&mut self, request: &OwnedAtomicRequest) -> Result<(), Self::Error>;
    fn atomic_commit(&mut self, request: &OwnedAtomicRequest) -> Result<FenceReceipt, Self::Error>;
    fn wait_out_fence(&mut self, wait: OutFenceWait) -> Result<OutFenceCompletion, Self::Error>;

    fn destroy_mode_blob(&mut self, blob: ModeBlobId) -> Result<(), Self::Error>;
    fn unmap_dumb(&mut self, mapping: Self::Mapping) -> Result<(), Self::Error>;
    fn remove_framebuffer(&mut self, framebuffer: FramebufferId) -> Result<(), Self::Error>;
    fn destroy_dumb(&mut self, handle: DumbHandle) -> Result<(), Self::Error>;
    fn close_owner(&mut self) -> Result<(), Self::Error>;
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum KernelStage {
    Attest,
    SetMaster,
    EnableAtomic,
    EnableUniversalPlanes,
    CreateDumb { buffer_index: usize },
    AddFramebuffer2 { buffer_index: usize },
    MapDumb { buffer_index: usize },
    CreateModeBlob,
    TestOnly { buffer_index: usize },
    AtomicCommit,
    WaitOutFence,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum BufferValidationError {
    ZeroHandle {
        buffer_index: usize,
    },
    DuplicateHandle {
        buffer_index: usize,
        handle: u32,
    },
    PitchTooSmall {
        buffer_index: usize,
        pitch: u32,
        minimum: u32,
    },
    SizeTooSmall {
        buffer_index: usize,
        size: u64,
        minimum: u64,
    },
    SizeAboveCeiling {
        buffer_index: usize,
        size: u64,
        ceiling: u64,
    },
    SizeNotAddressable {
        buffer_index: usize,
        size: u64,
    },
    ZeroFramebuffer {
        buffer_index: usize,
    },
    DuplicateFramebuffer {
        buffer_index: usize,
        framebuffer: u32,
    },
    MappingLength {
        buffer_index: usize,
        expected: usize,
        actual: usize,
    },
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum RequestValidationError {
    Connector { expected: u32, actual: u32 },
    Crtc { expected: u32, actual: u32 },
    Plane { expected: u32, actual: u32 },
    Width { expected: u32, actual: u32 },
    Height { expected: u32, actual: u32 },
    SourceWidth { expected: u32, actual: u32 },
    SourceHeight { expected: u32, actual: u32 },
    SourceFormat { expected: u32, actual: u32 },
}

#[derive(Debug, PartialEq, Eq)]
pub enum SessionError<E> {
    AcquisitionAlreadyAttempted,
    NotReady,
    Poisoned,
    Closed,
    AttestationMismatch,
    Kernel {
        stage: KernelStage,
        error: E,
    },
    Buffer(BufferValidationError),
    ZeroModeBlob,
    Request(RequestValidationError),
    BufferCopy(BufferCopyError),
    CompletionSlotExhausted,
    FrameCountExhausted,
    FenceReceiptMismatch {
        expected: CompletionSlot,
        actual: CompletionSlot,
    },
    CompletionMismatch {
        expected: CompletionSlot,
        actual: CompletionSlot,
    },
}

impl<E: fmt::Display> fmt::Display for SessionError<E> {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::AcquisitionAlreadyAttempted => {
                write!(f, "DRM session acquisition may be attempted only once")
            }
            Self::NotReady => write!(f, "DRM session has not completed acquisition"),
            Self::Poisoned => write!(f, "DRM session is poisoned"),
            Self::Closed => write!(f, "DRM session owner is closed"),
            Self::AttestationMismatch => write!(f, "kernel DRM attestation does not match pins"),
            Self::Kernel { stage, error } => {
                write!(f, "kernel DRM stage {stage:?} failed: {error}")
            }
            Self::Buffer(error) => write!(f, "kernel DRM buffer is invalid: {error:?}"),
            Self::ZeroModeBlob => write!(f, "kernel returned a zero mode-blob ID"),
            Self::Request(error) => write!(f, "atomic present request mismatch: {error:?}"),
            Self::BufferCopy(error) => write!(f, "DRM buffer staging failed: {error}"),
            Self::CompletionSlotExhausted => write!(f, "DRM completion-slot space exhausted"),
            Self::FrameCountExhausted => write!(f, "DRM presented-frame count exhausted"),
            Self::FenceReceiptMismatch { expected, actual } => write!(
                f,
                "OUT_FENCE_PTR receipt mismatch: expected slot {}, got slot {}",
                expected.get(),
                actual.get()
            ),
            Self::CompletionMismatch { expected, actual } => write!(
                f,
                "out-fence completion mismatch: expected slot {}, got slot {}",
                expected.get(),
                actual.get()
            ),
        }
    }
}

impl<E: Error + 'static> Error for SessionError<E> {
    fn source(&self) -> Option<&(dyn Error + 'static)> {
        match self {
            Self::Kernel { error, .. } => Some(error),
            Self::BufferCopy(error) => Some(error),
            _ => None,
        }
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum SessionStatus {
    New,
    Acquiring,
    Ready,
    Poisoned,
    Closed,
}

struct BufferResource<M> {
    allocation: DumbBufferAllocation,
    framebuffer: Option<FramebufferId>,
    mapping: Option<M>,
}

/// One persistent, exact-profile DRM session.
///
/// Acquisition is one-shot. Any acquisition or presentation failure passes
/// through `Poisoned`, performs terminal cleanup, and closes the owner. A valid
/// presentation marks the session poisoned before staging the inactive mapping
/// and returns to `Ready` only after the exact bounded out-fence completion.
///
/// Callers should invoke [`DrmSession::shutdown`] so cleanup errors are
/// observable. `Drop` invokes the same idempotent cleanup only as a best-effort
/// containment path; a future raw adapter must also make its mapping/fd
/// destructors safe if explicit cleanup itself reports an error.
///
/// @ref LLP 0151#credited-pixel-boundary — this session admits only native
/// Exact/Expose XR24 content on the pre-attested Linux DRM/KMS route.
pub struct DrmSession<K: KernelDrm> {
    profile: PinnedProfile,
    kernel: K,
    state: SessionStatus,
    buffers: Vec<BufferResource<K::Mapping>>,
    mode_blob: Option<ModeBlobId>,
    front_buffer: Option<usize>,
    presented_frames: u64,
    next_completion_slot: u64,
    owner_closed: bool,
    cleanup_failures: Vec<CleanupFailure<K::Error>>,
}

impl<K: KernelDrm> DrmSession<K> {
    pub const fn new(profile: PinnedProfile, kernel: K) -> Self {
        Self {
            profile,
            kernel,
            state: SessionStatus::New,
            buffers: Vec::new(),
            mode_blob: None,
            front_buffer: None,
            presented_frames: 0,
            next_completion_slot: 1,
            owner_closed: false,
            cleanup_failures: Vec::new(),
        }
    }

    pub const fn profile(&self) -> &PinnedProfile {
        &self.profile
    }

    pub const fn status(&self) -> SessionStatus {
        self.state
    }

    pub const fn front_buffer_index(&self) -> Option<usize> {
        self.front_buffer
    }

    pub const fn presented_frames(&self) -> u64 {
        self.presented_frames
    }

    pub fn cleanup_failures(&self) -> &[CleanupFailure<K::Error>] {
        &self.cleanup_failures
    }

    /// Read-only access to proof artifacts retained by the injected raw owner.
    pub const fn kernel(&self) -> &K {
        &self.kernel
    }

    /// Mutable access for an owner-specific, post-presentation proof operation.
    pub const fn kernel_mut(&mut self) -> &mut K {
        &mut self.kernel
    }

    fn acquire(&mut self) -> Result<(), SessionError<K::Error>> {
        if self.state != SessionStatus::New {
            let error = match self.state {
                SessionStatus::Poisoned => SessionError::Poisoned,
                SessionStatus::Closed => SessionError::Closed,
                _ => SessionError::AcquisitionAlreadyAttempted,
            };
            if self.state != SessionStatus::Closed {
                self.state = SessionStatus::Poisoned;
                let _ = self.shutdown();
            }
            return Err(error);
        }
        self.state = SessionStatus::Acquiring;
        match self.acquire_inner() {
            Ok(()) => {
                self.state = SessionStatus::Ready;
                Ok(())
            }
            Err(error) => {
                self.state = SessionStatus::Poisoned;
                let _ = self.shutdown();
                Err(error)
            }
        }
    }

    fn acquire_inner(&mut self) -> Result<(), SessionError<K::Error>> {
        let expected = self.profile.expected_attestation();
        let actual = self
            .kernel
            .attest(&expected)
            .map_err(|error| SessionError::Kernel {
                stage: KernelStage::Attest,
                error,
            })?;
        if actual != expected {
            return Err(SessionError::AttestationMismatch);
        }

        self.kernel
            .set_master()
            .map_err(|error| SessionError::Kernel {
                stage: KernelStage::SetMaster,
                error,
            })?;
        self.kernel
            .enable_client_capability(ClientCapability::Atomic)
            .map_err(|error| SessionError::Kernel {
                stage: KernelStage::EnableAtomic,
                error,
            })?;
        self.kernel
            .enable_client_capability(ClientCapability::UniversalPlanes)
            .map_err(|error| SessionError::Kernel {
                stage: KernelStage::EnableUniversalPlanes,
                error,
            })?;

        self.allocate_buffer(0)?;
        self.allocate_buffer(1)?;

        let blob = self
            .kernel
            .create_mode_blob(self.profile.mode)
            .map_err(|error| SessionError::Kernel {
                stage: KernelStage::CreateModeBlob,
                error,
            })?;
        self.mode_blob = Some(blob);
        if blob.get() == 0 {
            return Err(SessionError::ZeroModeBlob);
        }

        // N-CLEAR evidence does not admit a generic plane-only update. Both
        // framebuffer-specific, full connector/CRTC/plane requests are tested
        // once while acquiring; no present call gets a hidden TEST_ONLY ioctl.
        //
        // @ref LLP 0137#interface-and-isolation-contract — the broker validates
        // the complete typed operation before it can submit a real commit.
        for buffer_index in 0..2 {
            let framebuffer = self.framebuffer(buffer_index)?;
            let request = full_atomic_request(
                &self.profile,
                blob,
                framebuffer,
                AtomicTemplate::Preflight { buffer_index },
                TEST_ONLY_ATOMIC_FLAGS,
                None,
            );
            self.kernel
                .atomic_test_only(&request)
                .map_err(|error| SessionError::Kernel {
                    stage: KernelStage::TestOnly { buffer_index },
                    error,
                })?;
        }
        Ok(())
    }

    fn allocate_buffer(&mut self, buffer_index: usize) -> Result<(), SessionError<K::Error>> {
        let route = self.profile.route;
        let create = CreateDumbRequest {
            width: route.width,
            height: route.height,
            bits_per_pixel: DUMB_BUFFER_BITS_PER_PIXEL,
        };
        let allocation = self
            .kernel
            .create_dumb(create)
            .map_err(|error| SessionError::Kernel {
                stage: KernelStage::CreateDumb { buffer_index },
                error,
            })?;

        let duplicate_handle = self
            .buffers
            .iter()
            .any(|buffer| buffer.allocation.handle == allocation.handle);
        self.buffers.push(BufferResource {
            allocation,
            framebuffer: None,
            mapping: None,
        });

        if allocation.handle.get() == 0 {
            return Err(SessionError::Buffer(BufferValidationError::ZeroHandle {
                buffer_index,
            }));
        }
        if duplicate_handle {
            return Err(SessionError::Buffer(
                BufferValidationError::DuplicateHandle {
                    buffer_index,
                    handle: allocation.handle.get(),
                },
            ));
        }

        let minimum_pitch = route.width.checked_mul(4).ok_or(SessionError::Buffer(
            BufferValidationError::PitchTooSmall {
                buffer_index,
                pitch: allocation.pitch,
                minimum: u32::MAX,
            },
        ))?;
        if allocation.pitch < minimum_pitch {
            return Err(SessionError::Buffer(BufferValidationError::PitchTooSmall {
                buffer_index,
                pitch: allocation.pitch,
                minimum: minimum_pitch,
            }));
        }
        let minimum_size = u64::from(allocation.pitch)
            .checked_mul(u64::from(route.height))
            .ok_or(SessionError::Buffer(BufferValidationError::SizeTooSmall {
                buffer_index,
                size: allocation.size,
                minimum: u64::MAX,
            }))?;
        if allocation.size < minimum_size {
            return Err(SessionError::Buffer(BufferValidationError::SizeTooSmall {
                buffer_index,
                size: allocation.size,
                minimum: minimum_size,
            }));
        }
        if allocation.size > self.profile.buffer_size_ceiling {
            return Err(SessionError::Buffer(
                BufferValidationError::SizeAboveCeiling {
                    buffer_index,
                    size: allocation.size,
                    ceiling: self.profile.buffer_size_ceiling,
                },
            ));
        }
        let allocation_len = usize::try_from(allocation.size).map_err(|_| {
            SessionError::Buffer(BufferValidationError::SizeNotAddressable {
                buffer_index,
                size: allocation.size,
            })
        })?;

        let mapping = self
            .kernel
            .map_dumb(MapDumbRequest {
                handle: allocation.handle,
                size: allocation.size,
            })
            .map_err(|error| SessionError::Kernel {
                stage: KernelStage::MapDumb { buffer_index },
                error,
            })?;
        let actual_len = mapping.as_ref().len();
        self.buffers[buffer_index].mapping = Some(mapping);
        if actual_len != allocation_len {
            return Err(SessionError::Buffer(BufferValidationError::MappingLength {
                buffer_index,
                expected: allocation_len,
                actual: actual_len,
            }));
        }

        let add = AddFramebuffer2Request {
            width: route.width,
            height: route.height,
            format: DRM_FORMAT_XRGB8888,
            handle: allocation.handle,
            pitch: allocation.pitch,
            offset: 0,
            modifier: DRM_FORMAT_MOD_LINEAR,
            flags: 0,
        };
        let framebuffer =
            self.kernel
                .add_framebuffer2(add)
                .map_err(|error| SessionError::Kernel {
                    stage: KernelStage::AddFramebuffer2 { buffer_index },
                    error,
                })?;
        self.buffers[buffer_index].framebuffer = Some(framebuffer);
        if framebuffer.get() == 0 {
            return Err(SessionError::Buffer(
                BufferValidationError::ZeroFramebuffer { buffer_index },
            ));
        }
        if self.buffers[..buffer_index]
            .iter()
            .any(|buffer| buffer.framebuffer == Some(framebuffer))
        {
            return Err(SessionError::Buffer(
                BufferValidationError::DuplicateFramebuffer {
                    buffer_index,
                    framebuffer: framebuffer.get(),
                },
            ));
        }
        Ok(())
    }

    fn framebuffer(&self, buffer_index: usize) -> Result<FramebufferId, SessionError<K::Error>> {
        self.buffers
            .get(buffer_index)
            .and_then(|buffer| buffer.framebuffer)
            .ok_or(SessionError::NotReady)
    }

    fn validate_present_request(
        &self,
        request: &AtomicPresentRequest<'_>,
    ) -> Result<(), RequestValidationError> {
        let route = self.profile.route;
        if request.connector_id != route.connector_id {
            return Err(RequestValidationError::Connector {
                expected: route.connector_id,
                actual: request.connector_id,
            });
        }
        if request.crtc_id != route.crtc_id {
            return Err(RequestValidationError::Crtc {
                expected: route.crtc_id,
                actual: request.crtc_id,
            });
        }
        if request.plane_id != route.plane_id {
            return Err(RequestValidationError::Plane {
                expected: route.plane_id,
                actual: request.plane_id,
            });
        }
        if request.mode_width != route.width {
            return Err(RequestValidationError::Width {
                expected: route.width,
                actual: request.mode_width,
            });
        }
        if request.mode_height != route.height {
            return Err(RequestValidationError::Height {
                expected: route.height,
                actual: request.mode_height,
            });
        }
        if request.source.width() != route.width {
            return Err(RequestValidationError::SourceWidth {
                expected: route.width,
                actual: request.source.width(),
            });
        }
        if request.source.height() != route.height {
            return Err(RequestValidationError::SourceHeight {
                expected: route.height,
                actual: request.source.height(),
            });
        }
        if request.source.format() != DRM_FORMAT_XRGB8888 {
            return Err(RequestValidationError::SourceFormat {
                expected: DRM_FORMAT_XRGB8888,
                actual: request.source.format(),
            });
        }
        Ok(())
    }

    fn present_inner(
        &mut self,
        request: AtomicPresentRequest<'_>,
    ) -> Result<(), SessionError<K::Error>> {
        let buffer_index = self.front_buffer.map_or(0, |front| 1 - front);
        let framebuffer = self.framebuffer(buffer_index)?;
        let blob = self.mode_blob.ok_or(SessionError::NotReady)?;
        let completion_slot = CompletionSlot::new(self.next_completion_slot)
            .map_err(|_| SessionError::CompletionSlotExhausted)?;
        let next_completion_slot = self
            .next_completion_slot
            .checked_add(1)
            .ok_or(SessionError::CompletionSlotExhausted)?;
        let next_frame_count = self
            .presented_frames
            .checked_add(1)
            .ok_or(SessionError::FrameCountExhausted)?;

        let buffer = &mut self.buffers[buffer_index];
        let mapping = buffer.mapping.as_mut().ok_or(SessionError::NotReady)?;
        copy_xrgb8888_to_drm_buffer(request.source, buffer.allocation.pitch, mapping.as_mut())
            .map_err(SessionError::BufferCopy)?;

        let template = if self.front_buffer.is_none() {
            AtomicTemplate::InitialModeset
        } else {
            AtomicTemplate::PinnedFullUpdate
        };
        let atomic = full_atomic_request(
            &self.profile,
            blob,
            framebuffer,
            template,
            REAL_ATOMIC_FLAGS,
            Some(completion_slot),
        );
        let receipt = self
            .kernel
            .atomic_commit(&atomic)
            .map_err(|error| SessionError::Kernel {
                stage: KernelStage::AtomicCommit,
                error,
            })?;
        if receipt.slot != completion_slot {
            return Err(SessionError::FenceReceiptMismatch {
                expected: completion_slot,
                actual: receipt.slot,
            });
        }

        let wait = OutFenceWait {
            receipt,
            timeout_millis: self.profile.completion.timeout_millis(),
        };
        let completion =
            self.kernel
                .wait_out_fence(wait)
                .map_err(|error| SessionError::Kernel {
                    stage: KernelStage::WaitOutFence,
                    error,
                })?;
        if completion.slot != completion_slot {
            return Err(SessionError::CompletionMismatch {
                expected: completion_slot,
                actual: completion.slot,
            });
        }

        self.front_buffer = Some(buffer_index);
        self.presented_frames = next_frame_count;
        self.next_completion_slot = next_completion_slot;
        Ok(())
    }

    /// Explicitly release every acquired resource in reverse order.
    ///
    /// Cleanup continues after individual failures, zeroes mappings before
    /// unmapping, and closes the injected fd/kernel owner exactly once and
    /// last. Repeated calls make no further kernel calls and report the same
    /// retained cleanup failures.
    pub fn shutdown(&mut self) -> Result<(), ShutdownError<'_, K::Error>> {
        if self.owner_closed {
            self.state = SessionStatus::Closed;
            return if self.cleanup_failures.is_empty() {
                Ok(())
            } else {
                Err(ShutdownError {
                    failures: &self.cleanup_failures,
                })
            };
        }
        self.state = SessionStatus::Poisoned;
        if let Some(blob) = self.mode_blob.take() {
            if blob.get() != 0 {
                if let Err(error) = self.kernel.destroy_mode_blob(blob) {
                    self.cleanup_failures.push(CleanupFailure {
                        stage: CleanupStage::DestroyModeBlob,
                        error,
                    });
                }
            }
        }

        let mut removed_framebuffers = BTreeSet::new();
        let mut destroyed_handles = BTreeSet::new();
        for (buffer_index, mut buffer) in self.buffers.drain(..).enumerate().rev() {
            if let Some(framebuffer) = buffer.framebuffer {
                if framebuffer.get() != 0 && removed_framebuffers.insert(framebuffer) {
                    if let Err(error) = self.kernel.remove_framebuffer(framebuffer) {
                        self.cleanup_failures.push(CleanupFailure {
                            stage: CleanupStage::RemoveFramebuffer { buffer_index },
                            error,
                        });
                    }
                }
            }
            if let Some(mut mapping) = buffer.mapping.take() {
                mapping.as_mut().fill(0);
                if let Err(error) = self.kernel.unmap_dumb(mapping) {
                    self.cleanup_failures.push(CleanupFailure {
                        stage: CleanupStage::UnmapDumb { buffer_index },
                        error,
                    });
                }
            }
            let handle = buffer.allocation.handle;
            if handle.get() != 0 && destroyed_handles.insert(handle) {
                if let Err(error) = self.kernel.destroy_dumb(handle) {
                    self.cleanup_failures.push(CleanupFailure {
                        stage: CleanupStage::DestroyDumb { buffer_index },
                        error,
                    });
                }
            }
        }

        if let Err(error) = self.kernel.close_owner() {
            self.cleanup_failures.push(CleanupFailure {
                stage: CleanupStage::CloseOwner,
                error,
            });
        }
        // `KernelDrm::close_owner` is terminal even when it reports an error.
        self.owner_closed = true;
        self.state = SessionStatus::Closed;

        if self.cleanup_failures.is_empty() {
            Ok(())
        } else {
            Err(ShutdownError {
                failures: &self.cleanup_failures,
            })
        }
    }
}

impl<K: KernelDrm> DrmTransport for DrmSession<K> {
    type Error = SessionError<K::Error>;

    fn acquire_master(&mut self) -> Result<(), Self::Error> {
        self.acquire()
    }

    fn commit_atomic(&mut self, request: AtomicPresentRequest<'_>) -> Result<(), Self::Error> {
        match self.state {
            SessionStatus::New | SessionStatus::Acquiring => {
                self.state = SessionStatus::Poisoned;
                let _ = self.shutdown();
                return Err(SessionError::NotReady);
            }
            SessionStatus::Poisoned => {
                let _ = self.shutdown();
                return Err(SessionError::Poisoned);
            }
            SessionStatus::Closed => return Err(SessionError::Closed),
            SessionStatus::Ready => {}
        }
        if let Err(error) = self.validate_present_request(&request) {
            self.state = SessionStatus::Poisoned;
            let _ = self.shutdown();
            return Err(SessionError::Request(error));
        }

        // Staging a mapped buffer is already an uncertain external mutation.
        // Stay poisoned unless both the single real submit and its exact,
        // bounded out-fence completion succeed. Any failure terminally closes
        // the owner before it is returned to the caller.
        self.state = SessionStatus::Poisoned;
        match self.present_inner(request) {
            Ok(()) => {
                self.state = SessionStatus::Ready;
                Ok(())
            }
            Err(error) => {
                let _ = self.shutdown();
                Err(error)
            }
        }
    }
}

impl<K: KernelDrm> Drop for DrmSession<K> {
    fn drop(&mut self) {
        let _ = self.shutdown();
    }
}

fn full_atomic_request(
    profile: &PinnedProfile,
    blob: ModeBlobId,
    framebuffer: FramebufferId,
    template: AtomicTemplate,
    flags: AtomicFlags,
    completion_slot: Option<CompletionSlot>,
) -> OwnedAtomicRequest {
    let route = profile.route;
    let properties = profile.properties;
    let connector_properties = properties.connector();
    let crtc_properties = properties.crtc();
    let plane_properties = properties.plane();
    let source_width = route.width << 16;
    let source_height = route.height << 16;

    let mut crtc_atomic_properties = vec![
        AtomicProperty {
            property_id: crtc_properties[0],
            value: AtomicValue::Blob(blob),
        },
        AtomicProperty {
            property_id: crtc_properties[1],
            value: AtomicValue::Boolean(true),
        },
    ];
    if let Some(slot) = completion_slot {
        crtc_atomic_properties.push(AtomicProperty {
            property_id: crtc_properties[2],
            value: AtomicValue::CompletionSlot(slot),
        });
    }

    OwnedAtomicRequest {
        template,
        flags,
        objects: vec![
            AtomicObject {
                object: ObjectKind::Connector,
                object_id: route.connector_id,
                properties: vec![AtomicProperty {
                    property_id: connector_properties[0],
                    value: AtomicValue::Object(route.crtc_id),
                }],
            },
            AtomicObject {
                object: ObjectKind::Crtc,
                object_id: route.crtc_id,
                properties: crtc_atomic_properties,
            },
            AtomicObject {
                object: ObjectKind::Plane,
                object_id: route.plane_id,
                properties: vec![
                    AtomicProperty {
                        property_id: plane_properties[0],
                        value: AtomicValue::Framebuffer(framebuffer),
                    },
                    AtomicProperty {
                        property_id: plane_properties[1],
                        value: AtomicValue::Object(route.crtc_id),
                    },
                    AtomicProperty {
                        property_id: plane_properties[2],
                        value: AtomicValue::Fixed16_16(0),
                    },
                    AtomicProperty {
                        property_id: plane_properties[3],
                        value: AtomicValue::Fixed16_16(0),
                    },
                    AtomicProperty {
                        property_id: plane_properties[4],
                        value: AtomicValue::Fixed16_16(source_width),
                    },
                    AtomicProperty {
                        property_id: plane_properties[5],
                        value: AtomicValue::Fixed16_16(source_height),
                    },
                    AtomicProperty {
                        property_id: plane_properties[6],
                        value: AtomicValue::Signed(0),
                    },
                    AtomicProperty {
                        property_id: plane_properties[7],
                        value: AtomicValue::Signed(0),
                    },
                    AtomicProperty {
                        property_id: plane_properties[8],
                        value: AtomicValue::Unsigned(route.width),
                    },
                    AtomicProperty {
                        property_id: plane_properties[9],
                        value: AtomicValue::Unsigned(route.height),
                    },
                ],
            },
        ],
        completion_slot,
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum CleanupStage {
    DestroyModeBlob,
    UnmapDumb { buffer_index: usize },
    RemoveFramebuffer { buffer_index: usize },
    DestroyDumb { buffer_index: usize },
    CloseOwner,
}

#[derive(Debug, PartialEq, Eq)]
pub struct CleanupFailure<E> {
    pub stage: CleanupStage,
    pub error: E,
}

#[derive(Debug)]
pub struct ShutdownError<'a, E> {
    failures: &'a [CleanupFailure<E>],
}

impl<E> ShutdownError<'_, E> {
    pub fn failures(&self) -> &[CleanupFailure<E>] {
        self.failures
    }
}

impl<E: fmt::Display> fmt::Display for ShutdownError<'_, E> {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(
            f,
            "DRM shutdown had {} cleanup failure(s)",
            self.failures.len()
        )
    }
}

impl<E: fmt::Debug + fmt::Display> Error for ShutdownError<'_, E> {}

#[cfg(test)]
mod tests {
    use super::*;
    use std::cell::Cell;
    use std::rc::Rc;

    use expose_backend_drm::{prepare_xrgb8888, Frame, PreparedXrgb8888};

    #[derive(Clone, Copy, Debug, PartialEq, Eq)]
    struct FakeError(&'static str);

    impl fmt::Display for FakeError {
        fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
            write!(f, "{}", self.0)
        }
    }

    impl Error for FakeError {}

    #[derive(Clone, Copy, Debug, PartialEq, Eq)]
    enum FailPoint {
        Attest,
        SetMaster,
        Capability(ClientCapability),
        CreateDumb(usize),
        AddFramebuffer2(usize),
        MapDumb(usize),
        CreateModeBlob,
        TestOnly(usize),
        AtomicCommit,
        WaitOutFence,
    }

    #[derive(Clone, Debug, PartialEq, Eq)]
    enum Event {
        Attest(KernelAttestation),
        SetMaster,
        Capability(ClientCapability),
        CreateDumb(CreateDumbRequest),
        AddFramebuffer2(AddFramebuffer2Request),
        MapDumb(MapDumbRequest),
        CreateModeBlob(CanonicalMode),
        TestOnly(OwnedAtomicRequest),
        AtomicCommit(OwnedAtomicRequest),
        WaitOutFence(OutFenceWait),
        DestroyModeBlob(ModeBlobId),
        UnmapDumb(Vec<u8>),
        RemoveFramebuffer(FramebufferId),
        DestroyDumb(DumbHandle),
        CloseOwner,
    }

    struct FakeKernel {
        attestation: KernelAttestation,
        allocations: [DumbBufferAllocation; 2],
        framebuffers: [FramebufferId; 2],
        mode_blob: ModeBlobId,
        mapping_lengths: [usize; 2],
        mapping_fill: u8,
        fail_at: Option<FailPoint>,
        cleanup_failures: Vec<CleanupStage>,
        receipt_override: Option<FenceReceipt>,
        completion_override: Option<OutFenceCompletion>,
        create_calls: usize,
        add_calls: usize,
        map_calls: usize,
        test_calls: usize,
        reverse_unmap_calls: usize,
        close_counter: Option<Rc<Cell<usize>>>,
        events: Vec<Event>,
    }

    impl FakeKernel {
        fn admitted(profile: &PinnedProfile) -> Self {
            Self {
                attestation: profile.expected_attestation(),
                allocations: [
                    DumbBufferAllocation {
                        handle: DumbHandle::from_kernel(101),
                        pitch: 12,
                        size: 28,
                    },
                    DumbBufferAllocation {
                        handle: DumbHandle::from_kernel(102),
                        pitch: 12,
                        size: 28,
                    },
                ],
                framebuffers: [
                    FramebufferId::from_kernel(201),
                    FramebufferId::from_kernel(202),
                ],
                mode_blob: ModeBlobId::from_kernel(301),
                mapping_lengths: [28, 28],
                mapping_fill: 0xa5,
                fail_at: None,
                cleanup_failures: Vec::new(),
                receipt_override: None,
                completion_override: None,
                create_calls: 0,
                add_calls: 0,
                map_calls: 0,
                test_calls: 0,
                reverse_unmap_calls: 0,
                close_counter: None,
                events: Vec::new(),
            }
        }

        fn injected(&self, point: FailPoint) -> Result<(), FakeError> {
            if self.fail_at == Some(point) {
                Err(FakeError("injected"))
            } else {
                Ok(())
            }
        }

        fn cleanup_result(&self, stage: CleanupStage) -> Result<(), FakeError> {
            if self.cleanup_failures.contains(&stage) {
                Err(FakeError("cleanup"))
            } else {
                Ok(())
            }
        }

        fn real_commits(&self) -> Vec<&OwnedAtomicRequest> {
            self.events
                .iter()
                .filter_map(|event| match event {
                    Event::AtomicCommit(request) => Some(request),
                    _ => None,
                })
                .collect()
        }

        fn waits(&self) -> Vec<OutFenceWait> {
            self.events
                .iter()
                .filter_map(|event| match event {
                    Event::WaitOutFence(wait) => Some(*wait),
                    _ => None,
                })
                .collect()
        }
    }

    impl KernelDrm for FakeKernel {
        type Error = FakeError;
        type Mapping = Vec<u8>;

        fn attest(
            &mut self,
            expected: &KernelAttestation,
        ) -> Result<KernelAttestation, Self::Error> {
            self.events.push(Event::Attest(expected.clone()));
            self.injected(FailPoint::Attest)?;
            Ok(self.attestation.clone())
        }

        fn set_master(&mut self) -> Result<(), Self::Error> {
            self.events.push(Event::SetMaster);
            self.injected(FailPoint::SetMaster)
        }

        fn enable_client_capability(
            &mut self,
            capability: ClientCapability,
        ) -> Result<(), Self::Error> {
            self.events.push(Event::Capability(capability));
            self.injected(FailPoint::Capability(capability))
        }

        fn create_dumb(
            &mut self,
            request: CreateDumbRequest,
        ) -> Result<DumbBufferAllocation, Self::Error> {
            let index = self.create_calls;
            self.create_calls += 1;
            self.events.push(Event::CreateDumb(request));
            self.injected(FailPoint::CreateDumb(index))?;
            Ok(self.allocations[index])
        }

        fn add_framebuffer2(
            &mut self,
            request: AddFramebuffer2Request,
        ) -> Result<FramebufferId, Self::Error> {
            let index = self.add_calls;
            self.add_calls += 1;
            self.events.push(Event::AddFramebuffer2(request));
            self.injected(FailPoint::AddFramebuffer2(index))?;
            Ok(self.framebuffers[index])
        }

        fn map_dumb(&mut self, request: MapDumbRequest) -> Result<Self::Mapping, Self::Error> {
            let index = self.map_calls;
            self.map_calls += 1;
            self.events.push(Event::MapDumb(request));
            self.injected(FailPoint::MapDumb(index))?;
            Ok(vec![self.mapping_fill; self.mapping_lengths[index]])
        }

        fn create_mode_blob(&mut self, mode: CanonicalMode) -> Result<ModeBlobId, Self::Error> {
            self.events.push(Event::CreateModeBlob(mode));
            self.injected(FailPoint::CreateModeBlob)?;
            Ok(self.mode_blob)
        }

        fn atomic_test_only(&mut self, request: &OwnedAtomicRequest) -> Result<(), Self::Error> {
            let index = self.test_calls;
            self.test_calls += 1;
            self.events.push(Event::TestOnly(request.clone()));
            let out_fence_property_id = self.attestation.properties().crtc()[2];
            if request.completion_slot().is_some()
                || request.objects().iter().any(|object| {
                    object.properties().iter().any(|property| {
                        property.property_id() == out_fence_property_id
                            || matches!(property.value(), AtomicValue::CompletionSlot(_))
                    })
                })
            {
                return Err(FakeError("TEST_ONLY fence property"));
            }
            self.injected(FailPoint::TestOnly(index))
        }

        fn atomic_commit(
            &mut self,
            request: &OwnedAtomicRequest,
        ) -> Result<FenceReceipt, Self::Error> {
            self.events.push(Event::AtomicCommit(request.clone()));
            self.injected(FailPoint::AtomicCommit)?;
            let slot = request
                .completion_slot()
                .ok_or(FakeError("missing real completion slot"))?;
            Ok(self
                .receipt_override
                .take()
                .unwrap_or(FenceReceipt { slot }))
        }

        fn wait_out_fence(
            &mut self,
            wait: OutFenceWait,
        ) -> Result<OutFenceCompletion, Self::Error> {
            self.events.push(Event::WaitOutFence(wait));
            self.injected(FailPoint::WaitOutFence)?;
            Ok(self
                .completion_override
                .take()
                .unwrap_or(OutFenceCompletion {
                    slot: wait.receipt.slot,
                }))
        }

        fn destroy_mode_blob(&mut self, blob: ModeBlobId) -> Result<(), Self::Error> {
            self.events.push(Event::DestroyModeBlob(blob));
            self.cleanup_result(CleanupStage::DestroyModeBlob)
        }

        fn unmap_dumb(&mut self, mapping: Self::Mapping) -> Result<(), Self::Error> {
            let buffer_index = 1 - self.reverse_unmap_calls;
            self.reverse_unmap_calls += 1;
            self.events.push(Event::UnmapDumb(mapping));
            self.cleanup_result(CleanupStage::UnmapDumb { buffer_index })
        }

        fn remove_framebuffer(&mut self, framebuffer: FramebufferId) -> Result<(), Self::Error> {
            self.events.push(Event::RemoveFramebuffer(framebuffer));
            let buffer_index = usize::from(framebuffer == FramebufferId::from_kernel(202));
            self.cleanup_result(CleanupStage::RemoveFramebuffer { buffer_index })
        }

        fn destroy_dumb(&mut self, handle: DumbHandle) -> Result<(), Self::Error> {
            self.events.push(Event::DestroyDumb(handle));
            let buffer_index = usize::from(handle == DumbHandle::from_kernel(102));
            self.cleanup_result(CleanupStage::DestroyDumb { buffer_index })
        }

        fn close_owner(&mut self) -> Result<(), Self::Error> {
            self.events.push(Event::CloseOwner);
            if let Some(counter) = &self.close_counter {
                counter.set(counter.get() + 1);
            }
            self.cleanup_result(CleanupStage::CloseOwner)
        }
    }

    fn canonical_mode(width: u16, height: u16) -> CanonicalMode {
        let mut bytes = [0_u8; DRM_MODE_MODEINFO_LEN];
        bytes[0..4].copy_from_slice(&123_456_u32.to_le_bytes());
        bytes[4..6].copy_from_slice(&width.to_le_bytes());
        bytes[6..8].copy_from_slice(&(width + 1).to_le_bytes());
        bytes[8..10].copy_from_slice(&(width + 2).to_le_bytes());
        bytes[10..12].copy_from_slice(&(width + 3).to_le_bytes());
        bytes[14..16].copy_from_slice(&height.to_le_bytes());
        bytes[16..18].copy_from_slice(&(height + 1).to_le_bytes());
        bytes[18..20].copy_from_slice(&(height + 2).to_le_bytes());
        bytes[20..22].copy_from_slice(&(height + 3).to_le_bytes());
        bytes[24..28].copy_from_slice(&60_u32.to_le_bytes());
        bytes[36..39].copy_from_slice(b"2x2");
        CanonicalMode::from_bytes(bytes).unwrap()
    }

    // Deterministic stock-DTBO reconstruction used only as a host fixture. It
    // is not a captured kernel mode and does not create an N-CLEAR binding.
    const DERIVED_N_CLEAR_MODE_BYTES: [u8; DRM_MODE_MODEINFO_LEN] = [
        0xf3, 0xff, 0x07, 0x00, 0xec, 0x04, 0xb8, 0x05, 0xbc, 0x05, 0xc8, 0x05, 0x00, 0x00, 0xf0,
        0x0a, 0x48, 0x0b, 0x4a, 0x0b, 0x88, 0x0b, 0x00, 0x00, 0x78, 0x00, 0x00, 0x00, 0x00, 0x00,
        0x00, 0x00, 0x08, 0x00, 0x00, 0x00, 0x31, 0x32, 0x36, 0x30, 0x78, 0x32, 0x38, 0x30, 0x30,
        0x78, 0x31, 0x32, 0x30, 0x76, 0x69, 0x64, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
        0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
    ];

    fn derived_n_clear_profile() -> PinnedProfile {
        PinnedProfile::new(
            RoutePins::new(62, 164, 86, 1260, 2800).unwrap(),
            CanonicalMode::from_bytes(DERIVED_N_CLEAR_MODE_BYTES).unwrap(),
            property_pins(),
            16 * 1024 * 1024,
            CompletionPolicy::out_fence(250).unwrap(),
        )
        .unwrap()
    }

    fn property_pins() -> PropertyPins {
        PropertyPins::new(20, [23, 22, 19], [17, 20, 9, 10, 11, 12, 13, 14, 15, 16]).unwrap()
    }

    fn profile() -> PinnedProfile {
        PinnedProfile::new(
            RoutePins::new(62, 164, 86, 2, 2).unwrap(),
            canonical_mode(2, 2),
            property_pins(),
            64,
            CompletionPolicy::out_fence(250).unwrap(),
        )
        .unwrap()
    }

    fn prepared(seed: u8) -> PreparedXrgb8888 {
        let mut pixels = Vec::new();
        for value in seed..seed + 4 {
            pixels.extend_from_slice(&[value, value + 10, value + 20, 0x80]);
        }
        prepare_xrgb8888(
            &DrmConfig::new(62, 164, 86, 2, 2).unwrap(),
            &Frame {
                width: 2,
                height: 2,
                pixels,
            },
        )
        .unwrap()
    }

    fn present_request(source: &PreparedXrgb8888) -> AtomicPresentRequest<'_> {
        AtomicPresentRequest {
            connector_id: 62,
            crtc_id: 164,
            plane_id: 86,
            mode_width: 2,
            mode_height: 2,
            source,
        }
    }

    fn session_after_one_frame(profile: &PinnedProfile) -> DrmSession<FakeKernel> {
        let mut session = DrmSession::new(profile.clone(), FakeKernel::admitted(profile));
        session.acquire_master().unwrap();
        session
            .commit_atomic(present_request(&prepared(1)))
            .unwrap();
        session
    }

    fn assert_closed_rejects_without_operations(
        session: &mut DrmSession<FakeKernel>,
        source: &PreparedXrgb8888,
    ) {
        let event_count = session.kernel.events.len();
        assert_eq!(
            session.commit_atomic(present_request(source)),
            Err(SessionError::Closed)
        );
        assert_eq!(session.kernel.events.len(), event_count);
    }

    fn property_values(object: &AtomicObject) -> Vec<(u32, AtomicValue)> {
        object
            .properties()
            .iter()
            .map(|property| (property.property_id(), property.value()))
            .collect()
    }

    fn expected_mapping(source: &PreparedXrgb8888) -> Vec<u8> {
        let mut expected = vec![0; 28];
        expected[0..8].copy_from_slice(&source.pixels()[0..8]);
        expected[12..20].copy_from_slice(&source.pixels()[8..16]);
        expected
    }

    fn assert_full_atomic(
        request: &OwnedAtomicRequest,
        template: AtomicTemplate,
        framebuffer: FramebufferId,
        flags: u32,
        slot: Option<u64>,
    ) {
        assert_eq!(request.template(), template);
        assert_eq!(request.flags().bits(), flags);
        assert_eq!(request.completion_slot().map(CompletionSlot::get), slot);
        assert_eq!(request.objects().len(), 3);

        let connector = &request.objects()[0];
        assert_eq!(
            (connector.object(), connector.object_id()),
            (ObjectKind::Connector, 62)
        );
        assert_eq!(
            property_values(connector),
            vec![(20, AtomicValue::Object(164))]
        );

        let crtc = &request.objects()[1];
        assert_eq!((crtc.object(), crtc.object_id()), (ObjectKind::Crtc, 164));
        let mut expected_crtc = vec![
            (23, AtomicValue::Blob(ModeBlobId::from_kernel(301))),
            (22, AtomicValue::Boolean(true)),
        ];
        if let Some(slot) = slot {
            expected_crtc.push((
                19,
                AtomicValue::CompletionSlot(CompletionSlot::new(slot).unwrap()),
            ));
        }
        assert_eq!(property_values(crtc), expected_crtc);

        let plane = &request.objects()[2];
        assert_eq!((plane.object(), plane.object_id()), (ObjectKind::Plane, 86));
        assert_eq!(
            property_values(plane),
            vec![
                (17, AtomicValue::Framebuffer(framebuffer)),
                (20, AtomicValue::Object(164)),
                (9, AtomicValue::Fixed16_16(0)),
                (10, AtomicValue::Fixed16_16(0)),
                (11, AtomicValue::Fixed16_16(2 << 16)),
                (12, AtomicValue::Fixed16_16(2 << 16)),
                (13, AtomicValue::Signed(0)),
                (14, AtomicValue::Signed(0)),
                (15, AtomicValue::Unsigned(2)),
                (16, AtomicValue::Unsigned(2)),
            ]
        );
    }

    #[test]
    fn canonical_mode_and_profile_are_exact_and_fallible() {
        let mode = canonical_mode(2, 2);
        assert_eq!(mode.clock(), 123_456);
        assert_eq!(mode.hdisplay(), 2);
        assert_eq!(mode.vdisplay(), 2);
        assert_eq!(mode.vrefresh(), 60);
        assert_eq!(mode.name_bytes(), b"2x2");
        assert_eq!(CanonicalMode::try_from_slice(&mode.bytes()).unwrap(), mode);

        assert_eq!(
            CanonicalMode::try_from_slice(&[0; 67]).unwrap_err(),
            ProfileError::ModeLength {
                actual: 67,
                expected: 68
            }
        );
        assert_eq!(
            CanonicalMode::try_from_slice(&[0; 69]).unwrap_err(),
            ProfileError::ModeLength {
                actual: 69,
                expected: 68
            }
        );

        let mut zero_clock = mode.bytes();
        zero_clock[0..4].fill(0);
        assert_eq!(
            CanonicalMode::from_bytes(zero_clock).unwrap_err(),
            ProfileError::ZeroModeField { field: "clock" }
        );
        let mut zero_hdisplay = mode.bytes();
        zero_hdisplay[4..6].fill(0);
        assert_eq!(
            CanonicalMode::from_bytes(zero_hdisplay).unwrap_err(),
            ProfileError::ZeroModeField { field: "hdisplay" }
        );
        let mut zero_vdisplay = mode.bytes();
        zero_vdisplay[14..16].fill(0);
        assert_eq!(
            CanonicalMode::from_bytes(zero_vdisplay).unwrap_err(),
            ProfileError::ZeroModeField { field: "vdisplay" }
        );
        let mut zero_refresh = mode.bytes();
        zero_refresh[24..28].fill(0);
        assert_eq!(
            CanonicalMode::from_bytes(zero_refresh).unwrap_err(),
            ProfileError::ZeroModeField { field: "vrefresh" }
        );
        let mut bad_horizontal = mode.bytes();
        bad_horizontal[8..10].copy_from_slice(&3_u16.to_le_bytes());
        assert_eq!(
            CanonicalMode::from_bytes(bad_horizontal).unwrap_err(),
            ProfileError::ModeHorizontalRange
        );
        let mut bad_vertical = mode.bytes();
        bad_vertical[18..20].copy_from_slice(&2_u16.to_le_bytes());
        assert_eq!(
            CanonicalMode::from_bytes(bad_vertical).unwrap_err(),
            ProfileError::ModeVerticalRange
        );
        let mut unterminated = mode.bytes();
        unterminated[36..68].fill(b'x');
        assert_eq!(
            CanonicalMode::from_bytes(unterminated).unwrap_err(),
            ProfileError::ModeNameNotTerminated
        );
        let mut empty_name = mode.bytes();
        empty_name[36..68].fill(0);
        assert_eq!(
            CanonicalMode::from_bytes(empty_name).unwrap_err(),
            ProfileError::ModeNameEmpty
        );
        let mut nonprintable_name = mode.bytes();
        nonprintable_name[36] = 0x1f;
        nonprintable_name[37..68].fill(0);
        assert_eq!(
            CanonicalMode::from_bytes(nonprintable_name).unwrap_err(),
            ProfileError::ModeNameNotPrintable
        );
        let mut dirty_tail = mode.bytes();
        dirty_tail[40] = b'x';
        assert_eq!(
            CanonicalMode::from_bytes(dirty_tail).unwrap_err(),
            ProfileError::ModeNameTailNotZero
        );

        assert!(matches!(
            PinnedProfile::new(
                RoutePins::new(62, 164, 86, 3, 2).unwrap(),
                mode,
                property_pins(),
                64,
                CompletionPolicy::out_fence(250).unwrap(),
            ),
            Err(ProfileError::ModeDimensions { .. })
        ));
        assert!(matches!(
            PinnedProfile::new(
                RoutePins::new(62, 164, 86, 2, 2).unwrap(),
                mode,
                property_pins(),
                15,
                CompletionPolicy::out_fence(250).unwrap(),
            ),
            Err(ProfileError::InvalidBufferSizeCeiling { .. })
        ));
        assert!(CompletionPolicy::out_fence(0).is_err());
        assert!(CompletionPolicy::out_fence(MAX_COMPLETION_TIMEOUT_MILLIS + 1).is_err());
        assert_eq!(CompletionSlot::new(0), Err(CompletionSlotError::Zero));
    }

    #[test]
    fn derived_n_clear_mode_fixture_is_exact_but_not_a_device_binding() {
        let mode = CanonicalMode::from_bytes(DERIVED_N_CLEAR_MODE_BYTES).unwrap();
        assert_eq!(mode.bytes(), DERIVED_N_CLEAR_MODE_BYTES);
        assert_eq!(mode.clock(), 524_275);
        assert_eq!(mode.hdisplay(), 1260);
        assert_eq!(mode.hsync_start(), 1464);
        assert_eq!(mode.hsync_end(), 1468);
        assert_eq!(mode.htotal(), 1480);
        assert_eq!(mode.hskew(), 0);
        assert_eq!(mode.vdisplay(), 2800);
        assert_eq!(mode.vsync_start(), 2888);
        assert_eq!(mode.vsync_end(), 2890);
        assert_eq!(mode.vtotal(), 2952);
        assert_eq!(mode.vscan(), 0);
        assert_eq!(mode.vrefresh(), 120);
        assert_eq!(mode.flags(), 0);
        assert_eq!(mode.mode_type(), 8);
        assert_eq!(mode.name_bytes(), b"1260x2800x120vid");

        let profile = derived_n_clear_profile();
        let mut kernel = FakeKernel::admitted(&profile);
        let mut mutated_bytes = DERIVED_N_CLEAR_MODE_BYTES;
        mutated_bytes[0] ^= 1;
        kernel.attestation = KernelAttestation::new(
            profile.route(),
            CanonicalMode::from_bytes(mutated_bytes).unwrap(),
            profile.properties(),
            DRM_FORMAT_XRGB8888,
            DRM_FORMAT_MOD_LINEAR,
        );
        let mut session = DrmSession::new(profile, kernel);
        assert_eq!(
            session.acquire_master(),
            Err(SessionError::AttestationMismatch)
        );
        assert_eq!(
            session.kernel.events,
            vec![
                Event::Attest(session.profile.expected_attestation()),
                Event::CloseOwner,
            ]
        );
    }

    #[test]
    fn property_and_route_ids_reject_zero_and_per_object_duplicates() {
        assert_eq!(
            PropertyPins::new(0, [23, 22, 19], [17, 20, 9, 10, 11, 12, 13, 14, 15, 16],)
                .unwrap_err(),
            ProfileError::ZeroPropertyId {
                object: ObjectKind::Connector,
                index: 0,
            }
        );
        assert_eq!(
            PropertyPins::new(20, [23, 23, 19], [17, 20, 9, 10, 11, 12, 13, 14, 15, 16],)
                .unwrap_err(),
            ProfileError::DuplicatePropertyId {
                object: ObjectKind::Crtc,
                id: 23,
            }
        );
        assert_eq!(
            PropertyPins::new(20, [23, 22, 19], [17, 20, 9, 10, 11, 12, 13, 14, 15, 17],)
                .unwrap_err(),
            ProfileError::DuplicatePropertyId {
                object: ObjectKind::Plane,
                id: 17,
            }
        );
        assert_eq!(
            RoutePins::new(62, 62, 86, 2, 2).unwrap_err(),
            ProfileError::DuplicateRouteObjectId
        );
    }

    #[test]
    fn acquisition_has_one_exact_order_and_preflights_both_full_requests() {
        let profile = profile();
        let expected_attestation = profile.expected_attestation();
        let mut session = DrmSession::new(profile.clone(), FakeKernel::admitted(&profile));
        session.acquire_master().unwrap();

        assert_eq!(session.status(), SessionStatus::Ready);
        assert_eq!(session.front_buffer_index(), None);
        assert_eq!(session.kernel.events.len(), 13);
        assert_eq!(
            &session.kernel.events[..11],
            &[
                Event::Attest(expected_attestation),
                Event::SetMaster,
                Event::Capability(ClientCapability::Atomic),
                Event::Capability(ClientCapability::UniversalPlanes),
                Event::CreateDumb(CreateDumbRequest {
                    width: 2,
                    height: 2,
                    bits_per_pixel: 32,
                }),
                Event::MapDumb(MapDumbRequest {
                    handle: DumbHandle::from_kernel(101),
                    size: 28,
                }),
                Event::AddFramebuffer2(AddFramebuffer2Request {
                    width: 2,
                    height: 2,
                    format: DRM_FORMAT_XRGB8888,
                    handle: DumbHandle::from_kernel(101),
                    pitch: 12,
                    offset: 0,
                    modifier: DRM_FORMAT_MOD_LINEAR,
                    flags: 0,
                }),
                Event::CreateDumb(CreateDumbRequest {
                    width: 2,
                    height: 2,
                    bits_per_pixel: 32,
                }),
                Event::MapDumb(MapDumbRequest {
                    handle: DumbHandle::from_kernel(102),
                    size: 28,
                }),
                Event::AddFramebuffer2(AddFramebuffer2Request {
                    width: 2,
                    height: 2,
                    format: DRM_FORMAT_XRGB8888,
                    handle: DumbHandle::from_kernel(102),
                    pitch: 12,
                    offset: 0,
                    modifier: DRM_FORMAT_MOD_LINEAR,
                    flags: 0,
                }),
                Event::CreateModeBlob(profile.mode()),
            ]
        );
        let Event::TestOnly(first) = &session.kernel.events[11] else {
            panic!("expected first TEST_ONLY");
        };
        assert_full_atomic(
            first,
            AtomicTemplate::Preflight { buffer_index: 0 },
            FramebufferId::from_kernel(201),
            0x500,
            None,
        );
        let Event::TestOnly(second) = &session.kernel.events[12] else {
            panic!("expected second TEST_ONLY");
        };
        assert_full_atomic(
            second,
            AtomicTemplate::Preflight { buffer_index: 1 },
            FramebufferId::from_kernel(202),
            0x500,
            None,
        );
    }

    #[test]
    fn test_only_fake_rejects_any_symbolic_out_fence() {
        let profile = profile();
        let request = full_atomic_request(
            &profile,
            ModeBlobId::from_kernel(301),
            FramebufferId::from_kernel(201),
            AtomicTemplate::Preflight { buffer_index: 0 },
            TEST_ONLY_ATOMIC_FLAGS,
            Some(CompletionSlot::new(7).unwrap()),
        );
        let mut kernel = FakeKernel::admitted(&profile);
        assert_eq!(
            kernel.atomic_test_only(&request),
            Err(FakeError("TEST_ONLY fence property"))
        );
    }

    #[test]
    fn attestation_mismatch_closes_without_master_or_mutation() {
        let profile = profile();
        let mut kernel = FakeKernel::admitted(&profile);
        kernel.attestation = KernelAttestation::new(
            profile.route(),
            profile.mode(),
            profile.properties(),
            u32::from_le_bytes(*b"AB24"),
            DRM_FORMAT_MOD_LINEAR,
        );
        let mut session = DrmSession::new(profile, kernel);
        assert_eq!(
            session.acquire_master(),
            Err(SessionError::AttestationMismatch)
        );
        assert_eq!(session.status(), SessionStatus::Closed);
        assert!(session.cleanup_failures().is_empty());
        assert!(matches!(session.kernel.events[0], Event::Attest(_)));
        assert_eq!(session.kernel.events[1], Event::CloseOwner);
        assert_eq!(session.kernel.events.len(), 2);
    }

    #[test]
    fn every_acquisition_failure_auto_cleans_closes_and_never_retries() {
        let cases = [
            (FailPoint::Attest, KernelStage::Attest),
            (FailPoint::SetMaster, KernelStage::SetMaster),
            (
                FailPoint::Capability(ClientCapability::Atomic),
                KernelStage::EnableAtomic,
            ),
            (
                FailPoint::Capability(ClientCapability::UniversalPlanes),
                KernelStage::EnableUniversalPlanes,
            ),
            (
                FailPoint::CreateDumb(0),
                KernelStage::CreateDumb { buffer_index: 0 },
            ),
            (
                FailPoint::MapDumb(0),
                KernelStage::MapDumb { buffer_index: 0 },
            ),
            (
                FailPoint::AddFramebuffer2(0),
                KernelStage::AddFramebuffer2 { buffer_index: 0 },
            ),
            (
                FailPoint::CreateDumb(1),
                KernelStage::CreateDumb { buffer_index: 1 },
            ),
            (
                FailPoint::MapDumb(1),
                KernelStage::MapDumb { buffer_index: 1 },
            ),
            (
                FailPoint::AddFramebuffer2(1),
                KernelStage::AddFramebuffer2 { buffer_index: 1 },
            ),
            (FailPoint::CreateModeBlob, KernelStage::CreateModeBlob),
            (
                FailPoint::TestOnly(0),
                KernelStage::TestOnly { buffer_index: 0 },
            ),
            (
                FailPoint::TestOnly(1),
                KernelStage::TestOnly { buffer_index: 1 },
            ),
        ];

        for (fail_at, expected_stage) in cases {
            let profile = profile();
            let mut kernel = FakeKernel::admitted(&profile);
            kernel.fail_at = Some(fail_at);
            let mut session = DrmSession::new(profile, kernel);
            let error = session.acquire_master().unwrap_err();
            let SessionError::Kernel { stage, .. } = error else {
                panic!("expected injected kernel failure");
            };
            assert_eq!(stage, expected_stage);
            assert_eq!(session.status(), SessionStatus::Closed);
            assert_eq!(session.kernel.events.last(), Some(&Event::CloseOwner));
            let event_count = session.kernel.events.len();
            assert_eq!(session.acquire_master(), Err(SessionError::Closed));
            assert_eq!(session.kernel.events.len(), event_count);
        }
    }

    #[test]
    fn acquisition_failures_cleanup_the_exact_acquired_prefix_in_reverse() {
        let profile = profile();
        let mut add_kernel = FakeKernel::admitted(&profile);
        add_kernel.fail_at = Some(FailPoint::AddFramebuffer2(1));
        let mut add_session = DrmSession::new(profile.clone(), add_kernel);
        assert!(matches!(
            add_session.acquire_master(),
            Err(SessionError::Kernel {
                stage: KernelStage::AddFramebuffer2 { buffer_index: 1 },
                ..
            })
        ));
        assert_eq!(
            &add_session.kernel.events[10..],
            &[
                Event::UnmapDumb(vec![0; 28]),
                Event::DestroyDumb(DumbHandle::from_kernel(102)),
                Event::RemoveFramebuffer(FramebufferId::from_kernel(201)),
                Event::UnmapDumb(vec![0; 28]),
                Event::DestroyDumb(DumbHandle::from_kernel(101)),
                Event::CloseOwner,
            ]
        );

        let mut preflight_kernel = FakeKernel::admitted(&profile);
        preflight_kernel.fail_at = Some(FailPoint::TestOnly(1));
        let mut preflight_session = DrmSession::new(profile, preflight_kernel);
        assert!(matches!(
            preflight_session.acquire_master(),
            Err(SessionError::Kernel {
                stage: KernelStage::TestOnly { buffer_index: 1 },
                ..
            })
        ));
        let cleanup_start = preflight_session
            .kernel
            .events
            .iter()
            .position(|event| matches!(event, Event::DestroyModeBlob(_)))
            .unwrap();
        assert_eq!(
            &preflight_session.kernel.events[cleanup_start..],
            &[
                Event::DestroyModeBlob(ModeBlobId::from_kernel(301)),
                Event::RemoveFramebuffer(FramebufferId::from_kernel(202)),
                Event::UnmapDumb(vec![0; 28]),
                Event::DestroyDumb(DumbHandle::from_kernel(102)),
                Event::RemoveFramebuffer(FramebufferId::from_kernel(201)),
                Event::UnmapDumb(vec![0; 28]),
                Event::DestroyDumb(DumbHandle::from_kernel(101)),
                Event::CloseOwner,
            ]
        );
    }

    fn assert_buffer_failure(
        mutate: impl FnOnce(&mut FakeKernel),
        expected: BufferValidationError,
    ) {
        let profile = profile();
        let mut kernel = FakeKernel::admitted(&profile);
        mutate(&mut kernel);
        let mut session = DrmSession::new(profile, kernel);
        assert_eq!(
            session.acquire_master(),
            Err(SessionError::Buffer(expected))
        );
        assert_eq!(session.status(), SessionStatus::Closed);
        assert_eq!(session.kernel.events.last(), Some(&Event::CloseOwner));
    }

    #[test]
    fn kernel_pitch_size_mapping_and_duplicate_ids_fail_closed() {
        assert_buffer_failure(
            |kernel| kernel.allocations[0].handle = DumbHandle::from_kernel(0),
            BufferValidationError::ZeroHandle { buffer_index: 0 },
        );
        assert_buffer_failure(
            |kernel| kernel.allocations[0].pitch = 7,
            BufferValidationError::PitchTooSmall {
                buffer_index: 0,
                pitch: 7,
                minimum: 8,
            },
        );
        assert_buffer_failure(
            |kernel| kernel.allocations[0].size = 23,
            BufferValidationError::SizeTooSmall {
                buffer_index: 0,
                size: 23,
                minimum: 24,
            },
        );
        assert_buffer_failure(
            |kernel| kernel.allocations[0].size = 65,
            BufferValidationError::SizeAboveCeiling {
                buffer_index: 0,
                size: 65,
                ceiling: 64,
            },
        );
        assert_buffer_failure(
            |kernel| kernel.mapping_lengths[0] = 27,
            BufferValidationError::MappingLength {
                buffer_index: 0,
                expected: 28,
                actual: 27,
            },
        );
        assert_buffer_failure(
            |kernel| kernel.allocations[1].handle = DumbHandle::from_kernel(101),
            BufferValidationError::DuplicateHandle {
                buffer_index: 1,
                handle: 101,
            },
        );
        assert_buffer_failure(
            |kernel| kernel.framebuffers[1] = FramebufferId::from_kernel(201),
            BufferValidationError::DuplicateFramebuffer {
                buffer_index: 1,
                framebuffer: 201,
            },
        );
        assert_buffer_failure(
            |kernel| kernel.framebuffers[0] = FramebufferId::from_kernel(0),
            BufferValidationError::ZeroFramebuffer { buffer_index: 0 },
        );
    }

    #[test]
    fn zero_mode_blob_fails_closed_after_reversing_both_buffers() {
        let profile = profile();
        let mut kernel = FakeKernel::admitted(&profile);
        kernel.mode_blob = ModeBlobId::from_kernel(0);
        let mut session = DrmSession::new(profile, kernel);
        assert_eq!(session.acquire_master(), Err(SessionError::ZeroModeBlob));
        assert_eq!(session.status(), SessionStatus::Closed);
        assert!(!session
            .kernel
            .events
            .iter()
            .any(|event| matches!(event, Event::DestroyModeBlob(_))));
        assert_eq!(session.kernel.events.last(), Some(&Event::CloseOwner));
    }

    #[test]
    fn wrong_present_request_never_stages_or_submits_and_terminally_cleans() {
        let profile = profile();
        let mut session = DrmSession::new(profile.clone(), FakeKernel::admitted(&profile));
        session.acquire_master().unwrap();
        let event_count = session.kernel.events.len();
        let source = prepared(1);
        let mut request = present_request(&source);
        request.connector_id = 999;
        assert_eq!(
            session.commit_atomic(request),
            Err(SessionError::Request(RequestValidationError::Connector {
                expected: 62,
                actual: 999,
            }))
        );
        assert_eq!(session.status(), SessionStatus::Closed);
        assert!(session.kernel.events[event_count..]
            .iter()
            .all(|event| !matches!(event, Event::AtomicCommit(_) | Event::WaitOutFence(_))));
        assert_eq!(session.kernel.real_commits().len(), 0);
        assert!(session.kernel.events[event_count..]
            .iter()
            .filter_map(|event| match event {
                Event::UnmapDumb(bytes) => Some(bytes),
                _ => None,
            })
            .all(|bytes| bytes.iter().all(|byte| *byte == 0)));

        let after_cleanup = session.kernel.events.len();
        assert_eq!(
            session.commit_atomic(present_request(&source)),
            Err(SessionError::Closed)
        );
        assert_eq!(session.kernel.events.len(), after_cleanup);
    }

    #[test]
    fn full_real_templates_rotate_zero_one_zero_and_zero_padding_and_tail() {
        let profile = profile();
        let mut session = DrmSession::new(profile.clone(), FakeKernel::admitted(&profile));
        session.acquire_master().unwrap();
        let first = prepared(1);
        let second = prepared(5);
        let third = prepared(9);

        session.commit_atomic(present_request(&first)).unwrap();
        assert_eq!(session.front_buffer_index(), Some(0));
        session.commit_atomic(present_request(&second)).unwrap();
        assert_eq!(session.front_buffer_index(), Some(1));
        session.commit_atomic(present_request(&third)).unwrap();
        assert_eq!(session.front_buffer_index(), Some(0));
        assert_eq!(session.presented_frames(), 3);

        assert_eq!(
            session.buffers[0].mapping.as_ref().unwrap(),
            &expected_mapping(&third)
        );
        assert_eq!(
            session.buffers[1].mapping.as_ref().unwrap(),
            &expected_mapping(&second)
        );

        let commits = session.kernel.real_commits();
        assert_eq!(commits.len(), 3);
        assert_full_atomic(
            commits[0],
            AtomicTemplate::InitialModeset,
            FramebufferId::from_kernel(201),
            0x600,
            Some(1),
        );
        assert_full_atomic(
            commits[1],
            AtomicTemplate::PinnedFullUpdate,
            FramebufferId::from_kernel(202),
            0x600,
            Some(2),
        );
        assert_full_atomic(
            commits[2],
            AtomicTemplate::PinnedFullUpdate,
            FramebufferId::from_kernel(201),
            0x600,
            Some(3),
        );
        assert_eq!(
            session.kernel.waits(),
            vec![
                OutFenceWait {
                    receipt: FenceReceipt {
                        slot: CompletionSlot::new(1).unwrap(),
                    },
                    timeout_millis: 250,
                },
                OutFenceWait {
                    receipt: FenceReceipt {
                        slot: CompletionSlot::new(2).unwrap(),
                    },
                    timeout_millis: 250,
                },
                OutFenceWait {
                    receipt: FenceReceipt {
                        slot: CompletionSlot::new(3).unwrap(),
                    },
                    timeout_millis: 250,
                },
            ]
        );
    }

    #[test]
    fn commit_and_completion_failures_poison_without_retry_or_front_advance() {
        let profile = profile();
        let source = prepared(1);

        let mut commit_kernel = FakeKernel::admitted(&profile);
        commit_kernel.fail_at = Some(FailPoint::AtomicCommit);
        let mut commit_session = DrmSession::new(profile.clone(), commit_kernel);
        commit_session.acquire_master().unwrap();
        assert!(matches!(
            commit_session.commit_atomic(present_request(&source)),
            Err(SessionError::Kernel {
                stage: KernelStage::AtomicCommit,
                ..
            })
        ));
        assert_eq!(commit_session.status(), SessionStatus::Closed);
        assert_eq!(commit_session.front_buffer_index(), None);
        assert_eq!(commit_session.presented_frames(), 0);
        assert_eq!(commit_session.kernel.real_commits().len(), 1);
        assert!(commit_session.kernel.waits().is_empty());
        assert_eq!(
            commit_session.commit_atomic(present_request(&source)),
            Err(SessionError::Closed)
        );
        assert_eq!(commit_session.kernel.real_commits().len(), 1);
        assert_eq!(commit_session.status(), SessionStatus::Closed);

        let mut receipt_kernel = FakeKernel::admitted(&profile);
        receipt_kernel.receipt_override = Some(FenceReceipt {
            slot: CompletionSlot::new(99).unwrap(),
        });
        let mut receipt_session = DrmSession::new(profile.clone(), receipt_kernel);
        receipt_session.acquire_master().unwrap();
        assert!(matches!(
            receipt_session.commit_atomic(present_request(&source)),
            Err(SessionError::FenceReceiptMismatch { .. })
        ));
        assert_eq!(receipt_session.status(), SessionStatus::Closed);
        assert_eq!(receipt_session.front_buffer_index(), None);
        assert!(receipt_session.kernel.waits().is_empty());

        let mut wait_kernel = FakeKernel::admitted(&profile);
        wait_kernel.fail_at = Some(FailPoint::WaitOutFence);
        let mut wait_session = DrmSession::new(profile.clone(), wait_kernel);
        wait_session.acquire_master().unwrap();
        assert!(matches!(
            wait_session.commit_atomic(present_request(&source)),
            Err(SessionError::Kernel {
                stage: KernelStage::WaitOutFence,
                ..
            })
        ));
        assert_eq!(wait_session.status(), SessionStatus::Closed);
        assert_eq!(wait_session.front_buffer_index(), None);
        assert_eq!(wait_session.kernel.real_commits().len(), 1);
        assert_eq!(wait_session.kernel.waits().len(), 1);

        let mut mismatch_kernel = FakeKernel::admitted(&profile);
        mismatch_kernel.completion_override = Some(OutFenceCompletion {
            slot: CompletionSlot::new(99).unwrap(),
        });
        let mut mismatch_session = DrmSession::new(profile, mismatch_kernel);
        mismatch_session.acquire_master().unwrap();
        assert!(matches!(
            mismatch_session.commit_atomic(present_request(&source)),
            Err(SessionError::CompletionMismatch { .. })
        ));
        assert_eq!(mismatch_session.status(), SessionStatus::Closed);
        assert_eq!(mismatch_session.front_buffer_index(), None);
        assert_eq!(mismatch_session.presented_frames(), 0);
    }

    #[test]
    fn second_frame_failures_keep_the_old_front_and_count_then_close() {
        let profile = profile();
        let second = prepared(5);

        let mut submit_session = session_after_one_frame(&profile);
        submit_session.kernel.fail_at = Some(FailPoint::AtomicCommit);
        assert!(matches!(
            submit_session.commit_atomic(present_request(&second)),
            Err(SessionError::Kernel {
                stage: KernelStage::AtomicCommit,
                ..
            })
        ));
        assert_eq!(submit_session.status(), SessionStatus::Closed);
        assert_eq!(submit_session.front_buffer_index(), Some(0));
        assert_eq!(submit_session.presented_frames(), 1);
        assert_eq!(submit_session.kernel.real_commits().len(), 2);
        assert_eq!(submit_session.kernel.waits().len(), 1);
        assert_closed_rejects_without_operations(&mut submit_session, &second);

        let mut wait_session = session_after_one_frame(&profile);
        wait_session.kernel.fail_at = Some(FailPoint::WaitOutFence);
        assert!(matches!(
            wait_session.commit_atomic(present_request(&second)),
            Err(SessionError::Kernel {
                stage: KernelStage::WaitOutFence,
                ..
            })
        ));
        assert_eq!(wait_session.status(), SessionStatus::Closed);
        assert_eq!(wait_session.front_buffer_index(), Some(0));
        assert_eq!(wait_session.presented_frames(), 1);
        assert_eq!(wait_session.kernel.real_commits().len(), 2);
        assert_eq!(wait_session.kernel.waits().len(), 2);
        assert_closed_rejects_without_operations(&mut wait_session, &second);

        let mut mismatch_session = session_after_one_frame(&profile);
        mismatch_session.kernel.completion_override = Some(OutFenceCompletion {
            slot: CompletionSlot::new(99).unwrap(),
        });
        assert!(matches!(
            mismatch_session.commit_atomic(present_request(&second)),
            Err(SessionError::CompletionMismatch { .. })
        ));
        assert_eq!(mismatch_session.status(), SessionStatus::Closed);
        assert_eq!(mismatch_session.front_buffer_index(), Some(0));
        assert_eq!(mismatch_session.presented_frames(), 1);
        assert_eq!(mismatch_session.kernel.real_commits().len(), 2);
        assert_eq!(mismatch_session.kernel.waits().len(), 2);
        assert_closed_rejects_without_operations(&mut mismatch_session, &second);
    }

    #[test]
    fn primary_present_failure_is_preserved_with_cleanup_failures_retained() {
        let profile = profile();
        let mut kernel = FakeKernel::admitted(&profile);
        kernel.fail_at = Some(FailPoint::AtomicCommit);
        kernel.cleanup_failures = vec![CleanupStage::DestroyModeBlob, CleanupStage::CloseOwner];
        let mut session = DrmSession::new(profile, kernel);
        session.acquire_master().unwrap();
        let error = session
            .commit_atomic(present_request(&prepared(1)))
            .unwrap_err();
        assert!(matches!(
            error,
            SessionError::Kernel {
                stage: KernelStage::AtomicCommit,
                error: FakeError("injected"),
            }
        ));
        assert_eq!(session.status(), SessionStatus::Closed);
        assert_eq!(
            session
                .cleanup_failures()
                .iter()
                .map(|failure| failure.stage)
                .collect::<Vec<_>>(),
            vec![CleanupStage::DestroyModeBlob, CleanupStage::CloseOwner,]
        );
    }

    #[test]
    fn commit_before_acquire_and_second_acquire_terminally_close() {
        let profile = profile();
        let source = prepared(1);
        let mut never_acquired = DrmSession::new(profile.clone(), FakeKernel::admitted(&profile));
        assert_eq!(
            never_acquired.commit_atomic(present_request(&source)),
            Err(SessionError::NotReady)
        );
        assert_eq!(never_acquired.status(), SessionStatus::Closed);
        assert_eq!(never_acquired.kernel.events, vec![Event::CloseOwner]);

        let mut acquired = DrmSession::new(profile.clone(), FakeKernel::admitted(&profile));
        acquired.acquire_master().unwrap();
        assert_eq!(
            acquired.acquire_master(),
            Err(SessionError::AcquisitionAlreadyAttempted)
        );
        assert_eq!(acquired.status(), SessionStatus::Closed);
        assert_eq!(acquired.kernel.events.last(), Some(&Event::CloseOwner));
        assert_eq!(acquired.acquire_master(), Err(SessionError::Closed));
    }

    #[test]
    fn slot_and_frame_counter_exhaustion_happen_before_commit_and_close() {
        let profile = profile();
        let source = prepared(1);
        let mut slot_session = DrmSession::new(profile.clone(), FakeKernel::admitted(&profile));
        slot_session.acquire_master().unwrap();
        slot_session.next_completion_slot = u64::MAX;
        assert_eq!(
            slot_session.commit_atomic(present_request(&source)),
            Err(SessionError::CompletionSlotExhausted)
        );
        assert_eq!(slot_session.status(), SessionStatus::Closed);
        assert!(slot_session.kernel.real_commits().is_empty());

        let mut last_slot_session =
            DrmSession::new(profile.clone(), FakeKernel::admitted(&profile));
        last_slot_session.acquire_master().unwrap();
        last_slot_session.next_completion_slot = u64::MAX - 1;
        last_slot_session
            .commit_atomic(present_request(&source))
            .unwrap();
        assert_eq!(
            last_slot_session.kernel.real_commits()[0]
                .completion_slot()
                .unwrap()
                .get(),
            u64::MAX - 1
        );
        assert_eq!(
            last_slot_session.commit_atomic(present_request(&source)),
            Err(SessionError::CompletionSlotExhausted)
        );
        assert_eq!(last_slot_session.kernel.real_commits().len(), 1);

        let mut frame_session = DrmSession::new(profile.clone(), FakeKernel::admitted(&profile));
        frame_session.acquire_master().unwrap();
        frame_session.presented_frames = u64::MAX;
        assert_eq!(
            frame_session.commit_atomic(present_request(&source)),
            Err(SessionError::FrameCountExhausted)
        );
        assert_eq!(frame_session.status(), SessionStatus::Closed);
        assert!(frame_session.kernel.real_commits().is_empty());
    }

    #[test]
    fn shutdown_is_reverse_zeroing_continuing_and_idempotent_with_close_last() {
        let profile = profile();
        let source = prepared(1);
        let mut session = DrmSession::new(profile.clone(), FakeKernel::admitted(&profile));
        session.acquire_master().unwrap();
        session.commit_atomic(present_request(&source)).unwrap();
        session.kernel.cleanup_failures = vec![
            CleanupStage::DestroyModeBlob,
            CleanupStage::RemoveFramebuffer { buffer_index: 1 },
            CleanupStage::UnmapDumb { buffer_index: 1 },
            CleanupStage::DestroyDumb { buffer_index: 0 },
            CleanupStage::CloseOwner,
        ];
        let start = session.kernel.events.len();
        let failure_stages: Vec<CleanupStage> = session
            .shutdown()
            .unwrap_err()
            .failures()
            .iter()
            .map(|failure| failure.stage)
            .collect();
        assert_eq!(
            failure_stages,
            vec![
                CleanupStage::DestroyModeBlob,
                CleanupStage::RemoveFramebuffer { buffer_index: 1 },
                CleanupStage::UnmapDumb { buffer_index: 1 },
                CleanupStage::DestroyDumb { buffer_index: 0 },
                CleanupStage::CloseOwner,
            ]
        );
        assert_eq!(session.status(), SessionStatus::Closed);
        assert_eq!(
            &session.kernel.events[start..],
            &[
                Event::DestroyModeBlob(ModeBlobId::from_kernel(301)),
                Event::RemoveFramebuffer(FramebufferId::from_kernel(202)),
                Event::UnmapDumb(vec![0; 28]),
                Event::DestroyDumb(DumbHandle::from_kernel(102)),
                Event::RemoveFramebuffer(FramebufferId::from_kernel(201)),
                Event::UnmapDumb(vec![0; 28]),
                Event::DestroyDumb(DumbHandle::from_kernel(101)),
                Event::CloseOwner,
            ]
        );

        let event_count = session.kernel.events.len();
        assert!(session.shutdown().is_err());
        assert_eq!(session.kernel.events.len(), event_count);
    }

    #[test]
    fn drop_after_clean_or_failed_shutdown_never_closes_owner_twice() {
        let profile = profile();
        let clean_close_count = Rc::new(Cell::new(0));
        {
            let mut kernel = FakeKernel::admitted(&profile);
            kernel.close_counter = Some(clean_close_count.clone());
            let mut session = DrmSession::new(profile.clone(), kernel);
            session.acquire_master().unwrap();
            session.shutdown().unwrap();
            assert_eq!(clean_close_count.get(), 1);
        }
        assert_eq!(clean_close_count.get(), 1);

        let failed_close_count = Rc::new(Cell::new(0));
        {
            let mut kernel = FakeKernel::admitted(&profile);
            kernel.close_counter = Some(failed_close_count.clone());
            kernel.cleanup_failures = vec![CleanupStage::CloseOwner];
            let mut session = DrmSession::new(profile, kernel);
            session.acquire_master().unwrap();
            assert!(session.shutdown().is_err());
            assert_eq!(failed_close_count.get(), 1);
        }
        assert_eq!(failed_close_count.get(), 1);
    }
}
