//! The mask atlas: one square coverage texture (one byte a pixel) shared by
//! every glyph and rasterized path, packed in shelves. The producer packs
//! and rasterizes; the compositor only applies the uploads a frame carries.

use crate::AtlasUpload;

/// Where a mask sits in the atlas, and how it is placed relative to the
/// pen position it was rasterized for.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Sprite {
    pub x: u32,
    pub y: u32,
    pub w: u32,
    pub h: u32,
    /// Offset of the mask's top-left from the pen, pixels.
    pub left: i32,
    pub top: i32,
}

impl Sprite {
    /// Normalized texture coordinates in an atlas of side `size`.
    pub fn uv(&self, size: u32) -> [f32; 4] {
        let s = size as f32;
        [
            self.x as f32 / s,
            self.y as f32 / s,
            (self.x + self.w) as f32 / s,
            (self.y + self.h) as f32 / s,
        ]
    }
}

struct Shelf {
    y: u32,
    h: u32,
    x: u32,
}

/// A shelf packer over a square atlas with a one-pixel gutter.
pub struct Atlas {
    pub size: u32,
    shelves: Vec<Shelf>,
    next_y: u32,
    pending: Vec<AtlasUpload>,
    /// Bytes packed so far (for diagnostics).
    pub used: u64,
}

impl Atlas {
    pub fn new(size: u32) -> Atlas {
        Atlas {
            size,
            shelves: Vec::new(),
            next_y: 0,
            pending: Vec::new(),
            used: 0,
        }
    }

    /// Room for a `w`×`h` mask, or none when the atlas is full.
    pub fn alloc(&mut self, w: u32, h: u32) -> Option<(u32, u32)> {
        let (gw, gh) = (w + 1, h + 1);
        if gw > self.size || gh > self.size {
            return None;
        }
        // The lowest shelf it fits that wastes at most a third of its height.
        let mut best: Option<usize> = None;
        for (i, s) in self.shelves.iter().enumerate() {
            if s.h >= gh
                && s.h <= gh + gh / 2 + 2
                && s.x + gw <= self.size
                && best.is_none_or(|b| self.shelves[b].h > s.h)
            {
                best = Some(i);
            }
        }
        let i = match best {
            Some(i) => i,
            None => {
                if self.next_y + gh > self.size {
                    return None;
                }
                self.shelves.push(Shelf {
                    y: self.next_y,
                    h: gh,
                    x: 0,
                });
                self.next_y += gh;
                self.shelves.len() - 1
            }
        };
        let s = &mut self.shelves[i];
        let at = (s.x, s.y);
        s.x += gw;
        self.used += u64::from(w * h);
        Some(at)
    }

    /// Pack and queue a mask; none when it is empty or the atlas is full.
    pub fn insert(&mut self, w: u32, h: u32, left: i32, top: i32, data: Vec<u8>) -> Option<Sprite> {
        if w == 0 || h == 0 {
            return None;
        }
        let (x, y) = self.alloc(w, h)?;
        self.pending.push(AtlasUpload { x, y, w, h, data });
        Some(Sprite {
            x,
            y,
            w,
            h,
            left,
            top,
        })
    }

    /// The uploads queued since the last call.
    pub fn take_uploads(&mut self) -> Vec<AtlasUpload> {
        std::mem::take(&mut self.pending)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn packs_without_overlap() {
        let mut a = Atlas::new(64);
        let mut placed = Vec::new();
        for i in 0..40 {
            let (w, h) = (3 + i % 7, 4 + i % 5);
            if let Some((x, y)) = a.alloc(w, h) {
                placed.push((x, y, w, h));
            }
        }
        assert!(placed.len() > 20);
        for (i, a) in placed.iter().enumerate() {
            assert!(a.0 + a.2 <= 64 && a.1 + a.3 <= 64);
            for b in &placed[i + 1..] {
                let apart =
                    a.0 + a.2 <= b.0 || b.0 + b.2 <= a.0 || a.1 + a.3 <= b.1 || b.1 + b.3 <= a.1;
                assert!(apart, "{a:?} overlaps {b:?}");
            }
        }
    }

    #[test]
    fn full_atlas_refuses() {
        let mut a = Atlas::new(8);
        assert!(a.alloc(7, 7).is_some());
        assert!(a.alloc(7, 7).is_none());
    }
}
