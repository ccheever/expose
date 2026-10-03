//! Colour glyphs drawn from the font's COLR table (v0 layers and v1 paint
//! graphs: Android's Noto Color Emoji is COLRv1), which swash does not
//! paint. skrifa walks the glyph's paint graph; this painter draws it with
//! tiny-skia at the device size into premultiplied RGBA, once per glyph and
//! size, as a colour sprite.

use skrifa::color::{
    Brush, ColorPainter, ColorStop, CompositeMode, Extend, Transform as ColrTransform,
};
use skrifa::instance::{LocationRef, Size};
use skrifa::outline::{DrawSettings, OutlinePen};
use skrifa::raw::types::BoundingBox;
use skrifa::raw::TableProvider;
use skrifa::{FontRef, GlyphId, MetadataProvider};
use tiny_skia::{
    BlendMode, Color, FillRule, GradientStop, LinearGradient, Mask, Paint, PathBuilder, Pixmap,
    PixmapPaint, Point, RadialGradient, Rect, Shader, SpreadMode, SweepGradient, Transform,
};

/// A colour glyph's pixels: size, placement relative to the pen (left,
/// top as swash places them: the bitmap's top edge `top` pixels above the
/// baseline) and premultiplied RGBA.
pub struct Raster {
    pub width: u32,
    pub height: u32,
    pub left: i32,
    pub top: i32,
    pub rgba: Vec<u8>,
}

struct Pen(PathBuilder);
impl OutlinePen for Pen {
    fn move_to(&mut self, x: f32, y: f32) {
        self.0.move_to(x, y);
    }
    fn line_to(&mut self, x: f32, y: f32) {
        self.0.line_to(x, y);
    }
    fn quad_to(&mut self, cx0: f32, cy0: f32, x: f32, y: f32) {
        self.0.quad_to(cx0, cy0, x, y);
    }
    fn curve_to(&mut self, cx0: f32, cy0: f32, cx1: f32, cy1: f32, x: f32, y: f32) {
        self.0.cubic_to(cx0, cy0, cx1, cy1, x, y);
    }
    fn close(&mut self) {
        self.0.close();
    }
}

struct Painter<'a> {
    font: FontRef<'a>,
    palette: Vec<Color>,
    /// Font units → pixmap pixels, then each pushed transform.
    transforms: Vec<Transform>,
    /// The clip in force (none: everything), one per push.
    clips: Vec<Option<Mask>>,
    /// The layer being drawn last; each pushed layer and how it merges down.
    layers: Vec<(Pixmap, CompositeMode)>,
    size: (u32, u32),
}

fn blend(mode: CompositeMode) -> BlendMode {
    match mode {
        CompositeMode::Clear => BlendMode::Clear,
        CompositeMode::Src => BlendMode::Source,
        CompositeMode::Dest => BlendMode::Destination,
        CompositeMode::DestOver => BlendMode::DestinationOver,
        CompositeMode::SrcIn => BlendMode::SourceIn,
        CompositeMode::DestIn => BlendMode::DestinationIn,
        CompositeMode::SrcOut => BlendMode::SourceOut,
        CompositeMode::DestOut => BlendMode::DestinationOut,
        CompositeMode::SrcAtop => BlendMode::SourceAtop,
        CompositeMode::DestAtop => BlendMode::DestinationAtop,
        CompositeMode::Xor => BlendMode::Xor,
        CompositeMode::Plus => BlendMode::Plus,
        CompositeMode::Screen => BlendMode::Screen,
        CompositeMode::Overlay => BlendMode::Overlay,
        CompositeMode::Darken => BlendMode::Darken,
        CompositeMode::Lighten => BlendMode::Lighten,
        CompositeMode::ColorDodge => BlendMode::ColorDodge,
        CompositeMode::ColorBurn => BlendMode::ColorBurn,
        CompositeMode::HardLight => BlendMode::HardLight,
        CompositeMode::SoftLight => BlendMode::SoftLight,
        CompositeMode::Difference => BlendMode::Difference,
        CompositeMode::Exclusion => BlendMode::Exclusion,
        CompositeMode::Multiply => BlendMode::Multiply,
        CompositeMode::HslHue => BlendMode::Hue,
        CompositeMode::HslSaturation => BlendMode::Saturation,
        CompositeMode::HslColor => BlendMode::Color,
        CompositeMode::HslLuminosity => BlendMode::Luminosity,
        _ => BlendMode::SourceOver,
    }
}

fn spread(e: Extend) -> SpreadMode {
    match e {
        Extend::Repeat => SpreadMode::Repeat,
        Extend::Reflect => SpreadMode::Reflect,
        _ => SpreadMode::Pad,
    }
}

impl Painter<'_> {
    fn ts(&self) -> Transform {
        *self.transforms.last().expect("base transform")
    }

    fn color(&self, index: u16, alpha: f32) -> Color {
        // 0xFFFF is the text's colour; an emoji drawn alone takes black.
        let c = self
            .palette
            .get(index as usize)
            .copied()
            .unwrap_or(Color::BLACK);
        let mut c = c;
        c.apply_opacity(alpha);
        c
    }

    fn stops(&self, stops: &[ColorStop]) -> Vec<GradientStop> {
        stops
            .iter()
            .map(|s| {
                GradientStop::new(
                    s.offset.clamp(0.0, 1.0),
                    self.color(s.palette_index, s.alpha),
                )
            })
            .collect()
    }

    fn glyph_path(&self, glyph: GlyphId) -> Option<tiny_skia::Path> {
        let outline = self.font.outline_glyphs().get(glyph)?;
        let mut pen = Pen(PathBuilder::new());
        outline
            .draw(
                DrawSettings::unhinted(Size::unscaled(), LocationRef::default()),
                &mut pen,
            )
            .ok()?;
        pen.0.finish()
    }

    fn push_mask(&mut self, path: Option<tiny_skia::Path>) {
        let ts = self.ts();
        let mask = match (path, self.clips.last().cloned().flatten()) {
            (Some(path), Some(mut m)) => {
                m.intersect_path(&path, FillRule::Winding, true, ts);
                Some(m)
            }
            (Some(path), None) => {
                let mut m = Mask::new(self.size.0, self.size.1).expect("mask");
                m.fill_path(&path, FillRule::Winding, true, ts);
                Some(m)
            }
            // An empty path clips everything away.
            (None, _) => Some(Mask::new(self.size.0, self.size.1).expect("mask")),
        };
        self.clips.push(mask);
    }
}

impl ColorPainter for Painter<'_> {
    fn push_transform(&mut self, t: ColrTransform) {
        let next = self
            .ts()
            .pre_concat(Transform::from_row(t.xx, t.yx, t.xy, t.yy, t.dx, t.dy));
        self.transforms.push(next);
    }

    fn pop_transform(&mut self) {
        if self.transforms.len() > 1 {
            self.transforms.pop();
        }
    }

    fn push_clip_glyph(&mut self, glyph: GlyphId) {
        let path = self.glyph_path(glyph);
        self.push_mask(path);
    }

    fn push_clip_box(&mut self, b: BoundingBox<f32>) {
        let path = Rect::from_ltrb(b.x_min, b.y_min, b.x_max, b.y_max).map(PathBuilder::from_rect);
        self.push_mask(path);
    }

    fn pop_clip(&mut self) {
        self.clips.pop();
    }

    fn fill(&mut self, brush: Brush<'_>) {
        let ts = self.ts();
        let shader = match brush {
            Brush::Solid {
                palette_index,
                alpha,
            } => Some(Shader::SolidColor(self.color(palette_index, alpha))),
            Brush::LinearGradient {
                p0,
                p1,
                color_stops,
                extend,
            } => match color_stops {
                [one] => Some(Shader::SolidColor(self.color(one.palette_index, one.alpha))),
                _ => LinearGradient::new(
                    Point::from_xy(p0.x, p0.y),
                    Point::from_xy(p1.x, p1.y),
                    self.stops(color_stops),
                    spread(extend),
                    ts,
                ),
            },
            Brush::RadialGradient {
                c0,
                r0,
                c1,
                r1,
                color_stops,
                extend,
            } => match color_stops {
                [one] => Some(Shader::SolidColor(self.color(one.palette_index, one.alpha))),
                _ => RadialGradient::new(
                    Point::from_xy(c0.x, c0.y),
                    r0.max(0.0),
                    Point::from_xy(c1.x, c1.y),
                    r1.max(0.0),
                    self.stops(color_stops),
                    spread(extend),
                    ts,
                ),
            },
            Brush::SweepGradient {
                c0,
                start_angle,
                end_angle,
                color_stops,
                extend,
            } => match color_stops {
                [one] => Some(Shader::SolidColor(self.color(one.palette_index, one.alpha))),
                _ => SweepGradient::new(
                    Point::from_xy(c0.x, c0.y),
                    start_angle,
                    end_angle,
                    self.stops(color_stops),
                    spread(extend),
                    ts,
                ),
            },
        };
        let Some(shader) = shader else {
            return;
        };
        let paint = Paint {
            shader,
            anti_alias: true,
            ..Paint::default()
        };
        let rect = Rect::from_xywh(0.0, 0.0, self.size.0 as f32, self.size.1 as f32).expect("rect");
        let mask = self.clips.last().cloned().flatten();
        let target = &mut self.layers.last_mut().expect("layer").0;
        target.fill_rect(rect, &paint, Transform::identity(), mask.as_ref());
    }

    fn push_layer(&mut self, mode: CompositeMode) {
        let layer = Pixmap::new(self.size.0, self.size.1).expect("layer");
        self.layers.push((layer, mode));
    }

    fn pop_layer(&mut self) {
        if self.layers.len() < 2 {
            return;
        }
        let (layer, mode) = self.layers.pop().expect("layer");
        let target = &mut self.layers.last_mut().expect("layer").0;
        target.draw_pixmap(
            0,
            0,
            layer.as_ref(),
            &PixmapPaint {
                blend_mode: blend(mode),
                ..PixmapPaint::default()
            },
            Transform::identity(),
            None,
        );
    }
}

/// Glyph `glyph` of the face as a colour sprite at `px` device pixels, its
/// pen offset horizontally by `phase` pixels; none when it has no COLR form.
pub fn raster(data: &[u8], index: u32, glyph: u32, px: f32, phase: f32) -> Option<Raster> {
    let font = FontRef::from_index(data, index).ok()?;
    let gid = GlyphId::new(glyph);
    let color = font.color_glyphs().get(gid)?;
    let upem = font.head().ok()?.units_per_em() as f32;
    let k = px / upem;
    // Its clip box when it has one, else the em square above the baseline
    // with a descent's room below.
    let b = color
        .bounding_box(LocationRef::default(), Size::new(px))
        .unwrap_or(BoundingBox {
            x_min: 0.0,
            y_min: -0.25 * px,
            x_max: 1.25 * px,
            y_max: px,
        });
    let left = (b.x_min + phase).floor() as i32 - 1;
    let top = b.y_max.ceil() as i32 + 1;
    let width = ((b.x_max + phase).ceil() as i32 + 1 - left).max(1) as u32;
    let height = (top - (b.y_min.floor() as i32 - 1)).max(1) as u32;
    if width > 1024 || height > 1024 {
        return None;
    }
    let palette = skrifa::color::ColorPalettes::new(&font)
        .get(0)
        .map(|p| {
            p.colors()
                .iter()
                .map(|c| Color::from_rgba8(c.red, c.green, c.blue, c.alpha))
                .collect()
        })
        .unwrap_or_default();
    // Font units (y up, origin at the pen) → pixmap pixels (y down, the
    // pen at (-left + phase, top)).
    let base = Transform::from_row(k, 0.0, 0.0, -k, phase - left as f32, top as f32);
    let mut painter = Painter {
        font: font.clone(),
        palette,
        transforms: vec![base],
        clips: vec![None],
        layers: vec![(Pixmap::new(width, height)?, CompositeMode::SrcOver)],
        size: (width, height),
    };
    color.paint(LocationRef::default(), &mut painter).ok()?;
    let pixmap = painter.layers.swap_remove(0).0;
    Some(Raster {
        width,
        height,
        left,
        top,
        rgba: pixmap.take(),
    })
}
