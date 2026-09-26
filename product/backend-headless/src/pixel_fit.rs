//! Vertical grid fitting for small text: slight hinting in our own rasterizer.
//!
//! Below [`FIT_MAX_PPEM`] device pixels per em, a glyph's baseline, x-height,
//! cap height, ascender and descender, and the top and bottom of each of its
//! horizontal strokes, are moved to whole device rows; every other point is
//! interpolated between those anchors. Horizontal positions stay fractional,
//! so letterforms keep their designed widths and text keeps its spacing.
//! Above the threshold the outline is drawn exactly as designed.
//!
//! The fitter reads nothing but the outline: it measures the face's own
//! reference letters for its alignment zones and finds each glyph's strokes
//! from its contours, so it serves any TrueType or CFF face the renderer loads.
//!
//! @ref LLP 0006#rendering-configuration — slight hinting: vertical metrics only, no horizontal distortion.
//! @ref LLP 0092#where-crispness-actually-comes-from — grid fitting is the largest lever at UI sizes.

use ttf_parser::{Face, GlyphId, OutlineBuilder};

/// Device pixels per em at and above which glyphs are drawn without fitting.
/// The target phones draw 17px text at about 50 device pixels, so this only
/// applies to small text at 1x and 2x densities.
pub const FIT_MAX_PPEM: f32 = 24.0;

/// How the rasterizer treats small text.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub enum FitMode {
    /// Draw every outline exactly as designed, at any size. The specimen
    /// harness defaults to this so historical proofs reproduce exactly.
    #[default]
    Off,
    /// Snap vertical alignment and horizontal strokes to device rows below
    /// [`FIT_MAX_PPEM`]; leave horizontal positions fractional.
    Vertical,
}

impl FitMode {
    /// The product's mode: vertical fitting unless `EXPOSE_TEXT_FIT=off`.
    pub fn from_env() -> Self {
        match std::env::var("EXPOSE_TEXT_FIT").as_deref() {
            Ok("off") => Self::Off,
            _ => Self::Vertical,
        }
    }
}

/// One outline command in font units, y up.
#[derive(Clone, Copy, Debug)]
enum Command {
    Move(f32, f32),
    Line(f32, f32),
    Quad(f32, f32, f32, f32),
    Cubic(f32, f32, f32, f32, f32, f32),
    Close,
}

/// A glyph outline recorded in font units so it can be analysed, then replayed.
#[derive(Default)]
pub(crate) struct RecordedOutline {
    commands: Vec<Command>,
}

impl OutlineBuilder for RecordedOutline {
    fn move_to(&mut self, x: f32, y: f32) {
        self.commands.push(Command::Move(x, y));
    }
    fn line_to(&mut self, x: f32, y: f32) {
        self.commands.push(Command::Line(x, y));
    }
    fn quad_to(&mut self, x1: f32, y1: f32, x: f32, y: f32) {
        self.commands.push(Command::Quad(x1, y1, x, y));
    }
    fn curve_to(&mut self, x1: f32, y1: f32, x2: f32, y2: f32, x: f32, y: f32) {
        self.commands.push(Command::Cubic(x1, y1, x2, y2, x, y));
    }
    fn close(&mut self) {
        self.commands.push(Command::Close);
    }
}

impl RecordedOutline {
    /// Replay the outline with every y coordinate passed through `map_y`.
    pub(crate) fn replay(&self, builder: &mut impl OutlineBuilder, map_y: impl Fn(f32) -> f32) {
        for command in &self.commands {
            match *command {
                Command::Move(x, y) => builder.move_to(x, map_y(y)),
                Command::Line(x, y) => builder.line_to(x, map_y(y)),
                Command::Quad(x1, y1, x, y) => builder.quad_to(x1, map_y(y1), x, map_y(y)),
                Command::Cubic(x1, y1, x2, y2, x, y) => {
                    builder.curve_to(x1, map_y(y1), x2, map_y(y2), x, map_y(y))
                }
                Command::Close => builder.close(),
            }
        }
    }

    /// Contours as point lists (on- and off-curve alike), without the closing repeat.
    fn contours(&self) -> Vec<Vec<(f32, f32)>> {
        let mut contours = Vec::new();
        let mut current: Vec<(f32, f32)> = Vec::new();
        let flush = |current: &mut Vec<(f32, f32)>, contours: &mut Vec<Vec<(f32, f32)>>| {
            if current.len() > 1 && current.first() == current.last() {
                current.pop();
            }
            if current.len() >= 2 {
                contours.push(std::mem::take(current));
            } else {
                current.clear();
            }
        };
        for command in &self.commands {
            match *command {
                Command::Move(x, y) => {
                    flush(&mut current, &mut contours);
                    current.push((x, y));
                }
                Command::Line(x, y) => current.push((x, y)),
                Command::Quad(x1, y1, x, y) => current.extend([(x1, y1), (x, y)]),
                Command::Cubic(x1, y1, x2, y2, x, y) => {
                    current.extend([(x1, y1), (x2, y2), (x, y)])
                }
                Command::Close => flush(&mut current, &mut contours),
            }
        }
        flush(&mut current, &mut contours);
        contours
    }
}

/// Alignment zones of one face instance, in font units, measured from its
/// own reference letters.
#[derive(Clone, Debug, PartialEq)]
pub(crate) struct Zones {
    undershoot: f32,
    x_height: f32,
    x_overshoot: f32,
    cap: f32,
    cap_overshoot: f32,
    ascender: f32,
    ascender_overshoot: f32,
    descender: f32,
    max_stroke: f32,
}

struct Bounds;

impl OutlineBuilder for Bounds {
    fn move_to(&mut self, _: f32, _: f32) {}
    fn line_to(&mut self, _: f32, _: f32) {}
    fn quad_to(&mut self, _: f32, _: f32, _: f32, _: f32) {}
    fn curve_to(&mut self, _: f32, _: f32, _: f32, _: f32, _: f32, _: f32) {}
    fn close(&mut self) {}
}

impl Zones {
    /// Measure a face's alignment zones from `x o H O h/l/d f p`. Returns
    /// `None` for faces without Latin reference letters; they draw unfitted.
    pub(crate) fn measure(face: &Face) -> Option<Self> {
        let bbox = |ch: char| -> Option<ttf_parser::Rect> {
            let id: GlyphId = face.glyph_index(ch)?;
            face.outline_glyph(id, &mut Bounds)
        };
        let upem = f32::from(face.units_per_em());
        let x = bbox('x')?;
        let o = bbox('o')?;
        let cap = bbox('H')?;
        let round_cap = bbox('O').map_or(f32::from(cap.y_max), |b| f32::from(b.y_max));
        let ascender = ['h', 'd', 'l', 'b', 'k']
            .into_iter()
            .find_map(bbox)
            .map_or(f32::from(cap.y_max), |b| f32::from(b.y_max));
        // A hook that overshoots the ascender line (f) marks the round band;
        // one far above it is a design feature, not an overshoot.
        let hook = bbox('f').map_or(ascender, |b| f32::from(b.y_max));
        let ascender_overshoot = if hook > ascender && hook - ascender <= 0.03 * upem {
            hook
        } else {
            ascender
        };
        let descender = bbox('p').map_or(-0.2 * upem, |b| f32::from(b.y_min));
        Some(Self {
            undershoot: f32::from(o.y_min).min(0.0),
            x_height: f32::from(x.y_max),
            x_overshoot: f32::from(o.y_max).max(f32::from(x.y_max)),
            cap: f32::from(cap.y_max),
            cap_overshoot: round_cap.max(f32::from(cap.y_max)),
            ascender,
            ascender_overshoot,
            descender,
            max_stroke: 0.2 * upem,
        })
    }
}

/// A horizontal edge: a run of consecutive outline points at one height.
#[derive(Clone, Copy, Debug)]
struct HorizontalEdge {
    y: f32,
    x0: f32,
    x1: f32,
    /// True when ink lies below the edge (the top of a stroke).
    top: bool,
}

/// Find horizontal edges. Contour direction tells which side is ink: the
/// outermost contour fixes the convention (clockwise in TrueType, counter-
/// clockwise in CFF), so both kinds of face work.
fn horizontal_edges(contours: &[Vec<(f32, f32)>], tolerance: f32) -> Vec<HorizontalEdge> {
    let signed_area = |points: &[(f32, f32)]| -> f32 {
        let mut area = 0.0;
        for index in 0..points.len() {
            let (x0, y0) = points[index];
            let (x1, y1) = points[(index + 1) % points.len()];
            area += x0 * y1 - x1 * y0;
        }
        area / 2.0
    };
    let Some(outer) = contours
        .iter()
        .max_by(|a, b| signed_area(a).abs().total_cmp(&signed_area(b).abs()))
    else {
        return Vec::new();
    };
    let clockwise_outer = signed_area(outer) < 0.0;

    let mut edges = Vec::new();
    for points in contours {
        let count = points.len();
        if count < 3 {
            continue;
        }
        // Start the scan at a point that begins a new run, so no run wraps.
        let start = (0..count)
            .find(|&index| {
                let previous = points[(index + count - 1) % count];
                (previous.1 - points[index].1).abs() > tolerance
            })
            .unwrap_or(0);
        let mut index = 0;
        while index < count {
            let first = (start + index) % count;
            let y = points[first].1;
            let mut length = 1;
            while length < count && (points[(first + length) % count].1 - y).abs() <= tolerance {
                length += 1;
            }
            if length >= 2 {
                let run: Vec<(f32, f32)> =
                    (0..length).map(|k| points[(first + k) % count]).collect();
                let dx = run[length - 1].0 - run[0].0;
                if dx.abs() > tolerance {
                    let x0 = run.iter().map(|p| p.0).fold(f32::INFINITY, f32::min);
                    let x1 = run.iter().map(|p| p.0).fold(f32::NEG_INFINITY, f32::max);
                    let mean = run.iter().map(|p| p.1).sum::<f32>() / length as f32;
                    // Clockwise (y up): travelling +x keeps the ink below.
                    let top = (dx > 0.0) == clockwise_outer;
                    edges.push(HorizontalEdge {
                        y: mean,
                        x0,
                        x1,
                        top,
                    });
                }
            }
            index += length;
        }
    }
    edges
}

/// Piecewise-linear vertical map from font units to device pixels above the
/// baseline, through the fitted anchors; translation outside them.
#[derive(Clone, Debug)]
pub(crate) struct VerticalFit {
    anchors: Vec<(f32, f32)>,
    pixels_per_unit: f32,
}

impl VerticalFit {
    pub(crate) fn map(&self, y: f32) -> f32 {
        let anchors = &self.anchors;
        let Some(&(first_y, first_px)) = anchors.first() else {
            return y * self.pixels_per_unit;
        };
        if y <= first_y {
            return first_px + (y - first_y) * self.pixels_per_unit;
        }
        let &(last_y, last_px) = anchors.last().expect("non-empty");
        if y >= last_y {
            return last_px + (y - last_y) * self.pixels_per_unit;
        }
        let upper = anchors.partition_point(|&(anchor_y, _)| anchor_y <= y);
        let (y0, p0) = anchors[upper - 1];
        let (y1, p1) = anchors[upper];
        if (y1 - y0).abs() < f32::EPSILON {
            return p0;
        }
        p0 + (y - y0) * (p1 - p0) / (y1 - y0)
    }
}

/// Round a stroke to whole pixels, never thinner than one.
fn stroke_rows(thickness_px: f32) -> f32 {
    thickness_px.round().max(1.0)
}

/// Fit one glyph at `pixels_per_unit` device pixels per font unit.
pub(crate) fn fit(outline: &RecordedOutline, zones: &Zones, pixels_per_unit: f32) -> VerticalFit {
    let contours = outline.contours();
    let edges = horizontal_edges(&contours, 0.51);
    let px = |y: f32| y * pixels_per_unit;

    // Zone rows for this size. A lowercase x-height at or past .4 of a row
    // rounds up, as small text reads better a little large than a little small.
    let x_row = (px(zones.x_height) + 0.1).round().max(1.0);
    let cap_row = px(zones.cap).round().max(x_row + 1.0);
    let ascender_row = px(zones.ascender).round().max(cap_row);
    let descender_row = px(zones.descender).round();
    let overshoot = |reference: f32, round: f32, row: f32| -> f32 {
        let extra = px(round - reference);
        if extra >= 0.5 {
            row + extra.round()
        } else {
            row
        }
    };
    let x_round_row = overshoot(zones.x_height, zones.x_overshoot, x_row);
    let cap_round_row = overshoot(zones.cap, zones.cap_overshoot, cap_row);
    let ascender_round_row = overshoot(zones.ascender, zones.ascender_overshoot, ascender_row);
    let undershoot_row = -overshoot(0.0, -zones.undershoot, 0.0);
    let slack = 2.0_f32.max(0.35 / pixels_per_unit);

    let zone_row = |edge: &HorizontalEdge| -> Option<f32> {
        let band = |reference: f32, round: f32| {
            edge.y >= reference.min(round) - slack && edge.y <= reference.max(round) + slack
        };
        let nearer_round =
            |reference: f32, round: f32| (edge.y - reference).abs() > (edge.y - round).abs();
        if edge.top {
            for (reference, round, row, round_row) in [
                (zones.x_height, zones.x_overshoot, x_row, x_round_row),
                (zones.cap, zones.cap_overshoot, cap_row, cap_round_row),
                (
                    zones.ascender,
                    zones.ascender_overshoot,
                    ascender_row,
                    ascender_round_row,
                ),
            ] {
                if band(reference, round) {
                    return Some(if nearer_round(reference, round) {
                        round_row
                    } else {
                        row
                    });
                }
            }
        } else {
            if band(0.0, zones.undershoot) {
                return Some(if nearer_round(0.0, zones.undershoot) {
                    undershoot_row
                } else {
                    0.0
                });
            }
            if (edge.y - zones.descender).abs() <= slack {
                return Some(descender_row);
            }
        }
        None
    };

    let mut fitted: Vec<Option<f32>> = edges.iter().map(zone_row).collect();

    // Strokes: each top edge with the nearest bottom edge below it that
    // overlaps it horizontally. Longer strokes are settled first.
    let mut strokes: Vec<(usize, usize)> = Vec::new();
    for (top_index, top) in edges.iter().enumerate().filter(|(_, edge)| edge.top) {
        let below = edges
            .iter()
            .enumerate()
            .filter(|(_, edge)| {
                !edge.top
                    && edge.y < top.y
                    && top.y - edge.y <= zones.max_stroke
                    && edge.x0 < top.x1
                    && top.x0 < edge.x1
            })
            .max_by(|a, b| a.1.y.total_cmp(&b.1.y));
        if let Some((bottom_index, _)) = below {
            strokes.push((top_index, bottom_index));
        }
    }
    strokes.sort_by(|a, b| {
        let length = |(t, _): &(usize, usize)| edges[*t].x1 - edges[*t].x0;
        length(b).total_cmp(&length(a))
    });
    for &(top, bottom) in &strokes {
        let rows = stroke_rows(px(edges[top].y - edges[bottom].y));
        match (fitted[top], fitted[bottom]) {
            (Some(_), Some(_)) => {}
            (Some(row), None) => fitted[bottom] = Some(row - rows),
            (None, Some(row)) => fitted[top] = Some(row + rows),
            (None, None) => {
                let centre = px(edges[top].y + edges[bottom].y) / 2.0;
                let bottom_row = (centre - rows / 2.0).round();
                fitted[bottom] = Some(bottom_row);
                fitted[top] = Some(bottom_row + rows);
            }
        }
    }

    // Anchors, sorted by height; drop any that would fold the outline.
    let mut candidates: Vec<(f32, f32)> = edges
        .iter()
        .zip(&fitted)
        .filter_map(|(edge, row)| row.map(|row| (edge.y, row)))
        .collect();
    candidates.sort_by(|a, b| a.0.total_cmp(&b.0).then(a.1.total_cmp(&b.1)));
    let mut anchors: Vec<(f32, f32)> = Vec::with_capacity(candidates.len());
    for (y, row) in candidates {
        if let Some(&(last_y, last_row)) = anchors.last() {
            if (y - last_y).abs() < 0.5 {
                continue;
            }
            // Keep a real gap open by at least a row; never reverse order.
            let needs = if px(y - last_y) >= 0.5 { 1.0 } else { 0.0 };
            if row < last_row + needs {
                continue;
            }
        }
        anchors.push((y, row));
    }
    VerticalFit {
        anchors,
        pixels_per_unit,
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn square(outline: &mut RecordedOutline, x0: f32, y0: f32, x1: f32, y1: f32, clockwise: bool) {
        outline.move_to(x0, y0);
        if clockwise {
            outline.line_to(x0, y1);
            outline.line_to(x1, y1);
            outline.line_to(x1, y0);
        } else {
            outline.line_to(x1, y0);
            outline.line_to(x1, y1);
            outline.line_to(x0, y1);
        }
        outline.close();
    }

    fn zones() -> Zones {
        Zones {
            undershoot: -11.0,
            x_height: 535.0,
            x_overshoot: 546.0,
            cap: 710.0,
            cap_overshoot: 722.0,
            ascender: 734.0,
            ascender_overshoot: 734.0,
            descender: -218.0,
            max_stroke: 200.0,
        }
    }

    #[test]
    fn edges_follow_ink_in_either_contour_convention() {
        for clockwise in [true, false] {
            let mut outline = RecordedOutline::default();
            square(&mut outline, 0.0, 0.0, 100.0, 535.0, clockwise);
            let edges = horizontal_edges(&outline.contours(), 0.51);
            let top = edges.iter().find(|e| e.y > 500.0).expect("top edge");
            let bottom = edges.iter().find(|e| e.y < 10.0).expect("bottom edge");
            assert!(top.top && !bottom.top, "clockwise={clockwise}: {edges:?}");
        }
    }

    #[test]
    fn baseline_and_x_height_land_on_whole_rows() {
        let mut outline = RecordedOutline::default();
        square(&mut outline, 0.0, 0.0, 100.0, 535.0, true);
        for size in [11.0_f32, 12.0, 13.0, 14.0, 16.0, 18.0] {
            let fit = fit(&outline, &zones(), size / 1000.0);
            for y in [0.0, 535.0] {
                let row = fit.map(y);
                assert!((row - row.round()).abs() < 1e-4, "{size}px: {y} -> {row}");
            }
            assert!(
                fit.map(535.0) >= (5.35_f32 * size / 10.0).floor(),
                "{size}px x-height shrank"
            );
        }
    }

    #[test]
    fn a_free_stroke_gets_whole_rows_and_keeps_its_place() {
        let mut outline = RecordedOutline::default();
        // A crossbar floating between the baseline and the x-height.
        square(&mut outline, 0.0, 246.0, 400.0, 319.0, true);
        let fit = fit(&outline, &zones(), 0.013);
        let (bottom, top) = (fit.map(246.0), fit.map(319.0));
        assert_eq!(top - bottom, 1.0);
        assert!((bottom - 246.0 * 0.013).abs() <= 1.0);
    }

    #[test]
    fn mapping_is_monotonic() {
        let mut outline = RecordedOutline::default();
        square(&mut outline, 0.0, -11.0, 500.0, 62.0, true);
        square(&mut outline, 0.0, 246.0, 500.0, 319.0, true);
        square(&mut outline, 0.0, 473.0, 500.0, 546.0, true);
        let fit = fit(&outline, &zones(), 0.012);
        let mut previous = f32::NEG_INFINITY;
        for step in -300..=800 {
            let row = fit.map(step as f32);
            assert!(row >= previous - 1e-5, "folded at {step}");
            previous = row;
        }
    }
}
