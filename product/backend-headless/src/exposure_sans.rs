//! Interim Exposure Sans outline rasterization for LLP 0157 rung 2.
//!
//! This deliberately is not the LLP 0006 text stack. It maps Unicode scalar
//! values directly to glyphs, advances them without OpenType shaping, and
//! scan-converts trusted embedded outlines without hinting. That is enough for
//! Latin UI labels in the static stage0 payload, but not for complex scripts,
//! bidirectional text, advanced ligatures, font fallback, or sophisticated
//! small-size hinting.
//!
//! Exposure Sans is a modified version of Inter (<https://github.com/rsms/inter>),
//! copyright (c) 2016 The Inter Project Authors, created by Rasmus Andersson and
//! contributors and used under the SIL Open Font License 1.1. The outlines this
//! module rasterizes are Inter's design. The license ships as
//! `fonts/OFL.txt` next to the embedded binaries and must travel with them.
//!
//! @ref LLP 0157#2-real-text — CPU glyphs make the rung independently visible.
//! @ref LLP 0006#rendering-configuration — grayscale AA, no subpixel AA, and
//! trust the outline rather than full grid fitting.
//! @ref LLP 0092#decision — Exposure Sans is Expose's system UI face.
//! @ref LLP 0158#required-surfaces — embedding a face obliges crediting Inter.

use std::cmp::Ordering;

use ttf_parser::{Face, GlyphId, OutlineBuilder};

// @ref LLP 0158#required-surfaces — these bytes carry Inter's design; OFL.txt ships beside them
const REGULAR_BYTES: &[u8] = include_bytes!("../fonts/ExposureSans-Regular.ttf");
const BOLD_BYTES: &[u8] = include_bytes!("../fonts/ExposureSans-Bold.ttf");

pub(crate) const EMBEDDED_BYTES: usize = REGULAR_BYTES.len() + BOLD_BYTES.len();

const SUBPIXEL_SAMPLES: i32 = 8;
const MAX_FONT_SIZE: f32 = 256.0;
const CURVE_SEGMENT_LENGTH: f32 = 0.25;
const MAX_CURVE_STEPS: usize = 64;

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
enum FaceWeight {
    Regular,
    Bold,
}

impl FaceWeight {
    fn for_css_weight(weight: u16) -> Self {
        // Rung 2 embeds the two instances the admitted Exact counter uses.
        // Intermediate CSS weights select the nearest of 400 and 700.
        if weight < 550 {
            Self::Regular
        } else {
            Self::Bold
        }
    }
}

pub(crate) struct FontFaces {
    regular: Face<'static>,
    bold: Face<'static>,
}

impl FontFaces {
    pub(crate) fn new() -> Self {
        Self {
            regular: Face::parse(REGULAR_BYTES, 0)
                .expect("embedded Exposure Sans Regular must remain a valid TTF"),
            bold: Face::parse(BOLD_BYTES, 0)
                .expect("embedded Exposure Sans Bold must remain a valid TTF"),
        }
    }

    pub(crate) fn run(&self, font_size: f32, font_weight: u16) -> FontRun<'_, 'static> {
        let face = match FaceWeight::for_css_weight(font_weight) {
            FaceWeight::Regular => &self.regular,
            FaceWeight::Bold => &self.bold,
        };
        FontRun::new(face, font_size)
    }
}

pub(crate) struct FontRun<'face, 'data> {
    face: &'face Face<'data>,
    scale: f32,
}

impl<'face, 'data> FontRun<'face, 'data> {
    pub(crate) fn new(face: &'face Face<'data>, font_size: f32) -> Self {
        let font_size = if font_size.is_finite() {
            font_size.clamp(1.0, MAX_FONT_SIZE)
        } else {
            1.0
        };
        let scale = font_size / f32::from(face.units_per_em());
        Self { face, scale }
    }

    pub(crate) fn ascender(&self) -> f32 {
        f32::from(self.face.ascender()) * self.scale
    }

    #[cfg(feature = "font-harness")]
    pub(crate) fn descender(&self) -> f32 {
        f32::from(self.face.descender()) * self.scale
    }

    pub(crate) fn rasterize(&self, character: char) -> RasterizedGlyph {
        let glyph_id = self.glyph_id(character);
        self.rasterize_glyph(glyph_id)
    }

    #[cfg(feature = "font-harness")]
    pub(crate) fn rasterize_harness(&self, character: char) -> Option<RasterizedGlyph> {
        let glyph_id = self
            .face
            .glyph_index(character)
            .or_else(|| (self.face.number_of_glyphs() > 0).then_some(GlyphId(0)))?;
        Some(self.rasterize_glyph(glyph_id))
    }

    fn rasterize_glyph(&self, glyph_id: GlyphId) -> RasterizedGlyph {
        let advance = self
            .face
            .glyph_hor_advance(glyph_id)
            .map(f32::from)
            .unwrap_or_default()
            * self.scale;
        let mut outline = EdgeBuilder::new(self.scale);
        if self.face.outline_glyph(glyph_id, &mut outline).is_none() {
            return RasterizedGlyph::empty(advance);
        }
        outline.finish();
        let Some(mask) = rasterize_edges(&outline.edges) else {
            return RasterizedGlyph::empty(advance);
        };
        RasterizedGlyph { advance, ..mask }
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
    pub(crate) advance: f32,
}

impl RasterizedGlyph {
    fn empty(advance: f32) -> Self {
        Self {
            left: 0,
            top: 0,
            width: 0,
            height: 0,
            coverage: Vec::new(),
            advance,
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
    start: Option<Point>,
    current: Option<Point>,
    edges: Vec<Edge>,
}

impl EdgeBuilder {
    fn new(scale: f32) -> Self {
        Self {
            scale,
            start: None,
            current: None,
            edges: Vec::new(),
        }
    }

    fn point(&self, x: f32, y: f32) -> Point {
        Point {
            x: x * self.scale,
            // Font coordinates grow upward; RGBA8 device coordinates grow down.
            y: -y * self.scale,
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

fn rasterize_edges(edges: &[Edge]) -> Option<RasterizedGlyph> {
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

    let left = min_x.floor() as i32;
    let top = min_y.floor() as i32;
    let right = max_x.ceil() as i32;
    let bottom = max_y.ceil() as i32;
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
        advance: 0.0,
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

    #[test]
    fn embedded_faces_parse_and_cover_latin_ui_text() {
        let faces = FontFaces::new();
        for weight in [400, 700] {
            let run = faces.run(16.0, weight);
            for character in "Expose Count: 01 Increment".chars() {
                assert_ne!(run.glyph_id(character), GlyphId(0));
            }
        }
        assert_eq!(EMBEDDED_BYTES, REGULAR_BYTES.len() + BOLD_BYTES.len());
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
}
