//! Logical input boundary for the Expose product slice.
//!
// @ref LLP 0138#workstream-c-build-a-host-runnable-product-slice — keyboard
// and pointer events are routed through this one logical boundary; a phone
// backend feeds touch/key hardware events into the same router, so scene and
// application fixtures run unchanged on host and device.

use expose_scene::{Scene, SurfaceId};

/// Logical (layout-independent) keys. Extended as the slice grows.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Key {
    ArrowLeft,
    ArrowRight,
    ArrowUp,
    ArrowDown,
    Enter,
    Tab,
    Escape,
    Char(char),
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum KeyState {
    Pressed,
    Released,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct KeyEvent {
    pub key: Key,
    pub state: KeyState,
}

/// Pointer phase covers mouse and (later) touch with the same vocabulary.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum PointerPhase {
    Down,
    Moved,
    Up,
}

#[derive(Clone, Copy, Debug, PartialEq)]
pub struct PointerEvent {
    /// Screen coordinates, logical pixels.
    pub x: f32,
    pub y: f32,
    pub phase: PointerPhase,
}

#[derive(Clone, Copy, Debug, PartialEq)]
pub enum InputEvent {
    Key(KeyEvent),
    Pointer(PointerEvent),
}

/// Monotonic identity assigned before an event crosses the routing boundary.
///
/// @ref LLP 0138#bounded-hermesfabric-gate — the causal proof must carry one
/// host-issued event identity through Expose routing and into Fabric dispatch.
#[derive(Clone, Copy, Debug, PartialEq, Eq, PartialOrd, Ord, Hash)]
pub struct InputSequence(pub u64);

/// An event after routing: addressed to a specific surface. Pointer
/// coordinates are translated into surface-local space.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct RoutedEvent {
    pub sequence: InputSequence,
    pub surface: SurfaceId,
    pub event: InputEvent,
}

/// Routes raw input events to surfaces.
///
/// Policy in this increment: pointer events hit-test the topmost surface
/// under the cursor; a pointer-down moves keyboard focus to that surface;
/// key events go to the focused surface and are dropped when nothing is
/// focused.
#[derive(Clone, Debug)]
pub struct InputRouter {
    focus: Option<SurfaceId>,
    next_sequence: u64,
}

impl Default for InputRouter {
    fn default() -> Self {
        Self {
            focus: None,
            next_sequence: 1,
        }
    }
}

impl InputRouter {
    pub fn new() -> Self {
        InputRouter::default()
    }

    pub fn focused_surface(&self) -> Option<SurfaceId> {
        self.focus
    }

    pub fn set_focus(&mut self, surface: Option<SurfaceId>) {
        self.focus = surface;
    }

    /// Route one event against the current scene. Returns `None` when the
    /// event has no target (no focused surface / pointer misses everything).
    pub fn route(&mut self, scene: &Scene, event: InputEvent) -> Option<RoutedEvent> {
        match event {
            InputEvent::Key(_) => {
                let surface = self.focus?;
                self.finish_route(surface, event)
            }
            InputEvent::Pointer(p) => {
                let surface_id = scene.surface_at(p.x, p.y)?;
                if p.phase == PointerPhase::Down {
                    self.focus = Some(surface_id);
                }
                let surface = scene.surface(surface_id)?;
                let local = PointerEvent {
                    x: p.x - surface.rect.x,
                    y: p.y - surface.rect.y,
                    phase: p.phase,
                };
                self.finish_route(surface_id, InputEvent::Pointer(local))
            }
        }
    }

    fn finish_route(&mut self, surface: SurfaceId, event: InputEvent) -> Option<RoutedEvent> {
        let sequence = InputSequence(self.next_sequence);
        self.next_sequence = self.next_sequence.checked_add(1)?;
        Some(RoutedEvent {
            sequence,
            surface,
            event,
        })
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use expose_scene::{Op, Rect, Transaction};

    fn two_surface_scene() -> Scene {
        let mut scene = Scene::new();
        scene
            .apply(
                &Transaction::new()
                    .push(Op::CreateSurface {
                        surface: SurfaceId(1),
                        rect: Rect::new(0.0, 0.0, 100.0, 100.0),
                    })
                    .push(Op::CreateSurface {
                        surface: SurfaceId(2),
                        rect: Rect::new(50.0, 0.0, 100.0, 100.0),
                    }),
            )
            .unwrap();
        scene
    }

    #[test]
    fn key_events_require_focus() {
        let scene = two_surface_scene();
        let mut router = InputRouter::new();
        let key = InputEvent::Key(KeyEvent {
            key: Key::Enter,
            state: KeyState::Pressed,
        });
        assert_eq!(router.route(&scene, key), None);

        router.set_focus(Some(SurfaceId(2)));
        let routed = router.route(&scene, key).unwrap();
        assert_eq!(routed.sequence, InputSequence(1));
        assert_eq!(routed.surface, SurfaceId(2));
    }

    #[test]
    fn pointer_down_hits_topmost_and_moves_focus() {
        let scene = two_surface_scene();
        let mut router = InputRouter::new();
        // (60, 10) is inside both surfaces; surface 2 is on top.
        let routed = router
            .route(
                &scene,
                InputEvent::Pointer(PointerEvent {
                    x: 60.0,
                    y: 10.0,
                    phase: PointerPhase::Down,
                }),
            )
            .unwrap();
        assert_eq!(routed.sequence, InputSequence(1));
        assert_eq!(routed.surface, SurfaceId(2));
        // Coordinates are surface-local.
        match routed.event {
            InputEvent::Pointer(p) => {
                assert_eq!((p.x, p.y), (10.0, 10.0));
            }
            _ => panic!("expected pointer event"),
        }
        assert_eq!(router.focused_surface(), Some(SurfaceId(2)));
    }

    #[test]
    fn pointer_miss_routes_nowhere() {
        let scene = two_surface_scene();
        let mut router = InputRouter::new();
        assert_eq!(
            router.route(
                &scene,
                InputEvent::Pointer(PointerEvent {
                    x: 500.0,
                    y: 500.0,
                    phase: PointerPhase::Down,
                }),
            ),
            None
        );
        assert_eq!(router.focused_surface(), None);
    }
}
