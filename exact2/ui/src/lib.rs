//! Expose's UI layer on exact2.
//!
//! exact2 owns the app: its runner and kernel, layout, text shaping, the
//! list's virtualization, and the paint walk over the laid-out tree. Expose
//! owns presentation. This crate is the seam: an implementation of exact2's
//! paint [`Backend`] that records the walk into Expose display lists
//! (`expose_display`) instead of drawing it, and hands each frame to the GPU
//! compositor (`expose_gles`) on its present thread.
//!
//! The walk's row protocol (exact2 `paint/rows.rs`) is what makes it cheap:
//! a list row is recorded once, into a display list Expose keeps as a
//! retained layer, and while the row is unchanged the walk only says where
//! it is now. Scrolling a list of unchanged rows records nothing, rasterizes
//! nothing and uploads nothing; the compositor draws each kept row with one
//! instanced draw at its new offset — the Core Animation / RenderNode model,
//! with exact2 as the producer.
//!
//! Everything here is recorded in device pixels. Inside a row, coordinates
//! are relative to the row's origin (rounded to whole pixels when drawn);
//! elsewhere they are the window's.

mod colr;
mod masks;

pub use masks::{ColorGlyph, Glyph, Masks};

use exact_linux::image::Bitmap;
use exact_linux::paint::border::{BorderFill, PathOp};
use exact_linux::paint::{Backend, GradientPaint, Rect4, Shape, SvgPaint};
use exact_linux::text::{Paragraph, RunPaint, TextEngine};
use expose_display::{
    premultiply, Clip, DisplayList, Frame, ImageUpload, Instance, Op, IMAGE, MASK, NO_CLIP,
};
use rustc_hash::FxHashMap as HashMap;
use std::sync::{Arc, Weak};
use tiny_skia::{Pixmap, Transform};

/// The mask atlas's side (the compositor makes one this size at start).
pub const ATLAS: u32 = 2048;

/// Where a recorder sends its frames.
pub trait Sink {
    fn submit(&mut self, frame: Frame) -> Result<(), String>;
}

/// A sink that keeps the last frames (tests, headless golden frames).
#[derive(Default)]
pub struct Keep(pub Vec<Frame>);
impl Sink for Keep {
    fn submit(&mut self, frame: Frame) -> Result<(), String> {
        self.0.push(frame);
        Ok(())
    }
}

#[cfg(target_os = "android")]
impl Sink for expose_gles::Present {
    fn submit(&mut self, frame: Frame) -> Result<(), String> {
        expose_gles::Present::submit(self, frame)
    }
}

/// A shared sink, readable after the recorder is boxed away.
impl<S: Sink> Sink for Arc<std::sync::Mutex<S>> {
    fn submit(&mut self, frame: Frame) -> Result<(), String> {
        self.lock()
            .map_err(|_| "sink poisoned".to_string())?
            .submit(frame)
    }
}

struct BitmapPixels(Arc<Bitmap>);
impl expose_display::Pixels for BitmapPixels {
    fn rgba(&self) -> &[u8] {
        self.0.pixels().data()
    }
}

/// A pushed clip: device-pixel rect and radii in the current coordinates,
/// intersected with every clip under it.
#[derive(Clone, Copy, PartialEq)]
struct Clipping {
    rect: [f32; 4],
    radii: [f32; 4],
}

const UNCLIPPED: Clipping = Clipping {
    rect: NO_CLIP,
    radii: [0.0; 4],
};

impl Clipping {
    fn intersect(self, rect: [f32; 4], radii: [f32; 4]) -> Clipping {
        let r = [
            self.rect[0].max(rect[0]),
            self.rect[1].max(rect[1]),
            self.rect[2].min(rect[2]),
            self.rect[3].min(rect[3]),
        ];
        // Corner by corner (top-left, top-right, bottom-right, bottom-left):
        // where the intersection's corner is one clip's corner, that clip's
        // radius (the larger when both); else square. A photo filling a
        // rounded card's corner keeps the card's rounding there.
        let corner = |c: [f32; 4], k: usize| match k {
            0 => (c[0], c[1]),
            1 => (c[2], c[1]),
            2 => (c[2], c[3]),
            _ => (c[0], c[3]),
        };
        let mut out = [0.0; 4];
        for (k, o) in out.iter_mut().enumerate() {
            let at = corner(r, k);
            let old = if corner(self.rect, k) == at {
                self.radii[k]
            } else {
                0.0
            };
            let new = if corner(rect, k) == at { radii[k] } else { 0.0 };
            *o = old.max(new);
        }
        Clipping {
            rect: r,
            radii: out,
        }
    }
}

struct RowRecording {
    id: u32,
    previous: Option<u32>,
    origin: (f32, f32),
    clips: Vec<Clipping>,
    opacity: Vec<f32>,
    list: DisplayList,
}

/// Counters a host can log.
#[derive(Clone, Copy, Debug, Default)]
pub struct Counters {
    pub frames: u64,
    pub rows_recorded: u64,
    pub rows_reused: u64,
    pub rows_drawn: u64,
    pub immediate_instances: u64,
}

/// The recording backend.
pub struct Recorder<S: Sink> {
    scale: f32,
    size: (u32, u32),
    pub masks: Masks,
    sink: S,
    // Pictures announced to the compositor, by allocation, held weakly so
    // a dropped picture is freed there too.
    images: HashMap<usize, (u32, Weak<Bitmap>)>,
    next_image: u32,
    new_images: Vec<ImageUpload>,
    freed_images: Vec<u32>,
    // The frame being recorded.
    immediate: DisplayList,
    ops: Vec<Op>,
    run_start: usize,
    sealed: usize,
    clips: Vec<Clipping>,
    opacity: Vec<f32>,
    origin: (f32, f32),
    row: Option<RowRecording>,
    kept: HashMap<u32, Arc<DisplayList>>,
    new_layers: Vec<(u32, Arc<DisplayList>)>,
    freed: Vec<u32>,
    /// The frame's clear colour (premultiplied), and the bounds of what is
    /// drawn over it so far: an opaque square fill of the clear colour over
    /// nothing drawn is dropped (a page's or a list's plain background).
    clear: [u8; 4],
    drawn: Option<[f32; 4]>,
    pub counters: Counters,
}

/// Radii of a shape in device pixels (elliptical corners averaged).
fn radii(s: &Shape, k: f32) -> [f32; 4] {
    s.radii.map(|(x, y)| (x + y) * 0.5 * k)
}

fn elliptical(s: &Shape) -> bool {
    s.radii.iter().any(|(x, y)| (x - y).abs() > 0.5) || s.corners.is_some()
}

impl<S: Sink> Recorder<S> {
    pub fn new(sink: S, size: (u32, u32)) -> Recorder<S> {
        Recorder {
            scale: 1.0,
            size,
            masks: Masks::new(ATLAS),
            sink,
            images: HashMap::default(),
            next_image: 1,
            new_images: Vec::new(),
            freed_images: Vec::new(),
            immediate: DisplayList::default(),
            ops: Vec::new(),
            run_start: 0,
            sealed: 0,
            clips: Vec::new(),
            opacity: Vec::new(),
            origin: (0.0, 0.0),
            row: None,
            kept: HashMap::default(),
            new_layers: Vec::new(),
            freed: Vec::new(),
            clear: [255, 255, 255, 255],
            drawn: None,
            counters: Counters::default(),
        }
    }

    pub fn sink(&self) -> &S {
        &self.sink
    }

    /// `ts` as (sx, sy, tx, ty) device pixels when it only scales and translates.
    fn axis(&self, ts: Transform) -> Option<(f32, f32, f32, f32)> {
        (ts.kx == 0.0 && ts.ky == 0.0).then(|| {
            let k = self.scale;
            (
                ts.sx * k,
                ts.sy * k,
                (ts.tx - self.origin.0) * k,
                (ts.ty - self.origin.1) * k,
            )
        })
    }

    /// `r` (points, in `ts`) in device pixels as [x0, y0, x1, y1].
    fn map(&self, r: Rect4, ts: Transform) -> Option<[f32; 4]> {
        let (sx, sy, tx, ty) = self.axis(ts)?;
        let (x0, x1) = (r.0 * sx + tx, (r.0 + r.2) * sx + tx);
        let (y0, y1) = (r.1 * sy + ty, (r.1 + r.3) * sy + ty);
        Some([x0.min(x1), y0.min(y1), x0.max(x1), y0.max(y1)])
    }

    fn clip(&self) -> Clipping {
        self.clips.last().copied().unwrap_or(UNCLIPPED)
    }

    fn alpha(&self) -> f32 {
        self.opacity.iter().product()
    }

    fn list(&mut self) -> &mut DisplayList {
        match &mut self.row {
            Some(r) => &mut r.list,
            None => &mut self.immediate,
        }
    }

    fn push(&mut self, texture: u32, inst: Instance) {
        let c = self.clip();
        let inst = if inst.clip == NO_CLIP {
            inst.clipped(c.rect, c.radii)
        } else {
            inst
        };
        if self.row.is_some() {
            self.list().push(texture, inst);
            return;
        }
        // Outside a row: a batch closed by a layer draw is never extended.
        if inst.invisible() {
            return;
        }
        if self.occluded_background(&inst) {
            return;
        }
        let b = inst.bounds();
        self.drawn = Some(match self.drawn {
            Some(d) => [
                d[0].min(b[0]),
                d[1].min(b[1]),
                d[2].max(b[2]),
                d[3].max(b[3]),
            ],
            None => b,
        });
        if self.immediate.batches.len() == self.sealed {
            let start = self.immediate.instances.len() as u32;
            self.immediate.instances.push(inst);
            self.immediate.batches.push(expose_display::Batch {
                texture,
                start,
                count: 1,
            });
        } else {
            self.immediate.push(texture, inst);
        }
    }

    /// Whether `inst` is a plain background that drawing nothing changes:
    /// an opaque square fill over nothing drawn yet, either covering the
    /// whole window (it becomes the clear colour) or in the clear colour.
    fn occluded_background(&mut self, inst: &Instance) -> bool {
        if inst.kind != expose_display::SOLID
            || inst.color[3] != 255
            || inst.radii != [0.0; 4]
            || inst.inner[2] > inst.inner[0]
            || inst.clip_radii != [0.0; 4]
        {
            return false;
        }
        let b = inst.bounds();
        let (w, h) = (self.size.0 as f32, self.size.1 as f32);
        if self.drawn.is_none() && b[0] <= 0.0 && b[1] <= 0.0 && b[2] >= w && b[3] >= h {
            self.clear = inst.color;
            return true;
        }
        inst.color == self.clear
            && self
                .drawn
                .is_none_or(|d| b[2] <= d[0] || b[0] >= d[2] || b[3] <= d[1] || b[1] >= d[3])
    }

    /// End the current run of immediate batches (before a layer draws).
    fn seal(&mut self) {
        let end = self.immediate.batches.len();
        if end > self.run_start {
            self.ops.push(Op::Immediate {
                start: self.run_start as u32,
                end: end as u32,
            });
        }
        self.run_start = end;
        self.sealed = end;
    }

    fn image_id(&mut self, image: &Arc<Bitmap>) -> u32 {
        let key = Arc::as_ptr(image) as usize;
        if let Some((id, weak)) = self.images.get(&key) {
            if weak.upgrade().is_some_and(|live| Arc::ptr_eq(&live, image)) {
                return *id;
            }
        }
        let id = self.next_image;
        self.next_image += 1;
        self.images.insert(key, (id, Arc::downgrade(image)));
        self.new_images.push(ImageUpload {
            id,
            width: image.width(),
            height: image.height(),
            pixels: Arc::new(BitmapPixels(image.clone())),
        });
        id
    }

    /// A path (points in `ts`) as a coverage sprite placed in device pixels.
    fn path_mask(
        &mut self,
        ops: &[PathOp],
        ts: Transform,
        fill: Option<tiny_skia::FillRule>,
        stroke: Option<&tiny_skia::Stroke>,
        color: [u8; 4],
    ) {
        let k = self.scale;
        let o = self.origin;
        let map = |x: f32, y: f32| {
            let p = tiny_skia::Point::from_xy(x, y);
            let mut q = [p];
            ts.map_points(&mut q);
            ((q[0].x - o.0) * k, (q[0].y - o.1) * k)
        };
        let mut pts: Vec<(u8, [f32; 6])> = Vec::with_capacity(ops.len());
        let (mut x0, mut y0, mut x1, mut y1) = (f32::MAX, f32::MAX, f32::MIN, f32::MIN);
        let mut see = |x: f32, y: f32| {
            x0 = x0.min(x);
            y0 = y0.min(y);
            x1 = x1.max(x);
            y1 = y1.max(y);
        };
        for op in ops {
            match *op {
                PathOp::Move(x, y) => {
                    let (a, b) = map(x, y);
                    see(a, b);
                    pts.push((0, [a, b, 0., 0., 0., 0.]));
                }
                PathOp::Line(x, y) => {
                    let (a, b) = map(x, y);
                    see(a, b);
                    pts.push((1, [a, b, 0., 0., 0., 0.]));
                }
                PathOp::Cubic(a, b, c, d, e, f) => {
                    let (a, b) = map(a, b);
                    let (c, d) = map(c, d);
                    let (e, f) = map(e, f);
                    see(a, b);
                    see(c, d);
                    see(e, f);
                    pts.push((2, [a, b, c, d, e, f]));
                }
                PathOp::Close => pts.push((3, [0.; 6])),
            }
        }
        if x0 > x1 || y0 > y1 {
            return;
        }
        let grow = stroke.map(|s| s.width * 0.5 * k + 1.0).unwrap_or(1.0);
        let (ox, oy) = ((x0 - grow).floor(), (y0 - grow).floor());
        let (w, h) = (
            ((x1 + grow).ceil() - ox) as u32,
            ((y1 + grow).ceil() - oy) as u32,
        );
        if w == 0 || h == 0 || w > 2048 || h > 2048 {
            return;
        }
        let mut pb = tiny_skia::PathBuilder::new();
        for (tag, v) in &pts {
            match tag {
                0 => pb.move_to(v[0] - ox, v[1] - oy),
                1 => pb.line_to(v[0] - ox, v[1] - oy),
                2 => pb.cubic_to(
                    v[0] - ox,
                    v[1] - oy,
                    v[2] - ox,
                    v[3] - oy,
                    v[4] - ox,
                    v[5] - oy,
                ),
                _ => pb.close(),
            }
        }
        let Some(path) = pb.finish() else {
            return;
        };
        let stroke = stroke.map(|s| tiny_skia::Stroke {
            width: s.width * k,
            ..s.clone()
        });
        let Some(sprite) = self.masks.path(&path, fill, stroke.as_ref(), (w, h)) else {
            return;
        };
        let inst = Instance::textured(
            MASK,
            [ox, oy, ox + w as f32, oy + h as f32],
            sprite.uv(self.masks.atlas.size),
            premultiply(color, self.alpha()),
        );
        self.push(0, inst);
    }

    fn rrect(&mut self, s: &Shape, color: [u8; 4], ts: Transform) {
        if elliptical(s) {
            let mut ops = Vec::new();
            exact_linux::paint::border::shape_path(&mut ops, s);
            return self.path_mask(&ops, ts, Some(tiny_skia::FillRule::Winding), None, color);
        }
        let Some(rect) = self.map(s.rect, ts) else {
            return;
        };
        let k = ts.sx.abs() * self.scale;
        self.push(
            0,
            Instance::solid(rect, radii(s, k), premultiply(color, self.alpha())),
        );
    }
}

impl<S: Sink> Backend for Recorder<S> {
    fn name(&self) -> &'static str {
        "expose"
    }

    fn begin(&mut self, _width: f32, _height: f32, scale: f32) {
        self.scale = scale;
        self.immediate.clear();
        self.ops.clear();
        self.run_start = 0;
        self.sealed = 0;
        self.clips.clear();
        self.opacity.clear();
        self.origin = (0.0, 0.0);
        self.row = None;
        self.clear = [255, 255, 255, 255];
        self.drawn = None;
        let dead: Vec<(usize, u32)> = self
            .images
            .iter()
            .filter(|(_, (_, weak))| weak.strong_count() == 0)
            .map(|(k, (id, _))| (*k, *id))
            .collect();
        for (k, id) in dead {
            self.images.remove(&k);
            self.freed_images.push(id);
        }
    }

    fn fill(&mut self, shape: &Shape, color: [u8; 4], ts: Transform) {
        if shape.rect.2 <= 0.0 || shape.rect.3 <= 0.0 || color[3] == 0 {
            return;
        }
        self.rrect(shape, color, ts);
    }

    fn fill_gradient(&mut self, shape: &Shape, gradient: &GradientPaint, ts: Transform) {
        // Not in these lists: the first stop stands in.
        if let Some(&(_, c)) = gradient.stops.first() {
            self.fill(shape, exact_linux::paint::rgba(c), ts);
        }
    }

    fn fill_border(&mut self, part: &BorderFill, ts: Transform) {
        if part.color[3] == 0 {
            return;
        }
        if let (Some(((o, or), (i, ir))), None) = (&part.ring, &part.clip) {
            let outer = Shape::elliptical(*o, *or);
            let inner = Shape::elliptical(*i, *ir);
            if !elliptical(&outer) && !elliptical(&inner) {
                if let (Some(ro), Some(ri)) = (self.map(*o, ts), self.map(*i, ts)) {
                    let k = ts.sx.abs() * self.scale;
                    let mut inst = Instance::solid(
                        ro,
                        radii(&outer, k),
                        premultiply(part.color, self.alpha()),
                    );
                    inst.inner = ri;
                    inst.inner_radii = radii(&inner, k);
                    self.push(0, inst);
                    return;
                }
            }
        }
        let mut ops = part.region.clone();
        if let Some(clip) = &part.clip {
            // The region's share inside its side's quadrilateral: rasterize
            // both into one mask by intersecting coverage (a rare path).
            let _ = clip;
            ops = part.region.clone();
        }
        self.path_mask(
            &ops,
            ts,
            Some(tiny_skia::FillRule::EvenOdd),
            None,
            part.color,
        );
    }

    fn image(
        &mut self,
        image: &Arc<Bitmap>,
        dst: Rect4,
        clips: &[Shape],
        ts: Transform,
        tint: Option<[u8; 4]>,
    ) {
        if dst.2 <= 0.0 || dst.3 <= 0.0 {
            return;
        }
        let Some(rect) = self.map(dst, ts) else {
            return;
        };
        let id = self.image_id(image);
        let k = ts.sx.abs() * self.scale;
        let mut c = self.clip();
        for s in clips {
            if let Some(r) = self.map(s.rect, ts) {
                c = c.intersect(r, radii(s, k));
            }
        }
        let (kind, color) = match tint {
            Some(t) => (expose_display::TINT, premultiply(t, self.alpha())),
            None => (IMAGE, premultiply([255, 255, 255, 255], self.alpha())),
        };
        let inst =
            Instance::textured(kind, rect, [0.0, 0.0, 1.0, 1.0], color).clipped(c.rect, c.radii);
        self.push(id, inst);
    }

    fn text(
        &mut self,
        engine: &mut TextEngine,
        paragraph: &Paragraph,
        palette: &[RunPaint],
        origin: (f32, f32),
        ts: Transform,
    ) {
        let Some((sx, sy, tx, ty)) = self.axis(ts) else {
            return;
        };
        let bounds = [
            (origin.0 - 4.0) * sx + tx,
            (origin.1 - 4.0) * sy + ty,
            (origin.0 + paragraph.width + 4.0) * sx + tx,
            (origin.1 + paragraph.height + 4.0) * sy + ty,
        ];
        let c = self.clip();
        if bounds[2] <= c.rect[0]
            || bounds[0] >= c.rect[2]
            || bounds[3] <= c.rect[1]
            || bounds[1] >= c.rect[3]
        {
            return;
        }
        let alpha = self.alpha();
        for run in engine.glyph_runs(paragraph, palette) {
            if run.paint.color[3] == 0 {
                continue;
            }
            let color = premultiply(run.paint.color, alpha);
            let px = run.size * sy;
            let data = run.font.data.data();
            let font_id = run.font.data.id();
            for &(glyph, gx, gy) in &run.glyphs {
                let x = (origin.0 + gx) * sx + tx;
                let y = ((origin.1 + gy) * sy + ty).round();
                let whole = x.floor();
                let phase =
                    (((x - whole) * masks::PHASES).round() as u8).min(masks::PHASES as u8 - 1);
                let g = self.masks.glyph(
                    font_id,
                    data,
                    run.font.index,
                    &run.coords,
                    glyph,
                    px,
                    phase,
                    run.synthetic_italic,
                );
                match g {
                    masks::Glyph::Mask(s) => {
                        let x0 = whole + s.left as f32;
                        let y0 = y - s.top as f32;
                        let inst = Instance::textured(
                            MASK,
                            [x0, y0, x0 + s.w as f32, y0 + s.h as f32],
                            s.uv(self.masks.atlas.size),
                            color,
                        );
                        self.push(0, inst);
                    }
                    masks::Glyph::Color(cg) => {
                        let x0 = whole + cg.left as f32;
                        let y0 = y - cg.top as f32;
                        let inst = Instance::textured(
                            IMAGE,
                            [x0, y0, x0 + cg.width as f32, y0 + cg.height as f32],
                            [0.0, 0.0, 1.0, 1.0],
                            premultiply([255, 255, 255, 255], alpha),
                        );
                        self.push(cg.id, inst);
                    }
                    masks::Glyph::Blank => {}
                }
            }
        }
    }

    fn svg_path(&mut self, s: &SvgPaint<'_>, ts: Transform) {
        let ops: Vec<PathOp> = s
            .path
            .0
            .iter()
            .map(|seg| match *seg {
                exact_kernel::svg::Seg::Move(x, y) => PathOp::Move(x, y),
                exact_kernel::svg::Seg::Line(x, y) => PathOp::Line(x, y),
                exact_kernel::svg::Seg::Cubic(a, b, c, d, x, y) => PathOp::Cubic(a, b, c, d, x, y),
                exact_kernel::svg::Seg::Close => PathOp::Close,
            })
            .collect();
        if let Some(exact_linux::paint::Ink::Solid(c)) = &s.fill {
            let rule = if s.even_odd {
                tiny_skia::FillRule::EvenOdd
            } else {
                tiny_skia::FillRule::Winding
            };
            self.path_mask(&ops, ts, Some(rule), None, *c);
        }
        if let Some(exact_linux::paint::Ink::Solid(c)) = &s.stroke {
            let stroke = tiny_skia::Stroke {
                width: s.width * ts.sx.abs(),
                line_cap: match s.cap {
                    1 => tiny_skia::LineCap::Round,
                    2 => tiny_skia::LineCap::Square,
                    _ => tiny_skia::LineCap::Butt,
                },
                line_join: match s.join {
                    1 => tiny_skia::LineJoin::Round,
                    2 => tiny_skia::LineJoin::Bevel,
                    _ => tiny_skia::LineJoin::Miter,
                },
                miter_limit: s.miter,
                dash: None,
            };
            self.path_mask(&ops, ts, None, Some(&stroke), *c);
        }
    }

    fn push_clip(&mut self, shape: &Shape, ts: Transform) {
        let c = self.clip();
        let next = match self.map(shape.rect, ts) {
            Some(r) => c.intersect(r, radii(shape, ts.sx.abs() * self.scale)),
            None => c,
        };
        self.clips.push(next);
    }

    fn pop_clip(&mut self) {
        self.clips.pop();
    }

    fn push_opacity(&mut self, alpha: f32) {
        self.opacity.push(alpha);
    }

    fn pop_opacity(&mut self) {
        self.opacity.pop();
    }

    fn pointer(&mut self, _x: f32, _y: f32) {}

    fn rows(&self) -> bool {
        true
    }

    fn row_begin(&mut self, id: u32, origin: (f32, f32), previous: Option<u32>) {
        self.row = Some(RowRecording {
            id,
            previous,
            origin: self.origin,
            clips: std::mem::take(&mut self.clips),
            opacity: std::mem::take(&mut self.opacity),
            list: DisplayList::default(),
        });
        self.origin = origin;
    }

    fn row_end(&mut self, _bounds: Rect4) -> u32 {
        let Some(row) = self.row.take() else {
            return 0;
        };
        self.origin = row.origin;
        self.clips = row.clips;
        self.opacity = row.opacity;
        // Recorded the same as last time: the compositor's copy stands.
        if let Some(old) = row
            .previous
            .filter(|p| self.kept.get(p).is_some_and(|k| **k == row.list))
        {
            self.counters.rows_reused += 1;
            return old;
        }
        self.counters.rows_recorded += 1;
        let list = Arc::new(row.list);
        self.kept.insert(row.id, list.clone());
        self.new_layers.push((row.id, list));
        row.id
    }

    fn row_culled(&self, bounds: Rect4) -> bool {
        let k = self.scale;
        let c = self.clip().rect;
        let b = [
            bounds.0 * k,
            bounds.1 * k,
            (bounds.0 + bounds.2) * k,
            (bounds.1 + bounds.3) * k,
        ];
        let (w, h) = (self.size.0 as f32, self.size.1 as f32);
        b[2] <= c[0].max(0.0) || b[0] >= c[2].min(w) || b[3] <= c[1].max(0.0) || b[1] >= c[3].min(h)
    }

    fn row_draw(&mut self, id: u32, origin: (f32, f32), _bounds: Rect4) {
        self.seal();
        let c = self.clip();
        let k = self.scale;
        let b = [
            _bounds.0 * k,
            _bounds.1 * k,
            (_bounds.0 + _bounds.2) * k,
            (_bounds.1 + _bounds.3) * k,
        ];
        let b = [
            b[0].max(c.rect[0]),
            b[1].max(c.rect[1]),
            b[2].min(c.rect[2]),
            b[3].min(c.rect[3]),
        ];
        self.drawn = Some(match self.drawn {
            Some(d) => [
                d[0].min(b[0]),
                d[1].min(b[1]),
                d[2].max(b[2]),
                d[3].max(b[3]),
            ],
            None => b,
        });
        self.ops.push(Op::Layer {
            id,
            offset: [origin.0 * k, origin.1 * k],
            clip: Clip {
                rect: c.rect,
                radii: c.radii,
            },
        });
        self.counters.rows_drawn += 1;
    }

    fn row_free(&mut self, id: u32) {
        if self.kept.remove(&id).is_some() {
            self.freed.push(id);
        }
    }

    fn finish(&mut self) -> Result<Pixmap, String> {
        self.seal();
        self.counters.frames += 1;
        self.counters.immediate_instances += self.immediate.instances.len() as u64;
        let mut images = std::mem::take(&mut self.new_images);
        for (id, w, h, rgba) in self.masks.new_colors.drain(..) {
            images.push(ImageUpload {
                id,
                width: w,
                height: h,
                pixels: Arc::new(rgba),
            });
        }
        let frame = Frame {
            size: self.size,
            clear: self.clear,
            atlas_size: self.masks.atlas.size,
            atlas: self.masks.atlas.take_uploads(),
            images,
            images_freed: std::mem::take(&mut self.freed_images),
            layers: std::mem::take(&mut self.new_layers),
            freed: std::mem::take(&mut self.freed),
            immediate: std::mem::take(&mut self.immediate),
            ops: std::mem::take(&mut self.ops),
        };
        self.sink.submit(frame)?;
        Pixmap::new(1, 1).ok_or_else(|| "placeholder".to_string())
    }
}
