//! Glyph and path coverage, rasterized once into the mask atlas.
//!
//! Glyphs are rasterized by swash from the same font bytes and variation
//! coordinates cosmic-text shaped with (so pixels match measurement), at
//! the device size, unhinted (as Android draws at 3×), at one of four
//! horizontal subpixel phases; the baseline is snapped to a whole pixel.
//! Paths (symbols, borders a ring cannot express, clip paths) are filled by
//! tiny-skia at their subpixel phase and kept by the shape's device-space
//! outline, so the same icon in a hundred rows is rasterized once.

use expose_display::atlas::{Atlas, Sprite};
use rustc_hash::FxHashMap as HashMap;
use std::hash::{Hash, Hasher};
use swash::scale::{image::Content, Render, ScaleContext, Source, StrikeWith};
use swash::zeno::{Format, Vector};

/// Horizontal subpixel phases a glyph is rasterized at.
pub const PHASES: f32 = 4.0;

#[derive(Clone, Copy, PartialEq, Eq, Hash)]
struct GlyphKey {
    font: u64,
    index: u32,
    coords: u64,
    glyph: u32,
    size: u32,
    phase: u8,
    italic: bool,
}

/// A colour glyph (emoji): its pixels, kept as a picture.
#[derive(Clone)]
pub struct ColorGlyph {
    pub id: u32,
    pub width: u32,
    pub height: u32,
    pub left: i32,
    pub top: i32,
}

/// What a glyph rasterized to.
#[derive(Clone)]
pub enum Glyph {
    Mask(Sprite),
    Color(ColorGlyph),
    Blank,
}

/// Caches of rasterized coverage over one atlas.
pub struct Masks {
    pub atlas: Atlas,
    glyphs: HashMap<GlyphKey, Glyph>,
    paths: HashMap<u64, Option<Sprite>>,
    scaler: ScaleContext,
    /// Colour glyph pictures made since the last take: (id, w, h, premultiplied RGBA).
    pub new_colors: Vec<(u32, u32, u32, Vec<u8>)>,
    next_color: u32,
    pub glyph_misses: u64,
    pub path_misses: u64,
}

fn hash<T: Hash>(v: &T) -> u64 {
    let mut h = std::collections::hash_map::DefaultHasher::new();
    v.hash(&mut h);
    h.finish()
}

/// Colour glyph picture ids live above this (pictures from the app below).
pub const COLOR_BASE: u32 = 0x4000_0000;

impl Masks {
    pub fn new(size: u32) -> Masks {
        Masks {
            atlas: Atlas::new(size),
            glyphs: HashMap::default(),
            paths: HashMap::default(),
            scaler: ScaleContext::new(),
            new_colors: Vec::new(),
            next_color: COLOR_BASE,
            glyph_misses: 0,
            path_misses: 0,
        }
    }

    /// The glyph `glyph` of the face (`data`, `index`) at `px` device pixels
    /// and subpixel `phase` (0..PHASES).
    #[allow(clippy::too_many_arguments)]
    pub fn glyph(
        &mut self,
        font_id: u64,
        data: &[u8],
        index: u32,
        coords: &[i16],
        glyph: u32,
        px: f32,
        phase: u8,
        italic: bool,
    ) -> Glyph {
        let key = GlyphKey {
            font: font_id,
            index,
            coords: hash(&coords),
            glyph,
            size: px.to_bits(),
            phase,
            italic,
        };
        if let Some(g) = self.glyphs.get(&key) {
            return g.clone();
        }
        self.glyph_misses += 1;
        let g = self.rasterize(data, index, coords, glyph, px, phase, italic);
        self.glyphs.insert(key, g.clone());
        g
    }

    #[allow(clippy::too_many_arguments)]
    fn rasterize(
        &mut self,
        data: &[u8],
        index: u32,
        coords: &[i16],
        glyph: u32,
        px: f32,
        phase: u8,
        italic: bool,
    ) -> Glyph {
        // COLR colour glyphs (Android's emoji are COLRv1) first; swash
        // paints bitmap strikes and outlines.
        if let Some(r) = crate::colr::raster(data, index, glyph, px, phase as f32 / PHASES) {
            let id = self.next_color;
            self.next_color += 1;
            self.new_colors.push((id, r.width, r.height, r.rgba));
            return Glyph::Color(ColorGlyph {
                id,
                width: r.width,
                height: r.height,
                left: r.left,
                top: r.top,
            });
        }
        let Some(font) = swash::FontRef::from_index(data, index as usize) else {
            return Glyph::Blank;
        };
        let mut scaler = self
            .scaler
            .builder(font)
            .size(px)
            .hint(false)
            .normalized_coords(coords.iter())
            .build();
        let mut render = Render::new(&[
            Source::ColorOutline(0),
            Source::ColorBitmap(StrikeWith::BestFit),
            Source::Outline,
        ]);
        render
            .format(Format::Alpha)
            .offset(Vector::new(phase as f32 / PHASES, 0.0));
        if italic {
            render.transform(Some(swash::zeno::Transform::skew(
                swash::zeno::Angle::from_degrees(14.0),
                swash::zeno::Angle::ZERO,
            )));
        }
        let Some(image) = render.render(&mut scaler, glyph as u16) else {
            return Glyph::Blank;
        };
        let p = image.placement;
        if p.width == 0 || p.height == 0 {
            return Glyph::Blank;
        }
        match image.content {
            Content::Mask => self
                .atlas
                .insert(p.width, p.height, p.left, p.top, image.data)
                .map(Glyph::Mask)
                .unwrap_or(Glyph::Blank),
            Content::Color => {
                // A bitmap strike at its own size: scaled to `px` by the
                // quad; premultiply for the compositor.
                let mut rgba = image.data;
                for px in rgba.chunks_exact_mut(4) {
                    let a = px[3] as u32;
                    for c in &mut px[..3] {
                        *c = (*c as u32 * a / 255) as u8;
                    }
                }
                let id = self.next_color;
                self.next_color += 1;
                self.new_colors.push((id, p.width, p.height, rgba));
                Glyph::Color(ColorGlyph {
                    id,
                    width: p.width,
                    height: p.height,
                    left: p.left,
                    top: p.top,
                })
            }
            Content::SubpixelMask => Glyph::Blank,
        }
    }

    /// A path's coverage. `points` are device pixels relative to the
    /// sprite's whole-pixel origin `(ox, oy)`; the mask is `w`×`h`.
    pub fn path(
        &mut self,
        path: &tiny_skia::Path,
        fill: Option<tiny_skia::FillRule>,
        stroke: Option<&tiny_skia::Stroke>,
        (w, h): (u32, u32),
    ) -> Option<Sprite> {
        let mut hasher = std::collections::hash_map::DefaultHasher::new();
        for p in path.points() {
            ((p.x * 16.0).round() as i32, (p.y * 16.0).round() as i32).hash(&mut hasher);
        }
        path.verbs().len().hash(&mut hasher);
        fill.map(|f| f == tiny_skia::FillRule::EvenOdd)
            .hash(&mut hasher);
        stroke
            .map(|s| {
                (
                    s.width.to_bits(),
                    s.line_cap as u8,
                    s.line_join as u8,
                    s.miter_limit.to_bits(),
                )
            })
            .hash(&mut hasher);
        (w, h).hash(&mut hasher);
        let key = hasher.finish();
        if let Some(s) = self.paths.get(&key) {
            return *s;
        }
        self.path_misses += 1;
        let sprite = (|| {
            let mut mask = tiny_skia::Mask::new(w, h)?;
            match (fill, stroke) {
                (Some(rule), None) => {
                    mask.fill_path(path, rule, true, tiny_skia::Transform::identity())
                }
                (None, Some(stroke)) => {
                    let outline = path.stroke(stroke, 1.0)?;
                    mask.fill_path(
                        &outline,
                        tiny_skia::FillRule::Winding,
                        true,
                        tiny_skia::Transform::identity(),
                    );
                }
                _ => return None,
            }
            let data = mask.data().to_vec();
            if data.iter().all(|&v| v == 0) {
                return None;
            }
            self.atlas.insert(w, h, 0, 0, data)
        })();
        self.paths.insert(key, sprite);
        sprite
    }
}
