//! Expose's retained display lists.
//!
//! A display list is a run of instanced primitives in device pixels, each
//! one rounded rect (optionally a ring), an alpha mask from the shared mask
//! atlas (glyphs, rasterized paths) tinted by a colour, or a picture. Every
//! primitive carries its own rounded clip. The GPU compositor (`expose-gles`)
//! draws a list with one instanced draw per texture it samples; the CPU
//! compositor here ([`cpu`]) evaluates the same coverage per pixel, so a
//! headless run and the phone agree on what a frame is.
//!
//! A [`Frame`] is what the producer (the exact2 paint walk, `expose-exact2`)
//! hands the compositor once per display frame: the layers it recorded since
//! the last frame, the ones it no longer draws, mask and picture uploads,
//! and the frame's ordered drawing — immediate primitives and placed layers.
//! A layer is retained by the compositor until freed, so a list row that did
//! not change costs the producer nothing but its new offset.

pub mod atlas;
pub mod cpu;

use std::sync::Arc;

/// A rounded rect, or the ring between two rounded rects.
pub const SOLID: u32 = 0;
/// The mask atlas's coverage at `uv`, tinted by `color`.
pub const MASK: u32 = 1;
/// A premultiplied picture at `uv`, times `color`'s alpha, shaped by `rect`'s radii.
pub const IMAGE: u32 = 2;
/// A picture's alpha at `uv`, tinted by `color`, shaped by `rect`'s radii.
pub const TINT: u32 = 3;

/// A clip that clips nothing.
pub const NO_CLIP: [f32; 4] = [-1.0e9, -1.0e9, 1.0e9, 1.0e9];

/// One primitive. Rects are `[x0, y0, x1, y1]` in device pixels relative to
/// the list's origin; radii are top-left, top-right, bottom-right,
/// bottom-left. The layout is the GPU's vertex layout (120 bytes).
#[repr(C)]
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Instance {
    pub rect: [f32; 4],
    pub radii: [f32; 4],
    /// A ring's hole; none when `inner[2] <= inner[0]`.
    pub inner: [f32; 4],
    pub inner_radii: [f32; 4],
    /// Texture coordinates of `rect`'s corners (normalized).
    pub uv: [f32; 4],
    pub clip: [f32; 4],
    pub clip_radii: [f32; 4],
    /// Premultiplied RGBA.
    pub color: [u8; 4],
    /// [`SOLID`], [`MASK`], [`IMAGE`] or [`TINT`].
    pub kind: u32,
}

impl Instance {
    /// A filled rounded rect.
    pub fn solid(rect: [f32; 4], radii: [f32; 4], color: [u8; 4]) -> Instance {
        Instance {
            rect,
            radii,
            inner: [0.0; 4],
            inner_radii: [0.0; 4],
            uv: [0.0; 4],
            clip: NO_CLIP,
            clip_radii: [0.0; 4],
            color,
            kind: SOLID,
        }
    }

    /// A textured quad of `kind`.
    pub fn textured(kind: u32, rect: [f32; 4], uv: [f32; 4], color: [u8; 4]) -> Instance {
        Instance {
            uv,
            kind,
            ..Instance::solid(rect, [0.0; 4], color)
        }
    }

    /// The same, clipped to a rounded rect.
    pub fn clipped(mut self, clip: [f32; 4], radii: [f32; 4]) -> Instance {
        self.clip = clip;
        self.clip_radii = radii;
        self
    }

    /// Whether nothing of it can show (empty, transparent or clipped away).
    pub fn invisible(&self) -> bool {
        let r = self.rect;
        let c = self.clip;
        self.color[3] == 0 && self.kind != IMAGE
            || r[2] <= r[0]
            || r[3] <= r[1]
            || r[2] <= c[0]
            || r[0] >= c[2]
            || r[3] <= c[1]
            || r[1] >= c[3]
    }

    /// The pixels it can touch.
    pub fn bounds(&self) -> [f32; 4] {
        let r = self.rect;
        let c = self.clip;
        [
            r[0].max(c[0]),
            r[1].max(c[1]),
            r[2].min(c[2]),
            r[3].min(c[3]),
        ]
    }
}

/// A run of instances that sample one texture: 0 is none (the mask atlas
/// alone), anything else a picture's id.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Batch {
    pub texture: u32,
    pub start: u32,
    pub count: u32,
}

/// Primitives in drawing order, batched by the picture they sample.
#[derive(Clone, Debug, Default, PartialEq)]
pub struct DisplayList {
    pub instances: Vec<Instance>,
    pub batches: Vec<Batch>,
}

impl DisplayList {
    /// Append one primitive (dropped when it cannot show).
    pub fn push(&mut self, texture: u32, instance: Instance) {
        if instance.invisible() {
            return;
        }
        let at = self.instances.len() as u32;
        self.instances.push(instance);
        // The mask atlas is bound for every batch, so a primitive that samples
        // no picture joins any batch, and a batch that sampled none takes on
        // the first picture it meets: only a second picture starts a batch.
        match self.batches.last_mut() {
            Some(b) if b.texture == texture || texture == 0 => b.count += 1,
            Some(b) if b.texture == 0 => {
                b.texture = texture;
                b.count += 1;
            }
            _ => self.batches.push(Batch {
                texture,
                start: at,
                count: 1,
            }),
        }
    }

    pub fn is_empty(&self) -> bool {
        self.instances.is_empty()
    }

    pub fn clear(&mut self) {
        self.instances.clear();
        self.batches.clear();
    }

    /// The union of what its primitives can touch.
    pub fn bounds(&self) -> Option<[f32; 4]> {
        self.instances.iter().map(Instance::bounds).reduce(|a, b| {
            [
                a[0].min(b[0]),
                a[1].min(b[1]),
                a[2].max(b[2]),
                a[3].max(b[3]),
            ]
        })
    }
}

/// A rounded clip in device pixels.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Clip {
    pub rect: [f32; 4],
    pub radii: [f32; 4],
}

impl Clip {
    pub const NONE: Clip = Clip {
        rect: NO_CLIP,
        radii: [0.0; 4],
    };
}

/// One step of a frame's drawing.
#[derive(Clone, Debug, PartialEq)]
pub enum Op {
    /// Batches `[start, end)` of the frame's immediate list.
    Immediate { start: u32, end: u32 },
    /// A retained layer with its origin at `offset` (device pixels; the
    /// compositor rounds it to whole pixels), under `clip`.
    Layer {
        id: u32,
        offset: [f32; 2],
        clip: Clip,
    },
}

/// A picture's pixels: premultiplied RGBA, `width * 4` bytes a row.
pub trait Pixels: Send + Sync {
    fn rgba(&self) -> &[u8];
}

impl Pixels for Vec<u8> {
    fn rgba(&self) -> &[u8] {
        self
    }
}

/// A picture the compositor keeps until freed.
#[derive(Clone)]
pub struct ImageUpload {
    pub id: u32,
    pub width: u32,
    pub height: u32,
    pub pixels: Arc<dyn Pixels>,
}

impl std::fmt::Debug for ImageUpload {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        write!(f, "ImageUpload({} {}x{})", self.id, self.width, self.height)
    }
}

/// Coverage written into the mask atlas at `(x, y)`, `w` bytes a row.
#[derive(Clone, Debug, PartialEq)]
pub struct AtlasUpload {
    pub x: u32,
    pub y: u32,
    pub w: u32,
    pub h: u32,
    pub data: Vec<u8>,
}

/// One display frame for the compositor.
#[derive(Clone, Debug, Default)]
pub struct Frame {
    /// Device pixels.
    pub size: (u32, u32),
    /// Premultiplied clear colour.
    pub clear: [u8; 4],
    /// The mask atlas's side, pixels (square).
    pub atlas_size: u32,
    pub atlas: Vec<AtlasUpload>,
    pub images: Vec<ImageUpload>,
    pub images_freed: Vec<u32>,
    /// Layers recorded since the last frame (new or replacing none).
    pub layers: Vec<(u32, Arc<DisplayList>)>,
    /// Layers never drawn again.
    pub freed: Vec<u32>,
    /// This frame's primitives not in any layer.
    pub immediate: DisplayList,
    pub ops: Vec<Op>,
}

impl Frame {
    /// This frame and an earlier one never presented, as one: the earlier
    /// frame's retained changes (layers, uploads, frees) carried, the later
    /// drawing kept. A producer holds frames back this way until it has a
    /// window to present to. Ids are never reused, so a layer or picture
    /// made in the earlier frame and freed in this one simply never goes.
    pub fn after(mut self, earlier: Frame) -> Frame {
        use std::collections::HashSet;
        let made: HashSet<u32> = earlier.layers.iter().map(|(id, _)| *id).collect();
        let freed: HashSet<u32> = self.freed.iter().copied().collect();
        let mut layers: Vec<_> = earlier
            .layers
            .into_iter()
            .filter(|(id, _)| !freed.contains(id))
            .collect();
        layers.append(&mut self.layers);
        self.layers = layers;
        let mut gone = earlier.freed;
        gone.extend(self.freed.iter().copied().filter(|id| !made.contains(id)));
        self.freed = gone;

        let uploaded: HashSet<u32> = earlier.images.iter().map(|i| i.id).collect();
        let dropped: HashSet<u32> = self.images_freed.iter().copied().collect();
        let mut images: Vec<_> = earlier
            .images
            .into_iter()
            .filter(|i| !dropped.contains(&i.id))
            .collect();
        images.append(&mut self.images);
        self.images = images;
        let mut images_freed = earlier.images_freed;
        images_freed.extend(
            self.images_freed
                .iter()
                .copied()
                .filter(|id| !uploaded.contains(id)),
        );
        self.images_freed = images_freed;

        let mut atlas = earlier.atlas;
        atlas.append(&mut self.atlas);
        self.atlas = atlas;
        self
    }
}

/// Straight RGBA to premultiplied, times an opacity.
pub fn premultiply(c: [u8; 4], opacity: f32) -> [u8; 4] {
    let a = (c[3] as f32 * opacity.clamp(0.0, 1.0)).round();
    let m = |v: u8| ((v as f32) * a / 255.0).round() as u8;
    [m(c[0]), m(c[1]), m(c[2]), a as u8]
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn instance_is_the_gpu_layout() {
        assert_eq!(std::mem::size_of::<Instance>(), 120);
    }

    #[test]
    fn batches_split_by_texture() {
        let mut d = DisplayList::default();
        let q = Instance::solid([0.0, 0.0, 4.0, 4.0], [0.0; 4], [255; 4]);
        d.push(0, q);
        d.push(0, q);
        d.push(7, Instance { kind: IMAGE, ..q });
        d.push(0, q);
        d.push(9, Instance { kind: IMAGE, ..q });
        assert_eq!(
            d.batches,
            vec![
                Batch {
                    texture: 7,
                    start: 0,
                    count: 4
                },
                Batch {
                    texture: 9,
                    start: 4,
                    count: 1
                },
            ]
        );
    }

    #[test]
    fn held_back_frames_merge() {
        let list = || Arc::new(DisplayList::default());
        let earlier = Frame {
            layers: vec![(1, list()), (2, list())],
            freed: vec![9],
            atlas: vec![AtlasUpload {
                x: 0,
                y: 0,
                w: 1,
                h: 1,
                data: vec![1],
            }],
            ..Frame::default()
        };
        let later = Frame {
            layers: vec![(3, list())],
            freed: vec![2, 8],
            atlas: vec![AtlasUpload {
                x: 1,
                y: 0,
                w: 1,
                h: 1,
                data: vec![2],
            }],
            ..Frame::default()
        };
        let f = later.after(earlier);
        assert_eq!(
            f.layers.iter().map(|(id, _)| *id).collect::<Vec<_>>(),
            vec![1, 3]
        );
        assert_eq!(f.freed, vec![9, 8], "2 was made and freed while held back");
        assert_eq!(f.atlas.len(), 2);
    }

    #[test]
    fn invisible_primitives_are_dropped() {
        let mut d = DisplayList::default();
        d.push(0, Instance::solid([0.0, 0.0, 4.0, 4.0], [0.0; 4], [0; 4]));
        d.push(0, Instance::solid([0.0, 0.0, 0.0, 4.0], [0.0; 4], [255; 4]));
        d.push(
            0,
            Instance::solid([0.0, 0.0, 4.0, 4.0], [0.0; 4], [255; 4])
                .clipped([10.0, 10.0, 20.0, 20.0], [0.0; 4]),
        );
        assert!(d.is_empty());
    }
}
