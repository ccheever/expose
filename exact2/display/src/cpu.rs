//! The CPU compositor: the GPU compositor's state and coverage math, one
//! pixel at a time. It keeps the same retained layers, mask atlas and
//! pictures, applies the same [`Frame`]s, and evaluates each primitive as
//! the fragment shader does (signed distance to a rounded rect, half a pixel
//! of antialiasing, premultiplied source-over), so a headless run shows what
//! the phone shows. It is the reference, not the fast path.

use crate::{DisplayList, Frame, Instance, Op, IMAGE, MASK, SOLID, TINT};
use std::collections::HashMap;
use std::sync::Arc;

struct Picture {
    w: u32,
    h: u32,
    pixels: Arc<dyn crate::Pixels>,
}

/// Retained compositor state, and the last frame's pixels.
#[derive(Default)]
pub struct Compositor {
    layers: HashMap<u32, Arc<DisplayList>>,
    pictures: HashMap<u32, Picture>,
    atlas: Vec<u8>,
    atlas_size: u32,
    /// Premultiplied RGBA, `size.0 * 4` bytes a row.
    pub pixels: Vec<u8>,
    pub size: (u32, u32),
}

/// Signed distance from `p` to a rounded rect (negative inside).
pub fn sd_rrect(p: [f32; 2], r: [f32; 4], radii: [f32; 4]) -> f32 {
    let c = [(r[0] + r[2]) * 0.5, (r[1] + r[3]) * 0.5];
    let h = [(r[2] - r[0]) * 0.5, (r[3] - r[1]) * 0.5];
    let q = [p[0] - c[0], p[1] - c[1]];
    let rr = match (q[0] < 0.0, q[1] < 0.0) {
        (true, true) => radii[0],
        (false, true) => radii[1],
        (false, false) => radii[2],
        (true, false) => radii[3],
    };
    let rr = rr.min(h[0]).min(h[1]).max(0.0);
    let d = [q[0].abs() - h[0] + rr, q[1].abs() - h[1] + rr];
    let outside = (d[0].max(0.0).powi(2) + d[1].max(0.0).powi(2)).sqrt();
    d[0].max(d[1]).min(0.0) + outside - rr
}

fn coverage(d: f32) -> f32 {
    (0.5 - d).clamp(0.0, 1.0)
}

impl Compositor {
    pub fn new() -> Compositor {
        Compositor::default()
    }

    /// Take a frame's retained changes and draw it.
    pub fn apply(&mut self, frame: &Frame) {
        if self.atlas_size != frame.atlas_size {
            self.atlas_size = frame.atlas_size;
            self.atlas = vec![0; (frame.atlas_size * frame.atlas_size) as usize];
        }
        for u in &frame.atlas {
            for row in 0..u.h {
                let src = &u.data[(row * u.w) as usize..((row + 1) * u.w) as usize];
                let at = ((u.y + row) * self.atlas_size + u.x) as usize;
                self.atlas[at..at + u.w as usize].copy_from_slice(src);
            }
        }
        for id in &frame.images_freed {
            self.pictures.remove(id);
        }
        for i in &frame.images {
            self.pictures.insert(
                i.id,
                Picture {
                    w: i.width,
                    h: i.height,
                    pixels: i.pixels.clone(),
                },
            );
        }
        for id in &frame.freed {
            self.layers.remove(id);
        }
        for (id, list) in &frame.layers {
            self.layers.insert(*id, list.clone());
        }
        self.size = frame.size;
        let (w, h) = frame.size;
        self.pixels.clear();
        self.pixels.resize((w * h * 4) as usize, 0);
        for px in self.pixels.chunks_exact_mut(4) {
            px.copy_from_slice(&frame.clear);
        }
        for op in &frame.ops {
            match op {
                Op::Immediate { start, end } => {
                    for b in &frame.immediate.batches[*start as usize..*end as usize] {
                        for inst in &frame.immediate.instances
                            [b.start as usize..(b.start + b.count) as usize]
                        {
                            self.draw(inst, b.texture, [0.0, 0.0], None);
                        }
                    }
                }
                Op::Layer { id, offset, clip } => {
                    let Some(list) = self.layers.get(id).cloned() else {
                        continue;
                    };
                    let offset = [offset[0].round(), offset[1].round()];
                    for b in &list.batches {
                        for inst in &list.instances[b.start as usize..(b.start + b.count) as usize]
                        {
                            self.draw(inst, b.texture, offset, Some(clip));
                        }
                    }
                }
            }
        }
    }

    fn sample_atlas(&self, u: f32, v: f32) -> f32 {
        let s = self.atlas_size as f32;
        let x = ((u * s) as i64).clamp(0, self.atlas_size as i64 - 1) as u32;
        let y = ((v * s) as i64).clamp(0, self.atlas_size as i64 - 1) as u32;
        self.atlas[(y * self.atlas_size + x) as usize] as f32 / 255.0
    }

    fn sample_picture(&self, id: u32, u: f32, v: f32) -> [f32; 4] {
        let Some(p) = self.pictures.get(&id) else {
            return [0.0; 4];
        };
        let x = ((u * p.w as f32 - 0.5).round() as i64).clamp(0, p.w as i64 - 1) as u32;
        let y = ((v * p.h as f32 - 0.5).round() as i64).clamp(0, p.h as i64 - 1) as u32;
        let at = ((y * p.w + x) * 4) as usize;
        let px = &p.pixels.rgba()[at..at + 4];
        [
            px[0] as f32 / 255.0,
            px[1] as f32 / 255.0,
            px[2] as f32 / 255.0,
            px[3] as f32 / 255.0,
        ]
    }

    fn draw(
        &mut self,
        inst: &Instance,
        texture: u32,
        offset: [f32; 2],
        clip: Option<&crate::Clip>,
    ) {
        let r = inst.rect;
        let pad = if inst.kind == SOLID { 1.0 } else { 0.0 };
        let b = inst.bounds();
        let (w, h) = (self.size.0 as f32, self.size.1 as f32);
        let x0 = (b[0] - pad + offset[0]).floor().max(0.0) as u32;
        let y0 = (b[1] - pad + offset[1]).floor().max(0.0) as u32;
        let x1 = (b[2] + pad + offset[0]).ceil().min(w).max(0.0) as u32;
        let y1 = (b[3] + pad + offset[1]).ceil().min(h).max(0.0) as u32;
        let color = inst.color.map(|c| c as f32 / 255.0);
        for py in y0..y1 {
            for px in x0..x1 {
                let dev = [px as f32 + 0.5, py as f32 + 0.5];
                let p = [dev[0] - offset[0], dev[1] - offset[1]];
                let mut cov = 1.0;
                if inst.kind != MASK {
                    cov *= coverage(sd_rrect(p, r, inst.radii));
                }
                if inst.inner[2] > inst.inner[0] {
                    cov *= (0.5 + sd_rrect(p, inst.inner, inst.inner_radii)).clamp(0.0, 1.0);
                }
                cov *= coverage(sd_rrect(p, inst.clip, inst.clip_radii));
                if let Some(c) = clip {
                    cov *= coverage(sd_rrect(dev, c.rect, c.radii));
                }
                if cov <= 0.0 {
                    continue;
                }
                let t = [
                    (p[0] - r[0]) / (r[2] - r[0]).max(1e-6),
                    (p[1] - r[1]) / (r[3] - r[1]).max(1e-6),
                ];
                let uv = [
                    inst.uv[0] + (inst.uv[2] - inst.uv[0]) * t[0],
                    inst.uv[1] + (inst.uv[3] - inst.uv[1]) * t[1],
                ];
                let src = match inst.kind {
                    MASK => color.map(|c| c * self.sample_atlas(uv[0], uv[1])),
                    IMAGE => self
                        .sample_picture(texture, uv[0], uv[1])
                        .map(|c| c * color[3]),
                    TINT => {
                        let a = self.sample_picture(texture, uv[0], uv[1])[3];
                        color.map(|c| c * a)
                    }
                    _ => color,
                };
                let at = ((py * self.size.0 + px) * 4) as usize;
                let dst = &mut self.pixels[at..at + 4];
                let sa = src[3] * cov;
                for k in 0..4 {
                    let s = src[k] * cov;
                    let d = dst[k] as f32 / 255.0;
                    dst[k] = ((s + d * (1.0 - sa)) * 255.0).round().clamp(0.0, 255.0) as u8;
                }
            }
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::{premultiply, Batch, Clip};

    fn frame(w: u32, h: u32) -> Frame {
        Frame {
            size: (w, h),
            clear: [255, 255, 255, 255],
            atlas_size: 16,
            ..Frame::default()
        }
    }

    #[test]
    fn distance_to_a_rounded_rect() {
        let r = [0.0, 0.0, 10.0, 10.0];
        assert!(sd_rrect([5.0, 5.0], r, [0.0; 4]) < 0.0);
        assert!((sd_rrect([12.0, 5.0], r, [0.0; 4]) - 2.0).abs() < 1e-5);
        // The corner is cut by a radius-5 arc: (0.5, 0.5) is outside it.
        assert!(sd_rrect([0.5, 0.5], r, [5.0; 4]) > 0.0);
    }

    #[test]
    fn a_layer_draws_at_its_offset_under_its_clip() {
        let mut c = Compositor::new();
        let mut list = DisplayList::default();
        list.push(
            0,
            Instance::solid(
                [0.0, 0.0, 4.0, 4.0],
                [0.0; 4],
                premultiply([255, 0, 0, 255], 1.0),
            ),
        );
        let mut f = frame(10, 10);
        f.layers.push((1, Arc::new(list)));
        f.ops.push(Op::Layer {
            id: 1,
            offset: [3.0, 2.0],
            clip: Clip {
                rect: [0.0, 0.0, 10.0, 5.0],
                radii: [0.0; 4],
            },
        });
        c.apply(&f);
        fn px(c: &Compositor, x: u32, y: u32) -> [u8; 3] {
            let at = ((y * 10 + x) * 4) as usize;
            [c.pixels[at], c.pixels[at + 1], c.pixels[at + 2]]
        }
        assert_eq!(px(&c, 3, 2), [255, 0, 0]);
        assert_eq!(px(&c, 6, 4), [255, 0, 0]);
        assert_eq!(px(&c, 6, 5), [255, 255, 255], "clipped below y = 5");
        assert_eq!(px(&c, 2, 2), [255, 255, 255]);
        // A later frame draws the retained layer without resending it.
        let mut g = frame(10, 10);
        g.ops.push(Op::Layer {
            id: 1,
            offset: [0.0, 0.0],
            clip: Clip::NONE,
        });
        c.apply(&g);
        assert_eq!(px(&c, 0, 0), [255, 0, 0]);
        assert_eq!(px(&c, 3, 3), [255, 0, 0]);
    }

    #[test]
    fn masks_tint_atlas_coverage() {
        let mut c = Compositor::new();
        let mut f = frame(4, 4);
        f.atlas.push(crate::AtlasUpload {
            x: 0,
            y: 0,
            w: 2,
            h: 1,
            data: vec![255, 128],
        });
        f.immediate.instances.push(Instance::textured(
            MASK,
            [0.0, 0.0, 2.0, 1.0],
            [0.0, 0.0, 2.0 / 16.0, 1.0 / 16.0],
            [0, 0, 0, 255],
        ));
        f.immediate.batches.push(Batch {
            texture: 0,
            start: 0,
            count: 1,
        });
        f.ops.push(Op::Immediate { start: 0, end: 1 });
        c.apply(&f);
        assert_eq!(c.pixels[0..3], [0, 0, 0]);
        assert!((120..=136).contains(&c.pixels[4]), "{}", c.pixels[4]);
    }
}
