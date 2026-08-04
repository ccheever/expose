//! Data-only loading of an exact DRM profile emitted by `drm-probe`.
//!
//! This module deliberately performs no node opening or object discovery. The
//! caller names both the DRM node and this profile document; the raw owner
//! re-attests every value against the live fd before it can submit a commit.

use std::collections::BTreeMap;
use std::error::Error;
use std::fmt;

use expose_backend_drm_linux::{
    CanonicalMode, CompletionPolicy, PinnedProfile, ProfileError, PropertyPins, RoutePins,
    DRM_MODE_MODEINFO_LEN,
};

const PROFILE_FORMAT: &str = "expose-drm-profile-v1";
const WRITEBACK_FIELDS: [&str; 5] = [
    "writeback_connector_id",
    "writeback_crtc_id",
    "writeback_fb_id",
    "writeback_out_fence_ptr",
    "writeback_pixel_formats",
];

/// Exact writeback-connector property pins used only by the Linux pixel-proof
/// owner. These pins do not expand the product scene or DRM-session contract.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct WritebackPins {
    connector_id: u32,
    crtc_id: u32,
    framebuffer_id: u32,
    out_fence_ptr: u32,
    pixel_formats: u32,
}

impl WritebackPins {
    pub fn new(
        connector_id: u32,
        crtc_id: u32,
        framebuffer_id: u32,
        out_fence_ptr: u32,
        pixel_formats: u32,
    ) -> Result<Self, ProfileDocumentError> {
        let values = [
            ("writeback_connector_id", connector_id),
            ("writeback_crtc_id", crtc_id),
            ("writeback_fb_id", framebuffer_id),
            ("writeback_out_fence_ptr", out_fence_ptr),
            ("writeback_pixel_formats", pixel_formats),
        ];
        for (field, value) in values {
            if value == 0 {
                return Err(ProfileDocumentError::ZeroValue { field });
            }
        }
        for left in 0..values.len() {
            for right in left + 1..values.len() {
                if values[left].1 == values[right].1 {
                    return Err(ProfileDocumentError::DuplicateWritebackValue {
                        left: values[left].0,
                        right: values[right].0,
                        value: values[left].1,
                    });
                }
            }
        }
        Ok(Self {
            connector_id,
            crtc_id,
            framebuffer_id,
            out_fence_ptr,
            pixel_formats,
        })
    }

    pub const fn connector_id(self) -> u32 {
        self.connector_id
    }

    pub const fn crtc_id(self) -> u32 {
        self.crtc_id
    }

    pub const fn framebuffer_id(self) -> u32 {
        self.framebuffer_id
    }

    pub const fn out_fence_ptr(self) -> u32 {
        self.out_fence_ptr
    }

    pub const fn pixel_formats(self) -> u32 {
        self.pixel_formats
    }
}

/// Parsed immutable KMS route plus optional writeback proof pins.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct LinuxDrmProfile {
    pinned: PinnedProfile,
    writeback: Option<WritebackPins>,
}

impl LinuxDrmProfile {
    pub fn parse(document: &str) -> Result<Self, ProfileDocumentError> {
        let mut fields = BTreeMap::new();
        for (index, raw_line) in document.lines().enumerate() {
            let line_number = index + 1;
            let line = raw_line.trim();
            if line.is_empty() || line.starts_with('#') {
                continue;
            }
            let (key, value) = line
                .split_once('=')
                .ok_or(ProfileDocumentError::MalformedLine { line: line_number })?;
            let key = key.trim();
            let value = value.trim();
            if key.is_empty() || value.is_empty() {
                return Err(ProfileDocumentError::MalformedLine { line: line_number });
            }
            if fields.insert(key.to_owned(), value.to_owned()).is_some() {
                return Err(ProfileDocumentError::DuplicateField {
                    field: key.to_owned(),
                });
            }
        }

        let format = required_text(&fields, "format")?;
        if format != PROFILE_FORMAT {
            return Err(ProfileDocumentError::UnsupportedFormat {
                actual: format.to_owned(),
            });
        }
        let route = RoutePins::new(
            required_u32(&fields, "connector_id")?,
            required_u32(&fields, "crtc_id")?,
            required_u32(&fields, "plane_id")?,
            required_u32(&fields, "width")?,
            required_u32(&fields, "height")?,
        )?;
        let mode = CanonicalMode::from_bytes(parse_mode_hex(required_text(&fields, "mode_hex")?)?)?;
        let properties = PropertyPins::new(
            required_u32(&fields, "connector_crtc_id")?,
            [
                required_u32(&fields, "crtc_mode_id")?,
                required_u32(&fields, "crtc_active")?,
                required_u32(&fields, "crtc_out_fence_ptr")?,
            ],
            [
                required_u32(&fields, "plane_fb_id")?,
                required_u32(&fields, "plane_crtc_id")?,
                required_u32(&fields, "plane_src_x")?,
                required_u32(&fields, "plane_src_y")?,
                required_u32(&fields, "plane_src_w")?,
                required_u32(&fields, "plane_src_h")?,
                required_u32(&fields, "plane_crtc_x")?,
                required_u32(&fields, "plane_crtc_y")?,
                required_u32(&fields, "plane_crtc_w")?,
                required_u32(&fields, "plane_crtc_h")?,
            ],
        )?;
        let completion =
            CompletionPolicy::out_fence(required_u32(&fields, "completion_timeout_millis")?)?;
        let pinned = PinnedProfile::new(
            route,
            mode,
            properties,
            required_u64(&fields, "buffer_size_ceiling")?,
            completion,
        )?;

        let writeback_field_count = WRITEBACK_FIELDS
            .iter()
            .filter(|field| fields.contains_key(**field))
            .count();
        if writeback_field_count != 0 && writeback_field_count != WRITEBACK_FIELDS.len() {
            let field = *WRITEBACK_FIELDS
                .iter()
                .find(|field| !fields.contains_key(**field))
                .expect("a partial writeback group has a missing field");
            return Err(ProfileDocumentError::MissingField { field });
        }
        let writeback_fields_present = writeback_field_count == WRITEBACK_FIELDS.len();
        if let Some(value) = fields.get("writeback_present") {
            let declared = parse_bool(value, "writeback_present")?;
            if declared != writeback_fields_present {
                return Err(ProfileDocumentError::WritebackPresenceMismatch {
                    declared,
                    fields_present: writeback_fields_present,
                });
            }
        }

        let writeback = match writeback_fields_present {
            true => Some(WritebackPins::new(
                required_u32(&fields, "writeback_connector_id")?,
                required_u32(&fields, "writeback_crtc_id")?,
                required_u32(&fields, "writeback_fb_id")?,
                required_u32(&fields, "writeback_out_fence_ptr")?,
                required_u32(&fields, "writeback_pixel_formats")?,
            )?),
            false => None,
        };
        Ok(Self { pinned, writeback })
    }

    pub const fn pinned(&self) -> &PinnedProfile {
        &self.pinned
    }

    pub const fn writeback(&self) -> Option<WritebackPins> {
        self.writeback
    }
}

fn required_text<'a>(
    fields: &'a BTreeMap<String, String>,
    field: &'static str,
) -> Result<&'a str, ProfileDocumentError> {
    fields
        .get(field)
        .map(String::as_str)
        .ok_or(ProfileDocumentError::MissingField { field })
}

fn required_u32(
    fields: &BTreeMap<String, String>,
    field: &'static str,
) -> Result<u32, ProfileDocumentError> {
    required_text(fields, field)?
        .parse()
        .map_err(|_| ProfileDocumentError::InvalidInteger { field })
}

fn required_u64(
    fields: &BTreeMap<String, String>,
    field: &'static str,
) -> Result<u64, ProfileDocumentError> {
    required_text(fields, field)?
        .parse()
        .map_err(|_| ProfileDocumentError::InvalidInteger { field })
}

fn parse_bool(value: &str, field: &'static str) -> Result<bool, ProfileDocumentError> {
    match value {
        "true" => Ok(true),
        "false" => Ok(false),
        _ => Err(ProfileDocumentError::InvalidBoolean { field }),
    }
}

fn parse_mode_hex(value: &str) -> Result<[u8; DRM_MODE_MODEINFO_LEN], ProfileDocumentError> {
    if value.len() != DRM_MODE_MODEINFO_LEN * 2 {
        return Err(ProfileDocumentError::ModeHexLength {
            actual: value.len(),
            expected: DRM_MODE_MODEINFO_LEN * 2,
        });
    }
    let mut bytes = [0_u8; DRM_MODE_MODEINFO_LEN];
    for (index, byte) in bytes.iter_mut().enumerate() {
        let start = index * 2;
        *byte = u8::from_str_radix(&value[start..start + 2], 16)
            .map_err(|_| ProfileDocumentError::InvalidModeHex { byte_index: index })?;
    }
    Ok(bytes)
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub enum ProfileDocumentError {
    MalformedLine {
        line: usize,
    },
    DuplicateField {
        field: String,
    },
    MissingField {
        field: &'static str,
    },
    UnsupportedFormat {
        actual: String,
    },
    InvalidInteger {
        field: &'static str,
    },
    InvalidBoolean {
        field: &'static str,
    },
    ModeHexLength {
        actual: usize,
        expected: usize,
    },
    InvalidModeHex {
        byte_index: usize,
    },
    ZeroValue {
        field: &'static str,
    },
    DuplicateWritebackValue {
        left: &'static str,
        right: &'static str,
        value: u32,
    },
    WritebackPresenceMismatch {
        declared: bool,
        fields_present: bool,
    },
    Profile(ProfileError),
}

impl fmt::Display for ProfileDocumentError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::MalformedLine { line } => write!(f, "malformed DRM profile line {line}"),
            Self::DuplicateField { field } => write!(f, "duplicate DRM profile field {field}"),
            Self::MissingField { field } => write!(f, "missing DRM profile field {field}"),
            Self::UnsupportedFormat { actual } => {
                write!(f, "unsupported DRM profile format {actual}")
            }
            Self::InvalidInteger { field } => {
                write!(f, "DRM profile field {field} is not an unsigned integer")
            }
            Self::InvalidBoolean { field } => {
                write!(f, "DRM profile field {field} is not true or false")
            }
            Self::ModeHexLength { actual, expected } => write!(
                f,
                "DRM mode hex has {actual} characters; expected {expected}"
            ),
            Self::InvalidModeHex { byte_index } => {
                write!(f, "DRM mode hex byte {byte_index} is invalid")
            }
            Self::ZeroValue { field } => write!(f, "DRM profile field {field} must be nonzero"),
            Self::DuplicateWritebackValue { left, right, value } => write!(
                f,
                "DRM writeback fields {left} and {right} both contain property/object ID {value}"
            ),
            Self::WritebackPresenceMismatch {
                declared,
                fields_present,
            } => write!(
                f,
                "DRM profile declares writeback_present={declared} but writeback fields present={fields_present}"
            ),
            Self::Profile(error) => write!(f, "invalid pinned DRM profile: {error}"),
        }
    }
}

impl Error for ProfileDocumentError {
    fn source(&self) -> Option<&(dyn Error + 'static)> {
        match self {
            Self::Profile(error) => Some(error),
            _ => None,
        }
    }
}

impl From<ProfileError> for ProfileDocumentError {
    fn from(error: ProfileError) -> Self {
        Self::Profile(error)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn mode_hex() -> String {
        let mut bytes = [0_u8; DRM_MODE_MODEINFO_LEN];
        bytes[0..4].copy_from_slice(&65_000_u32.to_le_bytes());
        for (offset, value) in [
            (4, 1024_u16),
            (6, 1048),
            (8, 1184),
            (10, 1344),
            (14, 768),
            (16, 771),
            (18, 777),
            (20, 806),
        ] {
            bytes[offset..offset + 2].copy_from_slice(&value.to_le_bytes());
        }
        bytes[24..28].copy_from_slice(&60_u32.to_le_bytes());
        bytes[36..45].copy_from_slice(b"1024x768\0");
        bytes.iter().map(|byte| format!("{byte:02x}")).collect()
    }

    #[test]
    fn parses_probe_profile_without_opening_a_node() {
        let document = format!(
            "format=expose-drm-profile-v1\nconnector_id=38\ncrtc_id=37\nplane_id=31\n\
             width=1024\nheight=768\nmode_hex={}\nconnector_crtc_id=1\ncrtc_mode_id=2\n\
             crtc_active=3\ncrtc_out_fence_ptr=4\nplane_fb_id=5\nplane_crtc_id=6\n\
             plane_src_x=7\nplane_src_y=8\nplane_src_w=9\nplane_src_h=10\nplane_crtc_x=11\n\
             plane_crtc_y=12\nplane_crtc_w=13\nplane_crtc_h=14\nbuffer_size_ceiling=6291456\n\
             completion_timeout_millis=5000\nwriteback_connector_id=39\nwriteback_crtc_id=15\n\
             writeback_fb_id=16\nwriteback_out_fence_ptr=17\nwriteback_pixel_formats=18\n",
            mode_hex()
        );
        let profile = LinuxDrmProfile::parse(&document).unwrap();
        assert_eq!(profile.pinned().route().connector_id(), 38);
        assert_eq!(profile.pinned().route().width(), 1024);
        assert_eq!(profile.writeback().unwrap().connector_id(), 39);

        let marked = format!("writeback_present=true\n{document}");
        assert_eq!(
            LinuxDrmProfile::parse(&marked)
                .unwrap()
                .writeback()
                .unwrap()
                .connector_id(),
            39
        );

        let no_writeback = document
            .lines()
            .filter(|line| {
                !WRITEBACK_FIELDS
                    .iter()
                    .any(|field| line.starts_with(&format!("{field}=")))
            })
            .collect::<Vec<_>>()
            .join("\n");
        let marked_absent = format!("writeback_present=false\n{no_writeback}\n");
        assert!(LinuxDrmProfile::parse(&marked_absent)
            .unwrap()
            .writeback()
            .is_none());

        let mismatch = format!("writeback_present=true\n{no_writeback}\n");
        assert!(matches!(
            LinuxDrmProfile::parse(&mismatch),
            Err(ProfileDocumentError::WritebackPresenceMismatch {
                declared: true,
                fields_present: false,
            })
        ));

        let partial =
            format!("writeback_present=true\n{no_writeback}\nwriteback_connector_id=39\n");
        assert!(matches!(
            LinuxDrmProfile::parse(&partial),
            Err(ProfileDocumentError::MissingField {
                field: "writeback_crtc_id"
            })
        ));
    }
}
