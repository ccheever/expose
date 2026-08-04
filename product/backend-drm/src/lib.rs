//! Host-testable preparation and presentation of product frames for DRM.
//!
//! This crate deliberately contains no device discovery, file opening, ioctl,
//! or platform fallback. A caller supplies already-pinned DRM object IDs and a
//! transport implementation; tests can therefore prove the pixel and
//! transaction boundary without contacting graphics hardware. A concrete
//! transport and device evidence must separately prove buffer admission and
//! kernel atomic-commit behavior.

use std::error::Error;
use std::fmt;

pub use expose_scene::backend::Frame;

/// DRM fourcc `XR24`, also named `DRM_FORMAT_XRGB8888`.
///
/// Without the DRM big-endian modifier, this slice writes one pixel as the
/// little-endian value `0xffRRGGBB`, so its exact scanout byte order is
/// `[B, G, R, 0xff]`.
pub const DRM_FORMAT_XRGB8888: u32 = u32::from_le_bytes(*b"XR24");

const BYTES_PER_PIXEL: usize = 4;

/// Maximum admitted frame area: 16 Mi pixels / 64 MiB of RGBA8 or XR24.
///
/// This matches the current Exact-adapter viewport ceiling and bounds both the
/// source frame and this crate's converted staging allocation.
pub const MAX_FRAME_PIXELS: u64 = 16 * 1024 * 1024;
pub const MAX_FRAME_BYTES: usize = (MAX_FRAME_PIXELS as usize) * BYTES_PER_PIXEL;

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
struct ScanoutLayout {
    source_stride: u32,
    bytes: usize,
}

impl ScanoutLayout {
    fn checked(width: u32, height: u32) -> Result<Self, ConfigError> {
        let source_stride = u64::from(width)
            .checked_mul(BYTES_PER_PIXEL as u64)
            .ok_or(ConfigError::BufferSizeOverflow)?;
        let source_stride =
            u32::try_from(source_stride).map_err(|_| ConfigError::BufferSizeOverflow)?;
        let pixels = u64::from(width)
            .checked_mul(u64::from(height))
            .ok_or(ConfigError::BufferSizeOverflow)?;
        if pixels > MAX_FRAME_PIXELS {
            return Err(ConfigError::FrameTooLarge {
                pixels,
                max_pixels: MAX_FRAME_PIXELS,
            });
        }
        let bytes = pixels
            .checked_mul(BYTES_PER_PIXEL as u64)
            .and_then(|bytes| usize::try_from(bytes).ok())
            .ok_or(ConfigError::BufferSizeOverflow)?;
        Ok(Self {
            source_stride,
            bytes,
        })
    }
}

/// Immutable DRM routing pins and expected frame dimensions.
///
/// IDs are intentionally opaque nonzero values. This layer does not discover
/// or substitute connectors, CRTCs, planes, or modes. The concrete transport
/// remains responsible for an admitted full mode/property configuration.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct DrmConfig {
    connector_id: u32,
    crtc_id: u32,
    plane_id: u32,
    mode_width: u32,
    mode_height: u32,
    layout: ScanoutLayout,
}

impl DrmConfig {
    pub fn new(
        connector_id: u32,
        crtc_id: u32,
        plane_id: u32,
        mode_width: u32,
        mode_height: u32,
    ) -> Result<Self, ConfigError> {
        if connector_id == 0 {
            return Err(ConfigError::ZeroConnectorId);
        }
        if crtc_id == 0 {
            return Err(ConfigError::ZeroCrtcId);
        }
        if plane_id == 0 {
            return Err(ConfigError::ZeroPlaneId);
        }
        if mode_width == 0 || mode_height == 0 {
            return Err(ConfigError::ZeroModeDimensions {
                width: mode_width,
                height: mode_height,
            });
        }

        let layout = ScanoutLayout::checked(mode_width, mode_height)?;
        Ok(Self {
            connector_id,
            crtc_id,
            plane_id,
            mode_width,
            mode_height,
            layout,
        })
    }

    pub const fn connector_id(&self) -> u32 {
        self.connector_id
    }

    pub const fn crtc_id(&self) -> u32 {
        self.crtc_id
    }

    pub const fn plane_id(&self) -> u32 {
        self.plane_id
    }

    pub const fn mode_width(&self) -> u32 {
        self.mode_width
    }

    pub const fn mode_height(&self) -> u32 {
        self.mode_height
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum ConfigError {
    ZeroConnectorId,
    ZeroCrtcId,
    ZeroPlaneId,
    ZeroModeDimensions { width: u32, height: u32 },
    BufferSizeOverflow,
    FrameTooLarge { pixels: u64, max_pixels: u64 },
}

impl fmt::Display for ConfigError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::ZeroConnectorId => write!(f, "DRM connector ID must be nonzero"),
            Self::ZeroCrtcId => write!(f, "DRM CRTC ID must be nonzero"),
            Self::ZeroPlaneId => write!(f, "DRM plane ID must be nonzero"),
            Self::ZeroModeDimensions { width, height } => {
                write!(
                    f,
                    "DRM mode dimensions must be nonzero, got {width}x{height}"
                )
            }
            Self::BufferSizeOverflow => {
                write!(
                    f,
                    "DRM XRGB8888 source-stride or buffer-size arithmetic overflow"
                )
            }
            Self::FrameTooLarge { pixels, max_pixels } => {
                write!(
                    f,
                    "DRM frame has {pixels} pixels, exceeding the {max_pixels}-pixel limit"
                )
            }
        }
    }
}

impl Error for ConfigError {}

/// Exact tightly packed staging bytes for `DRM_FORMAT_XRGB8888` / `XR24`.
///
/// `source_stride` is not a DRM framebuffer pitch. A concrete transport must
/// use the pitch and size returned by its admitted buffer allocation.
#[derive(Debug, PartialEq, Eq)]
pub struct PreparedXrgb8888 {
    width: u32,
    height: u32,
    source_stride: u32,
    pixels: Vec<u8>,
}

impl PreparedXrgb8888 {
    pub const fn width(&self) -> u32 {
        self.width
    }

    pub const fn height(&self) -> u32 {
        self.height
    }

    pub const fn source_stride(&self) -> u32 {
        self.source_stride
    }

    pub const fn format(&self) -> u32 {
        DRM_FORMAT_XRGB8888
    }

    pub fn pixels(&self) -> &[u8] {
        &self.pixels
    }
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub enum PrepareError {
    Dimensions {
        expected_width: u32,
        expected_height: u32,
        actual_width: u32,
        actual_height: u32,
    },
    Length {
        expected: usize,
        actual: usize,
    },
    Allocation {
        bytes: usize,
    },
}

impl fmt::Display for PrepareError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::Dimensions {
                expected_width,
                expected_height,
                actual_width,
                actual_height,
            } => write!(
                f,
                "DRM frame dimensions mismatch: mode is {expected_width}x{expected_height}, \
                 frame is {actual_width}x{actual_height}"
            ),
            Self::Length { expected, actual } => write!(
                f,
                "DRM RGBA8 frame length mismatch: expected {expected} bytes, got {actual}"
            ),
            Self::Allocation { bytes } => {
                write!(f, "unable to allocate {bytes}-byte XR24 staging buffer")
            }
        }
    }
}

impl Error for PrepareError {}

/// Convert one exact-size product RGBA8 frame into linear DRM XR24 bytes.
///
/// The product frame is already composited. Conversion deliberately ignores
/// source alpha rather than blending or premultiplying it: every input
/// `[R, G, B, A]` pixel becomes the little-endian XRGB8888 bytes
/// `[B, G, R, 0xff]`, matching Expose's existing DRM proof-tool convention.
///
/// @ref LLP 0138#portability-contract — DRM adapts the shared product frame;
/// it does not define a parallel scene or pixel-production interface.
pub fn prepare_xrgb8888(
    config: &DrmConfig,
    frame: &Frame,
) -> Result<PreparedXrgb8888, PrepareError> {
    if frame.width != config.mode_width || frame.height != config.mode_height {
        return Err(PrepareError::Dimensions {
            expected_width: config.mode_width,
            expected_height: config.mode_height,
            actual_width: frame.width,
            actual_height: frame.height,
        });
    }
    if frame.pixels.len() != config.layout.bytes {
        return Err(PrepareError::Length {
            expected: config.layout.bytes,
            actual: frame.pixels.len(),
        });
    }

    let mut pixels = Vec::new();
    pixels
        .try_reserve_exact(config.layout.bytes)
        .map_err(|_| PrepareError::Allocation {
            bytes: config.layout.bytes,
        })?;
    pixels.resize(config.layout.bytes, 0);

    for (rgba, xrgb) in frame
        .pixels
        .chunks_exact(BYTES_PER_PIXEL)
        .zip(pixels.chunks_exact_mut(BYTES_PER_PIXEL))
    {
        xrgb[0] = rgba[2];
        xrgb[1] = rgba[1];
        xrgb[2] = rgba[0];
        xrgb[3] = 0xff;
    }

    Ok(PreparedXrgb8888 {
        width: config.mode_width,
        height: config.mode_height,
        source_stride: config.layout.source_stride,
        pixels,
    })
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum BufferCopyError {
    DestinationStrideTooSmall {
        source_stride: u32,
        destination_stride: u32,
    },
    DestinationSizeOverflow,
    DestinationTooSmall {
        required: usize,
        actual: usize,
    },
}

impl fmt::Display for BufferCopyError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::DestinationStrideTooSmall {
                source_stride,
                destination_stride,
            } => write!(
                f,
                "DRM destination stride {destination_stride} is smaller than source stride \
                 {source_stride}"
            ),
            Self::DestinationSizeOverflow => {
                write!(f, "DRM destination stride/height arithmetic overflow")
            }
            Self::DestinationTooSmall { required, actual } => write!(
                f,
                "DRM destination buffer is too small: need {required} bytes, got {actual}"
            ),
        }
    }
}

impl Error for BufferCopyError {}

/// Copy tightly packed XR24 staging bytes into a kernel-sized linear buffer.
///
/// `destination_stride` and `destination.len()` must come from the admitted
/// DRM allocation. The whole destination is zeroed first, including row
/// padding and any allocation tail, then visible bytes are copied row by row.
pub fn copy_xrgb8888_to_drm_buffer(
    source: &PreparedXrgb8888,
    destination_stride: u32,
    destination: &mut [u8],
) -> Result<(), BufferCopyError> {
    if destination_stride < source.source_stride {
        return Err(BufferCopyError::DestinationStrideTooSmall {
            source_stride: source.source_stride,
            destination_stride,
        });
    }
    let required = u64::from(destination_stride)
        .checked_mul(u64::from(source.height))
        .and_then(|bytes| usize::try_from(bytes).ok())
        .ok_or(BufferCopyError::DestinationSizeOverflow)?;
    if destination.len() < required {
        return Err(BufferCopyError::DestinationTooSmall {
            required,
            actual: destination.len(),
        });
    }

    destination.fill(0);
    let source_stride = source.source_stride as usize;
    let destination_stride = destination_stride as usize;
    for row in 0..source.height as usize {
        let source_start = row * source_stride;
        let destination_start = row * destination_stride;
        destination[destination_start..destination_start + source_stride]
            .copy_from_slice(&source.pixels[source_start..source_start + source_stride]);
    }
    Ok(())
}

/// Host-side request for one atomic presentation operation.
///
/// This is not a kernel UAPI structure and does not claim to contain a mode
/// blob, property IDs, framebuffer ID, or kernel-returned buffer layout. The
/// concrete transport binds those separately reviewed details and copies the
/// tightly packed source into its admitted buffer.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct AtomicPresentRequest<'a> {
    pub connector_id: u32,
    pub crtc_id: u32,
    pub plane_id: u32,
    pub mode_width: u32,
    pub mode_height: u32,
    pub source: &'a PreparedXrgb8888,
}

/// Injected boundary between the host-tested frame seam and concrete DRM.
///
/// A presenter acquires master once for the transport's persistent primary-node
/// session. Each successful `commit_atomic` call must stage the supplied source
/// in an admitted DRM buffer and issue exactly one kernel atomic commit.
/// Implementations may fail before that commit, but must not retry, discover a
/// substitute route, use a legacy modeset, or issue a fallback/partial commit.
/// The borrowed request must be consumed synchronously and not retained.
/// Host tests prove call ordering and request bytes only; concrete transport
/// tests and attended evidence must prove actual ioctl behavior.
pub trait DrmTransport {
    type Error;

    fn acquire_master(&mut self) -> Result<(), Self::Error>;

    fn commit_atomic(&mut self, request: AtomicPresentRequest<'_>) -> Result<(), Self::Error>;
}

#[derive(Debug, PartialEq, Eq)]
pub enum PresentError<E> {
    Prepare(PrepareError),
    AcquireMaster(E),
    AtomicCommit(E),
    Poisoned,
}

impl<E: fmt::Display> fmt::Display for PresentError<E> {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::Prepare(error) => write!(f, "DRM prepare stage failed: {error}"),
            Self::AcquireMaster(error) => {
                write!(f, "DRM master-acquisition stage failed: {error}")
            }
            Self::AtomicCommit(error) => write!(f, "DRM atomic-commit stage failed: {error}"),
            Self::Poisoned => write!(f, "DRM presenter is poisoned after a transport failure"),
        }
    }
}

impl<E: Error + 'static> Error for PresentError<E> {
    fn source(&self) -> Option<&(dyn Error + 'static)> {
        match self {
            Self::Prepare(error) => Some(error),
            Self::AcquireMaster(error) | Self::AtomicCommit(error) => Some(error),
            Self::Poisoned => None,
        }
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
enum PresenterState {
    Unacquired,
    Acquired,
    Poisoned,
}

/// A fail-closed DRM presenter with immutable route and dimension pins.
///
/// @ref LLP 0151#credited-pixel-boundary — the eventual credited native path
/// presents Exact/Expose pixels through Linux DRM/KMS without Android
/// userspace in the production or compositing path.
pub struct DrmPresenter<T> {
    config: DrmConfig,
    transport: T,
    state: PresenterState,
}

impl<T: DrmTransport> DrmPresenter<T> {
    pub const fn new(config: DrmConfig, transport: T) -> Self {
        Self {
            config,
            transport,
            state: PresenterState::Unacquired,
        }
    }

    pub const fn config(&self) -> &DrmConfig {
        &self.config
    }

    pub const fn transport(&self) -> &T {
        &self.transport
    }

    pub fn transport_mut(&mut self) -> &mut T {
        &mut self.transport
    }

    pub fn into_transport(self) -> T {
        self.transport
    }

    /// Prepare and submit one frame through the host-side atomic boundary.
    ///
    /// Validation and staging allocation complete before the first master
    /// acquisition. Master is acquired once for this presenter's transport
    /// lifetime, then one trait call is made per frame. A transport failure
    /// poisons the presenter: later calls fail without reacquisition, retry,
    /// fallback, or further commit attempts.
    pub fn present(&mut self, frame: &Frame) -> Result<(), PresentError<T::Error>> {
        if self.state == PresenterState::Poisoned {
            return Err(PresentError::Poisoned);
        }
        let scanout = prepare_xrgb8888(&self.config, frame).map_err(PresentError::Prepare)?;
        if self.state == PresenterState::Unacquired {
            self.state = PresenterState::Poisoned;
            self.transport
                .acquire_master()
                .map_err(PresentError::AcquireMaster)?;
            self.state = PresenterState::Acquired;
        }

        self.state = PresenterState::Poisoned;
        self.transport
            .commit_atomic(AtomicPresentRequest {
                connector_id: self.config.connector_id,
                crtc_id: self.config.crtc_id,
                plane_id: self.config.plane_id,
                mode_width: self.config.mode_width,
                mode_height: self.config.mode_height,
                source: &scanout,
            })
            .map_err(PresentError::AtomicCommit)?;
        self.state = PresenterState::Acquired;
        Ok(())
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[derive(Clone, Copy, Debug, PartialEq, Eq)]
    enum MockError {
        Master,
        Commit,
    }

    impl fmt::Display for MockError {
        fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
            write!(f, "{self:?}")
        }
    }

    impl Error for MockError {}

    #[derive(Clone, Debug, PartialEq, Eq)]
    struct CapturedCommit {
        connector_id: u32,
        crtc_id: u32,
        plane_id: u32,
        mode_width: u32,
        mode_height: u32,
        source_stride: u32,
        format: u32,
        pixels: Vec<u8>,
    }

    #[derive(Default)]
    struct MockTransport {
        calls: Vec<&'static str>,
        commits: Vec<CapturedCommit>,
        fail_master: bool,
        fail_commit: bool,
    }

    impl DrmTransport for MockTransport {
        type Error = MockError;

        fn acquire_master(&mut self) -> Result<(), Self::Error> {
            self.calls.push("acquire_master");
            if self.fail_master {
                Err(MockError::Master)
            } else {
                Ok(())
            }
        }

        fn commit_atomic(&mut self, request: AtomicPresentRequest<'_>) -> Result<(), Self::Error> {
            self.calls.push("commit_atomic");
            self.commits.push(CapturedCommit {
                connector_id: request.connector_id,
                crtc_id: request.crtc_id,
                plane_id: request.plane_id,
                mode_width: request.mode_width,
                mode_height: request.mode_height,
                source_stride: request.source.source_stride(),
                format: request.source.format(),
                pixels: request.source.pixels().to_vec(),
            });
            if self.fail_commit {
                Err(MockError::Commit)
            } else {
                Ok(())
            }
        }
    }

    fn config(width: u32, height: u32) -> DrmConfig {
        DrmConfig::new(11, 22, 33, width, height).unwrap()
    }

    fn frame(width: u32, height: u32, pixels: Vec<u8>) -> Frame {
        Frame {
            width,
            height,
            pixels,
        }
    }

    #[test]
    fn prepares_exact_xrgb8888_xr24_byte_layout() {
        let prepared = prepare_xrgb8888(
            &config(2, 1),
            &frame(2, 1, vec![1, 2, 3, 4, 10, 20, 30, 40]),
        )
        .unwrap();

        assert_eq!(DRM_FORMAT_XRGB8888, 0x3432_5258);
        assert_eq!(prepared.width(), 2);
        assert_eq!(prepared.height(), 1);
        assert_eq!(prepared.source_stride(), 8);
        assert_eq!(prepared.format(), DRM_FORMAT_XRGB8888);
        assert_eq!(prepared.pixels(), &[3, 2, 1, 0xff, 30, 20, 10, 0xff]);
    }

    #[test]
    fn alpha_is_explicitly_ignored() {
        let transparent = prepare_xrgb8888(&config(1, 1), &frame(1, 1, vec![7, 8, 9, 0])).unwrap();
        let opaque = prepare_xrgb8888(&config(1, 1), &frame(1, 1, vec![7, 8, 9, 255])).unwrap();

        assert_eq!(transparent.pixels(), &[9, 8, 7, 0xff]);
        assert_eq!(transparent, opaque);
    }

    #[test]
    fn rejects_zero_object_ids() {
        assert_eq!(
            DrmConfig::new(0, 2, 3, 1, 1),
            Err(ConfigError::ZeroConnectorId)
        );
        assert_eq!(DrmConfig::new(1, 0, 3, 1, 1), Err(ConfigError::ZeroCrtcId));
        assert_eq!(DrmConfig::new(1, 2, 0, 1, 1), Err(ConfigError::ZeroPlaneId));
    }

    #[test]
    fn rejects_zero_mode_dimensions_and_size_overflow() {
        assert_eq!(
            DrmConfig::new(1, 2, 3, 0, 1),
            Err(ConfigError::ZeroModeDimensions {
                width: 0,
                height: 1
            })
        );
        assert_eq!(
            DrmConfig::new(1, 2, 3, 1, 0),
            Err(ConfigError::ZeroModeDimensions {
                width: 1,
                height: 0
            })
        );
        assert_eq!(
            DrmConfig::new(1, 2, 3, u32::MAX, u32::MAX),
            Err(ConfigError::BufferSizeOverflow)
        );
    }

    #[test]
    fn enforces_exact_frame_allocation_ceiling() {
        let max_width = u32::try_from(MAX_FRAME_PIXELS).unwrap();
        assert!(DrmConfig::new(1, 2, 3, max_width, 1).is_ok());
        assert_eq!(MAX_FRAME_BYTES, 64 * 1024 * 1024);
        assert_eq!(
            DrmConfig::new(1, 2, 3, max_width + 1, 1),
            Err(ConfigError::FrameTooLarge {
                pixels: MAX_FRAME_PIXELS + 1,
                max_pixels: MAX_FRAME_PIXELS,
            })
        );
    }

    #[test]
    fn copies_rows_into_kernel_returned_padded_stride_and_zeros_padding() {
        let prepared = prepare_xrgb8888(
            &config(2, 2),
            &frame(
                2,
                2,
                vec![1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16],
            ),
        )
        .unwrap();
        let mut destination = vec![0xaa; 28];

        copy_xrgb8888_to_drm_buffer(&prepared, 12, &mut destination).unwrap();

        assert_eq!(
            destination,
            [
                3, 2, 1, 0xff, 7, 6, 5, 0xff, 0, 0, 0, 0, 11, 10, 9, 0xff, 15, 14, 13, 0xff, 0, 0,
                0, 0, 0, 0, 0, 0,
            ]
        );
        assert_eq!(
            copy_xrgb8888_to_drm_buffer(&prepared, 7, &mut destination),
            Err(BufferCopyError::DestinationStrideTooSmall {
                source_stride: 8,
                destination_stride: 7,
            })
        );
        assert_eq!(
            copy_xrgb8888_to_drm_buffer(&prepared, 12, &mut [0; 23]),
            Err(BufferCopyError::DestinationTooSmall {
                required: 24,
                actual: 23,
            })
        );
    }

    #[test]
    fn rejects_frame_dimensions_and_length_before_transport() {
        let mut wrong_dimensions = DrmPresenter::new(config(2, 1), MockTransport::default());
        assert_eq!(
            wrong_dimensions.present(&frame(1, 2, vec![0; 8])),
            Err(PresentError::Prepare(PrepareError::Dimensions {
                expected_width: 2,
                expected_height: 1,
                actual_width: 1,
                actual_height: 2,
            }))
        );
        assert!(wrong_dimensions.into_transport().calls.is_empty());

        let mut wrong_length = DrmPresenter::new(config(2, 1), MockTransport::default());
        assert_eq!(
            wrong_length.present(&frame(2, 1, vec![0; 7])),
            Err(PresentError::Prepare(PrepareError::Length {
                expected: 8,
                actual: 7,
            }))
        );
        assert!(wrong_length.into_transport().calls.is_empty());
    }

    #[test]
    fn master_failure_prevents_commit() {
        let transport = MockTransport {
            fail_master: true,
            ..MockTransport::default()
        };
        let mut presenter = DrmPresenter::new(config(1, 1), transport);

        assert_eq!(
            presenter.present(&frame(1, 1, vec![1, 2, 3, 4])),
            Err(PresentError::AcquireMaster(MockError::Master))
        );
        assert_eq!(
            presenter.present(&frame(1, 1, vec![1, 2, 3, 4])),
            Err(PresentError::Poisoned)
        );
        let transport = presenter.into_transport();
        assert_eq!(transport.calls, ["acquire_master"]);
        assert!(transport.commits.is_empty());
    }

    #[test]
    fn commit_failure_surfaces_without_retry() {
        let transport = MockTransport {
            fail_commit: true,
            ..MockTransport::default()
        };
        let mut presenter = DrmPresenter::new(config(1, 1), transport);

        assert_eq!(
            presenter.present(&frame(1, 1, vec![1, 2, 3, 4])),
            Err(PresentError::AtomicCommit(MockError::Commit))
        );
        assert_eq!(
            presenter.present(&frame(1, 1, vec![1, 2, 3, 4])),
            Err(PresentError::Poisoned)
        );
        let transport = presenter.into_transport();
        assert_eq!(transport.calls, ["acquire_master", "commit_atomic"]);
        assert_eq!(transport.commits.len(), 1);
    }

    #[test]
    fn success_acquires_master_once_and_submits_one_commit_per_frame() {
        let mut presenter = DrmPresenter::new(config(2, 1), MockTransport::default());

        presenter
            .present(&frame(2, 1, vec![1, 2, 3, 99, 4, 5, 6, 100]))
            .unwrap();
        presenter
            .present(&frame(2, 1, vec![7, 8, 9, 1, 10, 11, 12, 2]))
            .unwrap();

        let transport = presenter.into_transport();
        assert_eq!(
            transport.calls,
            ["acquire_master", "commit_atomic", "commit_atomic"]
        );
        assert_eq!(
            transport.commits,
            [
                CapturedCommit {
                    connector_id: 11,
                    crtc_id: 22,
                    plane_id: 33,
                    mode_width: 2,
                    mode_height: 1,
                    source_stride: 8,
                    format: DRM_FORMAT_XRGB8888,
                    pixels: vec![3, 2, 1, 0xff, 6, 5, 4, 0xff],
                },
                CapturedCommit {
                    connector_id: 11,
                    crtc_id: 22,
                    plane_id: 33,
                    mode_width: 2,
                    mode_height: 1,
                    source_stride: 8,
                    format: DRM_FORMAT_XRGB8888,
                    pixels: vec![9, 8, 7, 0xff, 12, 11, 10, 0xff],
                },
            ]
        );
    }
}
