//! Runtime-font specimen rendering through the shipping outline scan converter.
//!
//! @ref LLP 0160#the-specimen-harness — font tuning must use the rasterizer Expose ships.
//! @ref LLP 0164#part-3--harness — Exciting specimens use this deterministic path.

use std::error::Error;
use std::fmt;

use expose_scene::Color;
use ttf_parser::{Face, Tag};

use crate::exposure_sans::{FontRun, RasterizedGlyph};
pub use crate::pixel_fit::FitMode;

/// The requested text/background polarity for an RGB specimen.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Polarity {
    Dark,
    Light,
}

/// Fractional device-pixel translation applied to outlines before rasterization.
/// Each coordinate must be finite and in [0, 1); zero preserves the usual origin.
#[derive(Clone, Copy, Debug, Default, PartialEq)]
pub struct OriginOffset {
    pub x_px: f32,
    pub y_px: f32,
}

impl OriginOffset {
    fn validate(self) -> Result<(), HarnessError> {
        for (name, value) in [("origin_x_px", self.x_px), ("origin_y_px", self.y_px)] {
            if !value.is_finite() || !(0.0..1.0).contains(&value) {
                return Err(HarnessError::new(format!(
                    "{name} must be finite and in [0, 1)"
                )));
            }
        }
        Ok(())
    }
}

/// An owned 8-bit coverage mask in row-major order.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct CoverageBitmap {
    pub width: u32,
    pub height: u32,
    pub pixels: Vec<u8>,
}

/// An owned RGB8 image in row-major order.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct RgbBitmap {
    pub width: u32,
    pub height: u32,
    pub pixels: Vec<u8>,
}

/// A clear, dependency-free error from parsing or rasterizing a harness job.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct HarnessError(String);

impl HarnessError {
    fn new(message: impl Into<String>) -> Self {
        Self(message.into())
    }
}

impl fmt::Display for HarnessError {
    fn fmt(&self, formatter: &mut fmt::Formatter<'_>) -> fmt::Result {
        formatter.write_str(&self.0)
    }
}

impl Error for HarnessError {}

/// One runtime-loaded face. The caller owns the bytes for at least this long.
pub struct RuntimeFont<'data> {
    face: Face<'data>,
    fit: FitMode,
}

impl<'data> RuntimeFont<'data> {
    pub fn from_bytes(bytes: &'data [u8]) -> Result<Self, HarnessError> {
        let face = Face::parse(bytes, 0)
            .map_err(|error| HarnessError::new(format!("could not parse TTF face: {error}")))?;
        Ok(Self {
            face,
            fit: FitMode::Off,
        })
    }

    /// Select small-size fitting for everything this font renders.
    pub fn set_fit(&mut self, fit: FitMode) {
        self.fit = fit;
    }

    /// Test coverage after shaping, so canonically decomposed text can compose.
    pub fn covers_text(&self, text: &str) -> bool {
        FontRun::new(&self.face, 17.0)
            .shape_harness(text)
            .glyphs
            .iter()
            .all(|glyph| glyph.id.0 != 0)
    }

    /// Select the entire display string, with the size floor in logical pixels.
    // @ref LLP 0164#v17-optical-finish-and-portable-latin — incomplete coverage falls back as one string
    pub fn display_or_fallback<'a>(
        &'a self,
        fallback: &'a Self,
        text: &str,
        logical_size_px: f32,
    ) -> &'a Self {
        if logical_size_px.is_finite() && logical_size_px >= 17.0 && self.covers_text(text) {
            self
        } else {
            fallback
        }
    }

    /// Select a variable-font axis for both shaping and rasterization.
    /// Values outside the font's range clamp according to the font table.
    pub fn set_variation(&mut self, tag: [u8; 4], value: f32) -> Result<(), HarnessError> {
        if !value.is_finite()
            || self
                .face
                .set_variation(Tag::from_bytes(&tag), value)
                .is_none()
        {
            return Err(HarnessError::new(
                "axis is missing or its value is not finite",
            ));
        }
        Ok(())
    }

    /// Compose a string exactly like `render_exposure_sans`: ascender baseline,
    /// fractional shaped glyph positions, with coverage computed at those positions.
    pub fn rasterize_text(
        &self,
        text: &str,
        size_px: f32,
        padding_px: u32,
    ) -> Result<CoverageBitmap, HarnessError> {
        self.rasterize_text_tracked(text, size_px, padding_px, 0.0)
    }

    /// `rasterize_text` with tracking between shaped clusters. Combining marks
    /// move with their base, including when the sequence cannot precompose.
    pub fn rasterize_text_tracked(
        &self,
        text: &str,
        size_px: f32,
        padding_px: u32,
        tracking_em: f32,
    ) -> Result<CoverageBitmap, HarnessError> {
        self.rasterize_text_tracked_at(
            text,
            size_px,
            padding_px,
            tracking_em,
            OriginOffset::default(),
        )
    }

    /// `rasterize_text_tracked` at a fractional origin. Translation happens to
    /// outlines, so this samples coverage phases without shifting a finished mask.
    // @ref LLP 0164#part-4--gates — counter survival is checked across pixel phases
    pub fn rasterize_text_tracked_at(
        &self,
        text: &str,
        size_px: f32,
        padding_px: u32,
        tracking_em: f32,
        origin: OriginOffset,
    ) -> Result<CoverageBitmap, HarnessError> {
        let layout = self.layout_text(text, size_px, padding_px, tracking_em, origin)?;
        let mut pixels = vec![0u8; layout.pixel_count()?];
        layout.for_each_coverage(|pixel, coverage| {
            let inverse = 255 - u32::from(coverage);
            pixels[pixel] =
                (u32::from(coverage) + (u32::from(pixels[pixel]) * inverse + 127) / 255) as u8;
        });
        Ok(CoverageBitmap {
            width: layout.width,
            height: layout.height,
            pixels,
        })
    }

    pub fn render_rgb(
        &self,
        text: &str,
        size_px: f32,
        padding_px: u32,
        polarity: Polarity,
    ) -> Result<RgbBitmap, HarnessError> {
        self.render_rgb_tracked(text, size_px, padding_px, polarity, 0.0)
    }

    /// `render_rgb` with letter tracking (see `rasterize_text_tracked`).
    pub fn render_rgb_tracked(
        &self,
        text: &str,
        size_px: f32,
        padding_px: u32,
        polarity: Polarity,
        tracking_em: f32,
    ) -> Result<RgbBitmap, HarnessError> {
        self.render_rgb_tracked_at(
            text,
            size_px,
            padding_px,
            polarity,
            tracking_em,
            OriginOffset::default(),
        )
    }

    /// `render_rgb_tracked` at a fractional origin (see `rasterize_text_tracked_at`).
    pub fn render_rgb_tracked_at(
        &self,
        text: &str,
        size_px: f32,
        padding_px: u32,
        polarity: Polarity,
        tracking_em: f32,
        origin: OriginOffset,
    ) -> Result<RgbBitmap, HarnessError> {
        let layout = self.layout_text(text, size_px, padding_px, tracking_em, origin)?;
        let (background, foreground) = polarity_colors(polarity);
        let mut pixels = vec![
            background;
            layout.pixel_count()?.checked_mul(3).ok_or_else(|| {
                HarnessError::new("rendered RGB specimen is too large")
            })?
        ];
        layout.for_each_coverage(|pixel, coverage| {
            let offset = pixel * 3;
            let mut rgba = [pixels[offset], pixels[offset + 1], pixels[offset + 2], 255];
            crate::blend_linear_text_pixel(&mut rgba, foreground, u32::from(coverage));
            pixels[offset..offset + 3].copy_from_slice(&rgba[..3]);
        });
        Ok(RgbBitmap {
            width: layout.width,
            height: layout.height,
            pixels,
        })
    }

    fn layout_text(
        &self,
        text: &str,
        size_px: f32,
        padding_px: u32,
        tracking_em: f32,
        origin: OriginOffset,
    ) -> Result<TextLayout, HarnessError> {
        if !size_px.is_finite() || size_px <= 0.0 {
            return Err(HarnessError::new(
                "size_px must be a finite positive number",
            ));
        }
        if !tracking_em.is_finite() {
            return Err(HarnessError::new("tracking_em must be a finite number"));
        }
        origin.validate()?;
        let tracking_px = tracking_em * size_px;

        let run = FontRun::new(&self.face, size_px).with_fit(self.fit);
        let baseline = run.ascender();
        let nominal_bottom = (run.ascender() - run.descender()).round() as i32;
        let shaped = run.shape_harness(text);
        let mut glyphs = Vec::with_capacity(shaped.glyphs.len());
        let mut min_x = 0i32;
        let mut min_y = 0i32;
        let mut max_x = 0i32;
        let mut max_y = nominal_bottom
            .max(0)
            .saturating_add(origin.y_px.ceil() as i32);
        // @ref LLP 0164#v17-optical-finish-and-portable-latin — marks never acquire independent tracking
        let tracked_gaps = shaped.glyphs.last().map_or(0, |glyph| glyph.cluster) as f32;
        let tracked_advance = (shaped.advance + tracked_gaps * tracking_px).max(0.0);

        for positioned in shaped.glyphs {
            let shifted_x = positioned.x + positioned.cluster as f32 * tracking_px + origin.x_px;
            let glyph = run.rasterize_glyph_at(
                positioned.id,
                shifted_x,
                baseline + positioned.y + origin.y_px,
            );
            let glyph_x = glyph.left;
            let glyph_y = glyph.top;
            let glyph_right = glyph_x.saturating_add(glyph.width as i32);
            let glyph_bottom = glyph_y.saturating_add(glyph.height as i32);
            min_x = min_x.min(glyph_x);
            min_y = min_y.min(glyph_y);
            max_x = max_x.max(glyph_right);
            max_y = max_y.max(glyph_bottom);
            glyphs.push((glyph_x, glyph_y, glyph));
        }
        max_x = max_x.max((tracked_advance + origin.x_px).ceil() as i32);

        let padding = i64::from(padding_px);
        let width = i64::from(max_x) - i64::from(min_x) + padding * 2;
        let height = i64::from(max_y) - i64::from(min_y) + padding * 2;
        let width = u32::try_from(width)
            .map_err(|_| HarnessError::new("rendered specimen width is out of range"))?;
        let height = u32::try_from(height)
            .map_err(|_| HarnessError::new("rendered specimen height is out of range"))?;
        if width == 0 || height == 0 {
            return Err(HarnessError::new("rendered specimen has zero dimensions"));
        }
        let origin_x = padding - i64::from(min_x);
        let origin_y = padding - i64::from(min_y);
        Ok(TextLayout {
            width,
            height,
            glyphs,
            origin_x,
            origin_y,
        })
    }
}

/// Exciting's size-dependent tracking, in em: zero through 24 px, a linear
/// ramp to −0.03 em at 64 px, and −0.03 em above that. Non-finite or
/// non-positive sizes get zero.
///
/// The size is the **logical** text size (density-independent pixels), the
/// same quantity that selects Exposure Sans's optical size. A 17px button
/// must track identically at 1x and 3x; passing device pixels would tighten
/// it on phones only.
// @ref LLP 0159#what-to-fix — spacing for antialiasing was set at the 17px floor; display sizes claw tightness back via tracking
// @ref LLP 0006#interim-cpu-text-shaping — keyed to logical size, like opsz
pub fn display_tracking_em(logical_size_px: f32) -> f32 {
    const RAMP_START_PX: f32 = 24.0;
    const RAMP_END_PX: f32 = 64.0;
    const DISPLAY_TRACKING_EM: f32 = -0.03;
    if !logical_size_px.is_finite() || logical_size_px <= 0.0 {
        return 0.0;
    }
    let position =
        ((logical_size_px - RAMP_START_PX) / (RAMP_END_PX - RAMP_START_PX)).clamp(0.0, 1.0);
    position * DISPLAY_TRACKING_EM
}

struct TextLayout {
    width: u32,
    height: u32,
    glyphs: Vec<(i32, i32, RasterizedGlyph)>,
    origin_x: i64,
    origin_y: i64,
}

impl TextLayout {
    fn pixel_count(&self) -> Result<usize, HarnessError> {
        usize::try_from(self.width)
            .ok()
            .and_then(|width| {
                usize::try_from(self.height)
                    .ok()
                    .and_then(|height| width.checked_mul(height))
            })
            .ok_or_else(|| HarnessError::new("rendered specimen is too large"))
    }

    fn for_each_coverage(&self, mut visit: impl FnMut(usize, u8)) {
        let destination_width = self.width as usize;
        for (glyph_x, glyph_y, glyph) in &self.glyphs {
            let glyph_x = self.origin_x + i64::from(*glyph_x);
            let glyph_y = self.origin_y + i64::from(*glyph_y);
            for y in 0..glyph.height {
                for x in 0..glyph.width {
                    let coverage = glyph.coverage[y * glyph.width + x];
                    if coverage == 0 {
                        continue;
                    }
                    let destination_x = usize::try_from(glyph_x + x as i64)
                        .expect("computed glyph x must remain inside the specimen");
                    let destination_y = usize::try_from(glyph_y + y as i64)
                        .expect("computed glyph y must remain inside the specimen");
                    visit(destination_y * destination_width + destination_x, coverage);
                }
            }
        }
    }
}

/// Blend a coverage mask using the compositor's shipping text coverage math.
pub fn blend_coverage(coverage: &CoverageBitmap, polarity: Polarity) -> RgbBitmap {
    let (background, foreground) = polarity_colors(polarity);
    let mut pixels = Vec::with_capacity(coverage.pixels.len() * 3);
    for alpha in &coverage.pixels {
        let mut pixel = [background, background, background, 255];
        crate::blend_linear_text_pixel(&mut pixel, foreground, u32::from(*alpha));
        pixels.extend_from_slice(&pixel[..3]);
    }
    RgbBitmap {
        width: coverage.width,
        height: coverage.height,
        pixels,
    }
}

fn polarity_colors(polarity: Polarity) -> (u8, Color) {
    match polarity {
        Polarity::Dark => (0xff, Color::rgb(0, 0, 0)),
        Polarity::Light => (0x00, Color::rgb(255, 255, 255)),
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    const FIXTURE: &[u8] = include_bytes!("../fonts/ExposureSans-Regular.ttf");

    #[test]
    fn runtime_fixture_has_stable_dimensions_and_real_coverage() {
        let font = RuntimeFont::from_bytes(FIXTURE).unwrap();
        let bitmap = font.rasterize_text("HOOnnoOH", 20.0, 8).unwrap();
        // The fractional final advance is enclosed, not rounded down.
        assert_eq!((bitmap.width, bitmap.height), (128, 40));
        assert!(bitmap.pixels.contains(&255));
        assert!(bitmap
            .pixels
            .iter()
            .any(|coverage| (1..255).contains(coverage)));
    }

    #[test]
    fn display_tracking_ramp_is_flat_below_24px_and_saturates_at_64px() {
        assert_eq!(display_tracking_em(17.0), 0.0);
        assert_eq!(display_tracking_em(24.0), 0.0);
        assert!((display_tracking_em(44.0) - -0.015).abs() < 1e-6);
        assert!((display_tracking_em(64.0) - -0.03).abs() < 1e-6);
        assert!((display_tracking_em(96.0) - -0.03).abs() < 1e-6);
        assert_eq!(display_tracking_em(f32::NAN), 0.0);
        assert_eq!(display_tracking_em(0.0), 0.0);
        assert_eq!(display_tracking_em(-5.0), 0.0);
    }

    #[test]
    fn tracking_shifts_glyphs_cumulatively_and_zero_tracking_is_identity() {
        let font = RuntimeFont::from_bytes(FIXTURE).unwrap();
        let plain = font.rasterize_text("HOOnnoOH", 20.0, 8).unwrap();
        assert_eq!(
            font.rasterize_text_tracked("HOOnnoOH", 20.0, 8, 0.0)
                .unwrap(),
            plain
        );
        // 8 glyphs, 7 gaps, +0.1 em at 20 px = +14 px of advance.
        let loose = font
            .rasterize_text_tracked("HOOnnoOH", 20.0, 8, 0.1)
            .unwrap();
        assert_eq!(loose.width, plain.width + 14);
        let tight = font
            .rasterize_text_tracked("HOOnnoOH", 20.0, 8, -0.05)
            .unwrap();
        assert_eq!(tight.width, plain.width - 7);
        assert!(font
            .rasterize_text_tracked("HOOnnoOH", 20.0, 8, f32::NAN)
            .is_err());
        assert_eq!(
            font.render_rgb_tracked("HO", 20.0, 8, Polarity::Dark, 0.0)
                .unwrap(),
            font.render_rgb("HO", 20.0, 8, Polarity::Dark).unwrap()
        );
    }

    #[test]
    fn tracking_preserves_an_uncomposed_mark_cluster() {
        let font =
            RuntimeFont::from_bytes(include_bytes!("../fonts/ExposureSansVariable.ttf")).unwrap();
        let text = "X\u{0301}";
        let shaped = FontRun::new(&font.face, 64.0).shape_harness(text);
        assert_eq!(
            shaped.glyphs.len(),
            2,
            "fixture must retain a separate mark"
        );
        assert!(shaped.glyphs.iter().all(|glyph| glyph.cluster == 0));
        let plain = font.rasterize_text(text, 64.0, 8).unwrap();
        for tracking in [-0.03, 0.1] {
            assert_eq!(
                font.rasterize_text_tracked(text, 64.0, 8, tracking)
                    .unwrap(),
                plain
            );
        }
        assert_eq!(
            font.rasterize_text_tracked("école", 64.0, 8, -0.03)
                .unwrap(),
            font.rasterize_text_tracked("e\u{0301}cole", 64.0, 8, -0.03)
                .unwrap(),
        );
    }

    #[test]
    fn exciting_v17_tracks_attached_mark_stacks_as_one_cluster() {
        let font = RuntimeFont::from_bytes(include_bytes!(
            "../../../fonts/exciting/handoff/Exciting-Black-v17.ttf"
        ))
        .unwrap();
        let text = "X\u{0301}\u{0304}";
        assert!(font.covers_text(text));
        let shaped = FontRun::new(&font.face, 64.0).shape_harness(text);
        assert_eq!(shaped.glyphs.len(), 3);
        assert!(shaped.glyphs.iter().all(|glyph| glyph.cluster == 0));
        assert_eq!(
            font.rasterize_text(text, 64.0, 8).unwrap(),
            font.rasterize_text_tracked(text, 64.0, 8, -0.03).unwrap()
        );
    }

    #[test]
    fn display_selection_checks_shaped_whole_string_and_logical_size() {
        let display = RuntimeFont::from_bytes(include_bytes!(
            "../../../fonts/exciting/handoff/Exciting-Black-v16.ttf"
        ))
        .unwrap();
        let fallback =
            RuntimeFont::from_bytes(include_bytes!("../fonts/ExposureSansVariable.ttf")).unwrap();
        assert!(display.covers_text("Expose\u{0301}"));
        assert!(!display.covers_text("Chào mừng"));
        assert!(std::ptr::eq(
            display.display_or_fallback(&fallback, "Exposé", 17.0),
            &display
        ));
        for (text, size) in [("Chào mừng", 32.0), ("Exposé", 16.99), ("Exposé", f32::NAN)] {
            assert!(std::ptr::eq(
                display.display_or_fallback(&fallback, text, size),
                &fallback
            ));
        }
    }

    #[test]
    fn origin_phases_change_coverage_in_both_axes_and_zero_is_identity() {
        let font = RuntimeFont::from_bytes(FIXTURE).unwrap();
        let plain = font.rasterize_text("eon", 17.0, 8).unwrap();
        assert_eq!(
            font.rasterize_text_tracked_at("eon", 17.0, 8, 0.0, OriginOffset::default())
                .unwrap(),
            plain
        );
        // Comparing the distribution of nonzero coverage excludes differences
        // caused only by canvas sizing or moving an already-rasterized mask.
        let ink_distribution = |bitmap: &CoverageBitmap| {
            let mut values: Vec<u8> = bitmap.pixels.iter().copied().filter(|v| *v != 0).collect();
            values.sort_unstable();
            values
        };
        let plain_ink = ink_distribution(&plain);
        for origin in [
            OriginOffset {
                x_px: 0.25,
                y_px: 0.0,
            },
            OriginOffset {
                x_px: 0.0,
                y_px: 0.25,
            },
        ] {
            let phased = font
                .rasterize_text_tracked_at("eon", 17.0, 8, 0.0, origin)
                .unwrap();
            assert_ne!(ink_distribution(&phased), plain_ink, "{origin:?}");
        }
    }

    #[test]
    fn fractional_origins_reject_nonfinite_or_out_of_phase_values() {
        let font = RuntimeFont::from_bytes(FIXTURE).unwrap();
        for value in [f32::NAN, f32::INFINITY, f32::NEG_INFINITY, -0.25, 1.0, 1.25] {
            for origin in [
                OriginOffset {
                    x_px: value,
                    y_px: 0.0,
                },
                OriginOffset {
                    x_px: 0.0,
                    y_px: value,
                },
            ] {
                assert!(font
                    .rasterize_text_tracked_at("e", 17.0, 8, 0.0, origin)
                    .is_err());
                assert!(font
                    .render_rgb_tracked_at("e", 17.0, 8, Polarity::Dark, 0.0, origin)
                    .is_err());
            }
        }
    }

    #[test]
    fn runtime_specimen_uses_kerning_and_composes_decomposed_accents() {
        let bytes = include_bytes!("../../../fonts/exciting/handoff/Exciting-Regular-v11.ttf");
        let font = RuntimeFont::from_bytes(bytes).unwrap();
        let advance: u16 = ['A', 'V']
            .iter()
            .map(|c| {
                font.face
                    .glyph_hor_advance(font.face.glyph_index(*c).unwrap())
                    .unwrap()
            })
            .sum();
        let bitmap = font.rasterize_text("AV", 100.0, 8).unwrap();
        assert_eq!(
            bitmap.width,
            ((f32::from(advance) - 45.0) * 0.1).ceil() as u32 + 16
        );
        assert_eq!(
            font.rasterize_text("Exposé", 48.0, 8).unwrap(),
            font.rasterize_text("Expose\u{0301}", 48.0, 8).unwrap()
        );
    }

    #[test]
    fn variable_specimen_matches_the_product_compositor() {
        use crate::{HeadlessBackend, TextRasterizer};
        use expose_scene::backend::RenderBackend;
        use expose_scene::{Content, LayerId, Op, Rect, Scene, SurfaceId, TextRole, Transaction};

        let mut font =
            RuntimeFont::from_bytes(include_bytes!("../fonts/ExposureSansVariable.ttf")).unwrap();
        font.set_variation(*b"wght", 500.0).unwrap();
        font.set_variation(*b"opsz", 14.0).unwrap();
        // The product fits small text by default; the harness must reproduce it exactly.
        font.set_fit(FitMode::from_env());
        // The app clips accent overhang at its nominal text rectangle while
        // specimens expand to retain it. Keep that existing default-origin
        // comparison, and use in-box text when translating the clip boundary.
        for (text, origin) in [
            ("AV, office X\u{0301}", OriginOffset::default()),
            (
                "AV, office",
                OriginOffset {
                    x_px: 0.25,
                    y_px: 0.0,
                },
            ),
            (
                "AV, office",
                OriginOffset {
                    x_px: 0.0,
                    y_px: 0.5,
                },
            ),
            (
                "AV, office",
                OriginOffset {
                    x_px: 0.75,
                    y_px: 0.75,
                },
            ),
        ] {
            let specimen = font
                .render_rgb_tracked_at(text, 14.0, 8, Polarity::Light, 0.0, origin)
                .unwrap();
            let mut scene = Scene::new();
            scene
                .apply(
                    &Transaction::new()
                        .push(Op::CreateSurface {
                            surface: SurfaceId(1),
                            rect: Rect::new(
                                0.0,
                                0.0,
                                specimen.width as f32,
                                specimen.height as f32,
                            ),
                        })
                        .push(Op::CreateLayer {
                            surface: SurfaceId(1),
                            layer: LayerId(1),
                            rect: Rect::new(
                                8.0 + origin.x_px,
                                8.0 + origin.y_px,
                                specimen.width as f32 - 8.0,
                                specimen.height as f32 - 8.0,
                            ),
                            content: Content::StyledGlyphBlocks {
                                text: text.to_owned(),
                                color: Color::rgb(255, 255, 255),
                                font_size: 14.0,
                                font_weight: 500,
                                role: TextRole::Text,
                            },
                        }),
                )
                .unwrap();
            let frame = HeadlessBackend::with_text_rasterizer(TextRasterizer::ExposureSans).render(
                &scene,
                specimen.width,
                specimen.height,
            );
            let rgb: Vec<u8> = frame
                .pixels
                .chunks_exact(4)
                .flat_map(|p| p[..3].iter().copied())
                .collect();
            assert!(rgb == specimen.pixels, "{text:?} at {origin:?}");
        }
    }
}
