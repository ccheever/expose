//! Input-boundary gate: synthetic keyboard and pointer events flow through
//! the logical input router to a surface and mutate scene state.

use expose_backend_headless::HeadlessBackend;
use expose_host::{
    handle_routed_event, initial_transaction, scenario_semantics_for_scene, MOVING_LAYER,
    ROOT_SURFACE, STATUS_SURFACE, STATUS_TEXT_LAYER, STEP_DX, TAPPED_COLOR,
};
use expose_input::{InputEvent, InputRouter, Key, KeyEvent, KeyState, PointerEvent, PointerPhase};
use expose_scene::backend::RenderBackend;
use expose_scene::{Content, Scene};

fn key(key: Key) -> InputEvent {
    InputEvent::Key(KeyEvent {
        key,
        state: KeyState::Pressed,
    })
}

fn pointer_down(x: f32, y: f32) -> InputEvent {
    InputEvent::Pointer(PointerEvent {
        x,
        y,
        phase: PointerPhase::Down,
    })
}

fn dispatch(scene: &mut Scene, router: &mut InputRouter, event: InputEvent) -> bool {
    let Some(routed) = router.route(scene, event) else {
        return false;
    };
    let Some(txn) = handle_routed_event(scene, &routed) else {
        return false;
    };
    scene.apply(&txn).expect("input transaction must apply");
    true
}

#[test]
fn key_events_reach_focused_surface_and_mutate_scene() {
    let mut scene = Scene::new();
    scene.apply(&initial_transaction()).unwrap();
    let mut router = InputRouter::new();

    // No focus yet: key is dropped, scene unchanged.
    assert!(!dispatch(&mut scene, &mut router, key(Key::ArrowRight)));

    // Pointer-down inside the root surface focuses it.
    assert!(dispatch(
        &mut scene,
        &mut router,
        pointer_down(160.0, 100.0)
    ));
    assert_eq!(router.focused_surface(), Some(ROOT_SURFACE));

    // Arrow keys now translate the moving layer through transactions.
    let before = scene.layer(MOVING_LAYER).unwrap().transform.tx;
    assert!(dispatch(&mut scene, &mut router, key(Key::ArrowRight)));
    assert!(dispatch(&mut scene, &mut router, key(Key::ArrowRight)));
    assert!(dispatch(&mut scene, &mut router, key(Key::ArrowLeft)));
    let after = scene.layer(MOVING_LAYER).unwrap().transform.tx;
    assert_eq!(after - before, STEP_DX);
}

#[test]
fn pointer_down_recolors_moving_layer_and_changes_pixels() {
    let mut scene = Scene::new();
    scene.apply(&initial_transaction()).unwrap();
    let mut router = InputRouter::new();
    let mut backend = HeadlessBackend::new();

    let before = backend.render(&scene, 320, 240).sha256_hex();
    assert!(dispatch(
        &mut scene,
        &mut router,
        pointer_down(160.0, 100.0)
    ));
    assert_eq!(
        scene.layer(MOVING_LAYER).unwrap().content,
        Content::Solid(TAPPED_COLOR)
    );
    let after = backend.render(&scene, 320, 240).sha256_hex();
    assert_ne!(before, after, "input must produce a visible state change");
}

#[test]
fn focus_moves_between_surfaces() {
    let mut scene = Scene::new();
    scene.apply(&initial_transaction()).unwrap();
    let mut router = InputRouter::new();
    let mut backend = HeadlessBackend::new();
    let before = backend.render(&scene, 320, 240).sha256_hex();

    // Tap the status surface (y >= 216) to focus it.
    router.route(&scene, pointer_down(10.0, 220.0)).unwrap();
    assert_eq!(router.focused_surface(), Some(STATUS_SURFACE));

    // Enter now targets the status surface and rewrites its text layer.
    assert!(dispatch(&mut scene, &mut router, key(Key::Enter)));
    match &scene.layer(STATUS_TEXT_LAYER).unwrap().content {
        Content::GlyphBlocks { text, .. } => assert_eq!(text, "ACK"),
        other => panic!("expected glyph blocks, got {other:?}"),
    }
    let after = backend.render(&scene, 320, 240).sha256_hex();
    assert_ne!(
        before, after,
        "OK to ACK must produce a visible pixel change"
    );
    assert!(
        scenario_semantics_for_scene(&scene)
            .dump()
            .contains("#5 text label=\"ACK\""),
        "semantic status must track the rendered scene"
    );

    // Arrow keys are root-surface bindings; focused on status they no-op.
    assert!(!dispatch(&mut scene, &mut router, key(Key::ArrowRight)));
}
