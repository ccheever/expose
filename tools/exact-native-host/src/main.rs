//! Developer-only Exact → Expose pixel proof.

#[cfg(target_os = "linux")]
use std::collections::VecDeque;
use std::collections::{BTreeMap, BTreeSet};
use std::env;
use std::fs;
use std::io::{self, Write};
#[cfg(target_os = "linux")]
use std::io::{BufRead, BufReader, Read};
#[cfg(target_os = "linux")]
use std::os::fd::AsRawFd;
#[cfg(target_os = "linux")]
use std::os::unix::ffi::OsStrExt;
use std::os::unix::fs::MetadataExt;
#[cfg(target_os = "linux")]
use std::os::unix::fs::{DirBuilderExt, OpenOptionsExt, PermissionsExt};
#[cfg(target_os = "linux")]
use std::path::Path;
use std::path::PathBuf;
#[cfg(target_os = "linux")]
use std::process::{Command, Stdio};
use std::sync::mpsc::{self, Receiver, Sender};
use std::thread;
#[cfg(target_os = "linux")]
use std::time::SystemTime;
use std::time::{Duration, Instant};

use exact_kernel::protocol::parser::ParsedOp;
use exact_kernel::protocol::HostInterpositionFrame;
use exact_kernel::style::{AlignItems, Direction, JustifyContent, WritingMode};
use exact_kernel::{Dimension, EventType, FlexDirection, Kernel, Node, NodeType, PropValue};
use exact_native_worker::{
    build_descriptor_set, run_worker_from_inherited_descriptors, ExternalProjectionStage,
    ExternalProtocolFrameKind, ExternalRootAction, ExternalRootDeadlines, ExternalRootProjection,
    ExternalRootSession, ExternalRootSessionConfig, ExternalRootViewport, RootKind,
    RUST_DIRECT_SCROLL_FIXTURE_ID, RUST_FIXTURE_ID, RUST_TEXT_INPUT_FIXTURE_ID,
};
use expose_backend_headless::{HeadlessBackend, TextRasterizer, EXPOSURE_SANS_EMBEDDED_BYTES};
#[cfg(not(target_env = "musl"))]
use expose_backend_window::{HostWindow, WindowBackend};
use expose_exact_adapter::{
    ActionReceipt, ActivationSource, AdapterError, AdapterReadback, AppOwnerId, CounterState,
    ExactAdapter, Generation, HandlerId, Lifecycle, NodeKind, NormalizedActionDispatch,
    NormalizedDimension, NormalizedDirection, NormalizedEdges, NormalizedFlexDirection,
    NormalizedNode, NormalizedProjection, NormalizedScrollProjection, NormalizedSemanticNode,
    NormalizedStyle, NormalizedTextInputProjection, NormalizedWritingMode, Ownership,
    ProjectionStage, ProtocolFrameKind, ReplayFrame, RootId, ScrollItemProjection, SemanticAction,
    SemanticRole, TextInputEdit, ViewId, Viewport, EXACT_COUNTER_COUNT_TEST_ID,
    EXACT_COUNTER_HANDLER_TEST_ID, EXACT_COUNTER_ROOT_ID, EXACT_COUNTER_ROOT_TEST_ID,
    EXACT_SCROLL_HANDLER_TEST_ID, EXACT_SCROLL_ROOT_ID, EXACT_SCROLL_ROOT_TEST_ID,
    EXACT_TEXT_INPUT_CHANGE_HANDLER_KEY, EXACT_TEXT_INPUT_FIELD_TEST_ID,
    EXACT_TEXT_INPUT_FOCUS_HANDLER_KEY, EXACT_TEXT_INPUT_ROOT_ID, EXACT_TEXT_INPUT_ROOT_TEST_ID,
    MAX_REPLAY_BYTES, MAX_REPLAY_FRAMES, MAX_SCROLL_REPLAY_FRAMES, SCROLL_INITIAL_OFFSET,
    SCROLL_ITEM_COUNT, SCROLL_MAX_OFFSET, SCROLL_MIN_OFFSET, TEXT_INPUT_MAX_CHARACTERS,
};
use expose_exact_adapter::{ScrollAdapter, TextInputAdapter};
use expose_input::{InputEvent, PointerEvent, PointerEventQueue, PointerPhase};
#[cfg(target_os = "linux")]
use expose_input_evdev::{
    discover_evdev_by_name, parse_boolean_flag, parse_touch_wait_seconds, AbsoluteAxis,
    EvdevDecoder, EvdevDevice, EvdevReader, RawAxisRange, ReadBatch, TargetViewport,
    TouchTransformConfig, TouchWaitDiagnostics, TransformOptions,
};
use expose_scene::backend::{Frame, RenderBackend};
use expose_scene::{Color, Content, LayerId, Op, Rect, Scene, SurfaceId, Transaction};
use serde::Deserialize;
use serde_json::{json, Map, Value};
use sha2::{Digest, Sha256};

type Result<T> = std::result::Result<T, String>;
mod scroll_physics;

const WIDTH: u32 = 320;
const HEIGHT: u32 = 240;
#[cfg(target_os = "linux")]
const NONCREDIT_IMAGE_MARKER_PATH: &str = "/expose-noncredit-image.json";
const NONCREDIT_IMAGE_MARKER_MAX_BYTES: u64 = 4096;
const TOUCH_EVDEV_ENV: &str = "EXPOSE_TOUCH_EVDEV";
#[cfg(target_os = "linux")]
const TOUCH_EVDEV_NAME_ENV: &str = "EXPOSE_TOUCH_EVDEV_NAME";
const TEXT_RASTERIZER_ENV: &str = "EXPOSE_TEXT_RASTERIZER";
const RUN_TARGET_ENV: &str = "EXPOSE_RUN_TARGET";
#[cfg(target_os = "linux")]
const SUSPEND_MODE_ENV: &str = "EXPOSE_SUSPEND_MODE";
#[cfg(target_os = "linux")]
const DISPLAY_TIMED_5_SUSPEND_MODE: &str = "display-timed-5";
#[cfg(target_os = "linux")]
const SYSTEM_FREEZE_5_SUSPEND_MODE: &str = "system-freeze-5";
#[cfg(target_os = "linux")]
const SYSTEM_POWER_STATE_PATH: &str = "/sys/power/state";
#[cfg(target_os = "linux")]
const RTC_WAKEALARM_PATH: &str = "/sys/class/rtc/rtc0/wakealarm";
#[cfg(target_os = "linux")]
const RTC_WAKEUP_PATH: &str = "/sys/class/rtc/rtc0/device/power/wakeup";
#[cfg(target_os = "linux")]
const N_SILVER_USB_WAKEUP_PATH: &str = "/sys/devices/platform/soc/a600000.ssusb/power/wakeup";
#[cfg(target_os = "linux")]
const N_SILVER_GADGET_UDC_PATH: &str = "/config/usb_gadget/expose/UDC";
#[cfg(target_os = "linux")]
const N_SILVER_UDC_NAME: &str = "a600000.dwc3";
#[cfg(target_os = "linux")]
const N_SILVER_UDC_STATE_PATH: &str = "/sys/class/udc/a600000.dwc3/state";
// @ref LLP 0157#10-suspend-and-wake — the image selects how the USB link is
// taken down around freeze: an attended physical unplug, or the phone's own
// dwc3-msm session drop (`mode=none`), which is what a VBUS removal does to
// that driver and what lets its PM `prepare` hook admit suspend-to-idle.
#[cfg(target_os = "linux")]
const N_SILVER_USB_LINK_POLICY_PATH: &str = "/expose-rung10-usb-link-policy";
#[cfg(target_os = "linux")]
const N_SILVER_USB_LINK_POLICY_ATTENDED_PHYSICAL: &str = "attended-physical";
#[cfg(target_os = "linux")]
const N_SILVER_USB_LINK_POLICY_SELF_DISCONNECT: &str = "phone-self-disconnect";
#[cfg(target_os = "linux")]
const N_SILVER_SSUSB_MODE_PATH: &str = "/sys/devices/platform/soc/a600000.ssusb/mode";
#[cfg(target_os = "linux")]
const N_SILVER_SSUSB_RUNTIME_STATUS_PATH: &str =
    "/sys/devices/platform/soc/a600000.ssusb/power/runtime_status";
#[cfg(target_os = "linux")]
const N_SILVER_DWC3_RUNTIME_STATUS_PATH: &str =
    "/sys/devices/platform/soc/a600000.ssusb/a600000.dwc3/power/runtime_status";
#[cfg(target_os = "linux")]
const N_SILVER_SELF_DISCONNECT_LPM_TIMEOUT_SECONDS: u64 = 15;
#[cfg(target_os = "linux")]
const N_SILVER_SELF_REATTACH_TIMEOUT_SECONDS: u64 = 20;
#[cfg(target_os = "linux")]
const N_SILVER_SELF_DISCONNECT_POST_WAKE_TOUCH_SECONDS: u64 = 20;
// @ref LLP 0157#10-suspend-and-wake — candidate 328 proved the phone enters
// suspend-to-idle (`freeze`) but rtc0 never wakes it there. This image file
// selects the actual `/sys/power/state` string so a successor can request deep
// suspend (`mem`/S3), whose Qualcomm PDC wake path honors the PMIC RTC alarm,
// without any payload or protocol change. Absent → `freeze` (the 328 default).
#[cfg(target_os = "linux")]
const N_SILVER_SUSPEND_STATE_PATH: &str = "/expose-rung10-suspend-state";
#[cfg(target_os = "linux")]
const N_SILVER_SUSPEND_STATE_FREEZE: &str = "freeze";
#[cfg(target_os = "linux")]
const N_SILVER_SUSPEND_STATE_MEM: &str = "mem";
#[cfg(target_os = "linux")]
const SYSTEM_MEM_SLEEP_PATH: &str = "/sys/power/mem_sleep";
// @ref LLP 0157#10-suspend-and-wake — candidates 328/329 proved the phone
// enters s2idle and deep S3 but rtc0 wakes neither. `/sys/power/pm_test`
// (CONFIG_PM_DEBUG) runs the suspend path to a chosen depth and auto-resumes
// after ~5 s with NO wake source, so it cannot wedge the phone. It proves the
// full device/display/state quiesce+restore chain, isolating the remaining
// problem to the real hardware wake. Absent file or "none" → a real suspend.
#[cfg(target_os = "linux")]
const N_SILVER_PM_TEST_IMAGE_PATH: &str = "/expose-rung10-pm-test";
#[cfg(target_os = "linux")]
const SYSTEM_PM_TEST_PATH: &str = "/sys/power/pm_test";
// @ref LLP 0157#10-suspend-and-wake — candidate 331 proved the DSI panel
// resume hangs (`dsi_ctrl_dma_cmd_wait_for_done`) because the resident CRTC
// stays ACTIVE=1 across suspend, so the post-resume present is a flip that
// never re-runs `dsi_display_disable`→`enable`. When this image file selects
// `full-modeset`, the post-resume wake first drives ACTIVE=0 then a full
// ACTIVE 0→1 atomic modeset (reusing the 297-317 backend path) to force a
// clean panel re-init. Absent/`off` → the plain flip (328-331 behaviour).
#[cfg(target_os = "linux")]
const N_SILVER_RESUME_REINIT_IMAGE_PATH: &str = "/expose-rung10-resume-reinit";
#[cfg(target_os = "linux")]
const N_SILVER_RESUME_REINIT_FULL_MODESET: &str = "full-modeset";
#[cfg(target_os = "linux")]
const N_SILVER_PM_TEST_LEVELS: &[&str] =
    &["freezer", "devices", "platform", "processors", "core"];
#[cfg(target_os = "linux")]
const WAKEUP_SOURCES_PATH: &str = "/sys/kernel/debug/wakeup_sources";
#[cfg(target_os = "linux")]
const N_SILVER_CHECKPOINT_OUTPUT_PATH: &str = "/tmp/expose-control/exact-touch-output.txt";
#[cfg(target_os = "linux")]
const N_SILVER_CHECKPOINT_REPLAY_MAX_BYTES: u64 = 131_072;
#[cfg(target_os = "linux")]
const N_SILVER_CHECKPOINT_REPLAY_MAX_RECORDS: usize = 64;
#[cfg(target_os = "linux")]
const KERNEL_CRTC_REACTIVATE_PATH: &str = "/sys/kernel/debug/dri/0/exact_reactivate";
const DIRECT_SCROLL_RUN_TARGET: &str = "direct-scroll";
const TEXT_INPUT_RUN_TARGET: &str = "text-input";
const SCROLL_PROOF_EVERY_N_ENV: &str = "EXPOSE_SCROLL_PROOF_EVERY_N";
const DEFAULT_SCROLL_PROOF_EVERY_N: usize = 30;
#[cfg(target_os = "linux")]
const GPU_COMPOSITOR_ENV: &str = "EXPOSE_GPU_COMPOSITOR";
#[cfg(target_os = "linux")]
const GPU_DRIVER_ENV: &str = "EXPOSE_GPU_DRIVER";
#[cfg(target_os = "linux")]
const BATTERY_CURRENT_PATH: &str = "/sys/class/power_supply/battery/current_now";
#[cfg(target_os = "linux")]
const BATTERY_VOLTAGE_PATH: &str = "/sys/class/power_supply/battery/voltage_now";
#[cfg(target_os = "linux")]
const KGSL_GPUBUSY_PATH: &str = "/sys/class/kgsl/kgsl-3d0/gpubusy";
#[cfg(target_os = "linux")]
const RUNG20_SENSOR_CLIENT: &str = "/expose-ssc-sensors";
#[cfg(target_os = "linux")]
const RUNG20_SENSOR_TRANSCRIPT: &str = "/tmp/expose-control/rung20-sensor-ui-transcript.txt";

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
enum RunTarget {
    Counter,
    DirectScroll,
    TextInput,
}

#[cfg(target_os = "linux")]
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
enum Stage0SuspendMode {
    Off,
    DisplayTimed5,
    SystemFreeze5,
}

#[cfg(target_os = "linux")]
impl Stage0SuspendMode {
    fn from_environment(stage0_noncredit: bool) -> Result<Self> {
        let Some(value) = env::var_os(SUSPEND_MODE_ENV) else {
            return Ok(Self::Off);
        };
        if !stage0_noncredit {
            return Err(format!(
                "{SUSPEND_MODE_ENV} is restricted to stage0 noncredit runs"
            ));
        }
        match value.to_str() {
            Some(DISPLAY_TIMED_5_SUSPEND_MODE) => Ok(Self::DisplayTimed5),
            Some(SYSTEM_FREEZE_5_SUSPEND_MODE) => Ok(Self::SystemFreeze5),
            _ => Err(format!(
                "{SUSPEND_MODE_ENV} must be {DISPLAY_TIMED_5_SUSPEND_MODE} or {SYSTEM_FREEZE_5_SUSPEND_MODE}"
            )),
        }
    }

    const fn off_seconds(self) -> Option<u64> {
        match self {
            Self::Off => None,
            Self::DisplayTimed5 | Self::SystemFreeze5 => Some(5),
        }
    }

    const fn uses_system_freeze(self) -> bool {
        matches!(self, Self::SystemFreeze5)
    }
}

#[cfg(target_os = "linux")]
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
enum NSilverUsbLinkPolicy {
    AttendedPhysical,
    PhoneSelfDisconnect,
}

#[cfg(target_os = "linux")]
impl NSilverUsbLinkPolicy {
    fn from_image(mode: Stage0SuspendMode) -> Result<Self> {
        if !mode.uses_system_freeze() {
            return Ok(Self::AttendedPhysical);
        }
        match fs::read_to_string(N_SILVER_USB_LINK_POLICY_PATH) {
            Ok(text) => Self::parse(text.trim()),
            Err(error) if error.kind() == std::io::ErrorKind::NotFound => {
                Ok(Self::AttendedPhysical)
            }
            Err(error) => Err(format!(
                "cannot read {N_SILVER_USB_LINK_POLICY_PATH}: {error}"
            )),
        }
    }

    fn parse(value: &str) -> Result<Self> {
        match value {
            N_SILVER_USB_LINK_POLICY_ATTENDED_PHYSICAL => Ok(Self::AttendedPhysical),
            N_SILVER_USB_LINK_POLICY_SELF_DISCONNECT => Ok(Self::PhoneSelfDisconnect),
            other => Err(format!(
                "{N_SILVER_USB_LINK_POLICY_PATH} must be {N_SILVER_USB_LINK_POLICY_ATTENDED_PHYSICAL} or {N_SILVER_USB_LINK_POLICY_SELF_DISCONNECT}, not {}",
                compact_marker_text(other)
            )),
        }
    }

    const fn name(self) -> &'static str {
        match self {
            Self::AttendedPhysical => N_SILVER_USB_LINK_POLICY_ATTENDED_PHYSICAL,
            Self::PhoneSelfDisconnect => N_SILVER_USB_LINK_POLICY_SELF_DISCONNECT,
        }
    }

    const fn link_confirmation(self) -> &'static str {
        match self {
            Self::AttendedPhysical => "real-touch-done-button",
            Self::PhoneSelfDisconnect => "phone-self-disconnect",
        }
    }
}

fn selected_run_target(stage0_noncredit: bool) -> Result<RunTarget> {
    select_run_target(
        env::var_os(RUN_TARGET_ENV).as_deref(),
        stage0_noncredit,
        env::var_os("EXPOSE_HAPTIC_MODE").is_some(),
        env::var_os("EXPOSE_GLYPH_MODE").is_some(),
    )
}

fn select_run_target(
    value: Option<&std::ffi::OsStr>,
    stage0_noncredit: bool,
    haptic_selected: bool,
    glyph_selected: bool,
) -> Result<RunTarget> {
    let target = match value {
        None => RunTarget::Counter,
        Some(value) if value == "counter" => RunTarget::Counter,
        Some(value) if value == DIRECT_SCROLL_RUN_TARGET => RunTarget::DirectScroll,
        Some(value) if value == TEXT_INPUT_RUN_TARGET => RunTarget::TextInput,
        Some(value) => {
            return Err(format!(
                "{RUN_TARGET_ENV} must be counter, {DIRECT_SCROLL_RUN_TARGET}, or {TEXT_INPUT_RUN_TARGET}, got {value:?}"
            ));
        }
    };
    if matches!(target, RunTarget::DirectScroll | RunTarget::TextInput) {
        if !stage0_noncredit {
            return Err(format!(
                "{RUN_TARGET_ENV}={} is restricted to stage0 noncredit runs",
                if target == RunTarget::DirectScroll {
                    DIRECT_SCROLL_RUN_TARGET
                } else {
                    TEXT_INPUT_RUN_TARGET
                }
            ));
        }
        if haptic_selected || glyph_selected {
            return Err(format!(
                "{RUN_TARGET_ENV}={} cannot be combined with EXPOSE_HAPTIC_MODE or EXPOSE_GLYPH_MODE",
                if target == RunTarget::DirectScroll {
                    DIRECT_SCROLL_RUN_TARGET
                } else {
                    TEXT_INPUT_RUN_TARGET
                }
            ));
        }
    }
    Ok(target)
}
#[cfg(target_os = "linux")]
const HAPTIC_MODE_ENV: &str = "EXPOSE_HAPTIC_MODE";
#[cfg(target_os = "linux")]
const QPNP_VIBRATOR_LDO_MODE: &str = "qpnp-vibrator-ldo";
#[cfg(target_os = "linux")]
const QPNP_VIBRATOR_LDO_MODULE: &str = "leds_qpnp_vibrator_ldo";
#[cfg(target_os = "linux")]
const QPNP_VIBRATOR_PULSE_MS: u64 = 20;
#[cfg(target_os = "linux")]
const RT6010_STOCK_RTP_MODE: &str = "rt6010-stock-rtp";
#[cfg(target_os = "linux")]
const RT6010_DRIVER_MODULE: &str = "hapticdrv";
#[cfg(target_os = "linux")]
const RT6010_DRIVER_NAME: &str = "haptic_rt";
#[cfg(target_os = "linux")]
const RT6010_I2C_NODE: &str = "/sys/bus/i2c/devices/2-005f";
#[cfg(target_os = "linux")]
const RT6010_LED_CONTROL_NODE: &str = "/sys/class/leds/vibrator_nt";
#[cfg(target_os = "linux")]
const RT6010_MISC_DEVICE: &str = "/dev/aw86927_haptic";
#[cfg(target_os = "linux")]
const RT6010_CONFIG_PATH: &str = "/lib/firmware/haptic_config.bin";
#[cfg(target_os = "linux")]
const RT6010_CONFIG_BYTES: usize = 357;
#[cfg(target_os = "linux")]
const RT6010_CONFIG_SHA256: &str =
    "3e36b3f455f0d67135e94312533c4f70685d68d881e89406194b6c82540d815d";
#[cfg(target_os = "linux")]
const RT6010_GET_HWINFO_IOCTL: std::os::raw::c_ulong = 0x5203;
#[cfg(target_os = "linux")]
const RT6010_SETTING_GAIN_IOCTL: std::os::raw::c_ulong = 0x5205;
#[cfg(target_os = "linux")]
const RT6010_RTP_IOCTL: std::os::raw::c_ulong = 0x5209;
const RT6010_GET_F0_IOCTL: std::os::raw::c_ulong = 0x5211;
#[cfg(target_os = "linux")]
const RT6010_STOP_IOCTL: std::os::raw::c_ulong = 0x5212;
#[cfg(target_os = "linux")]
const RT6010_EXPECTED_HWINFO: i32 = 7;
#[cfg(target_os = "linux")]
const RT6010_MIN_F0: i32 = 1600;

#[cfg(target_os = "linux")]
const RT6010_MAX_F0: i32 = 1800;
#[cfg(target_os = "linux")]
const RT6010_STOCK_RTP_GAIN: u32 = 127;
#[cfg(target_os = "linux")]
const RT6010_STOCK_RTP_SHA256: &str =
    "e24178616a35f1a849b52fb513fca01f3e071cf56f5fde0185ed1bdc673deb0b";
#[cfg(target_os = "linux")]
const RT6010_STOCK_RTP: [u8; 100] = [
    0x0c, 0x1d, 0x44, 0x62, 0x70, 0x74, 0x74, 0x72, 0x6f, 0x6c, 0x68, 0x64, 0x60, 0x5d, 0x57, 0x4d,
    0x3a, 0x13, 0xd2, 0x9c, 0x88, 0x82, 0x84, 0x8b, 0x93, 0x9b, 0xa5, 0xae, 0xb7, 0xc1, 0xca, 0xd4,
    0xe2, 0xfb, 0x1d, 0x36, 0x3d, 0x3c, 0x35, 0x2b, 0x20, 0x14, 0x08, 0xfd, 0xf3, 0xea, 0xe2, 0xde,
    0xe0, 0xec, 0xff, 0x0c, 0x15, 0x1d, 0x26, 0x2e, 0x37, 0x41, 0x4a, 0x54, 0x5c, 0x63, 0x66, 0x61,
    0x50, 0x24, 0xec, 0xc9, 0xb9, 0xb1, 0xab, 0xa7, 0xa4, 0xa0, 0x9c, 0x99, 0x96, 0x94, 0x93, 0x97,
    0xa2, 0xbd, 0xe0, 0xf2, 0xf9, 0xfd, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
    0x00, 0x00, 0x00, 0x00,
];
#[cfg(target_os = "linux")]
const RT6010_STOP_AFTER_MS: u64 = 20;
#[cfg(target_os = "linux")]
const GLYPH_MODE_ENV: &str = "EXPOSE_GLYPH_MODE";
#[cfg(target_os = "linux")]
const AW20144_GLYPH_MODE: &str = "glyph-aw20144";
#[cfg(target_os = "linux")]
const AW20144_DRIVER_MODULE: &str = "leds_aw20144";
#[cfg(target_os = "linux")]
const AW20144_GLYPH_LEVEL: u32 = 64;
#[cfg(target_os = "linux")]
const AW20144_GLYPH_HOLD_MS: u64 = 400;
#[cfg(target_os = "linux")]
const AW20144_I2C_INVENTORY_MAX_DEVICES: usize = 1024;
#[cfg(target_os = "linux")]
const AW20144_I2C_NAME_MAX_BYTES: usize = 256;
#[cfg(target_os = "linux")]
const MARKER_MODE_ENV: &str = "EXPOSE_MARKER_MODE";
#[cfg(target_os = "linux")]
const STAGE0_ACM_FD_ENV: &str = "EXPOSE_STAGE0_ACM_FD";
#[cfg(target_os = "linux")]
const N_SILVER_PHYSICAL_DISCONNECT_TIMEOUT_SECONDS: u64 = 300;
#[cfg(target_os = "linux")]
const N_SILVER_PHYSICAL_RECONNECT_TIMEOUT_SECONDS: u64 = 120;
#[cfg(target_os = "linux")]
const N_SILVER_PHYSICAL_RECONNECT_TOKEN: &str = "RUNG10_USB_RECONNECTED_00339362A000940";
#[cfg(target_os = "linux")]
const S1B_DRY_MODE: &str = "s1b-dry";
#[cfg(target_os = "linux")]
const S1B_MARK_MODE: &str = "s1b-mark";
#[cfg(target_os = "linux")]
const S1B_READMARK_MODE: &str = "s1b-readmark";
#[cfg(target_os = "linux")]
const MARKER_METADATA_ROOT: &str = "/expose-metadata";
#[cfg(target_os = "linux")]
const MARKER_D6_DIR: &str = "/expose-metadata/d6";
#[cfg(target_os = "linux")]
const MARKER_FILE: &str = "/expose-metadata/d6/marker.txt";
#[cfg(target_os = "linux")]
const MARKER_TMP_FILE: &str = "/expose-metadata/d6/marker.txt.tmp";
#[cfg(target_os = "linux")]
const MARKER_INVENTORY_MAX_ENTRIES: usize = 512;
#[cfg(target_os = "linux")]
const MARKER_INVENTORY_MAX_DEPTH: usize = 6;
// The reduced snapshot is HASH-ONLY: it never streams file content. A per-file
// path+size+sha256 manifest is the LLP 0107 pre-write baseline (post-write
// re-hash proves nothing else changed), the write only creates d6/ so content
// preservation is unnecessary, and streaming ~25 KB of base64 over the slow ACM
// serial intermittently overran the session window before inventory-complete.
// Hash-only also guarantees NO file content (incl. FBE keys) ever reaches the
// log.
// @ref LLP 0162#72-marker-protocol-per-llp-0107-evidence-discipline — reduced
// snapshot; see issues/20260811-inventory-hash-only-reduced-snapshot.md
#[cfg(target_os = "linux")]
const MARKER_PRESERVE_CONTENT: bool = false;
#[cfg(target_os = "linux")]
const MARKER_PRESERVE_MAX_BYTES: u64 = 32 * 1024;
#[cfg(target_os = "linux")]
const MARKER_PRESERVE_B64_CHUNK: usize = 200;
#[cfg(target_os = "linux")]
// Token delivery waits for ACM enumeration (~40s on the degraded link); 120s
// leaves comfortable margin while staying well below Exact's 300s touch window.
const MARKER_TOKEN_WAIT_SECONDS: u64 = 120;
#[cfg(target_os = "linux")]
const MARKER_TOKEN_LINE_MAX_BYTES: usize = 128;
#[cfg(target_os = "linux")]
const MARKER_FILE_MAX_BYTES: usize = 4096;
#[cfg(target_os = "linux")]
const MARKER_DRY_MAX_ENTRIES: usize = 512;
// A7 free-space floor: the write is tiny, but a metadata partition with less
// than this free must fail closed rather than risk an ENOSPC mid-write.
#[cfg(target_os = "linux")]
const MARKER_MIN_FREE_BYTES: u64 = 256 * 1024;
#[cfg(target_os = "linux")]
const MARKER_OPEN_NOFOLLOW: i32 = 0x0002_0000;
// @ref LLP 0157#2-real-text — the stage0 phone composition is deliberately
// large enough to read and tap while preserving Exact's logical geometry.
const STAGE0_PHONE_SCALE: u32 = 3;
const STAGE0_ATTENDED_SECONDS: u64 = 5 * 60;
const CAMERA_FRAME_HOLD_SECONDS: u64 = 60;
const STAGE0_DONE_X: u32 = 92;
const STAGE0_DONE_Y: u32 = 184;
const STAGE0_DONE_WIDTH: u32 = 136;
const STAGE0_DONE_HEIGHT: u32 = 44;
const STAGE0_MARKER_STRIP_X: u32 = 4;
const STAGE0_MARKER_STRIP_Y: u32 = 146;
const STAGE0_MARKER_STRIP_WIDTH: u32 = 312;
const STAGE0_MARKER_STRIP_HEIGHT: u32 = 32;
#[cfg(target_os = "linux")]
const TOUCH_SWAP_AXES_ENV: &str = "EXPOSE_TOUCH_SWAP_AXES";
#[cfg(target_os = "linux")]
const TOUCH_INVERT_X_ENV: &str = "EXPOSE_TOUCH_INVERT_X";
#[cfg(target_os = "linux")]
const TOUCH_INVERT_Y_ENV: &str = "EXPOSE_TOUCH_INVERT_Y";
#[cfg(target_os = "linux")]
const TOUCH_WAIT_SECONDS_ENV: &str = "EXPOSE_TOUCH_WAIT_SECONDS";
// @ref LLP 0151#routine-successor-transaction-binding — the routine retry
// has a fresh process/unit namespace distinct from its consumed predecessor.
const TRANSIENT_UNIT_ENV: &str = "EXPOSE_LLP0151_R4_TRANSIENT_UNIT";
const PREDECESSOR_TRANSIENT_UNIT_ENV: &str = "EXPOSE_LLP0151_R3_TRANSIENT_UNIT";
const EARLIER_TRANSIENT_UNIT_ENV: &str = "EXPOSE_LLP0151_R2_TRANSIENT_UNIT";
const INITIAL_TRANSIENT_UNIT_ENV: &str = "EXPOSE_LLP0151_R1_TRANSIENT_UNIT";
const LEGACY_TRANSIENT_UNIT_ENV: &str = "EXPOSE_LLP0150_TRANSIENT_UNIT";
const COUNTER_PROTOCOL_SCHEMA: &str =
    "pkg:m2/protocol-frame#sha256:46542756e962c0215b2d2ed2885047ca27a741e3f35ed8f4c75431dba5d8b217";
// @ref LLP 0150#required-producer-parity-and-adversarial-fixtures — the
// producer parity transaction has a fixed identity distinct from Sessions A/B.
const SELF_CHECK_OWNER: Ownership = Ownership {
    app: AppOwnerId(0x4558_504f_5347),
    root: RootId(0x4558_4143_5403),
    surface: SurfaceId(0x4558_5355_5248),
    generation: Generation(3),
};
// @ref LLP 0147#admitted-pixel-transaction — the two real sessions share no
// Expose owner, root, surface, or generation identity.
const SESSION_A_OWNER: Ownership = Ownership {
    app: AppOwnerId(0x4558_504f_5345),
    root: RootId(0x4558_4143_5401),
    surface: SurfaceId(0x4558_5355_5246),
    generation: Generation(1),
};
const SESSION_B_OWNER: Ownership = Ownership {
    app: AppOwnerId(0x4558_504f_5346),
    root: RootId(0x4558_4143_5402),
    surface: SurfaceId(0x4558_5355_5247),
    generation: Generation(2),
};

#[derive(Debug)]
struct Candidate {
    projection: NormalizedProjection,
    frames: Vec<ReplayFrame>,
    button_rect: Rect,
    projection_identity: Value,
    exact_semantics: String,
}

#[derive(Debug)]
struct ScrollCandidate {
    projection: NormalizedScrollProjection,
    frames: Vec<ReplayFrame>,
    exact_semantics: String,
}

#[derive(Debug)]
struct TextInputCandidate {
    projection: NormalizedTextInputProjection,
    frames: Vec<ReplayFrame>,
    exact_semantics: String,
}

#[derive(Debug)]
struct ProducerStart {
    candidate: Candidate,
    worker_pid: u32,
}

// @ref LLP 0137#stock-kmi-kernel-module-contract — this marker positively
// declares a different, non-qualifying image contract; it is never evidence
// that item-12 hardening or its evidence sinks passed.
#[derive(Clone, Debug, Deserialize)]
#[serde(deny_unknown_fields)]
struct NoncreditImageMarker {
    archive_installed_build_relation: String,
    artifact_name: String,
    image_class: String,
    installed_build: String,
    llp_0137_item_12_qualified: bool,
    llp_0147_developer_pixel_proof: bool,
    llp_0151_credit: bool,
    manifest_sha256: String,
    module_archive_build: String,
    module_load_force: bool,
    module_load_manifest_sha256: String,
    module_load_ordered_count: u32,
    module_sig_protect: bool,
    schema_version: u32,
}

impl NoncreditImageMarker {
    fn validate(self) -> Result<Self> {
        if self.schema_version != 1 {
            return Err(format!(
                "unsupported noncredit image marker schema_version {}",
                self.schema_version
            ));
        }
        if self.image_class != "noncredit-diagnostic" {
            return Err("image marker does not declare noncredit-diagnostic".into());
        }
        if !self.artifact_name.ends_with("-noncredit-diagnostic")
            || !marker_atom(&self.artifact_name, 128)
        {
            return Err("image marker has an invalid noncredit artifact name".into());
        }
        if self.llp_0137_item_12_qualified
            || self.llp_0147_developer_pixel_proof
            || self.llp_0151_credit
        {
            return Err(
                "noncredit image marker contains a positive credit or qualification claim".into(),
            );
        }
        if self.module_load_force {
            return Err("noncredit image marker requests forbidden module force-loading".into());
        }
        if self.module_load_ordered_count == 0 || self.module_load_ordered_count > 4096 {
            return Err("noncredit image marker has an invalid ordered module count".into());
        }
        if !marker_atom(&self.module_archive_build, 128) || !marker_atom(&self.installed_build, 128)
        {
            return Err("noncredit image marker has an invalid build identity".into());
        }
        match self.archive_installed_build_relation.as_str() {
            "match-declared" if self.module_archive_build == self.installed_build => {}
            "mismatch-acknowledged" if self.module_archive_build != self.installed_build => {}
            "match-declared" | "mismatch-acknowledged" => {
                return Err(
                    "noncredit image marker build identities contradict their declared relation"
                        .into(),
                )
            }
            _ => {
                return Err(
                    "noncredit image marker omits an understood archive/installed relation".into(),
                )
            }
        }
        if !marker_sha256(&self.manifest_sha256) {
            return Err("noncredit image marker manifest_sha256 is not lowercase SHA-256".into());
        }
        if !marker_sha256(&self.module_load_manifest_sha256) {
            return Err(
                "noncredit image marker module_load_manifest_sha256 is not lowercase SHA-256"
                    .into(),
            );
        }
        Ok(self)
    }

    #[cfg(target_os = "linux")]
    fn telemetry(&self) -> String {
        format!(
            "image_class={} artifact_name={} llp_0137_item_12_qualified=false llp_0147_developer_pixel_proof=false llp_0151_credit=false module_archive_build={} installed_build={} archive_installed_build_relation={} module_load_force=false module_load_manifest_sha256={} module_load_ordered_count={} module_sig_protect={} noncredit_manifest_sha256={}",
            self.image_class,
            self.artifact_name,
            self.module_archive_build,
            self.installed_build,
            self.archive_installed_build_relation,
            self.module_load_manifest_sha256,
            self.module_load_ordered_count,
            self.module_sig_protect,
            self.manifest_sha256,
        )
    }
}

fn marker_atom(value: &str, maximum: usize) -> bool {
    !value.is_empty()
        && value.len() <= maximum
        && value
            .as_bytes()
            .first()
            .is_some_and(|byte| byte.is_ascii_alphanumeric())
        && value
            .bytes()
            .all(|byte| byte.is_ascii_alphanumeric() || matches!(byte, b'.' | b'_' | b'-'))
}

fn marker_sha256(value: &str) -> bool {
    value.len() == 64
        && value
            .bytes()
            .all(|byte| byte.is_ascii_digit() || (b'a'..=b'f').contains(&byte))
}

fn parse_noncredit_image_marker(bytes: &[u8]) -> Result<NoncreditImageMarker> {
    if bytes.is_empty() || bytes.len() as u64 > NONCREDIT_IMAGE_MARKER_MAX_BYTES {
        return Err("noncredit image marker is empty or oversized".into());
    }
    serde_json::from_slice::<NoncreditImageMarker>(bytes)
        .map_err(|error| format!("noncredit image marker is invalid: {error}"))?
        .validate()
}

#[cfg(target_os = "linux")]
fn load_noncredit_image_marker() -> Result<NoncreditImageMarker> {
    let path = PathBuf::from(NONCREDIT_IMAGE_MARKER_PATH);
    let before = fs::symlink_metadata(&path)
        .map_err(|error| format!("cannot stat {}: {error}", path.display()))?;
    if !before.is_file() || before.file_type().is_symlink() {
        return Err(format!("{} is not a plain marker file", path.display()));
    }
    if before.len() == 0 || before.len() > NONCREDIT_IMAGE_MARKER_MAX_BYTES {
        return Err(format!("{} is empty or oversized", path.display()));
    }
    let bytes =
        fs::read(&path).map_err(|error| format!("cannot read {}: {error}", path.display()))?;
    let after = fs::symlink_metadata(&path)
        .map_err(|error| format!("cannot restat {}: {error}", path.display()))?;
    if before.dev() != after.dev()
        || before.ino() != after.ino()
        || before.len() != after.len()
        || before.mtime() != after.mtime()
        || bytes.len() as u64 != before.len()
    {
        return Err(format!("{} changed while being read", path.display()));
    }
    parse_noncredit_image_marker(&bytes)
}

#[derive(Clone, Copy, Debug)]
struct ProducerShutdown {
    worker_process_id: u32,
    shutdown_host_sequence: u64,
    close_producer_sequence: u64,
    acknowledged_host_sequence: u64,
}

enum ProducerCommand {
    Accept(Sender<Result<()>>),
    Dispatch {
        root_id: String,
        generation: u64,
        handler_id: u32,
        correlation_id: String,
        reply: Sender<Result<NormalizedActionDispatch>>,
    },
    Receive(Sender<Result<Candidate>>),
    Shutdown(Sender<Result<ProducerShutdown>>),
}

struct ProducerThread {
    commands: Option<Sender<ProducerCommand>>,
    join: Option<thread::JoinHandle<()>>,
}

#[derive(Clone, Debug)]
struct SemanticRow {
    id: u32,
    parent: Option<u32>,
    tag: String,
    test_id: Option<String>,
    accessibility_role: Option<String>,
    accessibility_label: Option<String>,
    text: Option<String>,
    children: Vec<u32>,
    props: Map<String, Value>,
    style: Map<String, Value>,
    behaviors: Option<Map<String, Value>>,
}

#[derive(Clone, Debug)]
struct ProcfsProcessIdentity {
    pid: u32,
    start_ticks: u64,
    process_group: u32,
    executable: PathBuf,
    executable_sha256: String,
    executable_device: u64,
    executable_inode: u64,
    executable_len: u64,
}

#[derive(Clone, Debug)]
enum ProcessIdentity {
    DeveloperPixelProof {
        procfs: ProcfsProcessIdentity,
        cgroup_path: String,
        transient_unit: String,
    },
    Stage0Noncredit {
        procfs: ProcfsProcessIdentity,
    },
}

impl ProcessIdentity {
    fn procfs(&self) -> &ProcfsProcessIdentity {
        match self {
            Self::DeveloperPixelProof { procfs, .. } | Self::Stage0Noncredit { procfs } => procfs,
        }
    }
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
enum ProofCadence {
    Full,
    FlipOnlySampled,
}

impl ProofCadence {
    const fn marker(self) -> &'static str {
        match self {
            Self::Full => "full",
            Self::FlipOnlySampled => "flip-only-sampled",
        }
    }
}

trait CadencedFramePresenter {
    fn prepare_full_proof(&mut self) -> Result<()> {
        Ok(())
    }

    fn present(&mut self) -> Result<()>;
    fn readback_and_prove(&mut self) -> Result<()>;
}

fn execute_present_with_cadence(
    presenter: &mut impl CadencedFramePresenter,
    cadence: ProofCadence,
) -> Result<()> {
    if cadence == ProofCadence::Full {
        presenter.prepare_full_proof()?;
    }
    presenter.present()?;
    if cadence == ProofCadence::Full {
        presenter.readback_and_prove()?;
    }
    Ok(())
}

trait DrmFrameProof {
    fn present_with_cadence(
        &mut self,
        label: &str,
        source: &Frame,
        cadence: ProofCadence,
    ) -> Result<()>;

    fn present_and_prove(&mut self, label: &str, source: &Frame) -> Result<()> {
        self.present_with_cadence(label, source, ProofCadence::Full)
    }

    fn present_with_cadence_translated(
        &mut self,
        label: &str,
        source: &Frame,
        cadence: ProofCadence,
        translate_y_device: i32,
    ) -> Result<()> {
        let _ = translate_y_device; // non-DRM presenters ignore the present translation
        self.present_with_cadence(label, source, cadence)
    }

    #[cfg(target_os = "linux")]
    fn suspend_and_resume(
        &mut self,
        _label: &str,
        _source: &Frame,
        _off_seconds: u64,
    ) -> Result<()> {
        Err("DRM proof backend does not implement suspend/wake".into())
    }

    #[cfg(target_os = "linux")]
    fn reinit_display_full_modeset_after_resume(
        &mut self,
        _label: &str,
        _source: &Frame,
    ) -> Result<()> {
        Err("DRM proof backend does not implement post-resume re-init".into())
    }

    #[cfg(target_os = "linux")]
    fn touch_viewport(&self, source: &Frame) -> Result<TargetViewport>;
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
struct ScrollProofDecision {
    cadence: ProofCadence,
    gesture_frame: u64,
    interior_move: Option<u64>,
    completes_gesture: bool,
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
struct ScrollProofSummary {
    frames: u64,
    interior_moves: u64,
    full_frames: u64,
    flip_only_frames: u64,
}

#[derive(Debug)]
struct ActiveScrollProof {
    frames: u64,
    interior_moves: u64,
    full_frames: u64,
    flip_only_frames: u64,
}

#[derive(Debug)]
struct ScrollProofCadencePolicy {
    every_n: usize,
    active: Option<ActiveScrollProof>,
}

impl ScrollProofCadencePolicy {
    fn new(every_n: usize) -> Result<Self> {
        if every_n == 0 {
            return Err("direct-scroll proof cadence must be nonzero".into());
        }
        Ok(Self {
            every_n,
            active: None,
        })
    }

    // @ref LLP 0163#the-decision — receipt-authenticated scroll frames keep
    // full proof at gesture boundaries and a visible sampled interior cadence.
    fn next(&mut self, phase: PointerPhase) -> Result<ScrollProofDecision> {
        match phase {
            PointerPhase::Down => {
                if self.active.is_some() {
                    return Err("direct-scroll proof cadence saw nested gesture Down".into());
                }
                self.active = Some(ActiveScrollProof {
                    frames: 0,
                    interior_moves: 0,
                    full_frames: 0,
                    flip_only_frames: 0,
                });
                Ok(ScrollProofDecision {
                    cadence: ProofCadence::Full,
                    gesture_frame: 1,
                    interior_move: None,
                    completes_gesture: false,
                })
            }
            PointerPhase::Moved => {
                let active = self.active.as_mut().ok_or_else(|| {
                    "direct-scroll proof cadence saw Moved before Down".to_owned()
                })?;
                active.interior_moves = active.interior_moves.checked_add(1).ok_or_else(|| {
                    "direct-scroll proof interior move count overflowed".to_owned()
                })?;
                let move_number = active.interior_moves;
                let cadence = if move_number % self.every_n as u64 == 0 {
                    ProofCadence::Full
                } else {
                    ProofCadence::FlipOnlySampled
                };
                let gesture_frame = active
                    .frames
                    .checked_add(1)
                    .ok_or_else(|| "direct-scroll proof frame count overflowed".to_owned())?;
                Ok(ScrollProofDecision {
                    cadence,
                    gesture_frame,
                    interior_move: Some(move_number),
                    completes_gesture: false,
                })
            }
            PointerPhase::Up => {
                let active = self
                    .active
                    .as_ref()
                    .ok_or_else(|| "direct-scroll proof cadence saw Up before Down".to_owned())?;
                let gesture_frame = active
                    .frames
                    .checked_add(1)
                    .ok_or_else(|| "direct-scroll proof frame count overflowed".to_owned())?;
                Ok(ScrollProofDecision {
                    cadence: ProofCadence::Full,
                    gesture_frame,
                    interior_move: None,
                    completes_gesture: true,
                })
            }
        }
    }

    fn record_presented(
        &mut self,
        decision: ScrollProofDecision,
    ) -> Result<Option<ScrollProofSummary>> {
        let active = self
            .active
            .as_mut()
            .ok_or_else(|| "direct-scroll proof result has no active gesture".to_owned())?;
        if decision.gesture_frame != active.frames + 1 {
            return Err("direct-scroll proof result is out of gesture order".into());
        }
        active.frames = active
            .frames
            .checked_add(1)
            .ok_or_else(|| "direct-scroll proof frame count overflowed".to_owned())?;
        match decision.cadence {
            ProofCadence::Full => {
                active.full_frames = active
                    .full_frames
                    .checked_add(1)
                    .ok_or_else(|| "direct-scroll full proof count overflowed".to_owned())?;
            }
            ProofCadence::FlipOnlySampled => {
                active.flip_only_frames = active
                    .flip_only_frames
                    .checked_add(1)
                    .ok_or_else(|| "direct-scroll flip-only count overflowed".to_owned())?;
            }
        }
        if !decision.completes_gesture {
            return Ok(None);
        }
        let active = self
            .active
            .take()
            .expect("active gesture was checked above");
        Ok(Some(ScrollProofSummary {
            frames: active.frames,
            interior_moves: active.interior_moves,
            full_frames: active.full_frames,
            flip_only_frames: active.flip_only_frames,
        }))
    }

    fn take_incomplete_summary(&mut self) -> Option<ScrollProofSummary> {
        self.active.take().map(|active| ScrollProofSummary {
            frames: active.frames,
            interior_moves: active.interior_moves,
            full_frames: active.full_frames,
            flip_only_frames: active.flip_only_frames,
        })
    }
}

fn parse_scroll_proof_every_n(value: Option<&std::ffi::OsStr>) -> Result<usize> {
    let Some(value) = value else {
        return Ok(DEFAULT_SCROLL_PROOF_EVERY_N);
    };
    let value = value
        .to_str()
        .ok_or_else(|| format!("{SCROLL_PROOF_EVERY_N_ENV} is not valid UTF-8"))?;
    let every_n = value.parse::<usize>().map_err(|_| {
        format!("{SCROLL_PROOF_EVERY_N_ENV} must be a positive integer, got {value:?}")
    })?;
    if every_n == 0 {
        return Err(format!(
            "{SCROLL_PROOF_EVERY_N_ENV} must be a positive integer"
        ));
    }
    Ok(every_n)
}

fn selected_scroll_proof_every_n() -> Result<usize> {
    parse_scroll_proof_every_n(env::var_os(SCROLL_PROOF_EVERY_N_ENV).as_deref())
}

#[cfg(target_os = "linux")]
type ExactDrmPresenter = expose_backend_drm::DrmPresenter<
    expose_backend_drm_linux::DrmSession<expose_backend_drm_linux_sys::LinuxKernelDrm>,
>;

#[cfg(target_os = "linux")]
#[derive(Clone, Debug, Deserialize)]
#[serde(deny_unknown_fields)]
struct GpuCompositionStats {
    api_version: u32,
    device_id: u32,
    device_name: String,
    driver_version: u32,
    gpu_duration_ns: f64,
    gpu_ticks: u64,
    kmd: String,
    offset_x: u32,
    offset_y: u32,
    output_height: u32,
    output_width: u32,
    renderer: String,
    scale: u32,
    schema_version: u32,
    source_height: u32,
    source_width: u32,
    submit_wall_ns: u64,
    timestamp_period_ns: f64,
    total_wall_ns: u64,
    vendor_id: u32,
}

#[cfg(target_os = "linux")]
impl GpuCompositionStats {
    fn validate(
        self,
        source: &Frame,
        output_width: u32,
        output_height: u32,
        scale: u32,
        expected_offset_x: u32,
        expected_offset_y: u32,
    ) -> Result<Self> {
        if self.schema_version != 1
            || self.renderer != "mesa-turnip"
            || self.kmd != "kgsl"
            || self.source_width != source.width
            || self.source_height != source.height
            || self.output_width != output_width
            || self.output_height != output_height
            || self.scale != scale
            || self.offset_x != expected_offset_x
            || self.offset_y != expected_offset_y
        {
            return Err(
                "GPU compositor stats do not describe the requested Turnip/KGSL composition".into(),
            );
        }
        if self.device_name.is_empty()
            || self.device_name.len() > 255
            || self
                .device_name
                .bytes()
                .any(|byte| !(0x20..=0x7e).contains(&byte))
        {
            return Err("GPU compositor reported an invalid physical-device name".into());
        }
        if self.gpu_ticks == 0
            || !self.gpu_duration_ns.is_finite()
            || self.gpu_duration_ns <= 0.0
            || !self.timestamp_period_ns.is_finite()
            || self.timestamp_period_ns <= 0.0
            || self.submit_wall_ns == 0
            || self.total_wall_ns < self.submit_wall_ns
        {
            return Err(
                "GPU compositor reported invalid timestamp or wall-clock measurements".into(),
            );
        }
        Ok(self)
    }
}

#[cfg(target_os = "linux")]
struct GpuComposition {
    frame: Frame,
    stats: GpuCompositionStats,
    caller_wall_ns: u128,
}

#[cfg(target_os = "linux")]
#[derive(Debug)]
struct GpuCompositor {
    executable: PathBuf,
    driver: PathBuf,
    workspace: PathBuf,
    sequence: u64,
}

#[cfg(target_os = "linux")]
impl GpuCompositor {
    fn from_environment(require_phone_route: bool) -> Result<Option<Self>> {
        let executable = env::var_os(GPU_COMPOSITOR_ENV).map(PathBuf::from);
        let driver = env::var_os(GPU_DRIVER_ENV).map(PathBuf::from);
        let (Some(executable), Some(driver)) = (executable, driver) else {
            if env::var_os(GPU_COMPOSITOR_ENV).is_some() || env::var_os(GPU_DRIVER_ENV).is_some() {
                return Err(format!(
                    "{GPU_COMPOSITOR_ENV} and {GPU_DRIVER_ENV} must be selected together"
                ));
            }
            return Ok(None);
        };
        if !require_phone_route {
            return Err(
                "the rung-15 GPU compositor is restricted to the pinned phone route".into(),
            );
        }
        Self::require_plain_file(&executable, true, GPU_COMPOSITOR_ENV)?;
        Self::require_plain_file(&driver, false, GPU_DRIVER_ENV)?;

        let temporary_root = Path::new("/tmp");
        if !temporary_root.exists() {
            fs::DirBuilder::new()
                .mode(0o1777)
                .create(temporary_root)
                .map_err(|error| format!("cannot create /tmp for GPU composition: {error}"))?;
        }
        let temporary_metadata = fs::symlink_metadata(temporary_root)
            .map_err(|error| format!("cannot inspect /tmp for GPU composition: {error}"))?;
        if !temporary_metadata.is_dir() || temporary_metadata.file_type().is_symlink() {
            return Err("GPU composition requires /tmp to be a real directory".into());
        }
        let workspace = temporary_root.join(format!("expose-rung15-gpu-{}", std::process::id()));
        fs::DirBuilder::new()
            .mode(0o700)
            .create(&workspace)
            .map_err(|error| {
                format!(
                    "cannot create private GPU workspace {}: {error}",
                    workspace.display()
                )
            })?;

        emit_stage0_marker(&format!(
            "gpu_compositor=armed renderer=mesa-turnip kmd=kgsl executable={} driver={}",
            compact_marker_text(&executable.display().to_string()),
            compact_marker_text(&driver.display().to_string()),
        ));
        Ok(Some(Self {
            executable,
            driver,
            workspace,
            sequence: 0,
        }))
    }

    fn require_plain_file(path: &Path, executable: bool, name: &str) -> Result<()> {
        let metadata = fs::symlink_metadata(path)
            .map_err(|error| format!("cannot inspect {name} {}: {error}", path.display()))?;
        if !metadata.is_file() || metadata.file_type().is_symlink() {
            return Err(format!("{name} {} is not a plain file", path.display()));
        }
        if executable && metadata.permissions().mode() & 0o111 == 0 {
            return Err(format!("{name} {} is not executable", path.display()));
        }
        Ok(())
    }

    fn compose(
        &mut self,
        source: &Frame,
        output_width: u32,
        output_height: u32,
        scale: u32,
        translate_y_device: i32,
    ) -> Result<GpuComposition> {
        self.sequence = self
            .sequence
            .checked_add(1)
            .ok_or_else(|| "GPU composition sequence overflowed".to_owned())?;
        let stem = format!("frame-{:08}", self.sequence);
        let input_path = self.workspace.join(format!("{stem}.input.rgba"));
        let output_path = self.workspace.join(format!("{stem}.output.rgba"));
        let stats_path = self.workspace.join(format!("{stem}.stats.json"));
        fs::write(&input_path, &source.pixels).map_err(|error| {
            format!(
                "cannot write GPU compositor input {}: {error}",
                input_path.display()
            )
        })?;

        let start = Instant::now();
        let status = Command::new(&self.executable)
            .arg(&self.driver)
            .arg(&input_path)
            .arg(&output_path)
            .arg(&stats_path)
            .arg(source.width.to_string())
            .arg(source.height.to_string())
            .arg(output_width.to_string())
            .arg(output_height.to_string())
            .arg(scale.to_string())
            .arg(translate_y_device.to_string())
            .status()
            .map_err(|error| {
                format!(
                    "cannot execute GPU compositor {}: {error}",
                    self.executable.display()
                )
            })?;
        let caller_wall_ns = start.elapsed().as_nanos();
        if !status.success() {
            return Err(format!("GPU compositor exited with {status}"));
        }

        let expected_len = (output_width as usize)
            .checked_mul(output_height as usize)
            .and_then(|pixels| pixels.checked_mul(4))
            .ok_or_else(|| "GPU output byte count overflowed".to_owned())?;
        let output = fs::read(&output_path).map_err(|error| {
            format!(
                "cannot read GPU compositor output {}: {error}",
                output_path.display()
            )
        })?;
        if output.len() != expected_len {
            return Err(format!(
                "GPU compositor returned {} bytes, expected {expected_len}",
                output.len()
            ));
        }
        let stats_bytes = fs::read(&stats_path).map_err(|error| {
            format!(
                "cannot read GPU compositor stats {}: {error}",
                stats_path.display()
            )
        })?;
        let scaled_width = source
            .width
            .checked_mul(scale)
            .ok_or_else(|| "GPU scaled width overflowed".to_owned())?;
        let scaled_height = source
            .height
            .checked_mul(scale)
            .ok_or_else(|| "GPU scaled height overflowed".to_owned())?;
        if scaled_width > output_width || scaled_height > output_height {
            return Err("GPU scaled source does not fit the output mode".into());
        }
        let offset_x = (output_width - scaled_width) / 2;
        let offset_y = (output_height - scaled_height) / 2;
        let stats = serde_json::from_slice::<GpuCompositionStats>(&stats_bytes)
            .map_err(|error| format!("GPU compositor stats are invalid: {error}"))?
            .validate(
                source,
                output_width,
                output_height,
                scale,
                offset_x,
                offset_y,
            )?;

        for path in [&input_path, &output_path, &stats_path] {
            fs::remove_file(path).map_err(|error| {
                format!(
                    "cannot remove GPU workspace file {}: {error}",
                    path.display()
                )
            })?;
        }
        let mut frame = Frame::new(output_width, output_height);
        frame.pixels.copy_from_slice(&output);
        Ok(GpuComposition {
            frame,
            stats,
            caller_wall_ns,
        })
    }

    fn shutdown(self) -> Result<()> {
        fs::remove_dir(&self.workspace).map_err(|error| {
            format!(
                "cannot remove private GPU workspace {}: {error}",
                self.workspace.display()
            )
        })
    }
}

#[cfg(target_os = "linux")]
#[derive(Clone, Copy, Debug)]
struct PowerSample {
    battery_current_ua: i64,
    battery_voltage_uv: u64,
    battery_power_estimate_uw: u64,
    kgsl_busy: u64,
    kgsl_total: u64,
}

#[cfg(target_os = "linux")]
impl PowerSample {
    // These readings intentionally bracket the CPU and GPU composition calls.
    // They are instantaneous battery-power estimates, not energy attribution.
    // KGSL's gpubusy surface is retained as a diagnostic: this implementation
    // can clear it when AXI powers off after the short-lived helper exits, so
    // the in-command-buffer timestamp query and waited fence prove GPU work.
    // @ref LLP 0157#15-gpu-composited-ui — rung 15 compares power as well as
    // pixels and latency, while keeping the measurement claim narrow.
    fn read() -> Result<Self> {
        let current_text = fs::read_to_string(BATTERY_CURRENT_PATH)
            .map_err(|error| format!("cannot read {BATTERY_CURRENT_PATH}: {error}"))?;
        let battery_current_ua = current_text
            .trim()
            .parse::<i64>()
            .map_err(|error| format!("{BATTERY_CURRENT_PATH} is not a signed integer: {error}"))?;
        let voltage_text = fs::read_to_string(BATTERY_VOLTAGE_PATH)
            .map_err(|error| format!("cannot read {BATTERY_VOLTAGE_PATH}: {error}"))?;
        let battery_voltage_uv = voltage_text.trim().parse::<u64>().map_err(|error| {
            format!("{BATTERY_VOLTAGE_PATH} is not an unsigned integer: {error}")
        })?;
        if battery_voltage_uv == 0 {
            return Err(format!("{BATTERY_VOLTAGE_PATH} reported zero"));
        }
        let battery_power_estimate_uw = u64::try_from(
            u128::from(battery_current_ua.unsigned_abs())
                .checked_mul(u128::from(battery_voltage_uv))
                .ok_or_else(|| "battery power estimate overflowed".to_owned())?
                / 1_000_000,
        )
        .map_err(|_| "battery power estimate does not fit u64".to_owned())?;

        let gpubusy_text = fs::read_to_string(KGSL_GPUBUSY_PATH)
            .map_err(|error| format!("cannot read {KGSL_GPUBUSY_PATH}: {error}"))?;
        let mut gpubusy_fields = gpubusy_text.split_ascii_whitespace();
        let kgsl_busy = gpubusy_fields
            .next()
            .ok_or_else(|| format!("{KGSL_GPUBUSY_PATH} omitted busy time"))?
            .parse::<u64>()
            .map_err(|error| format!("{KGSL_GPUBUSY_PATH} has invalid busy time: {error}"))?;
        let kgsl_total = gpubusy_fields
            .next()
            .ok_or_else(|| format!("{KGSL_GPUBUSY_PATH} omitted total time"))?
            .parse::<u64>()
            .map_err(|error| format!("{KGSL_GPUBUSY_PATH} has invalid total time: {error}"))?;
        if gpubusy_fields.next().is_some() {
            return Err(format!("{KGSL_GPUBUSY_PATH} has unexpected extra fields"));
        }
        Ok(Self {
            battery_current_ua,
            battery_voltage_uv,
            battery_power_estimate_uw,
            kgsl_busy,
            kgsl_total,
        })
    }
}

#[cfg(target_os = "linux")]
#[derive(Clone, Copy, Debug)]
struct PowerComparison {
    cpu_before: PowerSample,
    cpu_after: PowerSample,
    gpu_before: PowerSample,
    gpu_after: PowerSample,
}

#[cfg(target_os = "linux")]
impl PowerComparison {
    fn cpu_power_estimate_uw(self) -> u64 {
        self.cpu_before
            .battery_power_estimate_uw
            .saturating_add(self.cpu_after.battery_power_estimate_uw)
            / 2
    }

    fn gpu_power_estimate_uw(self) -> u64 {
        self.gpu_before
            .battery_power_estimate_uw
            .saturating_add(self.gpu_after.battery_power_estimate_uw)
            / 2
    }

    fn cpu_kgsl_work(self) -> (u64, u64) {
        Self::kgsl_work(self.cpu_before, self.cpu_after)
    }

    fn gpu_kgsl_work(self) -> (u64, u64) {
        Self::kgsl_work(self.gpu_before, self.gpu_after)
    }

    fn kgsl_work(before: PowerSample, after: PowerSample) -> (u64, u64) {
        // Qualcomm implementations expose either accumulating values or the
        // most recent interval and may clear the latter when AXI powers off.
        // Difference a forward pair; after a reset use the post-operation
        // interval. A zero pair is reported honestly but is not an execution
        // veto because this driver may clear the interval on AXI power-off.
        let busy = after
            .kgsl_busy
            .checked_sub(before.kgsl_busy)
            .unwrap_or(after.kgsl_busy);
        let total = after
            .kgsl_total
            .checked_sub(before.kgsl_total)
            .unwrap_or(after.kgsl_total);
        (busy, total)
    }
}

#[cfg(target_os = "linux")]
#[derive(Debug)]
struct GpuFrameMetric {
    cpu_reference_ns: u128,
    gpu: GpuCompositionStats,
    gpu_caller_wall_ns: u128,
    power: PowerComparison,
}

#[cfg(target_os = "linux")]
struct DrmProof {
    presenter: Option<ExactDrmPresenter>,
    capture_dir: Option<PathBuf>,
    writeback_enabled: bool,
    hold_seconds: u64,
    scale: u32,
    gpu: Option<GpuCompositor>,
    gpu_metrics: Vec<GpuFrameMetric>,
}

#[cfg(target_os = "linux")]
struct DrmFrameAttempt<'a> {
    presenter: &'a mut ExactDrmPresenter,
    capture_dir: Option<&'a Path>,
    writeback_enabled: bool,
    hold_seconds: u64,
    scale: u32,
    label: &'a str,
    source: &'a Frame,
    scanout: &'a Frame,
    offset_x: u32,
    offset_y: u32,
    cadence: ProofCadence,
    expected: Option<expose_backend_drm::PreparedXrgb8888>,
}

#[cfg(target_os = "linux")]
#[derive(Clone, Debug, Eq, PartialEq)]
struct SystemFreezeReceipt {
    elapsed_wall_ms: u128,
    rtc_alarm_epoch: String,
    suspend_attempts: u32,
}

#[cfg(target_os = "linux")]
fn emit_active_wakeup_sources(phase: &str) {
    let Ok(document) = fs::read_to_string(WAKEUP_SOURCES_PATH) else {
        emit_stage0_marker(&format!(
            "suspend=wakeup-source-snapshot phase={phase} result=unavailable"
        ));
        return;
    };
    let mut active = 0usize;
    for line in document.lines().skip(1) {
        let fields: Vec<_> = line.split_ascii_whitespace().collect();
        if fields.len() < 6 || fields[5].parse::<u64>().unwrap_or(0) == 0 {
            continue;
        }
        active += 1;
        if active <= 16 {
            emit_stage0_marker(&format!(
                "suspend=wakeup-source-active phase={phase} name={} active_since_ms={}",
                compact_marker_text(fields[0]),
                fields[5]
            ));
        }
    }
    emit_stage0_marker(&format!(
        "suspend=wakeup-source-snapshot phase={phase} result=ok active_count={active} emitted_count={}",
        active.min(16)
    ));
}

#[cfg(target_os = "linux")]
fn wait_for_n_silver_disconnect_confirmation(touch: &mut RealTouchStream) -> Result<()> {
    // The initial-frame-ready line is the final live cue. Candidate 323 proved
    // that even the following prompt write can block in the gadget tty before
    // the owner removes the cable, so cross this boundary before retaining any
    // additional marker.
    disable_stage0_direct_marker_transport();
    emit_stage0_marker(&format!(
        "suspend=physical-usb-disconnect-required controller=a600000.dwc3 action=unplug-n-silver-usb-then-tap-done timeout_seconds={N_SILVER_PHYSICAL_DISCONNECT_TIMEOUT_SECONDS} count_state=count-0 confirmation=real-touch-done-button host_acm_close=required"
    ));
    // N-SILVER's UDC state remained `configured` through two independently
    // observed physical cable removals. A local touch after removal is the
    // device-side attendance boundary; the pinned Minisforum ACM close is the
    // independent physical-link proof. Disable direct ACM writes before that
    // link disappears so touch and PM progress can only depend on local state.
    //
    // @ref LLP 0157#10-suspend-and-wake — physical removal is established by
    // paired local-owner intent and serial/port-pinned host enumeration, not a
    // stale gadget-controller status string.
    let deadline = Instant::now()
        .checked_add(Duration::from_secs(
            N_SILVER_PHYSICAL_DISCONNECT_TIMEOUT_SECONDS,
        ))
        .ok_or_else(|| "N-SILVER disconnect-confirmation deadline overflowed".to_owned())?;
    loop {
        let remaining = deadline.saturating_duration_since(Instant::now());
        if remaining.is_zero() {
            return Err("N-SILVER physical disconnect confirmation timed out".into());
        }
        let Some(input) = touch.read_down(remaining)? else {
            return Err("N-SILVER physical disconnect confirmation timed out".into());
        };
        let InputEvent::Pointer(pointer) = input else {
            return Err("disconnect confirmation returned a non-pointer event".into());
        };
        if stage0_done_rect().contains(pointer.x, pointer.y) {
            N_SILVER_PHYSICAL_DISCONNECT_CONFIRMED
                .store(true, std::sync::atomic::Ordering::Release);
            emit_stage0_marker(&format!(
                "suspend=physical-usb-disconnect-confirmed confirmation=real-touch-done-button logical_x={:.3} logical_y={:.3} host_acm_close=required count_state=count-0",
                pointer.x, pointer.y
            ));
            return Ok(());
        }
        emit_stage0_marker(&format!(
            "suspend=physical-usb-disconnect-confirmation-miss logical_x={:.3} logical_y={:.3} action=wait-for-done-button",
            pointer.x, pointer.y
        ));
    }
}

#[cfg(target_os = "linux")]
fn wait_for_n_silver_reconnect_token() -> Result<()> {
    let fd = env::var(STAGE0_ACM_FD_ENV)
        .map_err(|_| format!("{STAGE0_ACM_FD_ENV} is required for N-SILVER reconnect proof"))?
        .parse::<i32>()
        .map_err(|_| format!("{STAGE0_ACM_FD_ENV} is not an integer"))?;
    if !(0..=1024).contains(&fd) {
        return Err(format!("{STAGE0_ACM_FD_ENV} is out of range"));
    }
    let deadline = Instant::now()
        .checked_add(Duration::from_secs(
            N_SILVER_PHYSICAL_RECONNECT_TIMEOUT_SECONDS,
        ))
        .ok_or_else(|| "N-SILVER reconnect-token deadline overflowed".to_owned())?;
    loop {
        let line = read_stage0_acm_line(fd, deadline)
            .map_err(|error| format!("N-SILVER reconnect token failed: {error}"))?;
        if line.trim() == N_SILVER_PHYSICAL_RECONNECT_TOKEN {
            N_SILVER_RECONNECT_TOKEN_CONFIRMED.store(true, std::sync::atomic::Ordering::Release);
            return Ok(());
        }
        emit_stage0_marker(&format!(
            "wake=physical-usb-reconnect-token-ignored value={} action=wait-for-pinned-host-token",
            compact_marker_text(&line)
        ));
    }
}

#[cfg(target_os = "linux")]
fn read_sysfs_word(path: &str) -> String {
    match fs::read_to_string(path) {
        Ok(text) => compact_marker_text(text.trim()),
        Err(error) => format!("unreadable({})", compact_marker_text(&error.to_string())),
    }
}

// @ref LLP 0157#10-suspend-and-wake — the phone drops its own USB session.
// Candidates 293/294 proved the vendor dwc3-msm PM `prepare` hook rejects
// suspend-to-idle (`-EBUSY`, "peripheral mode still active") unless its
// controller is already in LPM; candidates 324/325 proved a physical VBUS
// removal gets there. Writing `none` to the driver's `mode` attribute clears
// the same session inputs (vbus_active/ID) its state machine consumes, so the
// controller stops peripheral mode, idles, and runtime-suspends into LPM
// without anyone touching the cable. The serial/port-pinned Minisforum still
// observes an independent ACM close, so host-side link evidence is unchanged.
#[cfg(target_os = "linux")]
fn n_silver_self_disconnect_usb_link() -> Result<()> {
    // The initial-frame-ready line is the final live cue, exactly as in the
    // attended policy: nothing after this boundary may depend on a tty write.
    disable_stage0_direct_marker_transport();
    let udc_before = read_sysfs_word(N_SILVER_UDC_STATE_PATH);
    let mode_before = read_sysfs_word(N_SILVER_SSUSB_MODE_PATH);
    emit_stage0_marker(&format!(
        "suspend=usb-link-self-disconnect-begin controller=a600000.ssusb action=mode-none mode_before={mode_before} phone_udc_state={udc_before} ssusb_runtime_status={} dwc3_runtime_status={} host_acm_close=required lpm_timeout_seconds={N_SILVER_SELF_DISCONNECT_LPM_TIMEOUT_SECONDS}",
        read_sysfs_word(N_SILVER_SSUSB_RUNTIME_STATUS_PATH),
        read_sysfs_word(N_SILVER_DWC3_RUNTIME_STATUS_PATH),
    ));
    fs::write(N_SILVER_SSUSB_MODE_PATH, b"none\n")
        .map_err(|error| format!("cannot write none to {N_SILVER_SSUSB_MODE_PATH}: {error}"))?;
    // From here the host's ACM endpoint is gone until the explicit reattach,
    // so every later failure must reattach before it can rendezvous.
    N_SILVER_SELF_DISCONNECTED.store(true, std::sync::atomic::Ordering::Release);
    N_SILVER_PHYSICAL_DISCONNECT_CONFIRMED.store(true, std::sync::atomic::Ordering::Release);

    let started = Instant::now();
    let deadline = started
        .checked_add(Duration::from_secs(
            N_SILVER_SELF_DISCONNECT_LPM_TIMEOUT_SECONDS,
        ))
        .ok_or_else(|| "N-SILVER self-disconnect deadline overflowed".to_owned())?;
    let mut polls = 0u32;
    loop {
        polls += 1;
        let mode_readback = read_sysfs_word(N_SILVER_SSUSB_MODE_PATH);
        let ssusb_status = read_sysfs_word(N_SILVER_SSUSB_RUNTIME_STATUS_PATH);
        let dwc3_status = read_sysfs_word(N_SILVER_DWC3_RUNTIME_STATUS_PATH);
        let udc_state = read_sysfs_word(N_SILVER_UDC_STATE_PATH);
        if ssusb_status == "suspended" {
            emit_stage0_marker(&format!(
                "suspend=usb-link-self-disconnected controller=a600000.ssusb mode_readback={mode_readback} ssusb_runtime_status={ssusb_status} dwc3_runtime_status={dwc3_status} phone_udc_state={udc_state} elapsed_ms={} polls={polls} host_acm_close=required",
                started.elapsed().as_millis()
            ));
            return Ok(());
        }
        if Instant::now() >= deadline {
            emit_stage0_marker(&format!(
                "suspend=usb-link-self-disconnect-lpm-timeout controller=a600000.ssusb mode_readback={mode_readback} ssusb_runtime_status={ssusb_status} dwc3_runtime_status={dwc3_status} phone_udc_state={udc_state} elapsed_ms={} polls={polls}",
                started.elapsed().as_millis()
            ));
            emit_active_wakeup_sources("after-self-disconnect-lpm-timeout");
            return Err(format!(
                "N-SILVER USB controller did not reach LPM within {N_SILVER_SELF_DISCONNECT_LPM_TIMEOUT_SECONDS}s after mode=none: ssusb_runtime_status={ssusb_status} dwc3_runtime_status={dwc3_status} phone_udc_state={udc_state}"
            ));
        }
        thread::sleep(Duration::from_millis(250));
    }
}

// @ref LLP 0157#10-suspend-and-wake — the reverse transition. `peripheral`
// restores vbus_active so dwc3-msm resumes from LPM and restarts the gadget;
// the pinned Minisforum then re-enumerates the same ACM function and sends
// its serial-bound token, which remains the only admission of a live link.
#[cfg(target_os = "linux")]
fn n_silver_self_reattach_usb_link(phase: &str) -> Result<()> {
    if N_SILVER_SELF_REATTACHED.swap(true, std::sync::atomic::Ordering::AcqRel) {
        return Ok(());
    }
    let started = Instant::now();
    emit_stage0_marker(&format!(
        "wake=usb-link-self-reattach-begin phase={phase} controller=a600000.ssusb action=mode-peripheral mode_before={} ssusb_runtime_status={} phone_udc_state={} reattach_timeout_seconds={N_SILVER_SELF_REATTACH_TIMEOUT_SECONDS}",
        read_sysfs_word(N_SILVER_SSUSB_MODE_PATH),
        read_sysfs_word(N_SILVER_SSUSB_RUNTIME_STATUS_PATH),
        read_sysfs_word(N_SILVER_UDC_STATE_PATH),
    ));
    fs::write(N_SILVER_SSUSB_MODE_PATH, b"peripheral\n").map_err(|error| {
        format!("cannot write peripheral to {N_SILVER_SSUSB_MODE_PATH}: {error}")
    })?;
    let deadline = started
        .checked_add(Duration::from_secs(N_SILVER_SELF_REATTACH_TIMEOUT_SECONDS))
        .ok_or_else(|| "N-SILVER self-reattach deadline overflowed".to_owned())?;
    let mut polls = 0u32;
    loop {
        polls += 1;
        let udc_state = read_sysfs_word(N_SILVER_UDC_STATE_PATH);
        let ssusb_status = read_sysfs_word(N_SILVER_SSUSB_RUNTIME_STATUS_PATH);
        if udc_state == "configured" {
            emit_stage0_marker(&format!(
                "wake=usb-link-self-reattached phase={phase} controller=a600000.ssusb mode_readback={} ssusb_runtime_status={ssusb_status} phone_udc_state={udc_state} elapsed_ms={} polls={polls} proof=pending-pinned-host-token",
                read_sysfs_word(N_SILVER_SSUSB_MODE_PATH),
                started.elapsed().as_millis()
            ));
            return Ok(());
        }
        if Instant::now() >= deadline {
            emit_stage0_marker(&format!(
                "wake=usb-link-self-reattach-timeout phase={phase} controller=a600000.ssusb mode_readback={} ssusb_runtime_status={ssusb_status} phone_udc_state={udc_state} elapsed_ms={} polls={polls}",
                read_sysfs_word(N_SILVER_SSUSB_MODE_PATH),
                started.elapsed().as_millis()
            ));
            return Err(format!(
                "N-SILVER gadget did not report configured within {N_SILVER_SELF_REATTACH_TIMEOUT_SECONDS}s after mode=peripheral: ssusb_runtime_status={ssusb_status} phone_udc_state={udc_state}"
            ));
        }
        thread::sleep(Duration::from_millis(250));
    }
}

// @ref LLP 0157#10-suspend-and-wake — the image selects the `/sys/power/state`
// string: `freeze` (s2idle, candidate 328's default, which enters but does not
// wake via rtc0 here) or `mem` (deep/S3, whose PDC wake path honors the PMIC
// RTC alarm). Absent file → `freeze`.
#[cfg(target_os = "linux")]
fn selected_suspend_state() -> Result<&'static str> {
    match fs::read_to_string(N_SILVER_SUSPEND_STATE_PATH) {
        Ok(text) => match text.trim() {
            N_SILVER_SUSPEND_STATE_FREEZE => Ok(N_SILVER_SUSPEND_STATE_FREEZE),
            N_SILVER_SUSPEND_STATE_MEM => Ok(N_SILVER_SUSPEND_STATE_MEM),
            other => Err(format!(
                "{N_SILVER_SUSPEND_STATE_PATH} must be {N_SILVER_SUSPEND_STATE_FREEZE} or {N_SILVER_SUSPEND_STATE_MEM}, not {}",
                compact_marker_text(other)
            )),
        },
        Err(error) if error.kind() == std::io::ErrorKind::NotFound => {
            Ok(N_SILVER_SUSPEND_STATE_FREEZE)
        }
        Err(error) => Err(format!(
            "cannot read {N_SILVER_SUSPEND_STATE_PATH}: {error}"
        )),
    }
}

// @ref LLP 0157#10-suspend-and-wake — a safe, non-wedging suspend depth probe.
// Returns the requested pm_test level if the image selects a non-"none" one
// and the running kernel advertises it. When set, the suspend auto-resumes
// after ~5 s with no wake source.
#[cfg(target_os = "linux")]
fn selected_pm_test_level() -> Result<Option<String>> {
    let requested = match fs::read_to_string(N_SILVER_PM_TEST_IMAGE_PATH) {
        Ok(text) => text.trim().to_owned(),
        Err(error) if error.kind() == std::io::ErrorKind::NotFound => return Ok(None),
        Err(error) => {
            return Err(format!("cannot read {N_SILVER_PM_TEST_IMAGE_PATH}: {error}"))
        }
    };
    if requested.is_empty() || requested == "none" {
        return Ok(None);
    }
    if !N_SILVER_PM_TEST_LEVELS.contains(&requested.as_str()) {
        return Err(format!(
            "{N_SILVER_PM_TEST_IMAGE_PATH} must be none or one of {N_SILVER_PM_TEST_LEVELS:?}, not {}",
            compact_marker_text(&requested)
        ));
    }
    let advertised = fs::read_to_string(SYSTEM_PM_TEST_PATH)
        .map_err(|error| format!("cannot read {SYSTEM_PM_TEST_PATH}: {error}"))?;
    // pm_test lists levels space-separated with the active one in [brackets].
    let offered = advertised
        .split_ascii_whitespace()
        .any(|token| token.trim_matches(['[', ']']) == requested);
    if !offered {
        return Err(format!(
            "{SYSTEM_PM_TEST_PATH} does not advertise level {requested}: {}",
            compact_marker_text(advertised.trim())
        ));
    }
    Ok(Some(requested))
}

// @ref LLP 0157#10-suspend-and-wake — image flag: force a full CRTC
// disable→re-enable modeset after system resume (candidate 332+) to re-init the
// DSI panel, instead of the plain flip that leaves it dead (331). Absent/"off"
// → false.
#[cfg(target_os = "linux")]
fn resume_reinit_full_modeset_selected() -> Result<bool> {
    match fs::read_to_string(N_SILVER_RESUME_REINIT_IMAGE_PATH) {
        Ok(text) => match text.trim() {
            "" | "off" => Ok(false),
            N_SILVER_RESUME_REINIT_FULL_MODESET => Ok(true),
            other => Err(format!(
                "{N_SILVER_RESUME_REINIT_IMAGE_PATH} must be off or {N_SILVER_RESUME_REINIT_FULL_MODESET}, not {}",
                compact_marker_text(other)
            )),
        },
        Err(error) if error.kind() == std::io::ErrorKind::NotFound => Ok(false),
        Err(error) => Err(format!(
            "cannot read {N_SILVER_RESUME_REINIT_IMAGE_PATH}: {error}"
        )),
    }
}

// @ref LLP 0157#10-suspend-and-wake — the system-freeze rung delegates
// display/device quiesce to Linux PM while Exact's process and DRM state remain
// resident. rtc0 is the sole bounded unattended wake source; a too-early wake
// is rejected instead of being mislabeled as the five-second off interval.
#[cfg(target_os = "linux")]
fn timed_system_freeze(
    off_seconds: u64,
    link_policy: NSilverUsbLinkPolicy,
    suspend_state: &str,
) -> Result<SystemFreezeReceipt> {
    let pm_test_level = selected_pm_test_level()?;
    let link_confirmation = link_policy.link_confirmation();
    if off_seconds == 0 || off_seconds > 30 {
        return Err("system-freeze interval must be between 1 and 30 seconds".into());
    }

    let power_states = fs::read_to_string(SYSTEM_POWER_STATE_PATH)
        .map_err(|error| format!("cannot read {SYSTEM_POWER_STATE_PATH}: {error}"))?;
    if !power_states
        .split_ascii_whitespace()
        .any(|state| state == suspend_state)
    {
        return Err(format!(
            "{SYSTEM_POWER_STATE_PATH} does not advertise the requested suspend state {suspend_state}"
        ));
    }
    // Deep suspend must not silently degrade to s2idle: if mem_sleep exists and
    // offers `deep`, force it and record the readback, so a `mem` request is a
    // real S3 with the PDC wake path, not another s2idle in disguise.
    if suspend_state == N_SILVER_SUSPEND_STATE_MEM {
        match fs::read_to_string(SYSTEM_MEM_SLEEP_PATH) {
            Ok(modes) => {
                let offers_deep = modes.split_ascii_whitespace().any(|mode| {
                    mode == "deep" || mode == "[deep]"
                });
                if offers_deep {
                    let _ = fs::write(SYSTEM_MEM_SLEEP_PATH, b"deep\n");
                }
                emit_stage0_marker(&format!(
                    "suspend=mem-sleep-selected requested=deep offers_deep={offers_deep} mem_sleep={}",
                    compact_marker_text(&fs::read_to_string(SYSTEM_MEM_SLEEP_PATH).unwrap_or_default())
                ));
            }
            Err(error) if error.kind() == std::io::ErrorKind::NotFound => {
                emit_stage0_marker("suspend=mem-sleep-selected requested=deep mem_sleep=absent");
            }
            Err(error) => {
                return Err(format!("cannot read {SYSTEM_MEM_SLEEP_PATH}: {error}"));
            }
        }
    }
    let rtc_wakeup = fs::read_to_string(RTC_WAKEUP_PATH)
        .map_err(|error| format!("cannot read {RTC_WAKEUP_PATH}: {error}"))?;
    if rtc_wakeup.trim() != "enabled" {
        return Err(format!(
            "rtc0 is not an enabled wake source: {}",
            compact_marker_text(rtc_wakeup.trim())
        ));
    }

    let usb_wakeup = fs::read_to_string(N_SILVER_USB_WAKEUP_PATH)
        .map_err(|error| format!("cannot read {N_SILVER_USB_WAKEUP_PATH}: {error}"))?;
    if usb_wakeup.trim() != "enabled" {
        return Err(format!(
            "N-SILVER USB wake source is not enabled before bounded quiesce: {}",
            compact_marker_text(usb_wakeup.trim())
        ));
    }
    let gadget_udc = fs::read_to_string(N_SILVER_GADGET_UDC_PATH)
        .map_err(|error| format!("cannot read {N_SILVER_GADGET_UDC_PATH}: {error}"))?;
    if gadget_udc.trim() != N_SILVER_UDC_NAME {
        return Err(format!(
            "N-SILVER control gadget is not bound to the expected UDC: {}",
            compact_marker_text(gadget_udc.trim())
        ));
    }
    // The attached peripheral role was the only device-PM blocker in the
    // earlier freeze probes. Keep the gadget binding and wake policy intact so
    // the pinned host can enumerate naturally after local state is restored.
    // N-SILVER's phone-side UDC string is diagnostic only: candidate 322 proved
    // it can remain `configured` while the Minisforum observes a physical ACM
    // close and the owner locally confirms removal on the phone.
    let disconnected_state = fs::read_to_string(N_SILVER_UDC_STATE_PATH).map_err(|error| {
        format!(
            "cannot read {N_SILVER_UDC_STATE_PATH} after local disconnect confirmation: {error}"
        )
    })?;
    emit_stage0_marker(&format!(
        "suspend=usb-link-quiesce-admitted controller=a600000.dwc3 phone_udc_state={} phone_udc_authority=diagnostic-only confirmation={link_confirmation} host_acm_close=required count_state=count-0",
        compact_marker_text(&disconnected_state)
    ));

    let retained_usb_wakeup = fs::read_to_string(N_SILVER_USB_WAKEUP_PATH)
        .map_err(|error| format!("cannot verify {N_SILVER_USB_WAKEUP_PATH}: {error}"))?;
    if retained_usb_wakeup.trim() != "enabled" {
        return Err(format!(
            "N-SILVER USB wake policy changed across physical disconnect: {}",
            compact_marker_text(retained_usb_wakeup.trim())
        ));
    }
    let retained_gadget_udc = fs::read_to_string(N_SILVER_GADGET_UDC_PATH)
        .map_err(|error| format!("cannot verify {N_SILVER_GADGET_UDC_PATH}: {error}"))?;
    if retained_gadget_udc.trim() != N_SILVER_UDC_NAME {
        return Err(format!(
            "N-SILVER gadget binding changed across physical disconnect: {}",
            compact_marker_text(retained_gadget_udc.trim())
        ));
    }
    emit_stage0_marker(&format!(
        "suspend=usb-link-quiesce-ready controller=a600000.dwc3 phone_udc_state={} gadget=bound usb_wakeup=enabled host_acm_close=required restore=not-required",
        compact_marker_text(&disconnected_state)
    ));
    // Safe suspend-depth probe: when the image selects a pm_test level, the
    // suspend path unwinds and auto-resumes after ~5 s with no wake source, so
    // it cannot wedge the phone. This proves the device/display/state
    // quiesce+restore chain while the real hardware wake is still unsolved.
    if let Some(level) = pm_test_level.as_deref() {
        fs::write(SYSTEM_PM_TEST_PATH, format!("{level}\n"))
            .map_err(|error| format!("cannot arm {SYSTEM_PM_TEST_PATH}={level}: {error}"))?;
        let readback = fs::read_to_string(SYSTEM_PM_TEST_PATH).unwrap_or_default();
        emit_stage0_marker(&format!(
            "suspend=pm-test-armed level={level} pm_test={} note=auto-resume-no-wake-source",
            compact_marker_text(readback.trim())
        ));
    }
    emit_active_wakeup_sources("before-system-freeze");

    let suspend_result = (|| -> Result<(u128, String, u32)> {
        'suspend_attempts: loop {
            const MAX_SUSPEND_ATTEMPTS: u32 = 3;
            for suspend_attempt in 1..=MAX_SUSPEND_ATTEMPTS {
                let existing_alarm = fs::read_to_string(RTC_WAKEALARM_PATH)
                    .map_err(|error| format!("cannot read {RTC_WAKEALARM_PATH}: {error}"))?;
                if existing_alarm
                    .trim()
                    .parse::<u64>()
                    .ok()
                    .is_some_and(|epoch| epoch != 0)
                {
                    fs::write(RTC_WAKEALARM_PATH, b"0\n").map_err(|error| {
                        format!("cannot clear armed {RTC_WAKEALARM_PATH}: {error}")
                    })?;
                }
                fs::write(RTC_WAKEALARM_PATH, format!("+{off_seconds}\n"))
                    .map_err(|error| format!("cannot arm {RTC_WAKEALARM_PATH}: {error}"))?;
                let rtc_alarm_epoch = fs::read_to_string(RTC_WAKEALARM_PATH)
                    .map_err(|error| format!("cannot verify {RTC_WAKEALARM_PATH}: {error}"))?
                    .trim()
                    .to_owned();
                if rtc_alarm_epoch
                    .parse::<u64>()
                    .ok()
                    .filter(|epoch| *epoch != 0)
                    .is_none()
                {
                    let _ = fs::write(RTC_WAKEALARM_PATH, b"0\n");
                    return Err(format!(
                        "rtc0 wakealarm did not arm to a nonzero epoch: {}",
                        compact_marker_text(&rtc_alarm_epoch)
                    ));
                }

                emit_stage0_marker(&format!(
                    "suspend=system-freeze-enter state={suspend_state} wake_source=rtc0 rtc_alarm_epoch={} requested_off_seconds={off_seconds} suspend_attempt={suspend_attempt} usb_link={link_confirmation} host_acm_close=required usb_wakeup=enabled gadget=bound",
                    compact_marker_text(&rtc_alarm_epoch),
                ));
                thread::sleep(Duration::from_millis(750));
                let started = SystemTime::now();
                let suspend_result =
                    fs::write(SYSTEM_POWER_STATE_PATH, format!("{suspend_state}\n"));
                let returned = SystemTime::now();
                let clear_result = fs::write(RTC_WAKEALARM_PATH, b"0\n");
                clear_result.map_err(|error| {
                    format!("cannot clear rtc0 wakealarm after suspend attempt: {error}")
                })?;
                match suspend_result {
                    Ok(()) => {
                        let elapsed_wall_ms = returned
                            .duration_since(started)
                            .map_err(|error| {
                                format!("wall clock moved backwards across system freeze: {error}")
                            })?
                            .as_millis();
                        break 'suspend_attempts Ok((
                            elapsed_wall_ms,
                            rtc_alarm_epoch,
                            suspend_attempt,
                        ));
                    }
                    Err(error)
                        if error.raw_os_error() == Some(16)
                            && suspend_attempt < MAX_SUSPEND_ATTEMPTS =>
                    {
                        emit_stage0_marker(&format!(
                            "suspend=system-freeze-retry suspend_attempt={suspend_attempt} errno=16 reason=kernel-pm-busy"
                        ));
                        emit_active_wakeup_sources("after-kernel-pm-busy");
                        thread::sleep(Duration::from_millis(750));
                    }
                    Err(error) => {
                        return Err(format!(
                            "{suspend_state} write to {SYSTEM_POWER_STATE_PATH} failed on attempt {suspend_attempt}: {error}"
                        ));
                    }
                }
            }
            unreachable!("bounded suspend loop must return or break")
        }
    })();

    // Best-effort restore of the pm_test knob so a later real run is unaffected.
    if pm_test_level.is_some() {
        let _ = fs::write(SYSTEM_PM_TEST_PATH, b"none\n");
    }

    let (elapsed_wall_ms, rtc_alarm_epoch, suspend_attempts) = suspend_result?;

    let minimum_elapsed_ms = u128::from(off_seconds.saturating_sub(1)) * 1_000;
    if elapsed_wall_ms < minimum_elapsed_ms {
        return Err(format!(
            "system freeze woke too early: requested_seconds={off_seconds} elapsed_wall_ms={elapsed_wall_ms}"
        ));
    }
    let wake_source = if pm_test_level.is_some() {
        "pm-test-auto-resume"
    } else {
        "rtc0"
    };
    emit_stage0_marker(&format!(
        "wake=system-freeze-returned state={suspend_state} wake_source={wake_source} requested_off_seconds={off_seconds} elapsed_wall_ms={elapsed_wall_ms} rtc_alarm_cleared=true suspend_attempts={suspend_attempts} usb_link={link_confirmation} host_acm_close=required usb_wakeup_policy=retained-enabled usb_gadget_binding=retained"
    ));
    Ok(SystemFreezeReceipt {
        elapsed_wall_ms,
        rtc_alarm_epoch,
        suspend_attempts,
    })
}

#[cfg(target_os = "linux")]
impl CadencedFramePresenter for DrmFrameAttempt<'_> {
    fn prepare_full_proof(&mut self) -> Result<()> {
        use expose_backend_drm::prepare_xrgb8888;

        self.expected = Some(
            prepare_xrgb8888(self.presenter.config(), self.scanout)
                .map_err(|error| format!("DRM XR24 preparation failed: {error}"))?,
        );
        Ok(())
    }

    fn present(&mut self) -> Result<()> {
        emit_stage0_marker(&format!(
            "frame={} atomic_submit=begin viewport={}x{} logical={}x{} scale={} offset={},{}",
            self.label,
            self.source.width * self.scale,
            self.source.height * self.scale,
            self.source.width,
            self.source.height,
            self.scale,
            self.offset_x,
            self.offset_y,
        ));
        if let Err(error) = self.presenter.present(self.scanout) {
            emit_stage0_marker(&format!(
                "frame={} atomic_submit=failed error={}",
                self.label,
                compact_marker_text(&error.to_string()),
            ));
            return Err(format!("DRM presentation failed: {error}"));
        }
        emit_stage0_marker(&format!(
            "frame={} atomic_submit=accepted completion=out-fence hold_seconds={}",
            self.label, self.hold_seconds,
        ));
        emit_stage0_marker(&format!(
            "frame={} proof={}",
            self.label,
            self.cadence.marker(),
        ));
        Ok(())
    }

    fn readback_and_prove(&mut self) -> Result<()> {
        use expose_scene::hash::sha256_hex;

        let expected = self
            .expected
            .as_ref()
            .expect("full proof preparation must precede readback");
        if self.writeback_enabled {
            let timeout_millis = self
                .presenter
                .transport()
                .profile()
                .completion()
                .timeout_millis();
            let capture = self
                .presenter
                .transport_mut()
                .kernel_mut()
                .capture_current_crtc(timeout_millis)
                .map_err(|error| format!("DRM writeback readback failed: {error}"))?;
            if capture.pixels() != expected.pixels() {
                return Err(format!(
                    "Exact {} writeback differs from composed HeadlessBackend XR24: expected_sha256={} captured_sha256={}",
                    self.label,
                    sha256_hex(expected.pixels()),
                    sha256_hex(capture.pixels()),
                ));
            }
            let capture_dir = self
                .capture_dir
                .ok_or_else(|| "writeback capture directory is absent".to_owned())?;
            let capture_path = capture_dir.join(format!("exact-{}.ppm", self.label));
            write_xr24_ppm(
                &capture_path,
                capture.width(),
                capture.height(),
                capture.pixels(),
            )?;
            let proof_marker = format!(
                "drm.exact.{} source_rgba_sha256={} scanout_rgba_sha256={} xr24_sha256={} completion_slot={} writeback_equal=true letterbox_offset={},{} capture={}",
                self.label,
                self.source.sha256_hex(),
                self.scanout.sha256_hex(),
                sha256_hex(capture.pixels()),
                capture.completion_slot(),
                self.offset_x,
                self.offset_y,
                capture_path.display(),
            );
            println!("{proof_marker}");
            if self.label.starts_with("camera-live-") {
                // @ref LLP 0167#completion-evidence — sampled camera CWB
                // identities must survive the temporary boot, not only the
                // presenter's local transcript.
                emit_stage0_marker(&proof_marker);
            }
        } else {
            println!(
                "drm.exact.{} source_rgba_sha256={} scanout_rgba_sha256={} xr24_sha256={} completion=out-fence writeback=disabled letterbox_offset={},{}",
                self.label,
                self.source.sha256_hex(),
                self.scanout.sha256_hex(),
                sha256_hex(expected.pixels()),
                self.offset_x,
                self.offset_y,
            );
        }
        Ok(())
    }
}

#[cfg(target_os = "linux")]
fn arm_kernel_crtc_reactivation(crtc_id: u32, delay_millis: u32) -> Result<()> {
    if crtc_id == 0 {
        return Err("kernel CRTC reactivation requires a nonzero CRTC id".to_owned());
    }
    if !(100..=30_000).contains(&delay_millis) {
        return Err("kernel CRTC reactivation delay must be in 100..=30000 ms".to_owned());
    }
    let command = format!("{crtc_id} {delay_millis}");
    fs::write(KERNEL_CRTC_REACTIVATE_PATH, command.as_bytes()).map_err(|error| {
        format!(
            "cannot arm kernel CRTC reactivation through {KERNEL_CRTC_REACTIVATE_PATH}: {error}"
        )
    })
}

#[cfg(target_os = "linux")]
fn wait_for_kernel_crtc_reactivation(
    crtc_id: u32,
    delay_millis: u32,
    timeout: Duration,
) -> Result<String> {
    let deadline = Instant::now() + timeout;
    let expected_crtc = format!("crtc={crtc_id}");
    let expected_delay = format!("delay_ms={delay_millis}");
    loop {
        let status = fs::read_to_string(KERNEL_CRTC_REACTIVATE_PATH).map_err(|error| {
            format!(
                "cannot read kernel CRTC reactivation status from {KERNEL_CRTC_REACTIVATE_PATH}: {error}"
            )
        })?;
        let status = status.trim();
        if status.contains("status=accepted") {
            if !status.contains(&expected_crtc) || !status.contains(&expected_delay) {
                return Err(format!(
                    "kernel CRTC reactivation accepted the wrong transaction: {status}"
                ));
            }
            return Ok(status.to_owned());
        }
        if status.contains("status=error") || status.contains("status=invalid") {
            return Err(format!("kernel CRTC reactivation failed: {status}"));
        }
        if Instant::now() >= deadline {
            return Err(format!(
                "kernel CRTC reactivation status timed out after {} ms: {status}",
                timeout.as_millis()
            ));
        }
        // The stage0 payload can inherit a constrained scheduling class. Sleep
        // instead of spinning so the high-priority kernel worker and its DRM
        // commit tail always get CPU time after the panel-off boundary.
        thread::sleep(Duration::from_millis(10));
    }
}

#[cfg(target_os = "linux")]
impl DrmProof {
    fn open(
        node: &str,
        profile_path: &str,
        capture_dir: Option<&str>,
        hold_seconds: u64,
        require_phone_route: bool,
    ) -> Result<Self> {
        use std::fs::OpenOptions;
        use std::os::fd::OwnedFd;

        use expose_backend_drm::{DrmConfig, DrmPresenter};
        use expose_backend_drm_linux::DrmSession;
        use expose_backend_drm_linux_sys::{LinuxDrmProfile, LinuxKernelDrm};

        let document = fs::read_to_string(profile_path)
            .map_err(|error| format!("cannot read DRM profile {profile_path}: {error}"))?;
        let profile = LinuxDrmProfile::parse(&document)
            .map_err(|error| format!("cannot parse DRM profile {profile_path}: {error}"))?;
        let route = profile.pinned().route();
        if require_phone_route
            && (route.connector_id() != 62
                || route.crtc_id() != 164
                || route.plane_id() != 86
                || route.width() != 1260
                || route.height() != 2800)
        {
            return Err(format!(
                "on-device DRM probe selected unexpected route connector={} crtc={} plane={} mode={}x{}; expected 62/164/86/1260x2800",
                route.connector_id(),
                route.crtc_id(),
                route.plane_id(),
                route.width(),
                route.height(),
            ));
        }
        let writeback = capture_dir.and_then(|_| profile.writeback());
        let qualcomm_cwb = capture_dir.and_then(|_| profile.qualcomm_cwb());
        if capture_dir.is_some() && writeback.is_none() && qualcomm_cwb.is_none() {
            return Err(
                "DRM capture requested but profile has no writeback or Qualcomm CWB pins".into(),
            );
        }
        if writeback.is_some() && qualcomm_cwb.is_some() {
            return Err(
                "DRM profile cannot select standard writeback and Qualcomm CWB together".into(),
            );
        }
        let config = DrmConfig::new(
            route.connector_id(),
            route.crtc_id(),
            route.plane_id(),
            route.width(),
            route.height(),
        )
        .map_err(|error| format!("invalid DRM route: {error}"))?;
        let file = OpenOptions::new()
            .read(true)
            .write(true)
            .open(node)
            .map_err(|error| format!("cannot open caller-named DRM node {node}: {error}"))?;
        let mut kernel = LinuxKernelDrm::from_owned_fd(OwnedFd::from(file));
        if let Some(writeback) = writeback {
            kernel = kernel.with_writeback(writeback);
        }
        if let Some(cwb) = qualcomm_cwb {
            kernel = kernel.with_qualcomm_cwb(cwb);
        }
        let session = DrmSession::new(profile.pinned().clone(), kernel);
        if let Some(capture_dir) = capture_dir {
            fs::create_dir_all(capture_dir).map_err(|error| {
                format!("cannot create DRM capture directory {capture_dir}: {error}")
            })?;
        }
        let scale = if require_phone_route {
            STAGE0_PHONE_SCALE
        } else {
            1
        };
        let gpu = GpuCompositor::from_environment(require_phone_route)?;
        let hold_seconds = if require_phone_route { 0 } else { hold_seconds };
        match (writeback, qualcomm_cwb) {
            (Some(writeback), None) => println!(
                "Exact DRM proof node={node} mode={}x{} connector={} crtc={} plane={} writeback={} exact_viewport={}x{} scale={scale} hold_seconds={hold_seconds}",
                route.width(),
                route.height(),
                route.connector_id(),
                route.crtc_id(),
                route.plane_id(),
                writeback.connector_id(),
                WIDTH,
                HEIGHT,
            ),
            (None, Some(cwb)) => println!(
                "Exact DRM proof node={node} mode={}x{} connector={} crtc={} plane={} qualcomm_cwb={} exact_viewport={}x{} scale={scale} hold_seconds={hold_seconds}",
                route.width(),
                route.height(),
                route.connector_id(),
                route.crtc_id(),
                route.plane_id(),
                cwb.connector_id(),
                WIDTH,
                HEIGHT,
            ),
            (None, None) => println!(
                "Exact DRM presentation node={node} mode={}x{} connector={} crtc={} plane={} writeback=disabled exact_viewport={}x{} scale={scale} hold_seconds={hold_seconds}",
                route.width(),
                route.height(),
                route.connector_id(),
                route.crtc_id(),
                route.plane_id(),
                WIDTH,
                HEIGHT,
            ),
            (Some(_), Some(_)) => unreachable!("mutually exclusive above"),
        }
        Ok(Self {
            presenter: Some(DrmPresenter::new(config, session)),
            capture_dir: capture_dir.map(PathBuf::from),
            writeback_enabled: writeback.is_some() || qualcomm_cwb.is_some(),
            hold_seconds,
            scale,
            gpu,
            gpu_metrics: Vec::new(),
        })
    }

    fn present_with_cadence(
        &mut self,
        label: &str,
        source: &Frame,
        cadence: ProofCadence,
    ) -> Result<()> {
        self.present_core(label, source, cadence, 0)
    }

    // Compositor overscroll/fling present transform (LLP 0034): shift the
    // letterboxed scroll frame vertically by `translate_y_device` device pixels
    // at present time. Fling/spring frames call this with FlipOnlySampled; the
    // producer-owned offset is untouched.
    fn present_with_cadence_translated(
        &mut self,
        label: &str,
        source: &Frame,
        cadence: ProofCadence,
        translate_y_device: i32,
    ) -> Result<()> {
        self.present_core(label, source, cadence, translate_y_device)
    }

    fn present_core(
        &mut self,
        label: &str,
        source: &Frame,
        cadence: ProofCadence,
        translate_y_device: i32,
    ) -> Result<()> {
        let presenter_config = self
            .presenter
            .as_ref()
            .ok_or_else(|| "DRM presenter is already shut down".to_owned())?;
        let mode_width = presenter_config.config().mode_width();
        let mode_height = presenter_config.config().mode_height();
        let cpu_power_before = if self.gpu.is_some() {
            Some(PowerSample::read()?)
        } else {
            None
        };
        let cpu_start = Instant::now();
        let (cpu_reference, offset_x, offset_y) = centered_letterbox_translated(
            source,
            mode_width,
            mode_height,
            self.scale,
            translate_y_device,
        )?;
        let cpu_reference_ns = cpu_start.elapsed().as_nanos();
        let cpu_power_after = if self.gpu.is_some() {
            Some(PowerSample::read()?)
        } else {
            None
        };
        let scanout = if let Some(gpu) = self.gpu.as_mut() {
            let gpu_power_before = PowerSample::read()?;
            let composition = gpu.compose(
                source,
                mode_width,
                mode_height,
                self.scale,
                translate_y_device,
            )?;
            let gpu_power_after = PowerSample::read()?;
            if composition.frame.pixels != cpu_reference.pixels {
                return Err(format!(
                    "Exact {label} Turnip composition differs from CPU reference: cpu_sha256={} gpu_sha256={}",
                    cpu_reference.sha256_hex(),
                    composition.frame.sha256_hex(),
                ));
            }
            let power = PowerComparison {
                cpu_before: cpu_power_before
                    .ok_or_else(|| "CPU power sample was not armed".to_owned())?,
                cpu_after: cpu_power_after
                    .ok_or_else(|| "CPU power sample was not completed".to_owned())?,
                gpu_before: gpu_power_before,
                gpu_after: gpu_power_after,
            };
            let (cpu_kgsl_busy_work, cpu_kgsl_total_work) = power.cpu_kgsl_work();
            let (gpu_kgsl_busy_work, gpu_kgsl_total_work) = power.gpu_kgsl_work();
            let gpu_kgsl_busy_observed = gpu_kgsl_busy_work != 0 && gpu_kgsl_total_work != 0;
            emit_stage0_marker(&format!(
                "frame={label} gpu_composite=accepted renderer={} kmd={} device={} gpu_submission_proof=timestamp-query+fence source_rgba_sha256={} scanout_rgba_sha256={} cpu_reference_equal=true cpu_reference_ns={cpu_reference_ns} gpu_ticks={} gpu_duration_ns={:.3} gpu_submit_wall_ns={} gpu_total_wall_ns={} gpu_caller_wall_ns={} cpu_battery_power_estimate_uw={} gpu_battery_power_estimate_uw={} cpu_kgsl_busy_work={} cpu_kgsl_total_work={} gpu_kgsl_busy_work={} gpu_kgsl_total_work={} gpu_kgsl_busy_observed={gpu_kgsl_busy_observed}",
                composition.stats.renderer,
                composition.stats.kmd,
                compact_marker_text(&composition.stats.device_name),
                source.sha256_hex(),
                composition.frame.sha256_hex(),
                composition.stats.gpu_ticks,
                composition.stats.gpu_duration_ns,
                composition.stats.submit_wall_ns,
                composition.stats.total_wall_ns,
                composition.caller_wall_ns,
                power.cpu_power_estimate_uw(),
                power.gpu_power_estimate_uw(),
                cpu_kgsl_busy_work,
                cpu_kgsl_total_work,
                gpu_kgsl_busy_work,
                gpu_kgsl_total_work,
            ));
            println!(
                "drm.exact.{label}.gpu renderer={} kmd={} device={} vendor_id=0x{:04x} device_id=0x{:04x} api_version={} driver_version={} gpu_submission_proof=timestamp-query+fence source_rgba_sha256={} scanout_rgba_sha256={} cpu_reference_equal=true cpu_reference_ns={cpu_reference_ns} gpu_ticks={} timestamp_period_ns={} gpu_duration_ns={:.3} gpu_submit_wall_ns={} gpu_total_wall_ns={} gpu_caller_wall_ns={} cpu_battery_current_ua={} cpu_battery_voltage_uv={} cpu_battery_power_estimate_uw={} gpu_battery_current_ua={} gpu_battery_voltage_uv={} gpu_battery_power_estimate_uw={} cpu_kgsl_busy_work={} cpu_kgsl_total_work={} gpu_kgsl_busy_work={} gpu_kgsl_total_work={} gpu_kgsl_busy_observed={gpu_kgsl_busy_observed}",
                composition.stats.renderer,
                composition.stats.kmd,
                composition.stats.device_name,
                composition.stats.vendor_id,
                composition.stats.device_id,
                composition.stats.api_version,
                composition.stats.driver_version,
                source.sha256_hex(),
                composition.frame.sha256_hex(),
                composition.stats.gpu_ticks,
                composition.stats.timestamp_period_ns,
                composition.stats.gpu_duration_ns,
                composition.stats.submit_wall_ns,
                composition.stats.total_wall_ns,
                composition.caller_wall_ns,
                power.cpu_after.battery_current_ua,
                power.cpu_after.battery_voltage_uv,
                power.cpu_power_estimate_uw(),
                power.gpu_after.battery_current_ua,
                power.gpu_after.battery_voltage_uv,
                power.gpu_power_estimate_uw(),
                cpu_kgsl_busy_work,
                cpu_kgsl_total_work,
                gpu_kgsl_busy_work,
                gpu_kgsl_total_work,
            );
            self.gpu_metrics.push(GpuFrameMetric {
                cpu_reference_ns,
                gpu: composition.stats,
                gpu_caller_wall_ns: composition.caller_wall_ns,
                power,
            });
            composition.frame
        } else {
            cpu_reference
        };
        let presenter = self
            .presenter
            .as_mut()
            .ok_or_else(|| "DRM presenter is already shut down".to_owned())?;
        let mut attempt = DrmFrameAttempt {
            presenter,
            capture_dir: self.capture_dir.as_deref(),
            writeback_enabled: self.writeback_enabled,
            hold_seconds: self.hold_seconds,
            scale: self.scale,
            label,
            source,
            scanout: &scanout,
            offset_x,
            offset_y,
            cadence,
            expected: None,
        };
        execute_present_with_cadence(&mut attempt, cadence)?;
        if cadence == ProofCadence::FlipOnlySampled {
            println!(
                "drm.exact.{label} completion=out-fence proof=flip-only-sampled writeback=sampled-out letterbox_offset={offset_x},{offset_y}",
            );
        }
        if self.hold_seconds != 0 {
            thread::sleep(Duration::from_secs(self.hold_seconds));
        }
        emit_stage0_marker(&format!(
            "frame={label} hold=complete hold_seconds={}",
            self.hold_seconds,
        ));
        Ok(())
    }

    fn present_and_prove(&mut self, label: &str, source: &Frame) -> Result<()> {
        self.present_with_cadence(label, source, ProofCadence::Full)
    }

    // @ref LLP 0168#current-implementation-evidence — image 026 avoids the
    // legacy DPMS-off ioctl that can retain the modeset transaction ahead of
    // a reported-but-not-physical wake, while preserving the exact scanout.
    // @ref LLP 0168#current-implementation-evidence — image 027's diagnostic
    // proved the minimal retained-route `ACTIVE=1` wake re-enables the DSI
    // controller, clocks, Cesta votes, and mode but leaves the DSI
    // VIDEO_ENGINE off, so a video-mode panel never scans out and stays black.
    // Image 028 turns the video engine back on by making the wake a real full
    // atomic modeset (`ACTIVE` transitions 0->1 with mode+plane+fb and a real
    // out-fence), which re-runs the SDE encoder's video-mode enable. The submit
    // is a nonblocking atomic and the out-fence wait is bounded by the profile
    // completion timeout, so a wake that cannot complete fails closed instead of
    // wedging until the stage0 watchdog.
    // @ref LLP 0157#10-suspend-and-wake — post-system-resume DSI panel re-init.
    // Candidate 331 proved that after `mem`/S3 resume the panel is dead and a
    // plain present (CRTC still ACTIVE=1) flips onto it, so `dsi_ctrl` command
    // transfers fail forever. Force ACTIVE=0 then a full ACTIVE 0→1 atomic
    // modeset so the driver runs `dsi_display_disable`→`enable` (full clock/PHY/
    // panel-init), re-establishing the DSI command path. Reuses the same
    // deactivate + full-cadence present the 297-317 line validated; bounded by
    // the profile out-fence timeout so a wake that still cannot complete fails
    // closed instead of wedging.
    fn reinit_display_full_modeset_after_resume(
        &mut self,
        label: &str,
        source: &Frame,
    ) -> Result<()> {
        let crtc_id = {
            let presenter = self
                .presenter
                .as_mut()
                .ok_or_else(|| "DRM presenter is already shut down".to_owned())?;
            let crtc_id = presenter.transport_mut().profile().route().crtc_id();
            emit_stage0_marker(&format!(
                "wake=display-reinit-deactivate-begin frame={label} crtc={crtc_id} active=1-to-0 flags=nonblock,allow-modeset reason=post-resume-dsi-reinit"
            ));
            presenter
                .transport_mut()
                .kernel_mut()
                .deactivate_crtc_nonblocking(crtc_id)
                .map_err(|error| {
                    format!("cannot deactivate CRTC for post-resume re-init: {error}")
                })?;
            crtc_id
        };
        emit_stage0_marker(&format!(
            "wake=display-reinit-deactivate-accepted frame={label} crtc={crtc_id} active=0 completion=nonblocking-atomic-submit"
        ));
        // Brief settle so the driver completes dsi_display_disable before the
        // full modeset re-enable re-runs dsi_display_enable from a known-off state.
        thread::sleep(Duration::from_millis(250));
        emit_stage0_marker(&format!(
            "wake=display-reinit-modeset-begin frame={label} crtc={crtc_id} active=0-to-1 method=full-atomic-modeset-out-fence"
        ));
        self.present_with_cadence(label, source, ProofCadence::Full)
            .map_err(|error| format!("post-resume full-modeset re-init failed: {error}"))?;
        emit_stage0_marker(&format!(
            "wake=display-reinit-modeset-accepted frame={label} crtc={crtc_id} active=1 completion=full-atomic-modeset-out-fence video_engine=expected-on"
        ));
        Ok(())
    }

    fn suspend_and_resume_with_nonblocking_crtc_cycle(
        &mut self,
        label: &str,
        source: &Frame,
        off_seconds: u64,
    ) -> Result<()> {
        let source_sha256 = source.sha256_hex();
        let (connector_id, crtc_id) = {
            let presenter = self
                .presenter
                .as_mut()
                .ok_or_else(|| "DRM presenter is already shut down".to_owned())?;
            let route = presenter.transport_mut().profile().route();
            let connector_id = route.connector_id();
            let crtc_id = route.crtc_id();
            emit_stage0_marker(&format!(
                "suspend=display-crtc-deactivate-begin frame={label} source_rgba_sha256={source_sha256} connector={connector_id} crtc={crtc_id} active=0 flags=nonblock,allow-modeset fence=none preserved=connector,mode,plane,framebuffer"
            ));
            disable_stage0_direct_marker_transport();
            presenter
                .transport_mut()
                .kernel_mut()
                .deactivate_crtc_nonblocking(crtc_id)
                .map_err(|error| format!("cannot submit nonblocking CRTC deactivation: {error}"))?;
            emit_stage0_marker(&format!(
                "suspend=display-crtc-deactivate-accepted frame={label} crtc={crtc_id} completion=nonblocking-atomic-submit-no-fence active=0 route_preserved=true"
            ));
            (connector_id, crtc_id)
        };
        // Owner-visible panel-off interval. The CRTC is inactive; nothing
        // scans out until the wake modeset re-enables the encoder below.
        thread::sleep(Duration::from_secs(off_seconds));
        emit_stage0_marker(&format!(
            "suspend=display-quiesced frame={label} completion=bounded-active-zero-interval owner_visual_observation_required=true requested_off_seconds={off_seconds} route_preserved=true"
        ));
        emit_stage0_marker(&format!(
            "suspend=display-off-interval-complete frame={label} off_seconds={off_seconds} wait=inline-active-zero-interval route_preserved=true"
        ));
        emit_stage0_marker(&format!(
            "wake=video-engine-restart-begin frame={label} connector={connector_id} crtc={crtc_id} method=full-atomic-modeset-real-out-fence active=0-to-1"
        ));
        // Real full atomic modeset present: transitions ACTIVE 0->1 with mode,
        // plane, framebuffer, and a real out-fence, re-running the SDE encoder
        // video-mode enable so VIDEO_ENGINE turns back on. Bounded by the
        // profile out-fence timeout inside present_with_cadence.
        self.present_with_cadence(label, source, ProofCadence::Full)
            .map_err(|error| format!("wake full-modeset present failed: {error}"))?;
        emit_stage0_marker(&format!(
            "wake=display-reactivate-accepted frame={label} completion=full-atomic-modeset-out-fence active=1 route_preserved=true legacy_dpms_off_inflight=false video_engine=expected-on"
        ));
        emit_stage0_marker(&format!(
            "wake=display-reactivation-released frame={label} completion=full-atomic-modeset-committed retained_frame=true owner_visual_required=true"
        ));
        Ok(())
    }

    // @ref LLP 0157#10-suspend-and-wake — Linux's legacy DPMS compatibility
    // ioctl turns off the retained scanout graph but can remain blocked after
    // doing so. A sacrificial thread owns only that ioctl; the resident Exact
    // state owner remains schedulable while the N-SILVER diagnostic kernel
    // proves inactive state and submits the delayed ACTIVE=1 transition.
    fn suspend_and_resume(&mut self, label: &str, source: &Frame, off_seconds: u64) -> Result<()> {
        // Arm slightly beyond the requested interval so the pre-readied helper
        // can enter DPMS-off without shortening the visible five-second dwell.
        const DPMS_DISPATCH_GUARD_MS: u32 = 250;
        const DPMS_HELPER_READY_TIMEOUT_MS: u32 = 3_000;
        const REACTIVATION_STATUS_TIMEOUT_MS: u64 = 9_000;
        const REACTIVATION_SETTLE_MS: u64 = 500;
        if off_seconds == 0 || off_seconds > 30 {
            return Err("DRM suspend interval must be between 1 and 30 seconds".into());
        }
        if label.starts_with("rung20-") {
            return self.suspend_and_resume_with_nonblocking_crtc_cycle(label, source, off_seconds);
        }
        let source_sha256 = source.sha256_hex();
        let presenter = self
            .presenter
            .as_mut()
            .ok_or_else(|| "DRM presenter is already shut down".to_owned())?;
        let route = presenter.transport_mut().profile().route();
        let connector_id = route.connector_id();
        let crtc_id = route.crtc_id();
        let requested_off_millis = u32::try_from(off_seconds)
            .ok()
            .and_then(|seconds| seconds.checked_mul(1_000))
            .ok_or_else(|| "kernel reactivation delay overflowed".to_owned())?;
        let kernel_delay_millis = requested_off_millis
            .checked_add(DPMS_DISPATCH_GUARD_MS)
            .ok_or_else(|| "guarded kernel reactivation delay overflowed".to_owned())?;
        let mut dpms_off = presenter
            .transport_mut()
            .kernel_mut()
            .prepare_connector_dpms_off(connector_id, DPMS_HELPER_READY_TIMEOUT_MS)
            .map_err(|error| format!("cannot prepare sacrificial DPMS-off owner: {error}"))?;
        emit_stage0_marker(&format!(
            "suspend=display-dpms-helper-ready frame={label} connector={connector_id} ownership=sacrificial-thread main_owner=resident-exact-state timeout_ms={DPMS_HELPER_READY_TIMEOUT_MS}"
        ));
        emit_stage0_marker(&format!(
            "wake=kernel-reactivation-arm-begin frame={label} crtc={crtc_id} off_millis={kernel_delay_millis} requested_off_millis={requested_off_millis} worker=system-highpri retained_route=true"
        ));
        emit_stage0_marker(&format!(
            "suspend=display-dpms-off-begin frame={label} source_rgba_sha256={source_sha256} connector={connector_id} crtc={crtc_id} dpms=3 owner=sacrificial-thread preserved=connector,mode,plane,framebuffer"
        ));
        arm_kernel_crtc_reactivation(crtc_id, kernel_delay_millis)?;
        // Arming the kernel worker is the final fallible operation before the
        // sacrificial thread enters the compatibility ioctl. If its bounded
        // trigger fails, the worker observes ACTIVE still true and fails closed
        // without turning off the panel.
        disable_stage0_direct_marker_transport();
        dpms_off
            .trigger()
            .map_err(|error| format!("cannot dispatch sacrificial DPMS-off owner: {error}"))?;
        emit_stage0_marker(&format!(
            "suspend=display-dpms-off-dispatched frame={label} completion=sacrificial-thread-entered-ioctl dpms=3 main_owner=resident-exact-state"
        ));
        emit_stage0_marker(&format!(
            "wake=kernel-reactivation-status-begin frame={label} crtc={crtc_id} timeout_ms={REACTIVATION_STATUS_TIMEOUT_MS}"
        ));
        let kernel_status = wait_for_kernel_crtc_reactivation(
            crtc_id,
            kernel_delay_millis,
            Duration::from_millis(REACTIVATION_STATUS_TIMEOUT_MS),
        )?;
        emit_stage0_marker(&format!(
            "suspend=display-quiesced frame={label} completion=kernel-worker-observed-inactive-before-reactivation dpms=off route_preserved=true requested_off_seconds={off_seconds} wake_delay_ms={kernel_delay_millis}"
        ));
        emit_stage0_marker(&format!(
            "suspend=display-off-interval-complete frame={label} off_seconds={off_seconds} wake_delay_ms={kernel_delay_millis} wait=prearmed-kernel-delayed-work route_preserved=true"
        ));
        emit_stage0_marker(&format!(
            "wake=display-reactivate-accepted frame={label} completion=kernel-highpri-nonblocking-atomic-submit status={} timeout_ms={REACTIVATION_STATUS_TIMEOUT_MS} active=1 route_preserved=true",
            compact_marker_text(&kernel_status)
        ));
        thread::sleep(Duration::from_millis(REACTIVATION_SETTLE_MS));
        emit_stage0_marker(&format!(
            "wake=display-reactivation-released frame={label} completion=submit-accepted settle_ms={REACTIVATION_SETTLE_MS} retained_frame=true owner_visual_required=true"
        ));
        drop(dpms_off);
        Ok(())
    }

    fn shutdown(&mut self) -> Result<()> {
        if !self.gpu_metrics.is_empty() {
            let mut cpu = self
                .gpu_metrics
                .iter()
                .map(|sample| sample.cpu_reference_ns)
                .collect::<Vec<_>>();
            let mut gpu_device = self
                .gpu_metrics
                .iter()
                .map(|sample| sample.gpu.gpu_duration_ns)
                .collect::<Vec<_>>();
            let mut gpu_caller = self
                .gpu_metrics
                .iter()
                .map(|sample| sample.gpu_caller_wall_ns)
                .collect::<Vec<_>>();
            let mut cpu_power = self
                .gpu_metrics
                .iter()
                .map(|sample| sample.power.cpu_power_estimate_uw())
                .collect::<Vec<_>>();
            let mut gpu_power = self
                .gpu_metrics
                .iter()
                .map(|sample| sample.power.gpu_power_estimate_uw())
                .collect::<Vec<_>>();
            let mut gpu_busy = Vec::with_capacity(self.gpu_metrics.len());
            let mut gpu_total = Vec::with_capacity(self.gpu_metrics.len());
            let mut gpu_busy_observed_frames = 0usize;
            for sample in &self.gpu_metrics {
                let (busy, total) = sample.power.gpu_kgsl_work();
                gpu_busy.push(busy);
                gpu_total.push(total);
                if busy != 0 && total != 0 {
                    gpu_busy_observed_frames += 1;
                }
            }
            cpu.sort_unstable();
            gpu_device.sort_by(f64::total_cmp);
            gpu_caller.sort_unstable();
            cpu_power.sort_unstable();
            gpu_power.sort_unstable();
            gpu_busy.sort_unstable();
            gpu_total.sort_unstable();
            let middle = cpu.len() / 2;
            let device = &self.gpu_metrics[0].gpu;
            emit_stage0_marker(&format!(
                "gpu_composite=summary renderer={} kmd={} device={} frames={} parity_failures=0 gpu_submission_proof=timestamp-query+fence cpu_reference_median_ns={} gpu_device_median_ns={:.3} gpu_caller_median_ns={} cpu_battery_power_estimate_median_uw={} gpu_battery_power_estimate_median_uw={} gpu_kgsl_busy_work_median={} gpu_kgsl_total_work_median={} gpu_kgsl_busy_observed_frames={} cadence_completion=out-fence",
                device.renderer,
                device.kmd,
                compact_marker_text(&device.device_name),
                cpu.len(),
                cpu[middle],
                gpu_device[middle],
                gpu_caller[middle],
                cpu_power[middle],
                gpu_power[middle],
                gpu_busy[middle],
                gpu_total[middle],
                gpu_busy_observed_frames,
            ));
            println!(
                "drm.exact.gpu-summary renderer={} kmd={} device={} frames={} parity_failures=0 gpu_submission_proof=timestamp-query+fence cpu_reference_median_ns={} gpu_device_median_ns={:.3} gpu_caller_median_ns={} cpu_battery_power_estimate_median_uw={} gpu_battery_power_estimate_median_uw={} gpu_kgsl_busy_work_median={} gpu_kgsl_total_work_median={} gpu_kgsl_busy_observed_frames={} cadence_completion=out-fence",
                device.renderer,
                device.kmd,
                device.device_name,
                cpu.len(),
                cpu[middle],
                gpu_device[middle],
                gpu_caller[middle],
                cpu_power[middle],
                gpu_power[middle],
                gpu_busy[middle],
                gpu_total[middle],
                gpu_busy_observed_frames,
            );
        }
        let gpu_result = match self.gpu.take() {
            Some(gpu) => gpu.shutdown(),
            None => Ok(()),
        };
        let drm_result = match self.presenter.take() {
            Some(presenter) => {
                let mut session = presenter.into_transport();
                session
                    .shutdown()
                    .map_err(|error| format!("DRM shutdown failed: {error}"))
            }
            None => Ok(()),
        };
        match (gpu_result, drm_result) {
            (Err(gpu_error), Err(drm_error)) => {
                Err(format!("GPU shutdown failed: {gpu_error}; {drm_error}"))
            }
            (Err(gpu_error), Ok(())) => Err(gpu_error),
            (Ok(()), Err(drm_error)) => Err(drm_error),
            (Ok(()), Ok(())) => Ok(()),
        }
    }

    fn present_retained_front_buffer(&mut self, label: &str, source: &Frame) -> Result<()> {
        use expose_backend_drm::{prepare_xrgb8888, AtomicPresentRequest};
        use expose_scene::hash::sha256_hex;

        if self.gpu.is_some() || !self.gpu_metrics.is_empty() || self.writeback_enabled {
            return Err(
                "retained front-buffer updates require the CPU-only presentation path".into(),
            );
        }
        let presenter_config = self
            .presenter
            .as_ref()
            .ok_or_else(|| "DRM presenter is already shut down".to_owned())?;
        let mode_width = presenter_config.config().mode_width();
        let mode_height = presenter_config.config().mode_height();
        let (scanout, offset_x, offset_y) =
            centered_letterbox_translated(source, mode_width, mode_height, self.scale, 0)?;
        let prepared = prepare_xrgb8888(presenter_config.config(), &scanout)
            .map_err(|error| format!("retained scanout preparation failed: {error}"))?;
        let presenter = self
            .presenter
            .as_mut()
            .ok_or_else(|| "DRM presenter is already shut down".to_owned())?;
        let route = presenter.transport().profile().route();
        let request = AtomicPresentRequest {
            connector_id: route.connector_id(),
            crtc_id: route.crtc_id(),
            plane_id: route.plane_id(),
            mode_width: route.width(),
            mode_height: route.height(),
            source: &prepared,
        };
        emit_stage0_marker(&format!(
            "frame={label} retained_scanout_update=begin source_rgba_sha256={} scanout_rgba_sha256={} drm_ioctl=none",
            source.sha256_hex(), scanout.sha256_hex()
        ));
        presenter
            .transport_mut()
            .refresh_retained_front_buffer(request)
            .map_err(|error| format!("DRM retained front-buffer update failed: {error}"))?;
        emit_stage0_marker(&format!(
            "frame={label} retained_scanout_update=accepted completion=cpu-mapped-front-buffer memory_barrier=seq-cst drm_ioctl=none retained_framebuffer=true"
        ));
        println!(
            "drm.exact.{label} source_rgba_sha256={} scanout_rgba_sha256={} xr24_sha256={} completion=retained-front-buffer-write drm_ioctl=none letterbox_offset={offset_x},{offset_y}",
            source.sha256_hex(),
            scanout.sha256_hex(),
            sha256_hex(prepared.pixels()),
        );
        Ok(())
    }

    fn spawn_owner_exit_guardian(&mut self, hold_millis: u32) -> Result<i32> {
        let presenter = self
            .presenter
            .as_mut()
            .ok_or_else(|| "DRM presenter is already shut down".to_owned())?;
        presenter
            .transport_mut()
            .kernel_mut()
            .spawn_owner_exit_guardian(hold_millis)
            .map_err(|error| format!("cannot spawn DRM owner exit guardian: {error}"))
    }
}

#[cfg(target_os = "linux")]
fn compact_marker_text(value: &str) -> String {
    value
        .chars()
        .map(|character| {
            if character.is_ascii_graphic() && character != '=' {
                character
            } else {
                '_'
            }
        })
        .take(120)
        .collect()
}

#[cfg(target_os = "linux")]
fn n_silver_checkpoint_line_selected(line: &str) -> bool {
    const NEEDLES: &[&str] = &[
        "EXACTPHONE suspend=haptic-quiesced",
        "EXACTPHONE suspend=touch-quiesced",
        "EXACTPHONE suspend=display-quiesce-requested",
        "EXACTPHONE suspend=physical-usb-disconnect-required",
        "EXACTPHONE suspend=physical-usb-disconnected",
        "EXACTPHONE suspend=physical-usb-disconnect-confirmed",
        "EXACTPHONE suspend=physical-usb-disconnect-confirmation-miss",
        "EXACTPHONE suspend=usb-link-quiesced",
        "EXACTPHONE suspend=usb-link-quiesce-admitted",
        "EXACTPHONE suspend=usb-link-quiesce-ready",
        "EXACTPHONE suspend=mem-sleep-selected",
        "EXACTPHONE suspend=pm-test-armed",
        "EXACTPHONE suspend=system-freeze-enter",
        "EXACTPHONE suspend=system-freeze-retry",
        "EXACTPHONE wake=system-freeze-returned",
        "EXACTPHONE wake=display-resume-begin",
        "EXACTPHONE wake=frame-preparation-begin",
        "EXACTPHONE wake=display-restored",
        "EXACTPHONE wake=display-reinit-",
        "EXACTPHONE wake=touch-restored",
        "EXACTPHONE wake=state-restored",
        "EXACTPHONE wake=physical-usb-reconnect-required",
        "EXACTPHONE wake=physical-usb-reconnected",
        "EXACTPHONE suspend=usb-link-self-",
        "EXACTPHONE wake=usb-link-self-",
        "EXACTPHONE suspend=wakeup-source-",
        "EXACTPHONE frame=wake-count-0",
        "EXACTPHONE frame=count-1",
        "EXACTPHONE touch=accepted",
        "EXACTPHONE haptic=pulse-complete",
        "EXACTPHONE session=done-button",
        "EXACTPHONE session=interactive-ready",
        "EXACTPHONE failure=post-disconnect-",
        "EXACTPHONE execution=stage0-noncredit result=passed",
        "EXACTPHONE execution=stage0-noncredit image_class=noncredit-diagnostic result=failed",
    ];
    NEEDLES.iter().any(|needle| line.contains(needle))
}

#[cfg(target_os = "linux")]
fn n_silver_checkpoint_replay_text(line: &str) -> String {
    line.chars()
        .map(|character| {
            if character.is_ascii_graphic() || character == ' ' {
                character
            } else {
                '_'
            }
        })
        .take(768)
        .collect()
}

#[cfg(target_os = "linux")]
fn replay_n_silver_checkpoints_after_reconnect() -> Result<()> {
    let output = fs::File::open(N_SILVER_CHECKPOINT_OUTPUT_PATH).map_err(|error| {
        format!("cannot open {N_SILVER_CHECKPOINT_OUTPUT_PATH} for reconnect replay: {error}")
    })?;
    let mut bytes = Vec::new();
    output
        .take(N_SILVER_CHECKPOINT_REPLAY_MAX_BYTES + 1)
        .read_to_end(&mut bytes)
        .map_err(|error| {
            format!("cannot read {N_SILVER_CHECKPOINT_OUTPUT_PATH} for reconnect replay: {error}")
        })?;
    if bytes.len() as u64 > N_SILVER_CHECKPOINT_REPLAY_MAX_BYTES {
        return Err(format!(
            "N-SILVER checkpoint output exceeds reconnect replay bound: bytes={} max_bytes={N_SILVER_CHECKPOINT_REPLAY_MAX_BYTES}",
            bytes.len()
        ));
    }
    let document = std::str::from_utf8(&bytes)
        .map_err(|error| format!("N-SILVER checkpoint output is not UTF-8: {error}"))?;
    emit_stage0_marker(&format!(
        "event=host_rung10_output_replay result=begin bytes={} max_records={N_SILVER_CHECKPOINT_REPLAY_MAX_RECORDS}",
        bytes.len()
    ));
    let mut selected_records = 0usize;
    let mut replayed_records = 0usize;
    for line in document.lines() {
        if !n_silver_checkpoint_line_selected(line) {
            continue;
        }
        selected_records += 1;
        if replayed_records >= N_SILVER_CHECKPOINT_REPLAY_MAX_RECORDS {
            continue;
        }
        replayed_records += 1;
        emit_stage0_marker(&format!(
            "event=host_rung10_output record={replayed_records} data={}",
            n_silver_checkpoint_replay_text(line)
        ));
    }
    let truncated = selected_records > replayed_records;
    emit_stage0_marker(&format!(
        "event=host_rung10_output_replay result=done bytes={} selected_records={selected_records} replayed_records={replayed_records} truncated={}",
        bytes.len(),
        u8::from(truncated)
    ));
    if truncated {
        return Err(format!(
            "N-SILVER reconnect replay record bound exceeded: selected_records={selected_records} max_records={N_SILVER_CHECKPOINT_REPLAY_MAX_RECORDS}"
        ));
    }
    Ok(())
}

#[cfg(target_os = "linux")]
static STAGE0_DIRECT_MARKER_TRANSPORT_ENABLED: std::sync::atomic::AtomicBool =
    std::sync::atomic::AtomicBool::new(true);

#[cfg(target_os = "linux")]
static N_SILVER_PHYSICAL_DISCONNECT_CONFIRMED: std::sync::atomic::AtomicBool =
    std::sync::atomic::AtomicBool::new(false);

#[cfg(target_os = "linux")]
static N_SILVER_RECONNECT_TOKEN_CONFIRMED: std::sync::atomic::AtomicBool =
    std::sync::atomic::AtomicBool::new(false);

#[cfg(target_os = "linux")]
static N_SILVER_SELF_DISCONNECTED: std::sync::atomic::AtomicBool =
    std::sync::atomic::AtomicBool::new(false);

#[cfg(target_os = "linux")]
static N_SILVER_SELF_REATTACHED: std::sync::atomic::AtomicBool =
    std::sync::atomic::AtomicBool::new(false);

fn needs_n_silver_failure_reconnect(
    physical_disconnect_confirmed: bool,
    reconnect_token_confirmed: bool,
) -> bool {
    physical_disconnect_confirmed && !reconnect_token_confirmed
}

#[cfg(target_os = "linux")]
fn rendezvous_after_n_silver_post_disconnect_failure(error: &str) {
    let physical_disconnect_confirmed =
        N_SILVER_PHYSICAL_DISCONNECT_CONFIRMED.load(std::sync::atomic::Ordering::Acquire);
    let reconnect_token_confirmed =
        N_SILVER_RECONNECT_TOKEN_CONFIRMED.load(std::sync::atomic::Ordering::Acquire);
    if !needs_n_silver_failure_reconnect(physical_disconnect_confirmed, reconnect_token_confirmed) {
        return;
    }

    // Candidate 324 reached the attended local-DONE boundary, then returned to
    // fastboot before the absent host could receive the exact failure marker.
    // Keep the resident process and its regular-file evidence alive until the
    // serial-pinned Minisforum endpoint has reopened and supplied its token.
    // PID 1 can then replay the completed checkpoint set over that live link.
    //
    // @ref LLP 0157#10-suspend-and-wake — post-disconnect failures must retain
    // an attributable PM/display boundary without treating a reboot as wake.
    emit_stage0_marker(&format!(
        "failure=post-disconnect-reconnect-required action=replug-n-silver-usb timeout_seconds={N_SILVER_PHYSICAL_RECONNECT_TIMEOUT_SECONDS} proof=pinned-host-token original_error={}",
        compact_marker_text(error)
    ));
    // Under the phone-self-disconnect policy nobody is holding a cable: the
    // pinned host can only reopen ACM and send its token after the phone has
    // restored its own session, so reattach first and record that boundary.
    if N_SILVER_SELF_DISCONNECTED.load(std::sync::atomic::Ordering::Acquire) {
        if let Err(reattach_error) = n_silver_self_reattach_usb_link("failure") {
            emit_stage0_marker(&format!(
                "failure=post-disconnect-self-reattach-failed original_error={} reattach_error={}",
                compact_marker_text(error),
                compact_marker_text(&reattach_error)
            ));
        }
    }
    match wait_for_n_silver_reconnect_token() {
        Ok(()) => {
            enable_stage0_direct_marker_transport_after_reconnect();
            let replay_result = replay_n_silver_checkpoints_after_reconnect();
            emit_stage0_marker(&format!(
                "failure=post-disconnect-reconnected proof=pinned-minisforum-acm-reopen-token action=replay-before-exit checkpoint_replay={} original_error={}",
                if replay_result.is_ok() { "passed" } else { "failed" },
                compact_marker_text(error),
            ));
            if let Err(replay_error) = replay_result {
                emit_stage0_marker(&format!(
                    "failure=post-disconnect-host-replay-failed original_error={} replay_error={}",
                    compact_marker_text(error),
                    compact_marker_text(&replay_error)
                ));
            }
        }
        Err(reconnect_error) => emit_stage0_marker(&format!(
            "failure=post-disconnect-reconnect-failed action=exit original_error={} reconnect_error={}",
            compact_marker_text(error),
            compact_marker_text(&reconnect_error)
        )),
    }
}

#[cfg(target_os = "linux")]
fn disable_stage0_direct_marker_transport() {
    // @ref LLP 0157#10-suspend-and-wake — a wake-completion proof must not
    // depend on an ACM write whose progress can itself depend on display wake.
    STAGE0_DIRECT_MARKER_TRANSPORT_ENABLED.store(false, std::sync::atomic::Ordering::Release);
}

#[cfg(target_os = "linux")]
fn enable_stage0_direct_marker_transport_after_reconnect() {
    // The owner-confirmed disconnect boundary disables tty output before the
    // cable disappears. Once the serial-pinned host token has been consumed,
    // the same endpoint is live again and a bounded direct marker is safe. It
    // preserves the exact post-freeze error even if PID 1's later file replay
    // is lost during the temporary-OS return to fastboot.
    //
    // @ref LLP 0157#10-suspend-and-wake — reconnect restores evidence
    // transport only after the pinned host has proven the physical link.
    STAGE0_DIRECT_MARKER_TRANSPORT_ENABLED.store(true, std::sync::atomic::Ordering::Release);
}

#[cfg(not(target_os = "linux"))]
fn disable_stage0_direct_marker_transport() {}

#[cfg(target_os = "linux")]
fn emit_stage0_marker(message: &str) {
    use std::os::unix::ffi::OsStrExt;

    unsafe extern "C" {
        fn fcntl(fd: std::os::raw::c_int, command: std::os::raw::c_int, ...)
            -> std::os::raw::c_int;
        fn write(fd: std::os::raw::c_int, bytes: *const std::ffi::c_void, count: usize) -> isize;
    }

    const F_GETFL: std::os::raw::c_int = 3;
    const F_SETFL: std::os::raw::c_int = 4;
    const O_NONBLOCK: std::os::raw::c_int = 0x800;

    let line = format!("EXACTPHONE {message}\n");
    // The post-disconnect payload file is the live proof carrier, but a reboot
    // before USB returns would otherwise erase its final checkpoint. Mirror
    // the same bounded line into printk/ramoops so Android's privileged
    // recovery collector can identify the exact last completed operation.
    //
    // @ref LLP 0157#10-suspend-and-wake — the suspend/wake acceptance path
    // needs a durable failure boundary independent of the USB tether it is
    // deliberately removing.
    if let Ok(mut kmsg) = fs::OpenOptions::new()
        .write(true)
        .custom_flags(O_NONBLOCK)
        .open("/dev/kmsg")
    {
        let _ = kmsg.write_all(line.as_bytes());
    }
    let direct_transport_enabled =
        STAGE0_DIRECT_MARKER_TRANSPORT_ENABLED.load(std::sync::atomic::Ordering::Acquire);
    if !direct_transport_enabled {
        // Once the DPMS boundary is armed, bypass Rust's process-global stdout
        // mutex as well as ACM. Stage0 opened fd 1 as an O_APPEND regular file,
        // so one direct write retains the marker without depending on another
        // userspace thread or the display-coupled tty path.
        let mut written = 0;
        while written < line.len() {
            // SAFETY: fd 1 is the inherited payload-output file and the
            // remaining bytes stay readable for the duration of this call.
            let count = unsafe {
                write(
                    1,
                    line.as_bytes()[written..].as_ptr().cast(),
                    line.len() - written,
                )
            };
            if count <= 0 {
                return;
            }
            written += count as usize;
        }
        return;
    }

    // Before the device-sensitive boundary, mirror every marker to the payload
    // file before attempting the low-latency ACM path.
    {
        let mut stdout = io::stdout().lock();
        let _ = stdout.write_all(line.as_bytes());
        let _ = stdout.flush();
    }

    let Some(fd) = env::var_os("EXPOSE_STAGE0_ACM_FD").and_then(|value| {
        std::str::from_utf8(value.as_bytes())
            .ok()?
            .parse::<i32>()
            .ok()
    }) else {
        return;
    };
    if fd < 0 || fd > 1024 {
        return;
    }
    // The stage0 ACM endpoint is evidence transport, not part of the display
    // transaction's completion boundary. A downstream wake commit can make a
    // blocking tty write wait indefinitely even after its preceding KMS ioctl
    // returned. Temporarily make this inherited description nonblocking and
    // bound retries; later state proofs fail closed if a required line cannot
    // be retained by the host runner.
    //
    // @ref LLP 0157#10-suspend-and-wake — evidence transport must not prevent
    // the unchanged Count: 0 frame from reaching its vblank-progress wake proof.
    // SAFETY: F_GETFL/F_SETFL borrow the inherited descriptor without closing
    // or transferring it. The original status flags are restored below.
    let original_flags = unsafe { fcntl(fd, F_GETFL) };
    if original_flags < 0 {
        return;
    }
    if unsafe { fcntl(fd, F_SETFL, original_flags | O_NONBLOCK) } < 0 {
        return;
    }
    let deadline = Instant::now() + Duration::from_millis(250);
    let mut written = 0;
    while written < line.len() {
        // SAFETY: the inherited stage0 fd remains owned by the parent payload
        // runner. Writes borrow it without closing or transferring ownership.
        let result = unsafe { write(fd, line.as_ptr().add(written).cast(), line.len() - written) };
        if result > 0 {
            written += result as usize;
            continue;
        }
        if result < 0 && io::Error::last_os_error().kind() == io::ErrorKind::Interrupted {
            continue;
        }
        if result < 0
            && io::Error::last_os_error().kind() == io::ErrorKind::WouldBlock
            && Instant::now() < deadline
        {
            thread::sleep(Duration::from_millis(1));
            continue;
        }
        break;
    }
    // SAFETY: restore the status flags observed from the same live descriptor.
    let _ = unsafe { fcntl(fd, F_SETFL, original_flags) };
}

#[cfg(not(target_os = "linux"))]
fn emit_stage0_marker(_message: &str) {}

#[cfg(target_os = "linux")]
impl DrmFrameProof for DrmProof {
    fn present_with_cadence(
        &mut self,
        label: &str,
        source: &Frame,
        cadence: ProofCadence,
    ) -> Result<()> {
        DrmProof::present_with_cadence(self, label, source, cadence)
    }

    fn present_with_cadence_translated(
        &mut self,
        label: &str,
        source: &Frame,
        cadence: ProofCadence,
        translate_y_device: i32,
    ) -> Result<()> {
        DrmProof::present_core(self, label, source, cadence, translate_y_device)
    }

    fn present_and_prove(&mut self, label: &str, source: &Frame) -> Result<()> {
        DrmProof::present_and_prove(self, label, source)
    }

    fn suspend_and_resume(&mut self, label: &str, source: &Frame, off_seconds: u64) -> Result<()> {
        DrmProof::suspend_and_resume(self, label, source, off_seconds)
    }

    fn reinit_display_full_modeset_after_resume(
        &mut self,
        label: &str,
        source: &Frame,
    ) -> Result<()> {
        DrmProof::reinit_display_full_modeset_after_resume(self, label, source)
    }

    fn touch_viewport(&self, source: &Frame) -> Result<TargetViewport> {
        let presenter = self
            .presenter
            .as_ref()
            .ok_or_else(|| "DRM presenter is already shut down".to_owned())?;
        let mode_width = presenter.config().mode_width();
        let mode_height = presenter.config().mode_height();
        TargetViewport::centered(
            mode_width as f32,
            mode_height as f32,
            (source.width * self.scale) as f32,
            (source.height * self.scale) as f32,
        )
        .map_err(|error| format!("invalid centered DRM touch viewport: {error}"))
    }
}

#[cfg(target_os = "linux")]
fn centered_letterbox(
    source: &Frame,
    width: u32,
    height: u32,
    scale: u32,
) -> Result<(Frame, u32, u32)> {
    centered_letterbox_translated(source, width, height, scale, 0)
}

// @ref LLP 0034#rubber-banding — overscroll/fling present transform: the
// letterboxed scroll frame is shifted vertically at present time on top of the
// producer-owned (hard-clamped) offset. Positive `translate_y_device` moves
// content down; rows shifted off-screen are dropped and the exposed band stays
// the pre-filled black background. offset_x/offset_y stay the untranslated
// letterbox origin so downstream proof logging is stable.
#[cfg(target_os = "linux")]
fn centered_letterbox_translated(
    source: &Frame,
    width: u32,
    height: u32,
    scale: u32,
    translate_y_device: i32,
) -> Result<(Frame, u32, u32)> {
    if scale == 0 {
        return Err("Exact DRM scale must be nonzero".into());
    }
    let scaled_width = source
        .width
        .checked_mul(scale)
        .ok_or_else(|| "Exact scaled width overflowed".to_owned())?;
    let scaled_height = source
        .height
        .checked_mul(scale)
        .ok_or_else(|| "Exact scaled height overflowed".to_owned())?;
    if scaled_width > width || scaled_height > height {
        return Err(format!(
            "Exact {}x{} frame at {scale}x does not fit DRM mode {width}x{height}",
            source.width, source.height,
        ));
    }
    let offset_x = (width - scaled_width) / 2;
    let offset_y = (height - scaled_height) / 2;
    let mut scanout = Frame::new(width, height);
    for pixel in scanout.pixels.chunks_exact_mut(4) {
        pixel[3] = 0xff;
    }
    let destination_stride = width as usize * 4;
    for source_y in 0..source.height as usize {
        for source_x in 0..source.width as usize {
            let source_start = (source_y * source.width as usize + source_x) * 4;
            let pixel = &source.pixels[source_start..source_start + 4];
            for scale_y in 0..scale as usize {
                let destination_y = offset_y as i64
                    + (source_y * scale as usize + scale_y) as i64
                    + translate_y_device as i64;
                if destination_y < 0 || destination_y >= height as i64 {
                    continue;
                }
                let destination_y = destination_y as usize;
                for scale_x in 0..scale as usize {
                    let destination_x = offset_x as usize + source_x * scale as usize + scale_x;
                    let destination_start = destination_y * destination_stride + destination_x * 4;
                    scanout.pixels[destination_start..destination_start + 4].copy_from_slice(pixel);
                }
            }
        }
    }
    Ok((scanout, offset_x, offset_y))
}

#[cfg(target_os = "linux")]
fn write_xr24_ppm(path: &std::path::Path, width: u32, height: u32, pixels: &[u8]) -> Result<()> {
    let mut bytes = format!("P6\n{width} {height}\n255\n").into_bytes();
    bytes.reserve(pixels.len() / 4 * 3);
    for pixel in pixels.chunks_exact(4) {
        bytes.extend_from_slice(&[pixel[2], pixel[1], pixel[0]]);
    }
    fs::write(path, bytes)
        .map_err(|error| format!("cannot write DRM capture {}: {error}", path.display()))
}

#[cfg(target_os = "linux")]
fn run_crtc_reactivation_helper_from_args(args: &[String]) -> Result<()> {
    let [mode, trigger_fd, ready_fd, result_fd, drm_fd, crtc_id, active_property_id, off_millis] =
        args
    else {
        return Err("invalid DRM CRTC reactivation helper argv".into());
    };
    if mode != expose_backend_drm_linux_sys::CRTC_REACTIVATION_HELPER_MODE {
        return Err("invalid DRM CRTC reactivation helper mode".into());
    }
    let parse_i32 = |value: &str, label: &str| {
        value
            .parse::<i32>()
            .map_err(|_| format!("invalid DRM helper {label}"))
    };
    let parse_u32 = |value: &str, label: &str| {
        value
            .parse::<u32>()
            .map_err(|_| format!("invalid DRM helper {label}"))
    };
    expose_backend_drm_linux_sys::run_crtc_reactivation_helper(
        parse_i32(trigger_fd, "trigger descriptor")?,
        parse_i32(ready_fd, "readiness descriptor")?,
        parse_i32(result_fd, "result descriptor")?,
        parse_i32(drm_fd, "DRM descriptor")?,
        parse_u32(crtc_id, "CRTC id")?,
        parse_u32(active_property_id, "ACTIVE property id")?,
        parse_u32(off_millis, "off interval")?,
    )
    .map_err(|error| format!("DRM CRTC reactivation helper failed: {error}"))
}

#[cfg(target_os = "linux")]
fn run_connector_dpms_on_helper_from_args(args: &[String]) -> Result<()> {
    let [mode, trigger_fd, ready_fd, drm_fd, connector_id, property_id, off_millis] = args else {
        return Err("invalid DRM connector DPMS-on helper argv".into());
    };
    if mode != expose_backend_drm_linux_sys::CONNECTOR_DPMS_ON_HELPER_MODE {
        return Err("invalid DRM connector DPMS-on helper mode".into());
    }
    let parse_i32 = |value: &str, label: &str| {
        value
            .parse::<i32>()
            .map_err(|_| format!("invalid DRM helper {label}"))
    };
    let parse_u32 = |value: &str, label: &str| {
        value
            .parse::<u32>()
            .map_err(|_| format!("invalid DRM helper {label}"))
    };
    expose_backend_drm_linux_sys::run_connector_dpms_on_helper(
        parse_i32(trigger_fd, "trigger descriptor")?,
        parse_i32(ready_fd, "readiness descriptor")?,
        parse_i32(drm_fd, "DRM descriptor")?,
        parse_u32(connector_id, "connector id")?,
        parse_u32(property_id, "DPMS property id")?,
        parse_u32(off_millis, "off interval")?,
    )
    .map_err(|error| format!("DRM connector DPMS-on helper failed: {error}"))
}

fn main() {
    let args = env::args().skip(1).collect::<Vec<_>>();
    #[cfg(target_os = "linux")]
    if args.first().map(String::as_str)
        == Some(expose_backend_drm_linux_sys::CRTC_REACTIVATION_HELPER_MODE)
    {
        // This exec image communicates only over the inherited readiness and
        // result pipes. Avoid stdout/stderr because the parent deliberately
        // disables direct stage0 transport before the trigger boundary.
        std::process::exit(if run_crtc_reactivation_helper_from_args(&args).is_ok() {
            0
        } else {
            126
        });
    }
    #[cfg(target_os = "linux")]
    if args.first().map(String::as_str)
        == Some(expose_backend_drm_linux_sys::CONNECTOR_DPMS_ON_HELPER_MODE)
    {
        // The detached helper communicates only through its readiness pipe;
        // the legacy DPMS-on ioctl itself may never return.
        std::process::exit(if run_connector_dpms_on_helper_from_args(&args).is_ok() {
            0
        } else {
            126
        });
    }
    let result = match args.as_slice() {
        [mode] if mode == "--worker" => {
            return match run_worker_from_inherited_descriptors() {
                Ok(()) => {}
                Err(error) => {
                    eprintln!("exact worker failed: {error}");
                    std::process::exit(1);
                }
            };
        }
        [mode] if mode == "--automated" => run_automated_threaded(),
        [mode] if mode == "--self-checks" => run_self_checks(),
        [mode, node, profile_flag, profile, capture_flag, capture_dir]
            if mode == "--drm"
                && profile_flag == "--profile"
                && capture_flag == "--capture-dir" =>
        {
            run_drm_threaded(node, profile, Some(capture_dir), 0, false)
        }
        [mode, node, profile_flag, profile, hold_flag, hold_seconds]
            if mode == "--drm-stage0"
                && profile_flag == "--profile"
                && hold_flag == "--hold-seconds" =>
        {
            parse_stage0_hold(hold_seconds).and_then(|hold_seconds| {
                run_drm_threaded(node, profile, None, hold_seconds, true)
            })
        }
        [mode, node, profile_flag, profile, rgba_flag, rgba_path, width_flag, width, height_flag, height]
            if mode == "--drm-camera-frame"
                && profile_flag == "--profile"
                && rgba_flag == "--rgba"
                && width_flag == "--width"
                && height_flag == "--height" =>
        {
            run_drm_camera_frame_threaded(node, profile, rgba_path, width, height)
        }
        [mode, node, profile_flag, profile, seconds_flag, seconds]
            if mode == "--drm-camera-live"
                && profile_flag == "--profile"
                && seconds_flag == "--seconds" =>
        {
            parse_stage0_hold(seconds)
                .and_then(|seconds| run_drm_camera_live_threaded(node, profile, seconds))
        }
        [mode, node, profile_flag, profile, seconds_flag, seconds]
            if mode == "--drm-rung20-sensors"
                && profile_flag == "--profile"
                && seconds_flag == "--phase-seconds" =>
        {
            parse_stage0_hold(seconds)
                .and_then(|seconds| run_drm_rung20_sensors_threaded(node, profile, seconds))
        }
        [mode, once, nonce] if mode == "--window" && once == "--run-nonce" => {
            run_window_mode(nonce)
        }
        _ => Err(
            "usage: expose-exact-native-host-gate (--automated | --self-checks | --window --run-nonce <64-lowercase-hex> | --drm <node> --profile <profile> --capture-dir <dir> | --drm-stage0 <node> --profile <profile> --hold-seconds <0..120> | --drm-camera-frame <node> --profile <profile> --rgba <file> --width <pixels> --height <pixels> | --drm-camera-live <node> --profile <profile> --seconds <1..85> | --drm-rung20-sensors <node> --profile <profile> --phase-seconds <5..45>)"
                .into(),
        ),
    };
    if let Err(error) = result {
        if matches!(
            args.first().map(String::as_str),
            Some(
                "--drm-stage0"
                    | "--drm-camera-frame"
                    | "--drm-camera-live"
                    | "--drm-rung20-sensors"
            )
        ) {
            #[cfg(target_os = "linux")]
            emit_stage0_marker(&format!(
                "execution=stage0-noncredit image_class=noncredit-diagnostic result=failed llp_0137_item_12_qualified=false llp_0147_developer_pixel_proof=false llp_0151_credit=false module_load_force=false error={}",
                compact_marker_text(&error),
            ));
            #[cfg(target_os = "linux")]
            rendezvous_after_n_silver_post_disconnect_failure(&error);
            eprintln!("Stage0PhoneIntegrationNonCredit failed: {error}");
        } else {
            eprintln!("DeveloperPixelProof failed: {error}");
        }
        std::process::exit(1);
    }
}

fn parse_stage0_hold(value: &str) -> Result<u64> {
    let seconds = value
        .parse::<u64>()
        .map_err(|_| "stage0 DRM hold must be an integer".to_owned())?;
    if seconds > 120 {
        return Err("stage0 DRM hold must be between 0 and 120 seconds".into());
    }
    Ok(seconds)
}

#[cfg(target_os = "linux")]
fn touch_transform_flag(name: &str) -> Result<bool> {
    let value = env::var_os(name);
    parse_boolean_flag(value.as_deref()).map_err(|error| format!("{name} {error}"))
}

#[cfg(target_os = "linux")]
fn touch_wait_seconds() -> Result<u64> {
    let value = env::var_os(TOUCH_WAIT_SECONDS_ENV);
    parse_touch_wait_seconds(value.as_deref())
        .map_err(|error| format!("{TOUCH_WAIT_SECONDS_ENV} {error}"))
}

// The selected RT6010 path has no evdev force-feedback node. The first native
// rung uses only the exact installed-build module and a bounded waveform
// captured from its stock AAC library with a fake hardware node. It submits
// that 100-byte buffer through the driver's RTP ioctl at the stock-observed
// gain, requires active playback readback, then issues the driver's explicit
// STOP and requires stopped-state readback. The earlier RAM/index and QPNP
// discriminators remain physically negative historical controls.
// @ref LLP 0157#1-tappable-counter-with-haptic-feedback — feedback fires only
// after the same real tap has crossed Exact's authenticated acceptance barrier.
#[cfg(target_os = "linux")]
#[derive(Debug)]
enum Stage0Haptic {
    Disabled,
    Unavailable {
        mode: &'static str,
        reason: String,
    },
    QpnpArmed {
        led_name: String,
        brightness_path: PathBuf,
        pulse_count: u32,
    },
    Rt6010Armed {
        i2c_node: PathBuf,
        gain_path: PathBuf,
        play_path: PathBuf,
        misc_path: PathBuf,
        misc_device: fs::File,
        pulse_count: u32,
        start_readback: Option<u32>,
        stop_readback: Option<u32>,
    },
}

#[cfg(target_os = "linux")]
impl Stage0Haptic {
    fn prepare(stage0_noncredit: bool) -> Result<Self> {
        let Some(mode) = env::var_os(HAPTIC_MODE_ENV) else {
            return Ok(Self::Disabled);
        };
        if !stage0_noncredit {
            return Err(format!(
                "{HAPTIC_MODE_ENV} is restricted to stage0 noncredit runs"
            ));
        }
        let mode = mode
            .to_str()
            .ok_or_else(|| format!("{HAPTIC_MODE_ENV} is not UTF-8"))?;
        match mode {
            QPNP_VIBRATOR_LDO_MODE => Self::prepare_qpnp(),
            RT6010_STOCK_RTP_MODE => Self::prepare_rt6010(),
            _ => Err(format!(
                "{HAPTIC_MODE_ENV} must be {QPNP_VIBRATOR_LDO_MODE} or {RT6010_STOCK_RTP_MODE}, got {mode:?}"
            )),
        }
    }

    fn prepare_qpnp() -> Result<Self> {
        let leds_root = Path::new("/sys/class/leds");
        let entries = match fs::read_dir(leds_root) {
            Ok(entries) => entries,
            Err(error) if error.kind() == io::ErrorKind::NotFound => {
                let reason = "led-class-absent".to_owned();
                emit_stage0_marker(&format!(
                    "haptic=unavailable mode={QPNP_VIBRATOR_LDO_MODE} reason={reason}"
                ));
                return Ok(Self::Unavailable {
                    mode: QPNP_VIBRATOR_LDO_MODE,
                    reason,
                });
            }
            Err(error) => return Err(format!("cannot enumerate {}: {error}", leds_root.display())),
        };

        let mut candidates = Vec::new();
        for entry in entries {
            let entry = entry.map_err(|error| format!("cannot enumerate LED class: {error}"))?;
            let path = entry.path();
            let brightness_path = path.join("brightness");
            if !brightness_path.is_file() {
                continue;
            }
            let module_path = match fs::canonicalize(path.join("device/driver/module")) {
                Ok(path) => path,
                Err(_) => continue,
            };
            if module_path.file_name().and_then(|name| name.to_str())
                != Some(QPNP_VIBRATOR_LDO_MODULE)
            {
                continue;
            }
            let led_name = entry
                .file_name()
                .into_string()
                .map_err(|_| "QPNP vibrator LED class name is not UTF-8".to_owned())?;
            candidates.push((led_name, brightness_path));
        }

        if candidates.is_empty() {
            let reason = "exact-driver-node-absent".to_owned();
            emit_stage0_marker(&format!(
                "haptic=unavailable mode={QPNP_VIBRATOR_LDO_MODE} reason={reason}"
            ));
            return Ok(Self::Unavailable {
                mode: QPNP_VIBRATOR_LDO_MODE,
                reason,
            });
        }
        if candidates.len() != 1 {
            return Err(format!(
                "QPNP vibrator discovery is ambiguous: {} exact-driver nodes",
                candidates.len()
            ));
        }
        let (led_name, brightness_path) = candidates.remove(0);
        let led_root = brightness_path
            .parent()
            .ok_or_else(|| "QPNP vibrator brightness path has no parent".to_owned())?;
        let max_brightness = fs::read_to_string(led_root.join("max_brightness"))
            .map_err(|error| format!("cannot read QPNP max_brightness: {error}"))?
            .trim()
            .parse::<u32>()
            .map_err(|_| "QPNP max_brightness is not an integer".to_owned())?;
        if max_brightness == 0 {
            return Err("QPNP max_brightness is zero".into());
        }
        let current_brightness = fs::read_to_string(&brightness_path)
            .map_err(|error| format!("cannot read QPNP brightness: {error}"))?
            .trim()
            .parse::<u32>()
            .map_err(|_| "QPNP brightness is not an integer".to_owned())?;
        if current_brightness != 0 {
            return Err(format!(
                "QPNP vibrator must be idle before arming, got brightness {current_brightness}"
            ));
        }

        emit_stage0_marker(&format!(
            "haptic=armed mode={QPNP_VIBRATOR_LDO_MODE} led={} pulse_ms={QPNP_VIBRATOR_PULSE_MS} brightness=1 max_brightness={max_brightness}",
            compact_marker_text(&led_name),
        ));
        Ok(Self::QpnpArmed {
            led_name,
            brightness_path,
            pulse_count: 0,
        })
    }

    fn prepare_rt6010() -> Result<Self> {
        let config = match fs::read(RT6010_CONFIG_PATH) {
            Ok(config) => config,
            Err(error) if error.kind() == io::ErrorKind::NotFound => {
                return Ok(Self::rt6010_unavailable("exact-stock-config-absent"));
            }
            Err(error) => {
                return Err(format!(
                    "cannot read exact RT6010 config {RT6010_CONFIG_PATH}: {error}"
                ));
            }
        };
        let config_sha256 = hex_digest(Sha256::digest(&config));
        if config.len() != RT6010_CONFIG_BYTES || config_sha256 != RT6010_CONFIG_SHA256 {
            return Err(format!(
                "exact RT6010 config mismatch: bytes={} sha256={config_sha256}",
                config.len()
            ));
        }

        let i2c_node = PathBuf::from(RT6010_I2C_NODE);
        if !i2c_node.is_dir() {
            return Ok(Self::rt6010_unavailable("exact-i2c-node-absent"));
        }
        let control_node = PathBuf::from(RT6010_LED_CONTROL_NODE);
        if !control_node.is_dir() {
            return Ok(Self::rt6010_unavailable("rt6010-led-control-node-absent"));
        }
        let control_device = fs::canonicalize(control_node.join("device"))
            .map_err(|error| format!("cannot resolve RT6010 LED device symlink: {error}"))?;
        let exact_i2c_node = fs::canonicalize(&i2c_node)
            .map_err(|error| format!("cannot resolve exact RT6010 I2C node: {error}"))?;
        if control_device != exact_i2c_node {
            return Err(format!(
                "RT6010 LED control belongs to unexpected device {}",
                control_device.display()
            ));
        }
        let driver = fs::canonicalize(control_node.join("device/driver"))
            .map_err(|error| format!("cannot resolve RT6010 driver symlink: {error}"))?;
        if driver.file_name().and_then(|name| name.to_str()) != Some(RT6010_DRIVER_NAME) {
            return Err(format!(
                "RT6010 I2C node is bound to unexpected driver {}",
                driver.display()
            ));
        }
        let module = fs::canonicalize(control_node.join("device/driver/module"))
            .map_err(|error| format!("cannot resolve RT6010 module symlink: {error}"))?;
        if module.file_name().and_then(|name| name.to_str()) != Some(RT6010_DRIVER_MODULE) {
            return Err(format!(
                "RT6010 I2C node is bound to unexpected module {}",
                module.display()
            ));
        }

        let gain_path = control_node.join("gain");
        let play_path = control_node.join("play");
        if !gain_path.is_file() || !play_path.is_file() {
            return Ok(Self::rt6010_unavailable("stock-rtp-control-absent"));
        }
        let play = read_stage0_sysfs_u32(&play_path, "RT6010 play state")?;
        if play != 0 {
            return Err(format!(
                "RT6010 must be idle before arming, got play state {play}"
            ));
        }

        let misc_path = PathBuf::from(RT6010_MISC_DEVICE);
        let misc_device = match fs::OpenOptions::new()
            .read(true)
            .write(true)
            .open(&misc_path)
        {
            Ok(device) => device,
            Err(error) if error.kind() == io::ErrorKind::NotFound => {
                return Ok(Self::rt6010_unavailable("richtap-misc-node-absent"));
            }
            Err(error) => {
                return Err(format!(
                    "cannot open RT6010 misc node {}: {error}",
                    misc_path.display()
                ));
            }
        };
        let hwinfo =
            rt6010_ioctl_get_i32(&misc_device, RT6010_GET_HWINFO_IOCTL, "get hardware info")?;
        if hwinfo != RT6010_EXPECTED_HWINFO {
            return Err(format!(
                "RT6010 misc node reported unexpected hardware info {hwinfo}"
            ));
        }
        let f0 = rt6010_ioctl_get_i32(&misc_device, RT6010_GET_F0_IOCTL, "get calibrated f0")?;
        if !(RT6010_MIN_F0..=RT6010_MAX_F0).contains(&f0) {
            return Err(format!(
                "RT6010 calibrated f0 {f0} is outside {RT6010_MIN_F0}..={RT6010_MAX_F0}"
            ));
        }
        let rtp_sha256 = hex_digest(Sha256::digest(RT6010_STOCK_RTP));
        if rtp_sha256 != RT6010_STOCK_RTP_SHA256 {
            return Err(format!(
                "captured stock RTP mismatch: bytes={} sha256={rtp_sha256}",
                RT6010_STOCK_RTP.len()
            ));
        }

        emit_stage0_marker(&format!(
            "haptic=armed mode={RT6010_STOCK_RTP_MODE} i2c=2-005f control={} driver={RT6010_DRIVER_NAME} module={RT6010_DRIVER_MODULE} misc={} config_bytes={RT6010_CONFIG_BYTES} config_sha256={RT6010_CONFIG_SHA256} hwinfo={hwinfo} calibrated_f0={f0} calibrated_f0_range={RT6010_MIN_F0}..={RT6010_MAX_F0} rtp_bytes={} rtp_sha256={RT6010_STOCK_RTP_SHA256} rtp_ioctl=0x{RT6010_RTP_IOCTL:x} gain={RT6010_STOCK_RTP_GAIN} gain_basis=stock-aac-trace stop_after_ms={RT6010_STOP_AFTER_MS} stop_ioctl=0x{RT6010_STOP_IOCTL:x}",
            control_node.display(),
            misc_path.display(),
            RT6010_STOCK_RTP.len(),
        ));
        Ok(Self::Rt6010Armed {
            i2c_node,
            gain_path,
            play_path,
            misc_path,
            misc_device,
            pulse_count: 0,
            start_readback: None,
            stop_readback: None,
        })
    }

    fn rt6010_unavailable(reason: &str) -> Self {
        emit_stage0_marker(&format!(
            "haptic=unavailable mode={RT6010_STOCK_RTP_MODE} reason={reason}"
        ));
        Self::Unavailable {
            mode: RT6010_STOCK_RTP_MODE,
            reason: reason.to_owned(),
        }
    }

    fn pulse_after_commit(&mut self) -> Result<()> {
        match self {
            Self::Disabled | Self::Unavailable { .. } => Ok(()),
            Self::QpnpArmed {
                led_name,
                brightness_path,
                pulse_count,
            } => Self::pulse_qpnp(led_name, brightness_path, pulse_count),
            Self::Rt6010Armed {
                i2c_node,
                gain_path,
                play_path,
                misc_path,
                misc_device,
                pulse_count,
                start_readback,
                stop_readback,
            } => Self::pulse_rt6010(
                i2c_node,
                gain_path,
                play_path,
                misc_path,
                misc_device,
                pulse_count,
                start_readback,
                stop_readback,
            ),
        }
    }

    // @ref LLP 0157#10-suspend-and-wake — display-off is admitted only after
    // the selected haptic backend proves its actuator is not playing.
    fn require_idle_for_suspend(&self) -> Result<&'static str> {
        match self {
            Self::Disabled => {
                emit_stage0_marker("suspend=haptic-quiesced mode=off readback=disabled");
                Ok("disabled")
            }
            Self::Unavailable { mode, reason } => {
                emit_stage0_marker(&format!(
                    "suspend=haptic-quiesced mode={} readback=unavailable reason={}",
                    compact_marker_text(mode),
                    compact_marker_text(reason),
                ));
                Ok("unavailable")
            }
            Self::QpnpArmed {
                brightness_path, ..
            } => {
                let brightness =
                    read_stage0_sysfs_u32(brightness_path, "QPNP suspend brightness state")?;
                if brightness != 0 {
                    return Err(format!(
                        "QPNP vibrator is active at suspend boundary: brightness={brightness}"
                    ));
                }
                emit_stage0_marker(
                    "suspend=haptic-quiesced mode=qpnp-vibrator-ldo brightness_readback=0",
                );
                Ok("brightness-0")
            }
            Self::Rt6010Armed { play_path, .. } => {
                let play = read_stage0_sysfs_u32(play_path, "RT6010 suspend play state")?;
                if play != 0 {
                    return Err(format!("RT6010 is active at suspend boundary: play={play}"));
                }
                emit_stage0_marker("suspend=haptic-quiesced mode=rt6010-stock-rtp play_readback=0");
                Ok("play-0")
            }
        }
    }

    fn pulse_qpnp(led_name: &str, brightness_path: &Path, pulse_count: &mut u32) -> Result<()> {
        emit_stage0_marker(&format!(
            "haptic=pulse-begin mode={QPNP_VIBRATOR_LDO_MODE} led={} pulse_ms={QPNP_VIBRATOR_PULSE_MS} brightness=1",
            compact_marker_text(led_name),
        ));
        fs::write(&*brightness_path, b"1\n")
            .map_err(|error| format!("cannot start QPNP vibrator pulse: {error}"))?;
        thread::sleep(Duration::from_millis(QPNP_VIBRATOR_PULSE_MS));
        fs::write(&*brightness_path, b"0\n")
            .map_err(|error| format!("cannot stop QPNP vibrator pulse: {error}"))?;
        let readback = fs::read_to_string(&*brightness_path)
            .map_err(|error| format!("cannot read back stopped QPNP vibrator: {error}"))?;
        if readback.trim() != "0" {
            return Err(format!(
                "QPNP vibrator stop readback is not zero: {:?}",
                readback.trim()
            ));
        }

        *pulse_count = pulse_count
            .checked_add(1)
            .ok_or_else(|| "QPNP vibrator pulse count overflowed".to_owned())?;
        emit_stage0_marker(&format!(
            "haptic=pulse-complete mode={QPNP_VIBRATOR_LDO_MODE} led={} pulse_index={} pulse_ms={QPNP_VIBRATOR_PULSE_MS} brightness=1 stop_readback=0",
            compact_marker_text(led_name),
            *pulse_count,
        ));
        Ok(())
    }

    #[allow(clippy::too_many_arguments)]
    fn pulse_rt6010(
        i2c_node: &Path,
        gain_path: &Path,
        play_path: &Path,
        misc_path: &Path,
        misc_device: &fs::File,
        pulse_count: &mut u32,
        start_readback: &mut Option<u32>,
        stop_readback: &mut Option<u32>,
    ) -> Result<()> {
        emit_stage0_marker(&format!(
            "haptic=pulse-begin mode={RT6010_STOCK_RTP_MODE} i2c={} misc={} rtp_bytes={} rtp_sha256={RT6010_STOCK_RTP_SHA256} rtp_ioctl=0x{RT6010_RTP_IOCTL:x} gain={RT6010_STOCK_RTP_GAIN} gain_basis=stock-aac-trace stop_after_ms={RT6010_STOP_AFTER_MS} stop_ioctl=0x{RT6010_STOP_IOCTL:x}",
            i2c_node.display(),
            misc_path.display(),
            RT6010_STOCK_RTP.len(),
        ));
        rt6010_ioctl(
            misc_device,
            RT6010_SETTING_GAIN_IOCTL,
            RT6010_STOCK_RTP_GAIN.into(),
            "set stock-observed RTP gain",
        )?;
        fs::write(gain_path, format!("{RT6010_STOCK_RTP_GAIN}\n"))
            .map_err(|error| format!("cannot mirror stock-observed RTP gain: {error}"))?;
        let gain = read_stage0_sysfs_u32(gain_path, "RT6010 gain readback")?;
        if gain != RT6010_STOCK_RTP_GAIN {
            return Err(format!(
                "RT6010 gain readback is {gain}, expected stock-observed RTP gain {RT6010_STOCK_RTP_GAIN}"
            ));
        }
        let mut stop_guard = Rt6010StopGuard::new(misc_device);
        stop_guard.mark_started();
        let mut rtp_packet = [0_u8; 1024];
        rtp_packet[..4].copy_from_slice(&(RT6010_STOCK_RTP.len() as i32).to_le_bytes());
        rtp_packet[4..4 + RT6010_STOCK_RTP.len()].copy_from_slice(&RT6010_STOCK_RTP);
        rt6010_ioctl(
            misc_device,
            RT6010_RTP_IOCTL,
            rtp_packet.as_ptr() as std::os::raw::c_ulong,
            "start captured stock RTP one-shot",
        )?;
        let play_started = read_stage0_sysfs_u32(play_path, "RT6010 active play state")?;
        *start_readback = Some(play_started);
        if play_started == 0 {
            return Err("RT6010 did not report active playback after GO".into());
        }
        emit_stage0_marker(&format!(
            "haptic=playback-started mode={RT6010_STOCK_RTP_MODE} i2c={} misc={} rtp_bytes={} rtp_sha256={RT6010_STOCK_RTP_SHA256} gain={gain} play_readback={play_started}",
            i2c_node.display(),
            misc_path.display(),
            RT6010_STOCK_RTP.len(),
        ));
        thread::sleep(Duration::from_millis(RT6010_STOP_AFTER_MS));
        stop_guard.stop()?;

        let mut play = read_stage0_sysfs_u32(play_path, "RT6010 stopped play state")?;
        for _ in 0..5 {
            if play == 0 {
                break;
            }
            thread::sleep(Duration::from_millis(2));
            play = read_stage0_sysfs_u32(play_path, "RT6010 stopped play state")?;
        }
        if play != 0 {
            return Err(format!(
                "RT6010 STOP readback remained active with play state {play}"
            ));
        }
        *stop_readback = Some(play);
        *pulse_count = pulse_count
            .checked_add(1)
            .ok_or_else(|| "RT6010 pulse count overflowed".to_owned())?;
        emit_stage0_marker(&format!(
            "haptic=pulse-complete mode={RT6010_STOCK_RTP_MODE} i2c={} misc={} pulse_index={} rtp_bytes={} rtp_sha256={RT6010_STOCK_RTP_SHA256} rtp_ioctl=0x{RT6010_RTP_IOCTL:x} gain={gain} gain_basis=stock-aac-trace stop_after_ms={RT6010_STOP_AFTER_MS} stop_ioctl=0x{RT6010_STOP_IOCTL:x} play_start_readback={play_started} play_stop_readback={play}",
            i2c_node.display(),
            misc_path.display(),
            *pulse_count,
            RT6010_STOCK_RTP.len(),
        ));
        Ok(())
    }

    fn report(&self) -> Value {
        match self {
            Self::Disabled => json!({"mode": "off", "status": "disabled"}),
            Self::Unavailable { mode, reason } => json!({
                "mode": mode,
                "reason": reason,
                "status": "unavailable"
            }),
            Self::QpnpArmed {
                led_name,
                brightness_path,
                pulse_count,
            } => json!({
                "brightness": (*pulse_count != 0).then_some(1),
                "brightness_path": brightness_path,
                "led_name": led_name,
                "mode": QPNP_VIBRATOR_LDO_MODE,
                "pulse_count": pulse_count,
                "pulse_ms": QPNP_VIBRATOR_PULSE_MS,
                "status": if *pulse_count == 0 { "armed-no-pulse" } else { "pulse-complete" },
                "stop_readback": (*pulse_count != 0).then_some(0)
            }),
            Self::Rt6010Armed {
                i2c_node,
                misc_path,
                pulse_count,
                start_readback,
                stop_readback,
                ..
            } => json!({
                "config_bytes": RT6010_CONFIG_BYTES,
                "config_sha256": RT6010_CONFIG_SHA256,
                "gain": RT6010_STOCK_RTP_GAIN,
                "gain_basis": "stock-aac-trace",
                "i2c_node": i2c_node,
                "misc_device": misc_path,
                "mode": RT6010_STOCK_RTP_MODE,
                "pulse_count": pulse_count,
                "rtp_bytes": RT6010_STOCK_RTP.len(),
                "rtp_ioctl": format!("0x{RT6010_RTP_IOCTL:x}"),
                "rtp_sha256": RT6010_STOCK_RTP_SHA256,
                "start_readback": start_readback,
                "status": if *pulse_count == 0 { "armed-no-pulse" } else { "playback-confirmed-stopped" },
                "stop_after_ms": RT6010_STOP_AFTER_MS,
                "stop_ioctl": format!("0x{RT6010_STOP_IOCTL:x}"),
                "stop_readback": stop_readback,
            }),
        }
    }
}

// @ref LLP 0157#3-glyph — whole-bank light/off is the entire rung-3 surface.
// Arming records the exact AW20144-owned LED-class node set the driver exposes
// and proves it is dark without writing. Only an authenticated Exact tap may
// enter pulse().
#[cfg(target_os = "linux")]
#[derive(Debug)]
struct Stage0GlyphNode {
    led_name: String,
    brightness_path: PathBuf,
    i2c_device: String,
    driver_dir: String,
    max_brightness: u32,
}

#[cfg(target_os = "linux")]
#[derive(Debug)]
enum Stage0Glyph {
    Disabled,
    Aw20144Armed {
        nodes: Vec<Stage0GlyphNode>,
        pulse_count: u32,
        on_readback: Option<Vec<u32>>,
        off_readback: Option<Vec<u32>>,
    },
}

#[cfg(target_os = "linux")]
impl Stage0Glyph {
    fn prepare(stage0_noncredit: bool) -> Result<Self> {
        let Some(mode) = env::var_os(GLYPH_MODE_ENV) else {
            return Ok(Self::Disabled);
        };
        if !stage0_noncredit {
            return Err(format!(
                "{GLYPH_MODE_ENV} is restricted to stage0 noncredit runs"
            ));
        }
        let mode = mode
            .to_str()
            .ok_or_else(|| format!("{GLYPH_MODE_ENV} is not UTF-8"))?;
        if mode != AW20144_GLYPH_MODE {
            return Err(format!(
                "{GLYPH_MODE_ENV} must be {AW20144_GLYPH_MODE}, got {mode:?}"
            ));
        }

        match Self::prepare_aw20144() {
            Ok(glyph) => Ok(glyph),
            Err(reason) => {
                emit_stage0_marker(&format!(
                    "glyph=unavailable mode={AW20144_GLYPH_MODE} reason={}",
                    compact_marker_text(&reason),
                ));
                Err(format!("AW20144 Glyph unavailable: {reason}"))
            }
        }
    }

    fn prepare_aw20144() -> Result<Self> {
        Self::emit_i2c_inventory()?;

        let leds_root = Path::new("/sys/class/leds");
        let entries = fs::read_dir(leds_root)
            .map_err(|error| format!("cannot enumerate {}: {error}", leds_root.display()))?;
        let mut nodes = Vec::new();
        let mut device_paths = BTreeSet::new();

        for entry in entries {
            let entry = entry.map_err(|error| format!("cannot enumerate LED class: {error}"))?;
            let led_root = entry.path();
            let module_path = match fs::canonicalize(led_root.join("device/driver/module")) {
                Ok(path) => path,
                Err(_) => continue,
            };
            if module_path.file_name().and_then(|name| name.to_str()) != Some(AW20144_DRIVER_MODULE)
            {
                continue;
            }

            let led_name = entry
                .file_name()
                .into_string()
                .map_err(|_| "AW20144 LED class name is not UTF-8".to_owned())?;
            let device_path = fs::canonicalize(led_root.join("device")).map_err(|error| {
                format!("cannot resolve AW20144 LED device for {led_name}: {error}")
            })?;
            if !device_paths.insert(device_path.clone()) {
                return Err(format!(
                    "AW20144 LED {led_name} repeats canonical device path {}",
                    device_path.display()
                ));
            }
            let i2c_device = device_path
                .file_name()
                .and_then(|name| name.to_str())
                .ok_or_else(|| format!("AW20144 device for {led_name} has no UTF-8 identity"))?
                .to_owned();
            let driver_path =
                fs::canonicalize(led_root.join("device/driver")).map_err(|error| {
                    format!("cannot resolve AW20144 driver for {led_name}: {error}")
                })?;
            let driver_dir = driver_path
                .file_name()
                .and_then(|name| name.to_str())
                .ok_or_else(|| format!("AW20144 driver for {led_name} has no UTF-8 identity"))?
                .to_owned();

            let brightness_path = led_root.join("brightness");
            if !brightness_path.is_file() {
                return Err(format!(
                    "AW20144 LED {led_name} has no brightness attribute"
                ));
            }
            let max_brightness =
                read_stage0_sysfs_u32(&led_root.join("max_brightness"), "AW20144 max_brightness")?;
            if max_brightness < AW20144_GLYPH_LEVEL {
                return Err(format!(
                    "AW20144 LED {led_name} max_brightness {max_brightness} is below {AW20144_GLYPH_LEVEL}"
                ));
            }
            let brightness = read_stage0_sysfs_u32(&brightness_path, "AW20144 brightness")?;
            if brightness != 0 {
                return Err(format!(
                    "AW20144 LED {led_name} must be off before arming, got brightness {brightness}"
                ));
            }
            nodes.push(Stage0GlyphNode {
                led_name,
                brightness_path,
                i2c_device,
                driver_dir,
                max_brightness,
            });
        }

        if nodes.is_empty() {
            return Err(format!(
                "expected at least one AW20144 LED-class node, found {}",
                nodes.len()
            ));
        }
        nodes.sort_by(|left, right| {
            left.i2c_device
                .cmp(&right.i2c_device)
                .then_with(|| left.led_name.cmp(&right.led_name))
        });
        for node in &nodes {
            emit_stage0_marker(&format!(
                "glyph=led-node node={} i2c={} driver_dir={}",
                compact_marker_text(&node.led_name),
                compact_marker_text(&node.i2c_device),
                compact_marker_text(&node.driver_dir),
            ));
        }

        let node_names = Self::node_names(&nodes);
        let i2c_devices = Self::i2c_devices(&nodes);
        let max_brightness = nodes
            .iter()
            .map(|node| node.max_brightness.to_string())
            .collect::<Vec<_>>()
            .join(",");
        emit_stage0_marker(&format!(
            "glyph=armed mode={AW20144_GLYPH_MODE} node_count={} nodes={node_names} i2c={i2c_devices} max_brightness={max_brightness} level={AW20144_GLYPH_LEVEL} hold_ms={AW20144_GLYPH_HOLD_MS}",
            nodes.len(),
        ));
        Ok(Self::Aw20144Armed {
            nodes,
            pulse_count: 0,
            on_readback: None,
            off_readback: None,
        })
    }

    fn pulse_after_commit(&mut self) -> Result<()> {
        let Self::Aw20144Armed {
            nodes,
            pulse_count,
            on_readback,
            off_readback,
        } = self
        else {
            return Ok(());
        };

        let node_names = Self::node_names(nodes);
        let i2c_devices = Self::i2c_devices(nodes);
        emit_stage0_marker(&format!(
            "glyph=pulse-begin mode={AW20144_GLYPH_MODE} nodes={node_names} i2c={i2c_devices} level={AW20144_GLYPH_LEVEL} hold_ms={AW20144_GLYPH_HOLD_MS}",
        ));

        let pulse_result = (|| -> Result<(Vec<u32>, Vec<u32>)> {
            for node in nodes.iter() {
                fs::write(&node.brightness_path, format!("{AW20144_GLYPH_LEVEL}\n")).map_err(
                    |error| format!("cannot light AW20144 LED {}: {error}", node.led_name),
                )?;
            }
            let on = nodes
                .iter()
                .map(|node| read_stage0_sysfs_u32(&node.brightness_path, "AW20144 on readback"))
                .collect::<Result<Vec<_>>>()?;
            if on.iter().any(|value| *value != AW20144_GLYPH_LEVEL) {
                let values = Self::readbacks(&on);
                let expected = vec![AW20144_GLYPH_LEVEL.to_string(); nodes.len()].join(",");
                return Err(format!(
                    "AW20144 on readback is {values}, expected {expected}"
                ));
            }
            thread::sleep(Duration::from_millis(AW20144_GLYPH_HOLD_MS));
            for node in nodes.iter() {
                fs::write(&node.brightness_path, b"0\n").map_err(|error| {
                    format!("cannot turn off AW20144 LED {}: {error}", node.led_name)
                })?;
            }
            let off = nodes
                .iter()
                .map(|node| read_stage0_sysfs_u32(&node.brightness_path, "AW20144 off readback"))
                .collect::<Result<Vec<_>>>()?;
            if off.iter().any(|value| *value != 0) {
                let values = Self::readbacks(&off);
                let expected = vec!["0"; nodes.len()].join(",");
                return Err(format!(
                    "AW20144 off readback is {values}, expected {expected}"
                ));
            }
            Ok((on, off))
        })();

        let (on, off) = match pulse_result {
            Ok(readbacks) => readbacks,
            Err(error) => {
                let cleanup_error = Self::force_off(nodes);
                let reason = match cleanup_error {
                    Some(cleanup) => format!("{error}; cleanup failed: {cleanup}"),
                    None => error,
                };
                emit_stage0_marker(&format!(
                    "glyph=pulse-failed mode={AW20144_GLYPH_MODE} reason={}",
                    compact_marker_text(&reason),
                ));
                return Err(reason);
            }
        };

        *on_readback = Some(on.clone());
        *off_readback = Some(off.clone());
        *pulse_count = pulse_count
            .checked_add(1)
            .ok_or_else(|| "AW20144 Glyph pulse count overflowed".to_owned())?;
        let on_values = Self::readbacks(&on);
        let off_values = Self::readbacks(&off);
        emit_stage0_marker(&format!(
            "glyph=pulse-complete mode={AW20144_GLYPH_MODE} nodes={node_names} i2c={i2c_devices} pulse_index={} level={AW20144_GLYPH_LEVEL} hold_ms={AW20144_GLYPH_HOLD_MS} on_readback={on_values} off_readback={off_values}",
            *pulse_count,
        ));
        Ok(())
    }

    fn emit_i2c_inventory() -> Result<()> {
        let devices_root = Path::new("/sys/bus/i2c/devices");
        let entries = fs::read_dir(devices_root)
            .map_err(|error| format!("cannot enumerate {}: {error}", devices_root.display()))?;
        let mut devices = Vec::new();
        for entry in entries {
            if devices.len() == AW20144_I2C_INVENTORY_MAX_DEVICES {
                return Err(format!(
                    "I2C inventory exceeds {AW20144_I2C_INVENTORY_MAX_DEVICES} devices"
                ));
            }
            devices.push(entry.map_err(|error| format!("cannot enumerate I2C devices: {error}"))?);
        }
        devices.sort_by_key(|entry| entry.file_name());

        for entry in devices {
            let id = entry
                .file_name()
                .into_string()
                .map_err(|_| "I2C device identity is not UTF-8".to_owned())?;
            let path = entry.path();
            let name = match read_stage0_sysfs_text(&path.join("name"), AW20144_I2C_NAME_MAX_BYTES)
            {
                Ok(name) => name.trim().to_owned(),
                Err(error) if error.kind() == io::ErrorKind::NotFound => String::new(),
                Err(error) => {
                    return Err(format!("cannot read I2C device name for {id}: {error}"));
                }
            };
            let module_is_aw20144 = fs::canonicalize(path.join("driver/module"))
                .ok()
                .and_then(|module| module.file_name().map(|name| name.to_owned()))
                .and_then(|name| name.into_string().ok())
                .as_deref()
                == Some(AW20144_DRIVER_MODULE);
            if !name.contains("aw20144") && !module_is_aw20144 {
                continue;
            }
            if name.is_empty() {
                return Err(format!("matched AW20144 I2C device {id} has no name"));
            }
            let driver = fs::canonicalize(path.join("driver"))
                .ok()
                .and_then(|driver| driver.file_name().map(|name| name.to_owned()))
                .and_then(|name| name.into_string().ok())
                .unwrap_or_else(|| "none".to_owned());
            emit_stage0_marker(&format!(
                "glyph=i2c-device id={} name={} driver={}",
                compact_marker_text(&id),
                compact_marker_text(&name),
                compact_marker_text(&driver),
            ));
        }
        Ok(())
    }

    fn node_names(nodes: &[Stage0GlyphNode]) -> String {
        nodes
            .iter()
            .map(|node| compact_marker_text(&node.led_name))
            .collect::<Vec<_>>()
            .join(",")
    }

    fn i2c_devices(nodes: &[Stage0GlyphNode]) -> String {
        nodes
            .iter()
            .map(|node| compact_marker_text(&node.i2c_device))
            .collect::<Vec<_>>()
            .join(",")
    }

    fn readbacks(values: &[u32]) -> String {
        values
            .iter()
            .map(u32::to_string)
            .collect::<Vec<_>>()
            .join(",")
    }

    fn force_off(nodes: &[Stage0GlyphNode]) -> Option<String> {
        let mut failures = Vec::new();
        for node in nodes {
            if let Err(error) = fs::write(&node.brightness_path, b"0\n") {
                failures.push(format!("{}: {error}", node.led_name));
            }
        }
        (!failures.is_empty()).then(|| failures.join(", "))
    }

    fn report(&self) -> Value {
        match self {
            Self::Disabled => json!({"mode": "off", "status": "disabled"}),
            Self::Aw20144Armed {
                nodes,
                pulse_count,
                on_readback,
                off_readback,
            } => json!({
                "hold_ms": AW20144_GLYPH_HOLD_MS,
                "level": AW20144_GLYPH_LEVEL,
                "mode": AW20144_GLYPH_MODE,
                "nodes": nodes.iter().map(|node| json!({
                    "brightness_path": node.brightness_path,
                    "i2c_device": node.i2c_device,
                    "led_name": node.led_name,
                    "max_brightness": node.max_brightness,
                })).collect::<Vec<_>>(),
                "off_readback": off_readback,
                "on_readback": on_readback,
                "pulse_count": pulse_count,
                "status": if *pulse_count == 0 { "armed-no-pulse" } else { "pulse-complete" },
            }),
        }
    }
}

#[cfg(any(test, target_os = "linux"))]
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
struct MarkerInventoryBounds {
    entries: usize,
    max_entries: usize,
    max_depth: usize,
    truncated: bool,
    exhausted: bool,
}

#[cfg(any(test, target_os = "linux"))]
impl MarkerInventoryBounds {
    fn new(max_entries: usize, max_depth: usize) -> Self {
        Self {
            entries: 0,
            max_entries,
            max_depth,
            truncated: false,
            exhausted: false,
        }
    }

    fn admit_entry(&mut self, depth: usize) -> bool {
        if depth > self.max_depth || self.entries >= self.max_entries {
            self.truncated = true;
            if self.entries >= self.max_entries {
                self.exhausted = true;
            }
            return false;
        }
        self.entries += 1;
        true
    }

    #[cfg(target_os = "linux")]
    fn note_deeper_entry(&mut self) {
        self.truncated = true;
    }
}

#[cfg(any(test, target_os = "linux"))]
fn valid_s1b_marker_token(value: &str) -> bool {
    let bytes = value.as_bytes();
    if bytes.len() != 37 || !bytes.starts_with(b"NSILVER-S1B-") {
        return false;
    }
    bytes[12..20].iter().all(u8::is_ascii_digit)
        && bytes[20] == b'T'
        && bytes[21..27].iter().all(u8::is_ascii_digit)
        && bytes[27] == b'Z'
        && bytes[28] == b'-'
        && bytes[29..37]
            .iter()
            .all(|byte| byte.is_ascii_digit() || (b'a'..=b'f').contains(byte))
}

#[cfg(any(test, target_os = "linux"))]
fn marker_readback_matches(token: &str, readback: &[u8]) -> bool {
    readback.len() == token.len() + 1
        && readback.last() == Some(&b'\n')
        && &readback[..token.len()] == token.as_bytes()
}

#[cfg(target_os = "linux")]
fn marker_existing_content_matches(token: &str, contents: &[u8]) -> bool {
    contents == token.as_bytes() || marker_readback_matches(token, contents)
}

#[cfg(target_os = "linux")]
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
enum Stage0MarkerMode {
    Dry,
    Mark,
    Readmark,
}

#[cfg(target_os = "linux")]
impl Stage0MarkerMode {
    fn parse(value: &str) -> Result<Self> {
        match value {
            S1B_DRY_MODE => Ok(Self::Dry),
            S1B_MARK_MODE => Ok(Self::Mark),
            S1B_READMARK_MODE => Ok(Self::Readmark),
            _ => Err(format!(
                "{MARKER_MODE_ENV} must be {S1B_DRY_MODE}, {S1B_MARK_MODE}, or {S1B_READMARK_MODE}, got {value:?}"
            )),
        }
    }

    fn as_str(self) -> &'static str {
        match self {
            Self::Dry => S1B_DRY_MODE,
            Self::Mark => S1B_MARK_MODE,
            Self::Readmark => S1B_READMARK_MODE,
        }
    }

    // @ref LLP 0162#72-marker-protocol-per-llp-0107-evidence-discipline — dry
    // exercises the exact rw-capable mount path used by mark, with zero write.
    fn requires_rw(self) -> bool {
        matches!(self, Self::Mark | Self::Dry)
    }
}

// @ref LLP 0162#71-where-state-lands — S1b may write only d6/marker.txt;
// aconfig remains read-only inventory input.
// @ref LLP 0162#72-marker-protocol-per-llp-0107-evidence-discipline — the
// pre-UI token, reduced snapshot, tap gate, durability chain, and readback
// comparison form one fail-closed stage0 component.
#[cfg(target_os = "linux")]
#[derive(Debug)]
enum Stage0Marker {
    Disabled,
    Dry,
    Mark { token: String, written: bool },
    Readmark,
}

#[cfg(target_os = "linux")]
impl Stage0Marker {
    fn prepare(stage0_noncredit: bool) -> Result<Self> {
        let Some(raw_mode) = env::var_os(MARKER_MODE_ENV) else {
            return Ok(Self::Disabled);
        };
        let display_mode = compact_marker_text(&raw_mode.to_string_lossy());
        let prepared = (|| -> Result<Self> {
            if !stage0_noncredit {
                return Err(format!(
                    "{MARKER_MODE_ENV} is restricted to stage0 noncredit runs"
                ));
            }
            if selected_text_rasterizer()? != TextRasterizer::ExposureSans {
                return Err("S1b marker strips require the Exposure Sans rasterizer".into());
            }
            let mode_text = raw_mode
                .to_str()
                .ok_or_else(|| format!("{MARKER_MODE_ENV} is not UTF-8"))?;
            let mode = Stage0MarkerMode::parse(mode_text)?;
            Self::verify_metadata_mount(mode)?;
            Self::emit_budget()?;
            Self::emit_inventory()?;

            match mode {
                Stage0MarkerMode::Dry => Ok(Self::Dry),
                Stage0MarkerMode::Mark => {
                    let token = Self::read_token_handshake()?;
                    match read_stage0_marker_bytes() {
                        Ok(existing) if marker_existing_content_matches(&token, &existing) => {
                            return Err("received token matches the existing marker".into());
                        }
                        Ok(_) => {}
                        Err(error) if error.kind() == io::ErrorKind::NotFound => {}
                        Err(error) => {
                            return Err(format!("cannot read existing {MARKER_FILE}: {error}"));
                        }
                    }
                    emit_stage0_marker(&format!("marker=token-received token={token}"));
                    Ok(Self::Mark {
                        token,
                        written: false,
                    })
                }
                Stage0MarkerMode::Readmark => {
                    read_stage0_marker_bytes()
                        .map_err(|error| format!("cannot read required {MARKER_FILE}: {error}"))?;
                    Ok(Self::Readmark)
                }
            }
        })();

        match prepared {
            Ok(marker) => Ok(marker),
            Err(reason) => {
                emit_stage0_marker(&format!(
                    "marker=unavailable mode={display_mode} reason={}",
                    compact_marker_text(&reason),
                ));
                Err(format!("S1b marker unavailable: {reason}"))
            }
        }
    }

    fn verify_metadata_mount(mode: Stage0MarkerMode) -> Result<()> {
        let mounts = fs::read_to_string("/proc/mounts")
            .map_err(|error| format!("cannot read /proc/mounts: {error}"))?;
        let mut matches = Vec::new();
        for line in mounts.lines() {
            let fields = line.split_ascii_whitespace().collect::<Vec<_>>();
            if fields.len() < 4 {
                return Err("/proc/mounts contains a malformed line".into());
            }
            let target = decode_proc_mount_field(fields[1])?;
            if target == MARKER_METADATA_ROOT {
                matches.push((fields[2], fields[3]));
            }
        }
        if matches.len() != 1 {
            return Err(format!(
                "expected exactly one {MARKER_METADATA_ROOT} mount, found {}",
                matches.len()
            ));
        }
        let (filesystem, options) = matches[0];
        if filesystem != "f2fs" {
            return Err(format!(
                "{MARKER_METADATA_ROOT} filesystem is {filesystem}, expected f2fs"
            ));
        }
        let option_set = options.split(',').collect::<BTreeSet<_>>();
        let expected = if mode.requires_rw() { "rw" } else { "ro" };
        let opposite = if mode.requires_rw() { "ro" } else { "rw" };
        if !option_set.contains(expected) || option_set.contains(opposite) {
            return Err(format!(
                "mode {} requires {expected} metadata mount, got options {options}",
                mode.as_str()
            ));
        }
        Ok(())
    }

    // @ref LLP 0162#71-where-state-lands — the 25% budget bounds *Expose's own*
    // `/expose-metadata/d6/` footprint, not the whole partition. Stock Android's
    // pre-existing metadata (FBE handles, aconfig, apex data) legitimately fills
    // most of the 64 MiB partition and must not gate the write. A7 therefore
    // measures the d6 subtree we own and additionally requires a free-space
    // floor so a genuinely full partition still fails closed.
    fn emit_budget() -> Result<()> {
        let (total_bytes, used_bytes, free_bytes) =
            marker_statfs_budget(Path::new(MARKER_METADATA_ROOT))?;
        let d6_bytes = marker_dir_size(Path::new(MARKER_D6_DIR))?;
        emit_stage0_marker(&format!(
            "marker=budget total_bytes={total_bytes} used_bytes={used_bytes} free_bytes={free_bytes} d6_bytes={d6_bytes}"
        ));
        if total_bytes == 0 || d6_bytes > total_bytes / 4 {
            return Err(format!(
                "metadata budget A7 exceeded: d6_bytes={d6_bytes} total_bytes={total_bytes}"
            ));
        }
        if free_bytes < MARKER_MIN_FREE_BYTES {
            return Err(format!(
                "metadata partition has insufficient free space: free_bytes={free_bytes} floor={MARKER_MIN_FREE_BYTES}"
            ));
        }
        Ok(())
    }

    fn emit_inventory() -> Result<()> {
        let root = Path::new(MARKER_METADATA_ROOT);
        let mut bounds =
            MarkerInventoryBounds::new(MARKER_INVENTORY_MAX_ENTRIES, MARKER_INVENTORY_MAX_DEPTH);
        let mut files = Vec::new();
        marker_walk_inventory(root, 0, &mut bounds, &mut files)?;
        files.sort();

        // One policy line instead of per-file preserve/skip markers: the whole
        // snapshot is a hash-only manifest, so no base64 content is streamed.
        emit_stage0_marker(
            "marker=preserve-policy mode=hash-only reason=reduced-snapshot-manifest",
        );

        for path in &files {
            let metadata = fs::metadata(path).map_err(|error| {
                format!("cannot stat inventory file {}: {error}", path.display())
            })?;
            if !metadata.is_file() {
                return Err(format!(
                    "inventory file changed type while walking: {}",
                    path.display()
                ));
            }
            let path_text = marker_inventory_path(path)?;
            // Content preservation is globally off (MARKER_PRESERVE_CONTENT).
            // marker_path_may_preserve still classifies the path so the allowlist
            // stays the single source of truth if content preservation is ever
            // re-enabled for a fast link; today it can never stream content.
            let allow_preserve = MARKER_PRESERVE_CONTENT && marker_path_may_preserve(&path_text);
            let (sha256, preserved) =
                marker_hash_and_preserve(path, metadata.len(), allow_preserve)?;
            emit_stage0_marker(&format!(
                "marker=inventory path={path_text} size={} sha256={sha256}",
                metadata.len()
            ));
            // Preserved is always None while MARKER_PRESERVE_CONTENT is false;
            // this arm keeps the base64 path referenced for the re-enable case.
            if let Some(bytes) = preserved {
                let encoded = marker_base64(&bytes);
                if encoded.is_empty() {
                    emit_stage0_marker(&format!("marker=preserved path={path_text} idx=0 b64="));
                } else {
                    for (index, chunk) in encoded
                        .as_bytes()
                        .chunks(MARKER_PRESERVE_B64_CHUNK)
                        .enumerate()
                    {
                        let chunk = std::str::from_utf8(chunk)
                            .map_err(|_| "base64 encoder emitted non-UTF-8".to_owned())?;
                        emit_stage0_marker(&format!(
                            "marker=preserved path={path_text} idx={index} b64={chunk}"
                        ));
                    }
                }
            }
        }
        emit_stage0_marker(&format!(
            "marker=inventory-complete files={} truncated={}",
            files.len(),
            u8::from(bounds.truncated)
        ));
        Ok(())
    }

    fn read_token_handshake() -> Result<String> {
        let fd = env::var(STAGE0_ACM_FD_ENV)
            .map_err(|_| format!("{STAGE0_ACM_FD_ENV} is required for {S1B_MARK_MODE}"))?
            .parse::<i32>()
            .map_err(|_| format!("{STAGE0_ACM_FD_ENV} is not an integer"))?;
        if !(0..=1024).contains(&fd) {
            return Err(format!("{STAGE0_ACM_FD_ENV} is out of range"));
        }
        let deadline = Instant::now()
            .checked_add(Duration::from_secs(MARKER_TOKEN_WAIT_SECONDS))
            .ok_or_else(|| "marker token deadline overflowed".to_owned())?;
        loop {
            let line = read_stage0_acm_line(fd, deadline)?;
            let Some(marker_index) = line.rfind("TOKEN ") else {
                continue;
            };
            let candidate = &line[marker_index + "TOKEN ".len()..];
            let value: String = candidate
                .split(char::is_whitespace)
                .next()
                .unwrap_or_default()
                .chars()
                .take(37)
                .collect();
            if valid_s1b_marker_token(&value) {
                return Ok(value);
            }
        }
    }

    fn pulse_after_commit(&mut self) -> Result<Option<String>> {
        match self {
            Self::Disabled => Ok(None),
            Self::Dry => {
                let mut entries = 0usize;
                for entry in fs::read_dir(MARKER_METADATA_ROOT).map_err(|error| {
                    format!("cannot re-list {MARKER_METADATA_ROOT} for dry tap: {error}")
                })? {
                    entry.map_err(|error| {
                        format!("cannot read {MARKER_METADATA_ROOT} dry entry: {error}")
                    })?;
                    entries += 1;
                    if entries > MARKER_DRY_MAX_ENTRIES {
                        return Err(format!(
                            "dry top-level listing exceeds {MARKER_DRY_MAX_ENTRIES} entries"
                        ));
                    }
                }
                emit_stage0_marker(&format!("marker=dry-ok entries={entries}"));
                Ok(Some(format!("S1B DRY {entries}")))
            }
            Self::Mark { token, written } if !*written => {
                Self::write_marker(token)?;
                *written = true;
                Ok(Some(token.clone()))
            }
            Self::Mark { token, .. } => {
                let readback = read_stage0_marker_bytes()
                    .map_err(|error| format!("cannot re-read {MARKER_FILE}: {error}"))?;
                if !marker_readback_matches(token, &readback) {
                    return Err("subsequent marker re-read differs from held token".into());
                }
                emit_stage0_marker(&format!("marker=reread token={token}"));
                Ok(Some(token.clone()))
            }
            Self::Readmark => {
                let readback = read_stage0_marker_bytes()
                    .map_err(|error| format!("cannot read {MARKER_FILE}: {error}"))?;
                let token = sanitize_marker_text(&readback);
                emit_stage0_marker(&format!("marker=readmark token={token}"));
                Ok(Some(token))
            }
        }
    }

    fn write_marker(token: &str) -> Result<()> {
        let d6_dir = Path::new(MARKER_D6_DIR);
        match fs::symlink_metadata(d6_dir) {
            Ok(metadata) if metadata.file_type().is_dir() => {}
            Ok(_) => return Err(format!("{MARKER_D6_DIR} is not a real directory")),
            Err(error) if error.kind() == io::ErrorKind::NotFound => {
                let mut builder = fs::DirBuilder::new();
                builder.mode(0o755);
                builder
                    .create(d6_dir)
                    .map_err(|error| format!("cannot create {MARKER_D6_DIR}: {error}"))?;
                fs::set_permissions(d6_dir, fs::Permissions::from_mode(0o755))
                    .map_err(|error| format!("cannot set {MARKER_D6_DIR} mode 0755: {error}"))?;
            }
            Err(error) => return Err(format!("cannot stat {MARKER_D6_DIR}: {error}")),
        }

        let expected = format!("{token}\n").into_bytes();
        let mut tmp = fs::OpenOptions::new()
            .write(true)
            .create(true)
            .truncate(true)
            .mode(0o644)
            .custom_flags(MARKER_OPEN_NOFOLLOW)
            .open(MARKER_TMP_FILE)
            .map_err(|error| format!("cannot open {MARKER_TMP_FILE}: {error}"))?;
        tmp.write_all(&expected)
            .map_err(|error| format!("cannot write {MARKER_TMP_FILE}: {error}"))?;
        tmp.sync_all()
            .map_err(|error| format!("cannot fsync {MARKER_TMP_FILE}: {error}"))?;
        drop(tmp);
        fs::rename(MARKER_TMP_FILE, MARKER_FILE).map_err(|error| {
            format!("cannot rename {MARKER_TMP_FILE} to {MARKER_FILE}: {error}")
        })?;
        fs::File::open(d6_dir)
            .and_then(|directory| directory.sync_all())
            .map_err(|error| format!("cannot fsync {MARKER_D6_DIR}: {error}"))?;
        marker_sync();
        fs::write("/proc/sys/vm/drop_caches", b"3")
            .map_err(|error| format!("cannot drop page cache: {error}"))?;
        let readback = read_stage0_marker_bytes()
            .map_err(|error| format!("cannot read back {MARKER_FILE}: {error}"))?;
        if !marker_readback_matches(token, &readback) {
            emit_stage0_marker("marker=readback-mismatch");
            let cleanup = marker_a8_cleanup();
            emit_stage0_marker(&format!("marker=a8-cleanup result={cleanup}"));
            return Err("marker readback mismatch after drop_caches (A8)".into());
        }
        emit_stage0_marker(&format!(
            "marker=written token={token} fsync=file+dir sync=1 drop_caches=1 reread=match"
        ));
        Ok(())
    }
}

#[cfg(target_os = "linux")]
fn decode_proc_mount_field(value: &str) -> Result<String> {
    let bytes = value.as_bytes();
    let mut decoded = Vec::with_capacity(bytes.len());
    let mut index = 0usize;
    while index < bytes.len() {
        if bytes[index] == b'\\' && index + 3 < bytes.len() {
            let digits = &bytes[index + 1..index + 4];
            if digits.iter().all(|byte| (b'0'..=b'7').contains(byte)) {
                decoded.push((digits[0] - b'0') * 64 + (digits[1] - b'0') * 8 + digits[2] - b'0');
                index += 4;
                continue;
            }
        }
        decoded.push(bytes[index]);
        index += 1;
    }
    String::from_utf8(decoded).map_err(|_| "/proc/mounts field is not UTF-8".to_owned())
}

#[cfg(target_os = "linux")]
#[repr(C)]
struct MarkerLinuxStatfs {
    filesystem_type: std::os::raw::c_long,
    block_size: std::os::raw::c_long,
    blocks: std::os::raw::c_long,
    blocks_free: std::os::raw::c_long,
    blocks_available: std::os::raw::c_long,
    files: std::os::raw::c_long,
    files_free: std::os::raw::c_long,
    filesystem_id: [std::os::raw::c_int; 2],
    name_length: std::os::raw::c_long,
    fragment_size: std::os::raw::c_long,
    flags: std::os::raw::c_long,
    spare: [std::os::raw::c_long; 4],
}

/// Returns `(total_bytes, used_bytes, free_bytes)` for the filesystem at `path`.
#[cfg(target_os = "linux")]
fn marker_statfs_budget(path: &Path) -> Result<(u64, u64, u64)> {
    unsafe extern "C" {
        fn statfs(
            path: *const std::os::raw::c_char,
            output: *mut MarkerLinuxStatfs,
        ) -> std::os::raw::c_int;
    }

    let path_c = std::ffi::CString::new(path.as_os_str().as_bytes())
        .map_err(|_| format!("statfs path contains NUL: {}", path.display()))?;
    let mut output = std::mem::MaybeUninit::<MarkerLinuxStatfs>::uninit();
    // SAFETY: path_c is NUL-terminated and output points to writable storage
    // with the Linux 64-bit statfs ABI used by both stage0 targets.
    if unsafe { statfs(path_c.as_ptr(), output.as_mut_ptr()) } != 0 {
        return Err(format!(
            "statfs {} failed: {}",
            path.display(),
            io::Error::last_os_error()
        ));
    }
    // SAFETY: successful statfs initializes the complete output structure.
    let output = unsafe { output.assume_init() };
    if output.block_size <= 0
        || output.blocks < 0
        || output.blocks_free < 0
        || output.blocks_free > output.blocks
    {
        return Err("statfs returned invalid metadata block accounting".into());
    }
    let block_size = output.block_size as u64;
    let blocks = output.blocks as u64;
    let blocks_free = output.blocks_free as u64;
    let total = blocks
        .checked_mul(block_size)
        .ok_or_else(|| "statfs total byte count overflowed".to_owned())?;
    let used = blocks
        .checked_sub(blocks_free)
        .and_then(|value| value.checked_mul(block_size))
        .ok_or_else(|| "statfs used byte count overflowed".to_owned())?;
    let free = blocks_free
        .checked_mul(block_size)
        .ok_or_else(|| "statfs free byte count overflowed".to_owned())?;
    Ok((total, used, free))
}

// Sum the byte size of the files under `dir` (the Expose-owned d6 subtree),
// bounded by the same entry/depth caps as the inventory walk. A missing
// directory is zero bytes. Symlinks are not followed.
#[cfg(target_os = "linux")]
fn marker_dir_size(dir: &Path) -> Result<u64> {
    let mut bounds =
        MarkerInventoryBounds::new(MARKER_INVENTORY_MAX_ENTRIES, MARKER_INVENTORY_MAX_DEPTH);
    marker_dir_size_walk(dir, 0, &mut bounds)
}

#[cfg(target_os = "linux")]
fn marker_dir_size_walk(
    dir: &Path,
    depth: usize,
    bounds: &mut MarkerInventoryBounds,
) -> Result<u64> {
    let entries = match fs::read_dir(dir) {
        Ok(entries) => entries,
        Err(error) if error.kind() == io::ErrorKind::NotFound => return Ok(0),
        Err(error) => return Err(format!("cannot enumerate {}: {error}", dir.display())),
    };
    let mut total = 0u64;
    for entry in entries {
        let entry = entry.map_err(|error| format!("cannot read d6 entry: {error}"))?;
        if !bounds.admit_entry(depth) {
            return Err("d6 subtree exceeds the bounded entry/depth caps".into());
        }
        let metadata = entry
            .path()
            .symlink_metadata()
            .map_err(|error| format!("cannot stat d6 entry: {error}"))?;
        let file_type = metadata.file_type();
        if file_type.is_symlink() {
            continue;
        }
        if file_type.is_dir() {
            total = total.saturating_add(marker_dir_size_walk(&entry.path(), depth + 1, bounds)?);
        } else if file_type.is_file() {
            total = total.saturating_add(metadata.len());
        }
    }
    Ok(total)
}

#[cfg(target_os = "linux")]
fn marker_walk_inventory(
    directory: &Path,
    depth: usize,
    bounds: &mut MarkerInventoryBounds,
    files: &mut Vec<PathBuf>,
) -> Result<()> {
    let entries = fs::read_dir(directory)
        .map_err(|error| format!("cannot enumerate {}: {error}", directory.display()))?;
    for entry in entries {
        if bounds.exhausted {
            return Ok(());
        }
        let entry =
            entry.map_err(|error| format!("cannot enumerate {}: {error}", directory.display()))?;
        let entry_depth = depth + 1;
        if !bounds.admit_entry(entry_depth) {
            continue;
        }
        let path = entry.path();
        let metadata = fs::symlink_metadata(&path)
            .map_err(|error| format!("cannot stat {}: {error}", path.display()))?;
        if metadata.is_file() {
            files.push(path);
        } else if metadata.is_dir() {
            if entry_depth < bounds.max_depth {
                marker_walk_inventory(&path, entry_depth, bounds, files)?;
            } else {
                let mut deeper = fs::read_dir(&path)
                    .map_err(|error| format!("cannot inspect {}: {error}", path.display()))?;
                if let Some(entry) = deeper.next() {
                    entry.map_err(|error| {
                        format!(
                            "cannot inspect deeper entry under {}: {error}",
                            path.display()
                        )
                    })?;
                    bounds.note_deeper_entry();
                }
            }
        }
    }
    Ok(())
}

#[cfg(target_os = "linux")]
fn marker_inventory_path(path: &Path) -> Result<String> {
    let value = path
        .to_str()
        .ok_or_else(|| format!("inventory path is not UTF-8: {}", path.display()))?;
    if !value.starts_with("/expose-metadata/")
        || !value
            .bytes()
            .all(|byte| byte.is_ascii_graphic() && byte != b'=')
    {
        return Err(format!("inventory path is not marker-safe: {value:?}"));
    }
    Ok(value.to_owned())
}

// @ref LLP 0162#72-marker-protocol-per-llp-0107-evidence-discipline — the
// reduced snapshot base64-preserves file *content* only for the allowlisted
// evidence subtree it is actually about. Everything else is hashed streaming
// and never read into a returned buffer, so key material under paths like
// /expose-metadata/vold/metadata_encryption/key/ can never reach the log.
// See issues/20260808-s1b-inventory-preserves-fbe-key-material.md.
#[cfg(any(test, target_os = "linux"))]
fn marker_path_may_preserve(path_text: &str) -> bool {
    path_text.starts_with("/expose-metadata/aconfig/")
}

#[cfg(target_os = "linux")]
fn marker_hash_and_preserve(
    path: &Path,
    expected_size: u64,
    allow_preserve: bool,
) -> Result<(String, Option<Vec<u8>>)> {
    let mut file = fs::OpenOptions::new()
        .read(true)
        .custom_flags(MARKER_OPEN_NOFOLLOW)
        .open(path)
        .map_err(|error| format!("cannot open inventory file {}: {error}", path.display()))?;
    let opened = file
        .metadata()
        .map_err(|error| format!("cannot stat inventory file {}: {error}", path.display()))?;
    if !opened.is_file() || opened.len() != expected_size {
        return Err(format!(
            "inventory file {} changed while opening",
            path.display()
        ));
    }
    if allow_preserve && expected_size <= MARKER_PRESERVE_MAX_BYTES {
        let mut bytes = Vec::with_capacity(expected_size as usize);
        file.read_to_end(&mut bytes)
            .map_err(|error| format!("cannot read inventory file {}: {error}", path.display()))?;
        if bytes.len() as u64 != expected_size {
            return Err(format!(
                "inventory file {} changed size while hashing",
                path.display()
            ));
        }
        return Ok((hex_digest(Sha256::digest(&bytes)), Some(bytes)));
    }

    let mut hasher = Sha256::new();
    let mut read_bytes = 0u64;
    let mut buffer = [0u8; 8192];
    loop {
        let count = file
            .read(&mut buffer)
            .map_err(|error| format!("cannot hash inventory file {}: {error}", path.display()))?;
        if count == 0 {
            break;
        }
        hasher.update(&buffer[..count]);
        read_bytes = read_bytes
            .checked_add(count as u64)
            .ok_or_else(|| "inventory byte count overflowed".to_owned())?;
    }
    if read_bytes != expected_size {
        return Err(format!(
            "inventory file {} changed size while hashing",
            path.display()
        ));
    }
    Ok((hex_digest(hasher.finalize()), None))
}

#[cfg(target_os = "linux")]
fn marker_base64(bytes: &[u8]) -> String {
    const ALPHABET: &[u8; 64] = b"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
    let mut output = String::with_capacity(bytes.len().div_ceil(3) * 4);
    for chunk in bytes.chunks(3) {
        let first = chunk[0];
        let second = chunk.get(1).copied().unwrap_or(0);
        let third = chunk.get(2).copied().unwrap_or(0);
        output.push(ALPHABET[(first >> 2) as usize] as char);
        output.push(ALPHABET[(((first & 0x03) << 4) | (second >> 4)) as usize] as char);
        output.push(if chunk.len() >= 2 {
            ALPHABET[(((second & 0x0f) << 2) | (third >> 6)) as usize] as char
        } else {
            '='
        });
        output.push(if chunk.len() == 3 {
            ALPHABET[(third & 0x3f) as usize] as char
        } else {
            '='
        });
    }
    output
}

#[cfg(target_os = "linux")]
fn read_stage0_acm_line(fd: i32, deadline: Instant) -> Result<String> {
    #[repr(C)]
    struct PollFd {
        fd: std::os::raw::c_int,
        events: std::os::raw::c_short,
        revents: std::os::raw::c_short,
    }
    unsafe extern "C" {
        fn poll(
            fds: *mut PollFd,
            count: usize,
            timeout_ms: std::os::raw::c_int,
        ) -> std::os::raw::c_int;
        fn read(fd: std::os::raw::c_int, bytes: *mut std::ffi::c_void, count: usize) -> isize;
    }
    const POLLIN: i16 = 0x0001;
    const POLLERR: i16 = 0x0008;
    const POLLHUP: i16 = 0x0010;
    const POLLNVAL: i16 = 0x0020;

    let mut line = Vec::new();
    let mut overflow = false;
    loop {
        let remaining = deadline.saturating_duration_since(Instant::now());
        if remaining.is_zero() {
            return Err("marker token handshake timed out".into());
        }
        let timeout_ms = remaining.as_millis().clamp(1, i32::MAX as u128) as i32;
        let mut poll_fd = PollFd {
            fd,
            events: POLLIN,
            revents: 0,
        };
        // SAFETY: poll_fd is valid writable storage for one descriptor.
        let polled = unsafe { poll(&mut poll_fd, 1, timeout_ms) };
        if polled < 0 {
            let error = io::Error::last_os_error();
            if error.kind() == io::ErrorKind::Interrupted {
                continue;
            }
            return Err(format!("cannot poll marker ACM fd: {error}"));
        }
        if polled == 0 {
            return Err("marker token handshake timed out".into());
        }
        if poll_fd.revents & (POLLERR | POLLHUP | POLLNVAL) != 0 && poll_fd.revents & POLLIN == 0 {
            return Err(format!(
                "marker ACM fd poll failed revents=0x{:x}",
                poll_fd.revents
            ));
        }
        let mut byte = 0u8;
        // SAFETY: byte is valid writable storage for one byte and fd remains
        // owned by the payload parent.
        let count = unsafe { read(fd, (&mut byte as *mut u8).cast(), 1) };
        if count < 0 {
            let error = io::Error::last_os_error();
            if matches!(
                error.kind(),
                io::ErrorKind::Interrupted | io::ErrorKind::WouldBlock
            ) {
                continue;
            }
            return Err(format!("cannot read marker ACM fd: {error}"));
        }
        if count == 0 {
            return Err("marker ACM fd reached EOF before token".into());
        }
        if byte == b'\n' {
            if overflow {
                line.clear();
                overflow = false;
                continue;
            }
            break;
        }
        if !overflow {
            if line.len() == MARKER_TOKEN_LINE_MAX_BYTES {
                overflow = true;
            } else {
                line.push(byte);
            }
        }
    }
    if line.last() == Some(&b'\r') {
        line.pop();
    }
    String::from_utf8(line).map_err(|_| "marker token line is not UTF-8".to_owned())
}

#[cfg(target_os = "linux")]
fn read_stage0_file_bytes(path: &Path, max_bytes: usize) -> io::Result<Vec<u8>> {
    let mut bytes = Vec::new();
    let file = fs::OpenOptions::new()
        .read(true)
        .custom_flags(MARKER_OPEN_NOFOLLOW)
        .open(path)?;
    if !file.metadata()?.is_file() {
        return Err(io::Error::new(
            io::ErrorKind::InvalidData,
            format!("{} is not a real regular file", path.display()),
        ));
    }
    file.take(max_bytes as u64 + 1).read_to_end(&mut bytes)?;
    if bytes.len() > max_bytes {
        return Err(io::Error::new(
            io::ErrorKind::InvalidData,
            format!("{} exceeds {max_bytes} bytes", path.display()),
        ));
    }
    Ok(bytes)
}

#[cfg(target_os = "linux")]
fn read_stage0_marker_bytes() -> io::Result<Vec<u8>> {
    let path = Path::new(MARKER_FILE);
    read_stage0_file_bytes(path, MARKER_FILE_MAX_BYTES)
}

#[cfg(target_os = "linux")]
fn sanitize_marker_text(bytes: &[u8]) -> String {
    let mut end = bytes.len();
    if end > 0 && bytes[end - 1] == b'\n' {
        end -= 1;
        if end > 0 && bytes[end - 1] == b'\r' {
            end -= 1;
        }
    }
    bytes[..end]
        .iter()
        .take(64)
        .map(|byte| {
            if (b' '..=b'~').contains(byte) {
                *byte as char
            } else {
                '_'
            }
        })
        .collect()
}

#[cfg(target_os = "linux")]
fn marker_sync() {
    unsafe extern "C" {
        fn sync();
    }
    // SAFETY: sync has no arguments and flushes filesystem state globally.
    unsafe { sync() };
}

#[cfg(target_os = "linux")]
fn marker_a8_cleanup() -> &'static str {
    let mut failed = false;
    for path in [MARKER_FILE, MARKER_TMP_FILE] {
        if let Err(error) = fs::remove_file(path) {
            if error.kind() != io::ErrorKind::NotFound {
                failed = true;
            }
        }
    }
    if failed {
        "failed"
    } else {
        "ok"
    }
}

#[cfg(target_os = "linux")]
fn read_stage0_sysfs_u32(path: &Path, label: &str) -> Result<u32> {
    fs::read_to_string(path)
        .map_err(|error| format!("cannot read {label} from {}: {error}", path.display()))?
        .trim()
        .parse::<u32>()
        .map_err(|_| format!("{label} at {} is not an integer", path.display()))
}

#[cfg(target_os = "linux")]
fn read_stage0_sysfs_text(path: &Path, max_bytes: usize) -> io::Result<String> {
    let mut bytes = Vec::new();
    fs::File::open(path)?
        .take(max_bytes as u64 + 1)
        .read_to_end(&mut bytes)?;
    if bytes.len() > max_bytes {
        return Err(io::Error::new(
            io::ErrorKind::InvalidData,
            format!("{} exceeds {max_bytes} bytes", path.display()),
        ));
    }
    String::from_utf8(bytes).map_err(|error| io::Error::new(io::ErrorKind::InvalidData, error))
}

#[cfg(target_os = "linux")]
fn rt6010_ioctl(
    device: &fs::File,
    request: std::os::raw::c_ulong,
    argument: std::os::raw::c_ulong,
    operation: &str,
) -> Result<i32> {
    unsafe extern "C" {
        fn ioctl(
            fd: std::os::raw::c_int,
            request: std::os::raw::c_ulong,
            ...
        ) -> std::os::raw::c_int;
    }

    // SAFETY: the file is an owned descriptor for the exact, identity-checked
    // RT6010 misc node. The request values and either scalar or caller-owned,
    // live pointer arguments are the ABI implemented by exact-build
    // hapticdrv.ko.
    let result = unsafe { ioctl(device.as_raw_fd(), request, argument) };
    if result < 0 {
        return Err(format!(
            "RT6010 {operation} ioctl 0x{request:x} failed: {}",
            io::Error::last_os_error()
        ));
    }
    Ok(result)
}

#[cfg(target_os = "linux")]
fn rt6010_ioctl_get_i32(
    device: &fs::File,
    request: std::os::raw::c_ulong,
    operation: &str,
) -> Result<i32> {
    unsafe extern "C" {
        fn ioctl(
            fd: std::os::raw::c_int,
            request: std::os::raw::c_ulong,
            ...
        ) -> std::os::raw::c_int;
    }

    let mut value = 0i32;
    // SAFETY: exact-build hapticdrv.ko implements both identity queries as a
    // four-byte copy_to_user into the supplied pointer. `value` remains live
    // and uniquely borrowed for the duration of this synchronous ioctl.
    let result = unsafe { ioctl(device.as_raw_fd(), request, &mut value as *mut i32) };
    if result < 0 {
        return Err(format!(
            "RT6010 {operation} ioctl 0x{request:x} failed: {}",
            io::Error::last_os_error()
        ));
    }
    Ok(value)
}

#[cfg(target_os = "linux")]
struct Rt6010StopGuard<'a> {
    device: &'a fs::File,
    started: bool,
}

#[cfg(target_os = "linux")]
impl<'a> Rt6010StopGuard<'a> {
    fn new(device: &'a fs::File) -> Self {
        Self {
            device,
            started: false,
        }
    }

    fn mark_started(&mut self) {
        self.started = true;
    }

    fn stop(&mut self) -> Result<()> {
        rt6010_ioctl(self.device, RT6010_STOP_IOCTL, 0, "explicit stop")?;
        self.started = false;
        Ok(())
    }
}

#[cfg(target_os = "linux")]
impl Drop for Rt6010StopGuard<'_> {
    fn drop(&mut self) {
        if self.started {
            let _ = rt6010_ioctl(self.device, RT6010_STOP_IOCTL, 0, "drop-guard stop");
        }
    }
}

#[cfg(not(target_os = "linux"))]
#[derive(Debug)]
struct Stage0Haptic;

#[cfg(not(target_os = "linux"))]
impl Stage0Haptic {
    fn prepare(_stage0_noncredit: bool) -> Result<Self> {
        Ok(Self)
    }

    fn pulse_after_commit(&mut self) -> Result<()> {
        Ok(())
    }

    fn require_idle_for_suspend(&self) -> Result<&'static str> {
        Ok("unsupported-platform")
    }

    fn report(&self) -> Value {
        json!({"mode": "off", "status": "disabled"})
    }
}

#[cfg(not(target_os = "linux"))]
#[derive(Debug)]
struct Stage0Glyph;

#[cfg(not(target_os = "linux"))]
impl Stage0Glyph {
    fn prepare(_stage0_noncredit: bool) -> Result<Self> {
        Ok(Self)
    }

    fn pulse_after_commit(&mut self) -> Result<()> {
        Ok(())
    }

    fn report(&self) -> Value {
        json!({"mode": "off", "status": "disabled"})
    }
}

#[cfg(not(target_os = "linux"))]
#[derive(Debug)]
struct Stage0Marker;

#[cfg(not(target_os = "linux"))]
impl Stage0Marker {
    fn prepare(_stage0_noncredit: bool) -> Result<Self> {
        Ok(Self)
    }

    fn pulse_after_commit(&mut self) -> Result<Option<String>> {
        Ok(None)
    }
}

#[cfg(target_os = "linux")]
struct RealTouchStream {
    path: PathBuf,
    reader: EvdevReader<fs::File>,
    raw_x: RawAxisRange,
    raw_y: RawAxisRange,
    options: TransformOptions,
    pending_events: VecDeque<PointerEvent>,
    pointer_capture_active: bool,
}

#[cfg(target_os = "linux")]
impl RealTouchStream {
    fn open(path: PathBuf, drm: Option<&dyn DrmFrameProof>, source: &Frame) -> Result<Self> {
        let device = EvdevDevice::open(&path)
            .map_err(|error| format!("cannot open touch evdev {}: {error}", path.display()))?;
        let raw_x = device
            .query_axis_range(AbsoluteAxis::MultitouchX)
            .map_err(|error| {
                format!(
                    "cannot query ABS_MT_POSITION_X range from {}: {error}",
                    path.display()
                )
            })?;
        let raw_y = device
            .query_axis_range(AbsoluteAxis::MultitouchY)
            .map_err(|error| {
                format!(
                    "cannot query ABS_MT_POSITION_Y range from {}: {error}",
                    path.display()
                )
            })?;
        let options = TransformOptions {
            swap_axes: touch_transform_flag(TOUCH_SWAP_AXES_ENV)?,
            invert_x: touch_transform_flag(TOUCH_INVERT_X_ENV)?,
            invert_y: touch_transform_flag(TOUCH_INVERT_Y_ENV)?,
        };
        let viewport = drm.map(|proof| proof.touch_viewport(source)).transpose()?;
        let transform = TouchTransformConfig {
            raw_x,
            raw_y,
            logical_width: WIDTH as f32,
            logical_height: HEIGHT as f32,
            options,
            viewport,
        }
        .build()
        .map_err(|error| format!("invalid touch coordinate transform: {error}"))?;
        Ok(Self {
            path,
            reader: device.into_reader(EvdevDecoder::new(transform)),
            raw_x,
            raw_y,
            options,
            pending_events: VecDeque::new(),
            pointer_capture_active: false,
        })
    }

    fn read_down(&mut self, wait_limit: Duration) -> Result<Option<InputEvent>> {
        if let Some(pointer) = self.pending_events.pop_front() {
            emit_stage0_marker(&format!(
                "touch=down logical_x={:.3} logical_y={:.3} source=queued queued_remaining={}",
                pointer.x,
                pointer.y,
                self.pending_events.len(),
            ));
            return Ok(Some(InputEvent::Pointer(pointer)));
        }

        emit_stage0_marker(&format!(
            "touch=waiting evdev={} wait_seconds={} raw_x={}..{} raw_y={}..{} swap_axes={} invert_x={} invert_y={}",
            compact_marker_text(&self.path.display().to_string()),
            wait_limit.as_secs(),
            self.raw_x.min,
            self.raw_x.max,
            self.raw_y.min,
            self.raw_y.max,
            self.options.swap_axes,
            self.options.invert_x,
            self.options.invert_y,
        ));

        let started = Instant::now();
        let deadline = started
            .checked_add(wait_limit)
            .ok_or_else(|| "touch wait deadline overflowed".to_owned())?;
        let mut diagnostics = TouchWaitDiagnostics::default();
        loop {
            let batch = match self.reader.read_once_until(deadline, |event| {
                if diagnostics.observe_pointer_event(event, WIDTH as f32, HEIGHT as f32) {
                    self.pending_events.push_back(event);
                }
            }) {
                Ok(batch) => batch,
                Err(error) if error.kind() == io::ErrorKind::TimedOut => {
                    let marker = diagnostics.timeout_marker(started.elapsed());
                    emit_stage0_marker(&marker);
                    return Ok(None);
                }
                Err(error) => return Err(format!("touch evdev wait/read failed: {error}")),
            };
            match batch {
                ReadBatch::Data(summary) => {
                    diagnostics.observe_feed(summary);
                    if summary.resync_required {
                        self.pending_events.clear();
                        if !self.reader.stream().decoder().can_resynchronize() {
                            continue;
                        }
                        let active_contacts =
                            match self.reader.resynchronize_from_device_until(deadline) {
                                Ok(active_contacts) => active_contacts,
                                Err(error) if error.kind() == io::ErrorKind::TimedOut => {
                                    let marker = diagnostics.timeout_marker(started.elapsed());
                                    emit_stage0_marker(&marker);
                                    return Ok(None);
                                }
                                Err(error) => {
                                    return Err(format!(
                                        "touch evdev SYN_DROPPED resync failed: {error}"
                                    ));
                                }
                            };
                        diagnostics.observe_resynchronization(active_contacts);
                        emit_stage0_marker(&format!(
                            "touch=resynchronized active_contacts={active_contacts}",
                        ));
                        continue;
                    }
                    if summary.protocol_a_fallback {
                        emit_stage0_marker(
                            "touch=protocol-a-fallback primary_contact=first-reported",
                        );
                    }
                    if summary.malformed_events != 0 {
                        emit_stage0_marker(&format!(
                            "touch=malformed-events count={} total={} action=ignored",
                            summary.malformed_events, diagnostics.malformed_events,
                        ));
                    }
                }
                ReadBatch::EndOfFile { trailing_bytes } => {
                    return Err(if trailing_bytes == 0 {
                        "touch evdev reached EOF before a pointer-down frame".into()
                    } else {
                        format!(
                            "touch evdev reached EOF with {trailing_bytes} byte(s) of a partial input_event"
                        )
                    });
                }
            }
            if let Some(pointer) = self.pending_events.pop_front() {
                emit_stage0_marker(&format!(
                    "touch=down logical_x={:.3} logical_y={:.3} source=live queued_remaining={}",
                    pointer.x,
                    pointer.y,
                    self.pending_events.len(),
                ));
                return Ok(Some(InputEvent::Pointer(pointer)));
            }
        }
    }

    fn pop_queued_pointer(&mut self) -> Option<PointerEvent> {
        self.pending_events.pop_front()
    }

    fn read_pointer(&mut self, wait_limit: Duration) -> Result<Option<InputEvent>> {
        if let Some(pointer) = self.pending_events.pop_front() {
            emit_stage0_marker(&format!(
                "touch=event phase={} logical_x={:.3} logical_y={:.3} source=queued queued_remaining={}",
                pointer_phase_name(pointer.phase),
                pointer.x,
                pointer.y,
                self.pending_events.len(),
            ));
            return Ok(Some(InputEvent::Pointer(pointer)));
        }

        emit_stage0_marker(&format!(
            "touch=waiting evdev={} wait_seconds={} raw_x={}..{} raw_y={}..{} swap_axes={} invert_x={} invert_y={}",
            compact_marker_text(&self.path.display().to_string()),
            wait_limit.as_secs(),
            self.raw_x.min,
            self.raw_x.max,
            self.raw_y.min,
            self.raw_y.max,
            self.options.swap_axes,
            self.options.invert_x,
            self.options.invert_y,
        ));

        let started = Instant::now();
        let deadline = started
            .checked_add(wait_limit)
            .ok_or_else(|| "touch wait deadline overflowed".to_owned())?;
        let mut diagnostics = TouchWaitDiagnostics::default();
        loop {
            let batch = match self.reader.read_once_until(deadline, |event| {
                diagnostics.observe_pointer_event(event, WIDTH as f32, HEIGHT as f32);
                let in_viewport = event.x.is_finite()
                    && event.y.is_finite()
                    && event.x >= 0.0
                    && event.y >= 0.0
                    && event.x < WIDTH as f32
                    && event.y < HEIGHT as f32;
                if admit_viewport_pointer(event, in_viewport, &mut self.pointer_capture_active) {
                    self.pending_events.push_back(event);
                }
            }) {
                Ok(batch) => batch,
                Err(error) if error.kind() == io::ErrorKind::TimedOut => {
                    let marker = diagnostics.timeout_marker(started.elapsed());
                    emit_stage0_marker(&marker);
                    return Ok(None);
                }
                Err(error) => return Err(format!("touch evdev wait/read failed: {error}")),
            };
            match batch {
                ReadBatch::Data(summary) => {
                    diagnostics.observe_feed(summary);
                    if summary.resync_required {
                        self.pending_events.clear();
                        self.pointer_capture_active = false;
                        if !self.reader.stream().decoder().can_resynchronize() {
                            continue;
                        }
                        let active_contacts =
                            match self.reader.resynchronize_from_device_until(deadline) {
                                Ok(active_contacts) => active_contacts,
                                Err(error) if error.kind() == io::ErrorKind::TimedOut => {
                                    let marker = diagnostics.timeout_marker(started.elapsed());
                                    emit_stage0_marker(&marker);
                                    return Ok(None);
                                }
                                Err(error) => {
                                    return Err(format!(
                                        "touch evdev SYN_DROPPED resync failed: {error}"
                                    ));
                                }
                            };
                        diagnostics.observe_resynchronization(active_contacts);
                        emit_stage0_marker(&format!(
                            "touch=resynchronized active_contacts={active_contacts}",
                        ));
                        continue;
                    }
                    if summary.protocol_a_fallback {
                        emit_stage0_marker(
                            "touch=protocol-a-fallback primary_contact=first-reported",
                        );
                    }
                    if summary.malformed_events != 0 {
                        emit_stage0_marker(&format!(
                            "touch=malformed-events count={} total={} action=ignored",
                            summary.malformed_events, diagnostics.malformed_events,
                        ));
                    }
                }
                ReadBatch::EndOfFile { trailing_bytes } => {
                    return Err(if trailing_bytes == 0 {
                        "touch evdev reached EOF before a pointer-down frame".into()
                    } else {
                        format!(
                            "touch evdev reached EOF with {trailing_bytes} byte(s) of a partial input_event"
                        )
                    });
                }
            }
            if let Some(pointer) = self.pending_events.pop_front() {
                emit_stage0_marker(&format!(
                    "touch=event phase={} logical_x={:.3} logical_y={:.3} source=live queued_remaining={}",
                    pointer_phase_name(pointer.phase),
                    pointer.x,
                    pointer.y,
                    self.pending_events.len(),
                ));
                return Ok(Some(InputEvent::Pointer(pointer)));
            }
        }
    }
}

#[cfg(not(target_os = "linux"))]
fn read_real_touch_down(
    _path: PathBuf,
    _drm: Option<&dyn DrmFrameProof>,
    _source: &Frame,
    _wait_limit: Duration,
) -> Result<Option<InputEvent>> {
    Err("EXPOSE_TOUCH_EVDEV is available only on Linux".into())
}

// A contact that starts inside the logical surface owns its complete stream.
// Filtering each sample independently loses the release whenever a fast flick
// leaves a letterboxed viewport, which strands routing capture and erases the
// velocity boundary needed by fling physics.
//
// @ref LLP 0157#5-direct-manipulation-scroll — Down establishes pointer
// capture; later Move/Up events remain ordered barriers outside the surface.
fn admit_viewport_pointer(
    event: PointerEvent,
    in_viewport: bool,
    pointer_capture_active: &mut bool,
) -> bool {
    match event.phase {
        PointerPhase::Down => {
            *pointer_capture_active = in_viewport;
            in_viewport
        }
        PointerPhase::Moved => *pointer_capture_active,
        PointerPhase::Up => {
            let admitted = *pointer_capture_active;
            *pointer_capture_active = false;
            admitted
        }
    }
}

fn pointer_phase_name(phase: PointerPhase) -> &'static str {
    match phase {
        PointerPhase::Down => "down",
        PointerPhase::Moved => "moved",
        PointerPhase::Up => "up",
    }
}

fn stage0_done_rect() -> Rect {
    Rect::new(
        STAGE0_DONE_X as f32,
        STAGE0_DONE_Y as f32,
        STAGE0_DONE_WIDTH as f32,
        STAGE0_DONE_HEIGHT as f32,
    )
}

// A direct-scroll session cannot be completed before it has demonstrated the
// continuous interaction the rung exists to prove. In particular, some touch
// controllers can surface the previous contact's coordinates on the first Down
// after open; treating that sample as the host-owned DONE control would make a
// real drag impossible to observe.
// @ref LLP 0157#5-direct-manipulation-scroll — completion follows an
// authenticated move, never a pre-gesture coordinate sample.
fn direct_scroll_done_is_armed(accepted_scroll_moves: u64) -> bool {
    accepted_scroll_moves > 0
}

// This is an explicitly host-owned attended-run control, not an Exact node.
// It terminates the stage0 session and never manufactures a product action.
// @ref LLP 0157#1-tappable-counter-with-haptic-feedback — the genuine Exact
// Increment path remains receipt-gated while ordinary misses remain retryable.
fn stage0_frame_with_done(source: &Frame, enabled: bool) -> Frame {
    if !enabled {
        return source.clone();
    }
    let mut frame = source.clone();
    fill_frame_rect(
        &mut frame,
        STAGE0_DONE_X,
        STAGE0_DONE_Y,
        STAGE0_DONE_WIDTH,
        STAGE0_DONE_HEIGHT,
        [245, 158, 11, 255],
    );
    for inset in 0..2 {
        stroke_frame_rect(
            &mut frame,
            STAGE0_DONE_X + inset,
            STAGE0_DONE_Y + inset,
            STAGE0_DONE_WIDTH - inset * 2,
            STAGE0_DONE_HEIGHT - inset * 2,
            [255, 255, 255, 255],
        );
    }
    const DONE: [[u8; 7]; 4] = [
        [
            0b11110, 0b10001, 0b10001, 0b10001, 0b10001, 0b10001, 0b11110,
        ],
        [
            0b01110, 0b10001, 0b10001, 0b10001, 0b10001, 0b10001, 0b01110,
        ],
        [
            0b10001, 0b11001, 0b11001, 0b10101, 0b10011, 0b10011, 0b10001,
        ],
        [
            0b11111, 0b10000, 0b10000, 0b11110, 0b10000, 0b10000, 0b11111,
        ],
    ];
    const GLYPH_SCALE: u32 = 4;
    const GLYPH_ADVANCE: u32 = 6 * GLYPH_SCALE;
    let label_width = GLYPH_ADVANCE * DONE.len() as u32 - GLYPH_SCALE;
    let label_x = STAGE0_DONE_X + (STAGE0_DONE_WIDTH - label_width) / 2;
    let label_y = STAGE0_DONE_Y + (STAGE0_DONE_HEIGHT - 7 * GLYPH_SCALE) / 2;
    for (glyph_index, rows) in DONE.iter().enumerate() {
        for (row, bits) in rows.iter().enumerate() {
            for column in 0..5u32 {
                if bits & (1 << (4 - column)) == 0 {
                    continue;
                }
                fill_frame_rect(
                    &mut frame,
                    label_x + glyph_index as u32 * GLYPH_ADVANCE + column * GLYPH_SCALE,
                    label_y + row as u32 * GLYPH_SCALE,
                    GLYPH_SCALE,
                    GLYPH_SCALE,
                    [17, 24, 39, 255],
                );
            }
        }
    }
    frame
}

// The S1b status strip is composed by the host beside the existing DONE
// control. It is not inserted into Exact's scene or semantics and therefore
// cannot be mistaken for another Exact-produced handler.
// @ref LLP 0162#72-marker-protocol-per-llp-0107-evidence-discipline — the
// owner reads the ACM-bound token from the built-in panel in Exposure Sans.
fn stage0_overlay_marker_strip(
    source: &Frame,
    text: Option<&str>,
    text_rasterizer: TextRasterizer,
) -> Result<Frame> {
    let Some(text) = text else {
        return Ok(source.clone());
    };
    if text.chars().count() > 64
        || !text
            .chars()
            .all(|character| character.is_ascii() && !character.is_ascii_control())
    {
        return Err("stage0 marker strip text must be printable ASCII up to 64 characters".into());
    }

    let mut transaction = Transaction::new();
    transaction.ops = vec![
        Op::CreateSurface {
            surface: SurfaceId(1),
            rect: Rect::new(
                0.0,
                0.0,
                STAGE0_MARKER_STRIP_WIDTH as f32,
                STAGE0_MARKER_STRIP_HEIGHT as f32,
            ),
        },
        Op::CreateLayer {
            surface: SurfaceId(1),
            layer: LayerId(1),
            rect: Rect::new(
                0.0,
                0.0,
                STAGE0_MARKER_STRIP_WIDTH as f32,
                STAGE0_MARKER_STRIP_HEIGHT as f32,
            ),
            content: Content::RoundedRect {
                fill: Color::rgb(245, 158, 11),
                border: Some(Color::rgb(255, 255, 255)),
                border_width: 2.0,
                radius: 0.0,
            },
        },
        Op::CreateLayer {
            surface: SurfaceId(1),
            layer: LayerId(2),
            rect: Rect::new(6.0, 7.0, (STAGE0_MARKER_STRIP_WIDTH - 12) as f32, 18.0),
            content: Content::StyledGlyphBlocks {
                text: text.to_owned(),
                color: Color::rgb(17, 24, 39),
                font_size: 12.0,
                font_weight: 700,
            },
        },
    ];
    let mut scene = Scene::new();
    scene
        .apply(&transaction)
        .map_err(|error| format!("cannot compose stage0 marker strip: {error}"))?;
    let mut renderer = HeadlessBackend::with_text_rasterizer(text_rasterizer);
    let strip = renderer.render(
        &scene,
        STAGE0_MARKER_STRIP_WIDTH,
        STAGE0_MARKER_STRIP_HEIGHT,
    );
    let mut frame = source.clone();
    for row in 0..STAGE0_MARKER_STRIP_HEIGHT as usize {
        let source_start = row * STAGE0_MARKER_STRIP_WIDTH as usize * 4;
        let destination_start = ((STAGE0_MARKER_STRIP_Y as usize + row) * frame.width as usize
            + STAGE0_MARKER_STRIP_X as usize)
            * 4;
        let bytes = STAGE0_MARKER_STRIP_WIDTH as usize * 4;
        frame.pixels[destination_start..destination_start + bytes]
            .copy_from_slice(&strip.pixels[source_start..source_start + bytes]);
    }
    #[cfg(target_os = "linux")]
    emit_stage0_marker(&format!(
        "marker=strip-rendered text={} owner=host",
        compact_marker_text(text)
    ));
    Ok(frame)
}

fn fill_frame_rect(frame: &mut Frame, x: u32, y: u32, width: u32, height: u32, color: [u8; 4]) {
    let max_x = x.saturating_add(width).min(frame.width);
    let max_y = y.saturating_add(height).min(frame.height);
    for pixel_y in y.min(frame.height)..max_y {
        for pixel_x in x.min(frame.width)..max_x {
            let start = (pixel_y as usize * frame.width as usize + pixel_x as usize) * 4;
            frame.pixels[start..start + 4].copy_from_slice(&color);
        }
    }
}

fn stroke_frame_rect(frame: &mut Frame, x: u32, y: u32, width: u32, height: u32, color: [u8; 4]) {
    if width == 0 || height == 0 {
        return;
    }
    fill_frame_rect(frame, x, y, width, 1, color);
    fill_frame_rect(frame, x, y + height - 1, width, 1, color);
    fill_frame_rect(frame, x, y, 1, height, color);
    fill_frame_rect(frame, x + width - 1, y, 1, height, color);
}

#[cfg(not(target_env = "musl"))]
fn run_window_mode(nonce: &str) -> Result<()> {
    validate_nonce(nonce).and_then(|_| run_window(nonce))
}

#[cfg(target_env = "musl")]
fn run_window_mode(_nonce: &str) -> Result<()> {
    Err("window mode is excluded from the static musl integration build".into())
}

fn validate_nonce(nonce: &str) -> Result<()> {
    if nonce.len() == 64
        && nonce
            .bytes()
            .all(|byte| byte.is_ascii_digit() || (b'a'..=b'f').contains(&byte))
    {
        Ok(())
    } else {
        Err("run nonce must be exactly 64 lowercase hexadecimal characters".into())
    }
}

fn run_self_checks() -> Result<()> {
    // @ref LLP 0150#required-producer-parity-and-adversarial-fixtures — V5
    // disables Cargo test targets, so the selected integration binary carries
    // the ordered 27-plus-6 self-check corpus.
    const HANDLER_ID: u32 = 0x0147;
    let mut checks = Vec::with_capacity(33);

    require_counter_operations(
        &counter_ready_operation_fixture(HANDLER_ID),
        CounterFrame::Ready,
        HANDLER_ID,
    )
    .map_err(|error| format!("positive ready allowlist self-check failed: {error}"))?;
    checks.push("positive-ready-allowlist");
    require_counter_operations(
        &counter_interactive_operation_fixture(),
        CounterFrame::Interactive(1),
        HANDLER_ID,
    )
    .map_err(|error| format!("positive interactive allowlist self-check failed: {error}"))?;
    checks.push("positive-interactive-allowlist");
    require_protocol_header(30, 30, 30, 0)
        .map_err(|error| format!("positive protocol-header self-check failed: {error}"))?;
    checks.push("positive-protocol-header");
    require_self_check_rejection(
        "over-declared protocol header",
        require_protocol_header(31, 30, 30, 0),
    )?;
    checks.push("over-declared-protocol-header");
    require_self_check_rejection(
        "under-declared protocol header",
        require_protocol_header(29, 30, 30, 0),
    )?;
    checks.push("under-declared-protocol-header");

    let mut wrong_count = counter_ready_operation_fixture(HANDLER_ID);
    wrong_count.pop();
    require_self_check_rejection(
        "wrong operation count",
        require_counter_operations(&wrong_count, CounterFrame::Ready, HANDLER_ID),
    )?;
    checks.push("wrong-operation-count");

    let mut missing_repeated_root_create = counter_ready_operation_fixture(HANDLER_ID);
    missing_repeated_root_create.remove(22);
    require_self_check_rejection(
        "missing repeated root create",
        require_counter_operations(
            &missing_repeated_root_create,
            CounterFrame::Ready,
            HANDLER_ID,
        ),
    )?;
    checks.push("missing-repeated-root-create");

    let mut unexpected_31st_operation = counter_ready_operation_fixture(HANDLER_ID);
    unexpected_31st_operation.push(ParsedOp::CreateView {
        view_id: 0,
        node_type: NodeType::View,
    });
    require_self_check_rejection(
        "unexpected 31st operation",
        require_counter_operations(&unexpected_31st_operation, CounterFrame::Ready, HANDLER_ID),
    )?;
    checks.push("unexpected-31st-operation");

    let mut wrong_repeated_root_create_id = counter_ready_operation_fixture(HANDLER_ID);
    wrong_repeated_root_create_id[22] = ParsedOp::CreateView {
        view_id: 7,
        node_type: NodeType::View,
    };
    require_self_check_rejection(
        "wrong repeated root create id",
        require_counter_operations(
            &wrong_repeated_root_create_id,
            CounterFrame::Ready,
            HANDLER_ID,
        ),
    )?;
    checks.push("wrong-repeated-root-create-id");

    let mut wrong_repeated_root_create_type = counter_ready_operation_fixture(HANDLER_ID);
    wrong_repeated_root_create_type[22] = ParsedOp::CreateView {
        view_id: 0,
        node_type: NodeType::Text,
    };
    require_self_check_rejection(
        "wrong repeated root create type",
        require_counter_operations(
            &wrong_repeated_root_create_type,
            CounterFrame::Ready,
            HANDLER_ID,
        ),
    )?;
    checks.push("wrong-repeated-root-create-type");

    let mut repeated_root_create_relocated_before = counter_ready_operation_fixture(HANDLER_ID);
    repeated_root_create_relocated_before.swap(21, 22);
    require_self_check_rejection(
        "repeated root create relocated before",
        require_counter_operations(
            &repeated_root_create_relocated_before,
            CounterFrame::Ready,
            HANDLER_ID,
        ),
    )?;
    checks.push("repeated-root-create-relocated-before");

    let mut repeated_root_create_relocated_after = counter_ready_operation_fixture(HANDLER_ID);
    repeated_root_create_relocated_after.swap(22, 23);
    require_self_check_rejection(
        "repeated root create relocated after",
        require_counter_operations(
            &repeated_root_create_relocated_after,
            CounterFrame::Ready,
            HANDLER_ID,
        ),
    )?;
    checks.push("repeated-root-create-relocated-after");

    let mut dirty_parent_flush_order_mutation = counter_ready_operation_fixture(HANDLER_ID);
    dirty_parent_flush_order_mutation.swap(23, 24);
    require_self_check_rejection(
        "dirty parent flush order mutation",
        require_counter_operations(
            &dirty_parent_flush_order_mutation,
            CounterFrame::Ready,
            HANDLER_ID,
        ),
    )?;
    checks.push("dirty-parent-flush-order-mutation");

    let reconnect_snapshot = counter_reconnect_operation_fixture(HANDLER_ID);
    require_increment_property_order(
        &reconnect_snapshot,
        13,
        ["testId", "accessibilityLabel", "accessibilityRole"],
    )
    .map_err(|error| format!("reconnect property-order fixture drifted: {error}"))?;
    require_self_check_rejection(
        "reconnect snapshot as ready",
        require_counter_operations(&reconnect_snapshot, CounterFrame::Ready, HANDLER_ID),
    )?;
    checks.push("reconnect-snapshot-as-ready");

    // @ref LLP 0149#why-the-caller-viewport-is-exact — Exact's 393x852
    // selection reference viewport is not the 320x240 external M2 viewport.
    let mut reference_viewport_root_style_as_ready = counter_ready_operation_fixture(HANDLER_ID);
    let mut reference_root_style = counter_root_style_fixture();
    reference_root_style.width = Dimension::Points(393.0);
    reference_root_style.height = Dimension::Points(852.0);
    reference_viewport_root_style_as_ready[28] = ParsedOp::SetStyle {
        view_id: 0,
        styles: reference_root_style,
    };
    require_self_check_rejection(
        "reference-viewport-root-style-as-ready",
        require_counter_operations(
            &reference_viewport_root_style_as_ready,
            CounterFrame::Ready,
            HANDLER_ID,
        ),
    )?;
    checks.push("reference-viewport-root-style-as-ready");

    let mut reference_viewport_layout_as_ready = counter_ready_operation_fixture(HANDLER_ID);
    reference_viewport_layout_as_ready[29] = ParsedOp::ComputeLayout {
        view_id: 0,
        width: 393.0,
        height: 852.0,
    };
    require_self_check_rejection(
        "reference-viewport-layout-as-ready",
        require_counter_operations(
            &reference_viewport_layout_as_ready,
            CounterFrame::Ready,
            HANDLER_ID,
        ),
    )?;
    checks.push("reference-viewport-layout-as-ready");

    let mut wrong_order = counter_ready_operation_fixture(HANDLER_ID);
    wrong_order.swap(13, 14);
    require_increment_property_order(
        &wrong_order,
        12,
        ["testId", "accessibilityRole", "accessibilityLabel"],
    )
    .map_err(|error| format!("inherited replay-order mutation drifted: {error}"))?;
    require_self_check_rejection(
        "replay/order mutation",
        require_counter_operations(&wrong_order, CounterFrame::Ready, HANDLER_ID),
    )?;
    checks.push("replay-order-mutation");

    let mut unsupported_node = counter_ready_operation_fixture(HANDLER_ID);
    unsupported_node[1] = ParsedOp::CreateView {
        view_id: 1,
        node_type: NodeType::Text,
    };
    require_self_check_rejection(
        "unsupported node",
        require_counter_operations(&unsupported_node, CounterFrame::Ready, HANDLER_ID),
    )?;
    checks.push("unsupported-node");

    let mut unsupported_style = counter_ready_operation_fixture(HANDLER_ID);
    unsupported_style[2] = ParsedOp::SetStyle {
        view_id: 1,
        styles: counter_style_fixture(0x0000_0003_2004_43c2, 0x300),
    };
    require_self_check_rejection(
        "unsupported style",
        require_counter_operations(&unsupported_style, CounterFrame::Ready, HANDLER_ID),
    )?;
    checks.push("unsupported-style");

    let mut unsupported_prop = counter_ready_operation_fixture(HANDLER_ID);
    unsupported_prop[3] = ParsedOp::SetProp {
        view_id: 1,
        key: "testId".into(),
        value: PropValue::String("wrong-root".into()),
    };
    require_self_check_rejection(
        "unsupported property",
        require_counter_operations(&unsupported_prop, CounterFrame::Ready, HANDLER_ID),
    )?;
    checks.push("unsupported-property");

    let mut unsupported_event = counter_ready_operation_fixture(HANDLER_ID);
    unsupported_event[15] = ParsedOp::BindEvent {
        view_id: 4,
        event_type: EventType::Change,
        handler_id: HANDLER_ID,
    };
    require_self_check_rejection(
        "unsupported event",
        require_counter_operations(&unsupported_event, CounterFrame::Ready, HANDLER_ID),
    )?;
    checks.push("unsupported-event");

    let mut unsupported_handler = counter_ready_operation_fixture(HANDLER_ID);
    unsupported_handler[15] = ParsedOp::BindEvent {
        view_id: 4,
        event_type: EventType::Press,
        handler_id: HANDLER_ID + 1,
    };
    require_self_check_rejection(
        "unsupported handler",
        require_counter_operations(&unsupported_handler, CounterFrame::Ready, HANDLER_ID),
    )?;
    checks.push("unsupported-handler");

    let mut unsupported_layout = counter_interactive_operation_fixture();
    unsupported_layout[1] = ParsedOp::ComputeLayout {
        view_id: 0,
        width: WIDTH as f32 + 1.0,
        height: HEIGHT as f32,
    };
    require_self_check_rejection(
        "unsupported layout",
        require_counter_operations(
            &unsupported_layout,
            CounterFrame::Interactive(1),
            HANDLER_ID,
        ),
    )?;
    checks.push("unsupported-layout");

    let valid_nonce = "0".repeat(64);
    validate_nonce(&valid_nonce)
        .map_err(|error| format!("positive nonce validation self-check failed: {error}"))?;
    checks.push("positive-nonce");
    require_self_check_rejection("short nonce", validate_nonce(&"0".repeat(63)))?;
    checks.push("short-nonce");
    require_self_check_rejection("uppercase nonce", validate_nonce(&"A".repeat(64)))?;
    checks.push("uppercase-nonce");
    require_self_check_rejection("non-hex nonce", validate_nonce(&"g".repeat(64)))?;
    checks.push("non-hex-nonce");

    run_real_direct_scroll_ready_parity(&mut checks)?;
    run_real_direct_scroll_drag_parity(&mut checks)?;
    run_direct_scroll_fling_physics_check(&mut checks)?;
    run_real_text_input_parity(&mut checks)?;
    run_real_rust_producer_ready_parity(&mut checks)?;

    // @ref LLP 0150#required-producer-parity-and-adversarial-fixtures — the
    // inherited replay mutation plus these four frames close all five
    // non-authoritative permutations without changing any unrelated operation.
    let mut typescript_property_order_as_ready = counter_ready_operation_fixture(HANDLER_ID);
    typescript_property_order_as_ready[12..15].rotate_left(1);
    require_increment_property_order(
        &typescript_property_order_as_ready,
        12,
        ["accessibilityLabel", "accessibilityRole", "testId"],
    )?;
    require_self_check_rejection(
        "typescript property order as ready",
        require_counter_operations(
            &typescript_property_order_as_ready,
            CounterFrame::Ready,
            HANDLER_ID,
        ),
    )?;
    checks.push("typescript-property-order-as-ready");

    let mut property_order_label_testid_role_as_ready = counter_ready_operation_fixture(HANDLER_ID);
    property_order_label_testid_role_as_ready.swap(12, 13);
    require_increment_property_order(
        &property_order_label_testid_role_as_ready,
        12,
        ["accessibilityLabel", "testId", "accessibilityRole"],
    )?;
    require_self_check_rejection(
        "property order label testId role as ready",
        require_counter_operations(
            &property_order_label_testid_role_as_ready,
            CounterFrame::Ready,
            HANDLER_ID,
        ),
    )?;
    checks.push("property-order-label-testid-role-as-ready");

    let mut property_order_role_testid_label_as_ready = counter_ready_operation_fixture(HANDLER_ID);
    property_order_role_testid_label_as_ready[12..15].rotate_right(1);
    require_increment_property_order(
        &property_order_role_testid_label_as_ready,
        12,
        ["accessibilityRole", "testId", "accessibilityLabel"],
    )?;
    require_self_check_rejection(
        "property order role testId label as ready",
        require_counter_operations(
            &property_order_role_testid_label_as_ready,
            CounterFrame::Ready,
            HANDLER_ID,
        ),
    )?;
    checks.push("property-order-role-testid-label-as-ready");

    let mut property_order_role_label_testid_as_ready = counter_ready_operation_fixture(HANDLER_ID);
    property_order_role_label_testid_as_ready.swap(12, 14);
    require_increment_property_order(
        &property_order_role_label_testid_as_ready,
        12,
        ["accessibilityRole", "accessibilityLabel", "testId"],
    )?;
    require_self_check_rejection(
        "property order role label testId as ready",
        require_counter_operations(
            &property_order_role_label_testid_as_ready,
            CounterFrame::Ready,
            HANDLER_ID,
        ),
    )?;
    checks.push("property-order-role-label-testid-as-ready");

    let report = json!({
        "checks": checks,
        "complete_exec_set_observed": false,
        "complete_read_set_observed": false,
        "evidence_class": "DeveloperPixelProof",
        "format": "exact-developer-pixel-self-checks-v1",
        "human_readability_observed": false,
        "llp_0143_credited_admission": false,
        "pinned_real_producer_host_credit": false,
        "retroactive_credit_permitted": false,
        "status": "passed"
    });
    let line = canonical_json(&report)?;
    let mut stdout = io::stdout().lock();
    writeln!(stdout, "{line}")
        .map_err(|error| format!("self-check report write failed: {error}"))?;
    stdout
        .flush()
        .map_err(|error| format!("self-check report flush failed: {error}"))
}

fn require_self_check_rejection(label: &str, result: Result<()>) -> Result<()> {
    if result.is_err() {
        Ok(())
    } else {
        Err(format!("{label} self-check was unexpectedly admitted"))
    }
}

// @ref LLP 0150#required-producer-parity-and-adversarial-fixtures — compare
// the actual pinned Rust producer with the hand-authored slice and stale
// TypeScript order before accepting or shutting down the staged projection.
fn run_real_rust_producer_ready_parity(checks: &mut Vec<&'static str>) -> Result<()> {
    let descriptors = build_descriptor_set().map_err(|error| error.to_string())?;
    let worker_program = env::current_exe()
        .map_err(|error| format!("cannot identify integration binary: {error}"))?;
    let deadlines = ExternalRootDeadlines::new(
        Duration::from_secs(10),
        Duration::from_secs(10),
        Duration::from_secs(10),
    );
    let (mut exact, initial) = ExternalRootSession::start(ExternalRootSessionConfig {
        worker_program: &worker_program,
        descriptor_bundle: &descriptors.external,
        root: RootKind::RustNative,
        generation: SELF_CHECK_OWNER.generation.0,
        viewport: ExternalRootViewport::new(WIDTH as f32, HEIGHT as f32),
        deadlines,
    })
    .map_err(|error| format!("real Rust producer parity startup failed: {error}"))?;

    // Until every comparison passes, `?` deliberately enters this session's
    // targeted Drop/reap path. The canonical transient unit supplies the
    // external watchdog; this synchronous cleanup is not claimed bounded.
    let worker_pid = exact.worker_process_id();
    if worker_pid == std::process::id() {
        return Err("real Rust producer parity did not start a distinct worker".into());
    }
    let host_identity = process_identity(std::process::id())?;
    let worker_identity = process_identity(worker_pid)?;
    require_same_executable(&host_identity, &worker_identity)?;

    if initial.stage != ExternalProjectionStage::Ready
        || initial.fixture_id != RUST_FIXTURE_ID
        || initial.root_id != EXACT_COUNTER_ROOT_ID
        || initial.producer != "rust-native"
        || initial.generation != SELF_CHECK_OWNER.generation.0
        || !initial.diagnostics.is_empty()
    {
        return Err("real Rust producer parity projection identity drifted".into());
    }
    let issued_handler_id = initial
        .handler(EXACT_COUNTER_HANDLER_TEST_ID)
        .ok_or_else(|| "real Rust producer parity omitted its issued handler".to_owned())?
        .handler_id();
    if issued_handler_id == 0 {
        return Err("real Rust producer parity issued the reserved zero handler".into());
    }

    let frame = match initial.protocol_frames.as_slice() {
        [frame]
            if frame.kind == ExternalProtocolFrameKind::FullSnapshot
                && frame.generation == SELF_CHECK_OWNER.generation.0
                && frame.payload_schema == COUNTER_PROTOCOL_SCHEMA =>
        {
            frame
        }
        _ => {
            return Err(
                "real Rust producer parity did not emit one exact FullSnapshot frame".into(),
            )
        }
    };
    let decoded = HostInterpositionFrame::decode(&frame.payload)
        .map_err(|error| format!("real Rust producer parity decode failed: {error}"))?;
    let header_tuple = (
        decoded.declared_op_count(),
        decoded.decoded_op_count(),
        decoded.operations().len(),
        decoded.root_id(),
    );
    if header_tuple != (30, 30, 30, 0) {
        return Err(format!(
            "real Rust producer parity header tuple drifted: {header_tuple:?}"
        ));
    }
    require_protocol_header(
        decoded.declared_op_count(),
        decoded.decoded_op_count(),
        decoded.operations().len(),
        decoded.root_id(),
    )?;
    require_counter_operations(decoded.operations(), CounterFrame::Ready, issued_handler_id)
        .map_err(|error| format!("real Rust producer parity full-frame matcher failed: {error}"))?;

    let expected_ready = counter_ready_operation_fixture(issued_handler_id);
    let actual_slice = decoded
        .operations()
        .get(12..16)
        .ok_or_else(|| "real Rust producer parity omitted operations 12 through 15".to_owned())?;
    let expected_slice = &expected_ready[12..16];
    require_same_increment_operation_slice(actual_slice, expected_slice).map_err(|error| {
        format!("real Rust producer differs from the corrected Ready fixture: {error}")
    })?;

    // normalize_projection repeats strict decoding, the complete Ready
    // matcher, and application through a fresh Exact kernel.
    let candidate = normalize_projection(SELF_CHECK_OWNER, &[], &initial)?;
    if candidate.projection.ownership != SELF_CHECK_OWNER
        || candidate.projection.state != CounterState::Count0
    {
        return Err("real Rust producer parity normalized to the wrong owner or state".into());
    }
    checks.push("positive-real-rust-producer-ready-parity");

    let stale_typescript_slice = typescript_increment_operation_fixture(issued_handler_id);
    if increment_operation_slices_equal(actual_slice, &stale_typescript_slice) {
        return Err(
            "real Rust producer unexpectedly equals the stale TypeScript property order".into(),
        );
    }
    checks.push("typescript-fixture-rejected-by-real-producer-parity");

    exact
        .accept_projection(initial.acceptance_token())
        .map_err(|error| format!("real Rust producer parity acceptance failed: {error}"))?;
    let shutdown = exact
        .shutdown()
        .map_err(|error| format!("real Rust producer parity shutdown failed: {error}"))?;
    if shutdown.worker_process_id != worker_pid
        || shutdown.acknowledged_host_sequence < shutdown.shutdown_host_sequence
    {
        return Err("real Rust producer parity shutdown did not bind the exact worker".into());
    }
    Ok(())
}

fn run_real_direct_scroll_ready_parity(checks: &mut Vec<&'static str>) -> Result<()> {
    let descriptors = build_descriptor_set().map_err(|error| error.to_string())?;
    let worker_program = env::current_exe()
        .map_err(|error| format!("cannot identify integration binary: {error}"))?;
    let deadlines = ExternalRootDeadlines::new(
        Duration::from_secs(10),
        Duration::from_secs(10),
        Duration::from_secs(10),
    );
    let (mut exact, initial) = ExternalRootSession::start(ExternalRootSessionConfig {
        worker_program: &worker_program,
        descriptor_bundle: &descriptors.external,
        root: RootKind::RustNativeDirectScroll,
        generation: SELF_CHECK_OWNER.generation.0,
        viewport: ExternalRootViewport::new(WIDTH as f32, HEIGHT as f32),
        deadlines,
    })
    .map_err(|error| format!("real DirectScroll parity startup failed: {error}"))?;
    let worker_pid = exact.worker_process_id();
    let candidate = normalize_scroll_projection(SELF_CHECK_OWNER, &[], &initial)?;
    if candidate.projection.ownership != SELF_CHECK_OWNER
        || candidate.projection.stage != ProjectionStage::Ready
        || candidate.projection.padding_top != 16.0 + SCROLL_INITIAL_OFFSET
        || candidate.projection.items.len() != SCROLL_ITEM_COUNT
        || candidate.projection.region_rect.w <= 0.0
        || candidate.projection.region_rect.h <= 0.0
    {
        return Err("real DirectScroll Ready projection normalized incorrectly".into());
    }
    checks.push("positive-real-direct-scroll-ready-parity");
    exact
        .accept_projection(initial.acceptance_token())
        .map_err(|error| format!("real DirectScroll parity acceptance failed: {error}"))?;
    let shutdown = exact
        .shutdown()
        .map_err(|error| format!("real DirectScroll parity shutdown failed: {error}"))?;
    if shutdown.worker_process_id != worker_pid
        || shutdown.acknowledged_host_sequence < shutdown.shutdown_host_sequence
    {
        return Err("real DirectScroll parity shutdown did not bind the worker".into());
    }
    Ok(())
}

fn run_real_direct_scroll_drag_parity(checks: &mut Vec<&'static str>) -> Result<()> {
    // @ref LLP 0157#5-direct-manipulation-scroll — the offset function is
    // producer-owned; this check binds the REAL Exact producer to the
    // ScrollAdapter across a Down/Moved/Up drag at fractional 1/3-pixel
    // coordinates (the phone's 3x-scale domain) plus both clamp bounds.
    // The image-188 attended failure (f32/f64 arithmetic divergence one
    // Moved deep) reproduces here without a phone; any future divergence
    // between the producer's arithmetic and the adapter's mirror fails this
    // check before an image is built.
    let descriptors = build_descriptor_set().map_err(|error| error.to_string())?;
    let worker_program = env::current_exe()
        .map_err(|error| format!("cannot identify integration binary: {error}"))?;
    let deadlines = ExternalRootDeadlines::new(
        Duration::from_secs(10),
        Duration::from_secs(10),
        Duration::from_secs(10),
    );
    let (mut exact, initial) = ExternalRootSession::start(ExternalRootSessionConfig {
        worker_program: &worker_program,
        descriptor_bundle: &descriptors.external,
        root: RootKind::RustNativeDirectScroll,
        generation: SELF_CHECK_OWNER.generation.0,
        viewport: ExternalRootViewport::new(WIDTH as f32, HEIGHT as f32),
        deadlines,
    })
    .map_err(|error| format!("real DirectScroll drag parity startup failed: {error}"))?;
    let worker_pid = exact.worker_process_id();
    let mut adapter =
        ScrollAdapter::new(SELF_CHECK_OWNER, Viewport::new(WIDTH as f32, HEIGHT as f32))
            .map_err(|error| format!("drag parity adapter creation failed: {error}"))?;
    let initial_candidate = normalize_scroll_projection(SELF_CHECK_OWNER, &[], &initial)?;
    let initial_token = adapter
        .stage_initial(initial_candidate.projection, initial_candidate.frames)
        .map_err(|error| format!("drag parity initial stage failed: {error}"))?;
    adapter
        .publish(initial_token)
        .map_err(|error| format!("drag parity initial publish failed: {error}"))?;
    exact
        .accept_projection(initial.acceptance_token())
        .map_err(|error| format!("drag parity initial acceptance failed: {error}"))?;
    let mut current_external = initial;

    // The image-188 failing pair (280/3 then 277/3), then both clamp bounds.
    // Multi-move drag whose deltas are NOT all multiples of 3, so the offset
    // lands on fractional logical pixels — the case the phone hit. 371/3 down,
    // 350/3 (delta -7.0, integer offset -7), 328/3 (delta -22/3 = -7.333,
    // fractional offset -14.333 -> taffy pixel rounding), 313/3 (another
    // fractional step). The list range is [-1544, 0], so these land mid-range;
    // large positive deltas then clamp at SCROLL_MAX_OFFSET (list top) and a
    // second clamped move must still be accepted without protocol change;
    // large negative deltas clamp at SCROLL_MIN_OFFSET (list bottom). |y|
    // stays far below MAX_POINTER_COORDINATE. This reproduces the
    // invalid-protocol-history (offset) and invalid-geometry (rounding) bugs
    // off-phone plus both clamped-bound shapes; a coalesced backlog is the
    // same large-delta shape.
    let script: [(PointerPhase, f32); 10] = [
        (PointerPhase::Down, 371.0_f32 / 3.0),
        (PointerPhase::Moved, 350.0_f32 / 3.0),
        (PointerPhase::Moved, 328.0_f32 / 3.0),
        (PointerPhase::Moved, 313.0_f32 / 3.0),
        (PointerPhase::Moved, 1.0_f32 / 3.0),
        (PointerPhase::Moved, 40_000.0),
        (PointerPhase::Moved, 50_000.0),
        (PointerPhase::Moved, -60_000.0),
        (PointerPhase::Moved, -70_000.0),
        (PointerPhase::Up, -70_000.0),
    ];
    let mut mirror_offset = SCROLL_INITIAL_OFFSET;
    let mut mirror_last_y = 0.0_f64;
    for (phase, y) in script {
        let intent = adapter
            .begin_pointer_event(InputEvent::Pointer(PointerEvent { x: 40.0, y, phase }))
            .map_err(|error| format!("drag parity routing failed at {phase:?}: {error}"))?;
        let issued_handler = current_external
            .handler(EXACT_SCROLL_HANDLER_TEST_ID)
            .cloned()
            .ok_or_else(|| "drag parity projection omitted its drag handler".to_owned())?;
        if issued_handler.handler_id() != intent.handler().0 {
            return Err("drag parity handler differs from Exact-issued handler".into());
        }
        let exact_dispatch = exact
            .dispatch_action(ExternalRootAction::new_with_payload(
                EXACT_SCROLL_ROOT_ID,
                intent.ownership().generation.0,
                issued_handler,
                intent.correlation_id(),
                json!({
                    "phase": pointer_phase_name(intent.phase()),
                    "y": f64::from(intent.local_y()),
                }),
                Instant::now() + Duration::from_secs(10),
            ))
            .map_err(|error| format!("drag parity dispatch failed at {phase:?}: {error}"))?;
        let dispatch = NormalizedActionDispatch {
            root_id: exact_dispatch.root_id,
            generation: exact_dispatch.generation,
            test_id: exact_dispatch.test_id,
            handler_id: exact_dispatch.handler_id,
            handler_projection_ordinal: exact_dispatch.handler_projection_ordinal,
            correlation_id: exact_dispatch.correlation_id,
            host_sequence: exact_dispatch.host_sequence,
        };
        adapter
            .mark_dispatched(&intent, dispatch)
            .map_err(|error| {
                format!("drag parity dispatch binding failed at {phase:?}: {error}")
            })?;
        let update = exact
            .receive_projection()
            .map_err(|error| format!("drag parity update failed at {phase:?}: {error}"))?;
        let update_candidate =
            normalize_scroll_projection(SELF_CHECK_OWNER, adapter.replay_frames(), &update)?;
        let staged = adapter
            .stage_update(update_candidate.projection, update_candidate.frames)
            .map_err(|error| {
                format!("drag parity update stage failed at {phase:?} y={y}: {error}")
            })?;
        adapter
            .publish(staged.into_token())
            .map_err(|error| format!("drag parity publish failed at {phase:?}: {error}"))?;
        exact
            .accept_projection(update.acceptance_token())
            .map_err(|error| format!("drag parity acceptance failed at {phase:?}: {error}"))?;
        current_external = update;
        // Independent mirror of the producer arithmetic for the final assert.
        match phase {
            PointerPhase::Down => mirror_last_y = f64::from(y),
            PointerPhase::Moved => {
                mirror_offset = (mirror_offset + f64::from(y) - mirror_last_y)
                    .clamp(SCROLL_MIN_OFFSET, SCROLL_MAX_OFFSET);
                mirror_last_y = f64::from(y);
            }
            PointerPhase::Up => {}
        }
    }
    if adapter.visible_offset() != Some(mirror_offset) || adapter.is_dragging() {
        return Err(format!(
            "drag parity terminal state diverged: adapter={:?} mirror={mirror_offset}",
            adapter.visible_offset(),
        ));
    }
    checks.push("positive-real-direct-scroll-drag-parity");
    let shutdown = exact
        .shutdown()
        .map_err(|error| format!("drag parity shutdown failed: {error}"))?;
    if shutdown.worker_process_id != worker_pid
        || shutdown.acknowledged_host_sequence < shutdown.shutdown_host_sequence
    {
        return Err("drag parity shutdown did not bind the worker".into());
    }
    adapter
        .cancel_drag_after_external_shutdown()
        .err()
        .map_or(Ok(()), |error| {
            Err(format!("drag parity post-shutdown cancel failed: {error}"))
        })
}

fn run_real_text_input_parity(checks: &mut Vec<&'static str>) -> Result<()> {
    let descriptors = build_descriptor_set().map_err(|error| error.to_string())?;
    let worker_program = env::current_exe()
        .map_err(|error| format!("cannot identify integration binary: {error}"))?;
    let deadlines = ExternalRootDeadlines::new(
        Duration::from_secs(10),
        Duration::from_secs(10),
        Duration::from_secs(10),
    );
    let (mut exact, initial) = ExternalRootSession::start(ExternalRootSessionConfig {
        worker_program: &worker_program,
        descriptor_bundle: &descriptors.external,
        root: RootKind::RustNativeTextInput,
        generation: SELF_CHECK_OWNER.generation.0,
        viewport: ExternalRootViewport::new(WIDTH as f32, HEIGHT as f32),
        deadlines,
    })
    .map_err(|error| format!("real text-input parity startup failed: {error}"))?;
    let worker_pid = exact.worker_process_id();
    let mut adapter =
        TextInputAdapter::new(SELF_CHECK_OWNER, Viewport::new(WIDTH as f32, HEIGHT as f32))
            .map_err(|error| format!("text-input parity adapter creation failed: {error}"))?;
    let initial_candidate = normalize_text_input_projection(SELF_CHECK_OWNER, &[], &initial)?;
    if initial_candidate.exact_semantics.is_empty() {
        return Err("real text-input Ready semantics were empty".into());
    }
    let initial_token = adapter
        .stage_initial(initial_candidate.projection, initial_candidate.frames)
        .map_err(|error| format!("text-input parity initial stage failed: {error}"))?;
    adapter
        .publish(initial_token)
        .map_err(|error| format!("text-input parity initial publish failed: {error}"))?;
    exact
        .accept_projection(initial.acceptance_token())
        .map_err(|error| format!("text-input parity initial acceptance failed: {error}"))?;
    let mut current_external = initial;
    let script = [
        ((32.0, 60.0), TextInputEdit::Focus, ""),
        ((25.0, 164.0), TextInputEdit::Insert('a'), "a"),
        ((96.0, 164.0), TextInputEdit::Insert('d'), "ad"),
        ((25.0, 164.0), TextInputEdit::Insert('a'), "ada"),
        ((270.0, 204.0), TextInputEdit::Delete, "ad"),
        ((25.0, 164.0), TextInputEdit::Insert('a'), "ada"),
    ];
    for ((x, y), expected_edit, expected_value) in script {
        let down = adapter.begin_pointer_event(InputEvent::Pointer(PointerEvent {
            x,
            y,
            phase: PointerPhase::Down,
        }));
        if !matches!(down, Err(AdapterError::NoActionTarget)) {
            return Err("text-input parity Down unexpectedly produced an action".into());
        }
        let intent = adapter
            .begin_pointer_event(InputEvent::Pointer(PointerEvent {
                x,
                y,
                phase: PointerPhase::Up,
            }))
            .map_err(|error| format!("text-input parity routing failed: {error}"))?;
        if intent.edit() != expected_edit || intent.next_value() != expected_value {
            return Err(format!(
                "text-input parity intent drifted: {:?} value {:?}",
                intent.edit(),
                intent.next_value()
            ));
        }
        let handler_key = match intent.edit() {
            TextInputEdit::Focus => EXACT_TEXT_INPUT_FOCUS_HANDLER_KEY,
            TextInputEdit::Insert(_) | TextInputEdit::Delete => EXACT_TEXT_INPUT_CHANGE_HANDLER_KEY,
        };
        let issued_handler = current_external
            .handler(handler_key)
            .cloned()
            .ok_or_else(|| format!("text-input parity omitted {handler_key}"))?;
        if issued_handler.handler_id() != intent.handler().0 {
            return Err("text-input parity handler differs from Exact-issued handler".into());
        }
        let action = match intent.edit() {
            TextInputEdit::Focus => ExternalRootAction::new(
                EXACT_TEXT_INPUT_ROOT_ID,
                intent.ownership().generation.0,
                issued_handler,
                intent.correlation_id(),
                Instant::now() + Duration::from_secs(10),
            ),
            TextInputEdit::Insert(_) | TextInputEdit::Delete => {
                ExternalRootAction::new_with_payload(
                    EXACT_TEXT_INPUT_ROOT_ID,
                    intent.ownership().generation.0,
                    issued_handler,
                    intent.correlation_id(),
                    json!({"value": intent.next_value()}),
                    Instant::now() + Duration::from_secs(10),
                )
            }
        };
        let exact_dispatch = exact
            .dispatch_action(action)
            .map_err(|error| format!("text-input parity dispatch failed: {error}"))?;
        adapter
            .mark_dispatched(
                &intent,
                NormalizedActionDispatch {
                    root_id: exact_dispatch.root_id,
                    generation: exact_dispatch.generation,
                    test_id: exact_dispatch.test_id,
                    handler_id: exact_dispatch.handler_id,
                    handler_projection_ordinal: exact_dispatch.handler_projection_ordinal,
                    correlation_id: exact_dispatch.correlation_id,
                    host_sequence: exact_dispatch.host_sequence,
                },
            )
            .map_err(|error| format!("text-input parity dispatch binding failed: {error}"))?;
        let update = exact
            .receive_projection()
            .map_err(|error| format!("text-input parity update failed: {error}"))?;
        let candidate =
            normalize_text_input_projection(SELF_CHECK_OWNER, adapter.replay_frames(), &update)?;
        let staged = adapter
            .stage_update(candidate.projection, candidate.frames)
            .map_err(|error| format!("text-input parity update stage failed: {error}"))?;
        adapter
            .publish(staged.into_token())
            .map_err(|error| format!("text-input parity publish failed: {error}"))?;
        exact
            .accept_projection(update.acceptance_token())
            .map_err(|error| format!("text-input parity acceptance failed: {error}"))?;
        current_external = update;
    }
    let readback = adapter.readback();
    if readback.value.as_deref() != Some("ada")
        || !readback.focused
        || !readback.keyboard_visible
        || readback.surface_count != 2
        || readback.action_pending
        || readback.projection_pending
    {
        return Err(format!(
            "real text-input parity readback drifted: {readback:?}"
        ));
    }
    adapter
        .teardown()
        .map_err(|error| format!("text-input parity teardown failed: {error}"))?;
    let shutdown = exact
        .shutdown()
        .map_err(|error| format!("text-input parity shutdown failed: {error}"))?;
    if shutdown.worker_process_id != worker_pid
        || shutdown.acknowledged_host_sequence < shutdown.shutdown_host_sequence
    {
        return Err("real text-input parity shutdown did not bind the worker".into());
    }
    checks.push("positive-real-text-input-focus-insert-delete-parity");
    Ok(())
}

// @ref LLP 0034 / LLP 0157#6 — exercises the compositor-driven fling +
// overscroll physics (velocity capture, exponential coast, logarithmic
// rubber-band, critically-damped spring) with no producer/DRM. This is the
// built-in fling replay: it asserts the physics and emits the fling/overscroll
// markers so a gate self-check covers the release path the on-device zero-input
// run cannot (zero-input has no finger, hence no release).
fn run_direct_scroll_fling_physics_check(checks: &mut Vec<&'static str>) -> Result<()> {
    use scroll_physics::{
        rubber_band, signed_rubber_band, FlingMode, FlingState, VelocityTracker, FLING_MAX_FRAMES,
        FLING_TARGET_FRAME_INTERVAL_S, OVERSCROLL_PEAK_FRACTION, RUBBER_BAND_C,
        SPRING_SETTLE_DISP_PT,
    };
    let dim = HEIGHT as f64;

    // 1) Sub-threshold flick must not fling.
    let mut slow = VelocityTracker::new();
    for index in 0..=5 {
        let t = index as f64 * 0.02;
        slow.push(t * 30.0, t);
    }
    if slow.release_velocity(0.1) != 0.0 {
        return Err("fling self-check: sub-threshold flick produced a fling velocity".into());
    }

    // 2) Steady 2000 pt/s flick recovers within tolerance.
    let mut steady = VelocityTracker::new();
    for index in 0..=10 {
        let t = index as f64 * 0.01;
        steady.push(t * 2000.0, t);
    }
    let recovered = steady.release_velocity(0.1);
    if (recovered - 2000.0).abs() > 80.0 {
        return Err(format!(
            "fling self-check: velocity fit {recovered} diverged from 2000 pt/s"
        ));
    }

    // 3) Hard fling into a bound enters the overscroll spring, bounds the
    //    stretch, and settles pinned at the bound. Lift is 6 pt inside the
    //    top bound (offset 0); a hard downward flick pushes past it.
    let mut fling = FlingState::new(
        3000.0,
        SCROLL_MAX_OFFSET - 6.0,
        SCROLL_MIN_OFFSET,
        SCROLL_MAX_OFFSET,
        dim,
    );
    if !fling.initial_velocity_is_fling() {
        return Err("fling self-check: hard flick failed to fling".into());
    }
    emit_stage0_marker(&format!(
        "fling=begin v0={:.3} lift={:.3} spring_back=false",
        3000.0,
        SCROLL_MAX_OFFSET - 6.0
    ));
    let mut saw_spring = false;
    let mut peak_overscroll = 0.0_f64;
    let mut frames = 0u32;
    let mut last = fling.step(0.0);
    while !fling.is_done() && frames < FLING_MAX_FRAMES {
        last = fling.step(FLING_TARGET_FRAME_INTERVAL_S);
        if fling.mode() == FlingMode::Spring {
            saw_spring = true;
            peak_overscroll = peak_overscroll.max(last.overscroll.abs());
        }
        emit_stage0_marker(&format!(
            "fling=frame n={frames} v={:.3} offset={:.3} overscroll={:.3}",
            last.velocity, last.offset, last.overscroll
        ));
        frames += 1;
    }
    emit_stage0_marker(&format!(
        "fling=settle frames={frames} distance={:.3}",
        fling.distance()
    ));
    if !saw_spring {
        return Err("fling self-check: hard fling never entered the overscroll spring".into());
    }
    if peak_overscroll <= 0.0 || peak_overscroll > OVERSCROLL_PEAK_FRACTION * dim + 2.0 {
        return Err(format!(
            "fling self-check: overscroll peak {peak_overscroll} outside its viewport-fraction cap"
        ));
    }
    if (last.offset - SCROLL_MAX_OFFSET).abs() > 1.0e-6 || !fling.is_done() {
        return Err("fling self-check: content did not settle pinned at the bound".into());
    }

    // 4) Rubber-band displacement is signed and bounded; a release while
    //    overscrolled springs back to zero.
    let display = signed_rubber_band(30.0, dim, RUBBER_BAND_C);
    if !(display > 0.0 && display < rubber_band(1.0e9, dim, RUBBER_BAND_C) + 1.0) {
        return Err("fling self-check: rubber-band displacement out of range".into());
    }
    emit_stage0_marker("overscroll=spring-back");
    let mut spring =
        FlingState::new_spring(display, 200.0, SCROLL_MAX_OFFSET, SCROLL_MAX_OFFSET, dim);
    let mut spring_frames = 0u32;
    let mut spring_last = spring.step(0.0);
    while !spring.is_done() && spring_frames < FLING_MAX_FRAMES {
        spring_last = spring.step(FLING_TARGET_FRAME_INTERVAL_S);
        spring_frames += 1;
    }
    if spring_last.overscroll.abs() > SPRING_SETTLE_DISP_PT + 1.0e-6 {
        return Err("fling self-check: spring-back did not settle to zero".into());
    }

    // 5) Frame-drop invariance: coarse vs fine integration travel the same.
    let mut fine = FlingState::new(1200.0, 0.0, -1.0e9, 1.0e9, 1.0e9);
    let mut coarse = FlingState::new(1200.0, 0.0, -1.0e9, 1.0e9, 1.0e9);
    let mut clock = 0.0;
    while clock < 0.5 {
        fine.step(1.0 / 120.0);
        clock += 1.0 / 120.0;
    }
    coarse.step(0.3);
    coarse.step(0.2);
    if (fine.distance() - coarse.distance()).abs() > 1.0 {
        return Err(format!(
            "fling self-check: frame drops changed travel fine={} coarse={}",
            fine.distance(),
            coarse.distance()
        ));
    }

    checks.push("positive-direct-scroll-fling-physics");
    Ok(())
}

fn typescript_increment_operation_fixture(handler_id: u32) -> Vec<ParsedOp> {
    vec![
        ParsedOp::SetProp {
            view_id: 4,
            key: "accessibilityLabel".into(),
            value: PropValue::String("Increment".into()),
        },
        ParsedOp::SetProp {
            view_id: 4,
            key: "accessibilityRole".into(),
            value: PropValue::String("button".into()),
        },
        ParsedOp::SetProp {
            view_id: 4,
            key: "testId".into(),
            value: PropValue::String(EXACT_COUNTER_HANDLER_TEST_ID.into()),
        },
        ParsedOp::BindEvent {
            view_id: 4,
            event_type: EventType::Press,
            handler_id,
        },
    ]
}

fn require_same_increment_operation_slice(
    actual: &[ParsedOp],
    expected: &[ParsedOp],
) -> Result<()> {
    if increment_operation_slices_equal(actual, expected) {
        Ok(())
    } else {
        Err(format!("actual={actual:?}, expected={expected:?}"))
    }
}

fn increment_operation_slices_equal(left: &[ParsedOp], right: &[ParsedOp]) -> bool {
    left.len() == right.len()
        && left
            .iter()
            .zip(right)
            .all(|(left, right)| match (left, right) {
                (
                    ParsedOp::SetProp {
                        view_id: left_view,
                        key: left_key,
                        value: left_value,
                    },
                    ParsedOp::SetProp {
                        view_id: right_view,
                        key: right_key,
                        value: right_value,
                    },
                ) => left_view == right_view && left_key == right_key && left_value == right_value,
                (
                    ParsedOp::BindEvent {
                        view_id: left_view,
                        event_type: left_event,
                        handler_id: left_handler,
                    },
                    ParsedOp::BindEvent {
                        view_id: right_view,
                        event_type: right_event,
                        handler_id: right_handler,
                    },
                ) => {
                    left_view == right_view
                        && left_event == right_event
                        && left_handler == right_handler
                }
                _ => false,
            })
}

fn require_increment_property_order(
    operations: &[ParsedOp],
    start: usize,
    expected_keys: [&str; 3],
) -> Result<()> {
    let property_slice = operations
        .get(start..start + expected_keys.len())
        .ok_or_else(|| format!("increment property slice {start}..{} is absent", start + 3))?;
    for (offset, (operation, expected_key)) in property_slice.iter().zip(expected_keys).enumerate()
    {
        let expected_value = match expected_key {
            "testId" => EXACT_COUNTER_HANDLER_TEST_ID,
            "accessibilityLabel" => "Increment",
            "accessibilityRole" => "button",
            _ => return Err(format!("unsupported expected property key {expected_key}")),
        };
        if !matches!(
            operation,
            ParsedOp::SetProp {
                view_id,
                key,
                value: PropValue::String(value),
            } if *view_id == 4 && key == expected_key && value == expected_value
        ) {
            return Err(format!(
                "increment property operation {} differs: {operation:?}",
                start + offset
            ));
        }
    }
    Ok(())
}

impl ProducerThread {
    fn start(ownership: Ownership) -> Result<(Self, ProducerStart)> {
        let (start_tx, start_rx) = mpsc::sync_channel(1);
        let (commands, receiver) = mpsc::channel();
        let join = thread::Builder::new()
            .name("exact-external-root-owner".into())
            .spawn(move || producer_thread_main(start_tx, receiver, ownership))
            .map_err(|error| format!("could not start Exact producer thread: {error}"))?;
        let started = start_rx
            .recv()
            .map_err(|_| "Exact producer thread exited before startup receipt".to_owned())??;
        Ok((
            Self {
                commands: Some(commands),
                join: Some(join),
            },
            started,
        ))
    }

    fn accept(&self) -> Result<()> {
        let (reply, response) = mpsc::channel();
        self.send(ProducerCommand::Accept(reply))?;
        receive_reply(response, "projection acceptance")
    }

    fn dispatch(
        &self,
        root_id: &str,
        generation: u64,
        handler_id: u32,
        correlation_id: &str,
    ) -> Result<NormalizedActionDispatch> {
        let (reply, response) = mpsc::channel();
        self.send(ProducerCommand::Dispatch {
            root_id: root_id.to_owned(),
            generation,
            handler_id,
            correlation_id: correlation_id.to_owned(),
            reply,
        })?;
        receive_reply(response, "action dispatch")
    }

    fn receive(&self) -> Result<Candidate> {
        let (reply, response) = mpsc::channel();
        self.send(ProducerCommand::Receive(reply))?;
        receive_reply(response, "update projection")
    }

    fn shutdown(&mut self) -> Result<ProducerShutdown> {
        let (reply, response) = mpsc::channel();
        self.send(ProducerCommand::Shutdown(reply))?;
        let shutdown = receive_reply(response, "orderly shutdown")?;
        self.commands.take();
        self.join()?;
        Ok(shutdown)
    }

    fn send(&self, command: ProducerCommand) -> Result<()> {
        self.commands
            .as_ref()
            .ok_or_else(|| "Exact producer thread is already closed".to_owned())?
            .send(command)
            .map_err(|_| "Exact producer thread exited before command delivery".to_owned())
    }

    fn join(&mut self) -> Result<()> {
        if let Some(join) = self.join.take() {
            join.join()
                .map_err(|_| "Exact producer thread panicked".to_owned())?;
        }
        Ok(())
    }
}

impl Drop for ProducerThread {
    fn drop(&mut self) {
        // Closing the command channel enters ExternalRootSession's synchronous
        // fail-safe Drop, which targets and reaps only its recorded child.
        self.commands.take();
        let _ = self.join();
    }
}

fn receive_reply<T>(receiver: Receiver<Result<T>>, operation: &str) -> Result<T> {
    receiver
        .recv()
        .map_err(|_| format!("Exact producer thread exited during {operation}"))?
}

fn producer_thread_main(
    start: mpsc::SyncSender<Result<ProducerStart>>,
    commands: Receiver<ProducerCommand>,
    ownership: Ownership,
) {
    let result = producer_thread_start(ownership);
    let (mut exact, initial, initial_candidate) = match result {
        Ok(value) => value,
        Err(error) => {
            let _ = start.send(Err(error));
            return;
        }
    };
    let worker_pid = exact.worker_process_id();
    let mut pending_projection = Some(initial);
    let mut pending_frames = initial_candidate.frames.clone();
    let mut accepted_history = Vec::new();
    let mut current_projection = None;
    if start
        .send(Ok(ProducerStart {
            candidate: initial_candidate,
            worker_pid,
        }))
        .is_err()
    {
        let _ = exact.shutdown();
        return;
    }

    while let Ok(command) = commands.recv() {
        match command {
            ProducerCommand::Accept(reply) => {
                let result = (|| {
                    let projection = pending_projection
                        .take()
                        .ok_or_else(|| "no Exact projection is awaiting acceptance".to_owned())?;
                    exact
                        .accept_projection(projection.acceptance_token())
                        .map_err(|error| format!("Exact projection acceptance failed: {error}"))?;
                    accepted_history.append(&mut pending_frames);
                    current_projection = Some(projection);
                    Ok(())
                })();
                let terminal = result.is_err() || reply.send(result).is_err();
                if terminal {
                    let _ = exact.shutdown();
                    return;
                }
            }
            ProducerCommand::Dispatch {
                root_id,
                generation,
                handler_id,
                correlation_id,
                reply,
            } => {
                let result = (|| {
                    let projection = current_projection
                        .as_ref()
                        .ok_or_else(|| "action dispatch preceded accepted projection".to_owned())?;
                    let handler = projection
                        .handler(EXACT_COUNTER_HANDLER_TEST_ID)
                        .filter(|handler| handler.handler_id() == handler_id)
                        .cloned()
                        .ok_or_else(|| "requested handler is stale or foreign".to_owned())?;
                    let dispatch = exact
                        .dispatch_action(ExternalRootAction::new(
                            root_id,
                            generation,
                            handler,
                            correlation_id,
                            Instant::now() + Duration::from_secs(10),
                        ))
                        .map_err(|error| format!("Exact action dispatch failed: {error}"))?;
                    Ok(NormalizedActionDispatch {
                        root_id: dispatch.root_id,
                        generation: dispatch.generation,
                        test_id: dispatch.test_id,
                        handler_id: dispatch.handler_id,
                        handler_projection_ordinal: dispatch.handler_projection_ordinal,
                        correlation_id: dispatch.correlation_id,
                        host_sequence: dispatch.host_sequence,
                    })
                })();
                let terminal = result.is_err() || reply.send(result).is_err();
                if terminal {
                    let _ = exact.shutdown();
                    return;
                }
            }
            ProducerCommand::Receive(reply) => {
                let result = (|| {
                    let projection = exact
                        .receive_projection()
                        .map_err(|error| format!("Exact update receive failed: {error}"))?;
                    let candidate =
                        normalize_projection(ownership, &accepted_history, &projection)?;
                    pending_frames = candidate.frames.clone();
                    pending_projection = Some(projection);
                    Ok(candidate)
                })();
                let terminal = result.is_err() || reply.send(result).is_err();
                if terminal {
                    let _ = exact.shutdown();
                    return;
                }
            }
            ProducerCommand::Shutdown(reply) => {
                let result = exact
                    .shutdown()
                    .map(|receipt| ProducerShutdown {
                        worker_process_id: receipt.worker_process_id,
                        shutdown_host_sequence: receipt.shutdown_host_sequence,
                        close_producer_sequence: receipt.close_producer_sequence,
                        acknowledged_host_sequence: receipt.acknowledged_host_sequence,
                    })
                    .map_err(|error| format!("Exact orderly shutdown failed: {error}"));
                let _ = reply.send(result);
                return;
            }
        }
    }
    let _ = exact.shutdown();
}

fn producer_thread_start(
    ownership: Ownership,
) -> Result<(ExternalRootSession, ExternalRootProjection, Candidate)> {
    let descriptors = build_descriptor_set().map_err(|error| error.to_string())?;
    let worker_program = env::current_exe()
        .map_err(|error| format!("cannot identify integration binary: {error}"))?;
    let deadlines = ExternalRootDeadlines::new(
        Duration::from_secs(10),
        Duration::from_secs(10),
        Duration::from_secs(10),
    );
    let (exact, initial) = ExternalRootSession::start(ExternalRootSessionConfig {
        worker_program: &worker_program,
        descriptor_bundle: &descriptors.external,
        root: RootKind::RustNative,
        generation: ownership.generation.0,
        viewport: ExternalRootViewport::new(WIDTH as f32, HEIGHT as f32),
        deadlines,
    })
    .map_err(|error| format!("Exact producer startup failed: {error}"))?;
    let candidate = match normalize_projection(ownership, &[], &initial) {
        Ok(candidate) => candidate,
        Err(error) => {
            let mut exact = exact;
            let shutdown = exact
                .shutdown()
                .map(|_| "orderly shutdown succeeded".to_owned())
                .unwrap_or_else(|shutdown_error| {
                    format!("orderly shutdown attempt failed: {shutdown_error}")
                });
            return Err(format!("{error}; {shutdown}; targeted Drop/reap follows"));
        }
    };
    Ok((exact, initial, candidate))
}

fn run_automated_threaded() -> Result<()> {
    // @ref LLP 0147#admitted-pixel-transaction — Exact's blocking session
    // stays off the caller/UI thread, and joining it is part of teardown.
    thread::Builder::new()
        .name("exact-developer-round-trip".into())
        .spawn(run_automated)
        .map_err(|error| format!("could not start Exact integration thread: {error}"))?
        .join()
        .map_err(|_| "Exact integration thread panicked".to_owned())?
}

fn run_automated() -> Result<()> {
    run_automated_with_proof(None, false, None)
}

#[cfg(target_os = "linux")]
fn run_drm_threaded(
    node: &str,
    profile: &str,
    capture_dir: Option<&str>,
    hold_seconds: u64,
    stage0_noncredit: bool,
) -> Result<()> {
    let node = node.to_owned();
    let profile = profile.to_owned();
    let capture_dir = capture_dir.map(str::to_owned);
    thread::Builder::new()
        .name("exact-drm-round-trip".into())
        .spawn(move || {
            let noncredit_marker = if stage0_noncredit {
                Some(load_noncredit_image_marker()?)
            } else {
                None
            };
            let mut drm = DrmProof::open(
                &node,
                &profile,
                capture_dir.as_deref(),
                hold_seconds,
                stage0_noncredit,
            )?;
            if let Some(marker) = noncredit_marker.as_ref() {
                emit_stage0_marker(&format!(
                    "execution=stage0-noncredit identity=procfs-same-binary drm_contract=strict {}",
                    marker.telemetry(),
                ));
            }
            let transaction = run_automated_with_proof(
                Some(&mut drm),
                stage0_noncredit,
                noncredit_marker.as_ref(),
            );
            let shutdown = drm.shutdown();
            match (transaction, shutdown) {
                (Ok(()), Ok(())) => Ok(()),
                (Err(error), Ok(())) => Err(error),
                (Ok(()), Err(error)) => Err(error),
                (Err(error), Err(shutdown)) => Err(format!("{error}; {shutdown}")),
            }
        })
        .map_err(|error| format!("could not start Exact DRM integration thread: {error}"))?
        .join()
        .map_err(|_| "Exact DRM integration thread panicked".to_owned())?
}

// @ref LLP 0166#implement-the-native-first-frame-client — admit one tightly
// sized native RGBA camera frame into the already proven strict DRM/out-fence
// presenter without importing an Android or vendor camera/display stack.
#[cfg(target_os = "linux")]
fn run_drm_camera_frame_threaded(
    node: &str,
    profile: &str,
    rgba_path: &str,
    width: &str,
    height: &str,
) -> Result<()> {
    let node = node.to_owned();
    let profile = profile.to_owned();
    let rgba_path = rgba_path.to_owned();
    let width = width
        .parse::<u32>()
        .map_err(|_| "camera RGBA width must be an integer".to_owned())?;
    let height = height
        .parse::<u32>()
        .map_err(|_| "camera RGBA height must be an integer".to_owned())?;
    if width == 0 || height == 0 || width > WIDTH || height > HEIGHT {
        return Err(format!(
            "camera RGBA dimensions must be within 1x1..{WIDTH}x{HEIGHT}"
        ));
    }
    thread::Builder::new()
        .name("exact-drm-camera-frame".into())
        .spawn(move || {
            let expected = (width as usize)
                .checked_mul(height as usize)
                .and_then(|pixels| pixels.checked_mul(4))
                .ok_or_else(|| "camera RGBA byte count overflowed".to_owned())?;
            let metadata = fs::symlink_metadata(&rgba_path)
                .map_err(|error| format!("cannot inspect camera RGBA frame: {error}"))?;
            if !metadata.is_file() || metadata.file_type().is_symlink() {
                return Err("camera RGBA input must be a plain file".into());
            }
            let pixels = fs::read(&rgba_path)
                .map_err(|error| format!("cannot read camera RGBA frame: {error}"))?;
            if pixels.len() != expected {
                return Err(format!(
                    "camera RGBA frame has {} bytes, expected {expected}",
                    pixels.len()
                ));
            }
            if pixels.chunks_exact(4).any(|pixel| pixel[3] != 0xff) {
                return Err("camera RGBA frame contains a non-opaque pixel".into());
            }
            let frame = Frame {
                width,
                height,
                pixels,
            };
            let validated_marker = format!(
                "camera_frame=validated width={width} height={height} rgba_sha256={} source=native-imx355",
                frame.sha256_hex(),
            );
            emit_stage0_marker(&validated_marker);
            println!("{validated_marker}");
            let mut drm = DrmProof::open(
                &node,
                &profile,
                Some("/tmp/expose-control/camera-cwb-capture"),
                0,
                true,
            )?;
            let transaction = drm.present_and_prove("camera-native-imx355", &frame);
            if transaction.is_ok() {
                let visible_marker = format!(
                    "camera_frame=visible hold_seconds={CAMERA_FRAME_HOLD_SECONDS} source=native-imx355"
                );
                emit_stage0_marker(&visible_marker);
                println!("{visible_marker}");
                thread::sleep(Duration::from_secs(CAMERA_FRAME_HOLD_SECONDS));
                let complete_marker = format!(
                    "camera_frame=hold_complete hold_seconds={CAMERA_FRAME_HOLD_SECONDS} source=native-imx355"
                );
                emit_stage0_marker(&complete_marker);
                println!("{complete_marker}");
            }
            let shutdown = drm.shutdown();
            match (transaction, shutdown) {
                (Ok(()), Ok(())) => Ok(()),
                (Err(error), Ok(())) => Err(error),
                (Ok(()), Err(error)) => Err(error),
                (Err(error), Err(shutdown)) => Err(format!("{error}; {shutdown}")),
            }
        })
        .map_err(|error| format!("could not start camera DRM thread: {error}"))?
        .join()
        .map_err(|_| "camera DRM thread panicked".to_owned())?
}

#[cfg(target_os = "linux")]
fn live_camera_frame_sequence(path: &Path) -> Option<u64> {
    let name = path.file_name()?.to_str()?;
    name.strip_prefix("frame-")?
        .strip_suffix(".rgba")?
        .parse::<u64>()
        .ok()
}

#[cfg(target_os = "linux")]
fn newest_live_camera_frame(directory: &Path, after: u64) -> Result<Option<(u64, PathBuf)>> {
    let mut newest = None;
    for entry in fs::read_dir(directory)
        .map_err(|error| format!("cannot scan live-camera directory: {error}"))?
    {
        let path = entry
            .map_err(|error| format!("cannot read live-camera directory entry: {error}"))?
            .path();
        let Some(sequence) = live_camera_frame_sequence(&path) else {
            continue;
        };
        if sequence > after && newest.as_ref().is_none_or(|(found, _)| sequence > *found) {
            newest = Some((sequence, path));
        }
    }
    Ok(newest)
}

#[cfg(target_os = "linux")]
fn prune_live_camera_frames(directory: &Path, through: u64) -> Result<()> {
    for entry in fs::read_dir(directory)
        .map_err(|error| format!("cannot prune live-camera directory: {error}"))?
    {
        let path = entry
            .map_err(|error| format!("cannot read live-camera prune entry: {error}"))?
            .path();
        if live_camera_frame_sequence(&path).is_some_and(|sequence| sequence <= through) {
            fs::remove_file(&path).map_err(|error| {
                format!(
                    "cannot remove consumed camera frame {}: {error}",
                    path.display()
                )
            })?;
        }
    }
    Ok(())
}

#[cfg(target_os = "linux")]
fn terminate_live_camera(child: &mut std::process::Child) {
    if child.try_wait().ok().flatten().is_some() {
        return;
    }
    let _ = Command::new("/busybox")
        .arg("kill")
        .arg("-TERM")
        .arg(child.id().to_string())
        .stdout(Stdio::null())
        .stderr(Stdio::null())
        .status();
    for _ in 0..100 {
        if child.try_wait().ok().flatten().is_some() {
            return;
        }
        thread::sleep(Duration::from_millis(50));
    }
    let _ = child.kill();
    let _ = child.wait();
}

// @ref LLP 0167#live-stream-contract — one camera child owns a continuous
// IMX355/CSI/IFE session while this long-lived DRM owner admits only atomically
// published completed frames and flips the newest one at each out-fence.
#[cfg(target_os = "linux")]
fn run_drm_camera_live_threaded(node: &str, profile: &str, seconds: u64) -> Result<()> {
    if seconds == 0 || seconds > 85 {
        return Err("live-camera duration must be between 1 and 85 seconds".into());
    }
    let node = node.to_owned();
    let profile = profile.to_owned();
    thread::Builder::new()
        .name("exact-drm-camera-live".into())
        .spawn(move || {
            const CAMERA_REPLAY: &str = "/expose-camera-replay";
            const CAMERA_CORPUS: &str = "/expose-camera-corpus";
            const CAMERA_OUTPUT: &str =
                "/tmp/expose-control/camera-live-replay-output.txt";
            const FRAME_WIDTH: u32 = 315;
            const FRAME_HEIGHT: u32 = 236;
            const MINIMUM_PRESENTED_FPS: u64 = 2;

            let replay_metadata = fs::symlink_metadata(CAMERA_REPLAY)
                .map_err(|error| format!("cannot inspect camera replay: {error}"))?;
            if !replay_metadata.is_file()
                || replay_metadata.file_type().is_symlink()
                || replay_metadata.permissions().mode() & 0o111 == 0
            {
                return Err("camera replay must be a plain executable".into());
            }
            let corpus_metadata = fs::symlink_metadata(CAMERA_CORPUS)
                .map_err(|error| format!("cannot inspect camera corpus: {error}"))?;
            if !corpus_metadata.is_dir() || corpus_metadata.file_type().is_symlink() {
                return Err("camera corpus must be a plain directory".into());
            }

            let live_directory = PathBuf::from(format!(
                "/tmp/expose-control/camera-live-{}",
                std::process::id()
            ));
            fs::DirBuilder::new()
                .mode(0o700)
                .create(&live_directory)
                .map_err(|error| {
                    format!(
                        "cannot create live-camera directory {}: {error}",
                        live_directory.display()
                    )
                })?;
            if let Ok(metadata) = fs::symlink_metadata(CAMERA_OUTPUT) {
                if !metadata.is_file() || metadata.file_type().is_symlink() {
                    return Err("camera replay output path is not a plain file".into());
                }
                fs::remove_file(CAMERA_OUTPUT)
                    .map_err(|error| format!("cannot reset camera replay output: {error}"))?;
            }
            let camera_output = fs::OpenOptions::new()
                .write(true)
                .create_new(true)
                .mode(0o600)
                .open(CAMERA_OUTPUT)
                .map_err(|error| format!("cannot create camera replay output: {error}"))?;
            let camera_errors = camera_output
                .try_clone()
                .map_err(|error| format!("cannot clone camera replay output: {error}"))?;

            let mut drm = DrmProof::open(
                &node,
                &profile,
                Some("/tmp/expose-control/camera-live-cwb"),
                0,
                true,
            )?;
            let camera_seconds = seconds + 5;
            let mut camera = match Command::new(CAMERA_REPLAY)
                .arg("--corpus")
                .arg(CAMERA_CORPUS)
                .arg("--live-dir")
                .arg(&live_directory)
                .arg("--seconds")
                .arg(camera_seconds.to_string())
                .env_remove("EXPOSE_STAGE0_ACM_FD")
                .stdout(Stdio::from(camera_output))
                .stderr(Stdio::from(camera_errors))
                .spawn()
            {
                Ok(child) => child,
                Err(error) => {
                    let shutdown = drm.shutdown();
                    return match shutdown {
                        Ok(()) => Err(format!("cannot start live camera: {error}")),
                        Err(shutdown) => Err(format!(
                            "cannot start live camera: {error}; DRM shutdown failed: {shutdown}"
                        )),
                    };
                }
            };

            let transaction = (|| -> Result<()> {
                let expected_bytes = FRAME_WIDTH as usize * FRAME_HEIGHT as usize * 4;
                let overall_deadline = Instant::now() + Duration::from_secs(camera_seconds + 30);
                let mut preview_started: Option<Instant> = None;
                let mut last_present_elapsed_ms = 0_u128;
                let mut last_sequence = 0_u64;
                let mut displayed_frames = 0_u64;
                let mut cwb_samples = 0_u64;
                let mut next_cwb_ms = 10_000_u128;
                let mut displayed_hashes = BTreeSet::new();
                let mut camera_status = None;

                loop {
                    let newest = newest_live_camera_frame(&live_directory, last_sequence)?;
                    if let Some((sequence, path)) = newest {
                        let metadata = fs::symlink_metadata(&path).map_err(|error| {
                            format!("cannot inspect published camera frame: {error}")
                        })?;
                        if !metadata.is_file() || metadata.file_type().is_symlink() {
                            return Err("published camera frame is not a plain file".into());
                        }
                        let pixels = fs::read(&path).map_err(|error| {
                            format!("cannot read published camera frame: {error}")
                        })?;
                        if pixels.len() != expected_bytes {
                            return Err(format!(
                                "published camera frame has {} bytes, expected {expected_bytes}",
                                pixels.len()
                            ));
                        }
                        if pixels.chunks_exact(4).any(|pixel| pixel[3] != 0xff) {
                            return Err("published camera frame is not opaque".into());
                        }
                        let frame = Frame {
                            width: FRAME_WIDTH,
                            height: FRAME_HEIGHT,
                            pixels,
                        };
                        let rgba_sha256 = frame.sha256_hex();
                        let elapsed_before = preview_started
                            .as_ref()
                            .map_or(0, |started| started.elapsed().as_millis());
                        let cadence = if preview_started.is_none()
                            || elapsed_before >= next_cwb_ms
                        {
                            cwb_samples += 1;
                            while next_cwb_ms <= elapsed_before {
                                next_cwb_ms += 10_000;
                            }
                            ProofCadence::Full
                        } else {
                            ProofCadence::FlipOnlySampled
                        };
                        let label = format!("camera-live-{sequence:08}");
                        drm.present_with_cadence(&label, &frame, cadence)?;
                        let started = preview_started.get_or_insert_with(Instant::now);
                        last_present_elapsed_ms = started.elapsed().as_millis();
                        displayed_frames += 1;
                        displayed_hashes.insert(rgba_sha256.clone());
                        last_sequence = sequence;
                        let marker = format!(
                            "camera_live_frame=visible sequence={sequence} displayed={displayed_frames} elapsed_ms={last_present_elapsed_ms} rgba_sha256={rgba_sha256} proof={}",
                            cadence.marker()
                        );
                        emit_stage0_marker(&marker);
                        println!("{marker}");
                        prune_live_camera_frames(&live_directory, sequence)?;
                        continue;
                    }

                    if camera_status.is_none() {
                        camera_status = camera
                            .try_wait()
                            .map_err(|error| format!("cannot poll live camera: {error}"))?;
                    }
                    if let Some(status) = camera_status {
                        if !status.success() {
                            return Err(format!("live camera exited with {status}"));
                        }
                        break;
                    }
                    if Instant::now() >= overall_deadline {
                        return Err("live camera exceeded its bounded deadline".into());
                    }
                    thread::sleep(Duration::from_millis(2));
                }

                let minimum_frames = seconds * MINIMUM_PRESENTED_FPS;
                if last_present_elapsed_ms < u128::from(seconds) * 1_000 {
                    return Err(format!(
                        "live preview was too short: elapsed_ms={last_present_elapsed_ms} required_ms={}",
                        seconds * 1_000
                    ));
                }
                if displayed_frames < minimum_frames {
                    return Err(format!(
                        "live preview cadence was too low: displayed={displayed_frames} required={minimum_frames}"
                    ));
                }
                if displayed_hashes.len() * 2 < displayed_frames as usize {
                    return Err(format!(
                        "live preview did not change often enough: displayed={displayed_frames} unique_rgba={}",
                        displayed_hashes.len()
                    ));
                }
                if cwb_samples < 2 {
                    return Err("live preview lacks temporal Qualcomm CWB samples".into());
                }

                let source_output = fs::read_to_string(CAMERA_OUTPUT)
                    .map_err(|error| format!("cannot read camera source evidence: {error}"))?;
                let source_frames = source_output
                    .lines()
                    .filter(|line| line.starts_with("camera-frame sensor=IMX355 "))
                    .collect::<Vec<_>>();
                let unique_raw = source_frames
                    .iter()
                    .filter_map(|line| {
                        line.split_whitespace()
                            .find_map(|field| field.strip_prefix("raw_sha256="))
                    })
                    .collect::<BTreeSet<_>>();
                let unique_source_rgba = source_frames
                    .iter()
                    .filter_map(|line| {
                        line.split_whitespace()
                            .find_map(|field| field.strip_prefix("rgba_sha256="))
                    })
                    .collect::<BTreeSet<_>>();
                if source_frames.len() < displayed_frames as usize
                    || unique_raw.len() < 2
                    || unique_source_rgba.len() < 2
                    || !displayed_hashes
                        .iter()
                        .all(|hash| unique_source_rgba.contains(hash.as_str()))
                {
                    return Err(format!(
                        "camera/display temporal binding failed: source_frames={} displayed={} unique_raw={} unique_source_rgba={} unique_displayed={}",
                        source_frames.len(),
                        displayed_frames,
                        unique_raw.len(),
                        unique_source_rgba.len(),
                        displayed_hashes.len()
                    ));
                }
                let camera_complete = source_output
                    .lines()
                    .find(|line| line.starts_with("camera-live result=complete "))
                    .ok_or_else(|| "camera live-completion marker is absent".to_owned())?;
                if !camera_complete
                    .split_whitespace()
                    .any(|field| field == "flush=complete")
                {
                    return Err("camera request flush marker is incomplete".into());
                }
                let source_complete_marker = format!("camera_source {camera_complete}");
                emit_stage0_marker(&source_complete_marker);
                println!("{source_complete_marker}");
                for index in [
                    0,
                    source_frames.len() / 4,
                    source_frames.len() / 2,
                    source_frames.len() * 3 / 4,
                    source_frames.len() - 1,
                ] {
                    let source_sample_marker =
                        format!("camera_source_sample {}", source_frames[index]);
                    emit_stage0_marker(&source_sample_marker);
                    println!("{source_sample_marker}");
                }
                let complete_marker = format!(
                    "camera_live_preview=complete requested_seconds={seconds} elapsed_ms={last_present_elapsed_ms} displayed_frames={displayed_frames} unique_rgba={} cwb_samples={cwb_samples} last_sequence={last_sequence} source_frames={} unique_raw={} camera_flush=complete",
                    displayed_hashes.len(),
                    source_frames.len(),
                    unique_raw.len()
                );
                emit_stage0_marker(&complete_marker);
                println!("{complete_marker}");
                Ok(())
            })();

            if transaction.is_err() {
                terminate_live_camera(&mut camera);
            }
            let shutdown = drm.shutdown();
            let cleanup = fs::remove_dir_all(&live_directory)
                .map_err(|error| format!("cannot remove live-camera directory: {error}"));
            match (transaction, shutdown, cleanup) {
                (Ok(()), Ok(()), Ok(())) => Ok(()),
                (Err(error), Ok(()), Ok(())) => Err(error),
                (Ok(()), Err(error), Ok(())) => Err(error),
                (Ok(()), Ok(()), Err(error)) => Err(error),
                (transaction, shutdown, cleanup) => Err(format!(
                    "live camera failed: transaction={:?}; shutdown={:?}; cleanup={:?}",
                    transaction.err(),
                    shutdown.err(),
                    cleanup.err()
                )),
            }
        })
        .map_err(|error| format!("could not start live-camera DRM thread: {error}"))?
        .join()
        .map_err(|_| "live-camera DRM thread panicked".to_owned())?
}

#[cfg(target_os = "linux")]
#[derive(Clone, Debug)]
enum Rung20SensorValue {
    Proximity { near: i32, distance: i32 },
    AmbientLight { lux: f64, raw: f64 },
    Vector { x: f64, y: f64, z: f64 },
}

#[cfg(target_os = "linux")]
#[derive(Clone, Debug)]
struct Rung20SensorSample {
    sequence: u64,
    timestamp: u64,
    value: Rung20SensorValue,
}

#[cfg(target_os = "linux")]
struct Rung20SensorPhase {
    frame: Frame,
    latest: [Option<Rung20SensorSample>; 4],
    counts: [u64; 4],
    changed: [bool; 4],
}

#[cfg(target_os = "linux")]
fn rung20_sensor_index(data_type: &str) -> Option<usize> {
    match data_type {
        "proximity" => Some(0),
        "ambient_light" => Some(1),
        "accel" => Some(2),
        "gyro" => Some(3),
        _ => None,
    }
}

// @ref LLP 0168#native-service-boundary — the claim-bearing lifecycle must
// never coexist with Android's stock sensor HAL or policy daemons.
#[cfg(target_os = "linux")]
fn rung20_assert_vendor_sensor_processes_absent(phase: &str) -> Result<()> {
    const FORBIDDEN: [&str; 3] = ["sensors.qti", "qsap_sensors", "sscrpcd"];
    let entries = fs::read_dir("/proc")
        .map_err(|error| format!("cannot inspect /proc for sensor policy processes: {error}"))?;
    let mut checked = 0_u64;
    for entry in entries {
        let entry = entry.map_err(|error| format!("cannot enumerate /proc entry: {error}"))?;
        if entry.file_name().to_string_lossy().parse::<u32>().is_err() {
            continue;
        }
        let mut identity = Vec::new();
        for name in ["cmdline", "comm"] {
            match fs::read(entry.path().join(name)) {
                Ok(mut bytes) => {
                    for byte in &mut bytes {
                        if *byte == 0 || *byte == b'\n' || *byte == b'\r' {
                            *byte = b' ';
                        }
                    }
                    identity.extend_from_slice(&bytes);
                    identity.push(b' ');
                }
                Err(error) if error.kind() == io::ErrorKind::NotFound => continue,
                Err(error) => {
                    return Err(format!(
                        "cannot inspect {} for sensor policy processes: {error}",
                        entry.path().join(name).display()
                    ));
                }
            }
        }
        checked = checked
            .checked_add(1)
            .ok_or_else(|| "rung-20 process count overflowed".to_owned())?;
        let identity = String::from_utf8_lossy(&identity);
        if let Some(forbidden) = FORBIDDEN.iter().find(|name| identity.contains(**name)) {
            return Err(format!(
                "forbidden vendor sensor process {forbidden} is present during {phase}"
            ));
        }
    }
    emit_stage0_marker(&format!(
        "sensor_policy_processes=absent phase={phase} checked={checked} forbidden=sensors.qti,qsap_sensors,sscrpcd"
    ));
    Ok(())
}

#[cfg(target_os = "linux")]
fn rung20_sensor_name(index: usize) -> &'static str {
    ["proximity", "ambient_light", "accel", "gyro"]
        .get(index)
        .copied()
        .unwrap_or("invalid")
}

#[cfg(target_os = "linux")]
fn rung20_sample_field<'a>(line: &'a str, name: &str) -> Result<&'a str> {
    let mut found = None;
    for token in line.split_ascii_whitespace().skip(1) {
        let Some((key, value)) = token.split_once('=') else {
            continue;
        };
        if key == name {
            if found.is_some() || value.is_empty() {
                return Err(format!("sensor sample has duplicate or empty {name}"));
            }
            found = Some(value);
        }
    }
    found.ok_or_else(|| format!("sensor sample omitted {name}"))
}

#[cfg(target_os = "linux")]
fn rung20_parse_f64(line: &str, name: &str) -> Result<f64> {
    let value = rung20_sample_field(line, name)?
        .parse::<f64>()
        .map_err(|_| format!("sensor sample {name} is not numeric"))?;
    if !value.is_finite() {
        return Err(format!("sensor sample {name} is not finite"));
    }
    Ok(value)
}

#[cfg(target_os = "linux")]
fn rung20_parse_sensor_sample(line: &str) -> Result<Option<(usize, Rung20SensorSample)>> {
    if !line.starts_with("ssc_sample ") {
        return Ok(None);
    }
    let data_type = rung20_sample_field(line, "data_type")?;
    let index = rung20_sensor_index(data_type)
        .ok_or_else(|| format!("unexpected SSC data type {data_type}"))?;
    let sequence = rung20_sample_field(line, "sequence")?
        .parse::<u64>()
        .map_err(|_| "sensor sample sequence is not u64".to_owned())?;
    let timestamp = rung20_sample_field(line, "timestamp")?
        .parse::<u64>()
        .map_err(|_| "sensor sample timestamp is not u64".to_owned())?;
    if sequence == 0 || timestamp == 0 {
        return Err("sensor sample sequence/timestamp must be nonzero".into());
    }
    let value = match data_type {
        "proximity" => Rung20SensorValue::Proximity {
            near: rung20_sample_field(line, "near")?
                .parse::<i32>()
                .map_err(|_| "proximity near is not i32".to_owned())?,
            distance: rung20_sample_field(line, "distance")?
                .parse::<i32>()
                .map_err(|_| "proximity distance is not i32".to_owned())?,
        },
        "ambient_light" => Rung20SensorValue::AmbientLight {
            lux: rung20_parse_f64(line, "lux")?,
            raw: rung20_parse_f64(line, "raw")?,
        },
        "accel" | "gyro" => Rung20SensorValue::Vector {
            x: rung20_parse_f64(line, "x")?,
            y: rung20_parse_f64(line, "y")?,
            z: rung20_parse_f64(line, "z")?,
        },
        _ => unreachable!("sensor index validation closes the data type set"),
    };
    Ok(Some((
        index,
        Rung20SensorSample {
            sequence,
            timestamp,
            value,
        },
    )))
}

#[cfg(target_os = "linux")]
fn rung20_sensor_changed(before: &Rung20SensorSample, after: &Rung20SensorSample) -> bool {
    match (&before.value, &after.value) {
        (
            Rung20SensorValue::Proximity {
                near: before_near,
                distance: before_distance,
            },
            Rung20SensorValue::Proximity {
                near: after_near,
                distance: after_distance,
            },
        ) => before_near != after_near || before_distance != after_distance,
        (
            Rung20SensorValue::AmbientLight { lux: before, .. },
            Rung20SensorValue::AmbientLight { lux: after, .. },
        ) => (after - before).abs() >= 10.0_f64.max(before.abs() * 0.05),
        (
            Rung20SensorValue::Vector {
                x: before_x,
                y: before_y,
                z: before_z,
            },
            Rung20SensorValue::Vector {
                x: after_x,
                y: after_y,
                z: after_z,
            },
        ) => {
            let delta = ((after_x - before_x).powi(2)
                + (after_y - before_y).powi(2)
                + (after_z - before_z).powi(2))
            .sqrt();
            delta >= 0.02
        }
        _ => false,
    }
}

#[cfg(target_os = "linux")]
fn rung20_sensor_text(index: usize, sample: Option<&Rung20SensorSample>) -> (String, String) {
    let Some(sample) = sample else {
        return match index {
            0 => (
                "PROXIMITY  waiting".into(),
                "near/far + raw distance".into(),
            ),
            1 => ("AMBIENT LIGHT  waiting".into(), "illuminance in lux".into()),
            2 => ("ACCELEROMETER  waiting".into(), "x / y / z in m/s2".into()),
            3 => ("GYROSCOPE  waiting".into(), "x / y / z in rad/s".into()),
            _ => ("INVALID".into(), "invalid sensor row".into()),
        };
    };
    let value = match &sample.value {
        Rung20SensorValue::Proximity { near, distance } => format!(
            "PROXIMITY  {}  raw={distance}",
            if *near != 0 { "NEAR" } else { "FAR" }
        ),
        Rung20SensorValue::AmbientLight { lux, raw } => {
            format!("AMBIENT LIGHT  {lux:.1} lux  raw={raw:.1}")
        }
        Rung20SensorValue::Vector { x, y, z } if index == 2 => {
            format!("ACCEL  {x:+.2}  {y:+.2}  {z:+.2} m/s2")
        }
        Rung20SensorValue::Vector { x, y, z } => {
            format!("GYRO  {x:+.3}  {y:+.3}  {z:+.3} rad/s")
        }
    };
    (
        value,
        format!(
            "sequence {}   timestamp {}",
            sample.sequence, sample.timestamp
        ),
    )
}

// @ref LLP 0168#D-make-responses-visible — compose the four real SSC values,
// units, sequence, and timestamp into the strict native DRM surface.
#[cfg(target_os = "linux")]
fn rung20_sensor_frame(
    phase: &str,
    latest: &[Option<Rung20SensorSample>; 4],
    footer: &str,
) -> Result<Frame> {
    let region = Rect::new(0.0, 0.0, WIDTH as f32, HEIGHT as f32);
    let mut transaction = Transaction::new()
        .push(Op::CreateSurface {
            surface: SurfaceId(1),
            rect: region,
        })
        .push(Op::CreateLayer {
            surface: SurfaceId(1),
            layer: LayerId(1),
            rect: region,
            content: Content::Solid(Color::rgb(9, 15, 27)),
        })
        .push(Op::CreateLayer {
            surface: SurfaceId(1),
            layer: LayerId(2),
            rect: Rect::new(14.0, 8.0, 292.0, 20.0),
            content: Content::StyledGlyphBlocks {
                text: format!("CORE SENSORS / {}", phase.to_ascii_uppercase()),
                color: Color::rgb(249, 250, 251),
                font_size: 16.0,
                font_weight: 700,
            },
        });
    for (index, sample) in latest.iter().enumerate() {
        let y = 34.0 + index as f32 * 40.0;
        let base = 10 + index as u64 * 3;
        let (value, metadata) = rung20_sensor_text(index, sample.as_ref());
        let border = if sample.is_some() {
            Color::rgb(52, 211, 153)
        } else {
            Color::rgb(71, 85, 105)
        };
        transaction = transaction
            .push(Op::CreateLayer {
                surface: SurfaceId(1),
                layer: LayerId(base),
                rect: Rect::new(12.0, y, 296.0, 36.0),
                content: Content::RoundedRect {
                    fill: Color::rgb(24, 34, 52),
                    border: Some(border),
                    border_width: 1.0,
                    radius: 5.0,
                },
            })
            .push(Op::CreateLayer {
                surface: SurfaceId(1),
                layer: LayerId(base + 1),
                rect: Rect::new(19.0, y + 4.0, 282.0, 15.0),
                content: Content::StyledGlyphBlocks {
                    text: value,
                    color: Color::rgb(241, 245, 249),
                    font_size: 11.0,
                    font_weight: 700,
                },
            })
            .push(Op::CreateLayer {
                surface: SurfaceId(1),
                layer: LayerId(base + 2),
                rect: Rect::new(19.0, y + 20.0, 282.0, 11.0),
                content: Content::StyledGlyphBlocks {
                    text: metadata,
                    color: Color::rgb(148, 163, 184),
                    font_size: 8.0,
                    font_weight: 400,
                },
            });
    }
    transaction = transaction.push(Op::CreateLayer {
        surface: SurfaceId(1),
        layer: LayerId(30),
        rect: Rect::new(14.0, 201.0, 292.0, 24.0),
        content: Content::StyledGlyphBlocks {
            text: footer.to_owned(),
            color: Color::rgb(251, 191, 36),
            font_size: 10.0,
            font_weight: 700,
        },
    });
    let mut scene = Scene::new();
    scene
        .apply(&transaction)
        .map_err(|error| format!("cannot compose rung-20 sensor scene: {error}"))?;
    let mut renderer = HeadlessBackend::with_text_rasterizer(TextRasterizer::ExposureSans);
    let first = renderer.render(&scene, WIDTH, HEIGHT);
    let second = renderer.render(&scene, WIDTH, HEIGHT);
    if first != second {
        return Err("rung-20 sensor scene rendered nondeterministically".into());
    }
    Ok(first)
}

#[cfg(target_os = "linux")]
fn rung20_close_data_type(line: &str) -> Option<usize> {
    if !line.starts_with("ssc_stream ")
        || !line.contains(" action=close ")
        || !line.ends_with(" result=accepted")
    {
        return None;
    }
    rung20_sample_field(line, "data_type")
        .ok()
        .and_then(rung20_sensor_index)
}

#[cfg(target_os = "linux")]
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
enum Rung20DisplayPath {
    Atomic,
    RetainedFrontBuffer,
}

#[cfg(target_os = "linux")]
fn present_rung20_sensor_frame(
    drm: &mut DrmProof,
    display_path: Rung20DisplayPath,
    label: &str,
    frame: &Frame,
    cadence: ProofCadence,
) -> Result<()> {
    match display_path {
        Rung20DisplayPath::Atomic => drm.present_with_cadence(label, frame, cadence),
        Rung20DisplayPath::RetainedFrontBuffer => drm.present_retained_front_buffer(label, frame),
    }
}

// @ref LLP 0168#E-close-suspend-wake-and-reopen — each phase is a new native
// client process; successful completion requires samples and accepted disable
// responses for the same closed set of four physical streams.
#[cfg(target_os = "linux")]
fn run_rung20_sensor_phase(
    drm: &mut DrmProof,
    phase: &str,
    seconds: u64,
    transcript: &mut fs::File,
    display_path: Rung20DisplayPath,
) -> Result<Rung20SensorPhase> {
    let initial: [Option<Rung20SensorSample>; 4] = std::array::from_fn(|_| None);
    let waiting = rung20_sensor_frame(phase, &initial, "MOVE / ROTATE / COVER TOP / CHANGE LIGHT")?;
    present_rung20_sensor_frame(
        drm,
        display_path,
        &format!("rung20-{phase}-waiting"),
        &waiting,
        ProofCadence::Full,
    )?;
    emit_stage0_marker(&format!(
        "sensor_phase={phase} state=waiting requested_seconds={seconds} streams=4"
    ));

    let mut child = Command::new(RUNG20_SENSOR_CLIENT)
        .arg("--seconds")
        .arg(seconds.to_string())
        .env_remove("EXPOSE_STAGE0_ACM_FD")
        .stdout(Stdio::piped())
        .stderr(Stdio::inherit())
        .spawn()
        .map_err(|error| format!("cannot start rung-20 sensor client: {error}"))?;
    let outcome = (|| -> Result<Rung20SensorPhase> {
        let stdout = child
            .stdout
            .take()
            .ok_or_else(|| "sensor client stdout pipe is absent".to_owned())?;
        let reader = BufReader::new(stdout);
        let mut latest: [Option<Rung20SensorSample>; 4] = std::array::from_fn(|_| None);
        let mut baseline: [Option<Rung20SensorSample>; 4] = std::array::from_fn(|_| None);
        let mut counts = [0_u64; 4];
        let mut changed = [false; 4];
        let mut closed = [false; 4];
        let mut complete = false;
        let mut presented = 0_u64;
        let mut all_seen_proved = false;
        let mut last_present = Instant::now()
            .checked_sub(Duration::from_secs(1))
            .unwrap_or_else(Instant::now);

        for line in reader.lines() {
            let line =
                line.map_err(|error| format!("cannot read sensor client output: {error}"))?;
            writeln!(transcript, "phase={phase} {line}")
                .map_err(|error| format!("cannot append sensor transcript: {error}"))?;
            if line == "ssc_probe phase=complete result=ok streams=4 closed=4 native_only=1" {
                complete = true;
            }
            if let Some(index) = rung20_close_data_type(&line) {
                closed[index] = true;
            }
            let Some((index, sample)) = rung20_parse_sensor_sample(&line)? else {
                continue;
            };
            if let Some(previous) = latest[index].as_ref() {
                if sample.sequence <= previous.sequence || sample.timestamp <= previous.timestamp {
                    return Err(format!(
                        "{} sample sequence/timestamp did not advance",
                        rung20_sensor_name(index)
                    ));
                }
            }
            if baseline[index].is_none() {
                baseline[index] = Some(sample.clone());
                emit_stage0_marker(&format!(
                    "sensor_response phase={phase} data_type={} first_sequence={} first_timestamp={} visible=1",
                    rung20_sensor_name(index), sample.sequence, sample.timestamp
                ));
            } else if !changed[index]
                && rung20_sensor_changed(
                    baseline[index].as_ref().expect("baseline was checked"),
                    &sample,
                )
            {
                changed[index] = true;
                emit_stage0_marker(&format!(
                    "sensor_response phase={phase} data_type={} changed=1 sequence={} timestamp={} visible=1",
                    rung20_sensor_name(index), sample.sequence, sample.timestamp
                ));
            }
            counts[index] = counts[index]
                .checked_add(1)
                .ok_or_else(|| "sensor sample count overflowed".to_owned())?;
            latest[index] = Some(sample);

            let all_seen = latest.iter().all(Option::is_some);
            if last_present.elapsed() >= Duration::from_millis(250)
                || (all_seen && !all_seen_proved)
            {
                presented = presented
                    .checked_add(1)
                    .ok_or_else(|| "sensor presentation count overflowed".to_owned())?;
                let frame = rung20_sensor_frame(
                    phase,
                    &latest,
                    "MOVE / ROTATE / COVER TOP / CHANGE LIGHT",
                )?;
                let cadence = if all_seen && !all_seen_proved {
                    all_seen_proved = true;
                    ProofCadence::Full
                } else {
                    ProofCadence::FlipOnlySampled
                };
                present_rung20_sensor_frame(
                    drm,
                    display_path,
                    &format!("rung20-{phase}-{presented:04}"),
                    &frame,
                    cadence,
                )?;
                last_present = Instant::now();
            }
        }
        let status = child
            .wait()
            .map_err(|error| format!("cannot wait for sensor client: {error}"))?;
        transcript
            .flush()
            .map_err(|error| format!("cannot flush sensor transcript: {error}"))?;
        if !status.success() {
            return Err(format!("rung-20 sensor client exited with {status}"));
        }
        if !complete || counts.contains(&0) || closed.contains(&false) {
            return Err(format!(
                "sensor phase {phase} incomplete: complete={complete} counts={counts:?} closed={closed:?}"
            ));
        }
        let final_frame =
            rung20_sensor_frame(phase, &latest, "ALL 4 STREAMS CLOSED / STATE RETAINED")?;
        present_rung20_sensor_frame(
            drm,
            display_path,
            &format!("rung20-{phase}-closed"),
            &final_frame,
            ProofCadence::Full,
        )?;
        let marker = format!(
            "sensor_phase={phase} result=complete samples={},{},{},{} closed=4 changed={},{},{},{} frame_sha256={}",
            counts[0], counts[1], counts[2], counts[3],
            u8::from(changed[0]), u8::from(changed[1]),
            u8::from(changed[2]), u8::from(changed[3]),
            final_frame.sha256_hex()
        );
        emit_stage0_marker(&marker);
        println!("{marker}");
        Ok(Rung20SensorPhase {
            frame: final_frame,
            latest,
            counts,
            changed,
        })
    })();
    if outcome.is_err() {
        terminate_live_camera(&mut child);
    }
    outcome
}

// @ref LLP 0168#E-close-suspend-wake-and-reopen — the long-lived DRM owner
// retains the exact pre-suspend frame while two fresh native SSC clients prove
// close-before-suspend and reopen-after-wake without a vendor policy process.
#[cfg(target_os = "linux")]
fn run_drm_rung20_sensors_threaded(node: &str, profile: &str, phase_seconds: u64) -> Result<()> {
    if !(5..=45).contains(&phase_seconds) {
        return Err("rung-20 sensor phase must be between 5 and 45 seconds".into());
    }
    let node = node.to_owned();
    let profile = profile.to_owned();
    thread::Builder::new()
        .name("rung20-sensor-drm".into())
        .spawn(move || {
            let mut transcript = fs::OpenOptions::new()
                .write(true)
                .create(true)
                .truncate(true)
                .mode(0o600)
                .open(RUNG20_SENSOR_TRANSCRIPT)
                .map_err(|error| format!("cannot create rung-20 sensor transcript: {error}"))?;
            let mut drm = DrmProof::open(&node, &profile, None, 0, true)?;
            emit_stage0_marker(&format!(
                "sensor_ui=begin native_only=1 streams=4 phase_seconds={phase_seconds} android_sensor_userspace=absent vendor_sensor_policy_stack=absent"
            ));
            let transaction = (|| -> Result<()> {
                rung20_assert_vendor_sensor_processes_absent("pre-open")?;
                let pre = run_rung20_sensor_phase(
                    &mut drm,
                    "pre",
                    phase_seconds,
                    &mut transcript,
                    Rung20DisplayPath::Atomic,
                )?;
                emit_stage0_marker(
                    "sensor_lifecycle=close-before-suspend result=ok streams=4 client=exited",
                );
                rung20_assert_vendor_sensor_processes_absent("closed-before-suspend")?;
                drm.suspend_and_resume("rung20-pre-closed", &pre.frame, 5)?;
                emit_stage0_marker(&format!(
                    "sensor_lifecycle=wake-state-retained result=ok frame_sha256={} streams_open=0",
                    pre.frame.sha256_hex()
                ));
                // The isolated ACTIVE=1 helper intentionally bypasses the
                // presenter's buffer-ring bookkeeping. Keep the returned
                // frame visible long enough to observe. Keep the reactivated
                // route and its front framebuffer; both a subsequent KMS
                // commit and the final DRM close can block in msm_drm.
                // @ref LLP 0168#E-close-suspend-wake-and-reopen — retained
                // state is observed before fresh post-wake clients and pixels.
                thread::sleep(Duration::from_secs(2));
                emit_stage0_marker(
                    "sensor_lifecycle=wake-state-observation result=complete seconds=2 streams_open=0",
                );
                emit_stage0_marker(
                    "sensor_lifecycle=post-presenter-retained result=ok method=mapped-front-buffer-no-drm-ioctl route=62,164,86 streams_open=0",
                );
                rung20_assert_vendor_sensor_processes_absent("post-wake-before-reopen")?;
                let post = run_rung20_sensor_phase(
                    &mut drm,
                    "post",
                    phase_seconds,
                    &mut transcript,
                    Rung20DisplayPath::RetainedFrontBuffer,
                )?;
                rung20_assert_vendor_sensor_processes_absent("post-close")?;
                let complete = rung20_sensor_frame(
                    "COMPLETE",
                    &post.latest,
                    "PRE + SUSPEND/WAKE + POST PASSED",
                )?;
                drm.present_retained_front_buffer("rung20-complete", &complete)?;
                emit_stage0_marker(&format!(
                    "sensor_ui=result-complete streams=4 pre_samples={},{},{},{} post_samples={},{},{},{} pre_changed={},{},{},{} post_changed={},{},{},{} close_before_suspend=4 reopen_after_wake=4 native_only=1",
                    pre.counts[0], pre.counts[1], pre.counts[2], pre.counts[3],
                    post.counts[0], post.counts[1], post.counts[2], post.counts[3],
                    u8::from(pre.changed[0]), u8::from(pre.changed[1]),
                    u8::from(pre.changed[2]), u8::from(pre.changed[3]),
                    u8::from(post.changed[0]), u8::from(post.changed[1]),
                    u8::from(post.changed[2]), u8::from(post.changed[3])
                ));
                thread::sleep(Duration::from_secs(8));
                Ok(())
            })();
            match transaction {
                Ok(()) => {
                    let guardian = drm.spawn_owner_exit_guardian(60_000)?;
                    emit_stage0_marker(&format!(
                        "sensor_lifecycle=owner-exit-guarded result=ok pid={guardian} hold_millis=60000 purpose=avoid-final-post-dpms-close"
                    ));
                    std::mem::forget(drm);
                    Ok(())
                }
                Err(error) => match drm.shutdown() {
                    Ok(()) => Err(error),
                    Err(shutdown) => Err(format!("{error}; {shutdown}")),
                },
            }
        })
        .map_err(|error| format!("could not start rung-20 sensor DRM thread: {error}"))?
        .join()
        .map_err(|_| "rung-20 sensor DRM thread panicked".to_owned())?
}

#[cfg(not(target_os = "linux"))]
fn run_drm_threaded(
    _node: &str,
    _profile: &str,
    _capture_dir: Option<&str>,
    _hold_seconds: u64,
    _stage0_noncredit: bool,
) -> Result<()> {
    Err("Linux DRM mode is unavailable on this target".into())
}

#[cfg(not(target_os = "linux"))]
fn run_drm_camera_frame_threaded(
    _node: &str,
    _profile: &str,
    _rgba_path: &str,
    _width: &str,
    _height: &str,
) -> Result<()> {
    Err("Linux DRM camera-frame mode is unavailable on this target".into())
}

#[cfg(not(target_os = "linux"))]
fn run_drm_camera_live_threaded(_node: &str, _profile: &str, _seconds: u64) -> Result<()> {
    Err("Linux DRM live-camera mode is unavailable on this target".into())
}

#[cfg(not(target_os = "linux"))]
fn run_drm_rung20_sensors_threaded(_node: &str, _profile: &str, _phase_seconds: u64) -> Result<()> {
    Err("Linux DRM rung-20 sensor mode is unavailable on this target".into())
}

fn run_automated_with_proof(
    drm: Option<&mut dyn DrmFrameProof>,
    stage0_noncredit: bool,
    noncredit_marker: Option<&NoncreditImageMarker>,
) -> Result<()> {
    if stage0_noncredit != noncredit_marker.is_some() {
        return Err("stage0 mode and positive noncredit image marker disagree".into());
    }
    match selected_run_target(stage0_noncredit)? {
        RunTarget::DirectScroll => return run_direct_scroll_with_proof(drm, noncredit_marker),
        RunTarget::TextInput => return run_text_input_with_proof(drm, noncredit_marker),
        RunTarget::Counter => {}
    }
    let descriptors = build_descriptor_set().map_err(|error| error.to_string())?;
    let worker_program = env::current_exe()
        .map_err(|error| format!("cannot identify integration binary: {error}"))?;
    let deadlines = ExternalRootDeadlines::new(
        Duration::from_secs(10),
        Duration::from_secs(10),
        Duration::from_secs(10),
    );
    let (mut exact, initial) = ExternalRootSession::start(ExternalRootSessionConfig {
        worker_program: &worker_program,
        descriptor_bundle: &descriptors.external,
        root: RootKind::RustNative,
        generation: SESSION_A_OWNER.generation.0,
        viewport: ExternalRootViewport::new(WIDTH as f32, HEIGHT as f32),
        deadlines,
    })
    .map_err(|error| format!("Exact producer startup failed: {error}"))?;
    let worker_pid = exact.worker_process_id();
    if worker_pid == std::process::id() {
        return Err(fail_started_exact(
            &mut exact,
            "Exact worker and integration host must be distinct processes".into(),
        ));
    }
    let identity = |pid| {
        if stage0_noncredit {
            stage0_process_identity(pid)
        } else {
            process_identity(pid)
        }
    };
    let host_identity = match identity(std::process::id()) {
        Ok(identity) => identity,
        Err(error) => return Err(fail_started_exact(&mut exact, error)),
    };
    let worker_identity = match identity(worker_pid) {
        Ok(identity) => identity,
        Err(error) => return Err(fail_started_exact(&mut exact, error)),
    };
    if let Err(error) = require_same_executable(&host_identity, &worker_identity) {
        return Err(fail_started_exact(&mut exact, error));
    }

    let mut adapter =
        match ExactAdapter::new(SESSION_A_OWNER, Viewport::new(WIDTH as f32, HEIGHT as f32)) {
            Ok(adapter) => adapter,
            Err(error) => return Err(fail_started_exact(&mut exact, error.to_string())),
        };
    let mut initial_accepted = false;
    let transaction = run_automated_transaction(
        &mut exact,
        &mut adapter,
        initial,
        &mut initial_accepted,
        worker_pid,
        &worker_program,
        &host_identity,
        &worker_identity,
        drm,
        stage0_noncredit,
        noncredit_marker,
    );
    if let Err(error) = transaction {
        // @ref LLP 0147#admitted-pixel-transaction — orderly Close is
        // unavailable until the initial Exact projection is accepted.
        let shutdown = if initial_accepted {
            exact
                .shutdown()
                .map(|_| "orderly shutdown succeeded".to_owned())
                .unwrap_or_else(|shutdown_error| {
                    format!("orderly shutdown attempt failed: {shutdown_error}")
                })
        } else {
            "orderly shutdown is unavailable before initial projection acceptance; targeted Drop/reap follows"
                .to_owned()
        };
        // @ref LLP 0147#admitted-pixel-transaction — every failed
        // transaction terminally removes scene, semantics, routing, pending
        // state, and replay, including a failure before first publication.
        adapter.fail_visible("developer-pixel-transaction-failed");
        let readback = adapter.readback();
        if require_adapter_removed(
            &readback,
            Lifecycle::Poisoned,
            Some("developer-pixel-transaction-failed"),
        )
        .is_err()
        {
            return Err(format!(
                "{error}; {shutdown}; visible-failure cleanup left owner state"
            ));
        }
        return if initial_accepted {
            Err(format!("{error}; {shutdown}; targeted Drop/reap follows"))
        } else {
            Err(format!("{error}; {shutdown}"))
        };
    }
    Ok(())
}

#[cfg(target_os = "linux")]
fn run_direct_scroll_with_proof(
    drm: Option<&mut dyn DrmFrameProof>,
    noncredit_marker: Option<&NoncreditImageMarker>,
) -> Result<()> {
    let marker = noncredit_marker
        .ok_or_else(|| "direct-scroll requires a positive stage0 noncredit marker".to_owned())?;
    let proof =
        drm.ok_or_else(|| "direct-scroll requires the strict DRM presentation path".to_owned())?;
    let text_rasterizer = selected_text_rasterizer()?;
    let text_rasterizer_name = match text_rasterizer {
        TextRasterizer::Fixture5x7 => "fixture-5x7",
        TextRasterizer::ExposureSans => "exposure-sans",
    };
    let proof_every_n = selected_scroll_proof_every_n()?;
    let mut proof_policy = ScrollProofCadencePolicy::new(proof_every_n)?;
    emit_stage0_marker(&format!(
        "text=rasterizer-selected mode={text_rasterizer_name} embedded_font_bytes={}",
        if text_rasterizer == TextRasterizer::ExposureSans {
            EXPOSURE_SANS_EMBEDDED_BYTES
        } else {
            0
        }
    ));
    emit_stage0_marker(&format!(
        "scroll=proof-cadence every_n={proof_every_n} initial=full gesture_start=full interior_every_n=full gesture_end=full"
    ));

    let descriptors = build_descriptor_set().map_err(|error| error.to_string())?;
    let worker_program = env::current_exe()
        .map_err(|error| format!("cannot identify integration binary: {error}"))?;
    let deadlines = ExternalRootDeadlines::new(
        Duration::from_secs(10),
        Duration::from_secs(10),
        Duration::from_secs(10),
    );
    let (mut exact, initial) = ExternalRootSession::start(ExternalRootSessionConfig {
        worker_program: &worker_program,
        descriptor_bundle: &descriptors.external,
        root: RootKind::RustNativeDirectScroll,
        generation: SESSION_A_OWNER.generation.0,
        viewport: ExternalRootViewport::new(WIDTH as f32, HEIGHT as f32),
        deadlines,
    })
    .map_err(|error| format!("Exact direct-scroll startup failed: {error}"))?;
    let worker_pid = exact.worker_process_id();
    if worker_pid == std::process::id() {
        return Err(fail_started_exact(
            &mut exact,
            "Exact worker and integration host must be distinct processes".into(),
        ));
    }
    let host_identity = stage0_process_identity(std::process::id())
        .map_err(|error| fail_started_exact(&mut exact, error))?;
    let worker_identity = stage0_process_identity(worker_pid)
        .map_err(|error| fail_started_exact(&mut exact, error))?;
    require_same_executable(&host_identity, &worker_identity)
        .map_err(|error| fail_started_exact(&mut exact, error))?;

    let mut adapter =
        ScrollAdapter::new(SESSION_A_OWNER, Viewport::new(WIDTH as f32, HEIGHT as f32))
            .map_err(|error| format!("direct-scroll adapter creation failed: {error}"))?;
    let initial_candidate = normalize_scroll_projection(SESSION_A_OWNER, &[], &initial)?;
    if initial_candidate.projection.padding_top != 16.0 + SCROLL_INITIAL_OFFSET
        || initial_candidate.projection.items.len() != SCROLL_ITEM_COUNT
    {
        return Err("direct-scroll Ready projection differs from offset 0 / forty items".into());
    }
    let initial_region = initial_candidate.projection.region_rect;
    let initial_token = adapter
        .stage_initial(initial_candidate.projection, initial_candidate.frames)
        .map_err(|error| format!("direct-scroll initial stage failed: {error}"))?;
    let initial_exact_frame = render_scene_parity(
        adapter
            .staged_scene(&initial_token)
            .ok_or_else(|| "direct-scroll initial staged scene disappeared".to_owned())?,
    )?;
    let mut scroll_renderer = LeanSceneRenderer::new(text_rasterizer);
    let initial_frame = stage0_frame_with_done(&initial_exact_frame, true);
    let initial_started = Instant::now();
    proof.present_and_prove("scroll-ready", &initial_frame)?;
    let mut frame_latencies_ms = vec![initial_started.elapsed().as_secs_f64() * 1000.0];
    let mut proof_full_frames = 1u64;
    let mut proof_flip_only_frames = 0u64;
    emit_stage0_marker(&format!(
        "scroll=frame-latency ms={:.3} proof=full frame=scroll-ready",
        frame_latencies_ms[0]
    ));
    adapter
        .publish(initial_token)
        .map_err(|error| format!("direct-scroll initial publish failed: {error}"))?;
    exact
        .accept_projection(initial.acceptance_token())
        .map_err(|error| format!("direct-scroll initial Exact acceptance failed: {error}"))?;
    emit_stage0_marker(&format!(
        "scroll=armed items={} offset={:.3} region={:.3},{:.3},{:.3},{:.3}",
        SCROLL_ITEM_COUNT,
        SCROLL_INITIAL_OFFSET,
        initial_region.x,
        initial_region.y,
        initial_region.w,
        initial_region.h,
    ));
    emit_stage0_marker(&format!(
        "session=interactive-ready target=direct-scroll wait_seconds={} scale={} done_rect={},{},{},{}",
        STAGE0_ATTENDED_SECONDS,
        STAGE0_PHONE_SCALE,
        STAGE0_DONE_X,
        STAGE0_DONE_Y,
        STAGE0_DONE_WIDTH,
        STAGE0_DONE_HEIGHT,
    ));

    #[allow(unused_mut)]
    let mut touch_path = env::var_os(TOUCH_EVDEV_ENV).map(PathBuf::from);
    if touch_path.is_none() {
        if let Some(expected_name) = env::var_os(TOUCH_EVDEV_NAME_ENV) {
            let expected_name = expected_name
                .to_str()
                .ok_or_else(|| format!("{TOUCH_EVDEV_NAME_ENV} is not valid UTF-8"))?;
            let discovered = discover_evdev_by_name(
                Path::new("/sys/class/input"),
                Path::new("/dev/input"),
                expected_name,
            )
            .map_err(|error| {
                format!("cannot resolve {TOUCH_EVDEV_NAME_ENV}={expected_name:?}: {error}")
            })?;
            emit_stage0_marker(&format!(
                "touch=discovered device_name={} evdev={}",
                compact_marker_text(&discovered.device_name),
                compact_marker_text(&discovered.path.display().to_string()),
            ));
            touch_path = Some(discovered.path);
        }
    }
    let mut touch_stream = touch_path
        .as_ref()
        .map(|path| RealTouchStream::open(path.clone(), Some(proof), &initial_frame))
        .transpose()?;
    let deadline = Instant::now()
        .checked_add(Duration::from_secs(STAGE0_ATTENDED_SECONDS))
        .ok_or_else(|| "direct-scroll attended deadline overflowed".to_owned())?;
    let mut current_external = initial;
    let mut pointer_queue = PointerEventQueue::new();
    let mut coalesced_dropped = 0u64;
    let mut accepted_scroll_events = 0u64;
    let mut accepted_scroll_moves = 0u64;
    let mut missed_scroll_downs = 0u64;
    let mut completion = if touch_stream.is_some() {
        "timeout"
    } else {
        "zero-input"
    };
    // @ref LLP 0034 / LLP 0157#6 — compositor-driven fling + overscroll physics.
    // Velocity is captured from genuine finger Moved samples; on a genuine Up we
    // coast/spring the DISPLAYED offset via a present-time vertical translation
    // (never re-dispatched as authenticated touch — the producer offset stays
    // pinned at the lift position). Overscroll (a drag past a clamp bound) is a
    // logarithmic rubber-band applied as the same present translation.
    let fling_epoch = Instant::now();
    let mut velocity = scroll_physics::VelocityTracker::new();
    let mut drag_prev_y: f64 = 0.0;
    let mut drag_unclamped: f64 = SCROLL_INITIAL_OFFSET;
    let mut drag_over_raw: f64 = 0.0;
    let mut fling_frames_total: u64 = 0;

    while let Some(stream) = touch_stream.as_mut() {
        // Orderly reviewed-bound finish (mirrors the counter loop): the scroll
        // ceiling now scales with the attended window, so reaching it means a
        // genuinely full session, not a mid-drag failure.
        // @ref LLP 0157#6-fling-physics — orderly scroll replay-bound finish.
        if adapter.replay_frames().len() >= MAX_SCROLL_REPLAY_FRAMES {
            completion = "reviewed-replay-bound";
            emit_stage0_marker(&format!(
                "session=reviewed-replay-bound accepted_scroll_events={accepted_scroll_events} replay_frames={} action=orderly-finish",
                adapter.replay_frames().len(),
            ));
            break;
        }
        if pointer_queue.is_empty() {
            let remaining = deadline.saturating_duration_since(Instant::now());
            if remaining.is_zero() {
                break;
            }
            let Some(InputEvent::Pointer(pointer)) = stream.read_pointer(remaining)? else {
                break;
            };
            queue_scroll_pointer(&mut pointer_queue, pointer, &mut coalesced_dropped)?;
            while let Some(pointer) = stream.pop_queued_pointer() {
                queue_scroll_pointer(&mut pointer_queue, pointer, &mut coalesced_dropped)?;
            }
        }
        let Some(pointer) = pointer_queue.pop_front() else {
            continue;
        };
        if pointer.phase == PointerPhase::Down && stage0_done_rect().contains(pointer.x, pointer.y)
        {
            if direct_scroll_done_is_armed(accepted_scroll_moves) {
                completion = "done-button";
                emit_stage0_marker(&format!(
                    "session=done-button accepted_scroll_events={accepted_scroll_events} accepted_scroll_moves={accepted_scroll_moves} missed_scroll_downs={missed_scroll_downs}"
                ));
                break;
            }
            emit_stage0_marker(&format!(
                "session=done-button-ignored reason=no-accepted-scroll-move logical_x={:.3} logical_y={:.3} accepted_scroll_events={accepted_scroll_events} accepted_scroll_moves={accepted_scroll_moves} action=wait-for-authenticated-scroll",
                pointer.x, pointer.y,
            ));
            continue;
        }
        let intent = match adapter.begin_pointer_event(InputEvent::Pointer(pointer)) {
            Ok(intent) => intent,
            Err(AdapterError::NoActionTarget) if pointer.phase == PointerPhase::Down => {
                missed_scroll_downs = missed_scroll_downs
                    .checked_add(1)
                    .ok_or_else(|| "direct-scroll miss count overflowed".to_owned())?;
                emit_stage0_marker(&format!(
                    "touch=miss target=direct-scroll logical_x={:.3} logical_y={:.3} missed_scroll_downs={} action=wait-for-next",
                    pointer.x, pointer.y, missed_scroll_downs,
                ));
                continue;
            }
            Err(AdapterError::UnsupportedInput) => {
                emit_stage0_marker(&format!(
                    "scroll=ignored phase={} reason=no-active-capture action=wait-for-next",
                    pointer_phase_name(pointer.phase),
                ));
                continue;
            }
            Err(error) => return Err(format!("direct-scroll routing failed: {error}")),
        };
        let issued_handler = current_external
            .handler(EXACT_SCROLL_HANDLER_TEST_ID)
            .cloned()
            .ok_or_else(|| "Exact direct-scroll projection omitted its drag handler".to_owned())?;
        if issued_handler.handler_id() != intent.handler().0 {
            return Err("Expose direct-scroll handler differs from Exact-issued handler".into());
        }
        let action_started = Instant::now();
        let exact_dispatch = exact
            .dispatch_action(ExternalRootAction::new_with_payload(
                EXACT_SCROLL_ROOT_ID,
                intent.ownership().generation.0,
                issued_handler,
                intent.correlation_id(),
                json!({
                    "phase": pointer_phase_name(intent.phase()),
                    "y": f64::from(intent.local_y()),
                }),
                Instant::now() + Duration::from_secs(10),
            ))
            .map_err(|error| format!("Exact direct-scroll dispatch failed: {error}"))?;
        let dispatch = NormalizedActionDispatch {
            root_id: exact_dispatch.root_id,
            generation: exact_dispatch.generation,
            test_id: exact_dispatch.test_id,
            handler_id: exact_dispatch.handler_id,
            handler_projection_ordinal: exact_dispatch.handler_projection_ordinal,
            correlation_id: exact_dispatch.correlation_id,
            host_sequence: exact_dispatch.host_sequence,
        };
        adapter
            .mark_dispatched(&intent, dispatch.clone())
            .map_err(|error| format!("direct-scroll dispatch binding failed: {error}"))?;
        let update = exact
            .receive_projection()
            .map_err(|error| format!("Exact direct-scroll update failed: {error}"))?;
        let update_candidate =
            normalize_scroll_projection(SESSION_A_OWNER, adapter.replay_frames(), &update)?;
        let offset = update_candidate.projection.padding_top - 16.0;
        let staged = adapter
            .stage_update(update_candidate.projection, update_candidate.frames)
            .map_err(|error| format!("direct-scroll update stage failed: {error}"))?;
        if staged.receipt().host_sequence != dispatch.host_sequence
            || staged.receipt().acknowledged_host_sequence < dispatch.host_sequence
        {
            return Err("direct-scroll receipt did not acknowledge its host sequence".into());
        }
        let stage_token = staged.into_token();
        let exact_frame = scroll_renderer.render(
            adapter
                .staged_scene(&stage_token)
                .ok_or_else(|| "direct-scroll staged update scene disappeared".to_owned())?,
        );
        let frame = stage0_frame_with_done(&exact_frame, true);
        // Capture the finger sample for release-velocity fitting, and compute
        // the during-drag rubber-band overscroll (present-time translation)
        // when the finger pushes past a producer clamp bound.
        let sample_t = fling_epoch.elapsed().as_secs_f64();
        let mut during_drag_overscroll = 0.0_f64;
        match intent.phase() {
            PointerPhase::Down => {
                velocity.clear();
                velocity.push(f64::from(intent.local_y()), sample_t);
                drag_prev_y = f64::from(intent.local_y());
                drag_unclamped = offset;
                drag_over_raw = 0.0;
            }
            PointerPhase::Moved => {
                velocity.push(f64::from(intent.local_y()), sample_t);
                let delta = f64::from(intent.local_y()) - drag_prev_y;
                drag_prev_y = f64::from(intent.local_y());
                drag_unclamped += delta;
                drag_over_raw = if drag_unclamped > SCROLL_MAX_OFFSET {
                    drag_unclamped - SCROLL_MAX_OFFSET
                } else if drag_unclamped < SCROLL_MIN_OFFSET {
                    drag_unclamped - SCROLL_MIN_OFFSET
                } else {
                    0.0
                };
                during_drag_overscroll = scroll_physics::signed_rubber_band(
                    drag_over_raw,
                    HEIGHT as f64,
                    scroll_physics::RUBBER_BAND_C,
                );
                if drag_over_raw != 0.0 {
                    emit_stage0_marker(&format!(
                        "overscroll=stretch d={during_drag_overscroll:.3} raw={drag_over_raw:.3} edge={}",
                        if drag_over_raw > 0.0 { "max" } else { "min" }
                    ));
                }
            }
            PointerPhase::Up => {}
        }
        let drag_translate_device =
            (during_drag_overscroll * STAGE0_PHONE_SCALE as f64).round() as i32;
        let proof_decision = proof_policy.next(intent.phase())?;
        proof.present_with_cadence_translated(
            &format!("scroll-{}", dispatch.host_sequence),
            &frame,
            proof_decision.cadence,
            drag_translate_device,
        )?;
        match proof_decision.cadence {
            ProofCadence::Full => {
                proof_full_frames = proof_full_frames
                    .checked_add(1)
                    .ok_or_else(|| "direct-scroll full proof total overflowed".to_owned())?;
            }
            ProofCadence::FlipOnlySampled => {
                proof_flip_only_frames = proof_flip_only_frames
                    .checked_add(1)
                    .ok_or_else(|| "direct-scroll flip-only total overflowed".to_owned())?;
            }
        }
        let latency_ms = action_started.elapsed().as_secs_f64() * 1000.0;
        frame_latencies_ms.push(latency_ms);
        emit_stage0_marker(&format!(
            "scroll=frame-latency ms={latency_ms:.3} proof={} gesture_frame={} interior_move={}",
            proof_decision.cadence.marker(),
            proof_decision.gesture_frame,
            proof_decision
                .interior_move
                .map_or_else(|| "none".to_owned(), |value| value.to_string()),
        ));
        let proof_summary = proof_policy.record_presented(proof_decision)?;
        adapter
            .publish(stage_token)
            .map_err(|error| format!("direct-scroll atomic publish failed: {error}"))?;
        exact
            .accept_projection(update.acceptance_token())
            .map_err(|error| format!("direct-scroll Exact acceptance failed: {error}"))?;
        accepted_scroll_events = accepted_scroll_events
            .checked_add(1)
            .ok_or_else(|| "accepted direct-scroll event count overflowed".to_owned())?;
        if intent.phase() == PointerPhase::Moved {
            accepted_scroll_moves = accepted_scroll_moves
                .checked_add(1)
                .ok_or_else(|| "accepted direct-scroll move count overflowed".to_owned())?;
        }
        emit_stage0_marker(&format!(
            "scroll=accepted phase={} host_sequence={} offset={:.3} coalesced_dropped={}",
            pointer_phase_name(intent.phase()),
            dispatch.host_sequence,
            offset,
            coalesced_dropped,
        ));
        if let Some(summary) = proof_summary {
            emit_stage0_marker(&format!(
                "scroll=proof-summary status=complete frames={} interior_moves={} full={} flip_only={} every_n={}",
                summary.frames,
                summary.interior_moves,
                summary.full_frames,
                summary.flip_only_frames,
                proof_every_n,
            ));
        }
        // Genuine finger release -> compositor-driven fling / overscroll spring.
        // These frames are NOT authenticated touch: no dispatch_action, no
        // receipt, no publish -- pure present-time translation of the lift frame.
        if intent.phase() == PointerPhase::Up {
            let release_v = velocity.release_velocity(fling_epoch.elapsed().as_secs_f64());
            let lift = adapter.visible_offset().unwrap_or(offset);
            let released_overscrolled = drag_over_raw != 0.0;
            let mut fling = if released_overscrolled {
                let bound = if drag_over_raw > 0.0 {
                    SCROLL_MAX_OFFSET
                } else {
                    SCROLL_MIN_OFFSET
                };
                let overscroll_now = scroll_physics::signed_rubber_band(
                    drag_over_raw,
                    HEIGHT as f64,
                    scroll_physics::RUBBER_BAND_C,
                );
                emit_stage0_marker("overscroll=spring-back");
                scroll_physics::FlingState::new_spring(
                    overscroll_now,
                    release_v,
                    lift,
                    bound,
                    HEIGHT as f64,
                )
            } else {
                scroll_physics::FlingState::new(
                    release_v,
                    lift,
                    SCROLL_MIN_OFFSET,
                    SCROLL_MAX_OFFSET,
                    HEIGHT as f64,
                )
            };
            if fling.initial_velocity_is_fling() {
                emit_stage0_marker(&format!(
                    "fling=begin v0={release_v:.3} lift={lift:.3} spring_back={released_overscrolled}"
                ));
                let mut prev = Instant::now();
                let mut n: u64 = 0;
                while !fling.is_done() && n < scroll_physics::FLING_MAX_FRAMES as u64 {
                    let now = Instant::now();
                    let dt = (now - prev).as_secs_f64().max(1.0e-4);
                    prev = now;
                    let physics_frame = fling.step(dt);
                    let translate_device =
                        (physics_frame.translate * STAGE0_PHONE_SCALE as f64).round() as i32;
                    proof.present_with_cadence_translated(
                        &format!("fling-{n}"),
                        &frame,
                        ProofCadence::FlipOnlySampled,
                        translate_device,
                    )?;
                    emit_stage0_marker(&format!(
                        "fling=frame n={n} v={:.3} offset={:.3} overscroll={:.3} translate_px={translate_device}",
                        physics_frame.velocity, physics_frame.offset, physics_frame.overscroll,
                    ));
                    n = n.saturating_add(1);
                    fling_frames_total = fling_frames_total.saturating_add(1);
                    let elapsed = now.elapsed();
                    let target =
                        Duration::from_secs_f64(scroll_physics::FLING_TARGET_FRAME_INTERVAL_S);
                    if elapsed < target {
                        thread::sleep(target - elapsed);
                    }
                }
                emit_stage0_marker(&format!(
                    "fling=settle frames={n} distance={:.3} final_offset={:.3}",
                    fling.distance(),
                    fling.step(0.0).offset,
                ));
            }
            drag_over_raw = 0.0;
            velocity.clear();
        }
        coalesced_dropped = 0;
        current_external = update;
    }

    emit_stage0_marker(&format!(
        "scroll=fling-summary total_fling_frames={fling_frames_total}"
    ));
    if let Some(summary) = proof_policy.take_incomplete_summary() {
        emit_stage0_marker(&format!(
            "scroll=proof-summary status=incomplete frames={} interior_moves={} full={} flip_only={} every_n={}",
            summary.frames,
            summary.interior_moves,
            summary.full_frames,
            summary.flip_only_frames,
            proof_every_n,
        ));
    }

    let shutdown = exact
        .shutdown()
        .map_err(|error| format!("Exact direct-scroll shutdown failed: {error}"))?;
    if shutdown.worker_process_id != worker_pid
        || shutdown.acknowledged_host_sequence < shutdown.shutdown_host_sequence
    {
        return Err("direct-scroll shutdown receipt did not acknowledge the worker".into());
    }
    if adapter.is_dragging() {
        adapter
            .cancel_drag_after_external_shutdown()
            .map_err(|error| format!("direct-scroll capture cancellation failed: {error}"))?;
    }
    adapter
        .teardown()
        .map_err(|error| format!("direct-scroll teardown failed: {error}"))?;
    let readback = adapter.readback();
    if readback.lifecycle != Lifecycle::TornDown
        || readback.surface_count != 0
        || readback.semantic_node_count != 0
        || readback.projection_pending
        || readback.action_pending
    {
        return Err("direct-scroll teardown left owner-scoped state behind".into());
    }

    let frames = frame_latencies_ms.len();
    let min_ms = frame_latencies_ms
        .iter()
        .copied()
        .fold(f64::INFINITY, f64::min);
    let max_ms = frame_latencies_ms.iter().copied().fold(0.0, f64::max);
    let mean_ms = frame_latencies_ms.iter().sum::<f64>() / frames as f64;
    let measured_hz = if mean_ms > 0.0 { 1000.0 / mean_ms } else { 0.0 };
    if proof_full_frames
        .checked_add(proof_flip_only_frames)
        .ok_or_else(|| "direct-scroll proof total overflowed".to_owned())?
        != frames as u64
    {
        return Err("direct-scroll latency/proof frame totals diverged".into());
    }
    emit_stage0_marker(&format!(
        "scroll=latency-summary frames={} min_ms={:.3} max_ms={:.3} mean_ms={:.3} measured_hz={:.3} proof_full={} proof_flip_only={} proof_every_n={}",
        frames,
        min_ms,
        max_ms,
        mean_ms,
        measured_hz,
        proof_full_frames,
        proof_flip_only_frames,
        proof_every_n,
    ));
    println!(
        "{}",
        canonical_json(&json!({
            "execution": "stage0-noncredit",
            "format": "exact-direct-scroll-phone-run-v1",
            "identity": "procfs-same-binary",
            "image_class": marker.image_class,
            "status": "passed",
            "session": {
                "accepted_scroll_events": accepted_scroll_events,
                "accepted_scroll_moves": accepted_scroll_moves,
                "attended_completion": completion,
                "coalesced_dropped_pending": coalesced_dropped,
                "done_control": {"label": "DONE", "ownership": "stage0-host-control"},
                "initial_exact_semantics": initial_candidate.exact_semantics,
                "latency": {"frames": frames, "min_ms": min_ms, "max_ms": max_ms, "mean_ms": mean_ms, "measured_hz": measured_hz},
                "missed_scroll_downs": missed_scroll_downs,
                "proof": {"every_n": proof_every_n, "full_frames": proof_full_frames, "flip_only_frames": proof_flip_only_frames},
                "worker_process": process_identity_json(&worker_identity),
                "host_process": process_identity_json(&host_identity),
            }
        }))?
    );
    emit_stage0_marker(&format!(
        "execution=stage0-noncredit result=passed target=direct-scroll accepted_scroll_events={} {}",
        accepted_scroll_events,
        marker.telemetry(),
    ));
    Ok(())
}

#[cfg(target_os = "linux")]
fn run_text_input_with_proof(
    drm: Option<&mut dyn DrmFrameProof>,
    noncredit_marker: Option<&NoncreditImageMarker>,
) -> Result<()> {
    let marker = noncredit_marker
        .ok_or_else(|| "text-input requires a positive stage0 noncredit marker".to_owned())?;
    let proof =
        drm.ok_or_else(|| "text-input requires the strict DRM presentation path".to_owned())?;
    let text_rasterizer = selected_text_rasterizer()?;
    emit_stage0_marker(&format!(
        "text=rasterizer-selected mode={} embedded_font_bytes={}",
        match text_rasterizer {
            TextRasterizer::Fixture5x7 => "fixture-5x7",
            TextRasterizer::ExposureSans => "exposure-sans",
        },
        if text_rasterizer == TextRasterizer::ExposureSans {
            EXPOSURE_SANS_EMBEDDED_BYTES
        } else {
            0
        }
    ));

    let descriptors = build_descriptor_set().map_err(|error| error.to_string())?;
    let worker_program = env::current_exe()
        .map_err(|error| format!("cannot identify integration binary: {error}"))?;
    let deadlines = ExternalRootDeadlines::new(
        Duration::from_secs(10),
        Duration::from_secs(10),
        Duration::from_secs(10),
    );
    let (mut exact, initial) = ExternalRootSession::start(ExternalRootSessionConfig {
        worker_program: &worker_program,
        descriptor_bundle: &descriptors.external,
        root: RootKind::RustNativeTextInput,
        generation: SESSION_A_OWNER.generation.0,
        viewport: ExternalRootViewport::new(WIDTH as f32, HEIGHT as f32),
        deadlines,
    })
    .map_err(|error| format!("Exact text-input startup failed: {error}"))?;
    let worker_pid = exact.worker_process_id();
    if worker_pid == std::process::id() {
        return Err(fail_started_exact(
            &mut exact,
            "Exact worker and integration host must be distinct processes".into(),
        ));
    }
    let host_identity = stage0_process_identity(std::process::id())
        .map_err(|error| fail_started_exact(&mut exact, error))?;
    let worker_identity = stage0_process_identity(worker_pid)
        .map_err(|error| fail_started_exact(&mut exact, error))?;
    require_same_executable(&host_identity, &worker_identity)
        .map_err(|error| fail_started_exact(&mut exact, error))?;

    let mut adapter =
        TextInputAdapter::new(SESSION_A_OWNER, Viewport::new(WIDTH as f32, HEIGHT as f32))
            .map_err(|error| format!("text-input adapter creation failed: {error}"))?;
    let initial_candidate = normalize_text_input_projection(SESSION_A_OWNER, &[], &initial)?;
    let initial_exact_semantics = initial_candidate.exact_semantics.clone();
    let initial_token = adapter
        .stage_initial(initial_candidate.projection, initial_candidate.frames)
        .map_err(|error| format!("text-input initial stage failed: {error}"))?;
    let initial_exact_frame = render_scene_parity(
        adapter
            .staged_scene(&initial_token)
            .ok_or_else(|| "text-input initial staged scene disappeared".to_owned())?,
    )?;
    let initial_frame = stage0_frame_with_done(&initial_exact_frame, true);
    proof.present_and_prove("text-input-ready", &initial_frame)?;
    adapter
        .publish(initial_token)
        .map_err(|error| format!("text-input initial publish failed: {error}"))?;
    exact
        .accept_projection(initial.acceptance_token())
        .map_err(|error| format!("text-input initial Exact acceptance failed: {error}"))?;
    emit_stage0_marker(&format!(
        "text-input=armed field_rect=16,48,288,48 value_length=0 focused=0 keyboard=hidden caret=hidden frame_sha256={}",
        initial_frame.sha256_hex(),
    ));
    emit_stage0_marker(&format!(
        "session=interactive-ready target=text-input wait_seconds={} scale={} done_rect={},{},{},{} required=focus,3-inserts,1-delete,nonempty-final",
        STAGE0_ATTENDED_SECONDS,
        STAGE0_PHONE_SCALE,
        STAGE0_DONE_X,
        STAGE0_DONE_Y,
        STAGE0_DONE_WIDTH,
        STAGE0_DONE_HEIGHT,
    ));

    let mut touch_path = env::var_os(TOUCH_EVDEV_ENV).map(PathBuf::from);
    if touch_path.is_none() {
        if let Some(expected_name) = env::var_os(TOUCH_EVDEV_NAME_ENV) {
            let expected_name = expected_name
                .to_str()
                .ok_or_else(|| format!("{TOUCH_EVDEV_NAME_ENV} is not valid UTF-8"))?;
            let discovered = discover_evdev_by_name(
                Path::new("/sys/class/input"),
                Path::new("/dev/input"),
                expected_name,
            )
            .map_err(|error| {
                format!("cannot resolve {TOUCH_EVDEV_NAME_ENV}={expected_name:?}: {error}")
            })?;
            emit_stage0_marker(&format!(
                "touch=discovered device_name={} evdev={}",
                compact_marker_text(&discovered.device_name),
                compact_marker_text(&discovered.path.display().to_string()),
            ));
            touch_path = Some(discovered.path);
        }
    }
    let touch_path = touch_path.ok_or_else(|| {
        "text-input requires EXPOSE_TOUCH_EVDEV or EXPOSE_TOUCH_EVDEV_NAME".to_owned()
    })?;
    let mut touch = RealTouchStream::open(touch_path, Some(proof), &initial_frame)?;
    let deadline = Instant::now()
        .checked_add(Duration::from_secs(STAGE0_ATTENDED_SECONDS))
        .ok_or_else(|| "text-input attended deadline overflowed".to_owned())?;
    let mut current_external = initial;
    let mut focused = false;
    let mut insertions = 0u64;
    let mut deletions = 0u64;
    let mut accepted_actions = 0u64;
    let mut ignored_events = 0u64;
    let completion;

    loop {
        if adapter.replay_frames().len() >= MAX_REPLAY_FRAMES {
            return Err("text-input reached its replay bound before attended completion".into());
        }
        let remaining = deadline.saturating_duration_since(Instant::now());
        if remaining.is_zero() {
            return Err(format!(
                "text-input attended session timed out: focused={focused} insertions={insertions} deletions={deletions} value={:?}",
                adapter.value()
            ));
        }
        let Some(InputEvent::Pointer(pointer)) = touch.read_pointer(remaining)? else {
            return Err(format!(
                "text-input attended session timed out: focused={focused} insertions={insertions} deletions={deletions} value={:?}",
                adapter.value()
            ));
        };
        if pointer.phase == PointerPhase::Down && stage0_done_rect().contains(pointer.x, pointer.y)
        {
            let final_value = adapter.value().unwrap_or_default();
            if !focused || insertions < 3 || deletions == 0 || final_value.is_empty() {
                return Err(format!(
                    "text-input DONE was tapped before the rung was complete: focused={focused} insertions={insertions} deletions={deletions} value={final_value:?}"
                ));
            }
            completion = "done-button";
            emit_stage0_marker(&format!(
                "session=done-button target=text-input focused=1 insertions={insertions} deletions={deletions} final_value={} accepted_actions={accepted_actions}",
                compact_marker_text(final_value),
            ));
            break;
        }
        let intent = match adapter.begin_pointer_event(InputEvent::Pointer(pointer)) {
            Ok(intent) => intent,
            Err(AdapterError::NoActionTarget | AdapterError::UnsupportedInput) => {
                ignored_events = ignored_events
                    .checked_add(1)
                    .ok_or_else(|| "text-input ignored-event count overflowed".to_owned())?;
                continue;
            }
            Err(error) => return Err(format!("text-input routing failed: {error}")),
        };
        let (handler_key, edit_name) = match intent.edit() {
            TextInputEdit::Focus => (EXACT_TEXT_INPUT_FOCUS_HANDLER_KEY, "focus"),
            TextInputEdit::Insert(character) => {
                emit_stage0_marker(&format!(
                    "text-input=key-intent edit=insert character={character} next_length={} correlation_id={}",
                    intent.next_value().len(),
                    intent.correlation_id(),
                ));
                (EXACT_TEXT_INPUT_CHANGE_HANDLER_KEY, "insert")
            }
            TextInputEdit::Delete => {
                emit_stage0_marker(&format!(
                    "text-input=key-intent edit=delete next_length={} correlation_id={}",
                    intent.next_value().len(),
                    intent.correlation_id(),
                ));
                (EXACT_TEXT_INPUT_CHANGE_HANDLER_KEY, "delete")
            }
        };
        if intent.edit() == TextInputEdit::Focus {
            emit_stage0_marker(&format!(
                "text-input=focus-intent correlation_id={}",
                intent.correlation_id(),
            ));
        }
        let issued_handler = current_external
            .handler(handler_key)
            .cloned()
            .ok_or_else(|| format!("Exact text-input projection omitted {handler_key}"))?;
        if issued_handler.handler_id() != intent.handler().0 {
            return Err("Expose text-input handler differs from Exact-issued handler".into());
        }
        let action = match intent.edit() {
            TextInputEdit::Focus => ExternalRootAction::new(
                EXACT_TEXT_INPUT_ROOT_ID,
                intent.ownership().generation.0,
                issued_handler,
                intent.correlation_id(),
                Instant::now() + Duration::from_secs(10),
            ),
            TextInputEdit::Insert(_) | TextInputEdit::Delete => {
                ExternalRootAction::new_with_payload(
                    EXACT_TEXT_INPUT_ROOT_ID,
                    intent.ownership().generation.0,
                    issued_handler,
                    intent.correlation_id(),
                    json!({"value": intent.next_value()}),
                    Instant::now() + Duration::from_secs(10),
                )
            }
        };
        let exact_dispatch = exact
            .dispatch_action(action)
            .map_err(|error| format!("Exact text-input dispatch failed: {error}"))?;
        let dispatch = NormalizedActionDispatch {
            root_id: exact_dispatch.root_id,
            generation: exact_dispatch.generation,
            test_id: exact_dispatch.test_id,
            handler_id: exact_dispatch.handler_id,
            handler_projection_ordinal: exact_dispatch.handler_projection_ordinal,
            correlation_id: exact_dispatch.correlation_id,
            host_sequence: exact_dispatch.host_sequence,
        };
        adapter
            .mark_dispatched(&intent, dispatch.clone())
            .map_err(|error| format!("text-input dispatch binding failed: {error}"))?;
        let update = exact
            .receive_projection()
            .map_err(|error| format!("Exact text-input update failed: {error}"))?;
        let candidate =
            normalize_text_input_projection(SESSION_A_OWNER, adapter.replay_frames(), &update)?;
        let staged = adapter
            .stage_update(candidate.projection, candidate.frames)
            .map_err(|error| format!("text-input update stage failed: {error}"))?;
        if staged.receipt().host_sequence != dispatch.host_sequence
            || staged.receipt().acknowledged_host_sequence < dispatch.host_sequence
        {
            return Err("text-input receipt did not acknowledge its host sequence".into());
        }
        let acknowledged_host_sequence = staged.receipt().acknowledged_host_sequence;
        let stage_token = staged.into_token();
        let exact_frame = render_scene_parity(
            adapter
                .staged_scene(&stage_token)
                .ok_or_else(|| "text-input staged update scene disappeared".to_owned())?,
        )?;
        let frame = stage0_frame_with_done(&exact_frame, true);
        proof.present_and_prove(&format!("text-input-{}", dispatch.host_sequence), &frame)?;
        adapter
            .publish(stage_token)
            .map_err(|error| format!("text-input atomic publish failed: {error}"))?;
        exact
            .accept_projection(update.acceptance_token())
            .map_err(|error| format!("text-input Exact acceptance failed: {error}"))?;
        accepted_actions = accepted_actions
            .checked_add(1)
            .ok_or_else(|| "text-input accepted-action count overflowed".to_owned())?;
        match intent.edit() {
            TextInputEdit::Focus => focused = true,
            TextInputEdit::Insert(_) => {
                insertions = insertions
                    .checked_add(1)
                    .ok_or_else(|| "text-input insertion count overflowed".to_owned())?;
            }
            TextInputEdit::Delete => {
                deletions = deletions
                    .checked_add(1)
                    .ok_or_else(|| "text-input deletion count overflowed".to_owned())?;
            }
        }
        emit_stage0_marker(&format!(
            "text-input=accepted edit={edit_name} host_sequence={} acknowledged_host_sequence={} value={} value_length={} focused={} keyboard={} caret=visible caret_index={} frame_sha256={}",
            dispatch.host_sequence,
            acknowledged_host_sequence,
            compact_marker_text(adapter.value().unwrap_or_default()),
            adapter.value().unwrap_or_default().len(),
            u8::from(adapter.focused()),
            if adapter.readback().keyboard_visible { "shown" } else { "hidden" },
            adapter.value().unwrap_or_default().len(),
            frame.sha256_hex(),
        ));
        current_external = update;
    }

    let final_value = adapter.value().unwrap_or_default().to_owned();
    let shutdown = exact
        .shutdown()
        .map_err(|error| format!("Exact text-input shutdown failed: {error}"))?;
    if shutdown.worker_process_id != worker_pid
        || shutdown.acknowledged_host_sequence < shutdown.shutdown_host_sequence
    {
        return Err("text-input shutdown receipt did not acknowledge the worker".into());
    }
    adapter
        .teardown()
        .map_err(|error| format!("text-input teardown failed: {error}"))?;
    let readback = adapter.readback();
    if readback.lifecycle != Lifecycle::TornDown
        || readback.surface_count != 0
        || readback.semantic_node_count != 0
        || readback.projection_pending
        || readback.action_pending
    {
        return Err("text-input teardown left owner-scoped state behind".into());
    }
    println!(
        "{}",
        canonical_json(&json!({
            "execution": "stage0-noncredit",
            "format": "exact-text-input-phone-run-v1",
            "identity": "procfs-same-binary",
            "image_class": marker.image_class,
            "status": "passed",
            "session": {
                "accepted_actions": accepted_actions,
                "attended_completion": completion,
                "deletions": deletions,
                "final_value": final_value,
                "focused": focused,
                "ignored_pointer_events": ignored_events,
                "initial_exact_semantics": initial_exact_semantics,
                "insertions": insertions,
                "keyboard_surface": "stage0-host-privileged",
                "worker_process": process_identity_json(&worker_identity),
                "host_process": process_identity_json(&host_identity),
            }
        }))?
    );
    emit_stage0_marker(&format!(
        "execution=stage0-noncredit result=passed target=text-input accepted_actions={accepted_actions} insertions={insertions} deletions={deletions} final_value={} {}",
        compact_marker_text(&final_value),
        marker.telemetry(),
    ));
    Ok(())
}

#[cfg(not(target_os = "linux"))]
fn run_text_input_with_proof(
    _drm: Option<&mut dyn DrmFrameProof>,
    _noncredit_marker: Option<&NoncreditImageMarker>,
) -> Result<()> {
    Err("text-input stage0 target is available only on Linux".into())
}

#[cfg(not(target_os = "linux"))]
fn run_direct_scroll_with_proof(
    _drm: Option<&mut dyn DrmFrameProof>,
    _noncredit_marker: Option<&NoncreditImageMarker>,
) -> Result<()> {
    Err("direct-scroll stage0 target is available only on Linux".into())
}

fn queue_scroll_pointer(
    queue: &mut PointerEventQueue,
    pointer: PointerEvent,
    coalesced_dropped: &mut u64,
) -> Result<()> {
    let before = queue.len();
    queue.push(pointer);
    if pointer.phase == PointerPhase::Moved && queue.len() == before {
        *coalesced_dropped = coalesced_dropped
            .checked_add(1)
            .ok_or_else(|| "direct-scroll coalesced count overflowed".to_owned())?;
    }
    Ok(())
}

fn fail_started_exact(_exact: &mut ExternalRootSession, error: String) -> String {
    // ExternalRootSession rejects orderly Close until its initial projection
    // has been accepted. Every caller of this helper is still before that
    // edge, so report the state honestly and let its PID-targeted Drop reap
    // the worker instead of making a knowingly invalid shutdown request.
    format!(
        "{error}; orderly shutdown is unavailable before initial projection acceptance; targeted Drop/reap follows"
    )
}

#[cfg(not(target_env = "musl"))]
fn run_window(run_nonce: &str) -> Result<()> {
    let (mut producer, started) = ProducerThread::start(SESSION_B_OWNER)?;
    if started.worker_pid == std::process::id() {
        return Err(fail_started_producer(
            &mut producer,
            "Exact worker and attended host must be distinct processes".into(),
        ));
    }
    let host_identity = match process_identity(std::process::id()) {
        Ok(identity) => identity,
        Err(error) => return Err(fail_started_producer(&mut producer, error)),
    };
    let worker_identity = match process_identity(started.worker_pid) {
        Ok(identity) => identity,
        Err(error) => return Err(fail_started_producer(&mut producer, error)),
    };
    if let Err(error) = require_same_executable(&host_identity, &worker_identity) {
        return Err(fail_started_producer(&mut producer, error));
    }
    let mut adapter =
        match ExactAdapter::new(SESSION_B_OWNER, Viewport::new(WIDTH as f32, HEIGHT as f32)) {
            Ok(adapter) => adapter,
            Err(error) => return Err(fail_started_producer(&mut producer, error.to_string())),
        };
    let result = run_window_transaction(
        &mut producer,
        &mut adapter,
        started.candidate,
        started.worker_pid,
        run_nonce,
        &host_identity,
        &worker_identity,
    );
    if let Err(error) = result {
        let shutdown = producer
            .shutdown()
            .map(|_| "orderly shutdown succeeded".to_owned())
            .unwrap_or_else(|shutdown_error| {
                format!("orderly shutdown attempt failed: {shutdown_error}")
            });
        // @ref LLP 0147#admitted-pixel-transaction — failed window
        // transactions are terminal even when they stop before publication.
        adapter.fail_visible("attended-pixel-transaction-failed");
        let readback = adapter.readback();
        if require_adapter_removed(
            &readback,
            Lifecycle::Poisoned,
            Some("attended-pixel-transaction-failed"),
        )
        .is_err()
        {
            return Err(format!(
                "{error}; {shutdown}; visible-failure cleanup left owner state"
            ));
        }
        return Err(format!("{error}; {shutdown}; targeted Drop/reap follows"));
    }
    Ok(())
}

fn fail_started_producer(producer: &mut ProducerThread, error: String) -> String {
    let shutdown = producer
        .shutdown()
        .map(|_| "orderly shutdown succeeded".to_owned())
        .unwrap_or_else(|shutdown_error| {
            format!("orderly shutdown attempt failed: {shutdown_error}")
        });
    format!("{error}; {shutdown}; targeted Drop/reap follows")
}

fn require_adapter_removed(
    readback: &AdapterReadback,
    lifecycle: Lifecycle,
    poison_reason: Option<&'static str>,
) -> Result<()> {
    // @ref LLP 0147#evidence-packet — an owner-removal claim is joined to
    // every public lifecycle/readback dimension, not inferred from counts.
    if readback.lifecycle != lifecycle
        || readback.visible_state.is_some()
        || readback.surface_count != 0
        || readback.semantic_node_count != 0
        || readback.handler_count != 0
        || readback.focused_surface.is_some()
        || readback.focused_semantic_node.is_some()
        || readback.replay.frames != 0
        || readback.replay.bytes != 0
        || readback.projection_pending
        || readback.action_pending
        || readback.poison_reason != poison_reason
    {
        return Err(format!(
            "Expose adapter removal readback differs from the terminal contract: {readback:?}"
        ));
    }
    Ok(())
}

#[cfg(not(target_env = "musl"))]
fn run_window_transaction(
    producer: &mut ProducerThread,
    adapter: &mut ExactAdapter,
    initial: Candidate,
    worker_pid: u32,
    run_nonce: &str,
    host_identity: &ProcessIdentity,
    worker_identity: &ProcessIdentity,
) -> Result<()> {
    if initial.projection.ownership != SESSION_B_OWNER
        || initial.projection.state != CounterState::Count0
    {
        return Err("attended initial projection crossed session identity or state".into());
    }
    let initial_projection_identity = initial.projection_identity.clone();
    let initial_exact_semantics = initial.exact_semantics.clone();
    let button_rect = initial.button_rect;
    let initial_token = adapter
        .stage_initial(initial.projection, initial.frames)
        .map_err(|error| format!("attended initial private stage failed: {error}"))?;
    adapter
        .publish(initial_token)
        .map_err(|error| format!("attended initial publication failed: {error}"))?;
    producer.accept()?;
    let initial_semantics = adapter
        .visible_semantics()
        .ok_or_else(|| "initial attended semantics are absent".to_owned())?
        .dump();
    if !initial_semantics.contains("Count: 0") {
        return Err("initial attended semantics do not contain Count: 0".into());
    }

    // OS presentation follows both atomic Expose publication and the
    // process-local Exact acceptance barrier.
    let mut backend = WindowBackend::with_text_rasterizer(selected_text_rasterizer()?);
    let initial_frame = backend.render(
        adapter
            .visible_scene()
            .ok_or_else(|| "initial attended scene is absent".to_owned())?,
        WIDTH,
        HEIGHT,
    );
    let initial_hash = initial_frame.sha256_hex();
    let window_title = format!("Expose · Exact Developer Pixel Proof · {run_nonce}");
    let mut window = HostWindow::new(&window_title, WIDTH, HEIGHT)
        .map_err(|error| format!("attended window creation failed: {error}"))?;
    window
        .present(&initial_frame)
        .map_err(|error| format!("initial attended presentation failed: {error}"))?;
    emit_window_checkpoint(
        "initial-count-0-visible",
        run_nonce,
        &window_title,
        &initial_hash,
        &initial_projection_identity,
        None,
        (host_identity, worker_identity),
    )?;

    let mut activated = false;
    let mut updated_frame = None;
    let mut updated_projection_identity = None;
    let mut updated_exact_semantics = None;
    let mut updated_semantics = None;
    let mut action_receipt = None;
    while window.is_open() {
        let frame = updated_frame.as_ref().unwrap_or(&initial_frame);
        window
            .present(frame)
            .map_err(|error| format!("attended presentation failed: {error}"))?;
        for event in window.input_events() {
            let pointer = match event {
                InputEvent::Pointer(pointer)
                    if !activated
                        && pointer.phase == PointerPhase::Down
                        && button_rect.contains(pointer.x, pointer.y) =>
                {
                    pointer
                }
                _ => continue,
            };
            let intent = adapter
                .begin_pointer_activation(InputEvent::Pointer(pointer))
                .map_err(|error| format!("native pointer routing failed: {error}"))?;
            let dispatch = producer.dispatch(
                EXACT_COUNTER_ROOT_ID,
                intent.ownership().generation.0,
                intent.handler().0,
                intent.correlation_id(),
            )?;
            adapter
                .mark_dispatched(&intent, dispatch)
                .map_err(|error| format!("native dispatch binding failed: {error}"))?;
            let update = producer.receive()?;
            if update.projection.ownership != SESSION_B_OWNER
                || update.projection.state != CounterState::Count1
            {
                return Err("attended update crossed session identity or state".into());
            }
            let update_identity = update.projection_identity.clone();
            let update_exact_semantics = update.exact_semantics.clone();
            let staged = adapter
                .stage_update(update.projection, update.frames)
                .map_err(|error| format!("attended receipt-gated update failed: {error}"))?;
            let receipt = staged.receipt().clone();
            let receipt_identity = action_receipt_json(&receipt);
            adapter
                .publish(staged.into_token())
                .map_err(|error| format!("attended update publication failed: {error}"))?;
            producer.accept()?;
            let next_semantics = adapter
                .visible_semantics()
                .ok_or_else(|| "updated attended semantics are absent".to_owned())?
                .dump();
            if !next_semantics.contains("Count: 1") {
                return Err("updated attended semantics do not contain Count: 1".into());
            }
            let next = backend.render(
                adapter
                    .visible_scene()
                    .ok_or_else(|| "updated attended scene is absent".to_owned())?,
                WIDTH,
                HEIGHT,
            );
            if next.sha256_hex() == initial_hash {
                return Err("attended Count:1 pixels equal Count:0 pixels".into());
            }
            window
                .present(&next)
                .map_err(|error| format!("updated attended presentation failed: {error}"))?;
            emit_window_checkpoint(
                "updated-count-1-visible",
                run_nonce,
                &window_title,
                &next.sha256_hex(),
                &update_identity,
                Some(&receipt_identity),
                (host_identity, worker_identity),
            )?;
            updated_frame = Some(next);
            updated_projection_identity = Some(update_identity);
            updated_exact_semantics = Some(update_exact_semantics);
            updated_semantics = Some(next_semantics);
            action_receipt = Some(receipt);
            activated = true;
        }
    }
    if !activated {
        return Err("attended window closed before the native button activation".into());
    }
    let receipt = action_receipt.ok_or_else(|| "attended action receipt is absent".to_owned())?;
    let update_hash = updated_frame
        .as_ref()
        .ok_or_else(|| "attended updated frame is absent".to_owned())?
        .sha256_hex();
    let update_projection_identity = updated_projection_identity
        .ok_or_else(|| "attended updated projection identity is absent".to_owned())?;
    let update_exact_semantics = updated_exact_semantics
        .ok_or_else(|| "attended updated Exact semantics are absent".to_owned())?;
    let update_semantics = updated_semantics
        .ok_or_else(|| "attended updated semantics identity is absent".to_owned())?;
    drop(window);

    let shutdown = producer.shutdown()?;
    if shutdown.worker_process_id != worker_pid
        || shutdown.acknowledged_host_sequence < shutdown.shutdown_host_sequence
    {
        return Err("attended Exact shutdown receipt is inconsistent".into());
    }
    let teardown = adapter
        .teardown()
        .map_err(|error| format!("attended Expose teardown failed: {error}"))?;
    if teardown.ownership != SESSION_B_OWNER
        || require_adapter_removed(&teardown.final_readback, Lifecycle::TornDown, None).is_err()
    {
        return Err("attended teardown left owner-scoped state behind".into());
    }

    let report = json!({
        "complete_exec_set_observed": false,
        "complete_read_set_observed": false,
        "evidence_class": "DeveloperPixelProof",
        "format": "exact-developer-pixel-proof-v1",
        "llp_0143_credited_admission": false,
        "pinned_real_producer_host_credit": false,
        "retroactive_credit_permitted": false,
        "session": {
            "action_receipt": action_receipt_json(&receipt),
            "host_process": process_identity_json(host_identity),
            "initial_exact_semantics": initial_exact_semantics,
            "initial_expose_semantics_sha256": hex_digest(Sha256::digest(initial_semantics.as_bytes())),
            "initial_frame_sha256": initial_hash,
            "initial_projection": initial_projection_identity,
            "initial_semantics": initial_semantics,
            "human_readability_observed": false,
            "name": "DeveloperUbuntuPixelObservation",
            "native_pointer_activation": true,
            "run_nonce": run_nonce,
            "teardown": {
                "acknowledged_host_sequence": shutdown.acknowledged_host_sequence,
                "close_authenticated": true,
                "close_producer_sequence": shutdown.close_producer_sequence,
                "eof_observed": true,
                "exit_success": true,
                "final_handler_count": teardown.final_readback.handler_count,
                "final_replay_frames": teardown.final_readback.replay.frames,
                "final_semantic_node_count": teardown.final_readback.semantic_node_count,
                "final_surface_count": teardown.final_readback.surface_count,
                "owner_removed": true,
                "shutdown_acknowledged": true,
                "shutdown_host_sequence": shutdown.shutdown_host_sequence,
                "worker_reaped": true,
                "window_closed": true,
                "window_closed_after_update": true
            },
            "update_frame_sha256": update_hash,
            "update_exact_semantics": update_exact_semantics,
            "update_expose_semantics_sha256": hex_digest(Sha256::digest(update_semantics.as_bytes())),
            "update_projection": update_projection_identity,
            "update_semantics": update_semantics,
            "worker_process": process_identity_json(worker_identity)
        },
        "status": "passed"
    });
    println!("{}", canonical_json(&report)?);
    Ok(())
}

#[cfg(not(target_env = "musl"))]
fn emit_window_checkpoint(
    checkpoint: &str,
    run_nonce: &str,
    window_title: &str,
    frame_sha256: &str,
    projection_identity: &Value,
    action_receipt: Option<&Value>,
    process_identities: (&ProcessIdentity, &ProcessIdentity),
) -> Result<()> {
    // @ref LLP 0147#attended-ubuntu-pixel-observation — flushed checkpoints
    // let the outside controller bind captures while the nonce-named window
    // remains live; they make no claim about human readability.
    let (host_identity, worker_identity) = process_identities;
    let value = json!({
        "checkpoint": checkpoint,
        "complete_exec_set_observed": false,
        "complete_read_set_observed": false,
        "evidence_class": "DeveloperPixelProof",
        "format": "exact-developer-pixel-proof-checkpoint-v1",
        "frame_sha256": frame_sha256,
        "host_process": process_identity_json(host_identity),
        "human_readability_observed": false,
        "llp_0143_credited_admission": false,
        "pinned_real_producer_host_credit": false,
        "projection": projection_identity,
        "action_receipt": action_receipt,
        "retroactive_credit_permitted": false,
        "run_nonce": run_nonce,
        "window_title": window_title,
        "worker_process": process_identity_json(worker_identity)
    });
    let line = canonical_json(&value)?;
    let mut stdout = io::stdout().lock();
    writeln!(stdout, "{line}").map_err(|error| format!("checkpoint write failed: {error}"))?;
    stdout
        .flush()
        .map_err(|error| format!("checkpoint flush failed: {error}"))
}

fn action_receipt_json(receipt: &ActionReceipt) -> Value {
    json!({
        "acknowledged_host_sequence": receipt.acknowledged_host_sequence,
        "correlation_id": receipt.correlation_id.as_str(),
        "generation": receipt.generation,
        "handler_id": receipt.handler_id,
        "handler_projection_ordinal": receipt.handler_projection_ordinal,
        "host_sequence": receipt.host_sequence,
        "input_sequence": receipt.input_sequence.0,
        "observation_producer_sequence": receipt.observation_producer_sequence,
        "ownership": {
            "app_owner_id": receipt.ownership.app.0,
            "generation": receipt.ownership.generation.0,
            "root_id": receipt.ownership.root.0,
            "surface_id": receipt.ownership.surface.0
        },
        "root_id": receipt.root_id.as_str(),
        "source": match receipt.source {
            ActivationSource::Pointer => "pointer",
            ActivationSource::Semantic => "semantic",
        },
        "terminal_producer_sequence": receipt.terminal_producer_sequence,
        "test_id": receipt.test_id.as_str()
    })
}

fn run_automated_transaction(
    exact: &mut ExternalRootSession,
    adapter: &mut ExactAdapter,
    initial: ExternalRootProjection,
    initial_accepted: &mut bool,
    worker_pid: u32,
    worker_program: &PathBuf,
    host_identity: &ProcessIdentity,
    worker_identity: &ProcessIdentity,
    mut drm: Option<&mut dyn DrmFrameProof>,
    stage0_noncredit: bool,
    noncredit_marker: Option<&NoncreditImageMarker>,
) -> Result<()> {
    let text_rasterizer = selected_text_rasterizer()?;
    let text_rasterizer_name = match text_rasterizer {
        TextRasterizer::Fixture5x7 => "fixture-5x7",
        TextRasterizer::ExposureSans => "exposure-sans",
    };
    if stage0_noncredit {
        emit_stage0_marker(&format!(
            "text=rasterizer-selected mode={text_rasterizer_name} embedded_font_bytes={}",
            if text_rasterizer == TextRasterizer::ExposureSans {
                EXPOSURE_SANS_EMBEDDED_BYTES
            } else {
                0
            },
        ));
    }
    let mut haptic = Stage0Haptic::prepare(stage0_noncredit)?;
    let mut glyph = Stage0Glyph::prepare(stage0_noncredit)?;
    let mut marker = Stage0Marker::prepare(stage0_noncredit)?;
    #[cfg(target_os = "linux")]
    let suspend_mode = Stage0SuspendMode::from_environment(stage0_noncredit)?;
    #[cfg(target_os = "linux")]
    let usb_link_policy = NSilverUsbLinkPolicy::from_image(suspend_mode)?;
    let mut suspend_report: Option<Value> = None;
    let initial_history = Vec::new();
    let initial_candidate = normalize_projection(SESSION_A_OWNER, &initial_history, &initial)?;
    if initial_candidate.projection.ownership != SESSION_A_OWNER
        || initial_candidate.projection.state != CounterState::Count0
    {
        return Err("automated initial projection crossed session identity or state".into());
    }
    let initial_projection_identity = initial_candidate.projection_identity.clone();
    let initial_exact_semantics = initial_candidate.exact_semantics.clone();
    let initial_token = adapter
        .stage_initial(
            initial_candidate.projection,
            initial_candidate.frames.clone(),
        )
        .map_err(|error| format!("initial private stage failed: {error}"))?;

    // @ref LLP 0147#admitted-pixel-transaction — Expose publishes first;
    // only then may the process-local Exact acceptance token be consumed.
    adapter
        .publish(initial_token)
        .map_err(|error| format!("initial atomic publication failed: {error}"))?;
    exact
        .accept_projection(initial.acceptance_token())
        .map_err(|error| format!("initial Exact acceptance failed: {error}"))?;
    *initial_accepted = true;

    let initial_exact_frame = require_backend_parity_frame(adapter)?;
    let initial_hash = initial_exact_frame.sha256_hex();
    let initial_frame = stage0_frame_with_done(&initial_exact_frame, stage0_noncredit);
    if let Some(proof) = drm.as_deref_mut() {
        proof.present_and_prove("count-0", &initial_frame)?;
    }
    let semantics_initial = adapter
        .visible_semantics()
        .ok_or_else(|| "initial semantics disappeared after publication".to_owned())?
        .dump();

    #[allow(unused_mut)]
    let mut touch_path = env::var_os(TOUCH_EVDEV_ENV).map(PathBuf::from);
    #[cfg(target_os = "linux")]
    if touch_path.is_none() {
        if let Some(expected_name) = env::var_os(TOUCH_EVDEV_NAME_ENV) {
            let expected_name = expected_name
                .to_str()
                .ok_or_else(|| format!("{TOUCH_EVDEV_NAME_ENV} is not valid UTF-8"))?;
            let discovered = discover_evdev_by_name(
                Path::new("/sys/class/input"),
                Path::new("/dev/input"),
                expected_name,
            )
            .map_err(|error| {
                format!("cannot resolve {TOUCH_EVDEV_NAME_ENV}={expected_name:?}: {error}")
            })?;
            emit_stage0_marker(&format!(
                "touch=discovered device_name={} evdev={}",
                compact_marker_text(&discovered.device_name),
                compact_marker_text(&discovered.path.display().to_string()),
            ));
            touch_path = Some(discovered.path);
        }
    }
    let real_touch = touch_path.is_some();
    #[cfg(target_os = "linux")]
    let wait_seconds = if stage0_noncredit {
        STAGE0_ATTENDED_SECONDS
    } else {
        touch_wait_seconds()?
    };
    #[cfg(not(target_os = "linux"))]
    let wait_seconds = STAGE0_ATTENDED_SECONDS;
    #[allow(unused_mut)]
    let mut deadline = Instant::now()
        .checked_add(Duration::from_secs(wait_seconds))
        .ok_or_else(|| "attended session deadline overflowed".to_owned())?;
    if stage0_noncredit {
        emit_stage0_marker(&format!(
            "session=initial-frame-ready wait_seconds={wait_seconds} scale={STAGE0_PHONE_SCALE} done_rect={STAGE0_DONE_X},{STAGE0_DONE_Y},{STAGE0_DONE_WIDTH},{STAGE0_DONE_HEIGHT}"
        ));
    }

    let mut current_external = initial;
    let mut current_frame = initial_frame;
    let mut current_button = initial_candidate.button_rect;
    #[cfg(target_os = "linux")]
    let mut touch_stream = touch_path
        .as_ref()
        .map(|path| RealTouchStream::open(path.clone(), drm.as_deref(), &current_frame))
        .transpose()?;

    #[cfg(target_os = "linux")]
    if let Some(off_seconds) = suspend_mode.off_seconds() {
        if suspend_mode.uses_system_freeze() {
            match usb_link_policy {
                NSilverUsbLinkPolicy::AttendedPhysical => {
                    wait_for_n_silver_disconnect_confirmation(
                        touch_stream.as_mut().ok_or_else(|| {
                            "suspend/wake requires an opened real-touch reader".to_owned()
                        })?,
                    )?;
                }
                NSilverUsbLinkPolicy::PhoneSelfDisconnect => {
                    n_silver_self_disconnect_usb_link()?;
                }
            }
        }
        let haptic_idle = haptic.require_idle_for_suspend()?;
        if touch_stream.take().is_none() {
            return Err("suspend/wake requires an opened real-touch reader".into());
        }
        emit_stage0_marker(
            "suspend=touch-quiesced consumer=evdev-reader descriptor=closed queued_events=discarded",
        );
        let proof = drm
            .as_deref_mut()
            .ok_or_else(|| "suspend/wake requires the strict DRM presentation path".to_owned())?;
        let system_freeze_receipt = if suspend_mode.uses_system_freeze() {
            let suspend_state = selected_suspend_state()?;
            emit_stage0_marker(&format!(
                "suspend=display-quiesce-requested frame=count-0 authority=linux-device-pm state={suspend_state} source_rgba_sha256={initial_hash}"
            ));
            let receipt = timed_system_freeze(off_seconds, usb_link_policy, suspend_state)?;
            emit_stage0_marker(&format!(
                "wake=display-resume-begin frame=count-0 authority=linux-device-pm state={suspend_state} source_rgba_sha256={initial_hash}"
            ));
            emit_stage0_marker(&format!(
                "wake=frame-preparation-begin frame=count-0 source_rgba_sha256={initial_hash}"
            ));
            if resume_reinit_full_modeset_selected()? {
                emit_stage0_marker(
                    "wake=display-reinit-mode selected=full-modeset reason=post-resume-dsi-panel-reinit",
                );
                proof.reinit_display_full_modeset_after_resume("wake-count-0", &current_frame)?;
            } else {
                proof.present_and_prove("wake-count-0", &current_frame)?;
            }
            emit_stage0_marker(&format!(
                "wake=display-restored frame=count-0 source_rgba_sha256={initial_hash} completion=out-fence-after-system-resume"
            ));
            Some(receipt)
        } else {
            proof.suspend_and_resume("count-0", &current_frame, off_seconds)?;
            None
        };

        let restored_exact_frame = require_backend_parity_frame(adapter)?;
        if restored_exact_frame.sha256_hex() != initial_hash {
            return Err("Exact pixels changed across suspend/wake".into());
        }
        let restored_semantics = adapter
            .visible_semantics()
            .ok_or_else(|| "Exact semantics disappeared across suspend/wake".to_owned())?
            .dump();
        if restored_semantics != semantics_initial || !restored_semantics.contains("Count: 0") {
            return Err("Exact state changed across suspend/wake".into());
        }

        touch_stream = Some(RealTouchStream::open(
            touch_path
                .as_ref()
                .ok_or_else(|| "suspend/wake touch path disappeared".to_owned())?
                .clone(),
            drm.as_deref(),
            &current_frame,
        )?);
        emit_stage0_marker(
            "wake=touch-restored consumer=evdev-reader descriptor=reopened queued_events=0 exact_state=count-0",
        );
        emit_stage0_marker(&format!(
            "wake=state-restored exact_state=count-0 frame_sha256={initial_hash} semantics_equal=true next_required_input=real-touch"
        ));
        if usb_link_policy == NSilverUsbLinkPolicy::PhoneSelfDisconnect {
            // Unattended software-only cycle: a real tap is welcome but not
            // awaited for the full attended window. Bound the post-wake input
            // wait so the reattach/replay boundary is reached promptly.
            let bounded = Instant::now()
                .checked_add(Duration::from_secs(
                    N_SILVER_SELF_DISCONNECT_POST_WAKE_TOUCH_SECONDS,
                ))
                .ok_or_else(|| "post-wake touch deadline overflowed".to_owned())?;
            if bounded < deadline {
                deadline = bounded;
            }
        }
        suspend_report = Some(match system_freeze_receipt {
            Some(receipt) => json!({
                "display_quiesce_authority": "linux-device-pm",
                "display_resume_completion": "out-fence-after-system-resume",
                "elapsed_wall_ms": receipt.elapsed_wall_ms,
                "exact_state_after": "Count: 0",
                "exact_state_before": "Count: 0",
                "frame_sha256_after": initial_hash,
                "frame_sha256_before": initial_hash,
                "haptic_idle_readback": haptic_idle,
                "mode": SYSTEM_FREEZE_5_SUSPEND_MODE,
                "off_seconds": off_seconds,
                "rtc_alarm_epoch": receipt.rtc_alarm_epoch,
                "semantics_equal": true,
                "suspend_attempts": receipt.suspend_attempts,
                "system_suspend_state": selected_suspend_state().unwrap_or(N_SILVER_SUSPEND_STATE_FREEZE),
                "touch_consumer_quiesced": true,
                "touch_consumer_reopened": true,
                "wake_source": "rtc0",
                "usb_link_policy": usb_link_policy.name(),
                "physical_usb_disconnect_device_confirmation": usb_link_policy.link_confirmation(),
                "physical_usb_disconnect_host_evidence_required": true,
                "usb_gadget_binding_retained": true,
                "usb_wakeup_policy_retained": true,
            }),
            None => json!({
                "display_quiesce_authority": "legacy-dpms-to-atomic-crtc-active",
                "display_disable_completion": "kernel-observed-inactive-from-sacrificial-dpms-owner",
                "display_disable_owner": "sacrificial-thread",
                "display_resume_completion": "kernel-highpri-nonblocking-submit-plus-owner-visual-observation",
                "exact_state_after": "Count: 0",
                "exact_state_before": "Count: 0",
                "frame_sha256_after": initial_hash,
                "frame_sha256_before": initial_hash,
                "haptic_idle_readback": haptic_idle,
                "mode": DISPLAY_TIMED_5_SUSPEND_MODE,
                "off_seconds": off_seconds,
                "resident_state_owner_entered_blocking_dpms_ioctl": false,
                "scanout_route_preserved": true,
                "semantics_equal": true,
                "touch_consumer_quiesced": true,
                "touch_consumer_reopened": true,
            }),
        });
    }
    if stage0_noncredit {
        emit_stage0_marker(&format!(
            "session=interactive-ready wait_seconds={} suspend_cycle_complete={} next_required_input=real-touch",
            deadline.saturating_duration_since(Instant::now()).as_secs(),
            suspend_report.is_some(),
        ));
    }
    let mut accepted_taps = 0u32;
    let mut missed_taps = 0u32;
    let mut completion = "single-action";
    let mut receipts = Vec::new();
    let mut updates = Vec::new();
    let mut last_update_hash = None;
    let mut last_update_exact_semantics = None;
    let mut last_update_projection = None;
    let mut last_update_semantics = None;

    loop {
        if adapter.replay_usage().frames >= MAX_REPLAY_FRAMES {
            completion = "reviewed-replay-bound";
            emit_stage0_marker(&format!(
                "session=reviewed-replay-bound accepted_taps={accepted_taps} replay_frames={} action=orderly-finish",
                adapter.replay_usage().frames,
            ));
            break;
        }
        let input = if touch_path.is_some() {
            let remaining = deadline.saturating_duration_since(Instant::now());
            if remaining.is_zero() {
                completion = "timeout";
                break;
            }
            #[cfg(target_os = "linux")]
            let next_touch = touch_stream
                .as_mut()
                .expect("Linux touch path has a persistent reader")
                .read_down(remaining)?;
            #[cfg(not(target_os = "linux"))]
            let next_touch = read_real_touch_down(
                touch_path
                    .as_ref()
                    .expect("non-Linux touch path remains present")
                    .clone(),
                drm.as_deref(),
                &current_frame,
                remaining,
            )?;
            match next_touch {
                Some(input) => input,
                None if stage0_noncredit => {
                    completion = "timeout";
                    break;
                }
                None => return Err("touch evdev wait timed out".into()),
            }
        } else {
            if accepted_taps != 0 {
                break;
            }
            InputEvent::Pointer(PointerEvent {
                x: current_button.x + current_button.w / 2.0,
                y: current_button.y + current_button.h / 2.0,
                phase: PointerPhase::Down,
            })
        };
        let pointer = match input {
            InputEvent::Pointer(pointer) => pointer,
            _ => return Err("touch reader returned a non-pointer event".into()),
        };
        if stage0_noncredit && stage0_done_rect().contains(pointer.x, pointer.y) {
            completion = "done-button";
            emit_stage0_marker(&format!(
                "session=done-button accepted_taps={accepted_taps} missed_taps={missed_taps}"
            ));
            break;
        }
        let intent = match adapter.begin_pointer_activation(InputEvent::Pointer(pointer)) {
            Ok(intent) => intent,
            Err(AdapterError::NoActionTarget) => {
                missed_taps = missed_taps
                    .checked_add(1)
                    .ok_or_else(|| "missed tap count overflowed".to_owned())?;
                emit_stage0_marker(&format!(
                    "touch=miss logical_x={:.3} logical_y={:.3} missed_taps={missed_taps} action=wait-for-next",
                    pointer.x, pointer.y,
                ));
                continue;
            }
            Err(error) => return Err(format!("Expose pointer routing failed: {error}")),
        };
        let issued_handler = current_external
            .handler(EXACT_COUNTER_HANDLER_TEST_ID)
            .cloned()
            .ok_or_else(|| "Exact projection omitted its increment handler".to_owned())?;
        if issued_handler.handler_id() != intent.handler().0 {
            return Err("Expose-routed handler differs from Exact-issued handler".into());
        }
        let exact_dispatch = exact
            .dispatch_action(ExternalRootAction::new(
                EXACT_COUNTER_ROOT_ID,
                intent.ownership().generation.0,
                issued_handler,
                intent.correlation_id(),
                Instant::now() + Duration::from_secs(10),
            ))
            .map_err(|error| format!("Exact action dispatch failed: {error}"))?;
        let dispatch = NormalizedActionDispatch {
            root_id: exact_dispatch.root_id,
            generation: exact_dispatch.generation,
            test_id: exact_dispatch.test_id,
            handler_id: exact_dispatch.handler_id,
            handler_projection_ordinal: exact_dispatch.handler_projection_ordinal,
            correlation_id: exact_dispatch.correlation_id,
            host_sequence: exact_dispatch.host_sequence,
        };
        adapter
            .mark_dispatched(&intent, dispatch.clone())
            .map_err(|error| format!("dispatch binding failed: {error}"))?;

        let update = exact
            .receive_projection()
            .map_err(|error| format!("Exact update receive failed: {error}"))?;
        let update_candidate =
            normalize_projection(SESSION_A_OWNER, adapter.replay_frames(), &update)?;
        let expected_state = CounterState::new(
            accepted_taps
                .checked_add(1)
                .ok_or_else(|| "accepted tap count overflowed".to_owned())?,
        );
        if update_candidate.projection.ownership != SESSION_A_OWNER
            || update_candidate.projection.state != expected_state
        {
            return Err(format!(
                "automated update crossed session identity or expected state {}",
                expected_state.count_text()
            ));
        }
        let update_projection_identity = update_candidate.projection_identity.clone();
        let update_exact_semantics = update_candidate.exact_semantics.clone();
        current_button = update_candidate.button_rect;
        let staged = adapter
            .stage_update(update_candidate.projection, update_candidate.frames.clone())
            .map_err(|error| format!("receipt-gated update stage failed: {error}"))?;
        let receipt = staged.receipt().clone();
        if receipt.host_sequence != dispatch.host_sequence
            || receipt.acknowledged_host_sequence < dispatch.host_sequence
        {
            return Err("authenticated update did not receipt the dispatched host sequence".into());
        }

        // @ref LLP 0147#admitted-pixel-transaction — each repeated output
        // remains hidden until its own authenticated receipt is published.
        adapter
            .publish(staged.into_token())
            .map_err(|error| format!("update atomic publication failed: {error}"))?;
        exact
            .accept_projection(update.acceptance_token())
            .map_err(|error| format!("update Exact acceptance failed: {error}"))?;

        let update_exact_frame = require_backend_parity_frame(adapter)?;
        let update_hash = update_exact_frame.sha256_hex();
        if accepted_taps == 0 && initial_hash == update_hash {
            return Err("Count:0 and Count:1 rendered to the same pixel hash".into());
        }
        let semantics_update = adapter
            .visible_semantics()
            .ok_or_else(|| "updated semantics disappeared after publication".to_owned())?
            .dump();
        let expected_text = expected_state.count_text();
        if !semantics_initial.contains("Count: 0")
            || !semantics_update.contains(expected_text.as_str())
        {
            return Err(format!(
                "visible semantics did not advance to {expected_text}"
            ));
        }
        haptic.pulse_after_commit()?;
        glyph.pulse_after_commit()?;
        let marker_strip = marker.pulse_after_commit()?;
        current_frame = stage0_frame_with_done(&update_exact_frame, stage0_noncredit);
        current_frame =
            stage0_overlay_marker_strip(&current_frame, marker_strip.as_deref(), text_rasterizer)?;
        if let Some(proof) = drm.as_deref_mut() {
            proof
                .present_and_prove(&format!("count-{}", expected_state.value()), &current_frame)?;
        }
        accepted_taps = expected_state.value();
        emit_stage0_marker(&format!(
            "touch=accepted count={} host_sequence={} action=wait-for-next",
            accepted_taps, dispatch.host_sequence,
        ));
        receipts.push(action_receipt_json(&receipt));
        updates.push(json!({
            "exact_semantics": update_exact_semantics,
            "expose_semantics_sha256": hex_digest(Sha256::digest(semantics_update.as_bytes())),
            "frame_sha256": update_hash,
            "projection": update_projection_identity,
            "semantics": semantics_update,
            "state": expected_text,
        }));
        last_update_hash = Some(update_hash);
        last_update_exact_semantics = Some(update_exact_semantics);
        last_update_projection = Some(update_projection_identity);
        last_update_semantics = Some(semantics_update);
        current_external = update;
        if !stage0_noncredit || !real_touch {
            break;
        }
    }

    #[cfg(target_os = "linux")]
    if suspend_mode.uses_system_freeze() {
        match usb_link_policy {
            NSilverUsbLinkPolicy::AttendedPhysical => emit_stage0_marker(&format!(
                "wake=physical-usb-reconnect-required action=replug-n-silver-usb timeout_seconds={N_SILVER_PHYSICAL_RECONNECT_TIMEOUT_SECONDS} after=done proof=pinned-host-token"
            )),
            NSilverUsbLinkPolicy::PhoneSelfDisconnect => {
                n_silver_self_reattach_usb_link("wake")?;
                emit_stage0_marker(&format!(
                    "wake=usb-link-self-reattach-token-required action=wait-for-pinned-host-token timeout_seconds={N_SILVER_PHYSICAL_RECONNECT_TIMEOUT_SECONDS} completion={completion} proof=pinned-host-token"
                ));
            }
        }
        wait_for_n_silver_reconnect_token()?;
        enable_stage0_direct_marker_transport_after_reconnect();
        replay_n_silver_checkpoints_after_reconnect()?;
        let reconnected_state = fs::read_to_string(N_SILVER_UDC_STATE_PATH).map_err(|error| {
            format!("cannot read {N_SILVER_UDC_STATE_PATH} after reconnect token: {error}")
        })?;
        emit_stage0_marker(&format!(
            "wake=physical-usb-reconnected controller=a600000.dwc3 phone_udc_state={} proof=pinned-minisforum-acm-reopen-token accepted_taps={accepted_taps} completion={completion} usb_link_policy={}",
            compact_marker_text(&reconnected_state),
            usb_link_policy.name()
        ));
    }

    // @ref LLP 0147#admitted-pixel-transaction — authenticated Close,
    // successful exit, EOF, and reap precede removal of Expose-owned state.
    let shutdown = exact
        .shutdown()
        .map_err(|error| format!("Exact orderly shutdown failed: {error}"))?;
    if shutdown.worker_process_id != worker_pid
        || shutdown.acknowledged_host_sequence < shutdown.shutdown_host_sequence
    {
        return Err("Exact shutdown receipt did not bind and acknowledge the worker".into());
    }
    let teardown = adapter
        .teardown()
        .map_err(|error| format!("Expose teardown failed: {error}"))?;
    if teardown.ownership != SESSION_A_OWNER
        || require_adapter_removed(&teardown.final_readback, Lifecycle::TornDown, None).is_err()
    {
        return Err("Expose teardown left owner-scoped state behind".into());
    }

    let mut report = json!({
        "complete_exec_set_observed": false,
        "complete_read_set_observed": false,
        "evidence_class": if stage0_noncredit {
            "Stage0PhoneIntegrationNonCredit"
        } else {
            "DeveloperPixelProof"
        },
        "format": "exact-developer-pixel-proof-v1",
        "llp_0143_credited_admission": false,
        "pinned_real_producer_host_credit": false,
        "retroactive_credit_permitted": false,
        "haptic": haptic.report(),
        "glyph": glyph.report(),
        "text_rasterizer": {
            "embedded_font_bytes": if text_rasterizer == TextRasterizer::ExposureSans {
                EXPOSURE_SANS_EMBEDDED_BYTES
            } else {
                0
            },
            "mode": text_rasterizer_name
        },
        "session": {
            "accepted_taps": accepted_taps,
            "action_receipt": receipts.first().cloned(),
            "action_receipts": receipts,
            "attended_completion": completion,
            "attended_timeout_seconds": if stage0_noncredit { Some(STAGE0_ATTENDED_SECONDS) } else { None },
            "done_control": stage0_noncredit.then(|| json!({
                "label": "DONE",
                "ownership": "stage0-host-control",
                "rect": [STAGE0_DONE_X, STAGE0_DONE_Y, STAGE0_DONE_WIDTH, STAGE0_DONE_HEIGHT]
            })),
            "executable": worker_program,
            "host_process": process_identity_json(host_identity),
            "initial_exact_semantics": initial_exact_semantics,
            "initial_expose_semantics_sha256": hex_digest(Sha256::digest(semantics_initial.as_bytes())),
            "initial_frame_sha256": initial_hash,
            "initial_projection": initial_projection_identity,
            "initial_semantics": semantics_initial,
            "missed_taps": missed_taps,
            "name": "DeveloperExactRoundTrip",
            "teardown": {
                "acknowledged_host_sequence": shutdown.acknowledged_host_sequence,
                "close_authenticated": true,
                "close_producer_sequence": shutdown.close_producer_sequence,
                "eof_observed": true,
                "exit_success": true,
                "final_handler_count": teardown.final_readback.handler_count,
                "final_replay_frames": teardown.final_readback.replay.frames,
                "final_semantic_node_count": teardown.final_readback.semantic_node_count,
                "final_surface_count": teardown.final_readback.surface_count,
                "owner_removed": true,
                "shutdown_acknowledged": true,
                "shutdown_host_sequence": shutdown.shutdown_host_sequence,
                "worker_reaped": true
            },
            "update_frame_sha256": last_update_hash,
            "update_exact_semantics": last_update_exact_semantics,
            "update_expose_semantics_sha256": last_update_semantics.as_ref().map(|semantics| hex_digest(Sha256::digest(semantics.as_bytes()))),
            "update_projection": last_update_projection,
            "update_semantics": last_update_semantics,
            "updates": updates,
            "window_backend_parity": cfg!(not(target_env = "musl")),
            "worker_process": process_identity_json(worker_identity)
        },
        "status": "passed"
    });
    let session_report = report
        .get_mut("session")
        .and_then(Value::as_object_mut)
        .ok_or_else(|| "session report is not a JSON object".to_owned())?;
    session_report.insert(
        "post_wake_real_touch_accepted".into(),
        json!(suspend_report.is_none() || accepted_taps > 0),
    );
    session_report.insert("suspend".into(), suspend_report.unwrap_or(Value::Null));
    if stage0_noncredit {
        let marker = noncredit_marker
            .ok_or_else(|| "stage0 report lacks its positive noncredit image marker".to_owned())?;
        let report = report
            .as_object_mut()
            .ok_or_else(|| "stage0 report is not a JSON object".to_owned())?;
        report.insert("execution".into(), json!("stage0-noncredit"));
        report.insert("image_class".into(), json!(&marker.image_class));
        report.insert("identity".into(), json!("procfs-same-binary"));
        report.insert(
            "llp_0137_item_12_qualified".into(),
            json!(marker.llp_0137_item_12_qualified),
        );
        report.insert("llp_0147_developer_pixel_proof".into(), json!(false));
        report.insert("llp_0151_credit".into(), json!(false));
        report.insert(
            "module_archive_build".into(),
            json!(&marker.module_archive_build),
        );
        report.insert("installed_build".into(), json!(&marker.installed_build));
        report.insert(
            "archive_installed_build_relation".into(),
            json!(&marker.archive_installed_build_relation),
        );
        report.insert("module_load_force".into(), json!(marker.module_load_force));
        report.insert(
            "module_load_manifest_sha256".into(),
            json!(&marker.module_load_manifest_sha256),
        );
        report.insert(
            "module_load_ordered_count".into(),
            json!(marker.module_load_ordered_count),
        );
        report.insert(
            "module_sig_protect".into(),
            json!(marker.module_sig_protect),
        );
        report.insert(
            "noncredit_manifest_sha256".into(),
            json!(&marker.manifest_sha256),
        );
        report.insert("on_device_linux_pixel_credit".into(), json!(false));
    }
    println!("{}", canonical_json(&report)?);
    if stage0_noncredit {
        #[cfg(target_os = "linux")]
        emit_stage0_marker(&format!(
            "execution=stage0-noncredit result=passed identity=procfs-same-binary {}",
            noncredit_marker
                .ok_or_else(|| "stage0 pass marker lacks image identity".to_owned())?
                .telemetry(),
        ));
    }
    Ok(())
}

fn require_backend_parity_frame(adapter: &ExactAdapter) -> Result<Frame> {
    let scene = adapter
        .visible_scene()
        .ok_or_else(|| "renderer parity requested without a visible scene".to_owned())?;
    render_scene_parity(scene)
}

// @ref LLP 0163#the-cheap-render-win-lands-with-this — scroll proves renderer
// parity once, then reuses one font-initialized backend for interior frames.
struct LeanSceneRenderer {
    backend: HeadlessBackend,
}

impl LeanSceneRenderer {
    fn new(text_rasterizer: TextRasterizer) -> Self {
        Self {
            backend: HeadlessBackend::with_text_rasterizer(text_rasterizer),
        }
    }

    fn render(&mut self, scene: &expose_scene::Scene) -> Frame {
        self.backend.render(scene, WIDTH, HEIGHT)
    }
}

fn render_scene_parity(scene: &expose_scene::Scene) -> Result<Frame> {
    let text_rasterizer = selected_text_rasterizer()?;
    let mut headless = HeadlessBackend::with_text_rasterizer(text_rasterizer);
    let first = headless.render(scene, WIDTH, HEIGHT);
    let second = headless.render(scene, WIDTH, HEIGHT);
    if first != second {
        return Err("headless renderer was nondeterministic".into());
    }
    #[cfg(not(target_env = "musl"))]
    {
        let mut window = WindowBackend::with_text_rasterizer(text_rasterizer);
        let window_frame = window.render(scene, WIDTH, HEIGHT);
        if first != window_frame {
            return Err("WindowBackend RGBA8 output differs from HeadlessBackend".into());
        }
    }
    Ok(first)
}

// @ref LLP 0157#2-real-text — real text is an explicit opt-in while the
// existing unset environment preserves byte-identical 5x7 fixture output.
fn selected_text_rasterizer() -> Result<TextRasterizer> {
    match env::var_os(TEXT_RASTERIZER_ENV) {
        None => Ok(TextRasterizer::Fixture5x7),
        Some(value) if value == "fixture-5x7" => Ok(TextRasterizer::Fixture5x7),
        Some(value) if value == "exposure-sans" => Ok(TextRasterizer::ExposureSans),
        Some(value) => Err(format!(
            "{TEXT_RASTERIZER_ENV} must be fixture-5x7 or exposure-sans, got {:?}",
            value
        )),
    }
}

// @ref LLP 0173#5.1-focus — Exact owns the controlled value and authenticated
// focus/change bindings; Expose derives pixels only after replaying the full
// accepted producer history into a fresh kernel.
// @ref LLP 0157#12-text-input-ime — admit only the bounded Latin rung-12 root,
// not a general IME, selection, prediction, or internationalization surface.
fn normalize_text_input_projection(
    ownership: Ownership,
    accepted_history: &[ReplayFrame],
    external: &ExternalRootProjection,
) -> Result<TextInputCandidate> {
    if external.fixture_id != RUST_TEXT_INPUT_FIXTURE_ID
        || external.root_id != EXACT_TEXT_INPUT_ROOT_ID
        || external.producer != "rust-native"
        || external.generation != ownership.generation.0
        || !external.diagnostics.is_empty()
    {
        return Err("Exact projection identity or diagnostics differ from text-input".into());
    }
    let expected_stage = if accepted_history.is_empty() {
        ExternalProjectionStage::Ready
    } else {
        ExternalProjectionStage::Interactive
    };
    if external.stage != expected_stage {
        return Err("Exact text-input projection stage is out of order".into());
    }
    let focus = external
        .handler(EXACT_TEXT_INPUT_FOCUS_HANDLER_KEY)
        .ok_or_else(|| "Exact text-input projection omitted its focus handler".to_owned())?;
    let change = external
        .handler(EXACT_TEXT_INPUT_CHANGE_HANDLER_KEY)
        .ok_or_else(|| "Exact text-input projection omitted its change handler".to_owned())?;
    if external.handlers.len() != 2
        || focus.root_id() != EXACT_TEXT_INPUT_ROOT_ID
        || change.root_id() != EXACT_TEXT_INPUT_ROOT_ID
        || focus.generation() != ownership.generation.0
        || change.generation() != ownership.generation.0
        || focus.handler_id() == 0
        || change.handler_id() == 0
        || focus.handler_id() == change.handler_id()
    {
        return Err("Exact text-input handler union differs from its manifest".into());
    }

    let candidate_frames = external
        .protocol_frames
        .iter()
        .map(|frame| {
            if frame.payload_schema != COUNTER_PROTOCOL_SCHEMA {
                return Err("Exact text-input frame used an unreviewed schema".into());
            }
            if frame.generation != ownership.generation.0 {
                return Err("Exact text-input frame crossed the admitted generation".into());
            }
            Ok(ReplayFrame {
                kind: match frame.kind {
                    ExternalProtocolFrameKind::FullSnapshot => ProtocolFrameKind::FullSnapshot,
                    ExternalProtocolFrameKind::Incremental => ProtocolFrameKind::Incremental,
                },
                generation: Generation(frame.generation),
                producer_sequence: frame.producer_sequence,
                acknowledged_host_sequence: frame.acknowledged_host_sequence,
                payload_schema: frame.payload_schema.clone(),
                payload: frame.payload.clone(),
            })
        })
        .collect::<Result<Vec<_>>>()?;
    let frame_shape_ok = if accepted_history.is_empty() {
        candidate_frames.len() == 1 && candidate_frames[0].kind == ProtocolFrameKind::FullSnapshot
    } else {
        accepted_history.first().map(|frame| frame.kind) == Some(ProtocolFrameKind::FullSnapshot)
            && accepted_history
                .iter()
                .skip(1)
                .all(|frame| frame.kind == ProtocolFrameKind::Incremental)
            && !candidate_frames.is_empty()
            && candidate_frames
                .iter()
                .all(|frame| frame.kind == ProtocolFrameKind::Incremental)
    };
    if !frame_shape_ok {
        return Err("Exact text-input frame union differs from snapshot-then-deltas".into());
    }
    let mut replay = accepted_history.to_vec();
    replay.extend(candidate_frames.iter().cloned());
    let replay_bytes = replay
        .iter()
        .try_fold(0usize, |total, frame| {
            total.checked_add(frame.payload.len())
        })
        .ok_or_else(|| "text-input replay byte count overflowed".to_owned())?;
    if replay.len() > MAX_REPLAY_FRAMES || replay_bytes > MAX_REPLAY_BYTES {
        return Err("Exact text-input replay history exceeds its reviewed bound".into());
    }

    let mut kernel = Kernel::new();
    for frame in &replay {
        let decoded = HostInterpositionFrame::decode(&frame.payload)
            .map_err(|error| format!("Exact text-input protocol decode failed: {error}"))?;
        require_protocol_header(
            decoded.declared_op_count(),
            decoded.decoded_op_count(),
            decoded.operations().len(),
            decoded.root_id(),
        )?;
        let applied = decoded
            .apply(&mut kernel)
            .map_err(|error| format!("Exact text-input replay failed: {error}"))?;
        if !applied.sidecars.is_empty() {
            return Err("text-input protocol carried an unsupported sidecar".into());
        }
    }
    validate_kernel_root(&kernel)?;
    let (rows, value, focused, status) = parse_text_input_semantics(&external.semantics)?;
    if kernel.node_count() != 7 {
        return Err("text-input must contain one synthetic and six material kernel nodes".into());
    }
    for (index, row) in rows.iter().enumerate() {
        let node = kernel
            .get_node(row.id)
            .ok_or_else(|| format!("text-input semantics view {} is absent", row.id))?;
        let expected_parent = row.parent.or(Some(0));
        let expected_type = match index {
            0 => NodeType::View,
            1 | 2 | 4 | 5 => NodeType::Text,
            3 => NodeType::TextInput,
            _ => unreachable!(),
        };
        if node.id != row.id
            || node.parent != expected_parent
            || node.node_type != expected_type
            || node.children != row.children
            || !node.transitions.is_empty()
        {
            return Err(format!(
                "text-input kernel topology drifted at view {}",
                row.id
            ));
        }
        let expected_props = match index {
            2 | 5 => Map::from_iter([(
                "text".into(),
                Value::String(
                    row.text
                        .clone()
                        .ok_or_else(|| format!("text-input raw view {} omitted text", row.id))?,
                ),
            )]),
            3 => {
                let mut props = row.props.clone();
                let value = props
                    .remove("value")
                    .ok_or_else(|| "text-input public value disappeared".to_owned())?;
                props.insert("text".into(), value);
                props
            }
            _ => row.props.clone(),
        };
        let mut actual_props = Map::new();
        for (key, prop) in &node.props {
            if !matches!(
                key.as_str(),
                "text" | "value" | "placeholder" | "testId" | "accessibilityLabel"
            ) {
                return Err(format!(
                    "text-input kernel view {} has unsupported prop {key}",
                    row.id
                ));
            }
            actual_props.insert(key.clone(), prop_value_json(prop)?);
        }
        if actual_props != expected_props {
            return Err(format!(
                "text-input kernel/semantics props mismatch at view {}: actual={actual_props:?} expected={expected_props:?}",
                row.id,
            ));
        }
        if index == 3 {
            if node.event_handlers.len() != 2
                || node.event_handlers.get(&EventType::Focus) != Some(&focus.handler_id())
                || node.event_handlers.get(&EventType::Change) != Some(&change.handler_id())
            {
                return Err("text-input kernel handlers differ from issued bindings".into());
            }
        } else if !node.event_handlers.is_empty() {
            return Err("non-field text-input node carried an event handler".into());
        }
    }

    let layout_rect = |id: u32| -> Result<Rect> {
        let layout = kernel
            .get_absolute_layout(id)
            .map_err(|error| format!("Exact text-input layout failed at {id}: {error}"))?;
        Ok(Rect::new(
            layout.location.x,
            layout.location.y,
            layout.size.width,
            layout.size.height,
        ))
    };
    let root_view = ViewId(1);
    let title_view = ViewId(2);
    let field_view = ViewId(4);
    let status_view = ViewId(5);
    let focus_handler = HandlerId(focus.handler_id());
    let change_handler = HandlerId(change.handler_id());
    Ok(TextInputCandidate {
        projection: NormalizedTextInputProjection {
            ownership,
            stage: match external.stage {
                ExternalProjectionStage::Ready => ProjectionStage::Ready,
                ExternalProjectionStage::Interactive => ProjectionStage::Interactive,
            },
            value,
            focused,
            observation_producer_sequence: external.observation_producer_sequence,
            terminal_producer_sequence: external.terminal_producer_sequence,
            acknowledged_host_sequence: external.acknowledged_host_sequence,
            root_view,
            title_view,
            field_view,
            status_view,
            title_rect: layout_rect(2)?,
            field_rect: layout_rect(4)?,
            status_rect: layout_rect(5)?,
            placeholder: "Type a name".into(),
            status: status.clone(),
            focus_handler,
            change_handler,
            semantics: vec![
                NormalizedSemanticNode {
                    view_id: root_view,
                    parent: None,
                    role: SemanticRole::Group,
                    label: None,
                    actions: Vec::new(),
                    handler: None,
                },
                NormalizedSemanticNode {
                    view_id: title_view,
                    parent: Some(root_view),
                    role: SemanticRole::Text,
                    label: Some("Name".into()),
                    actions: Vec::new(),
                    handler: None,
                },
                NormalizedSemanticNode {
                    view_id: field_view,
                    parent: Some(root_view),
                    role: SemanticRole::Group,
                    label: Some("Short Latin name".into()),
                    actions: vec![SemanticAction::Focus],
                    handler: Some(focus_handler),
                },
                NormalizedSemanticNode {
                    view_id: status_view,
                    parent: Some(root_view),
                    role: SemanticRole::Text,
                    label: Some(status),
                    actions: Vec::new(),
                    handler: None,
                },
            ],
        },
        frames: candidate_frames,
        exact_semantics: canonical_json(&external.semantics)?,
    })
}

fn normalize_scroll_projection(
    ownership: Ownership,
    accepted_history: &[ReplayFrame],
    external: &ExternalRootProjection,
) -> Result<ScrollCandidate> {
    if external.fixture_id != RUST_DIRECT_SCROLL_FIXTURE_ID
        || external.root_id != EXACT_SCROLL_ROOT_ID
        || external.producer != "rust-native"
        || external.generation != ownership.generation.0
        || !external.diagnostics.is_empty()
    {
        return Err("Exact projection identity or diagnostics differ from direct-scroll".into());
    }
    let expected_stage = if accepted_history.is_empty() {
        ExternalProjectionStage::Ready
    } else {
        ExternalProjectionStage::Interactive
    };
    if external.stage != expected_stage {
        return Err("Exact direct-scroll projection stage is out of order".into());
    }
    let handler = external
        .handler(EXACT_SCROLL_HANDLER_TEST_ID)
        .ok_or_else(|| "Exact direct-scroll projection omitted its drag handler".to_owned())?;
    if external.handlers.len() != 1
        || handler.root_id() != EXACT_SCROLL_ROOT_ID
        || handler.generation() != ownership.generation.0
        || handler.handler_id() == 0
    {
        return Err("Exact direct-scroll handler union differs from its manifest".into());
    }

    let candidate_frames = external
        .protocol_frames
        .iter()
        .map(|frame| {
            if frame.payload_schema != COUNTER_PROTOCOL_SCHEMA {
                return Err("Exact direct-scroll frame used an unreviewed schema".into());
            }
            if frame.generation != ownership.generation.0 {
                return Err("Exact direct-scroll frame crossed the admitted generation".into());
            }
            Ok(ReplayFrame {
                kind: match frame.kind {
                    ExternalProtocolFrameKind::FullSnapshot => ProtocolFrameKind::FullSnapshot,
                    ExternalProtocolFrameKind::Incremental => ProtocolFrameKind::Incremental,
                },
                generation: Generation(frame.generation),
                producer_sequence: frame.producer_sequence,
                acknowledged_host_sequence: frame.acknowledged_host_sequence,
                payload_schema: frame.payload_schema.clone(),
                payload: frame.payload.clone(),
            })
        })
        .collect::<Result<Vec<_>>>()?;
    if accepted_history.is_empty() {
        if candidate_frames.first().map(|frame| frame.kind) != Some(ProtocolFrameKind::FullSnapshot)
            || candidate_frames
                .iter()
                .skip(1)
                .any(|frame| frame.kind != ProtocolFrameKind::Incremental)
        {
            return Err("direct-scroll Ready projection lacks one leading snapshot".into());
        }
    } else if candidate_frames
        .iter()
        .any(|frame| frame.kind != ProtocolFrameKind::Incremental)
    {
        return Err("direct-scroll Interactive projection carried a non-delta frame".into());
    }
    let mut replay = accepted_history.to_vec();
    replay.extend(candidate_frames.iter().cloned());
    let replay_bytes = replay
        .iter()
        .try_fold(0usize, |total, frame| {
            total.checked_add(frame.payload.len())
        })
        .ok_or_else(|| "direct-scroll replay byte count overflowed".to_owned())?;
    if replay.len() > MAX_SCROLL_REPLAY_FRAMES || replay_bytes > MAX_REPLAY_BYTES {
        return Err("direct-scroll replay history exceeds its reviewed bound".into());
    }

    let mut kernel = Kernel::new();
    for frame in &replay {
        let decoded = HostInterpositionFrame::decode(&frame.payload)
            .map_err(|error| format!("Exact direct-scroll protocol decode failed: {error}"))?;
        require_protocol_header(
            decoded.declared_op_count(),
            decoded.decoded_op_count(),
            decoded.operations().len(),
            decoded.root_id(),
        )?;
        let applied = decoded
            .apply(&mut kernel)
            .map_err(|error| format!("Exact direct-scroll replay failed: {error}"))?;
        if !applied.sidecars.is_empty() {
            return Err("direct-scroll protocol carried an unsupported sidecar".into());
        }
    }
    validate_kernel_root(&kernel)?;
    let (rows, padding_top) = parse_direct_scroll_semantics(&external.semantics)?;
    if rows.len() != 122 || kernel.node_count() != 123 {
        return Err("direct-scroll must contain 122 material kernel nodes".into());
    }
    for row in &rows {
        let node = kernel
            .get_node(row.id)
            .ok_or_else(|| format!("direct-scroll semantics view {} is absent", row.id))?;
        let expected_parent = row.parent.or(Some(0));
        let expected_type = match row.tag.as_str() {
            "View" => NodeType::View,
            "ScrollView" => NodeType::ScrollView,
            "Text" => NodeType::Text,
            _ => return Err(format!("unsupported direct-scroll node type {}", row.tag)),
        };
        if node.id != row.id
            || node.parent != expected_parent
            || node.node_type != expected_type
            || node.children != row.children
            || !node.transitions.is_empty()
        {
            return Err(format!(
                "direct-scroll kernel topology drifted at view {}",
                row.id
            ));
        }
        let mut kernel_props = Map::new();
        for (key, value) in &node.props {
            if !matches!(
                key.as_str(),
                "text" | "testId" | "accessibilityRole" | "accessibilityLabel" | "selectable"
            ) {
                return Err(format!(
                    "direct-scroll kernel view {} has unsupported prop {key}",
                    row.id
                ));
            }
            if key == "selectable" {
                let text_wrapper = row.id >= 4 && (row.id - 4) % 3 == 0;
                if !text_wrapper || value != &PropValue::String("false".into()) {
                    return Err("direct-scroll selectable transport prop drifted".into());
                }
            } else if key != "text" {
                kernel_props.insert(key.clone(), prop_value_json(value)?);
            }
        }
        if kernel_props != row.props {
            return Err(format!(
                "direct-scroll kernel/semantics props mismatch at view {}",
                row.id
            ));
        }
        let expected_text = (row.id >= 5 && (row.id - 5) % 3 == 0)
            .then(|| row.text.clone())
            .flatten();
        let kernel_text = match node.props.get("text") {
            None => None,
            Some(PropValue::String(value)) => Some(value.clone()),
            Some(_) => return Err("direct-scroll kernel text prop is not a string".into()),
        };
        if kernel_text != expected_text {
            return Err(format!(
                "direct-scroll kernel/semantics text mismatch at view {}",
                row.id
            ));
        }
        if row.id == 2 {
            if node.event_handlers.len() != 1
                || node.event_handlers.get(&EventType::Scroll) != Some(&handler.handler_id())
            {
                return Err("direct-scroll kernel handler differs from the issued handler".into());
            }
        } else if !node.event_handlers.is_empty() {
            return Err("non-region direct-scroll node carried an event handler".into());
        }
    }

    let root_view = ViewId(1);
    let region_view = ViewId(2);
    let region_layout = kernel
        .get_absolute_layout(2)
        .map_err(|error| format!("direct-scroll region layout failed: {error}"))?;
    let region_rect = Rect::new(
        region_layout.location.x,
        region_layout.location.y,
        region_layout.size.width,
        region_layout.size.height,
    );
    let mut items = Vec::with_capacity(SCROLL_ITEM_COUNT);
    let mut semantics = vec![
        NormalizedSemanticNode {
            view_id: root_view,
            parent: None,
            role: SemanticRole::Group,
            label: None,
            actions: Vec::new(),
            handler: None,
        },
        NormalizedSemanticNode {
            view_id: region_view,
            parent: Some(root_view),
            role: SemanticRole::Group,
            label: Some("Direct manipulation list".into()),
            actions: Vec::new(),
            handler: Some(HandlerId(handler.handler_id())),
        },
    ];
    for index in 0..SCROLL_ITEM_COUNT {
        let row_id = 3 + u32::try_from(index).map_err(|_| "scroll item index overflow")? * 3;
        let text_id = row_id + 1;
        let label = format!("Item {}", index + 1);
        let row_layout = kernel
            .get_absolute_layout(row_id)
            .map_err(|error| format!("direct-scroll row layout failed: {error}"))?;
        let text_layout = kernel
            .get_absolute_layout(text_id)
            .map_err(|error| format!("direct-scroll text layout failed: {error}"))?;
        items.push(ScrollItemProjection {
            row_view: ViewId(row_id),
            text_view: ViewId(text_id),
            label: label.clone(),
            row_rect: Rect::new(
                row_layout.location.x,
                row_layout.location.y,
                row_layout.size.width,
                row_layout.size.height,
            ),
            text_rect: Rect::new(
                text_layout.location.x,
                text_layout.location.y,
                text_layout.size.width,
                text_layout.size.height,
            ),
        });
        semantics.push(NormalizedSemanticNode {
            view_id: ViewId(row_id),
            parent: Some(region_view),
            role: SemanticRole::Group,
            label: None,
            actions: Vec::new(),
            handler: None,
        });
        semantics.push(NormalizedSemanticNode {
            view_id: ViewId(text_id),
            parent: Some(ViewId(row_id)),
            role: SemanticRole::Text,
            label: Some(label),
            actions: Vec::new(),
            handler: None,
        });
    }
    Ok(ScrollCandidate {
        projection: NormalizedScrollProjection {
            ownership,
            stage: match external.stage {
                ExternalProjectionStage::Ready => ProjectionStage::Ready,
                ExternalProjectionStage::Interactive => ProjectionStage::Interactive,
            },
            padding_top,
            observation_producer_sequence: external.observation_producer_sequence,
            terminal_producer_sequence: external.terminal_producer_sequence,
            acknowledged_host_sequence: external.acknowledged_host_sequence,
            root_view,
            region_view,
            region_rect,
            handler: HandlerId(handler.handler_id()),
            items,
            semantics,
        },
        frames: candidate_frames,
        exact_semantics: canonical_json(&external.semantics)?,
    })
}

fn normalize_projection(
    ownership: Ownership,
    accepted_history: &[ReplayFrame],
    external: &ExternalRootProjection,
) -> Result<Candidate> {
    if external.fixture_id != RUST_FIXTURE_ID
        || external.root_id != EXACT_COUNTER_ROOT_ID
        || external.producer != "rust-native"
        || external.generation != ownership.generation.0
        || !external.diagnostics.is_empty()
    {
        return Err(
            "Exact projection identity or diagnostics differ from the admitted counter".into(),
        );
    }
    let expected_stage = if accepted_history.is_empty() {
        ExternalProjectionStage::Ready
    } else {
        ExternalProjectionStage::Interactive
    };
    if external.stage != expected_stage {
        return Err("Exact projection stage is out of order".into());
    }
    let handler = external
        .handler(EXACT_COUNTER_HANDLER_TEST_ID)
        .ok_or_else(|| "Exact projection omitted its increment handler".to_owned())?;
    if external.handlers.len() != 1
        || handler.root_id() != EXACT_COUNTER_ROOT_ID
        || handler.generation() != ownership.generation.0
        || handler.handler_id() == 0
    {
        return Err("Exact projection handler union differs from the counter allowlist".into());
    }

    let candidate_frames = external
        .protocol_frames
        .iter()
        .map(|frame| {
            if frame.payload_schema != COUNTER_PROTOCOL_SCHEMA {
                return Err("Exact protocol frame used an unreviewed payload schema".into());
            }
            if frame.generation != ownership.generation.0 {
                return Err("Exact protocol frame crossed the admitted generation".into());
            }
            Ok(ReplayFrame {
                kind: match frame.kind {
                    ExternalProtocolFrameKind::FullSnapshot => ProtocolFrameKind::FullSnapshot,
                    ExternalProtocolFrameKind::Incremental => ProtocolFrameKind::Incremental,
                },
                generation: Generation(frame.generation),
                producer_sequence: frame.producer_sequence,
                acknowledged_host_sequence: frame.acknowledged_host_sequence,
                payload_schema: frame.payload_schema.clone(),
                payload: frame.payload.clone(),
            })
        })
        .collect::<Result<Vec<_>>>()?;
    let frame_shape_ok = if accepted_history.is_empty() {
        candidate_frames.len() == 1 && candidate_frames[0].kind == ProtocolFrameKind::FullSnapshot
    } else {
        accepted_history.first().map(|frame| frame.kind) == Some(ProtocolFrameKind::FullSnapshot)
            && accepted_history
                .iter()
                .skip(1)
                .all(|frame| frame.kind == ProtocolFrameKind::Incremental)
            && candidate_frames.len() == 1
            && candidate_frames[0].kind == ProtocolFrameKind::Incremental
    };
    if !frame_shape_ok {
        return Err("Exact counter frame union differs from one snapshot plus one delta".into());
    }
    let mut replay = accepted_history.to_vec();
    replay.extend(candidate_frames.iter().cloned());
    let replay_bytes = replay
        .iter()
        .try_fold(0usize, |total, frame| {
            total.checked_add(frame.payload.len())
        })
        .ok_or_else(|| "replay byte count overflowed".to_owned())?;
    if replay.len() > MAX_REPLAY_FRAMES || replay_bytes > MAX_REPLAY_BYTES {
        return Err("Exact replay history exceeds its reviewed bound".into());
    }

    // @ref LLP 0147#admitted-pixel-transaction — every candidate is decoded
    // strictly and replayed from the full accepted history into a fresh Exact
    // kernel; no visible tree is incrementally trusted in place.
    let mut kernel = Kernel::new();
    for (frame_index, frame) in replay.iter().enumerate() {
        let decoded = HostInterpositionFrame::decode(&frame.payload)
            .map_err(|error| format!("Exact protocol decode failed: {error}"))?;
        require_protocol_header(
            decoded.declared_op_count(),
            decoded.decoded_op_count(),
            decoded.operations().len(),
            decoded.root_id(),
        )?;
        let counter_frame = if frame_index == 0 {
            CounterFrame::Ready
        } else {
            CounterFrame::Interactive(
                u32::try_from(frame_index)
                    .map_err(|_| "counter replay index exceeded u32".to_owned())?,
            )
        };
        require_counter_operations(decoded.operations(), counter_frame, handler.handler_id())?;
        let applied = decoded
            .apply(&mut kernel)
            .map_err(|error| format!("Exact transactional replay failed: {error}"))?;
        if !applied.sidecars.is_empty() {
            return Err("counter protocol carried an unsupported sidecar".into());
        }
    }

    let semantic_rows = parse_counter_semantics(&external.semantics)?;
    if semantic_rows.len() != 6 || kernel.node_count() != 7 {
        return Err("counter projection must contain one synthetic and six material nodes".into());
    }
    validate_kernel_root(&kernel)?;
    let handler_id = HandlerId(handler.handler_id());
    let state = counter_state(&semantic_rows)?;
    let mut nodes = Vec::with_capacity(6);
    let mut semantics = Vec::with_capacity(6);
    for (index, row) in semantic_rows.iter().enumerate() {
        let exact_node = kernel
            .get_node(row.id)
            .ok_or_else(|| format!("semantics view {} is absent from Exact kernel", row.id))?;
        validate_kernel_node(index, row, exact_node, handler.handler_id())?;
        let layout = kernel
            .get_absolute_layout(row.id)
            .map_err(|error| format!("Exact absolute layout failed: {error}"))?;
        let kind = match index {
            0 => NodeKind::Column,
            1 | 4 => NodeKind::Text,
            2 | 5 => NodeKind::RawText,
            3 => NodeKind::Button,
            _ => unreachable!(),
        };
        let style = normalize_style(exact_node, kind)?;
        nodes.push(NormalizedNode {
            id: ViewId(row.id),
            parent: row.parent.map(ViewId),
            kind,
            test_id: row.test_id.clone(),
            rect: Rect::new(
                layout.location.x,
                layout.location.y,
                layout.size.width,
                layout.size.height,
            ),
            style,
            text: row.text.clone(),
            handler: (index == 3).then_some(handler_id),
        });
        semantics.push(NormalizedSemanticNode {
            view_id: ViewId(row.id),
            parent: row.parent.map(ViewId),
            role: match index {
                0 => SemanticRole::Group,
                3 => SemanticRole::Button,
                _ => SemanticRole::Text,
            },
            label: match index {
                0 => None,
                3 => Some("Increment".into()),
                _ => row.text.clone(),
            },
            actions: if index == 3 {
                vec![SemanticAction::Activate]
            } else {
                Vec::new()
            },
            handler: (index == 3).then_some(handler_id),
        });
    }

    let button_rect = nodes[3].rect;
    let exact_semantics = canonical_json(&external.semantics)?;
    Ok(Candidate {
        projection_identity: projection_identity(external, state, &exact_semantics),
        projection: NormalizedProjection {
            ownership,
            stage: match external.stage {
                ExternalProjectionStage::Ready => ProjectionStage::Ready,
                ExternalProjectionStage::Interactive => ProjectionStage::Interactive,
            },
            state,
            observation_producer_sequence: external.observation_producer_sequence,
            terminal_producer_sequence: external.terminal_producer_sequence,
            acknowledged_host_sequence: external.acknowledged_host_sequence,
            nodes,
            semantics,
        },
        frames: candidate_frames,
        button_rect,
        exact_semantics,
    })
}

fn projection_identity(
    external: &ExternalRootProjection,
    state: CounterState,
    exact_semantics: &str,
) -> Value {
    let protocol_frames = external
        .protocol_frames
        .iter()
        .map(|frame| {
            json!({
                "acknowledged_host_sequence": frame.acknowledged_host_sequence,
                "generation": frame.generation,
                "kind": match frame.kind {
                    ExternalProtocolFrameKind::FullSnapshot => "full-snapshot",
                    ExternalProtocolFrameKind::Incremental => "incremental",
                },
                "payload_bytes": frame.payload.len(),
                "payload_schema": frame.payload_schema,
                "payload_sha256": hex_digest(Sha256::digest(&frame.payload)),
                "producer_sequence": frame.producer_sequence
            })
        })
        .collect::<Vec<_>>();
    let handlers = external
        .handlers
        .iter()
        .map(|handler| {
            json!({
                "generation": handler.generation(),
                "handler_id": handler.handler_id(),
                "root_id": handler.root_id(),
                "test_id": handler.test_id()
            })
        })
        .collect::<Vec<_>>();
    json!({
        "acknowledged_host_sequence": external.acknowledged_host_sequence,
        "fixture_id": external.fixture_id,
        "generation": external.generation,
        "handlers": handlers,
        "observation_producer_sequence": external.observation_producer_sequence,
        "producer": external.producer,
        "protocol_frames": protocol_frames,
        "root_id": external.root_id,
        "semantics_sha256": hex_digest(Sha256::digest(exact_semantics.as_bytes())),
        "stage": match external.stage {
            ExternalProjectionStage::Ready => "ready",
            ExternalProjectionStage::Interactive => "interactive",
        },
        "state": format!("count-{}", state.value()),
        "terminal_producer_sequence": external.terminal_producer_sequence
    })
}

#[derive(Clone, Copy, Debug)]
enum CounterFrame {
    Ready,
    Interactive(u32),
}

fn require_protocol_header(
    declared_op_count: u16,
    decoded_op_count: usize,
    parsed_op_count: usize,
    root_id: u32,
) -> Result<()> {
    if usize::from(declared_op_count) != decoded_op_count
        || decoded_op_count != parsed_op_count
        || root_id != 0
    {
        return Err("protocol header/decode/root counts are inconsistent".into());
    }
    Ok(())
}

// @ref LLP 0149#exact-initial-ready-allowlist — initial startup publishes the
// pending mount batch, including the repeated root create at operation 22 and
// first-seen dirty-parent flush order; it is not the reconnect snapshot.
// @ref LLP 0150#exact-initial-ready-allowlist — Rust preserve-order lowering
// fixes the increment slice as testId, label, role, then the issued binding.
fn counter_ready_operation_fixture(handler_id: u32) -> Vec<ParsedOp> {
    vec![
        ParsedOp::CreateView {
            view_id: 0,
            node_type: NodeType::View,
        },
        ParsedOp::CreateView {
            view_id: 1,
            node_type: NodeType::View,
        },
        ParsedOp::SetStyle {
            view_id: 1,
            styles: counter_style_fixture(0x0000_0003_2004_43c3, 0x300),
        },
        ParsedOp::SetProp {
            view_id: 1,
            key: "testId".into(),
            value: PropValue::String(EXACT_COUNTER_ROOT_TEST_ID.into()),
        },
        ParsedOp::CreateView {
            view_id: 2,
            node_type: NodeType::Text,
        },
        ParsedOp::SetStyle {
            view_id: 2,
            styles: counter_style_fixture(0x1800_8000_0004_4000, 0x300),
        },
        ParsedOp::SetProp {
            view_id: 2,
            key: "testId".into(),
            value: PropValue::String(EXACT_COUNTER_COUNT_TEST_ID.into()),
        },
        ParsedOp::CreateView {
            view_id: 3,
            node_type: NodeType::Text,
        },
        ParsedOp::SetProp {
            view_id: 3,
            key: "text".into(),
            value: PropValue::String("Count: 0".into()),
        },
        ParsedOp::SetStyle {
            view_id: 3,
            styles: counter_style_fixture(0x0800_8000_0000_0000, 0x100),
        },
        ParsedOp::CreateView {
            view_id: 4,
            node_type: NodeType::Pressable,
        },
        ParsedOp::SetStyle {
            view_id: 4,
            styles: counter_style_fixture(0x1000_0030_a004_43c0, 0x300),
        },
        ParsedOp::SetProp {
            view_id: 4,
            key: "testId".into(),
            value: PropValue::String(EXACT_COUNTER_HANDLER_TEST_ID.into()),
        },
        ParsedOp::SetProp {
            view_id: 4,
            key: "accessibilityLabel".into(),
            value: PropValue::String("Increment".into()),
        },
        ParsedOp::SetProp {
            view_id: 4,
            key: "accessibilityRole".into(),
            value: PropValue::String("button".into()),
        },
        ParsedOp::BindEvent {
            view_id: 4,
            event_type: EventType::Press,
            handler_id,
        },
        ParsedOp::CreateView {
            view_id: 5,
            node_type: NodeType::Text,
        },
        ParsedOp::SetStyle {
            view_id: 5,
            styles: counter_style_fixture(0x0000_0000_0004_4000, 0x300),
        },
        ParsedOp::SetProp {
            view_id: 5,
            key: "selectable".into(),
            value: PropValue::String("false".into()),
        },
        ParsedOp::CreateView {
            view_id: 6,
            node_type: NodeType::Text,
        },
        ParsedOp::SetProp {
            view_id: 6,
            key: "text".into(),
            value: PropValue::String("Increment".into()),
        },
        ParsedOp::SetStyle {
            view_id: 6,
            styles: counter_style_fixture(0, 0x100),
        },
        ParsedOp::CreateView {
            view_id: 0,
            node_type: NodeType::View,
        },
        ParsedOp::SetChildren {
            view_id: 0,
            children: vec![1],
        },
        ParsedOp::SetChildren {
            view_id: 1,
            children: vec![2, 4],
        },
        ParsedOp::SetChildren {
            view_id: 2,
            children: vec![3],
        },
        ParsedOp::SetChildren {
            view_id: 4,
            children: vec![5],
        },
        ParsedOp::SetChildren {
            view_id: 5,
            children: vec![6],
        },
        ParsedOp::SetStyle {
            view_id: 0,
            styles: counter_root_style_fixture(),
        },
        ParsedOp::ComputeLayout {
            view_id: 0,
            width: WIDTH as f32,
            height: HEIGHT as f32,
        },
    ]
}

// @ref LLP 0150#required-producer-parity-and-adversarial-fixtures — preserve
// the 29-operation reconnect/postorder shape only as a negative Ready fixture,
// but model its own operations 13–15 with the authoritative Rust order.
fn counter_reconnect_operation_fixture(handler_id: u32) -> Vec<ParsedOp> {
    vec![
        ParsedOp::CreateView {
            view_id: 0,
            node_type: NodeType::View,
        },
        ParsedOp::CreateView {
            view_id: 1,
            node_type: NodeType::View,
        },
        ParsedOp::SetStyle {
            view_id: 1,
            styles: counter_style_fixture(0x0000_0003_2004_43c3, 0x300),
        },
        ParsedOp::SetProp {
            view_id: 1,
            key: "testId".into(),
            value: PropValue::String(EXACT_COUNTER_ROOT_TEST_ID.into()),
        },
        ParsedOp::CreateView {
            view_id: 2,
            node_type: NodeType::Text,
        },
        ParsedOp::SetStyle {
            view_id: 2,
            styles: counter_style_fixture(0x1800_8000_0004_4000, 0x300),
        },
        ParsedOp::SetProp {
            view_id: 2,
            key: "testId".into(),
            value: PropValue::String(EXACT_COUNTER_COUNT_TEST_ID.into()),
        },
        ParsedOp::CreateView {
            view_id: 3,
            node_type: NodeType::Text,
        },
        ParsedOp::SetProp {
            view_id: 3,
            key: "text".into(),
            value: PropValue::String("Count: 0".into()),
        },
        ParsedOp::SetStyle {
            view_id: 3,
            styles: counter_style_fixture(0x0800_8000_0000_0000, 0x100),
        },
        ParsedOp::SetChildren {
            view_id: 2,
            children: vec![3],
        },
        ParsedOp::CreateView {
            view_id: 4,
            node_type: NodeType::Pressable,
        },
        ParsedOp::SetStyle {
            view_id: 4,
            styles: counter_style_fixture(0x1000_0030_a004_43c0, 0x300),
        },
        ParsedOp::SetProp {
            view_id: 4,
            key: "testId".into(),
            value: PropValue::String(EXACT_COUNTER_HANDLER_TEST_ID.into()),
        },
        ParsedOp::SetProp {
            view_id: 4,
            key: "accessibilityLabel".into(),
            value: PropValue::String("Increment".into()),
        },
        ParsedOp::SetProp {
            view_id: 4,
            key: "accessibilityRole".into(),
            value: PropValue::String("button".into()),
        },
        ParsedOp::BindEvent {
            view_id: 4,
            event_type: EventType::Press,
            handler_id,
        },
        ParsedOp::CreateView {
            view_id: 5,
            node_type: NodeType::Text,
        },
        ParsedOp::SetStyle {
            view_id: 5,
            styles: counter_style_fixture(0x0000_0000_0004_4000, 0x300),
        },
        ParsedOp::SetProp {
            view_id: 5,
            key: "selectable".into(),
            value: PropValue::String("false".into()),
        },
        ParsedOp::CreateView {
            view_id: 6,
            node_type: NodeType::Text,
        },
        ParsedOp::SetProp {
            view_id: 6,
            key: "text".into(),
            value: PropValue::String("Increment".into()),
        },
        ParsedOp::SetStyle {
            view_id: 6,
            styles: counter_style_fixture(0, 0x100),
        },
        ParsedOp::SetChildren {
            view_id: 5,
            children: vec![6],
        },
        ParsedOp::SetChildren {
            view_id: 4,
            children: vec![5],
        },
        ParsedOp::SetChildren {
            view_id: 1,
            children: vec![2, 4],
        },
        ParsedOp::SetChildren {
            view_id: 0,
            children: vec![1],
        },
        ParsedOp::SetStyle {
            view_id: 0,
            styles: counter_root_style_fixture(),
        },
        ParsedOp::ComputeLayout {
            view_id: 0,
            width: WIDTH as f32,
            height: HEIGHT as f32,
        },
    ]
}

fn counter_interactive_operation_fixture() -> Vec<ParsedOp> {
    vec![
        ParsedOp::SetProp {
            view_id: 3,
            key: "text".into(),
            value: PropValue::String("Count: 1".into()),
        },
        ParsedOp::ComputeLayout {
            view_id: 0,
            width: WIDTH as f32,
            height: HEIGHT as f32,
        },
    ]
}

fn counter_style_fixture(
    style_mask_lo: u64,
    style_mask_hi: u64,
) -> exact_kernel::style::StyleProps {
    exact_kernel::style::StyleProps {
        style_mask_lo,
        style_mask_hi,
        ..Default::default()
    }
}

fn counter_root_style_fixture() -> exact_kernel::style::StyleProps {
    let mut styles = counter_style_fixture(0x0000_0000_0001_c003, 0);
    styles.width = Dimension::Points(WIDTH as f32);
    styles.height = Dimension::Points(HEIGHT as f32);
    styles.flex_direction = FlexDirection::Column;
    styles.justify_content = JustifyContent::FlexStart;
    styles.align_items = AlignItems::Stretch;
    styles
}

fn require_counter_operations(
    operations: &[ParsedOp],
    frame: CounterFrame,
    handler_id: u32,
) -> Result<()> {
    // @ref LLP 0150#exact-initial-ready-allowlist — this is the exact Rust
    // producer-specific initial pending-mount transaction, not a property map,
    // general opcode filter, or reconnect snapshot.
    let admitted = match frame {
        CounterFrame::Ready if operations.len() == 30 => [
            is_create(&operations[0], 0, NodeType::View),
            is_create(&operations[1], 1, NodeType::View),
            is_style(&operations[2], 1, 0x0000_0003_2004_43c3, 0x300),
            is_prop_string(&operations[3], 1, "testId", EXACT_COUNTER_ROOT_TEST_ID),
            is_create(&operations[4], 2, NodeType::Text),
            is_style(&operations[5], 2, 0x1800_8000_0004_4000, 0x300),
            is_prop_string(&operations[6], 2, "testId", EXACT_COUNTER_COUNT_TEST_ID),
            is_create(&operations[7], 3, NodeType::Text),
            is_prop_string(&operations[8], 3, "text", "Count: 0"),
            is_style(&operations[9], 3, 0x0800_8000_0000_0000, 0x100),
            is_create(&operations[10], 4, NodeType::Pressable),
            is_style(&operations[11], 4, 0x1000_0030_a004_43c0, 0x300),
            is_prop_string(&operations[12], 4, "testId", EXACT_COUNTER_HANDLER_TEST_ID),
            is_prop_string(&operations[13], 4, "accessibilityLabel", "Increment"),
            is_prop_string(&operations[14], 4, "accessibilityRole", "button"),
            is_bind_press(&operations[15], 4, handler_id),
            is_create(&operations[16], 5, NodeType::Text),
            is_style(&operations[17], 5, 0x0000_0000_0004_4000, 0x300),
            is_prop_string(&operations[18], 5, "selectable", "false"),
            is_create(&operations[19], 6, NodeType::Text),
            is_prop_string(&operations[20], 6, "text", "Increment"),
            is_style(&operations[21], 6, 0, 0x100),
            is_create(&operations[22], 0, NodeType::View),
            is_children(&operations[23], 0, &[1]),
            is_children(&operations[24], 1, &[2, 4]),
            is_children(&operations[25], 2, &[3]),
            is_children(&operations[26], 4, &[5]),
            is_children(&operations[27], 5, &[6]),
            is_root_style(&operations[28]),
            is_layout(&operations[29], 0, WIDTH as f32, HEIGHT as f32),
        ]
        .into_iter()
        .enumerate()
        .find_map(|(index, ok)| (!ok).then_some(index)),
        CounterFrame::Interactive(value) if operations.len() == 2 => [
            is_prop_string(&operations[0], 3, "text", &format!("Count: {value}")),
            is_layout(&operations[1], 0, WIDTH as f32, HEIGHT as f32),
        ]
        .into_iter()
        .enumerate()
        .find_map(|(index, ok)| (!ok).then_some(index)),
        _ => {
            return Err(format!(
                "counter {frame:?} frame has {} operations, outside the exact allowlist",
                operations.len()
            ))
        }
    };
    if let Some(index) = admitted {
        return Err(format!(
            "counter {frame:?} operation {index} differs from the exact allowlist: {:?}",
            operations[index]
        ));
    }
    Ok(())
}

fn is_create(operation: &ParsedOp, id: u32, expected_type: NodeType) -> bool {
    matches!(
        operation,
        ParsedOp::CreateView { view_id, node_type }
            if *view_id == id && *node_type == expected_type
    )
}

fn is_style(operation: &ParsedOp, id: u32, mask_lo: u64, mask_hi: u64) -> bool {
    matches!(
        operation,
        ParsedOp::SetStyle { view_id, styles }
            if *view_id == id
                && styles.style_mask_lo == mask_lo
                && styles.style_mask_hi == mask_hi
    )
}

fn is_root_style(operation: &ParsedOp) -> bool {
    matches!(
        operation,
        ParsedOp::SetStyle { view_id, styles }
            if *view_id == 0
                && styles.style_mask_lo == 0x0000_0000_0001_c003
                && styles.style_mask_hi == 0
                && styles.width == Dimension::Points(WIDTH as f32)
                && styles.height == Dimension::Points(HEIGHT as f32)
                && styles.flex_direction == FlexDirection::Column
                && styles.justify_content == JustifyContent::FlexStart
                && styles.align_items == AlignItems::Stretch
    )
}

fn is_prop_string(operation: &ParsedOp, id: u32, expected_key: &str, expected: &str) -> bool {
    matches!(
        operation,
        ParsedOp::SetProp {
            view_id,
            key,
            value: PropValue::String(value),
        } if *view_id == id && key == expected_key && value == expected
    )
}

fn is_children(operation: &ParsedOp, id: u32, expected: &[u32]) -> bool {
    matches!(
        operation,
        ParsedOp::SetChildren { view_id, children }
            if *view_id == id && children.as_slice() == expected
    )
}

fn is_bind_press(operation: &ParsedOp, id: u32, expected_handler: u32) -> bool {
    matches!(
        operation,
        ParsedOp::BindEvent {
            view_id,
            event_type,
            handler_id,
        } if *view_id == id
            && *event_type == EventType::Press
            && *handler_id == expected_handler
    )
}

fn is_layout(operation: &ParsedOp, id: u32, expected_width: f32, expected_height: f32) -> bool {
    matches!(
        operation,
        ParsedOp::ComputeLayout {
            view_id,
            width,
            height,
        } if *view_id == id && *width == expected_width && *height == expected_height
    )
}

fn json_values_equal(actual: &Value, expected: &Value) -> bool {
    match (actual, expected) {
        (Value::Number(actual), Value::Number(expected)) => actual.as_f64() == expected.as_f64(),
        (Value::Array(actual), Value::Array(expected)) => {
            actual.len() == expected.len()
                && actual
                    .iter()
                    .zip(expected)
                    .all(|(actual, expected)| json_values_equal(actual, expected))
        }
        (Value::Object(actual), Value::Object(expected)) => {
            actual.len() == expected.len()
                && actual.iter().all(|(key, actual)| {
                    expected
                        .get(key)
                        .is_some_and(|expected| json_values_equal(actual, expected))
                })
        }
        _ => actual == expected,
    }
}

fn parse_text_input_semantics(value: &Value) -> Result<(Vec<SemanticRow>, String, bool, String)> {
    let root = value
        .as_object()
        .ok_or_else(|| "Exact text-input semantics root is not an object".to_owned())?;
    require_object_keys(root, &["children", "props", "style", "type", "viewId"], &[])?;
    if root.get("viewId").and_then(Value::as_u64) != Some(0)
        || root.get("type").and_then(Value::as_str) != Some("View")
        || root.get("props") != Some(&json!({"rootId": 0}))
        || !root
            .get("style")
            .and_then(Value::as_object)
            .is_some_and(Map::is_empty)
    {
        return Err("Exact text-input synthetic root identity drifted".into());
    }
    let root_children = root
        .get("children")
        .and_then(Value::as_array)
        .ok_or_else(|| "Exact text-input synthetic-root children are absent".to_owned())?;
    if root_children.len() != 1 {
        return Err("text-input semantics must have one synthetic-root child".into());
    }
    let mut rows = Vec::new();
    flatten_text_input_semantic_node(&root_children[0], None, 0, &mut rows)?;
    if rows.len() != 6 || rows.iter().map(|row| row.id).collect::<Vec<_>>() != [1, 2, 3, 4, 5, 6] {
        return Err("text-input material view IDs must be exactly 1 through 6".into());
    }
    let expected_parents = [None, Some(1), Some(2), Some(1), Some(1), Some(5)];
    let expected_tags = ["View", "Text", "Text", "TextInput", "Text", "Text"];
    let expected_tests = [
        Some(EXACT_TEXT_INPUT_ROOT_TEST_ID),
        None,
        None,
        Some(EXACT_TEXT_INPUT_FIELD_TEST_ID),
        Some("rust-text-input-status"),
        None,
    ];
    for index in 0..6 {
        if rows[index].parent != expected_parents[index]
            || rows[index].tag != expected_tags[index]
            || rows[index].test_id.as_deref() != expected_tests[index]
        {
            return Err("Exact text-input semantic topology/test identity drifted".into());
        }
    }
    if rows[0].children != [2, 4, 5]
        || rows[1].children != [3]
        || !rows[2].children.is_empty()
        || !rows[3].children.is_empty()
        || rows[4].children != [6]
        || !rows[5].children.is_empty()
    {
        return Err("Exact text-input semantic child order drifted".into());
    }
    let value = rows[3]
        .props
        .get("value")
        .and_then(Value::as_str)
        .ok_or_else(|| "Exact text-input value is not a string".to_owned())?
        .to_owned();
    if value.len() > TEXT_INPUT_MAX_CHARACTERS
        || !value.bytes().all(|byte| byte.is_ascii_alphabetic())
    {
        return Err("Exact text-input value exceeds the bounded Latin contract".into());
    }
    let status = rows[4]
        .text
        .clone()
        .ok_or_else(|| "Exact text-input status text is absent".to_owned())?;
    let focused = match status.as_str() {
        "Tap the field to edit" => false,
        "Editing: keyboard ready" => true,
        _ => return Err("Exact text-input status is outside the admitted focus states".into()),
    };
    let expected_props = [
        json!({"testId": EXACT_TEXT_INPUT_ROOT_TEST_ID}),
        json!({"accessibilityLabel": "Name"}),
        json!({}),
        json!({
            "value": value,
            "placeholder": "Type a name",
            "testId": EXACT_TEXT_INPUT_FIELD_TEST_ID,
            "accessibilityLabel": "Short Latin name"
        }),
        json!({"testId": "rust-text-input-status"}),
        json!({}),
    ];
    let accent = if focused {
        json!({"r": 245, "g": 158, "b": 11, "a": 255})
    } else {
        json!({"r": 100, "g": 116, "b": 139, "a": 255})
    };
    let expected_styles = [
        json!({
            "flexDirection": "column", "flexShrink": 0, "direction": "ltr",
            "writingMode": "horizontal-tb", "width": {"type": "percent", "value": 100},
            "height": {"type": "percent", "value": 100},
            "paddingTop": {"type": "points", "value": 16},
            "paddingRight": {"type": "points", "value": 16},
            "paddingBottom": {"type": "points", "value": 16},
            "paddingLeft": {"type": "points", "value": 16},
            "rowGap": 8, "columnGap": 8,
            "backgroundColor": {"r": 15, "g": 23, "b": 42, "a": 255}
        }),
        json!({
            "flexDirection": "column", "flexShrink": 0, "direction": "ltr",
            "writingMode": "horizontal-tb", "height": {"type": "points", "value": 24},
            "fontSize": 20, "textColor": {"r": 248, "g": 250, "b": 252, "a": 255},
            "fontWeight": 700
        }),
        json!({}),
        json!({
            "flexDirection": "column", "flexShrink": 0, "direction": "ltr",
            "writingMode": "horizontal-tb", "width": {"type": "percent", "value": 100},
            "height": {"type": "points", "value": 48},
            "paddingTop": {"type": "points", "value": 10},
            "paddingRight": {"type": "points", "value": 10},
            "paddingBottom": {"type": "points", "value": 10},
            "paddingLeft": {"type": "points", "value": 10},
            "backgroundColor": {"r": 30, "g": 41, "b": 59, "a": 255},
            "borderRadius": 8, "borderWidth": 2, "borderColor": accent,
            "fontSize": 20, "textColor": {"r": 248, "g": 250, "b": 252, "a": 255}
        }),
        json!({
            "flexDirection": "column", "flexShrink": 0, "direction": "ltr",
            "writingMode": "horizontal-tb", "height": {"type": "points", "value": 20},
            "fontSize": 14, "textColor": accent
        }),
        json!({}),
    ];
    for index in 0..6 {
        if !json_values_equal(
            &Value::Object(rows[index].props.clone()),
            &expected_props[index],
        ) || !json_values_equal(
            &Value::Object(rows[index].style.clone()),
            &expected_styles[index],
        ) || rows[index].behaviors.is_some()
        {
            return Err(format!(
                "Exact text-input public props/style drifted at material view {}",
                rows[index].id
            ));
        }
    }
    let aggregate = format!("Name{status}");
    if rows[0].text.as_deref() != Some(aggregate.as_str())
        || rows[1].text.as_deref() != Some("Name")
        || rows[2].text.as_deref() != Some("Name")
        || rows[3].text.is_some()
        || rows[5].text.as_deref() != Some(status.as_str())
    {
        return Err("Exact text-input semantic text join drifted".into());
    }
    Ok((rows, value, focused, status.clone()))
}

fn flatten_text_input_semantic_node(
    value: &Value,
    parent: Option<u32>,
    depth: usize,
    rows: &mut Vec<SemanticRow>,
) -> Result<()> {
    if depth >= 5 || rows.len() >= 6 {
        return Err("Exact text-input semantics exceeds its six-node bound".into());
    }
    let object = value
        .as_object()
        .ok_or_else(|| "Exact text-input semantic node is not an object".to_owned())?;
    require_object_keys(
        object,
        &["children", "props", "style", "type", "viewId"],
        &["behaviors", "text"],
    )?;
    let id = u32::try_from(
        object
            .get("viewId")
            .and_then(Value::as_u64)
            .ok_or_else(|| "text-input semantic viewId is invalid".to_owned())?,
    )
    .map_err(|_| "text-input semantic viewId exceeds u32".to_owned())?;
    if id == 0 || rows.iter().any(|row| row.id == id) {
        return Err("text-input semantic viewId is zero or duplicated".into());
    }
    let props = object
        .get("props")
        .and_then(Value::as_object)
        .ok_or_else(|| "text-input semantic props are not an object".to_owned())?;
    for key in props.keys() {
        if !matches!(
            key.as_str(),
            "value" | "placeholder" | "testId" | "accessibilityLabel"
        ) {
            return Err(format!("unsupported text-input semantic prop {key}"));
        }
    }
    if object.get("behaviors").is_some() {
        return Err("text-input semantic behaviors are not admitted".into());
    }
    let children = object
        .get("children")
        .and_then(Value::as_array)
        .ok_or_else(|| "text-input semantic children are not an array".to_owned())?;
    if children.len() > 3 {
        return Err("text-input semantic child cardinality exceeds three".into());
    }
    let child_ids = children
        .iter()
        .map(|child| {
            u32::try_from(
                child
                    .get("viewId")
                    .and_then(Value::as_u64)
                    .ok_or_else(|| "text-input child viewId is invalid".to_owned())?,
            )
            .map_err(|_| "text-input child viewId exceeds u32".to_owned())
        })
        .collect::<Result<Vec<_>>>()?;
    rows.push(SemanticRow {
        id,
        parent,
        tag: object
            .get("type")
            .and_then(Value::as_str)
            .ok_or_else(|| "text-input semantic type is absent".to_owned())?
            .to_owned(),
        test_id: json_string(props, "testId")?,
        accessibility_role: None,
        accessibility_label: json_string(props, "accessibilityLabel")?,
        text: object
            .get("text")
            .map(|value| {
                value
                    .as_str()
                    .map(str::to_owned)
                    .ok_or_else(|| "text-input semantic text is not a string".to_owned())
            })
            .transpose()?,
        children: child_ids,
        props: props.clone(),
        style: object
            .get("style")
            .and_then(Value::as_object)
            .ok_or_else(|| "text-input semantic style is not an object".to_owned())?
            .clone(),
        behaviors: None,
    });
    for child in children {
        flatten_text_input_semantic_node(child, Some(id), depth + 1, rows)?;
    }
    Ok(())
}

fn parse_direct_scroll_semantics(value: &Value) -> Result<(Vec<SemanticRow>, f64)> {
    let root = value
        .as_object()
        .ok_or_else(|| "Exact direct-scroll semantics root is not an object".to_owned())?;
    require_object_keys(root, &["children", "props", "style", "type", "viewId"], &[])?;
    let root_props = root
        .get("props")
        .and_then(Value::as_object)
        .ok_or_else(|| "direct-scroll synthetic-root props are not an object".to_owned())?;
    if root.get("viewId").and_then(Value::as_u64) != Some(0)
        || root.get("type").and_then(Value::as_str) != Some("View")
        || root_props != &Map::from_iter([("rootId".into(), json!(0))])
        || !root
            .get("style")
            .and_then(Value::as_object)
            .is_some_and(Map::is_empty)
    {
        return Err("Exact direct-scroll synthetic root identity drifted".into());
    }
    let root_children = root
        .get("children")
        .and_then(Value::as_array)
        .ok_or_else(|| "direct-scroll synthetic-root children are absent".to_owned())?;
    if root_children.len() != 1 {
        return Err("direct-scroll semantics must have one synthetic-root child".into());
    }
    let mut rows = Vec::new();
    flatten_scroll_semantic_node(&root_children[0], None, 0, &mut rows)?;
    if rows.len() != 122
        || rows.iter().map(|row| row.id).collect::<Vec<_>>() != (1..=122).collect::<Vec<_>>()
    {
        return Err("direct-scroll material view IDs must be exactly 1 through 122".into());
    }
    let aggregate = (1..=SCROLL_ITEM_COUNT)
        .map(|index| format!("Item {index}"))
        .collect::<String>();
    if rows[0].parent.is_some()
        || rows[0].tag != "View"
        || rows[0].test_id.as_deref() != Some(EXACT_SCROLL_ROOT_TEST_ID)
        || rows[0].children != [2]
        || rows[0].text.as_deref() != Some(aggregate.as_str())
        || rows[1].parent != Some(1)
        || rows[1].tag != "ScrollView"
        || rows[1].test_id.as_deref() != Some(EXACT_SCROLL_HANDLER_TEST_ID)
        || rows[1].accessibility_label.as_deref() != Some("Direct manipulation list")
        || rows[1].accessibility_role.is_some()
        || rows[1].children
            != (0..SCROLL_ITEM_COUNT as u32)
                .map(|i| 3 + i * 3)
                .collect::<Vec<_>>()[..]
        || rows[1].text.as_deref() != Some(aggregate.as_str())
    {
        return Err("direct-scroll root/region semantics drifted".into());
    }
    let root_style = json!({
        "direction": "ltr", "flexDirection": "column", "flexShrink": 0.0,
        "height": {"type": "percent", "value": 100.0},
        "width": {"type": "percent", "value": 100.0},
        "writingMode": "horizontal-tb"
    });
    if !json_values_equal(&Value::Object(rows[0].style.clone()), &root_style) {
        return Err(format!(
            "direct-scroll root style drifted: {}",
            Value::Object(rows[0].style.clone())
        ));
    }
    let padding_top = rows[1]
        .style
        .get("paddingTop")
        .and_then(Value::as_object)
        .filter(|value| value.get("type").and_then(Value::as_str) == Some("points"))
        .and_then(|value| value.get("value"))
        .and_then(Value::as_f64)
        .ok_or_else(|| "direct-scroll region paddingTop is not a point value".to_owned())?;
    // Keep the raw f64 wire value: the adapter validates in the padding
    // domain bit-exactly against the producer's `16.0 + offset` arithmetic.
    if !padding_top.is_finite()
        || !((16.0 + SCROLL_MIN_OFFSET)..=(16.0 + SCROLL_MAX_OFFSET)).contains(&padding_top)
    {
        return Err("direct-scroll paddingTop is outside the scroll range".into());
    }
    let region_style = json!({
        "backgroundColor": {"a": 255, "b": 39, "g": 24, "r": 17},
        "columnGap": 8.0, "direction": "ltr", "flexDirection": "column", "flexShrink": 0.0,
        "height": {"type": "percent", "value": 100.0}, "overflow": "scroll",
        "paddingBottom": {"type": "points", "value": 16.0},
        "paddingLeft": {"type": "points", "value": 16.0},
        "paddingRight": {"type": "points", "value": 16.0},
        "paddingTop": {"type": "points", "value": padding_top},
        "rowGap": 8.0, "width": {"type": "percent", "value": 100.0},
        "writingMode": "horizontal-tb"
    });
    if !json_values_equal(&Value::Object(rows[1].style.clone()), &region_style) {
        return Err("direct-scroll region style drifted".into());
    }
    let row_style = json!({
        "backgroundColor": {"a": 255, "b": 55, "g": 41, "r": 31}, "borderRadius": 6.0,
        "direction": "ltr", "flexDirection": "column", "flexShrink": 0.0,
        "height": {"type": "points", "value": 36.0},
        "paddingBottom": {"type": "points", "value": 8.0},
        "paddingLeft": {"type": "points", "value": 8.0},
        "paddingRight": {"type": "points", "value": 8.0},
        "paddingTop": {"type": "points", "value": 8.0},
        "width": {"type": "percent", "value": 100.0}, "writingMode": "horizontal-tb"
    });
    let text_style = json!({
        "direction": "ltr", "flexDirection": "column", "flexShrink": 0.0, "fontSize": 16.0,
        "fontWeight": 400, "height": {"type": "points", "value": 20.0},
        "textColor": {"a": 255, "b": 251, "g": 250, "r": 249},
        "width": {"type": "percent", "value": 100.0}, "writingMode": "horizontal-tb"
    });
    for index in 0..SCROLL_ITEM_COUNT {
        let base = 2 + index * 3;
        let row = &rows[base];
        let text = &rows[base + 1];
        let raw = &rows[base + 2];
        let row_id = 3 + index as u32 * 3;
        let label = format!("Item {}", index + 1);
        if row.id != row_id
            || row.parent != Some(2)
            || row.tag != "View"
            || row.test_id.as_deref()
                != Some(format!("rust-direct-scroll-item-{}", index + 1).as_str())
            || row.accessibility_role.as_deref() != Some("listitem")
            || row.accessibility_label.is_some()
            || row.children != [row_id + 1]
            || row.text.as_deref() != Some(label.as_str())
            || row
                .behaviors
                .as_ref()
                .map(|value| Value::Object(value.clone()))
                != Some(json!({"accessibilityRole": "listitem"}))
            || !json_values_equal(&Value::Object(row.style.clone()), &row_style)
            || text.parent != Some(row_id)
            || text.tag != "Text"
            || text.test_id.is_some()
            || text.accessibility_label.as_deref() != Some(label.as_str())
            || text.accessibility_role.is_some()
            || text.children != [row_id + 2]
            || text.text.as_deref() != Some(label.as_str())
            || text.behaviors.is_some()
            || !json_values_equal(&Value::Object(text.style.clone()), &text_style)
            || raw.parent != Some(row_id + 1)
            || raw.tag != "Text"
            || !raw.props.is_empty()
            || !raw.children.is_empty()
            || raw.text.as_deref() != Some(label.as_str())
            || raw.behaviors.is_some()
            || !raw.style.is_empty()
        {
            return Err(format!(
                "direct-scroll item {} semantics drifted",
                index + 1
            ));
        }
    }
    Ok((rows, padding_top))
}

fn flatten_scroll_semantic_node(
    value: &Value,
    parent: Option<u32>,
    depth: usize,
    rows: &mut Vec<SemanticRow>,
) -> Result<()> {
    if depth >= 5 || rows.len() >= 122 {
        return Err("Exact direct-scroll semantics exceeds its 122-node bound".into());
    }
    let object = value
        .as_object()
        .ok_or_else(|| "Exact direct-scroll semantic node is not an object".to_owned())?;
    require_object_keys(
        object,
        &["children", "props", "style", "type", "viewId"],
        &["behaviors", "text"],
    )?;
    let id = u32::try_from(
        object
            .get("viewId")
            .and_then(Value::as_u64)
            .ok_or_else(|| "direct-scroll semantic viewId is invalid".to_owned())?,
    )
    .map_err(|_| "direct-scroll semantic viewId exceeds u32".to_owned())?;
    if id == 0 || rows.iter().any(|row| row.id == id) {
        return Err("direct-scroll semantic viewId is zero or duplicated".into());
    }
    let props = object
        .get("props")
        .and_then(Value::as_object)
        .ok_or_else(|| "direct-scroll semantic props are not an object".to_owned())?;
    for key in props.keys() {
        if !matches!(
            key.as_str(),
            "testId" | "accessibilityRole" | "accessibilityLabel"
        ) {
            return Err(format!("unsupported direct-scroll semantic prop {key}"));
        }
    }
    match object.get("behaviors") {
        None => {}
        Some(Value::Object(behaviors))
            if behaviors.len() == 1
                && behaviors.get("accessibilityRole") == props.get("accessibilityRole") => {}
        Some(_) => return Err("direct-scroll semantic behaviors drifted".into()),
    }
    let children = object
        .get("children")
        .and_then(Value::as_array)
        .ok_or_else(|| "direct-scroll semantic children are not an array".to_owned())?;
    if children.len() > SCROLL_ITEM_COUNT {
        return Err("direct-scroll semantic child cardinality exceeds eight".into());
    }
    let child_ids = children
        .iter()
        .map(|child| {
            u32::try_from(
                child
                    .get("viewId")
                    .and_then(Value::as_u64)
                    .ok_or_else(|| "direct-scroll child viewId is invalid".to_owned())?,
            )
            .map_err(|_| "direct-scroll child viewId exceeds u32".to_owned())
        })
        .collect::<Result<Vec<_>>>()?;
    rows.push(SemanticRow {
        id,
        parent,
        tag: object
            .get("type")
            .and_then(Value::as_str)
            .ok_or_else(|| "direct-scroll semantic type is absent".to_owned())?
            .to_owned(),
        test_id: json_string(props, "testId")?,
        accessibility_role: json_string(props, "accessibilityRole")?,
        accessibility_label: json_string(props, "accessibilityLabel")?,
        text: object
            .get("text")
            .map(|value| {
                value
                    .as_str()
                    .map(str::to_owned)
                    .ok_or_else(|| "direct-scroll semantic text is not a string".to_owned())
            })
            .transpose()?,
        children: child_ids,
        props: props.clone(),
        style: object
            .get("style")
            .and_then(Value::as_object)
            .ok_or_else(|| "direct-scroll semantic style is not an object".to_owned())?
            .clone(),
        behaviors: object.get("behaviors").map(|value| {
            value
                .as_object()
                .expect("direct-scroll behaviors validated")
                .clone()
        }),
    });
    for child in children {
        flatten_scroll_semantic_node(child, Some(id), depth + 1, rows)?;
    }
    Ok(())
}

fn parse_counter_semantics(value: &Value) -> Result<Vec<SemanticRow>> {
    let root = value
        .as_object()
        .ok_or_else(|| "Exact semantics root is not an object".to_owned())?;
    require_object_keys(root, &["children", "props", "style", "type", "viewId"], &[])?;
    let root_props = root
        .get("props")
        .and_then(Value::as_object)
        .ok_or_else(|| "Exact semantics synthetic-root props are not an object".to_owned())?;
    if root.get("viewId").and_then(Value::as_u64) != Some(0)
        || root.get("type").and_then(Value::as_str) != Some("View")
        || root_props.get("rootId").and_then(Value::as_u64) != Some(0)
        || root_props.len() != 1
        || !root
            .get("style")
            .and_then(Value::as_object)
            .is_some_and(Map::is_empty)
    {
        return Err("Exact semantics synthetic root identity drifted".into());
    }
    let root_children = root
        .get("children")
        .and_then(Value::as_array)
        .ok_or_else(|| "Exact semantics root children are absent".to_owned())?;
    if root_children.len() != 1 {
        return Err("Exact counter semantics must have one synthetic-root child".into());
    }
    let mut rows = Vec::new();
    flatten_semantic_node(&root_children[0], None, 0, &mut rows)?;
    if rows.len() != 6 {
        return Err("Exact counter semantics must contain six material nodes".into());
    }
    if rows.iter().map(|row| row.id).collect::<Vec<_>>() != [1, 2, 3, 4, 5, 6] {
        return Err("Exact counter material view IDs must be exactly 1 through 6".into());
    }
    let expected_parents = [
        None,
        Some(rows[0].id),
        Some(rows[1].id),
        Some(rows[0].id),
        Some(rows[3].id),
        Some(rows[4].id),
    ];
    let expected_tags = ["View", "Text", "Text", "Pressable", "Text", "Text"];
    let expected_tests = [
        Some(EXACT_COUNTER_ROOT_TEST_ID),
        Some(EXACT_COUNTER_COUNT_TEST_ID),
        None,
        Some(EXACT_COUNTER_HANDLER_TEST_ID),
        None,
        None,
    ];
    for index in 0..6 {
        if rows[index].parent != expected_parents[index]
            || rows[index].tag != expected_tags[index]
            || rows[index].test_id.as_deref() != expected_tests[index]
        {
            return Err("Exact counter semantic topology/test identity drifted".into());
        }
    }
    if rows[0].children != vec![rows[1].id, rows[3].id]
        || rows[1].children != vec![rows[2].id]
        || rows[3].children != vec![rows[4].id]
        || rows[4].children != vec![rows[5].id]
        || !rows[2].children.is_empty()
        || !rows[5].children.is_empty()
    {
        return Err("Exact counter semantic child order drifted".into());
    }
    if rows[3].accessibility_role.as_deref() != Some("button")
        || rows[3].accessibility_label.as_deref() != Some("Increment")
    {
        return Err("Exact counter button semantics drifted".into());
    }
    let expected_props = [
        json!({"testId": EXACT_COUNTER_ROOT_TEST_ID}),
        json!({"testId": EXACT_COUNTER_COUNT_TEST_ID}),
        json!({}),
        json!({
            "testId": EXACT_COUNTER_HANDLER_TEST_ID,
            "accessibilityLabel": "Increment",
            "accessibilityRole": "button"
        }),
        json!({}),
        json!({}),
    ];
    let expected_styles = [
        json!({
            "backgroundColor": {"a": 255, "b": 39, "g": 24, "r": 17},
            "columnGap": 16,
            "direction": "ltr",
            "flexDirection": "column",
            "flexShrink": 0,
            "height": {"type": "percent", "value": 100},
            "paddingBottom": {"type": "points", "value": 24},
            "paddingLeft": {"type": "points", "value": 24},
            "paddingRight": {"type": "points", "value": 24},
            "paddingTop": {"type": "points", "value": 24},
            "rowGap": 16,
            "width": {"type": "percent", "value": 100},
            "writingMode": "horizontal-tb"
        }),
        json!({
            "direction": "ltr",
            "flexDirection": "column",
            "flexShrink": 0,
            "fontSize": 24,
            "fontWeight": 700,
            "textColor": {"a": 255, "b": 251, "g": 250, "r": 249},
            "writingMode": "horizontal-tb"
        }),
        json!({}),
        json!({
            "backgroundColor": {"a": 255, "b": 235, "g": 99, "r": 37},
            "borderColor": {"a": 255, "b": 250, "g": 165, "r": 96},
            "borderRadius": 8,
            "borderWidth": 1,
            "direction": "ltr",
            "flexDirection": "column",
            "flexShrink": 0,
            "paddingBottom": {"type": "points", "value": 12},
            "paddingLeft": {"type": "points", "value": 12},
            "paddingRight": {"type": "points", "value": 12},
            "paddingTop": {"type": "points", "value": 12},
            "textColor": {"a": 255, "b": 255, "g": 255, "r": 255},
            "writingMode": "horizontal-tb"
        }),
        json!({
            "direction": "ltr",
            "flexDirection": "column",
            "flexShrink": 0,
            "writingMode": "horizontal-tb"
        }),
        json!({}),
    ];
    for index in 0..6 {
        if Value::Object(rows[index].props.clone()) != expected_props[index]
            || Value::Object(rows[index].style.clone()) != expected_styles[index]
        {
            return Err(format!(
                "Exact counter public props/style drifted at material view {}",
                rows[index].id
            ));
        }
        let expected_behavior = (index == 3).then(|| json!({"accessibilityRole": "button"}));
        if rows[index]
            .behaviors
            .as_ref()
            .map(|value| Value::Object(value.clone()))
            != expected_behavior
        {
            return Err(format!(
                "Exact counter semantic behaviors drifted at material view {}",
                rows[index].id
            ));
        }
    }
    Ok(rows)
}

fn flatten_semantic_node(
    value: &Value,
    parent: Option<u32>,
    depth: usize,
    rows: &mut Vec<SemanticRow>,
) -> Result<()> {
    if depth >= 6 || rows.len() >= 6 {
        return Err("Exact semantics exceeds the six-node counter bound".into());
    }
    let object = value
        .as_object()
        .ok_or_else(|| "Exact semantic node is not an object".to_owned())?;
    require_object_keys(
        object,
        &["children", "props", "style", "type", "viewId"],
        &["behaviors", "text"],
    )?;
    let id = u32::try_from(
        object
            .get("viewId")
            .and_then(Value::as_u64)
            .ok_or_else(|| "semantic viewId is not an unsigned integer".to_owned())?,
    )
    .map_err(|_| "semantic viewId exceeds u32".to_owned())?;
    if id == 0 || rows.iter().any(|row| row.id == id) {
        return Err("semantic viewId is zero or duplicated".into());
    }
    let props = object
        .get("props")
        .and_then(Value::as_object)
        .ok_or_else(|| "semantic props are not an object".to_owned())?;
    for key in props.keys() {
        if !matches!(
            key.as_str(),
            "testId" | "accessibilityRole" | "accessibilityLabel"
        ) {
            return Err(format!("unsupported public semantic prop {key}"));
        }
    }
    match object.get("behaviors") {
        None => {}
        Some(Value::Object(behaviors))
            if behaviors.len() == 1
                && behaviors.get("accessibilityRole") == props.get("accessibilityRole") => {}
        Some(_) => {
            return Err("semantic behaviors differ from the admitted role projection".into())
        }
    }
    let children = object
        .get("children")
        .and_then(Value::as_array)
        .ok_or_else(|| "semantic children are not an array".to_owned())?;
    if children.len() > 2 {
        return Err("Exact counter semantic node exceeds the child-cardinality bound".into());
    }
    let child_ids = children
        .iter()
        .map(|child| {
            u32::try_from(
                child
                    .get("viewId")
                    .and_then(Value::as_u64)
                    .ok_or_else(|| "semantic child viewId is invalid".to_owned())?,
            )
            .map_err(|_| "semantic child viewId exceeds u32".to_owned())
        })
        .collect::<Result<Vec<_>>>()?;
    rows.push(SemanticRow {
        id,
        parent,
        tag: object
            .get("type")
            .and_then(Value::as_str)
            .ok_or_else(|| "semantic type is absent".to_owned())?
            .to_owned(),
        test_id: json_string(props, "testId")?,
        accessibility_role: json_string(props, "accessibilityRole")?,
        accessibility_label: json_string(props, "accessibilityLabel")?,
        text: object
            .get("text")
            .map(|value| {
                value
                    .as_str()
                    .map(str::to_owned)
                    .ok_or_else(|| "semantic text is not a string".to_owned())
            })
            .transpose()?,
        children: child_ids,
        props: props.clone(),
        style: object
            .get("style")
            .and_then(Value::as_object)
            .ok_or_else(|| "semantic style is not an object".to_owned())?
            .clone(),
        behaviors: object.get("behaviors").map(|value| {
            value
                .as_object()
                .expect("behaviors shape validated above")
                .clone()
        }),
    });
    for child in children {
        flatten_semantic_node(child, Some(id), depth + 1, rows)?;
    }
    Ok(())
}

fn require_object_keys(
    object: &Map<String, Value>,
    required: &[&str],
    optional: &[&str],
) -> Result<()> {
    for key in required {
        if !object.contains_key(*key) {
            return Err(format!("canonical semantic object omitted {key}"));
        }
    }
    for key in object.keys() {
        if !required.contains(&key.as_str()) && !optional.contains(&key.as_str()) {
            return Err(format!(
                "canonical semantic object contains unsupported key {key}"
            ));
        }
    }
    Ok(())
}

fn json_string(object: &Map<String, Value>, key: &str) -> Result<Option<String>> {
    object
        .get(key)
        .map(|value| {
            value
                .as_str()
                .map(str::to_owned)
                .ok_or_else(|| format!("semantic prop {key} is not a string"))
        })
        .transpose()
}

fn counter_state(rows: &[SemanticRow]) -> Result<CounterState> {
    let text = rows
        .get(1)
        .and_then(|row| row.text.as_deref())
        .ok_or_else(|| "counter semantics omitted aggregate count text".to_owned())?;
    let value = text
        .strip_prefix("Count: ")
        .ok_or_else(|| "counter semantics omitted the admitted Count prefix".to_owned())?
        .parse::<u32>()
        .map_err(|_| "counter semantics count is not an admitted u32".to_owned())?;
    let state = CounterState::new(value);
    let count_text = state.count_text();
    let aggregate_text = format!("{count_text}Increment");
    if rows[2].text.as_deref() != Some(count_text.as_str())
        || rows[3].text.as_deref() != Some("Increment")
        || rows[4].text.as_deref() != Some("Increment")
        || rows[5].text.as_deref() != Some("Increment")
        || rows[0].text.as_deref() != Some(aggregate_text.as_str())
    {
        return Err("counter semantic text join drifted".into());
    }
    Ok(state)
}

fn validate_kernel_root(kernel: &Kernel) -> Result<()> {
    let root = kernel
        .get_node(0)
        .ok_or_else(|| "Exact kernel omitted its synthetic viewport root".to_owned())?;
    let style = &root.styles;
    if root.id != 0
        || root.parent.is_some()
        || root.node_type != NodeType::View
        || root.children != [1]
        || !root.props.is_empty()
        || !root.event_handlers.is_empty()
        || style.style_mask_lo != 0x0000_0000_0001_c003
        || style.style_mask_hi != 0
        || style.width != Dimension::Points(WIDTH as f32)
        || style.height != Dimension::Points(HEIGHT as f32)
        || style.flex_direction != FlexDirection::Column
        || style.justify_content != JustifyContent::FlexStart
        || style.align_items != AlignItems::Stretch
    {
        return Err("Exact kernel synthetic viewport root drifted".into());
    }
    let layout = kernel
        .get_absolute_layout(0)
        .map_err(|error| format!("Exact synthetic-root layout failed: {error}"))?;
    if layout.location.x != 0.0
        || layout.location.y != 0.0
        || layout.size.width != WIDTH as f32
        || layout.size.height != HEIGHT as f32
    {
        return Err("Exact synthetic viewport layout drifted".into());
    }
    Ok(())
}

fn validate_kernel_node(
    index: usize,
    row: &SemanticRow,
    node: &Node,
    handler_id: u32,
) -> Result<()> {
    let expected_type = match index {
        0 => NodeType::View,
        1 | 2 | 4 | 5 => NodeType::Text,
        3 => NodeType::Pressable,
        _ => return Err("unexpected counter node index".into()),
    };
    let expected_kernel_parent = if index == 0 { Some(0) } else { row.parent };
    if node.id != row.id
        || node.parent != expected_kernel_parent
        || node.node_type != expected_type
        || node.children != row.children
    {
        return Err(format!(
            "Exact kernel/semantics topology mismatch at view {}",
            row.id
        ));
    }
    let allowed_props = BTreeSet::from([
        "text",
        "testId",
        "accessibilityRole",
        "accessibilityLabel",
        "selectable",
    ]);
    let mut kernel_props = Map::new();
    for (key, value) in &node.props {
        if !allowed_props.contains(key.as_str()) {
            return Err(format!(
                "Exact kernel view {} has an unsupported prop",
                row.id
            ));
        }
        if key == "selectable" {
            if index != 4 || value != &PropValue::String("false".into()) {
                return Err("Exact kernel selectable transport prop drifted".into());
            }
            continue;
        }
        if key != "text" {
            kernel_props.insert(key.clone(), prop_value_json(value)?);
        }
    }
    if kernel_props != row.props {
        return Err(format!(
            "Exact kernel/semantics props mismatch at view {}",
            row.id
        ));
    }
    let expected_leaf_text = matches!(index, 2 | 5).then(|| row.text.clone()).flatten();
    let kernel_text = match node.props.get("text") {
        None => None,
        Some(PropValue::String(value)) => Some(value.clone()),
        Some(_) => return Err("Exact kernel text prop is not a string".into()),
    };
    if kernel_text != expected_leaf_text {
        return Err(format!(
            "Exact kernel/semantics text mismatch at view {}",
            row.id
        ));
    }
    if index == 3 {
        if node.event_handlers.len() != 1
            || node.event_handlers.get(&EventType::Press) != Some(&handler_id)
        {
            return Err("Exact button handler does not match the issued handler".into());
        }
    } else if !node.event_handlers.is_empty() {
        return Err("non-button counter node carried an event handler".into());
    }
    Ok(())
}

fn prop_value_json(value: &PropValue) -> Result<Value> {
    Ok(match value {
        PropValue::Null => Value::Null,
        PropValue::Bool(value) => Value::Bool(*value),
        PropValue::Int(value) => json!(value),
        PropValue::Float(value) if value.is_finite() => json!(value),
        PropValue::Float(_) => return Err("Exact kernel prop contains a non-finite float".into()),
        PropValue::String(value) => Value::String(value.clone()),
    })
}

fn normalize_style(node: &Node, kind: NodeKind) -> Result<NormalizedStyle> {
    let style = &node.styles;
    if kind == NodeKind::RawText {
        let exact_measurement_style = match node.id {
            3 => {
                style.style_mask_lo == 0x0800_8000_0000_0000
                    && style.style_mask_hi == 0x100
                    && style.font_size == 24.0
                    && style.font_weight == 700
                    && style.direction == Direction::Ltr
            }
            6 => {
                style.style_mask_lo == 0
                    && style.style_mask_hi == 0x100
                    && style.direction == Direction::Ltr
            }
            _ => false,
        };
        if !exact_measurement_style {
            return Err("raw-text inherited measurement style drifted".into());
        }
        // The inherited style exists only so Exact can measure the raw leaf.
        // Its authored semantic style is empty at the Expose boundary.
        return Ok(NormalizedStyle::raw_text());
    }
    Ok(NormalizedStyle {
        style_mask_lo: style.style_mask_lo,
        style_mask_hi: style.style_mask_hi,
        flex_direction: has_lo(style.style_mask_lo, 14).then_some(match style.flex_direction {
            FlexDirection::Row => NormalizedFlexDirection::Row,
            FlexDirection::Column => NormalizedFlexDirection::Column,
            FlexDirection::RowReverse => NormalizedFlexDirection::RowReverse,
            FlexDirection::ColumnReverse => NormalizedFlexDirection::ColumnReverse,
        }),
        flex_shrink: has_lo(style.style_mask_lo, 18).then_some(style.flex_shrink),
        direction: has_hi(style.style_mask_hi, 8).then_some(match style.direction {
            Direction::Ltr => NormalizedDirection::Ltr,
            Direction::Rtl => NormalizedDirection::Rtl,
        }),
        writing_mode: has_hi(style.style_mask_hi, 9).then_some(match style.writing_mode {
            WritingMode::HorizontalTb => NormalizedWritingMode::HorizontalTb,
            WritingMode::VerticalRl => NormalizedWritingMode::VerticalRl,
            WritingMode::VerticalLr => NormalizedWritingMode::VerticalLr,
        }),
        width: has_lo(style.style_mask_lo, 0).then_some(normalize_dimension(style.width)),
        height: has_lo(style.style_mask_lo, 1).then_some(normalize_dimension(style.height)),
        padding: NormalizedEdges {
            top: has_lo(style.style_mask_lo, 6).then_some(normalize_dimension(style.padding.top)),
            right: has_lo(style.style_mask_lo, 7)
                .then_some(normalize_dimension(style.padding.right)),
            bottom: has_lo(style.style_mask_lo, 8)
                .then_some(normalize_dimension(style.padding.bottom)),
            left: has_lo(style.style_mask_lo, 9).then_some(normalize_dimension(style.padding.left)),
        },
        row_gap: has_lo(style.style_mask_lo, 32).then_some(style.row_gap),
        column_gap: has_lo(style.style_mask_lo, 33).then_some(style.column_gap),
        background: has_lo(style.style_mask_lo, 29)
            .then_some(normalize_color(style.background_color)),
        foreground: has_lo(style.style_mask_lo, 60).then_some(normalize_color(style.text_color)),
        border_width: if has_lo(style.style_mask_lo, 36) {
            style.border_width
        } else {
            0.0
        },
        border_color: has_lo(style.style_mask_lo, 37)
            .then_some(normalize_color(style.border_color)),
        radius: if has_lo(style.style_mask_lo, 31) {
            style.border_radius
        } else {
            0.0
        },
        font_size: has_lo(style.style_mask_lo, 59).then_some(style.font_size),
        font_weight: has_lo(style.style_mask_lo, 47).then_some(style.font_weight),
    })
}

const fn has_lo(mask: u64, bit: u32) -> bool {
    mask & (1_u64 << bit) != 0
}

const fn has_hi(mask: u64, bit: u32) -> bool {
    mask & (1_u64 << bit) != 0
}

const fn normalize_dimension(value: Dimension) -> NormalizedDimension {
    match value {
        Dimension::Points(value) => NormalizedDimension::Points(value),
        Dimension::Percent(value) => NormalizedDimension::Percent(value),
        Dimension::Auto => NormalizedDimension::Auto,
    }
}

const fn normalize_color(value: exact_kernel::Color) -> Color {
    Color::rgba(value.r, value.g, value.b, value.a)
}

fn canonical_transient_unit(value: &str) -> bool {
    let Some(suffix) = value.strip_prefix("expose-llp0151-r4-") else {
        return false;
    };
    (8..=78).contains(&suffix.len())
        && suffix
            .bytes()
            .all(|byte| byte.is_ascii_lowercase() || byte.is_ascii_digit() || byte == b'-')
}

fn process_identity(pid: u32) -> Result<ProcessIdentity> {
    // @ref LLP 0147#evidence-packet — identity is sampled while each process
    // is live and joins PID/start time, mapped inode/hash, process group, and
    // the exact transient-unit cgroup.
    // @ref LLP 0151#routine-successor-transaction-binding — an inherited
    // LLP 0150 or any earlier successor environment claim cannot coexist
    // with or authorize this run.
    let forbidden_environment = [
        PREDECESSOR_TRANSIENT_UNIT_ENV,
        EARLIER_TRANSIENT_UNIT_ENV,
        INITIAL_TRANSIENT_UNIT_ENV,
        LEGACY_TRANSIENT_UNIT_ENV,
    ]
    .into_iter()
    .find(|name| env::var_os(name).is_some());
    if let Some(name) = forbidden_environment {
        return Err(format!("{name} is forbidden for process identity"));
    }
    let transient_unit = env::var(TRANSIENT_UNIT_ENV)
        .map_err(|_| format!("{TRANSIENT_UNIT_ENV} is required for process identity"))?;
    if !canonical_transient_unit(&transient_unit) {
        return Err("transient-unit identity is not canonical".into());
    }
    let procfs = procfs_process_identity(pid)?;
    let cgroup_file = PathBuf::from(format!("/proc/{pid}/cgroup"));
    let cgroup = fs::read_to_string(&cgroup_file)
        .map_err(|error| format!("cannot read {}: {error}", cgroup_file.display()))?;
    let cgroup_paths = cgroup
        .lines()
        .map(|line| {
            line.splitn(3, ':')
                .nth(2)
                .filter(|path| path.starts_with('/'))
                .ok_or_else(|| format!("{} has malformed cgroup data", cgroup_file.display()))
        })
        .collect::<Result<BTreeSet<_>>>()?;
    let expected_suffix = format!("/{transient_unit}.service");
    if cgroup_paths.len() != 1
        || !cgroup_paths
            .iter()
            .all(|path| path.ends_with(&expected_suffix))
    {
        return Err(format!(
            "process {pid} is outside transient unit {transient_unit}: {cgroup_paths:?}"
        ));
    }
    let cgroup_path = (*cgroup_paths
        .first()
        .ok_or_else(|| "process cgroup path is absent".to_owned())?)
    .to_owned();
    Ok(ProcessIdentity::DeveloperPixelProof {
        procfs,
        cgroup_path,
        transient_unit,
    })
}

// @ref LLP 0147#non-goals — a phone stage0 run is not DeveloperPixelProof.
// @ref LLP 0151#credited-pixel-boundary — this non-credit path records only
// the procfs identity evidence stage0 actually exposes.
fn stage0_process_identity(pid: u32) -> Result<ProcessIdentity> {
    Ok(ProcessIdentity::Stage0Noncredit {
        procfs: procfs_process_identity(pid)?,
    })
}

fn procfs_process_identity(pid: u32) -> Result<ProcfsProcessIdentity> {
    let stat_path = PathBuf::from(format!("/proc/{pid}/stat"));
    let stat = fs::read_to_string(&stat_path)
        .map_err(|error| format!("cannot read {}: {error}", stat_path.display()))?;
    let suffix = stat
        .rsplit_once(") ")
        .map(|(_, suffix)| suffix)
        .ok_or_else(|| format!("{} has malformed process stat", stat_path.display()))?;
    let fields = suffix.split_ascii_whitespace().collect::<Vec<_>>();
    let start_ticks = fields
        .get(19)
        .ok_or_else(|| format!("{} omits process start ticks", stat_path.display()))?
        .parse::<u64>()
        .map_err(|error| {
            format!(
                "{} has invalid process start ticks: {error}",
                stat_path.display()
            )
        })?;
    let process_group = fields
        .get(2)
        .ok_or_else(|| format!("{} omits process group", stat_path.display()))?
        .parse::<u32>()
        .map_err(|error| format!("{} has invalid process group: {error}", stat_path.display()))?;
    let exe_link = PathBuf::from(format!("/proc/{pid}/exe"));
    let executable = fs::read_link(&exe_link)
        .map_err(|error| format!("cannot read {}: {error}", exe_link.display()))?;
    let before = fs::metadata(&exe_link)
        .map_err(|error| format!("cannot stat {}: {error}", exe_link.display()))?;
    // Hash through procfs' open handle to the recorded image, not by
    // reopening the replaceable pathname returned by read_link(2).
    let bytes = fs::read(&exe_link)
        .map_err(|error| format!("cannot hash {}: {error}", exe_link.display()))?;
    let after = fs::metadata(&exe_link)
        .map_err(|error| format!("cannot restat {}: {error}", exe_link.display()))?;
    if !before.is_file()
        || before.dev() != after.dev()
        || before.ino() != after.ino()
        || before.len() != after.len()
        || before.len() != bytes.len() as u64
    {
        return Err("mapped executable identity changed while hashing".into());
    }
    let executable_sha256 = hex_digest(Sha256::digest(bytes));
    Ok(ProcfsProcessIdentity {
        pid,
        start_ticks,
        process_group,
        executable,
        executable_sha256,
        executable_device: before.dev(),
        executable_inode: before.ino(),
        executable_len: before.len(),
    })
}

fn require_same_executable(host: &ProcessIdentity, worker: &ProcessIdentity) -> Result<()> {
    let host_procfs = host.procfs();
    let worker_procfs = worker.procfs();
    let same_mapped_executable = host_procfs.pid != worker_procfs.pid
        && host_procfs.executable == worker_procfs.executable
        && host_procfs.executable_sha256 == worker_procfs.executable_sha256
        && host_procfs.executable_device == worker_procfs.executable_device
        && host_procfs.executable_inode == worker_procfs.executable_inode;
    match (host, worker) {
        (
            ProcessIdentity::DeveloperPixelProof {
                cgroup_path: host_cgroup,
                transient_unit: host_unit,
                ..
            },
            ProcessIdentity::DeveloperPixelProof {
                cgroup_path: worker_cgroup,
                transient_unit: worker_unit,
                ..
            },
        ) if same_mapped_executable
            && host_cgroup == worker_cgroup
            && host_unit == worker_unit =>
        {
            Ok(())
        }
        (
            ProcessIdentity::Stage0Noncredit { .. },
            ProcessIdentity::Stage0Noncredit { .. },
        ) if same_mapped_executable
            && host_procfs.executable_len == worker_procfs.executable_len
            && host_procfs.start_ticks != 0
            && worker_procfs.start_ticks != 0
            && host_procfs.process_group != 0
            && host_procfs.process_group == worker_procfs.process_group =>
        {
            Ok(())
        }
        (
            ProcessIdentity::DeveloperPixelProof { .. },
            ProcessIdentity::DeveloperPixelProof { .. },
        ) => Err(
            "host/worker process identity does not prove distinct execution of one binary".into(),
        ),
        (ProcessIdentity::Stage0Noncredit { .. }, ProcessIdentity::Stage0Noncredit { .. }) => Err(
            "stage0 host/worker procfs identity does not prove distinct same-binary execution in one process group".into(),
        ),
        _ => Err("host/worker process identity modes differ".into()),
    }
}

fn process_identity_json(identity: &ProcessIdentity) -> Value {
    match identity {
        ProcessIdentity::DeveloperPixelProof {
            procfs,
            cgroup_path,
            transient_unit,
        } => json!({
            "executable": procfs.executable.display().to_string(),
            "executable_device": procfs.executable_device,
            "executable_inode": procfs.executable_inode,
            "executable_sha256": procfs.executable_sha256.as_str(),
            "cgroup_path": cgroup_path.as_str(),
            "pid": procfs.pid,
            "proc_start_ticks": procfs.start_ticks,
            "process_group": procfs.process_group,
            "transient_unit": transient_unit.as_str()
        }),
        ProcessIdentity::Stage0Noncredit { procfs } => json!({
            "binding": "procfs-mapped-executable",
            "executable": procfs.executable.display().to_string(),
            "executable_device": procfs.executable_device,
            "executable_inode": procfs.executable_inode,
            "executable_len": procfs.executable_len,
            "executable_sha256": procfs.executable_sha256.as_str(),
            "pid": procfs.pid,
            "proc_start_ticks": procfs.start_ticks,
            "process_group": procfs.process_group
        }),
    }
}

fn hex_digest(bytes: impl AsRef<[u8]>) -> String {
    let mut output = String::with_capacity(bytes.as_ref().len() * 2);
    for byte in bytes.as_ref() {
        use std::fmt::Write as _;
        let _ = write!(&mut output, "{byte:02x}");
    }
    output
}

fn canonical_json(value: &Value) -> Result<String> {
    match value {
        Value::Null | Value::Bool(_) | Value::Number(_) | Value::String(_) => {
            serde_json::to_string(value).map_err(|error| error.to_string())
        }
        Value::Array(values) => {
            let members = values
                .iter()
                .map(canonical_json)
                .collect::<Result<Vec<_>>>()?;
            Ok(format!("[{}]", members.join(",")))
        }
        Value::Object(object) => {
            let sorted = object.iter().collect::<BTreeMap<_, _>>();
            let members = sorted
                .into_iter()
                .map(|(key, value)| {
                    Ok(format!(
                        "{}:{}",
                        serde_json::to_string(key).map_err(|error| error.to_string())?,
                        canonical_json(value)?
                    ))
                })
                .collect::<Result<Vec<_>>>()?;
            Ok(format!("{{{}}}", members.join(",")))
        }
    }
}

#[cfg(test)]
mod proof_cadence_tests {
    use std::ffi::OsStr;

    use super::*;

    #[test]
    fn direct_scroll_done_requires_an_authenticated_move() {
        assert!(!direct_scroll_done_is_armed(0));
        assert!(direct_scroll_done_is_armed(1));
        assert!(direct_scroll_done_is_armed(u64::MAX));
    }

    #[test]
    fn viewport_pointer_capture_keeps_outside_move_and_release() {
        let pointer = |phase| PointerEvent {
            x: 10.0,
            y: 10.0,
            phase,
        };
        let mut captured = false;

        assert!(admit_viewport_pointer(
            pointer(PointerPhase::Down),
            true,
            &mut captured,
        ));
        assert!(captured);
        assert!(admit_viewport_pointer(
            pointer(PointerPhase::Moved),
            false,
            &mut captured,
        ));
        assert!(admit_viewport_pointer(
            pointer(PointerPhase::Up),
            false,
            &mut captured,
        ));
        assert!(!captured);
        assert!(!admit_viewport_pointer(
            pointer(PointerPhase::Moved),
            true,
            &mut captured,
        ));
    }

    #[test]
    fn viewport_pointer_capture_rejects_contacts_that_start_outside() {
        let pointer = |phase| PointerEvent {
            x: -1.0,
            y: -1.0,
            phase,
        };
        let mut captured = false;

        assert!(!admit_viewport_pointer(
            pointer(PointerPhase::Down),
            false,
            &mut captured,
        ));
        assert!(!admit_viewport_pointer(
            pointer(PointerPhase::Moved),
            true,
            &mut captured,
        ));
        assert!(!admit_viewport_pointer(
            pointer(PointerPhase::Up),
            true,
            &mut captured,
        ));
        assert!(!captured);
    }

    #[cfg(target_os = "linux")]
    #[test]
    fn kgsl_work_accepts_accumulating_and_reset_interval_semantics() {
        fn sample(busy: u64, total: u64) -> PowerSample {
            PowerSample {
                battery_current_ua: 1,
                battery_voltage_uv: 1,
                battery_power_estimate_uw: 1,
                kgsl_busy: busy,
                kgsl_total: total,
            }
        }

        assert_eq!(
            PowerComparison::kgsl_work(sample(100, 400), sample(125, 500)),
            (25, 100)
        );
        assert_eq!(
            PowerComparison::kgsl_work(sample(100, 400), sample(25, 100)),
            (25, 100)
        );
        assert_eq!(
            PowerComparison::kgsl_work(sample(100, 400), sample(100, 400)),
            (0, 0)
        );
    }

    #[cfg(target_os = "linux")]
    #[test]
    fn n_silver_reconnect_token_is_serial_pinned_and_line_safe() {
        assert!(N_SILVER_PHYSICAL_RECONNECT_TOKEN.is_ascii());
        assert!(N_SILVER_PHYSICAL_RECONNECT_TOKEN.len() < MARKER_TOKEN_LINE_MAX_BYTES);
        assert!(N_SILVER_PHYSICAL_RECONNECT_TOKEN.ends_with("00339362A000940"));
    }

    #[test]
    fn n_silver_failure_rendezvous_requires_disconnect_without_prior_reconnect() {
        assert!(!needs_n_silver_failure_reconnect(false, false));
        assert!(needs_n_silver_failure_reconnect(true, false));
        assert!(!needs_n_silver_failure_reconnect(true, true));
        assert!(!needs_n_silver_failure_reconnect(false, true));
    }

    #[cfg(target_os = "linux")]
    #[test]
    fn n_silver_reconnect_replay_selects_only_rung10_checkpoints() {
        assert!(n_silver_checkpoint_line_selected(
            "EXACTPHONE suspend=system-freeze-enter state=freeze"
        ));
        assert!(n_silver_checkpoint_line_selected(
            "EXACTPHONE execution=stage0-noncredit image_class=noncredit-diagnostic result=failed error=example"
        ));
        assert!(!n_silver_checkpoint_line_selected(
            "EXACTPHONE payload_read_file_chunk data=unbounded"
        ));
        assert_eq!(
            n_silver_checkpoint_replay_text("EXACTPHONE wake=state-restored\nignored"),
            "EXACTPHONE wake=state-restored_ignored"
        );
    }

    #[cfg(target_os = "linux")]
    #[test]
    fn n_silver_reconnect_replay_selects_self_disconnect_checkpoints() {
        assert!(n_silver_checkpoint_line_selected(
            "EXACTPHONE suspend=usb-link-self-disconnected controller=a600000.ssusb"
        ));
        assert!(n_silver_checkpoint_line_selected(
            "EXACTPHONE suspend=usb-link-self-disconnect-lpm-timeout controller=a600000.ssusb"
        ));
        assert!(n_silver_checkpoint_line_selected(
            "EXACTPHONE wake=usb-link-self-reattached phase=wake"
        ));
        assert!(n_silver_checkpoint_line_selected(
            "EXACTPHONE suspend=mem-sleep-selected requested=deep offers_deep=true mem_sleep=[deep]"
        ));
        assert!(n_silver_checkpoint_line_selected(
            "EXACTPHONE suspend=wakeup-source-active phase=before-system-freeze name=x"
        ));
        assert!(!n_silver_checkpoint_line_selected(
            "EXACTPHONE wake=usb-link-unrelated"
        ));
    }

    #[cfg(target_os = "linux")]
    #[test]
    fn n_silver_usb_link_policy_parses_only_known_values() {
        assert_eq!(
            NSilverUsbLinkPolicy::parse("attended-physical").unwrap(),
            NSilverUsbLinkPolicy::AttendedPhysical
        );
        assert_eq!(
            NSilverUsbLinkPolicy::parse("phone-self-disconnect").unwrap(),
            NSilverUsbLinkPolicy::PhoneSelfDisconnect
        );
        assert!(NSilverUsbLinkPolicy::parse("").is_err());
        assert!(NSilverUsbLinkPolicy::parse("unplug").is_err());
        assert_eq!(
            NSilverUsbLinkPolicy::PhoneSelfDisconnect.link_confirmation(),
            "phone-self-disconnect"
        );
        assert_eq!(
            NSilverUsbLinkPolicy::AttendedPhysical.link_confirmation(),
            "real-touch-done-button"
        );
        // A non-freeze suspend mode never consults the image policy file.
        assert_eq!(
            NSilverUsbLinkPolicy::from_image(Stage0SuspendMode::Off).unwrap(),
            NSilverUsbLinkPolicy::AttendedPhysical
        );
    }

    #[derive(Default)]
    struct FakePresenter {
        prepare_full_calls: usize,
        present_calls: usize,
        readback_calls: usize,
        cadences: Vec<ProofCadence>,
    }

    impl CadencedFramePresenter for FakePresenter {
        fn prepare_full_proof(&mut self) -> Result<()> {
            self.prepare_full_calls += 1;
            Ok(())
        }

        fn present(&mut self) -> Result<()> {
            self.present_calls += 1;
            Ok(())
        }

        fn readback_and_prove(&mut self) -> Result<()> {
            self.readback_calls += 1;
            Ok(())
        }
    }

    impl DrmFrameProof for FakePresenter {
        fn present_with_cadence(
            &mut self,
            _label: &str,
            _source: &Frame,
            cadence: ProofCadence,
        ) -> Result<()> {
            self.cadences.push(cadence);
            execute_present_with_cadence(self, cadence)
        }

        #[cfg(target_os = "linux")]
        fn touch_viewport(&self, _source: &Frame) -> Result<TargetViewport> {
            unreachable!("proof cadence tests never open a touch viewport")
        }
    }

    #[test]
    fn counter_default_keeps_full_writeback_proof_on_every_frame() {
        let mut presenter = FakePresenter::default();
        let frame = Frame::new(1, 1);
        for label in ["count-0", "count-1", "count-2", "count-3"] {
            presenter.present_and_prove(label, &frame).unwrap();
        }
        assert_eq!(presenter.cadences, vec![ProofCadence::Full; 4]);
        assert_eq!(presenter.prepare_full_calls, 4);
        assert_eq!(presenter.present_calls, 4);
        assert_eq!(presenter.readback_calls, 4);
    }

    #[test]
    fn scroll_samples_only_interior_moves_and_always_presents() {
        let mut policy = ScrollProofCadencePolicy::new(3).unwrap();
        let mut presenter = FakePresenter::default();
        let frame = Frame::new(1, 1);
        let phases = [
            PointerPhase::Down,
            PointerPhase::Moved,
            PointerPhase::Moved,
            PointerPhase::Moved,
            PointerPhase::Moved,
            PointerPhase::Moved,
            PointerPhase::Moved,
            PointerPhase::Moved,
            PointerPhase::Up,
        ];
        let expected = [
            ProofCadence::Full,
            ProofCadence::FlipOnlySampled,
            ProofCadence::FlipOnlySampled,
            ProofCadence::Full,
            ProofCadence::FlipOnlySampled,
            ProofCadence::FlipOnlySampled,
            ProofCadence::Full,
            ProofCadence::FlipOnlySampled,
            ProofCadence::Full,
        ];
        let mut completed = None;
        for (index, phase) in phases.into_iter().enumerate() {
            let decision = policy.next(phase).unwrap();
            assert_eq!(decision.cadence, expected[index]);
            presenter
                .present_with_cadence("scroll-test", &frame, decision.cadence)
                .unwrap();
            completed = policy.record_presented(decision).unwrap().or(completed);
        }
        assert_eq!(presenter.prepare_full_calls, 4);
        assert_eq!(presenter.present_calls, phases.len());
        assert_eq!(presenter.readback_calls, 4);
        assert_eq!(
            completed,
            Some(ScrollProofSummary {
                frames: 9,
                interior_moves: 7,
                full_frames: 4,
                flip_only_frames: 5,
            })
        );
        assert!(policy.take_incomplete_summary().is_none());
    }

    #[test]
    fn proof_cadence_configuration_defaults_and_rejects_zero() {
        assert_eq!(
            parse_scroll_proof_every_n(None),
            Ok(DEFAULT_SCROLL_PROOF_EVERY_N)
        );
        assert_eq!(parse_scroll_proof_every_n(Some(OsStr::new("7"))), Ok(7));
        assert!(parse_scroll_proof_every_n(Some(OsStr::new("0"))).is_err());
        assert!(parse_scroll_proof_every_n(Some(OsStr::new("nope"))).is_err());
    }

    fn sample_scroll_scene() -> Scene {
        let region = Rect::new(0.0, 0.0, WIDTH as f32, HEIGHT as f32);
        let mut transaction = Transaction::new()
            .push(Op::CreateSurface {
                surface: SurfaceId(1),
                rect: region,
            })
            .push(Op::CreateLayer {
                surface: SurfaceId(1),
                layer: LayerId(10_000),
                rect: region,
                content: Content::Solid(Color::rgb(17, 24, 39)),
            });
        for index in 0..SCROLL_ITEM_COUNT as u64 {
            let y = 64.0 + index as f32 * 44.0;
            let row_layer = LayerId(10_001 + index * 2);
            let text_layer = LayerId(row_layer.0 + 1);
            transaction = transaction
                .push(Op::CreateLayer {
                    surface: SurfaceId(1),
                    layer: row_layer,
                    rect: Rect::new(16.0, y, 288.0, 36.0),
                    content: Content::RoundedRect {
                        fill: Color::rgb(31, 41, 55),
                        border: None,
                        border_width: 0.0,
                        radius: 6.0,
                    },
                })
                .push(Op::SetClip {
                    layer: row_layer,
                    clip: Some(region),
                })
                .push(Op::CreateLayer {
                    surface: SurfaceId(1),
                    layer: text_layer,
                    rect: Rect::new(24.0, y + 8.0, 272.0, 20.0),
                    content: Content::StyledGlyphBlocks {
                        text: format!("Direct scroll item {}", index + 1),
                        color: Color::rgb(249, 250, 251),
                        font_size: 16.0,
                        font_weight: 400,
                    },
                })
                .push(Op::SetClip {
                    layer: text_layer,
                    clip: Some(region),
                });
        }
        let mut scene = Scene::new();
        scene.apply(&transaction).unwrap();
        scene
    }

    #[test]
    fn lean_scroll_render_is_byte_identical_to_full_parity_render() {
        let scene = sample_scroll_scene();
        let rasterizer = TextRasterizer::ExposureSans;
        let mut headless = HeadlessBackend::with_text_rasterizer(rasterizer);
        let parity = headless.render(&scene, WIDTH, HEIGHT);
        assert_eq!(parity, headless.render(&scene, WIDTH, HEIGHT));
        #[cfg(not(target_env = "musl"))]
        {
            let mut window = WindowBackend::with_text_rasterizer(rasterizer);
            assert_eq!(parity, window.render(&scene, WIDTH, HEIGHT));
        }
        let mut lean = LeanSceneRenderer::new(rasterizer);
        assert_eq!(parity, lean.render(&scene));
        assert_eq!(parity, lean.render(&scene));
    }
}

#[cfg(test)]
mod stage0_marker_tests {
    use super::{
        marker_path_may_preserve, marker_readback_matches, valid_s1b_marker_token,
        MarkerInventoryBounds,
    };

    #[test]
    fn token_validation_admits_only_the_nsilver_s1b_grammar() {
        assert!(valid_s1b_marker_token(
            "NSILVER-S1B-20260808T123456Z-deadbeef"
        ));
        assert!(!valid_s1b_marker_token(
            "NSILVER-S1B-20260808T123456Z-DEADBEEF"
        ));
        assert!(!valid_s1b_marker_token(
            "NSILVER-S1B-2026088T123456Z-deadbeef"
        ));
        assert!(!valid_s1b_marker_token(
            "NSILVER-S1B-20260808T12345xZ-deadbeef"
        ));
        assert!(!valid_s1b_marker_token(
            "NCLEAR-S1B-20260808T123456Z-deadbeef"
        ));
    }

    #[test]
    fn preserve_allowlist_covers_only_aconfig_and_never_key_paths() {
        assert!(marker_path_may_preserve(
            "/expose-metadata/aconfig/boot/com.android.foo.val"
        ));
        assert!(marker_path_may_preserve(
            "/expose-metadata/aconfig/maps/x.map"
        ));
        // Key-bearing and other subtrees must never be content-preserved.
        assert!(!marker_path_may_preserve(
            "/expose-metadata/vold/metadata_encryption/key/secdiscardable"
        ));
        assert!(!marker_path_may_preserve("/expose-metadata/d6/marker.txt"));
        assert!(!marker_path_may_preserve("/expose-metadata/aconfig")); // no trailing slash
        assert!(!marker_path_may_preserve(
            "/expose-metadata/../aconfig/spoof"
        ));
    }

    #[test]
    fn inventory_bounds_cap_entries_and_depth() {
        let mut count_bound = MarkerInventoryBounds::new(2, 6);
        assert!(count_bound.admit_entry(1));
        assert!(count_bound.admit_entry(6));
        assert!(!count_bound.admit_entry(1));
        assert_eq!(count_bound.entries, 2);
        assert!(count_bound.truncated);
        assert!(count_bound.exhausted);

        let mut depth_bound = MarkerInventoryBounds::new(512, 1);
        assert!(!depth_bound.admit_entry(2));
        assert_eq!(depth_bound.entries, 0);
        assert!(depth_bound.truncated);
        assert!(!depth_bound.exhausted);
    }

    #[test]
    fn readback_compare_requires_exact_token_plus_newline() {
        let token = "NSILVER-S1B-20260808T123456Z-deadbeef";
        let exact = format!("{token}\n");
        assert!(marker_readback_matches(token, exact.as_bytes()));
        assert!(!marker_readback_matches(token, token.as_bytes()));
        assert!(!marker_readback_matches(
            token,
            format!("{token}\r\n").as_bytes()
        ));
        assert!(!marker_readback_matches(
            token,
            b"NSILVER-S1B-20260808T123456Z-feedface\n"
        ));
    }
}

#[cfg(test)]
mod namespace_tests {
    use super::{
        canonical_transient_unit, parse_noncredit_image_marker, select_run_target, RunTarget,
    };
    #[cfg(target_os = "linux")]
    use super::{process_identity_json, stage0_process_identity, ProcessIdentity};

    #[test]
    fn run_target_is_closed_and_stage0_only() {
        use std::ffi::OsStr;

        assert_eq!(
            select_run_target(None, false, false, false),
            Ok(RunTarget::Counter)
        );
        assert_eq!(
            select_run_target(Some(OsStr::new("counter")), false, false, false),
            Ok(RunTarget::Counter)
        );
        assert_eq!(
            select_run_target(Some(OsStr::new("direct-scroll")), true, false, false),
            Ok(RunTarget::DirectScroll)
        );
        assert_eq!(
            select_run_target(Some(OsStr::new("text-input")), true, false, false),
            Ok(RunTarget::TextInput)
        );
        assert!(select_run_target(Some(OsStr::new("direct-scroll")), false, false, false).is_err());
        assert!(select_run_target(Some(OsStr::new("direct-scroll")), true, true, false).is_err());
        assert!(select_run_target(Some(OsStr::new("direct-scroll")), true, false, true).is_err());
        assert!(select_run_target(Some(OsStr::new("text-input")), false, false, false).is_err());
        assert!(select_run_target(Some(OsStr::new("text-input")), true, true, false).is_err());
        assert!(select_run_target(Some(OsStr::new("text-input")), true, false, true).is_err());
        assert!(select_run_target(Some(OsStr::new("scroll")), true, false, false).is_err());
    }

    #[test]
    fn admits_only_the_llp0151_r4_unit_grammar() {
        assert!(canonical_transient_unit("expose-llp0151-r4-abcdefgh"));
        assert!(canonical_transient_unit(&format!(
            "expose-llp0151-r4-{}",
            "a".repeat(78)
        )));
        assert!(!canonical_transient_unit("expose-llp0150-abcdefgh"));
        assert!(!canonical_transient_unit("expose-llp0151-r1-abcdefgh"));
        assert!(!canonical_transient_unit("expose-llp0151-r2-abcdefgh"));
        assert!(!canonical_transient_unit("expose-llp0151-r3-abcdefgh"));
        assert!(!canonical_transient_unit("expose-llp0151-r4-"));
        assert!(!canonical_transient_unit("expose-llp0151-r4-abcdefg"));
        assert!(!canonical_transient_unit(&format!(
            "expose-llp0151-r4-{}",
            "a".repeat(79)
        )));
        assert!(!canonical_transient_unit("expose-llp0151-r4-ABCDefgh"));
    }

    #[cfg(target_os = "linux")]
    #[test]
    fn stage0_identity_contains_procfs_evidence_without_systemd_claims() {
        let identity =
            stage0_process_identity(std::process::id()).expect("current stage0 procfs identity");
        let ProcessIdentity::Stage0Noncredit { procfs } = &identity else {
            panic!("stage0 identity used the DeveloperPixelProof variant");
        };
        assert_eq!(procfs.pid, std::process::id());
        assert_ne!(procfs.start_ticks, 0);
        assert_ne!(procfs.process_group, 0);
        assert_ne!(procfs.executable_len, 0);
        assert_eq!(procfs.executable_sha256.len(), 64);

        let evidence = process_identity_json(&identity);
        assert_eq!(
            evidence.get("binding").and_then(|value| value.as_str()),
            Some("procfs-mapped-executable")
        );
        assert!(evidence.get("cgroup_path").is_none());
        assert!(evidence.get("transient_unit").is_none());
    }

    #[test]
    fn noncredit_marker_requires_explicit_false_claims_and_build_relation() {
        let valid = serde_json::json!({
            "archive_installed_build_relation": "mismatch-acknowledged",
            "artifact_name": "n-silver-rung1-noncredit-diagnostic",
            "image_class": "noncredit-diagnostic",
            "installed_build": "2601281407",
            "llp_0137_item_12_qualified": false,
            "llp_0147_developer_pixel_proof": false,
            "llp_0151_credit": false,
            "manifest_sha256": "a".repeat(64),
            "module_archive_build": "2603231635",
            "module_load_force": false,
            "module_load_manifest_sha256": "b".repeat(64),
            "module_load_ordered_count": 170,
            "module_sig_protect": true,
            "schema_version": 1
        });
        let marker = parse_noncredit_image_marker(
            serde_json::to_vec(&valid)
                .expect("serialize marker")
                .as_slice(),
        )
        .expect("valid noncredit marker");
        assert_eq!(
            marker.archive_installed_build_relation,
            "mismatch-acknowledged"
        );
        assert!(!marker.llp_0137_item_12_qualified);

        let mut positive_qualification = valid.clone();
        positive_qualification["llp_0137_item_12_qualified"] = serde_json::json!(true);
        assert!(parse_noncredit_image_marker(
            serde_json::to_vec(&positive_qualification)
                .expect("serialize positive marker")
                .as_slice()
        )
        .is_err());

        let mut false_relation = valid;
        false_relation["archive_installed_build_relation"] = serde_json::json!("match-declared");
        assert!(parse_noncredit_image_marker(
            serde_json::to_vec(&false_relation)
                .expect("serialize false relation")
                .as_slice()
        )
        .is_err());
    }

    #[test]
    fn noncredit_marker_rejects_duplicate_or_unknown_fields() {
        let duplicate = br#"{
            "archive_installed_build_relation":"mismatch-acknowledged",
            "artifact_name":"n-silver-rung1-noncredit-diagnostic",
            "image_class":"noncredit-diagnostic",
            "installed_build":"2601281407",
            "llp_0137_item_12_qualified":false,
            "llp_0147_developer_pixel_proof":false,
            "llp_0151_credit":false,
            "manifest_sha256":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
            "module_archive_build":"2603231635",
            "module_load_force":false,
            "module_load_force":false,
            "module_load_manifest_sha256":"bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb",
            "module_load_ordered_count":170,
            "module_sig_protect":true,
            "schema_version":1
        }"#;
        assert!(parse_noncredit_image_marker(duplicate).is_err());

        let unknown = br#"{
            "archive_installed_build_relation":"mismatch-acknowledged",
            "artifact_name":"n-silver-rung1-noncredit-diagnostic",
            "image_class":"noncredit-diagnostic",
            "installed_build":"2601281407",
            "llp_0137_item_12_qualified":false,
            "llp_0147_developer_pixel_proof":false,
            "llp_0151_credit":false,
            "manifest_sha256":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
            "module_archive_build":"2603231635",
            "module_load_force":false,
            "module_load_manifest_sha256":"bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb",
            "module_load_ordered_count":170,
            "module_sig_protect":true,
            "schema_version":1,
            "qualification":"maybe"
        }"#;
        assert!(parse_noncredit_image_marker(unknown).is_err());
    }
}
