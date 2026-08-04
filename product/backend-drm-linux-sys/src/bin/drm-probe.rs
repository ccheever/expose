//! Caller-directed DRM/KMS profile probe.
//!
//! Device discovery lives in this executable, never in the library owner. The
//! only node it can open is the exact path supplied as argv[1].

#[cfg(target_os = "linux")]
#[path = "../uapi.rs"]
mod uapi;

#[cfg(target_os = "linux")]
mod platform {
    use std::error::Error;
    use std::fmt;
    use std::fs::OpenOptions;
    use std::mem::size_of;
    use std::os::fd::{AsRawFd, RawFd};

    use super::uapi::{
        DrmModeCardRes, DrmModeCrtc, DrmModeGetBlob, DrmModeGetConnector, DrmModeGetEncoder,
        DrmModeGetPlane, DrmModeGetPlaneRes, DrmModeGetProperty, DrmModeModeInfo,
        DrmModeObjGetProperties, DrmSetClientCap, DRM_CLIENT_CAP_ATOMIC,
        DRM_CLIENT_CAP_UNIVERSAL_PLANES, DRM_CLIENT_CAP_WRITEBACK_CONNECTORS,
        DRM_IOCTL_MODE_GETCONNECTOR, DRM_IOCTL_MODE_GETCRTC, DRM_IOCTL_MODE_GETENCODER,
        DRM_IOCTL_MODE_GETPLANE, DRM_IOCTL_MODE_GETPLANERESOURCES, DRM_IOCTL_MODE_GETPROPBLOB,
        DRM_IOCTL_MODE_GETPROPERTY, DRM_IOCTL_MODE_GETRESOURCES, DRM_IOCTL_MODE_OBJ_GETPROPERTIES,
        DRM_IOCTL_SET_CLIENT_CAP, DRM_MODE_OBJECT_CONNECTOR, DRM_MODE_OBJECT_CRTC,
        DRM_MODE_OBJECT_PLANE,
    };

    const MAX_QUERY_ITEMS: u32 = 4_096;
    const DRM_MODE_CONNECTED: u32 = 1;
    const DRM_MODE_TYPE_PREFERRED: u32 = 1 << 3;
    const DRM_MODE_CONNECTOR_WRITEBACK: u32 = 18;
    const DRM_PLANE_TYPE_PRIMARY: u64 = 1;
    const DRM_FORMAT_XRGB8888: u32 = u32::from_le_bytes(*b"XR24");

    pub fn run(node: &str) -> Result<(), ProbeError> {
        let file = OpenOptions::new()
            .read(true)
            .write(true)
            .open(node)
            .map_err(|error| ProbeError::Open {
                path: node.to_owned(),
                errno: error.raw_os_error().unwrap_or(libc::EIO),
            })?;
        let fd = file.as_raw_fd();

        // Atomic properties, primary planes, and writeback connectors are all
        // fd-view capabilities. They must be enabled before the first resource
        // query or the resulting profile would be silently incomplete.
        set_client_cap(fd, DRM_CLIENT_CAP_ATOMIC, "DRM_CLIENT_CAP_ATOMIC")?;
        set_client_cap(
            fd,
            DRM_CLIENT_CAP_UNIVERSAL_PLANES,
            "DRM_CLIENT_CAP_UNIVERSAL_PLANES",
        )?;
        set_client_cap(
            fd,
            DRM_CLIENT_CAP_WRITEBACK_CONNECTORS,
            "DRM_CLIENT_CAP_WRITEBACK_CONNECTORS",
        )?;

        let resources = query_resources(fd)?;
        let connectors = resources
            .connectors
            .iter()
            .copied()
            .map(|id| query_connector(fd, id))
            .collect::<Result<Vec<_>, _>>()?;
        let encoders = resources
            .encoders
            .iter()
            .copied()
            .map(|id| query_encoder(fd, id))
            .collect::<Result<Vec<_>, _>>()?;
        let crtcs = resources
            .crtcs
            .iter()
            .copied()
            .map(|id| query_crtc(fd, id))
            .collect::<Result<Vec<_>, _>>()?;
        let plane_ids = query_plane_ids(fd)?;
        let planes = plane_ids
            .iter()
            .copied()
            .map(|id| query_plane(fd, id))
            .collect::<Result<Vec<_>, _>>()?;

        print_inventory(&resources, &connectors, &encoders, &crtcs, &planes);

        let (connector, mode, crtc_id, crtc_index) =
            select_route(&resources, &connectors, &encoders)?;
        let plane = select_primary_plane(fd, &planes, crtc_index)?;
        let connector_properties =
            query_object_properties(fd, connector.id, DRM_MODE_OBJECT_CONNECTOR)?;
        let crtc_properties = query_object_properties(fd, crtc_id, DRM_MODE_OBJECT_CRTC)?;
        let plane_properties = query_object_properties(fd, plane.id, DRM_MODE_OBJECT_PLANE)?;

        let connector_crtc_id = required_property(&connector_properties, "CRTC_ID")?.id;
        let crtc_mode_id = required_property(&crtc_properties, "MODE_ID")?.id;
        let crtc_active = required_property(&crtc_properties, "ACTIVE")?.id;
        let crtc_out_fence_ptr = required_property(&crtc_properties, "OUT_FENCE_PTR")?.id;
        let plane_fb_id = required_property(&plane_properties, "FB_ID")?.id;
        let plane_crtc_id = required_property(&plane_properties, "CRTC_ID")?.id;
        let plane_src_x = required_property(&plane_properties, "SRC_X")?.id;
        let plane_src_y = required_property(&plane_properties, "SRC_Y")?.id;
        let plane_src_w = required_property(&plane_properties, "SRC_W")?.id;
        let plane_src_h = required_property(&plane_properties, "SRC_H")?.id;
        let plane_crtc_x = required_property(&plane_properties, "CRTC_X")?.id;
        let plane_crtc_y = required_property(&plane_properties, "CRTC_Y")?.id;
        let plane_crtc_w = required_property(&plane_properties, "CRTC_W")?.id;
        let plane_crtc_h = required_property(&plane_properties, "CRTC_H")?.id;

        let writeback_candidates = query_writeback_profiles(fd, &connectors)?;
        let writeback = writeback_candidates
            .iter()
            .find(|candidate| candidate.formats.contains(&DRM_FORMAT_XRGB8888));

        let mode_bytes = canonical_mode_bytes(mode);
        let mode_hex = mode_bytes
            .iter()
            .map(|byte| format!("{byte:02x}"))
            .collect::<String>();
        let width = u32::from(mode.hdisplay);
        let height = u32::from(mode.vdisplay);
        let tight_size = u64::from(width)
            .checked_mul(u64::from(height))
            .and_then(|pixels| pixels.checked_mul(4))
            .ok_or(ProbeError::ArithmeticOverflow)?;
        let buffer_size_ceiling = tight_size
            .checked_mul(2)
            .ok_or(ProbeError::ArithmeticOverflow)?;

        println!(
            "# selected_connector={} ({})",
            connector.id,
            connector_name(connector)
        );
        println!("# selected_crtc={crtc_id}");
        println!("# selected_plane={} (Primary, XR24 linear)", plane.id);
        println!("# selected_mode={}x{}@{}", width, height, mode.vrefresh);
        for candidate in &writeback_candidates {
            println!(
                "# writeback_candidate={} ({}) formats={} xr24={}",
                candidate.connector_id,
                candidate.connector_name,
                format_list(&candidate.formats),
                candidate.formats.contains(&DRM_FORMAT_XRGB8888),
            );
        }
        match writeback {
            Some(writeback) => println!(
                "# writeback_connector={} ({})",
                writeback.connector_id, writeback.connector_name
            ),
            None => println!("# writeback_connector=none (no XR24-capable connector)"),
        }
        println!("format=expose-drm-profile-v1");
        println!("node={node}");
        println!("writeback_present={}", writeback.is_some());
        println!("connector_id={}", connector.id);
        println!("crtc_id={crtc_id}");
        println!("plane_id={}", plane.id);
        println!("width={width}");
        println!("height={height}");
        println!("mode_hex={mode_hex}");
        println!("connector_crtc_id={connector_crtc_id}");
        println!("crtc_mode_id={crtc_mode_id}");
        println!("crtc_active={crtc_active}");
        println!("crtc_out_fence_ptr={crtc_out_fence_ptr}");
        println!("plane_fb_id={plane_fb_id}");
        println!("plane_crtc_id={plane_crtc_id}");
        println!("plane_src_x={plane_src_x}");
        println!("plane_src_y={plane_src_y}");
        println!("plane_src_w={plane_src_w}");
        println!("plane_src_h={plane_src_h}");
        println!("plane_crtc_x={plane_crtc_x}");
        println!("plane_crtc_y={plane_crtc_y}");
        println!("plane_crtc_w={plane_crtc_w}");
        println!("plane_crtc_h={plane_crtc_h}");
        println!("buffer_size_ceiling={buffer_size_ceiling}");
        println!("completion_timeout_millis=5000");
        if let Some(writeback) = writeback {
            println!("writeback_connector_id={}", writeback.connector_id);
            println!("writeback_crtc_id={}", writeback.crtc_id);
            println!("writeback_fb_id={}", writeback.fb_id);
            println!("writeback_out_fence_ptr={}", writeback.out_fence_ptr);
            println!("writeback_pixel_formats={}", writeback.pixel_formats);
        }
        drop(file);
        Ok(())
    }

    fn set_client_cap(fd: RawFd, capability: u64, name: &'static str) -> Result<(), ProbeError> {
        let mut cap = DrmSetClientCap {
            capability,
            value: 1,
        };
        ioctl_mut(fd, DRM_IOCTL_SET_CLIENT_CAP, &mut cap, name)
    }

    #[derive(Debug)]
    struct Resources {
        framebuffers: Vec<u32>,
        crtcs: Vec<u32>,
        connectors: Vec<u32>,
        encoders: Vec<u32>,
    }

    fn query_resources(fd: RawFd) -> Result<Resources, ProbeError> {
        let mut raw = DrmModeCardRes::default();
        ioctl_mut(
            fd,
            DRM_IOCTL_MODE_GETRESOURCES,
            &mut raw,
            "DRM_IOCTL_MODE_GETRESOURCES(counts)",
        )?;
        check_count("framebuffers", raw.count_fbs)?;
        check_count("CRTCs", raw.count_crtcs)?;
        check_count("connectors", raw.count_connectors)?;
        check_count("encoders", raw.count_encoders)?;
        let capacities = [
            raw.count_fbs,
            raw.count_crtcs,
            raw.count_connectors,
            raw.count_encoders,
        ];
        let mut framebuffers = vec![0_u32; raw.count_fbs as usize];
        let mut crtcs = vec![0_u32; raw.count_crtcs as usize];
        let mut connectors = vec![0_u32; raw.count_connectors as usize];
        let mut encoders = vec![0_u32; raw.count_encoders as usize];
        raw.fb_id_ptr = mut_address(&mut framebuffers);
        raw.crtc_id_ptr = mut_address(&mut crtcs);
        raw.connector_id_ptr = mut_address(&mut connectors);
        raw.encoder_id_ptr = mut_address(&mut encoders);
        ioctl_mut(
            fd,
            DRM_IOCTL_MODE_GETRESOURCES,
            &mut raw,
            "DRM_IOCTL_MODE_GETRESOURCES(values)",
        )?;
        check_stable("framebuffers", capacities[0], raw.count_fbs)?;
        check_stable("CRTCs", capacities[1], raw.count_crtcs)?;
        check_stable("connectors", capacities[2], raw.count_connectors)?;
        check_stable("encoders", capacities[3], raw.count_encoders)?;
        framebuffers.truncate(raw.count_fbs as usize);
        crtcs.truncate(raw.count_crtcs as usize);
        connectors.truncate(raw.count_connectors as usize);
        encoders.truncate(raw.count_encoders as usize);
        Ok(Resources {
            framebuffers,
            crtcs,
            connectors,
            encoders,
        })
    }

    #[derive(Debug)]
    struct Connector {
        id: u32,
        connector_type: u32,
        connector_type_id: u32,
        connection: u32,
        encoder_id: u32,
        encoders: Vec<u32>,
        modes: Vec<DrmModeModeInfo>,
    }

    fn query_connector(fd: RawFd, id: u32) -> Result<Connector, ProbeError> {
        let mut seed = DrmModeModeInfo::default();
        let mut raw = DrmModeGetConnector {
            modes_ptr: (&mut seed as *mut DrmModeModeInfo) as u64,
            count_modes: 1,
            connector_id: id,
            ..DrmModeGetConnector::default()
        };
        ioctl_mut(
            fd,
            DRM_IOCTL_MODE_GETCONNECTOR,
            &mut raw,
            "DRM_IOCTL_MODE_GETCONNECTOR(counts)",
        )?;
        identity("connector", id, raw.connector_id)?;
        check_count("connector modes", raw.count_modes)?;
        check_count("connector properties", raw.count_props)?;
        check_count("connector encoders", raw.count_encoders)?;
        let capacities = [raw.count_modes, raw.count_props, raw.count_encoders];
        let mut modes = vec![DrmModeModeInfo::default(); raw.count_modes as usize];
        let mut props = vec![0_u32; raw.count_props as usize];
        let mut values = vec![0_u64; raw.count_props as usize];
        let mut encoders = vec![0_u32; raw.count_encoders as usize];
        if modes.is_empty() {
            // Keep a nonzero mode count/pointer on connectors with no modes
            // (notably writeback). Passing zero here is the GETCONNECTOR
            // force-probe convention and can mutate unrelated mode counts.
            raw.modes_ptr = (&mut seed as *mut DrmModeModeInfo) as u64;
            raw.count_modes = 1;
        } else {
            raw.modes_ptr = mut_address(&mut modes);
        }
        raw.props_ptr = mut_address(&mut props);
        raw.prop_values_ptr = mut_address(&mut values);
        raw.encoders_ptr = mut_address(&mut encoders);
        ioctl_mut(
            fd,
            DRM_IOCTL_MODE_GETCONNECTOR,
            &mut raw,
            "DRM_IOCTL_MODE_GETCONNECTOR(values)",
        )?;
        identity("connector", id, raw.connector_id)?;
        check_stable("connector modes", capacities[0], raw.count_modes)?;
        check_stable("connector properties", capacities[1], raw.count_props)?;
        check_stable("connector encoders", capacities[2], raw.count_encoders)?;
        modes.truncate(raw.count_modes as usize);
        encoders.truncate(raw.count_encoders as usize);
        Ok(Connector {
            id,
            connector_type: raw.connector_type,
            connector_type_id: raw.connector_type_id,
            connection: raw.connection,
            encoder_id: raw.encoder_id,
            encoders,
            modes,
        })
    }

    fn query_encoder(fd: RawFd, id: u32) -> Result<DrmModeGetEncoder, ProbeError> {
        let mut raw = DrmModeGetEncoder {
            encoder_id: id,
            ..DrmModeGetEncoder::default()
        };
        ioctl_mut(
            fd,
            DRM_IOCTL_MODE_GETENCODER,
            &mut raw,
            "DRM_IOCTL_MODE_GETENCODER",
        )?;
        identity("encoder", id, raw.encoder_id)?;
        Ok(raw)
    }

    fn query_crtc(fd: RawFd, id: u32) -> Result<DrmModeCrtc, ProbeError> {
        let mut raw = DrmModeCrtc {
            crtc_id: id,
            ..DrmModeCrtc::default()
        };
        ioctl_mut(
            fd,
            DRM_IOCTL_MODE_GETCRTC,
            &mut raw,
            "DRM_IOCTL_MODE_GETCRTC",
        )?;
        identity("CRTC", id, raw.crtc_id)?;
        Ok(raw)
    }

    fn query_plane_ids(fd: RawFd) -> Result<Vec<u32>, ProbeError> {
        let mut raw = DrmModeGetPlaneRes::default();
        ioctl_mut(
            fd,
            DRM_IOCTL_MODE_GETPLANERESOURCES,
            &mut raw,
            "DRM_IOCTL_MODE_GETPLANERESOURCES(count)",
        )?;
        check_count("planes", raw.count_planes)?;
        let capacity = raw.count_planes;
        let mut ids = vec![0_u32; capacity as usize];
        raw.plane_id_ptr = mut_address(&mut ids);
        ioctl_mut(
            fd,
            DRM_IOCTL_MODE_GETPLANERESOURCES,
            &mut raw,
            "DRM_IOCTL_MODE_GETPLANERESOURCES(values)",
        )?;
        check_stable("planes", capacity, raw.count_planes)?;
        ids.truncate(raw.count_planes as usize);
        Ok(ids)
    }

    #[derive(Debug)]
    struct Plane {
        id: u32,
        possible_crtcs: u32,
        formats: Vec<u32>,
    }

    fn query_plane(fd: RawFd, id: u32) -> Result<Plane, ProbeError> {
        let mut raw = DrmModeGetPlane {
            plane_id: id,
            ..DrmModeGetPlane::default()
        };
        ioctl_mut(
            fd,
            DRM_IOCTL_MODE_GETPLANE,
            &mut raw,
            "DRM_IOCTL_MODE_GETPLANE(count)",
        )?;
        identity("plane", id, raw.plane_id)?;
        check_count("plane formats", raw.count_format_types)?;
        let capacity = raw.count_format_types;
        let mut formats = vec![0_u32; capacity as usize];
        raw.format_type_ptr = mut_address(&mut formats);
        ioctl_mut(
            fd,
            DRM_IOCTL_MODE_GETPLANE,
            &mut raw,
            "DRM_IOCTL_MODE_GETPLANE(values)",
        )?;
        identity("plane", id, raw.plane_id)?;
        check_stable("plane formats", capacity, raw.count_format_types)?;
        formats.truncate(raw.count_format_types as usize);
        Ok(Plane {
            id,
            possible_crtcs: raw.possible_crtcs,
            formats,
        })
    }

    #[derive(Clone, Debug)]
    struct Property {
        id: u32,
        value: u64,
        name: String,
    }

    #[derive(Debug)]
    struct WritebackProfile {
        connector_id: u32,
        connector_name: String,
        crtc_id: u32,
        fb_id: u32,
        out_fence_ptr: u32,
        pixel_formats: u32,
        formats: Vec<u32>,
    }

    fn query_object_properties(
        fd: RawFd,
        id: u32,
        object_type: u32,
    ) -> Result<Vec<Property>, ProbeError> {
        let mut raw = DrmModeObjGetProperties {
            obj_id: id,
            obj_type: object_type,
            ..DrmModeObjGetProperties::default()
        };
        ioctl_mut(
            fd,
            DRM_IOCTL_MODE_OBJ_GETPROPERTIES,
            &mut raw,
            "DRM_IOCTL_MODE_OBJ_GETPROPERTIES(count)",
        )?;
        check_count("object properties", raw.count_props)?;
        let capacity = raw.count_props;
        let mut ids = vec![0_u32; capacity as usize];
        let mut values = vec![0_u64; capacity as usize];
        raw.props_ptr = mut_address(&mut ids);
        raw.prop_values_ptr = mut_address(&mut values);
        ioctl_mut(
            fd,
            DRM_IOCTL_MODE_OBJ_GETPROPERTIES,
            &mut raw,
            "DRM_IOCTL_MODE_OBJ_GETPROPERTIES(values)",
        )?;
        check_stable("object properties", capacity, raw.count_props)?;
        ids.truncate(raw.count_props as usize);
        values.truncate(raw.count_props as usize);
        ids.into_iter()
            .zip(values)
            .map(|(property_id, value)| {
                let mut property = DrmModeGetProperty {
                    prop_id: property_id,
                    ..DrmModeGetProperty::default()
                };
                ioctl_mut(
                    fd,
                    DRM_IOCTL_MODE_GETPROPERTY,
                    &mut property,
                    "DRM_IOCTL_MODE_GETPROPERTY",
                )?;
                identity("property", property_id, property.prop_id)?;
                Ok(Property {
                    id: property_id,
                    value,
                    name: c_string(&property.name),
                })
            })
            .collect()
    }

    fn required_property<'a>(
        properties: &'a [Property],
        name: &'static str,
    ) -> Result<&'a Property, ProbeError> {
        let mut matches = properties.iter().filter(|property| property.name == name);
        let property = matches.next().ok_or(ProbeError::MissingProperty { name })?;
        if matches.next().is_some() {
            return Err(ProbeError::DuplicateProperty { name });
        }
        Ok(property)
    }

    fn query_writeback_profiles(
        fd: RawFd,
        connectors: &[Connector],
    ) -> Result<Vec<WritebackProfile>, ProbeError> {
        connectors
            .iter()
            .filter(|connector| connector.connector_type == DRM_MODE_CONNECTOR_WRITEBACK)
            .map(|connector| {
                let properties =
                    query_object_properties(fd, connector.id, DRM_MODE_OBJECT_CONNECTOR)?;
                let crtc_id = required_property(&properties, "CRTC_ID")?.id;
                let fb_id = required_property(&properties, "WRITEBACK_FB_ID")?.id;
                let out_fence_ptr = required_property(&properties, "WRITEBACK_OUT_FENCE_PTR")?.id;
                let pixel_formats = required_property(&properties, "WRITEBACK_PIXEL_FORMATS")?;
                let blob = query_blob(fd, pixel_formats.value as u32)?;
                let formats = blob
                    .chunks_exact(size_of::<u32>())
                    .map(|bytes| u32::from_ne_bytes(bytes.try_into().expect("four-byte chunk")))
                    .collect();
                Ok(WritebackProfile {
                    connector_id: connector.id,
                    connector_name: connector_name(connector),
                    crtc_id,
                    fb_id,
                    out_fence_ptr,
                    pixel_formats: pixel_formats.id,
                    formats,
                })
            })
            .collect()
    }

    fn query_blob(fd: RawFd, id: u32) -> Result<Vec<u8>, ProbeError> {
        if id == 0 {
            return Err(ProbeError::MissingPropertyBlob);
        }
        let mut raw = DrmModeGetBlob {
            blob_id: id,
            ..DrmModeGetBlob::default()
        };
        ioctl_mut(
            fd,
            DRM_IOCTL_MODE_GETPROPBLOB,
            &mut raw,
            "DRM_IOCTL_MODE_GETPROPBLOB(length)",
        )?;
        check_count("property blob bytes", raw.length)?;
        let capacity = raw.length;
        let mut bytes = vec![0_u8; capacity as usize];
        raw.data = mut_address(&mut bytes);
        ioctl_mut(
            fd,
            DRM_IOCTL_MODE_GETPROPBLOB,
            &mut raw,
            "DRM_IOCTL_MODE_GETPROPBLOB(bytes)",
        )?;
        check_stable("property blob bytes", capacity, raw.length)?;
        bytes.truncate(raw.length as usize);
        Ok(bytes)
    }

    fn select_route<'a>(
        resources: &Resources,
        connectors: &'a [Connector],
        encoders: &[DrmModeGetEncoder],
    ) -> Result<(&'a Connector, &'a DrmModeModeInfo, u32, usize), ProbeError> {
        for connector in connectors {
            if connector.connection != DRM_MODE_CONNECTED
                || connector.connector_type == DRM_MODE_CONNECTOR_WRITEBACK
            {
                continue;
            }
            let Some(mode) = connector
                .modes
                .iter()
                .find(|mode| mode.mode_type & DRM_MODE_TYPE_PREFERRED != 0)
                .or_else(|| connector.modes.first())
            else {
                continue;
            };
            let mut encoder_ids = Vec::new();
            if connector.encoder_id != 0 {
                encoder_ids.push(connector.encoder_id);
            }
            encoder_ids.extend(connector.encoders.iter().copied());
            for encoder_id in encoder_ids {
                let Some(encoder) = encoders
                    .iter()
                    .find(|encoder| encoder.encoder_id == encoder_id)
                else {
                    continue;
                };
                for (index, crtc_id) in resources.crtcs.iter().copied().enumerate() {
                    if encoder.possible_crtcs & (1_u32 << index) != 0 {
                        return Ok((connector, mode, crtc_id, index));
                    }
                }
            }
        }
        Err(ProbeError::NoConnectedRoute)
    }

    fn select_primary_plane<'a>(
        fd: RawFd,
        planes: &'a [Plane],
        crtc_index: usize,
    ) -> Result<&'a Plane, ProbeError> {
        for plane in planes {
            if plane.possible_crtcs & (1_u32 << crtc_index) == 0
                || !plane.formats.contains(&DRM_FORMAT_XRGB8888)
            {
                continue;
            }
            let properties = query_object_properties(fd, plane.id, DRM_MODE_OBJECT_PLANE)?;
            if required_property(&properties, "type")?.value == DRM_PLANE_TYPE_PRIMARY {
                return Ok(plane);
            }
        }
        Err(ProbeError::NoPrimaryXr24Plane)
    }

    fn print_inventory(
        resources: &Resources,
        connectors: &[Connector],
        encoders: &[DrmModeGetEncoder],
        crtcs: &[DrmModeCrtc],
        planes: &[Plane],
    ) {
        println!("# caps=ATOMIC,UNIVERSAL_PLANES,WRITEBACK_CONNECTORS");
        println!(
            "# resources framebuffers={:?} crtcs={:?} connectors={:?} encoders={:?}",
            resources.framebuffers, resources.crtcs, resources.connectors, resources.encoders
        );
        for connector in connectors {
            println!(
                "# connector id={} name={} status={} encoder={} encoders={:?} modes={}",
                connector.id,
                connector_name(connector),
                connection_name(connector.connection),
                connector.encoder_id,
                connector.encoders,
                connector.modes.len()
            );
            for mode in &connector.modes {
                println!(
                    "#   mode {} {}x{}@{} clock={} preferred={}",
                    c_string(&mode.name),
                    mode.hdisplay,
                    mode.vdisplay,
                    mode.vrefresh,
                    mode.clock,
                    mode.mode_type & DRM_MODE_TYPE_PREFERRED != 0
                );
            }
        }
        for encoder in encoders {
            println!(
                "# encoder id={} crtc={} possible_crtcs=0x{:x} possible_clones=0x{:x}",
                encoder.encoder_id,
                encoder.crtc_id,
                encoder.possible_crtcs,
                encoder.possible_clones
            );
        }
        for crtc in crtcs {
            println!(
                "# crtc id={} fb={} mode_valid={} mode={}x{}",
                crtc.crtc_id, crtc.fb_id, crtc.mode_valid, crtc.mode.hdisplay, crtc.mode.vdisplay
            );
        }
        for plane in planes {
            println!(
                "# plane id={} possible_crtcs=0x{:x} formats={}",
                plane.id,
                plane.possible_crtcs,
                format_list(&plane.formats)
            );
        }
    }

    fn connector_name(connector: &Connector) -> String {
        format!(
            "{}-{}",
            connector_type_name(connector.connector_type),
            connector.connector_type_id
        )
    }

    fn connector_type_name(value: u32) -> &'static str {
        match value {
            1 => "VGA",
            10 => "DisplayPort",
            11 => "HDMI-A",
            15 => "Virtual",
            18 => "Writeback",
            _ => "Unknown",
        }
    }

    fn connection_name(value: u32) -> &'static str {
        match value {
            1 => "connected",
            2 => "disconnected",
            _ => "unknown",
        }
    }

    fn format_list(formats: &[u32]) -> String {
        formats
            .iter()
            .map(|value| {
                let bytes = value.to_le_bytes();
                if bytes.iter().all(u8::is_ascii_graphic) {
                    String::from_utf8_lossy(&bytes).into_owned()
                } else {
                    format!("0x{value:08x}")
                }
            })
            .collect::<Vec<_>>()
            .join(",")
    }

    fn canonical_mode_bytes(mode: &DrmModeModeInfo) -> [u8; 68] {
        let mut bytes = [0_u8; 68];
        bytes[0..4].copy_from_slice(&mode.clock.to_le_bytes());
        for (offset, value) in [
            (4, mode.hdisplay),
            (6, mode.hsync_start),
            (8, mode.hsync_end),
            (10, mode.htotal),
            (12, mode.hskew),
            (14, mode.vdisplay),
            (16, mode.vsync_start),
            (18, mode.vsync_end),
            (20, mode.vtotal),
            (22, mode.vscan),
        ] {
            bytes[offset..offset + 2].copy_from_slice(&value.to_le_bytes());
        }
        bytes[24..28].copy_from_slice(&mode.vrefresh.to_le_bytes());
        bytes[28..32].copy_from_slice(&mode.flags.to_le_bytes());
        bytes[32..36].copy_from_slice(&mode.mode_type.to_le_bytes());
        bytes[36..68].copy_from_slice(&mode.name);
        bytes
    }

    fn c_string(raw: &[u8]) -> String {
        let length = raw.iter().position(|byte| *byte == 0).unwrap_or(raw.len());
        String::from_utf8_lossy(&raw[..length]).into_owned()
    }

    fn mut_address<T>(values: &mut [T]) -> u64 {
        if values.is_empty() {
            0
        } else {
            values.as_mut_ptr() as u64
        }
    }

    fn check_count(collection: &'static str, count: u32) -> Result<(), ProbeError> {
        if count > MAX_QUERY_ITEMS {
            Err(ProbeError::CountTooLarge { collection, count })
        } else {
            Ok(())
        }
    }

    fn check_stable(
        collection: &'static str,
        capacity: u32,
        reported: u32,
    ) -> Result<(), ProbeError> {
        if reported > capacity {
            Err(ProbeError::QueryChanged {
                collection,
                capacity,
                reported,
            })
        } else {
            Ok(())
        }
    }

    fn identity(object: &'static str, expected: u32, actual: u32) -> Result<(), ProbeError> {
        if expected == actual {
            Ok(())
        } else {
            Err(ProbeError::IdentityChanged {
                object,
                expected,
                actual,
            })
        }
    }

    fn ioctl_mut<T>(
        fd: RawFd,
        request: u64,
        value: &mut T,
        operation: &'static str,
    ) -> Result<(), ProbeError> {
        // SAFETY: every call passes the exact repr(C) payload for this request,
        // with all nested arrays kept alive by its caller for the call.
        let result = unsafe { libc::ioctl(fd, request as libc::Ioctl, value as *mut T) };
        if result == 0 {
            Ok(())
        } else {
            Err(ProbeError::Ioctl {
                operation,
                errno: last_errno(),
            })
        }
    }

    fn last_errno() -> i32 {
        std::io::Error::last_os_error()
            .raw_os_error()
            .unwrap_or(libc::EIO)
    }

    #[derive(Debug)]
    pub enum ProbeError {
        Open {
            path: String,
            errno: i32,
        },
        Ioctl {
            operation: &'static str,
            errno: i32,
        },
        CountTooLarge {
            collection: &'static str,
            count: u32,
        },
        QueryChanged {
            collection: &'static str,
            capacity: u32,
            reported: u32,
        },
        IdentityChanged {
            object: &'static str,
            expected: u32,
            actual: u32,
        },
        MissingProperty {
            name: &'static str,
        },
        DuplicateProperty {
            name: &'static str,
        },
        MissingPropertyBlob,
        NoConnectedRoute,
        NoPrimaryXr24Plane,
        ArithmeticOverflow,
    }

    impl fmt::Display for ProbeError {
        fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
            match self {
                Self::Open { path, errno } => write!(f, "open({path}) failed with errno {errno}"),
                Self::Ioctl { operation, errno } => {
                    write!(f, "{operation} failed with errno {errno}")
                }
                Self::CountTooLarge { collection, count } => write!(
                    f,
                    "DRM {collection} count {count} exceeds {MAX_QUERY_ITEMS}"
                ),
                Self::QueryChanged {
                    collection,
                    capacity,
                    reported,
                } => write!(
                    f,
                    "DRM {collection} changed from capacity {capacity} to {reported}"
                ),
                Self::IdentityChanged {
                    object,
                    expected,
                    actual,
                } => write!(
                    f,
                    "DRM {object} changed identity from {expected} to {actual}"
                ),
                Self::MissingProperty { name } => {
                    write!(f, "required DRM property {name} is absent")
                }
                Self::DuplicateProperty { name } => {
                    write!(f, "required DRM property {name} is duplicated")
                }
                Self::MissingPropertyBlob => {
                    write!(f, "WRITEBACK_PIXEL_FORMATS has no property blob")
                }
                Self::NoConnectedRoute => write!(
                    f,
                    "no connected connector/preferred-mode/compatible-CRTC route found"
                ),
                Self::NoPrimaryXr24Plane => {
                    write!(f, "no compatible Primary plane supports XR24 linear")
                }
                Self::ArithmeticOverflow => {
                    write!(f, "selected mode buffer-size arithmetic overflowed")
                }
            }
        }
    }

    impl Error for ProbeError {}
}

fn main() {
    let args = std::env::args().skip(1).collect::<Vec<_>>();
    if args.len() != 1 || args[0] == "--help" || args[0] == "-h" {
        eprintln!("Usage: drm-probe <caller-named-/dev/dri/cardN>");
        std::process::exit(if args.len() == 1 { 0 } else { 2 });
    }

    #[cfg(target_os = "linux")]
    if let Err(error) = platform::run(&args[0]) {
        eprintln!("drm-probe: {error}");
        std::process::exit(1);
    }

    #[cfg(not(target_os = "linux"))]
    {
        eprintln!("drm-probe: Linux DRM ioctls are unavailable on this target");
        std::process::exit(1);
    }
}
