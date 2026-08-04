#![cfg(feature = "window")]

//! Native-adapter causal-chain gate.
//!
//! @ref LLP 0138#workstream-c-build-a-host-runnable-product-slice — sampled
//! host input must cross the shared router/application/transaction boundaries
//! and produce deterministic visible pixels.

use expose_backend_window::{SampledPointerAdapter, WindowBackend};
use expose_host::{handle_routed_event, initial_transaction, MOVING_LAYER, TAPPED_COLOR};
use expose_input::InputRouter;
use expose_scene::backend::RenderBackend;
use expose_scene::{Content, Scene};

#[test]
fn sampled_native_pointer_reaches_application_and_changes_pixels() {
    let mut scene = Scene::new();
    scene.apply(&initial_transaction()).unwrap();
    let mut adapter = SampledPointerAdapter::new();
    let mut router = InputRouter::new();
    let mut backend = WindowBackend::new();
    let before = backend.render(&scene, 320, 240).sha256_hex();

    let events = adapter.sample(true, Some((160.0, 100.0)));
    assert_eq!(events.len(), 1);
    for event in events {
        let routed = router.route(&scene, event).expect("pointer must hit root");
        let transaction =
            handle_routed_event(&scene, &routed).expect("application must handle pointer-down");
        scene
            .apply(&transaction)
            .expect("input transaction must apply");
    }

    assert_eq!(
        scene.layer(MOVING_LAYER).unwrap().content,
        Content::Solid(TAPPED_COLOR)
    );
    let after = backend.render(&scene, 320, 240).sha256_hex();
    assert_ne!(
        before, after,
        "sampled-adapter input must change software-rendered frame pixels"
    );
}
