//! Deterministic headless software renderer.
//!
//! Renders a scene to an RGBA8 buffer with pure integer blending and fixed
//! rounding rules, so the same scene produces byte-identical frames on every
//! run — the golden-image hashes the determinism gate compares.
//!
// @ref LLP 0138#workstream-c-build-a-host-runnable-product-slice — headless
// backend for the base slice; implements the product RenderBackend trait
// rather than defining its own interface.

mod exposure_sans;
mod font5x7;
pub mod pixel_fit;

#[cfg(feature = "font-harness")]
pub mod font_harness;

use expose_scene::backend::{Frame, RenderBackend};
use expose_scene::{Color, Content, Layer, Rect, Scene, Surface, TextRole, Transform};

/// Background color the framebuffer is cleared to before compositing.
pub const CLEAR_COLOR: Color = Color::rgb(0, 0, 0);

/// Selects how styled scene text is rasterized.
///
/// The default remains [`Fixture5x7`](TextRasterizer::Fixture5x7), preserving
/// byte-identical versioned fixtures. `ExposureSans` is the opt-in rung-2 path.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum TextRasterizer {
    Fixture5x7,
    ExposureSans,
}

pub const EXPOSURE_SANS_EMBEDDED_BYTES: usize = exposure_sans::EMBEDDED_BYTES;

pub struct HeadlessBackend {
    text_rasterizer: TextRasterizer,
    exposure_sans_faces: Option<exposure_sans::FontFaces>,
}

impl HeadlessBackend {
    pub fn new() -> Self {
        Self {
            text_rasterizer: TextRasterizer::Fixture5x7,
            exposure_sans_faces: None,
        }
    }

    /// Construct the opt-in CPU text renderer used by LLP 0157 rung 2.
    pub fn with_text_rasterizer(text_rasterizer: TextRasterizer) -> Self {
        let exposure_sans_faces =
            (text_rasterizer == TextRasterizer::ExposureSans).then(exposure_sans::FontFaces::new);
        Self {
            text_rasterizer,
            exposure_sans_faces,
        }
    }

    pub fn text_rasterizer(&self) -> TextRasterizer {
        self.text_rasterizer
    }

    /// Render a process-lived study font through the normal scene compositor.
    /// Available only to font tooling; the product's embedded font is unchanged.
    // @ref LLP 0092#preserved-versions-and-san-francisco-studies — isolate font changes in identical scenes.
    #[cfg(feature = "font-harness")]
    pub fn with_study_font(bytes: &'static [u8]) -> Result<Self, ttf_parser::FaceParsingError> {
        Ok(Self {
            text_rasterizer: TextRasterizer::ExposureSans,
            exposure_sans_faces: Some(exposure_sans::FontFaces::from_bytes(bytes)?),
        })
    }

    /// Proof a static family using its actual weight files in the same scenes.
    #[cfg(feature = "font-harness")]
    pub fn with_study_font_weights(
        regular: &'static [u8],
        weights: &[(u16, &'static [u8])],
    ) -> Result<Self, ttf_parser::FaceParsingError> {
        Ok(Self {
            text_rasterizer: TextRasterizer::ExposureSans,
            exposure_sans_faces: Some(exposure_sans::FontFaces::from_weight_files(
                regular, weights,
            )?),
        })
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
            render_surface(
                &mut frame,
                surface,
                self.text_rasterizer,
                self.exposure_sans_faces.as_ref(),
            );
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

fn render_surface(
    frame: &mut Frame,
    surface: &Surface,
    text_rasterizer: TextRasterizer,
    exposure_sans_faces: Option<&exposure_sans::FontFaces>,
) {
    let surface_device = snap(surface.rect).intersect(frame_bounds(frame));
    if surface_device.is_empty() {
        return;
    }
    for layer in &surface.layers {
        render_layer(
            frame,
            surface,
            surface_device,
            layer,
            text_rasterizer,
            exposure_sans_faces,
        );
    }
}

fn render_layer(
    frame: &mut Frame,
    surface: &Surface,
    surface_device: DeviceRect,
    layer: &Layer,
    text_rasterizer: TextRasterizer,
    exposure_sans_faces: Option<&exposure_sans::FontFaces>,
) {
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
        Content::RoundedRect {
            fill,
            border,
            border_width,
            radius,
        } => {
            let device = local_rect_to_device(layer, surface, layer.rect);
            let transform_scale = layer.transform.sx.abs().min(layer.transform.sy.abs());
            let radius = (*radius * transform_scale)
                .round()
                .clamp(0.0, i32::MAX as f32) as i32;
            let border_width = (*border_width * transform_scale)
                .round()
                .clamp(0.0, i32::MAX as f32) as i32;
            blend_rounded_rect(
                frame,
                device,
                clip_device,
                *fill,
                *border,
                border_width,
                radius,
                layer_alpha,
            );
        }
        Content::GlyphBlocks { text, color } => {
            render_glyph_blocks(
                frame,
                surface,
                layer,
                clip_device,
                text,
                *color,
                1,
                1,
                false,
                layer_alpha,
            );
        }
        Content::StyledGlyphBlocks {
            text,
            color,
            font_size,
            font_weight,
            role,
        } => {
            match text_rasterizer {
                TextRasterizer::Fixture5x7 => {
                    // Quantization is deliberate and recorded by the scene
                    // value: the fixture face has seven rows, so 24px becomes
                    // three-pixel blocks. Weight >= 600 gets one deterministic
                    // emboldening column per source glyph pixel.
                    let vertical_scale = (*font_size / font5x7::HEIGHT as f32)
                        .round()
                        .clamp(1.0, 32.0) as i32;
                    let horizontal_scale = (*font_size / 12.0).round().clamp(1.0, 32.0) as i32;
                    render_glyph_blocks(
                        frame,
                        surface,
                        layer,
                        clip_device,
                        text,
                        *color,
                        horizontal_scale,
                        vertical_scale,
                        *font_weight >= 600,
                        layer_alpha,
                    );
                }
                TextRasterizer::ExposureSans => {
                    let faces = exposure_sans_faces
                        .expect("Exposure Sans backend must retain its parsed embedded faces");
                    render_exposure_sans(
                        frame,
                        surface,
                        layer,
                        clip_device,
                        text,
                        *color,
                        *font_size,
                        *font_weight,
                        *role,
                        layer_alpha,
                        faces,
                    )
                }
            }
        }
    }
}

#[allow(clippy::too_many_arguments)]
fn render_exposure_sans(
    frame: &mut Frame,
    surface: &Surface,
    layer: &Layer,
    clip_device: DeviceRect,
    text: &str,
    color: Color,
    font_size: f32,
    font_weight: u16,
    role: TextRole,
    layer_alpha: u32,
    faces: &exposure_sans::FontFaces,
) {
    let text_clip = clip_device
        .intersect(local_rect_to_device(layer, surface, layer.rect))
        .intersect(frame_bounds(frame));
    if text_clip.is_empty() {
        return;
    }

    let run = faces.run_for(role, text, font_size, font_weight);
    let baseline = layer.rect.y + run.ascender();
    for positioned in run.shape(text).glyphs {
        let (x, y) = layer
            .transform
            .apply(layer.rect.x + positioned.x, baseline + positioned.y);
        // @ref LLP 0006#interim-cpu-text-shaping — preserve fractional positions and render outlines at device scale.
        let glyph = run.rasterize_glyph_transformed(
            positioned.id,
            Transform {
                sx: layer.transform.sx,
                sy: layer.transform.sy,
                tx: x + surface.rect.x,
                ty: y + surface.rect.y,
            },
            Some(text_clip),
        );
        for y in 0..glyph.height {
            for x in 0..glyph.width {
                let coverage = glyph.coverage[y * glyph.width + x];
                if coverage == 0 {
                    continue;
                }
                let device = DeviceRect {
                    x0: glyph.left + x as i32,
                    y0: glyph.top + y as i32,
                    x1: glyph.left + x as i32 + 1,
                    y1: glyph.top + y as i32 + 1,
                };
                blend_text_mask(frame, device, text_clip, color, layer_alpha, coverage);
            }
        }
    }
}

#[allow(clippy::too_many_arguments)]
fn render_glyph_blocks(
    frame: &mut Frame,
    surface: &Surface,
    layer: &Layer,
    clip_device: DeviceRect,
    text: &str,
    color: Color,
    horizontal_scale: i32,
    vertical_scale: i32,
    bold: bool,
    layer_alpha: u32,
) {
    let text_clip = clip_device.intersect(local_rect_to_device(layer, surface, layer.rect));
    if text_clip.is_empty() {
        return;
    }

    let horizontal_scale = horizontal_scale.max(1) as f32;
    let vertical_scale = vertical_scale.max(1) as f32;
    let bold_extension = if bold { 1.0 } else { 0.0 };
    let mut pen_x = layer.rect.x;
    let pen_y = layer.rect.y;
    for ch in text.chars() {
        for (row, bits) in font5x7::rows(ch).iter().copied().enumerate() {
            for column in 0..font5x7::WIDTH {
                let mask = 1u8 << (font5x7::WIDTH - 1 - column);
                if bits & mask != 0 {
                    let pixel = Rect::new(
                        pen_x + column as f32 * horizontal_scale,
                        pen_y + row as f32 * vertical_scale,
                        horizontal_scale + bold_extension,
                        vertical_scale,
                    );
                    let device = local_rect_to_device(layer, surface, pixel);
                    blend_rect(frame, device, text_clip, color, layer_alpha);
                }
            }
        }
        pen_x += font5x7::ADVANCE * horizontal_scale;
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

#[allow(clippy::too_many_arguments)]
fn blend_rounded_rect(
    frame: &mut Frame,
    rect: DeviceRect,
    clip: DeviceRect,
    fill: Color,
    border: Option<Color>,
    border_width: i32,
    radius: i32,
    alpha: u32,
) {
    let outer = rect.intersect(clip).intersect(frame_bounds(frame));
    if outer.is_empty() {
        return;
    }
    // Compute extents wider than `i32`: snapped finite `f32` edges saturate
    // independently, so a hostile scene can otherwise overflow subtraction
    // before the framebuffer intersection makes it harmless.
    let half_width = (i64::from(rect.x1) - i64::from(rect.x0)).max(0) / 2;
    let half_height = (i64::from(rect.y1) - i64::from(rect.y0)).max(0) / 2;
    let maximum_inset = half_width.min(half_height).min(i64::from(i32::MAX)) as i32;
    let radius = radius.max(0).min(maximum_inset);
    let border_width = border_width.max(0).min(maximum_inset);
    let inner = DeviceRect {
        x0: rect.x0 + border_width,
        y0: rect.y0 + border_width,
        x1: rect.x1 - border_width,
        y1: rect.y1 - border_width,
    };
    let inner_radius = (radius - border_width).max(0);
    let border = border.filter(|_| border_width > 0);
    let width = frame.width as usize;

    for y in outer.y0..outer.y1 {
        let row = y as usize * width;
        for x in outer.x0..outer.x1 {
            if !rounded_rect_contains_pixel(rect, radius, x, y) {
                continue;
            }
            let color = if let Some(border_color) = border {
                if inner.is_empty() || !rounded_rect_contains_pixel(inner, inner_radius, x, y) {
                    border_color
                } else {
                    fill
                }
            } else {
                fill
            };
            let source_alpha = (color.a as u32 * alpha + 127) / 255;
            blend_pixel(
                &mut frame.pixels[(row + x as usize) * 4..][..4],
                color,
                source_alpha,
            );
        }
    }
}

fn rounded_rect_contains_pixel(rect: DeviceRect, radius: i32, x: i32, y: i32) -> bool {
    if x < rect.x0 || x >= rect.x1 || y < rect.y0 || y >= rect.y1 {
        return false;
    }
    if radius <= 0 {
        return true;
    }

    // Pixel centers and circle coordinates are doubled so corner admission is
    // integer-only and therefore bit-identical across host architectures.
    let px = i128::from(x) * 2 + 1;
    let py = i128::from(y) * 2 + 1;
    let left = (i128::from(rect.x0) + i128::from(radius)) * 2;
    let right = (i128::from(rect.x1) - i128::from(radius)) * 2;
    let top = (i128::from(rect.y0) + i128::from(radius)) * 2;
    let bottom = (i128::from(rect.y1) - i128::from(radius)) * 2;
    let dx = if px < left {
        left - px
    } else if px > right {
        px - right
    } else {
        0
    };
    let dy = if py < top {
        top - py
    } else if py > bottom {
        py - bottom
    } else {
        0
    };
    let radius = i128::from(radius) * 2;
    dx * dx + dy * dy <= radius * radius
}

fn blend_pixel(pixel: &mut [u8], color: Color, alpha: u32) {
    let inverse = 255 - alpha;
    pixel[0] = ((color.r as u32 * alpha + pixel[0] as u32 * inverse + 127) / 255) as u8;
    pixel[1] = ((color.g as u32 * alpha + pixel[1] as u32 * inverse + 127) / 255) as u8;
    pixel[2] = ((color.b as u32 * alpha + pixel[2] as u32 * inverse + 127) / 255) as u8;
    pixel[3] = ((255 * alpha + pixel[3] as u32 * inverse + 127) / 255) as u8;
}

fn blend_text_mask(
    frame: &mut Frame,
    rect: DeviceRect,
    clip: DeviceRect,
    color: Color,
    layer_alpha: u32,
    coverage: u8,
) {
    let rect = rect.intersect(clip).intersect(frame_bounds(frame));
    if rect.is_empty() {
        return;
    }
    let content_alpha = (u32::from(color.a) * layer_alpha + 127) / 255;
    let source_alpha = (content_alpha * u32::from(coverage) + 127) / 255;
    if source_alpha == 0 {
        return;
    }
    let width = frame.width as usize;
    for y in rect.y0..rect.y1 {
        let row = y as usize * width;
        for x in rect.x0..rect.x1 {
            let index = (row + x as usize) * 4;
            blend_linear_text_pixel(&mut frame.pixels[index..index + 4], color, source_alpha);
        }
    }
}

fn blend_linear_text_pixel(pixel: &mut [u8], color: Color, alpha: u32) {
    // Text coverage blends in sRGB (perceptual) space, NOT linear light.
    // Linear-correct blending maps 50% coverage of black-on-white to sRGB 188
    // (L* 76): the whole 0..50% coverage ramp collapses into 24 of the 100 L*
    // units and antialiased edges read as near-1-bit stairs (Exciting glyph
    // review, 2026-08-12 — measured on 20 renders, identical at every size).
    // sRGB-space blending puts 50% coverage at the perceptual midpoint, the
    // same pragmatic choice Skia and macOS make for dark-on-light text.
    let inverse = 255 - alpha;
    for (channel, source) in [color.r, color.g, color.b].into_iter().enumerate() {
        let destination = u32::from(pixel[channel]);
        pixel[channel] = ((u32::from(source) * alpha + destination * inverse + 127) / 255) as u8;
    }
    pixel[3] = 255;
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
    fn rounded_rect_preserves_radius_fill_and_inside_border() {
        let scene = scene_with_layer(vec![Op::SetContent {
            layer: LayerId(1),
            content: Content::RoundedRect {
                fill: Color::rgb(0x25, 0x63, 0xeb),
                border: Some(Color::rgb(0x60, 0xa5, 0xfa)),
                border_width: 1.0,
                radius: 8.0,
            },
        }]);
        let frame = HeadlessBackend::new().render(&scene, 64, 64);

        assert_eq!(pixel(&frame, 8, 8), [0, 0, 0, 255]); // rounded-away corner
        assert_eq!(pixel(&frame, 16, 8), [0x60, 0xa5, 0xfa, 255]); // border
        assert_eq!(pixel(&frame, 16, 10), [0x25, 0x63, 0xeb, 255]); // fill
        assert_eq!(pixel(&frame, 16, 16), [0x25, 0x63, 0xeb, 255]); // center
    }

    #[test]
    fn rounded_rect_extreme_snapped_edges_do_not_overflow() {
        let mut frame = Frame::new(2, 2);
        blend_rounded_rect(
            &mut frame,
            DeviceRect {
                x0: i32::MIN,
                y0: i32::MIN,
                x1: i32::MAX,
                y1: i32::MAX,
            },
            DeviceRect {
                x0: 0,
                y0: 0,
                x1: 2,
                y1: 2,
            },
            Color::rgb(1, 2, 3),
            Some(Color::rgb(4, 5, 6)),
            i32::MAX,
            i32::MAX,
            255,
        );
        assert_eq!(frame.pixels.len(), 16);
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
    fn styled_bitmap_text_quantizes_size_and_weight_deterministically() {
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
                        rect: Rect::new(0.0, 0.0, 64.0, 32.0),
                        content: Content::StyledGlyphBlocks {
                            text: "A".to_string(),
                            color: Color::rgb(255, 255, 255),
                            font_size: 24.0,
                            font_weight: 700,
                            role: TextRole::Text,
                        },
                    }),
            )
            .unwrap();

        let frame = HeadlessBackend::new().render(&scene, 64, 32);
        // 24 / seven source rows rounds to three vertical pixels, while the
        // admitted 0.5em advance uses two horizontal pixels per source block.
        // Bold adds one deterministic horizontal pixel.
        assert_eq!(pixel(&frame, 2, 0), [255, 255, 255, 255]);
        assert_eq!(pixel(&frame, 2, 3), [255, 255, 255, 255]); // bold extension
        assert_eq!(pixel(&frame, 3, 3), [0, 0, 0, 255]);
    }

    fn styled_text_scene(font_size: f32, font_weight: u16) -> Scene {
        styled_text_scene_with_role(font_size, font_weight, TextRole::Text)
    }

    fn styled_text_scene_with_role(font_size: f32, font_weight: u16, role: TextRole) -> Scene {
        let mut scene = Scene::new();
        scene
            .apply(
                &Transaction::new()
                    .push(Op::CreateSurface {
                        surface: SurfaceId(1),
                        rect: Rect::new(0.0, 0.0, 160.0, 64.0),
                    })
                    .push(Op::CreateLayer {
                        surface: SurfaceId(1),
                        layer: LayerId(1),
                        rect: Rect::new(4.0, 4.0, 152.0, 56.0),
                        content: Content::StyledGlyphBlocks {
                            text: "Expose".to_string(),
                            color: Color::rgb(255, 255, 255),
                            font_size,
                            font_weight,
                            role,
                        },
                    }),
            )
            .unwrap();
        scene
    }

    fn non_black_pixels(frame: &Frame) -> usize {
        frame
            .pixels
            .chunks_exact(4)
            .filter(|pixel| pixel[0] != 0 || pixel[1] != 0 || pixel[2] != 0)
            .count()
    }

    // @ref LLP 0006#font-loading-and-fallback — with no display face embedded, display means heavier Sans
    #[test]
    fn display_text_renders_as_semibold_sans_until_a_display_face_is_embedded() {
        let render = |weight, role| {
            HeadlessBackend::with_text_rasterizer(TextRasterizer::ExposureSans).render(
                &styled_text_scene_with_role(28.0, weight, role),
                160,
                64,
            )
        };
        let display = render(400, TextRole::Display);
        assert_eq!(display, render(600, TextRole::Text));
        assert_ne!(display, render(400, TextRole::Text));
        assert_eq!(render(700, TextRole::Display), render(700, TextRole::Text));
    }

    #[test]
    fn fixture_text_ignores_the_role() {
        let render = |role| {
            HeadlessBackend::new().render(&styled_text_scene_with_role(24.0, 700, role), 160, 64)
        };
        assert_eq!(render(TextRole::Display), render(TextRole::Text));
    }

    #[test]
    fn default_and_explicit_fixture_modes_are_byte_identical() {
        let scene = styled_text_scene(24.0, 700);
        let default = HeadlessBackend::new().render(&scene, 160, 64);
        let explicit = HeadlessBackend::with_text_rasterizer(TextRasterizer::Fixture5x7)
            .render(&scene, 160, 64);
        assert_eq!(default, explicit);
    }

    #[test]
    fn exposure_sans_mode_draws_antialiased_real_glyphs() {
        let scene = styled_text_scene(24.0, 400);
        let fixture = HeadlessBackend::new().render(&scene, 160, 64);
        let real = HeadlessBackend::with_text_rasterizer(TextRasterizer::ExposureSans)
            .render(&scene, 160, 64);
        assert_ne!(fixture, real);
        assert!(real.pixels.chunks_exact(4).any(|pixel| {
            pixel[0] > 0 && pixel[0] < 255 && pixel[0] == pixel[1] && pixel[1] == pixel[2]
        }));
    }

    #[test]
    fn exposure_sans_mode_consumes_size_and_weight() {
        let mut backend = HeadlessBackend::with_text_rasterizer(TextRasterizer::ExposureSans);
        let small_regular = backend.render(&styled_text_scene(12.0, 400), 160, 64);
        let large_regular = backend.render(&styled_text_scene(24.0, 400), 160, 64);
        let large_bold = backend.render(&styled_text_scene(24.0, 700), 160, 64);
        assert!(non_black_pixels(&large_regular) > non_black_pixels(&small_regular));
        assert_ne!(large_regular, large_bold);
        assert!(non_black_pixels(&large_bold) > non_black_pixels(&large_regular));
    }

    #[test]
    fn real_text_scale_and_fractional_translation_reach_the_device_rasterizer() {
        fn scene(scale: f32) -> Scene {
            // 7px at 2x and 14px at 1x both select the text optical design.
            let mut scene = Scene::new();
            scene
                .apply(
                    &Transaction::new()
                        .push(Op::CreateSurface {
                            surface: SurfaceId(1),
                            rect: Rect::new(0.0, 0.0, 320.0, 128.0),
                        })
                        .push(Op::CreateLayer {
                            surface: SurfaceId(1),
                            layer: LayerId(1),
                            rect: Rect::new(
                                8.25 / scale,
                                8.5 / scale,
                                300.0 / scale,
                                100.0 / scale,
                            ),
                            content: Content::StyledGlyphBlocks {
                                text: "AV, office X\u{0301}".to_owned(),
                                color: Color::rgb(200, 210, 220),
                                font_size: 14.0 / scale,
                                font_weight: 500,
                                role: TextRole::Text,
                            },
                        })
                        .push(Op::SetTransform {
                            layer: LayerId(1),
                            transform: Transform {
                                sx: scale,
                                sy: scale,
                                tx: 0.0,
                                ty: 0.0,
                            },
                        })
                        .push(Op::SetOpacity {
                            layer: LayerId(1),
                            opacity: 0.75,
                        }),
                )
                .unwrap();
            scene
        }
        let mut backend = HeadlessBackend::with_text_rasterizer(TextRasterizer::ExposureSans);
        let native = backend.render(&scene(1.0), 320, 128);
        assert!(non_black_pixels(&native) > 0);
        assert_eq!(native, backend.render(&scene(2.0), 320, 128));
    }

    #[test]
    fn app_text_uses_shaped_positions_at_the_actual_compositor() {
        fn scene(parts: &[(&str, f32)]) -> Scene {
            let mut transaction = Transaction::new().push(Op::CreateSurface {
                surface: SurfaceId(1),
                rect: Rect::new(0.0, 0.0, 240.0, 100.0),
            });
            for (index, (text, x)) in parts.iter().enumerate() {
                transaction = transaction.push(Op::CreateLayer {
                    surface: SurfaceId(1),
                    layer: LayerId(index as u64 + 1),
                    rect: Rect::new(4.0 + x, 4.0, 232.0 - x, 92.0),
                    content: Content::StyledGlyphBlocks {
                        text: text.to_string(),
                        color: Color::rgb(255, 255, 255),
                        font_size: 48.0,
                        font_weight: 400,
                        role: TextRole::Text,
                    },
                });
            }
            let mut scene = Scene::new();
            scene.apply(&transaction).unwrap();
            scene
        }
        let faces = exposure_sans::FontFaces::new();
        let run = faces.run(48.0, 400);
        let kerned_x = run.shape("AV").glyphs[1].x;
        let unkerned_x = run.shape("A").advance;
        assert!(kerned_x < unkerned_x);
        let mut backend = HeadlessBackend::with_text_rasterizer(TextRasterizer::ExposureSans);
        let together = backend.render(&scene(&[("AV", 0.0)]), 240, 100);
        let positioned = backend.render(&scene(&[("A", 0.0), ("V", kerned_x)]), 240, 100);
        let unkerned = backend.render(&scene(&[("A", 0.0), ("V", unkerned_x)]), 240, 100);
        assert_eq!(together, positioned);
        assert_ne!(together, unkerned);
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
