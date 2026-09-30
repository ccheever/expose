//! Developer-visible host window backend.
//!
//! The product scene still renders through the shared [`RenderBackend`]
//! boundary. This crate adds only a host presentation adapter and translates
//! native keyboard/mouse state into the shared logical input vocabulary.
//!
//! The current presenter intentionally uses a small CPU-framebuffer window:
//! it makes the product contract visible without inventing a host-only scene
//! API or prematurely committing the product renderer to a GPU stack.

use std::error::Error;
use std::fmt;

use expose_backend_headless::{HeadlessBackend, TextRasterizer};
use expose_input::{InputEvent, Key, KeyEvent, KeyState, PointerEvent, PointerPhase};
use expose_scene::backend::{Frame, RenderBackend};
use expose_scene::Scene;
use minifb::{Key as NativeKey, KeyRepeat, MouseButton, MouseMode, Scale, Window, WindowOptions};

/// Software renderer used by the host-window path.
///
/// @ref LLP 0138#portability-contract — presentation implements the product
/// backend boundary; it does not define a parallel host scene contract.
pub struct WindowBackend {
    software: HeadlessBackend,
}

impl WindowBackend {
    pub fn new() -> Self {
        Self {
            software: HeadlessBackend::new(),
        }
    }

    /// Use the same additive text rasterizer as a matching headless backend.
    pub fn with_text_rasterizer(text_rasterizer: TextRasterizer) -> Self {
        Self {
            software: HeadlessBackend::with_text_rasterizer(text_rasterizer),
        }
    }
}

impl Default for WindowBackend {
    fn default() -> Self {
        Self::new()
    }
}

impl RenderBackend for WindowBackend {
    fn name(&self) -> &'static str {
        "window"
    }

    fn render(&mut self, scene: &Scene, width: u32, height: u32) -> Frame {
        self.software.render(scene, width, height)
    }
}

#[derive(Debug)]
pub enum WindowError {
    InvalidDimensions {
        width: u32,
        height: u32,
    },
    FrameSize {
        expected_width: u32,
        expected_height: u32,
        actual_width: u32,
        actual_height: u32,
        actual_bytes: usize,
    },
    Native(minifb::Error),
}

impl fmt::Display for WindowError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::InvalidDimensions { width, height } => {
                write!(f, "window dimensions must be nonzero, got {width}x{height}")
            }
            Self::FrameSize {
                expected_width,
                expected_height,
                actual_width,
                actual_height,
                actual_bytes,
            } => write!(
                f,
                "frame mismatch: window is {expected_width}x{expected_height}, \
                 frame is {actual_width}x{actual_height} with {actual_bytes} bytes"
            ),
            Self::Native(error) => write!(f, "host window error: {error}"),
        }
    }
}

impl Error for WindowError {
    fn source(&self) -> Option<&(dyn Error + 'static)> {
        match self {
            Self::Native(error) => Some(error),
            _ => None,
        }
    }
}

impl From<minifb::Error> for WindowError {
    fn from(value: minifb::Error) -> Self {
        Self::Native(value)
    }
}

/// A native host window that presents shared RGBA frames and emits shared
/// logical input events.
///
/// @ref LLP 0138#workstream-c-build-a-host-runnable-product-slice — visible
/// host pixels and keyboard/pointer input exercise the same scene and input
/// fixtures as the headless and future phone backends.
pub struct HostWindow {
    window: Window,
    width: u32,
    height: u32,
    native_pixels: Vec<u32>,
    pointer: SampledPointerAdapter,
}

impl HostWindow {
    pub fn new(title: &str, width: u32, height: u32) -> Result<Self, WindowError> {
        if width == 0 || height == 0 {
            return Err(WindowError::InvalidDimensions { width, height });
        }

        let mut window = Window::new(
            title,
            width as usize,
            height as usize,
            WindowOptions {
                scale: Scale::X2,
                ..WindowOptions::default()
            },
        )?;
        window.set_target_fps(60);
        window.set_cursor_visibility(true);

        Ok(Self {
            window,
            width,
            height,
            native_pixels: vec![0; (width as usize) * (height as usize)],
            pointer: SampledPointerAdapter::default(),
        })
    }

    pub fn is_open(&self) -> bool {
        self.window.is_open() && !self.window.is_key_down(NativeKey::Escape)
    }

    /// Present one exact-size RGBA8 product frame. Alpha has already been
    /// composited by the renderer; minifb consumes the resulting RGB channels.
    pub fn present(&mut self, frame: &Frame) -> Result<(), WindowError> {
        let expected_bytes = (self.width as usize) * (self.height as usize) * 4;
        if frame.width != self.width
            || frame.height != self.height
            || frame.pixels.len() != expected_bytes
        {
            return Err(WindowError::FrameSize {
                expected_width: self.width,
                expected_height: self.height,
                actual_width: frame.width,
                actual_height: frame.height,
                actual_bytes: frame.pixels.len(),
            });
        }

        rgba8_to_0rgb(&frame.pixels, &mut self.native_pixels);
        self.window.update_with_buffer(
            &self.native_pixels,
            self.width as usize,
            self.height as usize,
        )?;
        Ok(())
    }

    /// Poll native state after [`present`](Self::present) and translate it
    /// into product input events. Unsupported native keys are ignored.
    pub fn input_events(&mut self) -> Vec<InputEvent> {
        let mut events = Vec::new();

        // The shared vocabulary has no repeat marker, so forwarding native
        // autorepeat as ordinary Pressed transitions would make activation
        // semantics ambiguous. One physical press produces one logical press.
        for native in self.window.get_keys_pressed(KeyRepeat::No) {
            if let Some(key) = map_key(native) {
                events.push(InputEvent::Key(KeyEvent {
                    key,
                    state: KeyState::Pressed,
                }));
            }
        }
        for native in self.window.get_keys_released() {
            if let Some(key) = map_key(native) {
                events.push(InputEvent::Key(KeyEvent {
                    key,
                    state: KeyState::Released,
                }));
            }
        }

        let position = self.window.get_mouse_pos(MouseMode::Clamp);
        let down = self.window.get_mouse_down(MouseButton::Left);
        events.extend(self.pointer.sample(down, position));

        events
    }
}

/// Converts sampled native pointer state into the ordered logical transitions
/// consumed by the shared router. Retaining the last in-window position lets a
/// release outside the window terminate an in-progress press instead of leaving
/// the logical pointer stuck down.
///
/// @ref LLP 0138#workstream-c-build-a-host-runnable-product-slice — host
/// pointer state is translated at the product input boundary and tested without
/// requiring a display server in CI.
#[derive(Clone, Copy, Debug, Default, PartialEq)]
pub struct SampledPointerAdapter {
    down: bool,
    position: Option<(f32, f32)>,
}

impl SampledPointerAdapter {
    pub fn new() -> Self {
        Self::default()
    }

    /// Translate one native mouse-state sample into ordered shared input
    /// events. Sampling cannot recover a full press/release that occurs
    /// between polls; the host loop polls at its fixed presentation cadence.
    pub fn sample(&mut self, down: bool, position: Option<(f32, f32)>) -> Vec<InputEvent> {
        let mut events = Vec::with_capacity(2);

        if let (Some(now), Some(previous)) = (position, self.position) {
            if now != previous {
                events.push(InputEvent::Pointer(PointerEvent {
                    x: now.0,
                    y: now.1,
                    phase: PointerPhase::Moved,
                }));
            }
        }

        match (self.down, down) {
            (false, true) => {
                if let Some((x, y)) = position {
                    events.push(InputEvent::Pointer(PointerEvent {
                        x,
                        y,
                        phase: PointerPhase::Down,
                    }));
                }
            }
            (true, false) => {
                if let Some((x, y)) = position.or(self.position) {
                    events.push(InputEvent::Pointer(PointerEvent {
                        x,
                        y,
                        phase: PointerPhase::Up,
                    }));
                }
            }
            _ => {}
        }

        self.down = down;
        if let Some(position) = position {
            self.position = Some(position);
        }

        events
    }
}

fn map_key(key: NativeKey) -> Option<Key> {
    match key {
        NativeKey::Left => Some(Key::ArrowLeft),
        NativeKey::Right => Some(Key::ArrowRight),
        NativeKey::Up => Some(Key::ArrowUp),
        NativeKey::Down => Some(Key::ArrowDown),
        NativeKey::Enter | NativeKey::NumPadEnter => Some(Key::Enter),
        NativeKey::Tab => Some(Key::Tab),
        NativeKey::Escape => Some(Key::Escape),
        NativeKey::Space => Some(Key::Char(' ')),
        _ => None,
    }
}

/// Convert tightly packed RGBA8 to minifb's documented `0RGB` u32 encoding.
fn rgba8_to_0rgb(rgba: &[u8], out: &mut [u32]) {
    debug_assert_eq!(rgba.len(), out.len() * 4);
    for (native, pixel) in out.iter_mut().zip(rgba.chunks_exact(4)) {
        *native = ((pixel[0] as u32) << 16) | ((pixel[1] as u32) << 8) | pixel[2] as u32;
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use expose_scene::{Color, Content, LayerId, Op, Rect, SurfaceId, TextRole, Transaction};

    #[test]
    fn window_backend_preserves_shared_renderer_pixels() {
        let mut scene = Scene::new();
        scene
            .apply(
                &Transaction::new()
                    .push(Op::CreateSurface {
                        surface: SurfaceId(1),
                        rect: Rect::new(0.0, 0.0, 2.0, 1.0),
                    })
                    .push(Op::CreateLayer {
                        surface: SurfaceId(1),
                        layer: LayerId(1),
                        rect: Rect::new(0.0, 0.0, 2.0, 1.0),
                        content: Content::Solid(Color::rgb(0x12, 0x34, 0x56)),
                    }),
            )
            .unwrap();

        let expected = HeadlessBackend::new().render(&scene, 2, 1);
        let actual = WindowBackend::new().render(&scene, 2, 1);
        assert_eq!(actual, expected);
    }

    #[test]
    fn window_backend_preserves_selected_exposure_sans_pixels() {
        let mut scene = Scene::new();
        scene
            .apply(
                &Transaction::new()
                    .push(Op::CreateSurface {
                        surface: SurfaceId(1),
                        rect: Rect::new(0.0, 0.0, 80.0, 32.0),
                    })
                    .push(Op::CreateLayer {
                        surface: SurfaceId(1),
                        layer: LayerId(1),
                        rect: Rect::new(0.0, 0.0, 80.0, 32.0),
                        content: Content::StyledGlyphBlocks {
                            text: "Expose".to_owned(),
                            color: Color::rgb(255, 255, 255),
                            font_size: 20.0,
                            font_weight: 700,
                            role: TextRole::Text,
                        },
                    }),
            )
            .unwrap();

        let expected = HeadlessBackend::with_text_rasterizer(TextRasterizer::ExposureSans)
            .render(&scene, 80, 32);
        let actual = WindowBackend::with_text_rasterizer(TextRasterizer::ExposureSans)
            .render(&scene, 80, 32);
        assert_eq!(actual, expected);
    }

    #[test]
    fn rgba_conversion_uses_documented_0rgb_encoding() {
        let rgba = [0x12, 0x34, 0x56, 0xff, 0xab, 0xcd, 0xef, 0x00];
        let mut out = [0; 2];
        rgba8_to_0rgb(&rgba, &mut out);
        assert_eq!(out, [0x0012_3456, 0x00ab_cdef]);
    }

    #[test]
    fn native_keys_map_to_the_shared_input_vocabulary() {
        assert_eq!(map_key(NativeKey::Left), Some(Key::ArrowLeft));
        assert_eq!(map_key(NativeKey::Right), Some(Key::ArrowRight));
        assert_eq!(map_key(NativeKey::Enter), Some(Key::Enter));
        assert_eq!(map_key(NativeKey::Tab), Some(Key::Tab));
        assert_eq!(map_key(NativeKey::Escape), Some(Key::Escape));
        assert_eq!(map_key(NativeKey::F1), None);
    }

    #[test]
    fn sampled_pointer_state_emits_ordered_down_move_up() {
        let mut state = SampledPointerAdapter::new();

        assert!(state.sample(false, Some((10.0, 20.0))).is_empty());
        assert_eq!(
            state.sample(true, Some((10.0, 20.0))),
            vec![InputEvent::Pointer(PointerEvent {
                x: 10.0,
                y: 20.0,
                phase: PointerPhase::Down,
            })]
        );
        assert_eq!(
            state.sample(true, Some((12.0, 23.0))),
            vec![InputEvent::Pointer(PointerEvent {
                x: 12.0,
                y: 23.0,
                phase: PointerPhase::Moved,
            })]
        );
        assert_eq!(
            state.sample(false, Some((14.0, 25.0))),
            vec![
                InputEvent::Pointer(PointerEvent {
                    x: 14.0,
                    y: 25.0,
                    phase: PointerPhase::Moved,
                }),
                InputEvent::Pointer(PointerEvent {
                    x: 14.0,
                    y: 25.0,
                    phase: PointerPhase::Up,
                }),
            ]
        );
    }

    #[test]
    fn sampled_pointer_release_outside_uses_last_position() {
        let mut state = SampledPointerAdapter::new();
        state.sample(true, Some((4.0, 5.0)));

        assert_eq!(
            state.sample(false, None),
            vec![InputEvent::Pointer(PointerEvent {
                x: 4.0,
                y: 5.0,
                phase: PointerPhase::Up,
            })]
        );
    }
}
