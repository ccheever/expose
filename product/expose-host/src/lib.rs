//! Host product slice: scripted scenario fixture, application-side input
//! handling, and the scenario runner shared by the binary and the tests.
//!
// @ref LLP 0138#workstream-c-build-a-host-runnable-product-slice — the
// versioned scenario fixture (text plus a moving rectangle over
// fixed timesteps) is the determinism gate: it must render to identical
// per-backend golden-image hashes across runs.

use std::time::Instant;

use expose_input::{InputEvent, Key, KeyEvent, KeyState, PointerPhase, RoutedEvent};
use expose_metrics::{BuildIdentity, HostIdentity, MemoryRecord, MetricsReport, ScenarioIdentity};
use expose_scene::backend::RenderBackend;
use expose_scene::{Color, Content, LayerId, Op, Rect, Scene, SurfaceId, Transaction, Transform};
use expose_semantics::{Action, Node, NodeId, Role, SemanticsTree};

pub const SCENARIO_NAME: &str = "moving-rect";
pub const SCENARIO_VERSION: u32 = 2;

pub const WIDTH: u32 = 320;
pub const HEIGHT: u32 = 240;
/// Number of fixed animation timesteps (frames) in the scenario.
pub const TIMESTEPS: u32 = 8;
/// Horizontal translation of the moving rectangle per timestep.
pub const STEP_DX: f32 = 32.0;

pub const ROOT_SURFACE: SurfaceId = SurfaceId(1);
pub const STATUS_SURFACE: SurfaceId = SurfaceId(2);
pub const BG_LAYER: LayerId = LayerId(1);
pub const TITLE_LAYER: LayerId = LayerId(2);
pub const MOVING_LAYER: LayerId = LayerId(3);
pub const STATUS_BG_LAYER: LayerId = LayerId(4);
pub const STATUS_TEXT_LAYER: LayerId = LayerId(5);

pub const MOVING_COLOR: Color = Color::rgb(230, 120, 20);
/// Color the moving rectangle switches to when the root surface is tapped.
pub const TAPPED_COLOR: Color = Color::rgb(40, 120, 230);

/// The initial scene as a single scripted transaction: a root surface with a
/// bitmap-glyph title and a clipped, translucent moving rectangle; plus a
/// status surface, exercising multi-surface hit-testing and focus.
pub fn initial_transaction() -> Transaction {
    Transaction::new()
        .push(Op::CreateSurface {
            surface: ROOT_SURFACE,
            rect: Rect::new(0.0, 0.0, 320.0, 216.0),
        })
        .push(Op::CreateLayer {
            surface: ROOT_SURFACE,
            layer: BG_LAYER,
            rect: Rect::new(0.0, 0.0, 320.0, 216.0),
            content: Content::Solid(Color::rgb(24, 24, 24)),
        })
        .push(Op::CreateLayer {
            surface: ROOT_SURFACE,
            layer: TITLE_LAYER,
            rect: Rect::new(16.0, 16.0, 36.0, 8.0),
            content: Content::GlyphBlocks {
                text: "EXPOSE".to_string(),
                color: Color::rgb(235, 235, 235),
            },
        })
        .push(Op::CreateLayer {
            surface: ROOT_SURFACE,
            layer: MOVING_LAYER,
            rect: Rect::new(16.0, 120.0, 24.0, 24.0),
            content: Content::Solid(MOVING_COLOR),
        })
        .push(Op::SetOpacity {
            layer: MOVING_LAYER,
            opacity: 0.75,
        })
        // Clip shaves the top 4px off the moving rect so clipping is
        // visibly exercised in the goldens.
        .push(Op::SetClip {
            layer: MOVING_LAYER,
            clip: Some(Rect::new(0.0, 124.0, 320.0, 92.0)),
        })
        .push(Op::CreateSurface {
            surface: STATUS_SURFACE,
            rect: Rect::new(0.0, 216.0, 320.0, 24.0),
        })
        .push(Op::CreateLayer {
            surface: STATUS_SURFACE,
            layer: STATUS_BG_LAYER,
            rect: Rect::new(0.0, 0.0, 320.0, 24.0),
            content: Content::Solid(Color::rgb(48, 48, 48)),
        })
        .push(Op::CreateLayer {
            surface: STATUS_SURFACE,
            layer: STATUS_TEXT_LAYER,
            rect: Rect::new(8.0, 6.0, 18.0, 8.0),
            content: Content::GlyphBlocks {
                text: "OK".to_string(),
                color: Color::rgb(120, 220, 120),
            },
        })
}

/// The animation transaction for timestep `step` (0-based): the moving
/// rectangle translates `STEP_DX` further per step.
pub fn step_transaction(step: u32) -> Transaction {
    Transaction::new().push(Op::SetTransform {
        layer: MOVING_LAYER,
        transform: Transform::translate(step as f32 * STEP_DX, 0.0),
    })
}

/// Application-side handling of routed input: turns events into scene
/// transactions. Key events act on the focused surface; a pointer-down on
/// the root surface recolors the moving rectangle.
pub fn handle_routed_event(scene: &Scene, routed: &RoutedEvent) -> Option<Transaction> {
    match (routed.surface, routed.event) {
        (
            s,
            InputEvent::Key(KeyEvent {
                key: Key::ArrowRight,
                state: KeyState::Pressed,
            }),
        ) if s == ROOT_SURFACE => Some(nudge_moving_layer(scene, STEP_DX)),
        (
            s,
            InputEvent::Key(KeyEvent {
                key: Key::ArrowLeft,
                state: KeyState::Pressed,
            }),
        ) if s == ROOT_SURFACE => Some(nudge_moving_layer(scene, -STEP_DX)),
        (s, InputEvent::Pointer(p)) if s == ROOT_SURFACE && p.phase == PointerPhase::Down => {
            Some(Transaction::new().push(Op::SetContent {
                layer: MOVING_LAYER,
                content: Content::Solid(TAPPED_COLOR),
            }))
        }
        (
            s,
            InputEvent::Key(KeyEvent {
                key: Key::Enter,
                state: KeyState::Pressed,
            }),
        ) if s == STATUS_SURFACE => Some(Transaction::new().push(Op::SetContent {
            layer: STATUS_TEXT_LAYER,
            content: Content::GlyphBlocks {
                text: "ACK".to_string(),
                color: Color::rgb(220, 220, 120),
            },
        })),
        _ => None,
    }
}

fn nudge_moving_layer(scene: &Scene, dx: f32) -> Transaction {
    let current = scene
        .layer(MOVING_LAYER)
        .map(|l| l.transform)
        .unwrap_or(Transform::IDENTITY);
    Transaction::new().push(Op::SetTransform {
        layer: MOVING_LAYER,
        transform: Transform::translate(current.tx + dx, current.ty),
    })
}

/// The semantic tree describing the scenario UI in its initial state.
pub fn scenario_semantics() -> SemanticsTree {
    scenario_semantics_with_status("OK")
}

/// Derive the semantic status label from the same scene content that is
/// rendered. This prevents input-driven visual state from diverging from the
/// accessibility/product tree.
///
/// @ref LLP 0138#workstream-c-build-a-host-runnable-product-slice — visual and
/// semantic fixtures share stable state rather than evolving independently.
pub fn scenario_semantics_for_scene(scene: &Scene) -> SemanticsTree {
    let status = match scene.layer(STATUS_TEXT_LAYER).map(|layer| &layer.content) {
        Some(Content::GlyphBlocks { text, .. }) => text.as_str(),
        _ => "",
    };
    scenario_semantics_with_status(status)
}

fn scenario_semantics_with_status(status: &str) -> SemanticsTree {
    SemanticsTree::new(
        Node::new(NodeId(1), Role::Window)
            .label("Expose Host")
            .child(Node::new(NodeId(2), Role::Text).label("EXPOSE"))
            .child(
                Node::new(NodeId(3), Role::Button)
                    .label("Move")
                    .action(Action::Focus)
                    .action(Action::Activate),
            )
            .child(
                Node::new(NodeId(4), Role::StatusBar)
                    .label("Status")
                    .child(Node::new(NodeId(5), Role::Text).label(status)),
            ),
    )
}

/// Result of driving the scripted scenario against a backend.
pub struct ScenarioRun {
    pub scene: Scene,
    /// One golden sha256 hex hash per timestep frame.
    pub frame_hashes: Vec<String>,
    pub metrics: MetricsReport,
}

/// Apply the scripted fixture and render all timesteps against `backend`,
/// collecting golden hashes and a metrics report.
pub fn run_scenario(backend: &mut dyn RenderBackend) -> ScenarioRun {
    run_scenario_at_size(backend, WIDTH, HEIGHT)
}

/// Run the same scene fixture against a caller-selected output size.
///
/// DRM callers use the exact active mode dimensions; the scene's product
/// geometry remains unchanged and the headless backend supplies explicit
/// transparent-black pixels outside its 320x240 fixture bounds.
pub fn run_scenario_at_size(
    backend: &mut dyn RenderBackend,
    width: u32,
    height: u32,
) -> ScenarioRun {
    let started = Instant::now();
    let mut metrics = MetricsReport::new(
        HostIdentity::detect(),
        BuildIdentity::new(env!("CARGO_PKG_NAME"), env!("CARGO_PKG_VERSION")),
        backend.name(),
        ScenarioIdentity {
            name: SCENARIO_NAME.to_string(),
            version: SCENARIO_VERSION,
        },
    );

    let mut scene = Scene::new();
    let txn = initial_transaction();
    let t0 = Instant::now();
    scene.apply(&txn).expect("initial transaction must apply");
    metrics
        .transaction_apply_us
        .push(t0.elapsed().as_micros() as u64);
    metrics.startup_us = started.elapsed().as_micros() as u64;

    let mut frame_hashes = Vec::with_capacity(TIMESTEPS as usize);
    for step in 0..TIMESTEPS {
        let txn = step_transaction(step);
        let t = Instant::now();
        scene.apply(&txn).expect("step transaction must apply");
        metrics
            .transaction_apply_us
            .push(t.elapsed().as_micros() as u64);

        let t = Instant::now();
        let frame = backend.render(&scene, width, height);
        metrics.frame_render_us.push(t.elapsed().as_micros() as u64);
        frame_hashes.push(frame.sha256_hex());
    }

    metrics.memory = MemoryRecord {
        frame_buffer_bytes: (width as u64) * (height as u64) * 4,
        scene_layer_count: scene.layer_count() as u64,
    };

    ScenarioRun {
        scene,
        frame_hashes,
        metrics,
    }
}
