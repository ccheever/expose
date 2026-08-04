//! Raw Linux DRM/KMS ownership below the unsafe-free session core.
//!
//! The crate deliberately accepts only a caller-supplied file descriptor. It
//! contains no node opening, discovery, substitution, libdrm, legacy fallback,
//! or atomic-submit retry path. On Linux, [`LinuxKernelDrm`] implements the
//! reviewed [`expose_backend_drm_linux::KernelDrm`] boundary. Other targets
//! retain the typed error and device-independent conformance tests, but do not
//! export a constructible kernel owner.
//!
//! @ref LLP 0137#interface-and-isolation-contract — the broker alone owns the
//! real DRM fd and deep-copies every pointer-bearing request before submission.

#![deny(unsafe_op_in_unsafe_fn)]

use std::error::Error;
use std::fmt;

use expose_backend_drm_linux::ProfileError;

mod profile;

pub use profile::{LinuxDrmProfile, ProfileDocumentError, WritebackPins};

#[cfg(any(target_os = "linux", test))]
mod state;
#[cfg(any(target_os = "linux", test))]
mod uapi;

// Compile the implementation during host unit tests as well. This makes the
// Linux-only code type-check on the macOS development host without exporting a
// non-Linux owner or touching a DRM device.
#[cfg(any(target_os = "linux", test))]
mod linux;

#[cfg(target_os = "linux")]
pub use linux::{LinuxKernelDrm, LinuxMapping, WritebackCapture};

/// Typed failures from the raw DRM owner.
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum LinuxKernelDrmError {
    /// The terminal owner close has already consumed the caller's fd.
    OwnerClosed,
    /// A kernel or libc operation failed with the captured OS errno.
    SystemCall { operation: &'static str, errno: i32 },
    /// A kernel-reported collection was outside the adapter's allocation cap.
    QueryCountTooLarge {
        collection: &'static str,
        count: u32,
        maximum: u32,
    },
    /// A two-phase UAPI query changed after storage had been allocated.
    QueryChanged {
        collection: &'static str,
        capacity: u32,
        reported: u32,
    },
    /// One of the caller-pinned objects was absent from live kernel resources.
    MissingObject { object: &'static str, id: u32 },
    /// A queried object did not retain the exact ID requested by the adapter.
    ObjectIdentityChanged {
        object: &'static str,
        expected: u32,
        actual: u32,
    },
    /// The pinned plane is not compatible with the pinned CRTC.
    PlaneCrtcIncompatible { plane_id: u32, crtc_id: u32 },
    /// The live connector did not expose any core-valid mode.
    NoUsableConnectorMode { connector_id: u32 },
    /// The live plane exposed no format at all.
    NoPlaneFormat { plane_id: u32 },
    /// A required standard property was absent from a live DRM object.
    MissingProperty {
        object: &'static str,
        object_id: u32,
        name: &'static str,
    },
    /// A required standard property name appeared more than once.
    DuplicateProperty {
        object: &'static str,
        object_id: u32,
        name: &'static str,
    },
    /// Live values could not be represented by the safe core's validated type.
    ObservedProfile(ProfileError),
    /// The safe request violated the raw adapter side of the atomic contract.
    InvalidAtomicRequest(&'static str),
    /// A pointer-bearing atomic request exceeded the UAPI's 32-bit counts.
    AtomicCountOverflow,
    /// The symbolic completion slot already owns an outstanding fence.
    PendingFenceSlot { slot: u64 },
    /// A successful atomic ioctl did not return one nonnegative fence fd.
    MissingOutFence { slot: u64 },
    /// The returned out-fence fd was not marked close-on-exec.
    OutFenceNotCloexec { slot: u64, fd: i32 },
    /// No pending out-fence exists for the requested symbolic slot.
    UnknownFenceSlot { slot: u64 },
    /// The bounded monotonic wait reached its deadline.
    OutFenceTimeout { slot: u64 },
    /// Poll returned a fatal event, or readiness without `POLLIN`.
    OutFencePollEvents { slot: u64, revents: i16 },
    /// A mapping size cannot be represented by the current process.
    MappingSizeNotAddressable { size: u64 },
    /// The kernel's mmap offset cannot be represented as `off_t`.
    MappingOffsetNotAddressable { offset: u64 },
    /// Writeback capture was requested without profile pins.
    WritebackNotConfigured,
    /// The pinned writeback object or property IDs differ from the live fd.
    WritebackAttestationMismatch,
    /// The live writeback format blob does not contain XR24.
    WritebackMissingXr24 { connector_id: u32 },
    /// The writeback dumb buffer is not yet fully allocated and mapped.
    WritebackNotReady,
    /// No writeback fence has completed for the current capture buffer.
    WritebackNotCompleted,
    /// A successful writeback job did not return its required fence fd.
    MissingWritebackFence { slot: u64 },
    /// The returned writeback fence did not have close-on-exec set.
    WritebackFenceNotCloexec { slot: u64, fd: i32 },
    /// Writeback buffer pitch/length arithmetic overflowed.
    WritebackLayoutOverflow,
    /// The mapped writeback allocation is shorter than its declared layout.
    WritebackMappingTooSmall,
    /// Live attestation has not established which CRTC sequence to query.
    VblankNotConfigured,
    /// The CRTC index cannot be represented by WAIT_VBLANK's selector bits.
    VblankCrtcIndexOutOfRange { crtc_index: u32 },
}

impl fmt::Display for LinuxKernelDrmError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::OwnerClosed => write!(f, "Linux DRM owner is closed"),
            Self::SystemCall { operation, errno } => {
                write!(f, "{operation} failed with errno {errno}")
            }
            Self::QueryCountTooLarge {
                collection,
                count,
                maximum,
            } => write!(
                f,
                "DRM {collection} count {count} exceeds adapter maximum {maximum}"
            ),
            Self::QueryChanged {
                collection,
                capacity,
                reported,
            } => write!(
                f,
                "DRM {collection} changed from capacity {capacity} to {reported} during attestation"
            ),
            Self::MissingObject { object, id } => {
                write!(f, "live DRM {object} {id} is absent")
            }
            Self::ObjectIdentityChanged {
                object,
                expected,
                actual,
            } => write!(
                f,
                "queried DRM {object} changed identity from {expected} to {actual}"
            ),
            Self::PlaneCrtcIncompatible { plane_id, crtc_id } => write!(
                f,
                "live DRM plane {plane_id} is incompatible with CRTC {crtc_id}"
            ),
            Self::NoUsableConnectorMode { connector_id } => {
                write!(f, "live DRM connector {connector_id} has no usable mode")
            }
            Self::NoPlaneFormat { plane_id } => {
                write!(f, "live DRM plane {plane_id} has no format")
            }
            Self::MissingProperty {
                object,
                object_id,
                name,
            } => write!(f, "live DRM {object} {object_id} has no {name} property"),
            Self::DuplicateProperty {
                object,
                object_id,
                name,
            } => write!(
                f,
                "live DRM {object} {object_id} has duplicate {name} properties"
            ),
            Self::ObservedProfile(error) => {
                write!(f, "live DRM state is not core-representable: {error}")
            }
            Self::InvalidAtomicRequest(reason) => {
                write!(f, "invalid owned atomic request: {reason}")
            }
            Self::AtomicCountOverflow => write!(f, "owned atomic request exceeds UAPI counts"),
            Self::PendingFenceSlot { slot } => {
                write!(f, "completion slot {slot} already has a pending fence")
            }
            Self::MissingOutFence { slot } => {
                write!(f, "atomic completion slot {slot} returned no fence fd")
            }
            Self::OutFenceNotCloexec { slot, fd } => write!(
                f,
                "atomic completion slot {slot} returned non-CLOEXEC fd {fd}"
            ),
            Self::UnknownFenceSlot { slot } => {
                write!(f, "completion slot {slot} has no pending fence")
            }
            Self::OutFenceTimeout { slot } => {
                write!(f, "completion slot {slot} reached its monotonic deadline")
            }
            Self::OutFencePollEvents { slot, revents } => write!(
                f,
                "completion slot {slot} returned invalid poll events 0x{revents:04x}"
            ),
            Self::MappingSizeNotAddressable { size } => {
                write!(f, "DRM mapping size {size} is not addressable")
            }
            Self::MappingOffsetNotAddressable { offset } => {
                write!(f, "DRM mapping offset {offset} is not addressable")
            }
            Self::WritebackNotConfigured => write!(f, "DRM writeback capture is not configured"),
            Self::WritebackAttestationMismatch => {
                write!(
                    f,
                    "live DRM writeback connector differs from its exact pins"
                )
            }
            Self::WritebackMissingXr24 { connector_id } => write!(
                f,
                "live DRM writeback connector {connector_id} does not support XR24"
            ),
            Self::WritebackNotReady => write!(f, "DRM writeback buffer is not ready"),
            Self::WritebackNotCompleted => {
                write!(f, "no DRM writeback fence has completed for this capture")
            }
            Self::MissingWritebackFence { slot } => {
                write!(
                    f,
                    "atomic completion slot {slot} returned no writeback fence fd"
                )
            }
            Self::WritebackFenceNotCloexec { slot, fd } => write!(
                f,
                "atomic completion slot {slot} returned non-CLOEXEC writeback fd {fd}"
            ),
            Self::WritebackLayoutOverflow => {
                write!(f, "DRM writeback buffer layout arithmetic overflowed")
            }
            Self::WritebackMappingTooSmall => {
                write!(
                    f,
                    "DRM writeback mapping is shorter than its declared layout"
                )
            }
            Self::VblankNotConfigured => {
                write!(f, "DRM vblank CRTC is not established by attestation")
            }
            Self::VblankCrtcIndexOutOfRange { crtc_index } => write!(
                f,
                "DRM CRTC index {crtc_index} exceeds the WAIT_VBLANK selector range"
            ),
        }
    }
}

impl Error for LinuxKernelDrmError {
    fn source(&self) -> Option<&(dyn Error + 'static)> {
        match self {
            Self::ObservedProfile(error) => Some(error),
            _ => None,
        }
    }
}

impl From<ProfileError> for LinuxKernelDrmError {
    fn from(error: ProfileError) -> Self {
        Self::ObservedProfile(error)
    }
}
