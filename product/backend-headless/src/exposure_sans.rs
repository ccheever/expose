//! Interim Exposure Sans outline rasterization for LLP 0157 rung 2.
//!
//! Rustybuzz shapes each text run before the existing CPU scan converter
//! rasterizes its glyphs. Small text is fitted vertically first (see
//! `pixel_fit`); TrueType hint programs are never run. GPOS kerning,
//! substitutions, and mark offsets share one positioning path with the font
//! specimen harness. This is still an interim stack: paragraph bidi/script
//! itemization, font fallback, and line breaking remain separate.
//!
//! Exposure Sans is a modified version of Inter (<https://github.com/rsms/inter>),
//! copyright (c) 2016 The Inter Project Authors, created by Rasmus Andersson and
//! contributors and used under the SIL Open Font License 1.1. The outlines this
//! module rasterizes are Inter's design. The license ships as
//! `fonts/OFL.txt` next to the embedded binaries and must travel with them.
//!
//! @ref LLP 0157#2-real-text — CPU glyphs make the rung independently visible.
//! @ref LLP 0006#rendering-configuration — grayscale AA, no subpixel AA, and
//! slight (vertical-only) fitting for small text rather than full grid fitting.
//! @ref LLP 0092#decision — Exposure Sans is Expose's system UI face.
//! @ref LLP 0158#required-surfaces — embedding a face obliges crediting Inter.
//! @ref LLP 0006#interim-cpu-text-shaping — shape runs before rasterizing their positioned glyphs

use std::cmp::Ordering;

use expose_scene::{TextRole, Transform};
use ttf_parser::{Face, GlyphId, OutlineBuilder, Tag};

use crate::pixel_fit::{self, FitMode, RecordedOutline, VerticalFit, Zones};
use crate::DeviceRect;

// @ref LLP 0158#required-surfaces — these bytes carry Inter's design; OFL.txt ships beside them
// @ref LLP 0092#v2-working-baseline — embed the owner's V2 baseline, preserving V1 separately.
const VARIABLE_BYTES: &[u8] = include_bytes!("../fonts/ExposureSansVariable.ttf");

pub(crate) const EMBEDDED_BYTES: usize = VARIABLE_BYTES.len();

// @ref LLP 0006#font-loading-and-fallback — a display string that falls back stays display-weight
/// The least weight a display string falls back to. Lilt's Semibold and Bold
/// are drawn to Exposure Sans Semibold's and Bold's colour, so the requested
/// weight means the same darkness in either face.
const DISPLAY_FALLBACK_MIN_WEIGHT: u16 = 600;

const SUBPIXEL_SAMPLES: i32 = 8;
const MAX_FONT_SIZE: f32 = 256.0;
const CURVE_SEGMENT_LENGTH: f32 = 0.25;
const MAX_CURVE_STEPS: usize = 64;

pub(crate) struct FontFaces {
    variable: Face<'static>,
    /// Display faces by weight. The product embeds none until LLP 0159
    /// selects one, so every display string takes the text face.
    display: Vec<(u16, Face<'static>)>,
    fit: FitMode,
    #[cfg(feature = "font-harness")]
    study_weights: Vec<(u16, Face<'static>)>,
}

impl FontFaces {
    #[cfg(feature = "font-harness")]
    pub(crate) fn from_bytes(bytes: &'static [u8]) -> Result<Self, ttf_parser::FaceParsingError> {
        Ok(Self {
            variable: Face::parse(bytes, 0)?,
            display: Vec::new(),
            fit: FitMode::Off,
            study_weights: Vec::new(),
        })
    }

    #[cfg(feature = "font-harness")]
    pub(crate) fn from_weight_files(
        regular: &'static [u8],
        weights: &[(u16, &'static [u8])],
    ) -> Result<Self, ttf_parser::FaceParsingError> {
        let mut faces = Self::from_bytes(regular)?;
        faces.study_weights.push((400, Face::parse(regular, 0)?));
        for (weight, bytes) in weights {
            faces.study_weights.push((*weight, Face::parse(bytes, 0)?));
        }
        Ok(faces)
    }

    pub(crate) fn new() -> Self {
        Self {
            variable: Face::parse(VARIABLE_BYTES, 0)
                .expect("embedded Exposure Sans Variable must remain a valid TTF"),
            display: Vec::new(),
            fit: FitMode::from_env(),
            #[cfg(feature = "font-harness")]
            study_weights: Vec::new(),
        }
    }

    /// Add a display face at `weight` (tests and font tooling; the product
    /// embeds no display face yet).
    #[cfg(any(test, feature = "font-harness"))]
    pub(crate) fn with_display(
        mut self,
        weight: u16,
        bytes: &'static [u8],
    ) -> Result<Self, ttf_parser::FaceParsingError> {
        self.display.push((weight, Face::parse(bytes, 0)?));
        Ok(self)
    }

    /// The run for one string in `role`.
    ///
    /// A display string is set in the display face nearest its weight only
    /// when that face covers all of it. Otherwise the whole string is set in
    /// the text face, at no less than Semibold. The choice is made once for
    /// the string, so faces never switch mid-word.
    // @ref LLP 0006#font-loading-and-fallback — decide per string, never per glyph
    // @ref LLP 0159#coverage-and-whole-string-fallback — "Chào mừng" has à in Lilt but not ừ
    pub(crate) fn run_for(
        &self,
        role: TextRole,
        text: &str,
        font_size: f32,
        font_weight: u16,
    ) -> FontRun<'static> {
        if role == TextRole::Display {
            let nearest = self
                .display
                .iter()
                .min_by_key(|(weight, _)| weight.abs_diff(font_weight));
            if let Some((_, face)) = nearest.filter(|(_, face)| covers(face, text)) {
                let mut run = FontRun::new(face, font_size);
                // A static display face has no axes; a variable one takes the weight.
                run.face.set_variation(
                    Tag::from_bytes(b"wght"),
                    f32::from(font_weight.clamp(100, 900)),
                );
                return run.with_fit(self.fit);
            }
            return self.run(font_size, font_weight.max(DISPLAY_FALLBACK_MIN_WEIGHT));
        }
        self.run(font_size, font_weight)
    }

    pub(crate) fn run(&self, font_size: f32, font_weight: u16) -> FontRun<'static> {
        let face = &self.variable;
        // @ref LLP 0092#original-02-optical-masters — static reference families must render their actual weights.
        #[cfg(feature = "font-harness")]
        let face = self
            .study_weights
            .iter()
            .min_by_key(|(weight, _)| weight.abs_diff(font_weight))
            .map_or(face, |(_, face)| face);
        let mut run = FontRun::new(face, font_size);
        // @ref LLP 0092#quiet-ui-comparison — select real weight and optical-size axes when the face provides them.
        run.face.set_variation(
            Tag::from_bytes(b"wght"),
            f32::from(font_weight.clamp(100, 900)),
        );
        // Optical size follows logical text size; device density must not select a display cut.
        let size = run.scale * f32::from(run.face.units_per_em());
        // @ref LLP 0092#v4-refinement-candidate — V4 adds an 11px caption master.
        // The font parser clamps to the selected face's declared axis range:
        // V1–V3 still resolve below 14 to 14; V4 can use its 11–14 interval.
        run.face.set_variation(Tag::from_bytes(b"opsz"), size);
        run.with_fit(self.fit)
    }
}

/// Whether `face` sets every character of `text`. The string is shaped
/// first, so a decomposed accent counts when it composes to a glyph the face
/// has; this is the normalization the run itself applies.
fn covers(face: &Face<'_>, text: &str) -> bool {
    let face = rustybuzz::Face::from_face(face.clone());
    let mut buffer = rustybuzz::UnicodeBuffer::new();
    buffer.push_str(text);
    buffer.guess_segment_properties();
    rustybuzz::shape(&face, &[], buffer)
        .glyph_infos()
        .iter()
        .all(|info| info.glyph_id != 0)
}

pub(crate) struct FontRun<'data> {
    face: Face<'data>,
    scale: f32,
    fit: FitMode,
    zones: Option<Zones>,
}

#[derive(Debug, PartialEq)]
pub(crate) struct PositionedGlyph {
    pub(crate) id: GlyphId,
    /// Visual cluster ordinal: a base and its combining marks share tracking.
    pub(crate) cluster: usize,
    pub(crate) x: f32,
    pub(crate) y: f32,
}

#[derive(Debug, PartialEq)]
pub(crate) struct ShapedRun {
    pub(crate) glyphs: Vec<PositionedGlyph>,
    pub(crate) advance: f32,
}

impl<'data> FontRun<'data> {
    pub(crate) fn new(face: &Face<'data>, font_size: f32) -> Self {
        let font_size = if font_size.is_finite() {
            font_size.clamp(1.0, MAX_FONT_SIZE)
        } else {
            1.0
        };
        let scale = font_size / f32::from(face.units_per_em());
        Self {
            face: face.clone(),
            scale,
            fit: FitMode::Off,
            zones: None,
        }
    }

    /// Select small-size fitting. Zones are measured once, after the run's
    /// variations are set, so they follow the instance being drawn.
    // @ref LLP 0006#rendering-configuration — vertical-only fitting for small device sizes
    pub(crate) fn with_fit(mut self, fit: FitMode) -> Self {
        self.fit = fit;
        self.zones = match fit {
            FitMode::Off => None,
            FitMode::Vertical => Zones::measure(&self.face),
        };
        self
    }

    pub(crate) fn ascender(&self) -> f32 {
        f32::from(self.face.ascender()) * self.scale
    }

    #[cfg(feature = "font-harness")]
    pub(crate) fn descender(&self) -> f32 {
        f32::from(self.face.descender()) * self.scale
    }

    pub(crate) fn shape(&self, text: &str) -> ShapedRun {
        self.shape_text(text, true)
    }

    #[cfg(feature = "font-harness")]
    pub(crate) fn shape_harness(&self, text: &str) -> ShapedRun {
        self.shape_text(text, false)
    }

    fn shape_text(&self, text: &str, replace_missing: bool) -> ShapedRun {
        let face = rustybuzz::Face::from_face(self.face.clone());
        let mut buffer = rustybuzz::UnicodeBuffer::new();
        buffer.push_str(text);
        buffer.guess_segment_properties();
        let buffer = rustybuzz::shape(&face, &[], buffer);
        let mut glyphs = Vec::with_capacity(buffer.len());
        let mut pen_x = 0.0;
        let mut pen_y = 0.0;
        let mut previous_cluster = None;
        let mut cluster = 0;
        for (info, position) in buffer.glyph_infos().iter().zip(buffer.glyph_positions()) {
            if previous_cluster.is_some_and(|previous| previous != info.cluster) {
                cluster += 1;
            }
            previous_cluster = Some(info.cluster);
            let mut id = GlyphId(info.glyph_id as u16);
            let mut advance = position.x_advance as f32;
            // Preserve the app's replacement policy after shaping, so a
            // decomposed accent can first compose to a supported character.
            if id.0 == 0 && replace_missing {
                id = self.glyph_id('\u{fffd}');
                advance = f32::from(self.face.glyph_hor_advance(id).unwrap_or_default());
            }
            glyphs.push(PositionedGlyph {
                id,
                cluster,
                x: (pen_x + position.x_offset as f32) * self.scale,
                // Font coordinates are y-up; canvas coordinates are y-down.
                y: -(pen_y + position.y_offset as f32) * self.scale,
            });
            pen_x += advance;
            pen_y += position.y_advance as f32;
        }
        ShapedRun {
            glyphs,
            advance: pen_x * self.scale,
        }
    }

    #[cfg(test)]
    pub(crate) fn rasterize(&self, character: char) -> RasterizedGlyph {
        self.rasterize_glyph_at(self.glyph_id(character), 0.0, 0.0)
    }

    #[cfg(any(test, feature = "font-harness"))]
    pub(crate) fn rasterize_glyph_at(&self, glyph_id: GlyphId, x: f32, y: f32) -> RasterizedGlyph {
        self.rasterize_glyph_transformed(glyph_id, Transform::translate(x, y), None)
    }

    // @ref LLP 0006#interim-cpu-text-shaping — rasterize at the actual fractional device origin.
    pub(crate) fn rasterize_glyph_transformed(
        &self,
        glyph_id: GlyphId,
        transform: Transform,
        clip: Option<DeviceRect>,
    ) -> RasterizedGlyph {
        let mut outline = EdgeBuilder::new(self.scale, transform);
        if let Some((recorded, fit)) = self.vertical_fit(glyph_id, transform) {
            // The baseline moves to a whole device row; fitted heights are measured from it.
            outline.fit = Some((transform.ty.round(), fit));
            recorded.replay(&mut outline, |y| y);
        } else if self.face.outline_glyph(glyph_id, &mut outline).is_none() {
            return RasterizedGlyph::empty();
        }
        outline.finish();
        let Some(mask) = rasterize_edges(&outline.edges, clip) else {
            return RasterizedGlyph::empty();
        };
        mask
    }

    /// The glyph's recorded outline and vertical fit, when fitting is on and
    /// the glyph is small on the device.
    fn vertical_fit(
        &self,
        glyph_id: GlyphId,
        transform: Transform,
    ) -> Option<(RecordedOutline, VerticalFit)> {
        let zones = self.zones.as_ref()?;
        let pixels_per_unit = self.scale * transform.sy;
        let ppem = pixels_per_unit * f32::from(self.face.units_per_em());
        if !(pixels_per_unit > 0.0 && ppem < pixel_fit::FIT_MAX_PPEM) {
            return None;
        }
        let mut recorded = RecordedOutline::default();
        self.face.outline_glyph(glyph_id, &mut recorded)?;
        let fit = pixel_fit::fit(&recorded, zones, pixels_per_unit);
        Some((recorded, fit))
    }

    fn glyph_id(&self, character: char) -> GlyphId {
        self.face
            .glyph_index(character)
            .or_else(|| self.face.glyph_index('\u{fffd}'))
            .or_else(|| self.face.glyph_index('?'))
            .unwrap_or(GlyphId(0))
    }
}

pub(crate) struct RasterizedGlyph {
    pub(crate) left: i32,
    pub(crate) top: i32,
    pub(crate) width: usize,
    pub(crate) height: usize,
    pub(crate) coverage: Vec<u8>,
}

impl RasterizedGlyph {
    fn empty() -> Self {
        Self {
            left: 0,
            top: 0,
            width: 0,
            height: 0,
            coverage: Vec::new(),
        }
    }
}

#[derive(Clone, Copy, Debug)]
struct Point {
    x: f32,
    y: f32,
}

impl Point {
    fn distance(self, other: Self) -> f32 {
        (self.x - other.x).hypot(self.y - other.y)
    }
}

#[derive(Clone, Copy, Debug)]
struct Edge {
    from: Point,
    to: Point,
}

struct EdgeBuilder {
    scale: f32,
    transform: Transform,
    /// Baseline row and vertical fit for small text; `None` draws as designed.
    fit: Option<(f32, VerticalFit)>,
    start: Option<Point>,
    current: Option<Point>,
    edges: Vec<Edge>,
}

impl EdgeBuilder {
    fn new(scale: f32, transform: Transform) -> Self {
        Self {
            scale,
            transform,
            fit: None,
            start: None,
            current: None,
            edges: Vec::new(),
        }
    }

    fn point(&self, x: f32, y: f32) -> Point {
        // Font coordinates grow upward; RGBA8 device coordinates grow down.
        let (x, device_y) = self.transform.apply(x * self.scale, -y * self.scale);
        match &self.fit {
            Some((baseline, fit)) => Point {
                x,
                y: baseline - fit.map(y),
            },
            None => Point { x, y: device_y },
        }
    }

    fn push_to(&mut self, to: Point) {
        if let Some(from) = self.current {
            if from.distance(to) > f32::EPSILON {
                self.edges.push(Edge { from, to });
            }
        }
        self.current = Some(to);
    }

    fn close_contour(&mut self) {
        if let Some(start) = self.start {
            self.push_to(start);
        }
        self.start = None;
        self.current = None;
    }

    fn finish(&mut self) {
        if self.start.is_some() {
            self.close_contour();
        }
    }

    fn curve_steps(&self, control_polygon_length: f32) -> usize {
        (control_polygon_length / CURVE_SEGMENT_LENGTH)
            .ceil()
            .clamp(1.0, MAX_CURVE_STEPS as f32) as usize
    }
}

impl OutlineBuilder for EdgeBuilder {
    fn move_to(&mut self, x: f32, y: f32) {
        if self.start.is_some() {
            self.close_contour();
        }
        let point = self.point(x, y);
        self.start = Some(point);
        self.current = Some(point);
    }

    fn line_to(&mut self, x: f32, y: f32) {
        self.push_to(self.point(x, y));
    }

    fn quad_to(&mut self, x1: f32, y1: f32, x: f32, y: f32) {
        let Some(from) = self.current else {
            return;
        };
        let control = self.point(x1, y1);
        let to = self.point(x, y);
        let steps = self.curve_steps(from.distance(control) + control.distance(to));
        for step in 1..=steps {
            let t = step as f32 / steps as f32;
            let one_minus_t = 1.0 - t;
            self.push_to(Point {
                x: one_minus_t * one_minus_t * from.x
                    + 2.0 * one_minus_t * t * control.x
                    + t * t * to.x,
                y: one_minus_t * one_minus_t * from.y
                    + 2.0 * one_minus_t * t * control.y
                    + t * t * to.y,
            });
        }
    }

    fn curve_to(&mut self, x1: f32, y1: f32, x2: f32, y2: f32, x: f32, y: f32) {
        let Some(from) = self.current else {
            return;
        };
        let control1 = self.point(x1, y1);
        let control2 = self.point(x2, y2);
        let to = self.point(x, y);
        let steps = self.curve_steps(
            from.distance(control1) + control1.distance(control2) + control2.distance(to),
        );
        for step in 1..=steps {
            let t = step as f32 / steps as f32;
            let one_minus_t = 1.0 - t;
            self.push_to(Point {
                x: one_minus_t * one_minus_t * one_minus_t * from.x
                    + 3.0 * one_minus_t * one_minus_t * t * control1.x
                    + 3.0 * one_minus_t * t * t * control2.x
                    + t * t * t * to.x,
                y: one_minus_t * one_minus_t * one_minus_t * from.y
                    + 3.0 * one_minus_t * one_minus_t * t * control1.y
                    + 3.0 * one_minus_t * t * t * control2.y
                    + t * t * t * to.y,
            });
        }
    }

    fn close(&mut self) {
        self.close_contour();
    }
}

#[derive(Clone, Copy, Debug)]
struct Intersection {
    x: f32,
    winding_delta: i32,
}

fn rasterize_edges(edges: &[Edge], clip: Option<DeviceRect>) -> Option<RasterizedGlyph> {
    let first = edges.first()?;
    let mut min_x = first.from.x.min(first.to.x);
    let mut min_y = first.from.y.min(first.to.y);
    let mut max_x = first.from.x.max(first.to.x);
    let mut max_y = first.from.y.max(first.to.y);
    for edge in &edges[1..] {
        min_x = min_x.min(edge.from.x).min(edge.to.x);
        min_y = min_y.min(edge.from.y).min(edge.to.y);
        max_x = max_x.max(edge.from.x).max(edge.to.x);
        max_y = max_y.max(edge.from.y).max(edge.to.y);
    }

    if ![min_x, min_y, max_x, max_y].iter().all(|v| v.is_finite()) {
        return None;
    }
    let bounds = DeviceRect {
        x0: min_x.floor() as i32,
        y0: min_y.floor() as i32,
        x1: max_x.ceil() as i32,
        y1: max_y.ceil() as i32,
    };
    // Clip before allocation: a transformed outline may be much larger than the screen.
    let bounds = clip.map_or(bounds, |clip| bounds.intersect(clip));
    if bounds.is_empty() {
        return None;
    }
    let (left, top, right, bottom) = (bounds.x0, bounds.y0, bounds.x1, bounds.y1);
    let width = usize::try_from(right.checked_sub(left)?).ok()?;
    let height = usize::try_from(bottom.checked_sub(top)?).ok()?;
    if width == 0 || height == 0 {
        return None;
    }
    let pixel_count = width.checked_mul(height)?;
    let mut sample_counts = vec![0u16; pixel_count];
    let mut intersections = Vec::with_capacity(edges.len());

    for subpixel_y in 0..height as i32 * SUBPIXEL_SAMPLES {
        let sample_y = top as f32 + (subpixel_y as f32 + 0.5) / SUBPIXEL_SAMPLES as f32;
        intersections.clear();
        for edge in edges {
            let upward = edge.from.y <= sample_y && edge.to.y > sample_y;
            let downward = edge.to.y <= sample_y && edge.from.y > sample_y;
            if !upward && !downward {
                continue;
            }
            let t = (sample_y - edge.from.y) / (edge.to.y - edge.from.y);
            intersections.push(Intersection {
                x: edge.from.x + t * (edge.to.x - edge.from.x),
                winding_delta: if upward { 1 } else { -1 },
            });
        }
        intersections.sort_unstable_by(|a, b| a.x.partial_cmp(&b.x).unwrap_or(Ordering::Equal));

        let pixel_y = usize::try_from(subpixel_y / SUBPIXEL_SAMPLES).ok()?;
        let mut winding = 0;
        let mut previous_x = intersections
            .first()
            .map_or(0.0, |intersection| intersection.x);
        let mut index = 0;
        while index < intersections.len() {
            let x = intersections[index].x;
            if winding != 0 {
                accumulate_span(
                    &mut sample_counts[pixel_y * width..][..width],
                    left,
                    previous_x,
                    x,
                );
            }
            while index < intersections.len()
                && (intersections[index].x - x).abs() <= f32::EPSILON * 8.0
            {
                winding += intersections[index].winding_delta;
                index += 1;
            }
            previous_x = x;
        }
    }

    let samples_per_pixel = (SUBPIXEL_SAMPLES * SUBPIXEL_SAMPLES) as u32;
    let coverage = sample_counts
        .into_iter()
        .map(|count| ((u32::from(count) * 255 + samples_per_pixel / 2) / samples_per_pixel) as u8)
        .collect();
    Some(RasterizedGlyph {
        left,
        top,
        width,
        height,
        coverage,
    })
}

fn accumulate_span(row: &mut [u16], left: i32, start_x: f32, end_x: f32) {
    if end_x <= start_x {
        return;
    }
    let scale = SUBPIXEL_SAMPLES as f32;
    let first = (((start_x - left as f32) * scale - 0.5).ceil() as i32)
        .clamp(0, row.len() as i32 * SUBPIXEL_SAMPLES);
    let end = (((end_x - left as f32) * scale - 0.5).ceil() as i32)
        .clamp(0, row.len() as i32 * SUBPIXEL_SAMPLES);
    for subpixel_x in first..end {
        row[(subpixel_x / SUBPIXEL_SAMPLES) as usize] += 1;
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    // Lilt v10's Bold, and v9's lighter drawing (Lilt's Semibold weight).
    const LILT_BOLD: &[u8] = include_bytes!("../../../fonts/exciting-lilt/ExcitingLilt-Bold.ttf");
    const LILT_V9: &[u8] =
        include_bytes!("../../../fonts/exciting-lilt/versions/v9/ExcitingLilt-Bold.ttf");

    fn display_run(bytes: &'static [u8], faces: &FontFaces, size: f32) -> FontRun<'static> {
        FontRun::new(&Face::parse(bytes, 0).unwrap(), size).with_fit(faces.fit)
    }

    #[test]
    fn display_strings_without_a_display_face_take_semibold_sans() {
        let faces = FontFaces::new();
        let text = "Update failed";
        let shaped = |role, weight| faces.run_for(role, text, 28.0, weight).shape(text);
        assert_eq!(
            shaped(TextRole::Display, 400),
            faces.run(28.0, 600).shape(text)
        );
        assert_eq!(
            shaped(TextRole::Display, 700),
            faces.run(28.0, 700).shape(text)
        );
        assert_eq!(
            shaped(TextRole::Text, 400),
            faces.run(28.0, 400).shape(text)
        );
    }

    // @ref LLP 0159#coverage-and-whole-string-fallback — the whole string changes face, or none of it
    #[test]
    fn display_strings_use_the_display_face_only_when_it_covers_all_of_them() {
        // The archived v9 drawing keeps this coverage fixed as Lilt grows.
        let faces = FontFaces::new().with_display(700, LILT_V9).unwrap();
        let lilt = display_run(LILT_V9, &faces, 28.0);
        for text in [
            "Storage almost full",
            "10:08",
            "Crème brûlée",
            "Cre\u{0300}me",
        ] {
            let run = faces.run_for(TextRole::Display, text, 28.0, 700);
            assert_eq!(run.shape(text), lilt.shape(text), "{text}");
        }
        // Lilt has à but not ừ, Greek or ẞ: each string is set wholly in Sans.
        for text in ["Chào mừng trở lại", "Καλημέρα", "GROẞE STRAẞE"] {
            let run = faces.run_for(TextRole::Display, text, 28.0, 700);
            assert_eq!(run.shape(text), faces.run(28.0, 700).shape(text), "{text}");
        }
        let text = "Storage almost full";
        let body = faces.run_for(TextRole::Text, text, 28.0, 700);
        assert_eq!(body.shape(text), faces.run(28.0, 700).shape(text));
    }

    #[test]
    fn display_weight_selects_the_nearest_display_face() {
        let faces = FontFaces::new()
            .with_display(600, LILT_V9)
            .unwrap()
            .with_display(700, LILT_BOLD)
            .unwrap();
        let text = "Welcome back";
        for (weight, bytes) in [
            (600, LILT_V9),
            (650, LILT_V9),
            (700, LILT_BOLD),
            (900, LILT_BOLD),
        ] {
            let run = faces.run_for(TextRole::Display, text, 28.0, weight);
            assert_eq!(
                run.shape(text),
                display_run(bytes, &faces, 28.0).shape(text),
                "{weight}"
            );
        }
        assert_ne!(
            display_run(LILT_V9, &faces, 28.0).shape(text),
            display_run(LILT_BOLD, &faces, 28.0).shape(text)
        );
    }

    #[test]
    fn embedded_faces_parse_and_cover_latin_ui_text() {
        let faces = FontFaces::new();
        for weight in [400, 500, 600, 700] {
            let run = faces.run(16.0, weight);
            for character in "Expose Count: 01 Increment".chars() {
                assert_ne!(run.glyph_id(character), GlyphId(0));
            }
        }
        assert_eq!(EMBEDDED_BYTES, VARIABLE_BYTES.len());
    }

    #[cfg(feature = "font-harness")]
    #[test]
    fn optical_size_uses_the_selected_fonts_declared_range() {
        let v2 = FontFaces::new();
        let v4 = FontFaces::from_bytes(include_bytes!(
            "../../../fonts/exposure-sans/versions/ExposureSans-V4.ttf"
        ))
        .unwrap();
        assert_eq!(v2.run(11.0, 400).face.variation_coordinates()[0].get(), 0);
        assert_eq!(
            v4.run(11.0, 400).face.variation_coordinates()[0].get(),
            -16384
        );
        assert_eq!(v4.run(14.0, 400).face.variation_coordinates()[0].get(), 0);
        assert_eq!(
            v4.run(32.0, 400).face.variation_coordinates()[0].get(),
            16384
        );
        assert_eq!(
            v4.run(8.0, 400).face.variation_coordinates()[0].get(),
            -16384
        );
        assert_eq!(
            v4.run(48.0, 400).face.variation_coordinates()[0].get(),
            16384
        );
    }

    #[test]
    fn size_and_weight_change_real_rasters() {
        let faces = FontFaces::new();
        let small = faces.run(12.0, 400).rasterize('A');
        let large = faces.run(24.0, 400).rasterize('A');
        let bold = faces.run(24.0, 700).rasterize('A');
        assert!(large.height > small.height);
        assert!(large.width > small.width);
        assert_ne!(large.coverage, bold.coverage);
        assert!(large
            .coverage
            .iter()
            .any(|coverage| (1..255).contains(coverage)));
    }

    #[test]
    fn medium_and_semibold_have_their_own_ink_weights() {
        let faces = FontFaces::new();
        let ink: Vec<u32> = [400, 500, 600, 700]
            .into_iter()
            .map(|weight| {
                faces
                    .run(14.0, weight)
                    .rasterize('H')
                    .coverage
                    .iter()
                    .map(|v| u32::from(*v))
                    .sum()
            })
            .collect();
        assert!(ink.windows(2).all(|p| p[0] < p[1]), "{ink:?}");
    }

    #[cfg(feature = "font-harness")]
    #[test]
    fn static_study_families_select_the_requested_outline_file() {
        let regular = include_bytes!(
            "../../../fonts/exposure-sans/original/ExposureSansOriginal-Regular.ttf"
        );
        let medium =
            include_bytes!("../../../fonts/exposure-sans/original/ExposureSansOriginal-Medium.ttf");
        let semibold = include_bytes!(
            "../../../fonts/exposure-sans/original/ExposureSansOriginal-Semibold.ttf"
        );
        let bold =
            include_bytes!("../../../fonts/exposure-sans/original/ExposureSansOriginal-Bold.ttf");
        let family =
            FontFaces::from_weight_files(regular, &[(500, medium), (600, semibold), (700, bold)])
                .unwrap();
        for (weight, bytes) in [
            (400, regular.as_slice()),
            (500, medium.as_slice()),
            (600, semibold.as_slice()),
            (700, bold.as_slice()),
        ] {
            let expected = FontFaces::from_bytes(bytes)
                .unwrap()
                .run(14.0, weight)
                .rasterize('e');
            let actual = family.run(14.0, weight).rasterize('e');
            assert_eq!(actual.coverage, expected.coverage);
        }
        assert_ne!(
            family.run(14.0, 400).rasterize('e').coverage,
            family.run(14.0, 700).rasterize('e').coverage
        );
    }

    #[test]
    fn fractional_origin_changes_coverage_without_rounding_the_position() {
        let faces = FontFaces::new();
        let run = faces.run(14.0, 400);
        let id = run.glyph_id('H');
        let a = run.rasterize_glyph_at(id, 0.0, 0.0);
        let b = run.rasterize_glyph_at(id, 0.25, 0.375);
        let translated = run.rasterize_glyph_at(id, 4.25, 7.375);
        assert_ne!(a.coverage, b.coverage);
        assert_eq!(b.coverage, translated.coverage);
        assert_eq!((translated.left, translated.top), (b.left + 4, b.top + 7));
    }

    #[test]
    fn device_scale_rasterizes_outlines_and_bounds_allocation_by_clip() {
        let faces = FontFaces::new();
        // Both logical sizes select opsz 14; doubling density must not select opsz 28.
        let small = faces.run(7.0, 500);
        let large = faces.run(14.0, 500);
        let scaled = small.rasterize_glyph_transformed(
            small.glyph_id('S'),
            Transform {
                sx: 2.0,
                sy: 2.0,
                tx: 0.0,
                ty: 0.0,
            },
            None,
        );
        let native = large.rasterize('S');
        assert_eq!(
            (scaled.left, scaled.top, scaled.width, scaled.height),
            (native.left, native.top, native.width, native.height)
        );
        assert_eq!(scaled.coverage, native.coverage);
        let clipped = large.rasterize_glyph_transformed(
            large.glyph_id('H'),
            Transform {
                sx: 1000.0,
                sy: 1000.0,
                tx: -2000.0,
                ty: 0.0,
            },
            Some(DeviceRect {
                x0: 0,
                y0: -16,
                x1: 16,
                y1: 0,
            }),
        );
        assert_eq!(clipped.coverage.len(), 16 * 16);
    }

    #[test]
    fn exciting_kerning_inherits_accents_and_preserves_clock_advances() {
        let face = Face::parse(
            include_bytes!("../../../fonts/exciting/handoff/Exciting-Regular-v11.ttf"),
            0,
        )
        .unwrap();
        let run = FontRun::new(&face, 100.0);
        for (text, adjustment) in [("AV", -45.0), ("To", -60.0), ("Té", -60.0), ("Wä", -25.0)] {
            let unkerned: f32 = text
                .chars()
                .map(|c| {
                    f32::from(
                        face.glyph_hor_advance(face.glyph_index(c).unwrap())
                            .unwrap(),
                    ) * run.scale
                })
                .sum();
            assert!(
                (run.shape(text).advance - unkerned - adjustment * run.scale).abs() < 0.001,
                "{text}"
            );
        }
        for a in "0123456789:".chars() {
            for b in "0123456789:".chars() {
                let text = format!("{a}{b}");
                let separate =
                    run.shape(&a.to_string()).advance + run.shape(&b.to_string()).advance;
                assert!((run.shape(&text).advance - separate).abs() < 0.001);
            }
        }
        assert_eq!(run.shape("Té"), run.shape("Te\u{0301}"));
    }

    #[test]
    fn shaped_marks_use_canvas_offsets_and_missing_text_keeps_replacement() {
        let faces = FontFaces::new();
        let run = faces.run(48.0, 400);
        let marked = run.shape("X\u{0301}");
        assert_eq!(marked.glyphs.len(), 2);
        assert!(marked.glyphs[1].y < 0.0, "capital accent must move upward");
        assert!(
            marked.glyphs[1].x < marked.advance,
            "mark must overlap its base"
        );
        assert_eq!(marked.advance, run.shape("X").advance);
        assert_eq!(run.shape("\u{10ffff}"), run.shape("\u{fffd}"));
        assert!(run.shape("").glyphs.is_empty());
        assert_eq!(run.shape("").advance, 0.0);
    }
}
