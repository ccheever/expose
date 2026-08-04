#![cfg_attr(all(test, not(target_os = "linux")), allow(dead_code))]

use std::os::fd::{AsRawFd, FromRawFd, OwnedFd, RawFd};

use expose_backend_drm_linux::{
    AddFramebuffer2Request, AtomicValue, CanonicalMode, ClientCapability, CompletionSlot,
    CreateDumbRequest, DumbBufferAllocation, DumbHandle, FenceReceipt, FramebufferId,
    KernelAttestation, KernelDrm, MapDumbRequest, ModeBlobId, OutFenceCompletion, OutFenceWait,
    OwnedAtomicRequest, PropertyPins, RoutePins, DRM_MODE_ATOMIC_ALLOW_MODESET,
    DRM_MODE_ATOMIC_TEST_ONLY,
};

use crate::state::{Deadline, MappingView, MonotonicTime, OutFenceCell, PendingSlots};
use crate::uapi::{
    DrmModeAtomic, DrmModeCardRes, DrmModeCreateBlob, DrmModeCreateDumb, DrmModeCrtc,
    DrmModeDestroyBlob, DrmModeDestroyDumb, DrmModeFbCmd2, DrmModeGetConnector, DrmModeGetPlane,
    DrmModeGetPlaneRes, DrmModeGetProperty, DrmModeMapDumb, DrmModeModeInfo,
    DrmModeObjGetProperties, DrmSetClientCap, DrmWaitVblank, DRM_CLIENT_CAP_ATOMIC,
    DRM_CLIENT_CAP_UNIVERSAL_PLANES, DRM_CLIENT_CAP_WRITEBACK_CONNECTORS, DRM_IOCTL_DROP_MASTER,
    DRM_IOCTL_MODE_ADDFB2, DRM_IOCTL_MODE_ATOMIC, DRM_IOCTL_MODE_CREATEPROPBLOB,
    DRM_IOCTL_MODE_CREATE_DUMB, DRM_IOCTL_MODE_DESTROYPROPBLOB, DRM_IOCTL_MODE_DESTROY_DUMB,
    DRM_IOCTL_MODE_GETCONNECTOR, DRM_IOCTL_MODE_GETCRTC, DRM_IOCTL_MODE_GETPLANE,
    DRM_IOCTL_MODE_GETPLANERESOURCES, DRM_IOCTL_MODE_GETPROPBLOB, DRM_IOCTL_MODE_GETPROPERTY,
    DRM_IOCTL_MODE_GETRESOURCES, DRM_IOCTL_MODE_MAP_DUMB, DRM_IOCTL_MODE_OBJ_GETPROPERTIES,
    DRM_IOCTL_MODE_RMFB, DRM_IOCTL_SET_CLIENT_CAP, DRM_IOCTL_SET_MASTER, DRM_IOCTL_WAIT_VBLANK,
    DRM_MODE_OBJECT_CONNECTOR, DRM_MODE_OBJECT_CRTC, DRM_MODE_OBJECT_PLANE,
    DRM_VBLANK_HIGH_CRTC_MASK, DRM_VBLANK_HIGH_CRTC_SHIFT, DRM_VBLANK_RELATIVE,
};
use crate::{LinuxKernelDrmError, WritebackPins};

#[cfg(all(target_os = "linux", target_env = "musl"))]
type IoctlRequest = libc::c_int;
#[cfg(not(all(target_os = "linux", target_env = "musl")))]
type IoctlRequest = libc::c_ulong;

const MAX_QUERY_ITEMS: u32 = 4_096;
const DRM_FORMAT_MOD_LINEAR: u64 = 0;

/// Exact owner of one successful `mmap(2)` result.
pub struct LinuxMapping {
    view: MappingView,
    mapped: bool,
}

impl LinuxMapping {
    unsafe fn from_raw_parts(address: *mut u8, length: usize) -> Option<Self> {
        // SAFETY: the caller passes a successful writable mmap result covering
        // exactly `length` bytes and transfers its lifetime to this owner.
        let view = unsafe { MappingView::from_raw_parts(address, length) }?;
        Some(Self { view, mapped: true })
    }

    fn unmap(&mut self) -> Result<(), LinuxKernelDrmError> {
        if !self.mapped {
            return Ok(());
        }
        // SAFETY: `view` retains the exact address and byte length returned by
        // mmap, and `mapped` ensures this owner has not successfully unmapped it.
        let result = unsafe {
            libc::munmap(
                self.view.address().cast::<libc::c_void>(),
                self.view.as_slice().len(),
            )
        };
        if result == 0 {
            self.mapped = false;
            Ok(())
        } else {
            Err(system_call_error("munmap"))
        }
    }
}

impl AsRef<[u8]> for LinuxMapping {
    fn as_ref(&self) -> &[u8] {
        self.view.as_slice()
    }
}

impl AsMut<[u8]> for LinuxMapping {
    fn as_mut(&mut self) -> &mut [u8] {
        self.view.as_mut_slice()
    }
}

impl Drop for LinuxMapping {
    fn drop(&mut self) {
        if self.mapped {
            // SAFETY: the same exact mmap range remains owned by this value.
            // Drop is best-effort because explicit `unmap_dumb` reports errors.
            unsafe {
                libc::munmap(
                    self.view.address().cast::<libc::c_void>(),
                    self.view.as_slice().len(),
                )
            };
            self.mapped = false;
        }
    }
}

/// Raw Linux owner for one caller-selected DRM file descriptor.
///
/// Construction consumes only the supplied fd. The type has no path, node
/// opening, device discovery, or substitution API.
// @ref LLP 0137#interface-and-isolation-contract — no-bypass DRM fd ownership
pub struct LinuxKernelDrm {
    owner: Option<OwnedFd>,
    master_acquired: bool,
    out_fence_property_id: Option<u32>,
    pending_fences: PendingSlots<PendingFences>,
    writeback_pins: Option<WritebackPins>,
    writeback_crtc_id: Option<u32>,
    writeback_dimensions: Option<(u32, u32)>,
    writeback_buffer: Option<WritebackBuffer>,
    completed_writeback_slot: Option<u64>,
    completed_scanout_slot: Option<u64>,
    scanout_crtc_index: Option<u32>,
    scanout_connector_id: Option<u32>,
    scanout_connector_crtc_property_id: Option<u32>,
}

struct PendingFences {
    crtc: OwnedFd,
}

struct WritebackBuffer {
    allocation: DumbBufferAllocation,
    framebuffer: FramebufferId,
    mapping: LinuxMapping,
}

/// Tightly packed XR24 bytes returned by a completed writeback job.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct WritebackCapture {
    width: u32,
    height: u32,
    pixels: Vec<u8>,
    completion_slot: u64,
}

impl WritebackCapture {
    pub const fn width(&self) -> u32 {
        self.width
    }

    pub const fn height(&self) -> u32 {
        self.height
    }

    pub fn pixels(&self) -> &[u8] {
        &self.pixels
    }

    pub const fn completion_slot(&self) -> u64 {
        self.completion_slot
    }
}

impl LinuxKernelDrm {
    /// Take exclusive ownership of the exact fd selected by the caller.
    pub fn from_owned_fd(fd: OwnedFd) -> Self {
        Self {
            owner: Some(fd),
            master_acquired: false,
            out_fence_property_id: None,
            pending_fences: PendingSlots::new(),
            writeback_pins: None,
            writeback_crtc_id: None,
            writeback_dimensions: None,
            writeback_buffer: None,
            completed_writeback_slot: None,
            completed_scanout_slot: None,
            scanout_crtc_index: None,
            scanout_connector_id: None,
            scanout_connector_crtc_property_id: None,
        }
    }

    /// Attach exact writeback-connector pins before the session starts.
    pub fn with_writeback(mut self, pins: WritebackPins) -> Self {
        self.writeback_pins = Some(pins);
        self
    }

    /// Query the current sequence for the CRTC established by attestation.
    pub fn vblank_sequence(&self) -> Result<u32, LinuxKernelDrmError> {
        let crtc_index = self
            .scanout_crtc_index
            .ok_or(LinuxKernelDrmError::VblankNotConfigured)?;
        let maximum_index = DRM_VBLANK_HIGH_CRTC_MASK >> DRM_VBLANK_HIGH_CRTC_SHIFT;
        if crtc_index > maximum_index {
            return Err(LinuxKernelDrmError::VblankCrtcIndexOutOfRange { crtc_index });
        }
        let mut request = DrmWaitVblank {
            request_type: DRM_VBLANK_RELATIVE | (crtc_index << DRM_VBLANK_HIGH_CRTC_SHIFT),
            sequence: 0,
            ..DrmWaitVblank::default()
        };
        ioctl_mut(
            self.fd()?,
            DRM_IOCTL_WAIT_VBLANK,
            &mut request,
            "DRM_IOCTL_WAIT_VBLANK(current sequence)",
        )?;
        Ok(request.sequence)
    }

    /// Copy the most recently completed writeback result into tight XR24.
    pub fn writeback_capture(&self) -> Result<WritebackCapture, LinuxKernelDrmError> {
        let completion_slot = self
            .completed_writeback_slot
            .ok_or(LinuxKernelDrmError::WritebackNotCompleted)?;
        let (width, height) = self
            .writeback_dimensions
            .ok_or(LinuxKernelDrmError::WritebackNotConfigured)?;
        let buffer = self
            .writeback_buffer
            .as_ref()
            .ok_or(LinuxKernelDrmError::WritebackNotReady)?;
        let source_stride = usize::try_from(buffer.allocation.pitch)
            .map_err(|_| LinuxKernelDrmError::WritebackLayoutOverflow)?;
        let tight_stride = usize::try_from(width)
            .ok()
            .and_then(|width| width.checked_mul(4))
            .ok_or(LinuxKernelDrmError::WritebackLayoutOverflow)?;
        let tight_length = tight_stride
            .checked_mul(height as usize)
            .ok_or(LinuxKernelDrmError::WritebackLayoutOverflow)?;
        let mut pixels = vec![0_u8; tight_length];
        let mapping = buffer.mapping.as_ref();
        for row in 0..height as usize {
            let source_start = row
                .checked_mul(source_stride)
                .ok_or(LinuxKernelDrmError::WritebackLayoutOverflow)?;
            let source_end = source_start
                .checked_add(tight_stride)
                .ok_or(LinuxKernelDrmError::WritebackLayoutOverflow)?;
            let destination_start = row * tight_stride;
            let source = mapping
                .get(source_start..source_end)
                .ok_or(LinuxKernelDrmError::WritebackMappingTooSmall)?;
            pixels[destination_start..destination_start + tight_stride].copy_from_slice(source);
        }
        Ok(WritebackCapture {
            width,
            height,
            pixels,
            completion_slot,
        })
    }

    /// Capture the currently presented CRTC through the pinned writeback
    /// connector, then restore the pinned scanout connector before returning.
    ///
    /// vkms exposes its display and writeback encoders as non-clone-compatible.
    /// The proof path therefore waits for the ordinary presentation, moves the
    /// still-active CRTC to writeback for one fenced capture, and restores the
    /// ordinary connector before another presentation can begin.
    pub fn capture_current_crtc(
        &mut self,
        timeout_millis: u32,
    ) -> Result<WritebackCapture, LinuxKernelDrmError> {
        let slot = self
            .completed_scanout_slot
            .ok_or(LinuxKernelDrmError::WritebackNotReady)?;
        let pins = self
            .writeback_pins
            .ok_or(LinuxKernelDrmError::WritebackNotConfigured)?;
        let crtc_id = self
            .writeback_crtc_id
            .ok_or(LinuxKernelDrmError::WritebackNotConfigured)?;
        let scanout_connector_id = self
            .scanout_connector_id
            .ok_or(LinuxKernelDrmError::WritebackNotConfigured)?;
        let scanout_crtc_property = self
            .scanout_connector_crtc_property_id
            .ok_or(LinuxKernelDrmError::WritebackNotConfigured)?;
        let framebuffer = self
            .writeback_buffer
            .as_ref()
            .ok_or(LinuxKernelDrmError::WritebackNotReady)?
            .framebuffer;

        self.completed_writeback_slot = None;
        self.writeback_buffer
            .as_mut()
            .expect("checked as present")
            .mapping
            .as_mut()
            .fill(0);

        let mut fence_cell = OutFenceCell::new();
        let mut capture = RawAtomicRequest::empty();
        capture.append_object(scanout_connector_id, &[(scanout_crtc_property, 0)])?;
        capture.append_object(
            pins.connector_id(),
            &[
                (pins.crtc_id(), u64::from(crtc_id)),
                (pins.framebuffer_id(), u64::from(framebuffer.get())),
                (pins.out_fence_ptr(), fence_cell.address()),
            ],
        )?;
        let mut request = capture.ioctl_request(DRM_MODE_ATOMIC_ALLOW_MODESET)?;
        let fd = self.fd()?;
        // SAFETY: the raw arrays and one writable fence cell remain live for
        // this single, non-retried ioctl.
        let result = unsafe {
            libc::ioctl(
                fd,
                DRM_IOCTL_MODE_ATOMIC as IoctlRequest,
                &mut request as *mut DrmModeAtomic,
            )
        };
        if result != 0 {
            if let Some(written_fd) = fence_cell.take_written() {
                close_kernel_written_fd(written_fd);
            }
            return Err(ioctl_result_error(
                "DRM_IOCTL_MODE_ATOMIC(writeback capture)",
                result,
            ));
        }
        let written_fd = fence_cell
            .take_written()
            .ok_or(LinuxKernelDrmError::MissingWritebackFence { slot })?;
        // SAFETY: the successful ioctl returned this nonnegative fd exactly
        // once into the adapter-owned cell.
        let fence = unsafe { OwnedFd::from_raw_fd(written_fd) };
        require_cloexec(
            &fence,
            LinuxKernelDrmError::WritebackFenceNotCloexec {
                slot,
                fd: written_fd,
            },
            "fcntl(F_GETFD) on writeback out-fence",
        )?;

        let capture_result = wait_one_fence(&fence, slot, timeout_millis);
        drop(fence);

        let mut restore = RawAtomicRequest::empty();
        restore.append_object(
            scanout_connector_id,
            &[(scanout_crtc_property, u64::from(crtc_id))],
        )?;
        restore.append_object(pins.connector_id(), &[(pins.crtc_id(), 0)])?;
        let mut request = restore.ioctl_request(DRM_MODE_ATOMIC_ALLOW_MODESET)?;
        // SAFETY: both raw object/property arrays remain live for this one
        // blocking restoration ioctl.
        let restore_result = unsafe {
            libc::ioctl(
                fd,
                DRM_IOCTL_MODE_ATOMIC as IoctlRequest,
                &mut request as *mut DrmModeAtomic,
            )
        };
        if restore_result != 0 {
            return Err(ioctl_result_error(
                "DRM_IOCTL_MODE_ATOMIC(writeback restore)",
                restore_result,
            ));
        }
        capture_result?;
        self.completed_writeback_slot = Some(slot);
        self.writeback_capture()
    }

    fn fd(&self) -> Result<RawFd, LinuxKernelDrmError> {
        self.owner
            .as_ref()
            .map(AsRawFd::as_raw_fd)
            .ok_or(LinuxKernelDrmError::OwnerClosed)
    }

    fn set_client_cap_raw(&self, capability: u64) -> Result<(), LinuxKernelDrmError> {
        let mut request = DrmSetClientCap {
            capability,
            value: 1,
        };
        ioctl_mut(
            self.fd()?,
            DRM_IOCTL_SET_CLIENT_CAP,
            &mut request,
            "DRM_IOCTL_SET_CLIENT_CAP",
        )
    }

    fn query_resources(&self) -> Result<ResourceLists, LinuxKernelDrmError> {
        let fd = self.fd()?;
        let mut resources = DrmModeCardRes::default();
        ioctl_mut(
            fd,
            DRM_IOCTL_MODE_GETRESOURCES,
            &mut resources,
            "DRM_IOCTL_MODE_GETRESOURCES(counts)",
        )?;

        checked_query_count("framebuffers", resources.count_fbs)?;
        checked_query_count("CRTCs", resources.count_crtcs)?;
        checked_query_count("connectors", resources.count_connectors)?;
        checked_query_count("encoders", resources.count_encoders)?;
        let mut framebuffers = vec![0_u32; resources.count_fbs as usize];
        let mut crtcs = vec![0_u32; resources.count_crtcs as usize];
        let mut connectors = vec![0_u32; resources.count_connectors as usize];
        let mut encoders = vec![0_u32; resources.count_encoders as usize];
        let capacities = [
            resources.count_fbs,
            resources.count_crtcs,
            resources.count_connectors,
            resources.count_encoders,
        ];

        resources.fb_id_ptr = mut_slice_address(&mut framebuffers);
        resources.crtc_id_ptr = mut_slice_address(&mut crtcs);
        resources.connector_id_ptr = mut_slice_address(&mut connectors);
        resources.encoder_id_ptr = mut_slice_address(&mut encoders);
        ioctl_mut(
            fd,
            DRM_IOCTL_MODE_GETRESOURCES,
            &mut resources,
            "DRM_IOCTL_MODE_GETRESOURCES(values)",
        )?;

        verify_query_count("framebuffers", capacities[0], resources.count_fbs)?;
        verify_query_count("CRTCs", capacities[1], resources.count_crtcs)?;
        verify_query_count("connectors", capacities[2], resources.count_connectors)?;
        verify_query_count("encoders", capacities[3], resources.count_encoders)?;
        framebuffers.truncate(resources.count_fbs as usize);
        crtcs.truncate(resources.count_crtcs as usize);
        connectors.truncate(resources.count_connectors as usize);
        encoders.truncate(resources.count_encoders as usize);
        Ok(ResourceLists {
            _framebuffers: framebuffers,
            crtcs,
            connectors,
            _encoders: encoders,
        })
    }

    fn query_crtc(&self, crtc_id: u32) -> Result<DrmModeCrtc, LinuxKernelDrmError> {
        let mut crtc = DrmModeCrtc {
            crtc_id,
            ..DrmModeCrtc::default()
        };
        ioctl_mut(
            self.fd()?,
            DRM_IOCTL_MODE_GETCRTC,
            &mut crtc,
            "DRM_IOCTL_MODE_GETCRTC",
        )?;
        if crtc.crtc_id != crtc_id {
            return Err(LinuxKernelDrmError::ObjectIdentityChanged {
                object: "CRTC",
                expected: crtc_id,
                actual: crtc.crtc_id,
            });
        }
        Ok(crtc)
    }

    fn query_connector_modes(
        &self,
        connector_id: u32,
    ) -> Result<Vec<DrmModeModeInfo>, LinuxKernelDrmError> {
        let fd = self.fd()?;
        // A one-mode seed avoids the GETCONNECTOR count_modes=0 force-probe
        // convention if a caller ever supplies an already-master fd.
        let mut seed_mode = DrmModeModeInfo::default();
        let mut connector = DrmModeGetConnector {
            modes_ptr: mut_value_address(&mut seed_mode),
            count_modes: 1,
            connector_id,
            ..DrmModeGetConnector::default()
        };
        ioctl_mut(
            fd,
            DRM_IOCTL_MODE_GETCONNECTOR,
            &mut connector,
            "DRM_IOCTL_MODE_GETCONNECTOR(counts)",
        )?;
        if connector.connector_id != connector_id {
            return Err(LinuxKernelDrmError::ObjectIdentityChanged {
                object: "connector",
                expected: connector_id,
                actual: connector.connector_id,
            });
        }

        checked_query_count("connector modes", connector.count_modes)?;
        checked_query_count("connector properties", connector.count_props)?;
        checked_query_count("connector encoders", connector.count_encoders)?;
        let mut modes = vec![DrmModeModeInfo::default(); connector.count_modes as usize];
        let mut properties = vec![0_u32; connector.count_props as usize];
        let mut values = vec![0_u64; connector.count_props as usize];
        let mut encoders = vec![0_u32; connector.count_encoders as usize];
        let capacities = [
            connector.count_modes,
            connector.count_props,
            connector.count_encoders,
        ];
        connector.modes_ptr = mut_slice_address(&mut modes);
        connector.props_ptr = mut_slice_address(&mut properties);
        connector.prop_values_ptr = mut_slice_address(&mut values);
        connector.encoders_ptr = mut_slice_address(&mut encoders);
        ioctl_mut(
            fd,
            DRM_IOCTL_MODE_GETCONNECTOR,
            &mut connector,
            "DRM_IOCTL_MODE_GETCONNECTOR(values)",
        )?;
        verify_query_count("connector modes", capacities[0], connector.count_modes)?;
        verify_query_count("connector properties", capacities[1], connector.count_props)?;
        verify_query_count(
            "connector encoders",
            capacities[2],
            connector.count_encoders,
        )?;
        if connector.connector_id != connector_id {
            return Err(LinuxKernelDrmError::ObjectIdentityChanged {
                object: "connector",
                expected: connector_id,
                actual: connector.connector_id,
            });
        }
        modes.truncate(connector.count_modes as usize);
        Ok(modes)
    }

    fn query_plane_ids(&self) -> Result<Vec<u32>, LinuxKernelDrmError> {
        let fd = self.fd()?;
        let mut resources = DrmModeGetPlaneRes::default();
        ioctl_mut(
            fd,
            DRM_IOCTL_MODE_GETPLANERESOURCES,
            &mut resources,
            "DRM_IOCTL_MODE_GETPLANERESOURCES(count)",
        )?;
        checked_query_count("planes", resources.count_planes)?;
        let capacity = resources.count_planes;
        let mut planes = vec![0_u32; capacity as usize];
        resources.plane_id_ptr = mut_slice_address(&mut planes);
        ioctl_mut(
            fd,
            DRM_IOCTL_MODE_GETPLANERESOURCES,
            &mut resources,
            "DRM_IOCTL_MODE_GETPLANERESOURCES(values)",
        )?;
        verify_query_count("planes", capacity, resources.count_planes)?;
        planes.truncate(resources.count_planes as usize);
        Ok(planes)
    }

    fn query_plane(&self, plane_id: u32) -> Result<LivePlane, LinuxKernelDrmError> {
        let fd = self.fd()?;
        let mut plane = DrmModeGetPlane {
            plane_id,
            ..DrmModeGetPlane::default()
        };
        ioctl_mut(
            fd,
            DRM_IOCTL_MODE_GETPLANE,
            &mut plane,
            "DRM_IOCTL_MODE_GETPLANE(count)",
        )?;
        if plane.plane_id != plane_id {
            return Err(LinuxKernelDrmError::ObjectIdentityChanged {
                object: "plane",
                expected: plane_id,
                actual: plane.plane_id,
            });
        }
        checked_query_count("plane formats", plane.count_format_types)?;
        let capacity = plane.count_format_types;
        let mut formats = vec![0_u32; capacity as usize];
        plane.format_type_ptr = mut_slice_address(&mut formats);
        ioctl_mut(
            fd,
            DRM_IOCTL_MODE_GETPLANE,
            &mut plane,
            "DRM_IOCTL_MODE_GETPLANE(values)",
        )?;
        verify_query_count("plane formats", capacity, plane.count_format_types)?;
        if plane.plane_id != plane_id {
            return Err(LinuxKernelDrmError::ObjectIdentityChanged {
                object: "plane",
                expected: plane_id,
                actual: plane.plane_id,
            });
        }
        formats.truncate(plane.count_format_types as usize);
        Ok(LivePlane {
            possible_crtcs: plane.possible_crtcs,
            formats,
        })
    }

    fn query_object_properties(
        &self,
        object_id: u32,
        object_type: u32,
    ) -> Result<Vec<LiveProperty>, LinuxKernelDrmError> {
        let fd = self.fd()?;
        let mut object = DrmModeObjGetProperties {
            obj_id: object_id,
            obj_type: object_type,
            ..DrmModeObjGetProperties::default()
        };
        ioctl_mut(
            fd,
            DRM_IOCTL_MODE_OBJ_GETPROPERTIES,
            &mut object,
            "DRM_IOCTL_MODE_OBJ_GETPROPERTIES(count)",
        )?;
        checked_query_count("object properties", object.count_props)?;
        let capacity = object.count_props;
        let mut ids = vec![0_u32; capacity as usize];
        let mut values = vec![0_u64; capacity as usize];
        object.props_ptr = mut_slice_address(&mut ids);
        object.prop_values_ptr = mut_slice_address(&mut values);
        ioctl_mut(
            fd,
            DRM_IOCTL_MODE_OBJ_GETPROPERTIES,
            &mut object,
            "DRM_IOCTL_MODE_OBJ_GETPROPERTIES(values)",
        )?;
        verify_query_count("object properties", capacity, object.count_props)?;
        ids.truncate(object.count_props as usize);
        values.truncate(object.count_props as usize);

        ids.into_iter()
            .zip(values)
            .map(|(id, value)| {
                let mut property = DrmModeGetProperty {
                    prop_id: id,
                    ..DrmModeGetProperty::default()
                };
                ioctl_mut(
                    fd,
                    DRM_IOCTL_MODE_GETPROPERTY,
                    &mut property,
                    "DRM_IOCTL_MODE_GETPROPERTY",
                )?;
                if property.prop_id != id {
                    return Err(LinuxKernelDrmError::ObjectIdentityChanged {
                        object: "property",
                        expected: id,
                        actual: property.prop_id,
                    });
                }
                Ok(LiveProperty {
                    id,
                    _value: value,
                    name: property.name,
                })
            })
            .collect()
    }

    fn query_blob_bytes(&self, blob_id: u32) -> Result<Vec<u8>, LinuxKernelDrmError> {
        if blob_id == 0 {
            return Err(LinuxKernelDrmError::WritebackAttestationMismatch);
        }
        let fd = self.fd()?;
        let mut blob = crate::uapi::DrmModeGetBlob {
            blob_id,
            ..crate::uapi::DrmModeGetBlob::default()
        };
        ioctl_mut(
            fd,
            DRM_IOCTL_MODE_GETPROPBLOB,
            &mut blob,
            "DRM_IOCTL_MODE_GETPROPBLOB(length)",
        )?;
        checked_query_count("property blob bytes", blob.length)?;
        let capacity = blob.length;
        let mut bytes = vec![0_u8; capacity as usize];
        blob.data = mut_slice_address(&mut bytes);
        ioctl_mut(
            fd,
            DRM_IOCTL_MODE_GETPROPBLOB,
            &mut blob,
            "DRM_IOCTL_MODE_GETPROPBLOB(bytes)",
        )?;
        verify_query_count("property blob bytes", capacity, blob.length)?;
        bytes.truncate(blob.length as usize);
        Ok(bytes)
    }

    fn attest_writeback(
        &mut self,
        resources: &ResourceLists,
        crtc_id: u32,
        width: u32,
        height: u32,
    ) -> Result<(), LinuxKernelDrmError> {
        let Some(pins) = self.writeback_pins else {
            return Ok(());
        };
        if !resources.connectors.contains(&pins.connector_id()) {
            return Err(LinuxKernelDrmError::MissingObject {
                object: "writeback connector",
                id: pins.connector_id(),
            });
        }
        let properties =
            self.query_object_properties(pins.connector_id(), DRM_MODE_OBJECT_CONNECTOR)?;
        let live_crtc = required_property(
            &properties,
            "writeback connector",
            pins.connector_id(),
            "CRTC_ID",
        )?;
        let live_fb = required_property(
            &properties,
            "writeback connector",
            pins.connector_id(),
            "WRITEBACK_FB_ID",
        )?;
        let live_fence = required_property(
            &properties,
            "writeback connector",
            pins.connector_id(),
            "WRITEBACK_OUT_FENCE_PTR",
        )?;
        let live_formats = required_property(
            &properties,
            "writeback connector",
            pins.connector_id(),
            "WRITEBACK_PIXEL_FORMATS",
        )?;
        if [live_crtc, live_fb, live_fence, live_formats]
            != [
                pins.crtc_id(),
                pins.framebuffer_id(),
                pins.out_fence_ptr(),
                pins.pixel_formats(),
            ]
        {
            return Err(LinuxKernelDrmError::WritebackAttestationMismatch);
        }
        let format_blob_id = properties
            .iter()
            .find(|property| property.id == live_formats)
            .map(|property| property._value as u32)
            .ok_or(LinuxKernelDrmError::WritebackAttestationMismatch)?;
        let bytes = self.query_blob_bytes(format_blob_id)?;
        let has_xr24 = bytes
            .chunks_exact(std::mem::size_of::<u32>())
            .map(|bytes| u32::from_ne_bytes(bytes.try_into().expect("four-byte chunk")))
            .any(|format| format == u32::from_le_bytes(*b"XR24"));
        if !has_xr24 {
            return Err(LinuxKernelDrmError::WritebackMissingXr24 {
                connector_id: pins.connector_id(),
            });
        }
        self.writeback_crtc_id = Some(crtc_id);
        self.writeback_dimensions = Some((width, height));
        Ok(())
    }

    fn ensure_writeback_buffer(&mut self) -> Result<(), LinuxKernelDrmError> {
        if self.writeback_pins.is_none() || self.writeback_buffer.is_some() {
            return Ok(());
        }
        let (width, height) = self
            .writeback_dimensions
            .ok_or(LinuxKernelDrmError::WritebackNotConfigured)?;
        let allocation = self.create_dumb(CreateDumbRequest {
            width,
            height,
            bits_per_pixel: 32,
        })?;
        let minimum_pitch = width
            .checked_mul(4)
            .ok_or(LinuxKernelDrmError::WritebackLayoutOverflow)?;
        let minimum_size = u64::from(allocation.pitch)
            .checked_mul(u64::from(height))
            .ok_or(LinuxKernelDrmError::WritebackLayoutOverflow)?;
        if allocation.handle.get() == 0
            || allocation.pitch < minimum_pitch
            || allocation.size < minimum_size
        {
            let _ = self.destroy_dumb(allocation.handle);
            return Err(LinuxKernelDrmError::WritebackMappingTooSmall);
        }

        let mapping = match self.map_dumb(MapDumbRequest {
            handle: allocation.handle,
            size: allocation.size,
        }) {
            Ok(mapping) => mapping,
            Err(error) => {
                let _ = self.destroy_dumb(allocation.handle);
                return Err(error);
            }
        };
        let expected_mapping_size = usize::try_from(allocation.size).map_err(|_| {
            LinuxKernelDrmError::MappingSizeNotAddressable {
                size: allocation.size,
            }
        })?;
        if mapping.as_ref().len() != expected_mapping_size {
            let _ = self.unmap_dumb(mapping);
            let _ = self.destroy_dumb(allocation.handle);
            return Err(LinuxKernelDrmError::WritebackMappingTooSmall);
        }
        let framebuffer = match self.add_framebuffer2(AddFramebuffer2Request {
            width,
            height,
            format: u32::from_le_bytes(*b"XR24"),
            handle: allocation.handle,
            pitch: allocation.pitch,
            offset: 0,
            modifier: DRM_FORMAT_MOD_LINEAR,
            flags: 0,
        }) {
            Ok(framebuffer) if framebuffer.get() != 0 => framebuffer,
            Ok(_) => {
                let _ = self.unmap_dumb(mapping);
                let _ = self.destroy_dumb(allocation.handle);
                return Err(LinuxKernelDrmError::WritebackNotReady);
            }
            Err(error) => {
                let _ = self.unmap_dumb(mapping);
                let _ = self.destroy_dumb(allocation.handle);
                return Err(error);
            }
        };
        self.writeback_buffer = Some(WritebackBuffer {
            allocation,
            framebuffer,
            mapping,
        });
        Ok(())
    }

    fn cleanup_writeback(&mut self) -> Option<LinuxKernelDrmError> {
        self.completed_writeback_slot = None;
        let mut first_error = None;
        let Some(mut buffer) = self.writeback_buffer.take() else {
            return None;
        };
        if let Err(error) = self.remove_framebuffer(buffer.framebuffer) {
            first_error = Some(error);
        }
        buffer.mapping.as_mut().fill(0);
        if let Err(error) = self.unmap_dumb(buffer.mapping) {
            first_error.get_or_insert(error);
        }
        if let Err(error) = self.destroy_dumb(buffer.allocation.handle) {
            first_error.get_or_insert(error);
        }
        first_error
    }

    fn close_terminal(&mut self) -> Result<(), LinuxKernelDrmError> {
        // Fence fds are closed before master authority and the owner fd.
        self.pending_fences.clear();
        self.out_fence_property_id = None;
        self.completed_scanout_slot = None;
        self.scanout_crtc_index = None;
        self.scanout_connector_id = None;
        self.scanout_connector_crtc_property_id = None;
        let cleanup_error = self.cleanup_writeback();
        let Some(owner) = self.owner.take() else {
            self.master_acquired = false;
            return match cleanup_error {
                Some(error) => Err(error),
                None => Ok(()),
            };
        };

        let drop_master_error = if self.master_acquired {
            ioctl_no_arg(
                owner.as_raw_fd(),
                DRM_IOCTL_DROP_MASTER,
                "DRM_IOCTL_DROP_MASTER",
            )
            .err()
        } else {
            None
        };
        self.master_acquired = false;
        drop(owner);
        match cleanup_error.or(drop_master_error) {
            Some(error) => Err(error),
            None => Ok(()),
        }
    }
}

impl KernelDrm for LinuxKernelDrm {
    type Error = LinuxKernelDrmError;
    type Mapping = LinuxMapping;

    fn attest(&mut self, expected: &KernelAttestation) -> Result<KernelAttestation, Self::Error> {
        // Atomic properties and primary planes are per-file hidden until these
        // query-view capabilities are enabled. They do not acquire DRM master
        // or mutate display hardware; the core's later capability calls still
        // each issue their required ioctl.
        self.set_client_cap_raw(DRM_CLIENT_CAP_ATOMIC)?;
        self.set_client_cap_raw(DRM_CLIENT_CAP_UNIVERSAL_PLANES)?;
        if self.writeback_pins.is_some() {
            self.set_client_cap_raw(DRM_CLIENT_CAP_WRITEBACK_CONNECTORS)?;
        }

        let route = expected.route();
        let resources = self.query_resources()?;
        let crtc_index = resources
            .crtcs
            .iter()
            .position(|id| *id == route.crtc_id())
            .ok_or(LinuxKernelDrmError::MissingObject {
                object: "CRTC",
                id: route.crtc_id(),
            })?;
        if !resources.connectors.contains(&route.connector_id()) {
            return Err(LinuxKernelDrmError::MissingObject {
                object: "connector",
                id: route.connector_id(),
            });
        }
        self.attest_writeback(&resources, route.crtc_id(), route.width(), route.height())?;
        self.query_crtc(route.crtc_id())?;

        let live_modes = self.query_connector_modes(route.connector_id())?;
        let observed_mode = select_observed_mode(&live_modes, expected.mode()).ok_or(
            LinuxKernelDrmError::NoUsableConnectorMode {
                connector_id: route.connector_id(),
            },
        )?;

        let plane_ids = self.query_plane_ids()?;
        if !plane_ids.contains(&route.plane_id()) {
            return Err(LinuxKernelDrmError::MissingObject {
                object: "plane",
                id: route.plane_id(),
            });
        }
        let plane = self.query_plane(route.plane_id())?;
        let crtc_bit = 1_u32.checked_shl(crtc_index as u32).unwrap_or(0);
        if crtc_bit == 0 || plane.possible_crtcs & crtc_bit == 0 {
            return Err(LinuxKernelDrmError::PlaneCrtcIncompatible {
                plane_id: route.plane_id(),
                crtc_id: route.crtc_id(),
            });
        }
        // GETPLANE's format array is specifically the set usable without a
        // modifier. Selecting from that live array therefore observes both
        // the returned format and DRM_FORMAT_MOD_LINEAR; neither is echoed
        // solely from `expected`.
        let observed_format = if plane.formats.contains(&expected.format()) {
            expected.format()
        } else {
            *plane
                .formats
                .first()
                .ok_or(LinuxKernelDrmError::NoPlaneFormat {
                    plane_id: route.plane_id(),
                })?
        };

        let connector_properties =
            self.query_object_properties(route.connector_id(), DRM_MODE_OBJECT_CONNECTOR)?;
        let crtc_properties =
            self.query_object_properties(route.crtc_id(), DRM_MODE_OBJECT_CRTC)?;
        let plane_properties =
            self.query_object_properties(route.plane_id(), DRM_MODE_OBJECT_PLANE)?;
        let connector_crtc_id = required_property(
            &connector_properties,
            "connector",
            route.connector_id(),
            "CRTC_ID",
        )?;
        let crtc = [
            required_property(&crtc_properties, "CRTC", route.crtc_id(), "MODE_ID")?,
            required_property(&crtc_properties, "CRTC", route.crtc_id(), "ACTIVE")?,
            required_property(&crtc_properties, "CRTC", route.crtc_id(), "OUT_FENCE_PTR")?,
        ];
        let plane = [
            required_property(&plane_properties, "plane", route.plane_id(), "FB_ID")?,
            required_property(&plane_properties, "plane", route.plane_id(), "CRTC_ID")?,
            required_property(&plane_properties, "plane", route.plane_id(), "SRC_X")?,
            required_property(&plane_properties, "plane", route.plane_id(), "SRC_Y")?,
            required_property(&plane_properties, "plane", route.plane_id(), "SRC_W")?,
            required_property(&plane_properties, "plane", route.plane_id(), "SRC_H")?,
            required_property(&plane_properties, "plane", route.plane_id(), "CRTC_X")?,
            required_property(&plane_properties, "plane", route.plane_id(), "CRTC_Y")?,
            required_property(&plane_properties, "plane", route.plane_id(), "CRTC_W")?,
            required_property(&plane_properties, "plane", route.plane_id(), "CRTC_H")?,
        ];
        let observed_route = RoutePins::new(
            route.connector_id(),
            route.crtc_id(),
            route.plane_id(),
            u32::from(observed_mode.hdisplay()),
            u32::from(observed_mode.vdisplay()),
        )?;
        let observed_properties = PropertyPins::new(connector_crtc_id, crtc, plane)?;
        let attestation = KernelAttestation::new(
            observed_route,
            observed_mode,
            observed_properties,
            observed_format,
            DRM_FORMAT_MOD_LINEAR,
        );
        self.out_fence_property_id = Some(crtc[2]);
        self.scanout_crtc_index = Some(crtc_index as u32);
        self.scanout_connector_id = Some(route.connector_id());
        self.scanout_connector_crtc_property_id = Some(connector_crtc_id);
        Ok(attestation)
    }

    fn set_master(&mut self) -> Result<(), Self::Error> {
        ioctl_no_arg(self.fd()?, DRM_IOCTL_SET_MASTER, "DRM_IOCTL_SET_MASTER")?;
        self.master_acquired = true;
        Ok(())
    }

    fn enable_client_capability(
        &mut self,
        capability: ClientCapability,
    ) -> Result<(), Self::Error> {
        let capability = match capability {
            ClientCapability::Atomic => DRM_CLIENT_CAP_ATOMIC,
            ClientCapability::UniversalPlanes => DRM_CLIENT_CAP_UNIVERSAL_PLANES,
        };
        self.set_client_cap_raw(capability)
    }

    fn create_dumb(
        &mut self,
        request: CreateDumbRequest,
    ) -> Result<DumbBufferAllocation, Self::Error> {
        let mut raw = DrmModeCreateDumb {
            height: request.height,
            width: request.width,
            bpp: request.bits_per_pixel,
            ..DrmModeCreateDumb::default()
        };
        ioctl_mut(
            self.fd()?,
            DRM_IOCTL_MODE_CREATE_DUMB,
            &mut raw,
            "DRM_IOCTL_MODE_CREATE_DUMB",
        )?;
        Ok(DumbBufferAllocation {
            handle: DumbHandle::from_kernel(raw.handle),
            pitch: raw.pitch,
            size: raw.size,
        })
    }

    fn add_framebuffer2(
        &mut self,
        request: AddFramebuffer2Request,
    ) -> Result<FramebufferId, Self::Error> {
        let mut raw = DrmModeFbCmd2 {
            width: request.width,
            height: request.height,
            pixel_format: request.format,
            flags: request.flags,
            ..DrmModeFbCmd2::default()
        };
        raw.handles[0] = request.handle.get();
        raw.pitches[0] = request.pitch;
        raw.offsets[0] = request.offset;
        raw.modifiers[0] = request.modifier;
        ioctl_mut(
            self.fd()?,
            DRM_IOCTL_MODE_ADDFB2,
            &mut raw,
            "DRM_IOCTL_MODE_ADDFB2",
        )?;
        Ok(FramebufferId::from_kernel(raw.fb_id))
    }

    fn map_dumb(&mut self, request: MapDumbRequest) -> Result<Self::Mapping, Self::Error> {
        let length = usize::try_from(request.size)
            .ok()
            .filter(|length| *length != 0)
            .ok_or(LinuxKernelDrmError::MappingSizeNotAddressable { size: request.size })?;
        let mut raw = DrmModeMapDumb {
            handle: request.handle.get(),
            ..DrmModeMapDumb::default()
        };
        let fd = self.fd()?;
        ioctl_mut(
            fd,
            DRM_IOCTL_MODE_MAP_DUMB,
            &mut raw,
            "DRM_IOCTL_MODE_MAP_DUMB",
        )?;
        let offset = libc::off_t::try_from(raw.offset)
            .map_err(|_| LinuxKernelDrmError::MappingOffsetNotAddressable { offset: raw.offset })?;
        // SAFETY: the fd and kernel-returned offset are live, length is nonzero
        // and addressable, and successful ownership is transferred below.
        let address = unsafe {
            libc::mmap(
                std::ptr::null_mut(),
                length,
                libc::PROT_READ | libc::PROT_WRITE,
                libc::MAP_SHARED,
                fd,
                offset,
            )
        };
        if address == libc::MAP_FAILED {
            return Err(system_call_error("mmap"));
        }
        // SAFETY: `address` is a successful writable mmap of exactly `length`.
        if let Some(mapping) = unsafe { LinuxMapping::from_raw_parts(address.cast(), length) } {
            Ok(mapping)
        } else {
            // SAFETY: even a null successful mapping still names the exact
            // range returned by mmap and must be released before rejection.
            unsafe { libc::munmap(address, length) };
            Err(LinuxKernelDrmError::SystemCall {
                operation: "mmap returned a null address",
                errno: libc::EFAULT,
            })
        }
    }

    fn create_mode_blob(&mut self, mode: CanonicalMode) -> Result<ModeBlobId, Self::Error> {
        // The core calls this only after master acquisition and both scanout
        // buffers exist, making it the last deterministic acquisition point
        // before TEST_ONLY. Allocate the proof-only writeback target here so
        // no capture-time allocation can occur after a frame is presented.
        self.ensure_writeback_buffer()?;
        let raw_mode = raw_mode_from_canonical(mode);
        let mut raw = DrmModeCreateBlob {
            data: value_address(&raw_mode),
            length: std::mem::size_of::<DrmModeModeInfo>() as u32,
            blob_id: 0,
        };
        ioctl_mut(
            self.fd()?,
            DRM_IOCTL_MODE_CREATEPROPBLOB,
            &mut raw,
            "DRM_IOCTL_MODE_CREATEPROPBLOB",
        )?;
        Ok(ModeBlobId::from_kernel(raw.blob_id))
    }

    fn atomic_test_only(&mut self, request: &OwnedAtomicRequest) -> Result<(), Self::Error> {
        if request.completion_slot().is_some() {
            return Err(LinuxKernelDrmError::InvalidAtomicRequest(
                "TEST_ONLY request has a completion slot",
            ));
        }
        if request.flags().bits() & DRM_MODE_ATOMIC_TEST_ONLY == 0 {
            return Err(LinuxKernelDrmError::InvalidAtomicRequest(
                "TEST_ONLY flag is absent",
            ));
        }
        let out_fence_property_id =
            self.out_fence_property_id
                .ok_or(LinuxKernelDrmError::InvalidAtomicRequest(
                    "attestation has not established OUT_FENCE_PTR",
                ))?;
        let mut raw = RawAtomicRequest::from_owned(
            request,
            CompletionSubstitution::Forbidden {
                out_fence_property_id,
            },
        )?;
        // Writeback is a separate, fenced follow-up because vkms's display and
        // writeback encoders are not clone-compatible. These two preflights
        // continue to cover exactly the pinned scanout graph.
        let mut ioctl_request = raw.ioctl_request(request.flags().bits())?;
        ioctl_mut(
            self.fd()?,
            DRM_IOCTL_MODE_ATOMIC,
            &mut ioctl_request,
            "DRM_IOCTL_MODE_ATOMIC(TEST_ONLY)",
        )
    }

    fn atomic_commit(&mut self, request: &OwnedAtomicRequest) -> Result<FenceReceipt, Self::Error> {
        if request.flags().bits() & DRM_MODE_ATOMIC_TEST_ONLY != 0 {
            return Err(LinuxKernelDrmError::InvalidAtomicRequest(
                "real atomic request has TEST_ONLY set",
            ));
        }
        let slot = request
            .completion_slot()
            .ok_or(LinuxKernelDrmError::InvalidAtomicRequest(
                "real atomic request has no completion slot",
            ))?;
        if self.pending_fences.contains(slot.get()) {
            return Err(LinuxKernelDrmError::PendingFenceSlot { slot: slot.get() });
        }
        let out_fence_property_id =
            self.out_fence_property_id
                .ok_or(LinuxKernelDrmError::InvalidAtomicRequest(
                    "attestation has not established OUT_FENCE_PTR",
                ))?;
        self.completed_writeback_slot = None;
        self.completed_scanout_slot = None;
        let mut cell = OutFenceCell::new();
        let cell_address = cell.address();
        let mut raw = RawAtomicRequest::from_owned(
            request,
            CompletionSubstitution::Required {
                out_fence_property_id,
                slot,
                address: cell_address,
            },
        )?;
        let mut ioctl_request = raw.ioctl_request(request.flags().bits())?;
        let fd = self.fd()?;

        // SAFETY: every nested array is adapter-owned by `raw`, all pointers
        // remain stable for this call, and `cell` is one live writable i32.
        // This is deliberately the only atomic submit and is never retried.
        let result = unsafe {
            libc::ioctl(
                fd,
                DRM_IOCTL_MODE_ATOMIC as IoctlRequest,
                &mut ioctl_request as *mut DrmModeAtomic,
            )
        };
        if result != 0 {
            let error = ioctl_result_error("DRM_IOCTL_MODE_ATOMIC", result);
            if let Some(written_fd) = cell.take_written() {
                close_kernel_written_fd(written_fd);
            }
            return Err(error);
        }

        let crtc_written_fd = cell.take_written();
        let Some(written_fd) = crtc_written_fd else {
            return Err(LinuxKernelDrmError::MissingOutFence { slot: slot.get() });
        };
        // SAFETY: a successful atomic ioctl returned this one nonnegative fd,
        // and ownership is transferred immediately so every later path closes it.
        let fence = unsafe { OwnedFd::from_raw_fd(written_fd) };
        // SAFETY: `fence` owns a live fd and F_GETFD neither consumes nor aliases it.
        let fd_flags = unsafe { libc::fcntl(fence.as_raw_fd(), libc::F_GETFD) };
        if fd_flags < 0 {
            return Err(system_call_error("fcntl(F_GETFD) on out-fence"));
        }
        if !has_cloexec(fd_flags) {
            return Err(LinuxKernelDrmError::OutFenceNotCloexec {
                slot: slot.get(),
                fd: written_fd,
            });
        }
        let pending = PendingFences { crtc: fence };
        if let Err(pending) = self.pending_fences.insert(slot.get(), pending) {
            drop(pending);
            return Err(LinuxKernelDrmError::PendingFenceSlot { slot: slot.get() });
        }
        Ok(FenceReceipt { slot })
    }

    fn wait_out_fence(&mut self, wait: OutFenceWait) -> Result<OutFenceCompletion, Self::Error> {
        let slot = wait.receipt.slot;
        let fences = self
            .pending_fences
            .remove(slot.get())
            .ok_or(LinuxKernelDrmError::UnknownFenceSlot { slot: slot.get() })?;
        wait_one_fence(&fences.crtc, slot.get(), wait.timeout_millis)?;
        self.completed_scanout_slot = Some(slot.get());
        Ok(OutFenceCompletion { slot })
    }

    fn destroy_mode_blob(&mut self, blob: ModeBlobId) -> Result<(), Self::Error> {
        let mut raw = DrmModeDestroyBlob {
            blob_id: blob.get(),
        };
        ioctl_mut(
            self.fd()?,
            DRM_IOCTL_MODE_DESTROYPROPBLOB,
            &mut raw,
            "DRM_IOCTL_MODE_DESTROYPROPBLOB",
        )
    }

    fn unmap_dumb(&mut self, mut mapping: Self::Mapping) -> Result<(), Self::Error> {
        mapping.unmap()
    }

    fn remove_framebuffer(&mut self, framebuffer: FramebufferId) -> Result<(), Self::Error> {
        let mut raw = framebuffer.get();
        ioctl_mut(
            self.fd()?,
            DRM_IOCTL_MODE_RMFB,
            &mut raw,
            "DRM_IOCTL_MODE_RMFB",
        )
    }

    fn destroy_dumb(&mut self, handle: DumbHandle) -> Result<(), Self::Error> {
        let mut raw = DrmModeDestroyDumb {
            handle: handle.get(),
        };
        ioctl_mut(
            self.fd()?,
            DRM_IOCTL_MODE_DESTROY_DUMB,
            &mut raw,
            "DRM_IOCTL_MODE_DESTROY_DUMB",
        )
    }

    fn close_owner(&mut self) -> Result<(), Self::Error> {
        self.close_terminal()
    }
}

impl Drop for LinuxKernelDrm {
    fn drop(&mut self) {
        let _ = self.close_terminal();
    }
}

struct ResourceLists {
    _framebuffers: Vec<u32>,
    crtcs: Vec<u32>,
    connectors: Vec<u32>,
    _encoders: Vec<u32>,
}

struct LivePlane {
    possible_crtcs: u32,
    formats: Vec<u32>,
}

struct LiveProperty {
    id: u32,
    _value: u64,
    name: [u8; 32],
}

fn required_property(
    properties: &[LiveProperty],
    object: &'static str,
    object_id: u32,
    name: &'static str,
) -> Result<u32, LinuxKernelDrmError> {
    let mut matches = properties
        .iter()
        .filter(|property| property_name_equals(&property.name, name));
    let id =
        matches
            .next()
            .map(|property| property.id)
            .ok_or(LinuxKernelDrmError::MissingProperty {
                object,
                object_id,
                name,
            })?;
    if matches.next().is_some() {
        return Err(LinuxKernelDrmError::DuplicateProperty {
            object,
            object_id,
            name,
        });
    }
    Ok(id)
}

fn property_name_equals(raw: &[u8; 32], expected: &str) -> bool {
    let length = raw.iter().position(|byte| *byte == 0).unwrap_or(raw.len());
    &raw[..length] == expected.as_bytes()
}

fn select_observed_mode(
    modes: &[DrmModeModeInfo],
    expected: CanonicalMode,
) -> Option<CanonicalMode> {
    let expected_bytes = expected.bytes();
    let mut dimension_match = None;
    let mut first_valid = None;
    for mode in modes {
        let Ok(mode) = CanonicalMode::from_bytes(canonical_bytes_from_raw_mode(mode)) else {
            continue;
        };
        if mode.bytes() == expected_bytes {
            return Some(mode);
        }
        if dimension_match.is_none()
            && mode.hdisplay() == expected.hdisplay()
            && mode.vdisplay() == expected.vdisplay()
        {
            dimension_match = Some(mode);
        }
        first_valid.get_or_insert(mode);
    }
    dimension_match.or(first_valid)
}

fn raw_mode_from_canonical(mode: CanonicalMode) -> DrmModeModeInfo {
    let bytes = mode.bytes();
    let mut name = [0_u8; 32];
    name.copy_from_slice(&bytes[36..68]);
    DrmModeModeInfo {
        clock: mode.clock(),
        hdisplay: mode.hdisplay(),
        hsync_start: mode.hsync_start(),
        hsync_end: mode.hsync_end(),
        htotal: mode.htotal(),
        hskew: mode.hskew(),
        vdisplay: mode.vdisplay(),
        vsync_start: mode.vsync_start(),
        vsync_end: mode.vsync_end(),
        vtotal: mode.vtotal(),
        vscan: mode.vscan(),
        vrefresh: mode.vrefresh(),
        flags: mode.flags(),
        mode_type: mode.mode_type(),
        name,
    }
}

fn canonical_bytes_from_raw_mode(mode: &DrmModeModeInfo) -> [u8; 68] {
    let mut bytes = [0_u8; 68];
    bytes[0..4].copy_from_slice(&mode.clock.to_le_bytes());
    bytes[4..6].copy_from_slice(&mode.hdisplay.to_le_bytes());
    bytes[6..8].copy_from_slice(&mode.hsync_start.to_le_bytes());
    bytes[8..10].copy_from_slice(&mode.hsync_end.to_le_bytes());
    bytes[10..12].copy_from_slice(&mode.htotal.to_le_bytes());
    bytes[12..14].copy_from_slice(&mode.hskew.to_le_bytes());
    bytes[14..16].copy_from_slice(&mode.vdisplay.to_le_bytes());
    bytes[16..18].copy_from_slice(&mode.vsync_start.to_le_bytes());
    bytes[18..20].copy_from_slice(&mode.vsync_end.to_le_bytes());
    bytes[20..22].copy_from_slice(&mode.vtotal.to_le_bytes());
    bytes[22..24].copy_from_slice(&mode.vscan.to_le_bytes());
    bytes[24..28].copy_from_slice(&mode.vrefresh.to_le_bytes());
    bytes[28..32].copy_from_slice(&mode.flags.to_le_bytes());
    bytes[32..36].copy_from_slice(&mode.mode_type.to_le_bytes());
    bytes[36..68].copy_from_slice(&mode.name);
    bytes
}

#[derive(Clone, Copy)]
enum CompletionSubstitution {
    Forbidden {
        out_fence_property_id: u32,
    },
    Required {
        out_fence_property_id: u32,
        slot: CompletionSlot,
        address: u64,
    },
}

struct RawAtomicRequest {
    objects: Vec<u32>,
    property_counts: Vec<u32>,
    properties: Vec<u32>,
    values: Vec<u64>,
}

impl RawAtomicRequest {
    fn empty() -> Self {
        Self {
            objects: Vec::new(),
            property_counts: Vec::new(),
            properties: Vec::new(),
            values: Vec::new(),
        }
    }

    fn from_owned(
        request: &OwnedAtomicRequest,
        completion: CompletionSubstitution,
    ) -> Result<Self, LinuxKernelDrmError> {
        let object_capacity = u32::try_from(request.objects().len())
            .map_err(|_| LinuxKernelDrmError::AtomicCountOverflow)?;
        let mut objects = Vec::with_capacity(object_capacity as usize);
        let mut property_counts = Vec::with_capacity(object_capacity as usize);
        let mut properties = Vec::new();
        let mut values = Vec::new();
        let mut substitutions = 0_u32;

        for object in request.objects() {
            objects.push(object.object_id());
            property_counts.push(
                u32::try_from(object.properties().len())
                    .map_err(|_| LinuxKernelDrmError::AtomicCountOverflow)?,
            );
            for property in object.properties() {
                let property_id = property.property_id();
                let value = match property.value() {
                    AtomicValue::Object(value) => u64::from(value),
                    AtomicValue::Framebuffer(value) => u64::from(value.get()),
                    AtomicValue::Blob(value) => u64::from(value.get()),
                    AtomicValue::Boolean(value) => u64::from(value),
                    AtomicValue::Fixed16_16(value) => u64::from(value),
                    AtomicValue::Signed(value) => (i64::from(value)) as u64,
                    AtomicValue::Unsigned(value) => u64::from(value),
                    AtomicValue::CompletionSlot(value_slot) => match completion {
                        CompletionSubstitution::Forbidden { .. } => {
                            return Err(LinuxKernelDrmError::InvalidAtomicRequest(
                                "TEST_ONLY request contains a completion value",
                            ));
                        }
                        CompletionSubstitution::Required {
                            out_fence_property_id,
                            slot,
                            address,
                        } => {
                            if property_id != out_fence_property_id || value_slot != slot {
                                return Err(LinuxKernelDrmError::InvalidAtomicRequest(
                                    "completion value does not match OUT_FENCE_PTR and slot",
                                ));
                            }
                            substitutions += 1;
                            address
                        }
                    },
                };
                let out_fence_property_id = match completion {
                    CompletionSubstitution::Forbidden {
                        out_fence_property_id,
                    }
                    | CompletionSubstitution::Required {
                        out_fence_property_id,
                        ..
                    } => out_fence_property_id,
                };
                if property_id == out_fence_property_id
                    && !matches!(property.value(), AtomicValue::CompletionSlot(_))
                {
                    return Err(LinuxKernelDrmError::InvalidAtomicRequest(
                        "OUT_FENCE_PTR has a non-symbolic value",
                    ));
                }
                properties.push(property_id);
                values.push(value);
            }
        }

        u32::try_from(properties.len()).map_err(|_| LinuxKernelDrmError::AtomicCountOverflow)?;
        match completion {
            CompletionSubstitution::Forbidden { .. } if substitutions != 0 => {
                return Err(LinuxKernelDrmError::InvalidAtomicRequest(
                    "TEST_ONLY request substituted a fence",
                ));
            }
            CompletionSubstitution::Required { .. } if substitutions != 1 => {
                return Err(LinuxKernelDrmError::InvalidAtomicRequest(
                    "real atomic request must have exactly one OUT_FENCE_PTR",
                ));
            }
            _ => {}
        }
        Ok(Self {
            objects,
            property_counts,
            properties,
            values,
        })
    }

    fn append_object(
        &mut self,
        object_id: u32,
        properties: &[(u32, u64)],
    ) -> Result<(), LinuxKernelDrmError> {
        self.objects.push(object_id);
        self.property_counts.push(
            u32::try_from(properties.len())
                .map_err(|_| LinuxKernelDrmError::AtomicCountOverflow)?,
        );
        for (property, value) in properties {
            self.properties.push(*property);
            self.values.push(*value);
        }
        u32::try_from(self.objects.len()).map_err(|_| LinuxKernelDrmError::AtomicCountOverflow)?;
        u32::try_from(self.properties.len())
            .map_err(|_| LinuxKernelDrmError::AtomicCountOverflow)?;
        Ok(())
    }

    fn ioctl_request(&mut self, flags: u32) -> Result<DrmModeAtomic, LinuxKernelDrmError> {
        let count_objs = u32::try_from(self.objects.len())
            .map_err(|_| LinuxKernelDrmError::AtomicCountOverflow)?;
        Ok(DrmModeAtomic {
            flags,
            count_objs,
            objs_ptr: slice_address(&self.objects),
            count_props_ptr: slice_address(&self.property_counts),
            props_ptr: slice_address(&self.properties),
            prop_values_ptr: slice_address(&self.values),
            ..DrmModeAtomic::default()
        })
    }
}

fn checked_query_count(collection: &'static str, count: u32) -> Result<(), LinuxKernelDrmError> {
    if count > MAX_QUERY_ITEMS {
        Err(LinuxKernelDrmError::QueryCountTooLarge {
            collection,
            count,
            maximum: MAX_QUERY_ITEMS,
        })
    } else {
        Ok(())
    }
}

fn verify_query_count(
    collection: &'static str,
    capacity: u32,
    reported: u32,
) -> Result<(), LinuxKernelDrmError> {
    if reported > capacity {
        Err(LinuxKernelDrmError::QueryChanged {
            collection,
            capacity,
            reported,
        })
    } else {
        Ok(())
    }
}

fn slice_address<T>(values: &[T]) -> u64 {
    if values.is_empty() {
        0
    } else {
        (values.as_ptr() as usize) as u64
    }
}

fn mut_slice_address<T>(values: &mut [T]) -> u64 {
    if values.is_empty() {
        0
    } else {
        (values.as_mut_ptr() as usize) as u64
    }
}

fn value_address<T>(value: &T) -> u64 {
    (value as *const T as usize) as u64
}

fn mut_value_address<T>(value: &mut T) -> u64 {
    (value as *mut T as usize) as u64
}

fn ioctl_mut<T>(
    fd: RawFd,
    request: u64,
    value: &mut T,
    operation: &'static str,
) -> Result<(), LinuxKernelDrmError> {
    // SAFETY: each caller pairs the request code with its exact repr(C) UAPI
    // value, keeps that value live and writable, and owns `fd` for this call.
    let result = unsafe { libc::ioctl(fd, request as IoctlRequest, value as *mut T) };
    if result == 0 {
        Ok(())
    } else {
        Err(ioctl_result_error(operation, result))
    }
}

fn ioctl_no_arg(
    fd: RawFd,
    request: u64,
    operation: &'static str,
) -> Result<(), LinuxKernelDrmError> {
    // SAFETY: this exact DRM request has no argument and `fd` is owned by the
    // adapter for the duration of the call.
    let result = unsafe { libc::ioctl(fd, request as IoctlRequest, 0 as libc::c_ulong) };
    if result == 0 {
        Ok(())
    } else {
        Err(ioctl_result_error(operation, result))
    }
}

fn ioctl_result_error(operation: &'static str, result: libc::c_int) -> LinuxKernelDrmError {
    LinuxKernelDrmError::SystemCall {
        operation,
        errno: if result < 0 { last_errno() } else { libc::EIO },
    }
}

fn system_call_error(operation: &'static str) -> LinuxKernelDrmError {
    LinuxKernelDrmError::SystemCall {
        operation,
        errno: last_errno(),
    }
}

fn last_errno() -> i32 {
    std::io::Error::last_os_error()
        .raw_os_error()
        .unwrap_or(libc::EIO)
}

fn close_kernel_written_fd(fd: RawFd) {
    // SAFETY: the kernel wrote this one nonnegative fd into adapter-owned
    // storage; constructing and dropping OwnedFd closes it exactly once.
    drop(unsafe { OwnedFd::from_raw_fd(fd) });
}

fn has_cloexec(fd_flags: libc::c_int) -> bool {
    fd_flags & libc::FD_CLOEXEC != 0
}

fn poll_events_are_success(revents: libc::c_short) -> bool {
    let fatal = libc::POLLERR | libc::POLLHUP | libc::POLLNVAL;
    revents & fatal == 0 && revents & libc::POLLIN != 0
}

fn require_cloexec(
    fd: &OwnedFd,
    missing_flag: LinuxKernelDrmError,
    operation: &'static str,
) -> Result<(), LinuxKernelDrmError> {
    // SAFETY: F_GETFD only observes this live owned descriptor.
    let flags = unsafe { libc::fcntl(fd.as_raw_fd(), libc::F_GETFD) };
    if flags < 0 {
        return Err(system_call_error(operation));
    }
    if has_cloexec(flags) {
        Ok(())
    } else {
        Err(missing_flag)
    }
}

fn wait_one_fence(
    fence: &OwnedFd,
    slot: u64,
    timeout_millis: u32,
) -> Result<(), LinuxKernelDrmError> {
    let deadline = Deadline::after(monotonic_now()?, timeout_millis);
    loop {
        let timeout = deadline.remaining_poll_millis(monotonic_now()?);
        if timeout == 0 {
            return Err(LinuxKernelDrmError::OutFenceTimeout { slot });
        }
        let mut poll_fd = libc::pollfd {
            fd: fence.as_raw_fd(),
            events: libc::POLLIN,
            revents: 0,
        };
        // SAFETY: `poll_fd` is one initialized writable value and `fence`
        // keeps its descriptor live for this bounded call.
        let result = unsafe { libc::poll(&mut poll_fd, 1, timeout) };
        if result > 0 {
            return if poll_events_are_success(poll_fd.revents) {
                Ok(())
            } else {
                Err(LinuxKernelDrmError::OutFencePollEvents {
                    slot,
                    revents: poll_fd.revents,
                })
            };
        }
        if result == 0 {
            return Err(LinuxKernelDrmError::OutFenceTimeout { slot });
        }
        let errno = last_errno();
        if errno != libc::EINTR {
            return Err(LinuxKernelDrmError::SystemCall {
                operation: "poll(out-fence)",
                errno,
            });
        }
    }
}

fn monotonic_now() -> Result<MonotonicTime, LinuxKernelDrmError> {
    let mut time = libc::timespec {
        tv_sec: 0,
        tv_nsec: 0,
    };
    // SAFETY: `time` is one initialized writable timespec and CLOCK_MONOTONIC
    // is a non-adjustable clock suitable for a bounded deadline.
    let result = unsafe { libc::clock_gettime(libc::CLOCK_MONOTONIC, &mut time) };
    if result != 0 {
        return Err(system_call_error("clock_gettime(CLOCK_MONOTONIC)"));
    }
    if time.tv_sec < 0 || !(0..1_000_000_000).contains(&time.tv_nsec) {
        return Err(LinuxKernelDrmError::SystemCall {
            operation: "clock_gettime(CLOCK_MONOTONIC) returned an invalid time",
            errno: libc::EOVERFLOW,
        });
    }
    Ok(MonotonicTime::from_parts(
        time.tv_sec as u64,
        time.tv_nsec as u32,
    ))
}

#[cfg(test)]
mod tests {
    use super::*;

    fn pipe_pair() -> (OwnedFd, OwnedFd) {
        let mut fds = [-1; 2];
        // SAFETY: `fds` is writable storage for the two descriptors returned
        // by pipe, and success transfers both descriptors to this function.
        assert_eq!(unsafe { libc::pipe(fds.as_mut_ptr()) }, 0);
        // SAFETY: successful pipe returned two distinct owned descriptors.
        let read = unsafe { OwnedFd::from_raw_fd(fds[0]) };
        // SAFETY: successful pipe returned two distinct owned descriptors.
        let write = unsafe { OwnedFd::from_raw_fd(fds[1]) };
        (read, write)
    }

    fn assert_fd_closed(fd: RawFd) {
        // SAFETY: F_GETFD only observes the numeric descriptor and does not
        // consume ownership. The expected EBADF proves it was closed.
        assert_eq!(unsafe { libc::fcntl(fd, libc::F_GETFD) }, -1);
        assert_eq!(last_errno(), libc::EBADF);
    }

    fn kernel_with_pending_fence(
        slot: CompletionSlot,
        fence: OwnedFd,
    ) -> (LinuxKernelDrm, OwnedFd) {
        let (owner, owner_peer) = pipe_pair();
        let mut kernel = LinuxKernelDrm::from_owned_fd(owner);
        assert!(kernel
            .pending_fences
            .insert(slot.get(), PendingFences { crtc: fence },)
            .is_ok());
        (kernel, owner_peer)
    }

    #[test]
    fn cloexec_validation_requires_the_exact_fd_flag() {
        assert!(!has_cloexec(0));
        assert!(has_cloexec(libc::FD_CLOEXEC));
        assert!(has_cloexec(libc::FD_CLOEXEC | 0x4000));
    }

    #[test]
    fn fatal_poll_events_win_even_when_pollin_is_present() {
        assert!(poll_events_are_success(libc::POLLIN));
        for event in [libc::POLLERR, libc::POLLHUP, libc::POLLNVAL] {
            assert!(!poll_events_are_success(libc::POLLIN | event));
        }
        assert!(!poll_events_are_success(libc::POLLOUT));
    }

    #[test]
    fn successful_wait_closes_and_removes_the_pending_fence() {
        let slot = CompletionSlot::new(17).unwrap();
        let (fence, writer) = pipe_pair();
        let fence_fd = fence.as_raw_fd();
        let (mut kernel, _owner_peer) = kernel_with_pending_fence(slot, fence);
        let byte = [1_u8];
        // SAFETY: `writer` is live and `byte` is one readable byte.
        assert_eq!(
            unsafe { libc::write(writer.as_raw_fd(), byte.as_ptr().cast(), byte.len()) },
            1
        );

        let completion = kernel
            .wait_out_fence(OutFenceWait {
                receipt: FenceReceipt { slot },
                timeout_millis: 100,
            })
            .unwrap();
        assert_eq!(completion.slot, slot);
        assert!(!kernel.pending_fences.contains(slot.get()));
        assert_fd_closed(fence_fd);
    }

    #[test]
    fn timeout_closes_and_removes_the_pending_fence() {
        let slot = CompletionSlot::new(18).unwrap();
        let (fence, _writer) = pipe_pair();
        let fence_fd = fence.as_raw_fd();
        let (mut kernel, _owner_peer) = kernel_with_pending_fence(slot, fence);

        assert_eq!(
            kernel.wait_out_fence(OutFenceWait {
                receipt: FenceReceipt { slot },
                timeout_millis: 1,
            }),
            Err(LinuxKernelDrmError::OutFenceTimeout { slot: slot.get() })
        );
        assert!(!kernel.pending_fences.contains(slot.get()));
        assert_fd_closed(fence_fd);
    }
}
