//! Scene graph for the Expose product slice.
//!
//! Stable surface/layer identities, transforms, clipping, opacity, and a
//! minimal transaction format, per the base-slice requirements.
//!
// @ref LLP 0138#workstream-c-build-a-host-runnable-product-slice — the scene
// graph is a product interface: fixtures built against it must run unchanged
// on the host backend and any future phone backend.

pub mod backend;
pub mod hash;

/// Stable identity of a surface (a top-level composited region, e.g. an app
/// window or the status bar). Identities are assigned by the client and never
/// reused within a scene.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash, PartialOrd, Ord)]
pub struct SurfaceId(pub u64);

/// Stable identity of a layer within a surface.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash, PartialOrd, Ord)]
pub struct LayerId(pub u64);

/// Axis-aligned rectangle. Coordinates are logical pixels.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Rect {
    pub x: f32,
    pub y: f32,
    pub w: f32,
    pub h: f32,
}

impl Rect {
    pub const fn new(x: f32, y: f32, w: f32, h: f32) -> Self {
        Rect { x, y, w, h }
    }

    pub fn contains(&self, px: f32, py: f32) -> bool {
        px >= self.x && px < self.x + self.w && py >= self.y && py < self.y + self.h
    }
}

/// Minimal 2D transform: scale then translate. Rotation/skew are a later
/// increment; the transaction format leaves room for them without breaking
/// existing fixtures (new op variants, not changed ones).
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Transform {
    pub sx: f32,
    pub sy: f32,
    pub tx: f32,
    pub ty: f32,
}

impl Transform {
    pub const IDENTITY: Transform = Transform {
        sx: 1.0,
        sy: 1.0,
        tx: 0.0,
        ty: 0.0,
    };

    pub const fn translate(tx: f32, ty: f32) -> Self {
        Transform {
            sx: 1.0,
            sy: 1.0,
            tx,
            ty,
        }
    }

    /// Apply to a point: scale about the origin, then translate.
    pub fn apply(&self, x: f32, y: f32) -> (f32, f32) {
        (x * self.sx + self.tx, y * self.sy + self.ty)
    }
}

/// Non-premultiplied RGBA color.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Color {
    pub r: u8,
    pub g: u8,
    pub b: u8,
    pub a: u8,
}

impl Color {
    pub const fn rgb(r: u8, g: u8, b: u8) -> Self {
        Color { r, g, b, a: 255 }
    }

    pub const fn rgba(r: u8, g: u8, b: u8, a: u8) -> Self {
        Color { r, g, b, a }
    }
}

/// Which typographic voice a run of styled text asks for.
///
/// The display role is the rationed attention voice: alerts, boot and
/// recovery, onboarding, the lock-screen clock and a dialog's single primary
/// action. The renderer sets a display string in the display face only when
/// that face covers every character in it. Otherwise the whole string goes to
/// the text face at no less than Semibold. It never switches faces within a
/// string.
///
/// @ref LLP 0006#font-loading-and-fallback — display falls back per string, never per glyph
/// @ref LLP 0159#coverage-and-whole-string-fallback — the display face's use sites
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub enum TextRole {
    /// Recurring interface and reading text, set in the system text face.
    #[default]
    Text,
    /// Display text, set in the display face when it covers the string.
    Display,
}

/// What a layer draws.
#[derive(Clone, Debug, PartialEq)]
pub enum Content {
    /// Solid fill of the layer rect.
    Solid(Color),
    /// Deterministic rounded fill with an optional inside border.
    ///
    /// @ref LLP 0143#admitted-vertical — the Exact counter's radius and
    /// border are producer-visible output and may not be silently flattened.
    RoundedRect {
        fill: Color,
        border: Option<Color>,
        border_width: f32,
        radius: f32,
    },
    /// Deterministic text. The base host renderer uses dependency-free fixed
    /// bitmap glyphs so versioned fixtures do not vary with installed fonts,
    /// locale, hinting, or antialiasing.
    GlyphBlocks { text: String, color: Color },
    /// Text with explicit producer-selected size and weight. The deterministic
    /// fixture renderer quantizes these values to 5x7 pixel blocks; the opt-in
    /// CPU text renderer consumes them as real Exposure Sans metrics.
    ///
    /// @ref LLP 0143#admitted-vertical — preserve the Exact counter's
    /// font-size/weight values without consulting ambient host fonts.
    /// @ref LLP 0157#2-real-text — real text is additive to fixture pixels.
    StyledGlyphBlocks {
        text: String,
        color: Color,
        font_size: f32,
        font_weight: u16,
        /// The voice the producer asks for; the fixture renderer ignores it.
        role: TextRole,
    },
}

/// A layer: the unit of transform/clip/opacity within a surface. Sibling
/// order is z-order (later layers composite on top).
#[derive(Clone, Debug, PartialEq)]
pub struct Layer {
    pub id: LayerId,
    /// Geometry in surface-local coordinates, before `transform`.
    pub rect: Rect,
    pub transform: Transform,
    /// Optional clip in surface-local (post-transform) coordinates. Layers
    /// are always additionally clipped to their surface bounds.
    pub clip: Option<Rect>,
    /// 0.0 (transparent) ..= 1.0 (opaque). Values outside are clamped at
    /// render time.
    pub opacity: f32,
    pub content: Content,
}

/// A surface: a top-level composited region positioned in screen coordinates.
#[derive(Clone, Debug, PartialEq)]
pub struct Surface {
    pub id: SurfaceId,
    pub rect: Rect,
    pub layers: Vec<Layer>,
}

/// The retained scene. Surface order is z-order (later surfaces on top).
#[derive(Clone, Debug, Default, PartialEq)]
pub struct Scene {
    surfaces: Vec<Surface>,
}

/// Version of the transaction format. Fixtures record the version they were
/// authored against so golden hashes stay meaningful as the format evolves.
// @ref LLP 0138#workstream-c-build-a-host-runnable-product-slice — versioned
// scenario fixtures are the objective trigger for the determinism gate.
pub const TRANSACTION_FORMAT_VERSION: u32 = 1;

/// One mutation of the scene.
#[derive(Clone, Debug, PartialEq)]
pub enum Op {
    CreateSurface {
        surface: SurfaceId,
        rect: Rect,
    },
    DestroySurface {
        surface: SurfaceId,
    },
    CreateLayer {
        surface: SurfaceId,
        layer: LayerId,
        rect: Rect,
        content: Content,
    },
    // @ref LLP 0138#bounded-hermesfabric-gate — Fabric Delete must retire
    // the exact stable layer rather than leave executable stale scene state.
    DestroyLayer {
        layer: LayerId,
    },
    SetLayerRect {
        layer: LayerId,
        rect: Rect,
    },
    SetTransform {
        layer: LayerId,
        transform: Transform,
    },
    SetClip {
        layer: LayerId,
        clip: Option<Rect>,
    },
    SetOpacity {
        layer: LayerId,
        opacity: f32,
    },
    SetContent {
        layer: LayerId,
        content: Content,
    },
}

/// An atomic batch of scene mutations. Either every op applies or none do.
#[derive(Clone, Debug, PartialEq)]
pub struct Transaction {
    pub version: u32,
    pub ops: Vec<Op>,
}

impl Transaction {
    pub fn new() -> Self {
        Transaction {
            version: TRANSACTION_FORMAT_VERSION,
            ops: Vec::new(),
        }
    }

    pub fn push(mut self, op: Op) -> Self {
        self.ops.push(op);
        self
    }
}

impl Default for Transaction {
    fn default() -> Self {
        Transaction::new()
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum TransactionError {
    UnsupportedVersion(u32),
    DuplicateSurface(SurfaceId),
    DuplicateLayer(LayerId),
    UnknownSurface(SurfaceId),
    UnknownLayer(LayerId),
}

impl std::fmt::Display for TransactionError {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        match self {
            TransactionError::UnsupportedVersion(v) => {
                write!(f, "unsupported transaction format version {v}")
            }
            TransactionError::DuplicateSurface(s) => write!(f, "duplicate surface {}", s.0),
            TransactionError::DuplicateLayer(l) => write!(f, "duplicate layer {}", l.0),
            TransactionError::UnknownSurface(s) => write!(f, "unknown surface {}", s.0),
            TransactionError::UnknownLayer(l) => write!(f, "unknown layer {}", l.0),
        }
    }
}

impl std::error::Error for TransactionError {}

impl Scene {
    pub fn new() -> Self {
        Scene::default()
    }

    /// Surfaces in z-order (bottom first).
    pub fn surfaces(&self) -> &[Surface] {
        &self.surfaces
    }

    pub fn surface(&self, id: SurfaceId) -> Option<&Surface> {
        self.surfaces.iter().find(|s| s.id == id)
    }

    pub fn layer(&self, id: LayerId) -> Option<&Layer> {
        self.surfaces
            .iter()
            .flat_map(|s| s.layers.iter())
            .find(|l| l.id == id)
    }

    pub fn layer_count(&self) -> usize {
        self.surfaces.iter().map(|s| s.layers.len()).sum()
    }

    /// Topmost surface containing the point, in screen coordinates.
    pub fn surface_at(&self, x: f32, y: f32) -> Option<SurfaceId> {
        self.surfaces
            .iter()
            .rev()
            .find(|s| s.rect.contains(x, y))
            .map(|s| s.id)
    }

    /// Apply a transaction atomically: on error the scene is unchanged.
    pub fn apply(&mut self, txn: &Transaction) -> Result<(), TransactionError> {
        if txn.version != TRANSACTION_FORMAT_VERSION {
            return Err(TransactionError::UnsupportedVersion(txn.version));
        }
        let mut staged = self.clone();
        for op in &txn.ops {
            staged.apply_op(op)?;
        }
        *self = staged;
        Ok(())
    }

    fn layer_mut(&mut self, id: LayerId) -> Option<&mut Layer> {
        self.surfaces
            .iter_mut()
            .flat_map(|s| s.layers.iter_mut())
            .find(|l| l.id == id)
    }

    fn apply_op(&mut self, op: &Op) -> Result<(), TransactionError> {
        match op {
            Op::CreateSurface { surface, rect } => {
                if self.surface(*surface).is_some() {
                    return Err(TransactionError::DuplicateSurface(*surface));
                }
                self.surfaces.push(Surface {
                    id: *surface,
                    rect: *rect,
                    layers: Vec::new(),
                });
                Ok(())
            }
            Op::DestroySurface { surface } => {
                let before = self.surfaces.len();
                self.surfaces.retain(|s| s.id != *surface);
                if self.surfaces.len() == before {
                    return Err(TransactionError::UnknownSurface(*surface));
                }
                Ok(())
            }
            Op::CreateLayer {
                surface,
                layer,
                rect,
                content,
            } => {
                if self.layer(*layer).is_some() {
                    return Err(TransactionError::DuplicateLayer(*layer));
                }
                let target = self
                    .surfaces
                    .iter_mut()
                    .find(|s| s.id == *surface)
                    .ok_or(TransactionError::UnknownSurface(*surface))?;
                target.layers.push(Layer {
                    id: *layer,
                    rect: *rect,
                    transform: Transform::IDENTITY,
                    clip: None,
                    opacity: 1.0,
                    content: content.clone(),
                });
                Ok(())
            }
            Op::DestroyLayer { layer } => {
                for surface in &mut self.surfaces {
                    let before = surface.layers.len();
                    surface.layers.retain(|candidate| candidate.id != *layer);
                    if surface.layers.len() != before {
                        return Ok(());
                    }
                }
                Err(TransactionError::UnknownLayer(*layer))
            }
            Op::SetLayerRect { layer, rect } => {
                self.layer_mut(*layer)
                    .ok_or(TransactionError::UnknownLayer(*layer))?
                    .rect = *rect;
                Ok(())
            }
            Op::SetTransform { layer, transform } => {
                self.layer_mut(*layer)
                    .ok_or(TransactionError::UnknownLayer(*layer))?
                    .transform = *transform;
                Ok(())
            }
            Op::SetClip { layer, clip } => {
                self.layer_mut(*layer)
                    .ok_or(TransactionError::UnknownLayer(*layer))?
                    .clip = *clip;
                Ok(())
            }
            Op::SetOpacity { layer, opacity } => {
                self.layer_mut(*layer)
                    .ok_or(TransactionError::UnknownLayer(*layer))?
                    .opacity = *opacity;
                Ok(())
            }
            Op::SetContent { layer, content } => {
                self.layer_mut(*layer)
                    .ok_or(TransactionError::UnknownLayer(*layer))?
                    .content = content.clone();
                Ok(())
            }
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn styled_text_defaults_to_the_text_role() {
        assert_eq!(TextRole::default(), TextRole::Text);
    }

    fn base_txn() -> Transaction {
        Transaction::new()
            .push(Op::CreateSurface {
                surface: SurfaceId(1),
                rect: Rect::new(0.0, 0.0, 100.0, 100.0),
            })
            .push(Op::CreateLayer {
                surface: SurfaceId(1),
                layer: LayerId(10),
                rect: Rect::new(10.0, 10.0, 20.0, 20.0),
                content: Content::Solid(Color::rgb(255, 0, 0)),
            })
    }

    #[test]
    fn transaction_applies_atomically() {
        let mut scene = Scene::new();
        scene.apply(&base_txn()).unwrap();
        assert_eq!(scene.layer_count(), 1);

        // A transaction with a bad op after a good op must change nothing.
        let bad = Transaction::new()
            .push(Op::SetOpacity {
                layer: LayerId(10),
                opacity: 0.5,
            })
            .push(Op::SetOpacity {
                layer: LayerId(999),
                opacity: 0.5,
            });
        let before = scene.clone();
        assert_eq!(
            scene.apply(&bad),
            Err(TransactionError::UnknownLayer(LayerId(999)))
        );
        assert_eq!(scene, before);
        assert_eq!(scene.layer(LayerId(10)).unwrap().opacity, 1.0);
    }

    #[test]
    fn version_mismatch_rejected() {
        let mut scene = Scene::new();
        let mut txn = base_txn();
        txn.version = 99;
        assert_eq!(
            scene.apply(&txn),
            Err(TransactionError::UnsupportedVersion(99))
        );
    }

    #[test]
    fn surface_hit_test_is_topmost() {
        let mut scene = Scene::new();
        scene.apply(&base_txn()).unwrap();
        scene
            .apply(&Transaction::new().push(Op::CreateSurface {
                surface: SurfaceId(2),
                rect: Rect::new(50.0, 50.0, 100.0, 100.0),
            }))
            .unwrap();
        assert_eq!(scene.surface_at(60.0, 60.0), Some(SurfaceId(2)));
        assert_eq!(scene.surface_at(10.0, 10.0), Some(SurfaceId(1)));
        assert_eq!(scene.surface_at(300.0, 300.0), None);
    }

    #[test]
    fn transform_applies_scale_then_translate() {
        let t = Transform {
            sx: 2.0,
            sy: 3.0,
            tx: 5.0,
            ty: 7.0,
        };
        assert_eq!(t.apply(1.0, 1.0), (7.0, 10.0));
    }

    #[test]
    fn layer_destruction_is_atomic_and_rejects_unknown_ids() {
        let mut scene = Scene::new();
        scene.apply(&base_txn()).unwrap();
        scene
            .apply(&Transaction::new().push(Op::DestroyLayer { layer: LayerId(10) }))
            .unwrap();
        assert_eq!(scene.layer(LayerId(10)), None);

        let before = scene.clone();
        assert_eq!(
            scene.apply(&Transaction::new().push(Op::DestroyLayer {
                layer: LayerId(999),
            })),
            Err(TransactionError::UnknownLayer(LayerId(999)))
        );
        assert_eq!(scene, before);
    }
}
