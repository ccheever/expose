//! Minimal hand-written DRM UAPI used by the raw owner.
//!
//! The field order and request numbers mirror Linux `drm.h` and `drm_mode.h`.
//! Fixed-width pointer fields are represented as `u64`, exactly as required by
//! the 32/64-bit compatible KMS ABI.

#![cfg_attr(all(test, not(target_os = "linux")), allow(dead_code))]

use std::mem::size_of;

pub(crate) const DRM_IOCTL_BASE: u8 = b'd';

const IOC_NRBITS: u32 = 8;
const IOC_TYPEBITS: u32 = 8;
const IOC_SIZEBITS: u32 = 14;
const IOC_NRSHIFT: u32 = 0;
const IOC_TYPESHIFT: u32 = IOC_NRSHIFT + IOC_NRBITS;
const IOC_SIZESHIFT: u32 = IOC_TYPESHIFT + IOC_TYPEBITS;
const IOC_DIRSHIFT: u32 = IOC_SIZESHIFT + IOC_SIZEBITS;
const IOC_NONE: u32 = 0;
const IOC_WRITE: u32 = 1;
const IOC_READ: u32 = 2;

const fn ioc(direction: u32, number: u8, size: usize) -> u64 {
    ((direction as u64) << IOC_DIRSHIFT)
        | ((DRM_IOCTL_BASE as u64) << IOC_TYPESHIFT)
        | ((number as u64) << IOC_NRSHIFT)
        | ((size as u64) << IOC_SIZESHIFT)
}

const fn io(number: u8) -> u64 {
    ioc(IOC_NONE, number, 0)
}

const fn iow<T>(number: u8) -> u64 {
    ioc(IOC_WRITE, number, size_of::<T>())
}

const fn iowr<T>(number: u8) -> u64 {
    ioc(IOC_READ | IOC_WRITE, number, size_of::<T>())
}

#[repr(C)]
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub(crate) struct DrmSetClientCap {
    pub(crate) capability: u64,
    pub(crate) value: u64,
}

/// `union drm_wait_vblank`, large enough for both its request and reply arms.
/// The two trailing native longs are the request signal followed by padding,
/// or the reply's seconds and microseconds respectively.
#[repr(C)]
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub(crate) struct DrmWaitVblank {
    pub(crate) request_type: u32,
    pub(crate) sequence: u32,
    pub(crate) payload: [libc::c_long; 2],
}

#[repr(C)]
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub(crate) struct DrmModeModeInfo {
    pub(crate) clock: u32,
    pub(crate) hdisplay: u16,
    pub(crate) hsync_start: u16,
    pub(crate) hsync_end: u16,
    pub(crate) htotal: u16,
    pub(crate) hskew: u16,
    pub(crate) vdisplay: u16,
    pub(crate) vsync_start: u16,
    pub(crate) vsync_end: u16,
    pub(crate) vtotal: u16,
    pub(crate) vscan: u16,
    pub(crate) vrefresh: u32,
    pub(crate) flags: u32,
    pub(crate) mode_type: u32,
    pub(crate) name: [u8; 32],
}

#[repr(C)]
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub(crate) struct DrmModeCardRes {
    pub(crate) fb_id_ptr: u64,
    pub(crate) crtc_id_ptr: u64,
    pub(crate) connector_id_ptr: u64,
    pub(crate) encoder_id_ptr: u64,
    pub(crate) count_fbs: u32,
    pub(crate) count_crtcs: u32,
    pub(crate) count_connectors: u32,
    pub(crate) count_encoders: u32,
    pub(crate) min_width: u32,
    pub(crate) max_width: u32,
    pub(crate) min_height: u32,
    pub(crate) max_height: u32,
}

#[repr(C)]
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub(crate) struct DrmModeCrtc {
    pub(crate) set_connectors_ptr: u64,
    pub(crate) count_connectors: u32,
    pub(crate) crtc_id: u32,
    pub(crate) fb_id: u32,
    pub(crate) x: u32,
    pub(crate) y: u32,
    pub(crate) gamma_size: u32,
    pub(crate) mode_valid: u32,
    pub(crate) mode: DrmModeModeInfo,
}

#[repr(C)]
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub(crate) struct DrmModeGetConnector {
    pub(crate) encoders_ptr: u64,
    pub(crate) modes_ptr: u64,
    pub(crate) props_ptr: u64,
    pub(crate) prop_values_ptr: u64,
    pub(crate) count_modes: u32,
    pub(crate) count_props: u32,
    pub(crate) count_encoders: u32,
    pub(crate) encoder_id: u32,
    pub(crate) connector_id: u32,
    pub(crate) connector_type: u32,
    pub(crate) connector_type_id: u32,
    pub(crate) connection: u32,
    pub(crate) mm_width: u32,
    pub(crate) mm_height: u32,
    pub(crate) subpixel: u32,
    pub(crate) pad: u32,
}

#[repr(C)]
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub(crate) struct DrmModeGetEncoder {
    pub(crate) encoder_id: u32,
    pub(crate) encoder_type: u32,
    pub(crate) crtc_id: u32,
    pub(crate) possible_crtcs: u32,
    pub(crate) possible_clones: u32,
}

#[repr(C)]
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub(crate) struct DrmModeGetProperty {
    pub(crate) values_ptr: u64,
    pub(crate) enum_blob_ptr: u64,
    pub(crate) prop_id: u32,
    pub(crate) flags: u32,
    pub(crate) name: [u8; 32],
    pub(crate) count_values: u32,
    pub(crate) count_enum_blobs: u32,
}

#[repr(C)]
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub(crate) struct DrmModeGetBlob {
    pub(crate) blob_id: u32,
    pub(crate) length: u32,
    pub(crate) data: u64,
}

#[repr(C)]
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub(crate) struct DrmModeFbCmd2 {
    pub(crate) fb_id: u32,
    pub(crate) width: u32,
    pub(crate) height: u32,
    pub(crate) pixel_format: u32,
    pub(crate) flags: u32,
    pub(crate) handles: [u32; 4],
    pub(crate) pitches: [u32; 4],
    pub(crate) offsets: [u32; 4],
    pub(crate) modifiers: [u64; 4],
}

#[repr(C)]
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub(crate) struct DrmModeObjGetProperties {
    pub(crate) props_ptr: u64,
    pub(crate) prop_values_ptr: u64,
    pub(crate) count_props: u32,
    pub(crate) obj_id: u32,
    pub(crate) obj_type: u32,
}

#[repr(C)]
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub(crate) struct DrmModeCreateDumb {
    pub(crate) height: u32,
    pub(crate) width: u32,
    pub(crate) bpp: u32,
    pub(crate) flags: u32,
    pub(crate) handle: u32,
    pub(crate) pitch: u32,
    pub(crate) size: u64,
}

#[repr(C)]
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub(crate) struct DrmModeMapDumb {
    pub(crate) handle: u32,
    pub(crate) pad: u32,
    pub(crate) offset: u64,
}

#[repr(C)]
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub(crate) struct DrmModeDestroyDumb {
    pub(crate) handle: u32,
}

#[repr(C)]
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub(crate) struct DrmModeGetPlaneRes {
    pub(crate) plane_id_ptr: u64,
    pub(crate) count_planes: u32,
}

#[repr(C)]
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub(crate) struct DrmModeGetPlane {
    pub(crate) plane_id: u32,
    pub(crate) crtc_id: u32,
    pub(crate) fb_id: u32,
    pub(crate) possible_crtcs: u32,
    pub(crate) gamma_size: u32,
    pub(crate) count_format_types: u32,
    pub(crate) format_type_ptr: u64,
}

#[repr(C)]
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub(crate) struct DrmModeAtomic {
    pub(crate) flags: u32,
    pub(crate) count_objs: u32,
    pub(crate) objs_ptr: u64,
    pub(crate) count_props_ptr: u64,
    pub(crate) props_ptr: u64,
    pub(crate) prop_values_ptr: u64,
    pub(crate) reserved: u64,
    pub(crate) user_data: u64,
}

#[repr(C)]
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub(crate) struct DrmModeCreateBlob {
    pub(crate) data: u64,
    pub(crate) length: u32,
    pub(crate) blob_id: u32,
}

#[repr(C)]
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub(crate) struct DrmModeDestroyBlob {
    pub(crate) blob_id: u32,
}

#[repr(C)]
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub(crate) struct DrmFormatModifierBlob {
    pub(crate) version: u32,
    pub(crate) flags: u32,
    pub(crate) count_formats: u32,
    pub(crate) formats_offset: u32,
    pub(crate) count_modifiers: u32,
    pub(crate) modifiers_offset: u32,
}

#[repr(C)]
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub(crate) struct DrmFormatModifier {
    pub(crate) formats: u64,
    pub(crate) offset: u32,
    pub(crate) pad: u32,
    pub(crate) modifier: u64,
}

pub(crate) const DRM_CLIENT_CAP_UNIVERSAL_PLANES: u64 = 2;
pub(crate) const DRM_CLIENT_CAP_ATOMIC: u64 = 3;
pub(crate) const DRM_CLIENT_CAP_WRITEBACK_CONNECTORS: u64 = 5;

pub(crate) const DRM_VBLANK_RELATIVE: u32 = 0x1;
pub(crate) const DRM_VBLANK_HIGH_CRTC_MASK: u32 = 0x0000_003e;
pub(crate) const DRM_VBLANK_HIGH_CRTC_SHIFT: u32 = 1;

pub(crate) const DRM_MODE_OBJECT_CRTC: u32 = 0xcccc_cccc;
pub(crate) const DRM_MODE_OBJECT_CONNECTOR: u32 = 0xc0c0_c0c0;
pub(crate) const DRM_MODE_OBJECT_PLANE: u32 = 0xeeee_eeee;

pub(crate) const DRM_IOCTL_SET_CLIENT_CAP: u64 = iow::<DrmSetClientCap>(0x0d);
pub(crate) const DRM_IOCTL_SET_MASTER: u64 = io(0x1e);
pub(crate) const DRM_IOCTL_DROP_MASTER: u64 = io(0x1f);
pub(crate) const DRM_IOCTL_WAIT_VBLANK: u64 = iowr::<DrmWaitVblank>(0x3a);
pub(crate) const DRM_IOCTL_MODE_GETRESOURCES: u64 = iowr::<DrmModeCardRes>(0xa0);
pub(crate) const DRM_IOCTL_MODE_GETCRTC: u64 = iowr::<DrmModeCrtc>(0xa1);
pub(crate) const DRM_IOCTL_MODE_GETENCODER: u64 = iowr::<DrmModeGetEncoder>(0xa6);
pub(crate) const DRM_IOCTL_MODE_GETCONNECTOR: u64 = iowr::<DrmModeGetConnector>(0xa7);
pub(crate) const DRM_IOCTL_MODE_GETPROPERTY: u64 = iowr::<DrmModeGetProperty>(0xaa);
pub(crate) const DRM_IOCTL_MODE_GETPROPBLOB: u64 = iowr::<DrmModeGetBlob>(0xac);
pub(crate) const DRM_IOCTL_MODE_RMFB: u64 = iowr::<u32>(0xaf);
pub(crate) const DRM_IOCTL_MODE_CREATE_DUMB: u64 = iowr::<DrmModeCreateDumb>(0xb2);
pub(crate) const DRM_IOCTL_MODE_MAP_DUMB: u64 = iowr::<DrmModeMapDumb>(0xb3);
pub(crate) const DRM_IOCTL_MODE_DESTROY_DUMB: u64 = iowr::<DrmModeDestroyDumb>(0xb4);
pub(crate) const DRM_IOCTL_MODE_GETPLANERESOURCES: u64 = iowr::<DrmModeGetPlaneRes>(0xb5);
pub(crate) const DRM_IOCTL_MODE_GETPLANE: u64 = iowr::<DrmModeGetPlane>(0xb6);
pub(crate) const DRM_IOCTL_MODE_ADDFB2: u64 = iowr::<DrmModeFbCmd2>(0xb8);
pub(crate) const DRM_IOCTL_MODE_OBJ_GETPROPERTIES: u64 = iowr::<DrmModeObjGetProperties>(0xb9);
pub(crate) const DRM_IOCTL_MODE_ATOMIC: u64 = iowr::<DrmModeAtomic>(0xbc);
pub(crate) const DRM_IOCTL_MODE_CREATEPROPBLOB: u64 = iowr::<DrmModeCreateBlob>(0xbd);
pub(crate) const DRM_IOCTL_MODE_DESTROYPROPBLOB: u64 = iowr::<DrmModeDestroyBlob>(0xbe);

#[cfg(test)]
mod tests {
    use std::mem::{align_of, offset_of, size_of};

    use super::*;

    #[test]
    fn fixed_uapi_struct_sizes_match_drm_headers() {
        let layouts = [
            (
                size_of::<DrmSetClientCap>(),
                16,
                align_of::<DrmSetClientCap>(),
                8,
            ),
            (
                size_of::<DrmWaitVblank>(),
                24,
                align_of::<DrmWaitVblank>(),
                8,
            ),
            (
                size_of::<DrmModeModeInfo>(),
                68,
                align_of::<DrmModeModeInfo>(),
                4,
            ),
            (
                size_of::<DrmModeCardRes>(),
                64,
                align_of::<DrmModeCardRes>(),
                8,
            ),
            (size_of::<DrmModeCrtc>(), 104, align_of::<DrmModeCrtc>(), 8),
            (
                size_of::<DrmModeGetConnector>(),
                80,
                align_of::<DrmModeGetConnector>(),
                8,
            ),
            (
                size_of::<DrmModeGetEncoder>(),
                20,
                align_of::<DrmModeGetEncoder>(),
                4,
            ),
            (
                size_of::<DrmModeGetProperty>(),
                64,
                align_of::<DrmModeGetProperty>(),
                8,
            ),
            (
                size_of::<DrmModeGetBlob>(),
                16,
                align_of::<DrmModeGetBlob>(),
                8,
            ),
            (
                size_of::<DrmModeFbCmd2>(),
                104,
                align_of::<DrmModeFbCmd2>(),
                8,
            ),
            (
                size_of::<DrmModeObjGetProperties>(),
                32,
                align_of::<DrmModeObjGetProperties>(),
                8,
            ),
            (
                size_of::<DrmModeCreateDumb>(),
                32,
                align_of::<DrmModeCreateDumb>(),
                8,
            ),
            (
                size_of::<DrmModeMapDumb>(),
                16,
                align_of::<DrmModeMapDumb>(),
                8,
            ),
            (
                size_of::<DrmModeDestroyDumb>(),
                4,
                align_of::<DrmModeDestroyDumb>(),
                4,
            ),
            (
                size_of::<DrmModeGetPlaneRes>(),
                16,
                align_of::<DrmModeGetPlaneRes>(),
                8,
            ),
            (
                size_of::<DrmModeGetPlane>(),
                32,
                align_of::<DrmModeGetPlane>(),
                8,
            ),
            (
                size_of::<DrmModeAtomic>(),
                56,
                align_of::<DrmModeAtomic>(),
                8,
            ),
            (
                size_of::<DrmModeCreateBlob>(),
                16,
                align_of::<DrmModeCreateBlob>(),
                8,
            ),
            (
                size_of::<DrmModeDestroyBlob>(),
                4,
                align_of::<DrmModeDestroyBlob>(),
                4,
            ),
            (
                size_of::<DrmFormatModifierBlob>(),
                24,
                align_of::<DrmFormatModifierBlob>(),
                4,
            ),
            (
                size_of::<DrmFormatModifier>(),
                24,
                align_of::<DrmFormatModifier>(),
                8,
            ),
        ];
        for (actual_size, expected_size, actual_align, expected_align) in layouts {
            assert_eq!(actual_size, expected_size);
            assert_eq!(actual_align, expected_align);
        }
    }

    #[test]
    fn pointer_and_trailing_array_offsets_match_drm_headers() {
        assert_eq!(offset_of!(DrmModeModeInfo, name), 36);
        assert_eq!(offset_of!(DrmWaitVblank, payload), 8);
        assert_eq!(offset_of!(DrmModeCardRes, count_fbs), 32);
        assert_eq!(offset_of!(DrmModeCrtc, mode), 36);
        assert_eq!(offset_of!(DrmModeGetConnector, count_modes), 32);
        assert_eq!(offset_of!(DrmModeGetProperty, name), 24);
        assert_eq!(offset_of!(DrmModeFbCmd2, handles), 20);
        assert_eq!(offset_of!(DrmModeFbCmd2, modifiers), 72);
        assert_eq!(offset_of!(DrmModeGetPlane, format_type_ptr), 24);
        assert_eq!(offset_of!(DrmModeAtomic, objs_ptr), 8);
        assert_eq!(offset_of!(DrmModeAtomic, user_data), 48);
    }

    #[test]
    fn linux_iowr_arithmetic_matches_documented_request_codes() {
        assert_eq!(DRM_IOCTL_SET_MASTER, 0x0000_641e);
        assert_eq!(DRM_IOCTL_DROP_MASTER, 0x0000_641f);
        assert_eq!(DRM_IOCTL_WAIT_VBLANK, 0xc018_643a);
        assert_eq!(DRM_IOCTL_SET_CLIENT_CAP, 0x4010_640d);
        assert_eq!(DRM_IOCTL_MODE_GETRESOURCES, 0xc040_64a0);
        assert_eq!(DRM_IOCTL_MODE_GETCRTC, 0xc068_64a1);
        assert_eq!(DRM_IOCTL_MODE_GETENCODER, 0xc014_64a6);
        assert_eq!(DRM_IOCTL_MODE_GETCONNECTOR, 0xc050_64a7);
        assert_eq!(DRM_IOCTL_MODE_GETPROPERTY, 0xc040_64aa);
        assert_eq!(DRM_IOCTL_MODE_GETPROPBLOB, 0xc010_64ac);
        assert_eq!(DRM_IOCTL_MODE_RMFB, 0xc004_64af);
        assert_eq!(DRM_IOCTL_MODE_CREATE_DUMB, 0xc020_64b2);
        assert_eq!(DRM_IOCTL_MODE_MAP_DUMB, 0xc010_64b3);
        assert_eq!(DRM_IOCTL_MODE_DESTROY_DUMB, 0xc004_64b4);
        assert_eq!(DRM_IOCTL_MODE_GETPLANERESOURCES, 0xc010_64b5);
        assert_eq!(DRM_IOCTL_MODE_GETPLANE, 0xc020_64b6);
        assert_eq!(DRM_IOCTL_MODE_ADDFB2, 0xc068_64b8);
        assert_eq!(DRM_IOCTL_MODE_OBJ_GETPROPERTIES, 0xc020_64b9);
        assert_eq!(DRM_IOCTL_MODE_ATOMIC, 0xc038_64bc);
        assert_eq!(DRM_IOCTL_MODE_CREATEPROPBLOB, 0xc010_64bd);
        assert_eq!(DRM_IOCTL_MODE_DESTROYPROPBLOB, 0xc004_64be);
    }
}
