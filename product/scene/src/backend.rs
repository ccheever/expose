//! The render-backend contract.
//!
// @ref LLP 0138#portability-contract — hardware backends implement product
// interfaces; they do not define them. This trait lives in the product scene
// crate so headless, host-window, and future phone backends all implement the
// same boundary, and Android/vendor details terminate below it.

use crate::Scene;

/// A rendered frame: tightly packed row-major RGBA8, non-premultiplied.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Frame {
    pub width: u32,
    pub height: u32,
    /// `width * height * 4` bytes, rows top to bottom.
    pub pixels: Vec<u8>,
}

impl Frame {
    pub fn new(width: u32, height: u32) -> Self {
        Frame {
            width,
            height,
            pixels: vec![0; (width as usize) * (height as usize) * 4],
        }
    }

    /// SHA-256 of the pixel buffer as lowercase hex. This is the golden-image
    /// hash used by the determinism gate.
    pub fn sha256_hex(&self) -> String {
        crate::hash::sha256_hex(&self.pixels)
    }
}

/// A backend renders a scene to a frame. Implementations must be
/// deterministic for the headless case: the same scene must produce the same
/// bytes on every run.
pub trait RenderBackend {
    /// Stable backend name, recorded in metrics and golden-hash identity.
    fn name(&self) -> &'static str;

    /// Render the scene into an RGBA frame of the given size.
    fn render(&mut self, scene: &Scene, width: u32, height: u32) -> Frame;
}
