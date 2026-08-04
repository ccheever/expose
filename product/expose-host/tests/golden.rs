//! Deterministic-render gate: the versioned scenario fixture must render to
//! identical golden sha256 hashes on every run.
//!
// @ref LLP 0138#workstream-c-build-a-host-runnable-product-slice — the
// determinism gate compares per-backend golden-image hashes; these constants
// are the goldens for the headless backend at scenario moving-rect v2.

use expose_backend_headless::HeadlessBackend;
#[cfg(feature = "window")]
use expose_backend_window::WindowBackend;
use expose_host::{run_scenario, SCENARIO_VERSION, TIMESTEPS};
use expose_scene::backend::RenderBackend;

/// Golden hashes for backend "headless", scenario "moving-rect" v2,
/// 320x240 RGBA8, one per timestep. Regenerate by running the
/// `expose-host` binary and updating both this table and
/// `SCENARIO_VERSION` if the fixture intentionally changed.
const GOLDEN_HASHES: [&str; 8] = [
    "6ff2f64daef8eafa1250e44874ead6265716decc9c771fb9ec993fa59420b7a0",
    "17cc5ce0100283737f69da543e80f39996638d3d8f3fca45fe8181ecdb2bd61b",
    "65e37ef9b5decbd8d9d715ea68c83812bdad35ddd5cbb2caeb3cc9818f0708b0",
    "cc0d6ade8c17f2bea5b1040ba76e4cd2a9464efc63aeafb216b8334ba6e336ca",
    "495e79302088b20b59926fab41731f895b98f70f6766d26a39fa9f82938630bb",
    "c78bbd6e6ca62b60c2b1e18fcefba24ba353f2af6627a7ebf8e32e287eae9e1c",
    "793484b792f3383286484dba30b874b4001375540c8699c5641d84e92e4ff2a7",
    "925707ca700f0ba28dcd62a77f4d7680f7886d5eaf27fe353d6be2e83f549295",
];

fn assert_scenario_goldens(backend: &mut dyn RenderBackend, expected_backend: &str) {
    assert_eq!(SCENARIO_VERSION, 2, "goldens are for scenario v2");
    assert_eq!(TIMESTEPS as usize, GOLDEN_HASHES.len());
    let run = run_scenario(backend);
    let hashes: Vec<&str> = run.frame_hashes.iter().map(String::as_str).collect();
    assert_eq!(hashes, GOLDEN_HASHES);
    assert_eq!(run.metrics.backend, expected_backend);
}

#[test]
fn headless_scenario_renders_to_golden_hashes() {
    assert_scenario_goldens(&mut HeadlessBackend::new(), "headless");
}

#[test]
#[cfg(feature = "window")]
fn window_scenario_renders_to_golden_hashes() {
    assert_scenario_goldens(&mut WindowBackend::new(), "window");
}

#[test]
fn repeated_runs_are_identical() {
    let a = run_scenario(&mut HeadlessBackend::new());
    let b = run_scenario(&mut HeadlessBackend::new());
    assert_eq!(a.frame_hashes, b.frame_hashes);
    assert_eq!(a.scene, b.scene);
}
