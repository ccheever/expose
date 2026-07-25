//! Deterministic headless software renderer.
//!
//! Renders a scene to an RGBA8 buffer with pure integer blending and fixed
//! rounding rules, so the same scene produces byte-identical frames on every
//! run — the golden-image hashes the determinism gate compares.
//!
// @ref LLP 0138#workstream-c-build-a-host-runnable-product-slice — headless
// backend for the base slice; implements the product RenderBackend trait
// rather than defining its own interface.

mod font5x7;

use expose_scene::backend::{Frame, RenderBackend};
use expose_scene::{Color, Content, Layer, Rect, Scene, Surface};

/// Background color the framebuffer is cleared to before compositing.
pub const CLEAR_COLOR: Color = Color::rgb(0, 0, 0);

pub struct HeadlessBackend;

impl HeadlessBackend {
    pub fn new() -> Self {
        HeadlessBackend
    }
}

impl Default for HeadlessBackend {
    fn default() -> Self {
        HeadlessBackend::new()
    }
}

impl RenderBackend for HeadlessBackend {
    fn name(&self) -> &'static str {
        "headless"
    }

    fn render(&mut self, scene: &Scene, width: u32, height: u32) -> Frame {
        let mut frame = Frame::new(width, height);
        fill_device_rect(
            &mut frame,
            DeviceRect {
                x0: 0,
                y0: 0,
                x1: width as i32,
                y1: height as i32,
            },
            CLEAR_COLOR,
            255,
        );
        for surface in scene.surfaces() {
            render_surface(&mut frame, surface);
        }
        frame
    }
}

/// Half-open integer pixel rect in device space.
#[derive(Clone, Copy, Debug)]
struct DeviceRect {
    x0: i32,
    y0: i32,
    x1: i32,
    y1: i32,
}

impl DeviceRect {
    fn intersect(self, other: DeviceRect) -> DeviceRect {
        DeviceRect {
            x0: self.x0.max(other.x0),
            y0: self.y0.max(other.y0),
            x1: self.x1.min(other.x1),
            y1: self.y1.min(other.y1),
        }
    }

    fn is_empty(&self) -> bool {
        self.x0 >= self.x1 || self.y0 >= self.y1
    }
}

/// Snap a logical rect to device pixels. Edges are rounded independently
/// (half away from zero) so adjacent rects stay seam-free; the rule is part
/// of the backend's determinism contract.
fn snap(rect: Rect) -> DeviceRect {
    DeviceRect {
        x0: rect.x.round() as i32,
        y0: rect.y.round() as i32,
        x1: (rect.x + rect.w).round() as i32,
        y1: (rect.y + rect.h).round() as i32,
    }
}

fn frame_bounds(frame: &Frame) -> DeviceRect {
    DeviceRect {
        x0: 0,
        y0: 0,
        x1: frame.width as i32,
        y1: frame.height as i32,
    }
}

fn render_surface(frame: &mut Frame, surface: &Surface) {
    let surface_device = snap(surface.rect).intersect(frame_bounds(frame));
    if surface_device.is_empty() {
        return;
    }
    for layer in &surface.layers {
        render_layer(frame, surface, surface_device, layer);
    }
}

fn render_layer(frame: &mut Frame, surface: &Surface, surface_device: DeviceRect, layer: &Layer) {
    // Effective layer alpha: opacity folded into an 8-bit factor with fixed
    // rounding, then multiplied against per-content alpha in integer math.
    let opacity = layer.opacity.clamp(0.0, 1.0);
    let layer_alpha = (opacity * 255.0).round() as u32;
    if layer_alpha == 0 {
        return;
    }

    // Clip: optional layer clip (surface-local, post-transform), always
    // intersected with the surface bounds and the framebuffer.
    let mut clip_device = surface_device;
    if let Some(clip) = layer.clip {
        let clip_screen = Rect::new(
            clip.x + surface.rect.x,
            clip.y + surface.rect.y,
            clip.w,
            clip.h,
        );
        clip_device = clip_device.intersect(snap(clip_screen));
    }
    if clip_device.is_empty() {
        return;
    }

    match &layer.content {
        Content::Solid(color) => {
            let device = local_rect_to_device(layer, surface, layer.rect);
            blend_rect(frame, device, clip_device, *color, layer_alpha);
        }
        Content::GlyphBlocks { text, color } => {
            let text_clip = clip_device.intersect(local_rect_to_device(layer, surface, layer.rect));
            if text_clip.is_empty() {
                return;
            }

            let mut pen_x = layer.rect.x;
            let pen_y = layer.rect.y;
            for ch in text.chars() {
                for (row, bits) in font5x7::rows(ch).iter().copied().enumerate() {
                    for column in 0..font5x7::WIDTH {
                        let mask = 1u8 << (font5x7::WIDTH - 1 - column);
                        if bits & mask != 0 {
                            let pixel =
                                Rect::new(pen_x + column as f32, pen_y + row as f32, 1.0, 1.0);
                            let device = local_rect_to_device(layer, surface, pixel);
                            blend_rect(frame, device, text_clip, *color, layer_alpha);
                        }
                    }
                }
                pen_x += font5x7::ADVANCE;
            }
        }
    }
}

/// Transform a surface-local rect by the layer transform, then position it in
/// device space via the surface origin.
fn local_rect_to_device(layer: &Layer, surface: &Surface, rect: Rect) -> DeviceRect {
    let (x0, y0) = layer.transform.apply(rect.x, rect.y);
    let (x1, y1) = layer.transform.apply(rect.x + rect.w, rect.y + rect.h);
    let screen = Rect::new(
        x0.min(x1) + surface.rect.x,
        y0.min(y1) + surface.rect.y,
        (x1 - x0).abs(),
        (y1 - y0).abs(),
    );
    snap(screen)
}

fn blend_rect(frame: &mut Frame, rect: DeviceRect, clip: DeviceRect, color: Color, alpha: u32) {
    let rect = rect.intersect(clip);
    if rect.is_empty() {
        return;
    }
    // Source alpha = content alpha * layer alpha, fixed integer rounding.
    let src_a = (color.a as u32 * alpha + 127) / 255;
    fill_device_rect(frame, rect, color, src_a as u8);
}

/// Source-over blend of `color` at alpha `a` into every pixel of `rect`.
/// Pure integer math: `out = (src*a + dst*(255-a) + 127) / 255`.
fn fill_device_rect(frame: &mut Frame, rect: DeviceRect, color: Color, a: u8) {
    let a = a as u32;
    let inv = 255 - a;
    let width = frame.width as usize;
    for y in rect.y0..rect.y1 {
        let row = (y as usize) * width;
        for x in rect.x0..rect.x1 {
            let i = (row + x as usize) * 4;
            let px = &mut frame.pixels[i..i + 4];
            px[0] = ((color.r as u32 * a + px[0] as u32 * inv + 127) / 255) as u8;
            px[1] = ((color.g as u32 * a + px[1] as u32 * inv + 127) / 255) as u8;
            px[2] = ((color.b as u32 * a + px[2] as u32 * inv + 127) / 255) as u8;
            px[3] = ((255u32 * a + px[3] as u32 * inv + 127) / 255) as u8;
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use expose_scene::{LayerId, Op, SurfaceId, Transaction, Transform};

    fn pixel(frame: &Frame, x: u32, y: u32) -> [u8; 4] {
        let i = ((y * frame.width + x) * 4) as usize;
        [
            frame.pixels[i],
            frame.pixels[i + 1],
            frame.pixels[i + 2],
            frame.pixels[i + 3],
        ]
    }

    fn scene_with_layer(ops: Vec<Op>) -> Scene {
        let mut scene = Scene::new();
        let mut txn = Transaction::new()
            .push(Op::CreateSurface {
                surface: SurfaceId(1),
                rect: Rect::new(0.0, 0.0, 64.0, 64.0),
            })
            .push(Op::CreateLayer {
                surface: SurfaceId(1),
                layer: LayerId(1),
                rect: Rect::new(8.0, 8.0, 16.0, 16.0),
                content: Content::Solid(Color::rgb(200, 100, 50)),
            });
        txn.ops.extend(ops);
        scene.apply(&txn).unwrap();
        scene
    }

    #[test]
    fn solid_fill_hits_expected_pixels() {
        let scene = scene_with_layer(vec![]);
        let frame = HeadlessBackend::new().render(&scene, 64, 64);
        assert_eq!(pixel(&frame, 8, 8), [200, 100, 50, 255]);
        assert_eq!(pixel(&frame, 23, 23), [200, 100, 50, 255]);
        assert_eq!(pixel(&frame, 24, 24), [0, 0, 0, 255]); // outside
    }

    #[test]
    fn opacity_blends_with_fixed_rounding() {
        let scene = scene_with_layer(vec![Op::SetOpacity {
            layer: LayerId(1),
            opacity: 0.5,
        }]);
        let frame = HeadlessBackend::new().render(&scene, 64, 64);
        // alpha = round(0.5*255) = 128; out = (200*128 + 0*127 + 127)/255 = 100.
        assert_eq!(pixel(&frame, 8, 8), [100, 50, 25, 255]);
    }

    #[test]
    fn clip_constrains_layer() {
        let scene = scene_with_layer(vec![Op::SetClip {
            layer: LayerId(1),
            clip: Some(Rect::new(0.0, 12.0, 64.0, 64.0)),
        }]);
        let frame = HeadlessBackend::new().render(&scene, 64, 64);
        assert_eq!(pixel(&frame, 8, 8), [0, 0, 0, 255]); // clipped away
        assert_eq!(pixel(&frame, 8, 12), [200, 100, 50, 255]); // inside clip
    }

    #[test]
    fn transform_translates_layer() {
        let scene = scene_with_layer(vec![Op::SetTransform {
            layer: LayerId(1),
            transform: Transform::translate(20.0, 0.0),
        }]);
        let frame = HeadlessBackend::new().render(&scene, 64, 64);
        assert_eq!(pixel(&frame, 8, 8), [0, 0, 0, 255]);
        assert_eq!(pixel(&frame, 28, 8), [200, 100, 50, 255]);
    }

    #[test]
    fn bitmap_glyphs_are_readable_and_spaces_advance() {
        let mut scene = Scene::new();
        scene
            .apply(
                &Transaction::new()
                    .push(Op::CreateSurface {
                        surface: SurfaceId(1),
                        rect: Rect::new(0.0, 0.0, 64.0, 32.0),
                    })
                    .push(Op::CreateLayer {
                        surface: SurfaceId(1),
                        layer: LayerId(1),
                        rect: Rect::new(0.0, 0.0, 64.0, font5x7::LINE_HEIGHT),
                        content: Content::GlyphBlocks {
                            text: "A B".to_string(),
                            color: Color::rgb(255, 255, 255),
                        },
                    }),
            )
            .unwrap();
        let frame = HeadlessBackend::new().render(&scene, 64, 32);
        let a: String = (0..font5x7::HEIGHT)
            .map(|y| {
                let row: String = (0..font5x7::WIDTH)
                    .map(|x| {
                        if pixel(&frame, x, y) == [255, 255, 255, 255] {
                            '#'
                        } else {
                            '.'
                        }
                    })
                    .collect();
                format!("{row}\n")
            })
            .collect();
        assert_eq!(
            a,
            concat!(".###.\n", "#...#\n", "#...#\n", "#####\n", "#...#\n", "#...#\n", "#...#\n")
        );
        assert_eq!(pixel(&frame, 6, 0), [0, 0, 0, 255]); // space cell
        assert_eq!(pixel(&frame, 12, 0), [255, 255, 255, 255]); // 'B'
    }

    #[test]
    fn bitmap_text_respects_layer_bounds_transform_and_opacity() {
        let mut scene = Scene::new();
        scene
            .apply(
                &Transaction::new()
                    .push(Op::CreateSurface {
                        surface: SurfaceId(1),
                        rect: Rect::new(0.0, 0.0, 32.0, 32.0),
                    })
                    .push(Op::CreateLayer {
                        surface: SurfaceId(1),
                        layer: LayerId(1),
                        rect: Rect::new(0.0, 0.0, 3.0, font5x7::LINE_HEIGHT),
                        content: Content::GlyphBlocks {
                            text: "A".to_string(),
                            color: Color::rgb(200, 100, 50),
                        },
                    })
                    .push(Op::SetTransform {
                        layer: LayerId(1),
                        transform: Transform::translate(5.0, 3.0),
                    })
                    .push(Op::SetOpacity {
                        layer: LayerId(1),
                        opacity: 0.5,
                    }),
            )
            .unwrap();

        let frame = HeadlessBackend::new().render(&scene, 32, 32);
        assert_eq!(pixel(&frame, 6, 3), [100, 50, 25, 255]); // transformed A
        assert_eq!(pixel(&frame, 8, 3), [0, 0, 0, 255]); // clipped by width=3
    }

    #[test]
    fn rendering_is_deterministic_across_runs() {
        let scene = scene_with_layer(vec![Op::SetOpacity {
            layer: LayerId(1),
            opacity: 0.7,
        }]);
        let a = HeadlessBackend::new().render(&scene, 64, 64);
        let b = HeadlessBackend::new().render(&scene, 64, 64);
        assert_eq!(a.sha256_hex(), b.sha256_hex());
    }
}
