//! Deterministic-render gate: the versioned scenario fixture must render to
//! identical golden sha256 hashes on every run.
//!
// @ref LLP 0138#workstream-c-build-a-host-runnable-product-slice — the
// determinism gate compares per-backend golden-image hashes; these constants
// are the goldens for the headless backend at scenario moving-rect v1.

use expose_backend_headless::HeadlessBackend;
use expose_host::{run_scenario, SCENARIO_VERSION, TIMESTEPS};

/// Golden hashes for backend "headless", scenario "moving-rect" v1,
/// 320x240 RGBA8, one per timestep. Regenerate by running the
/// `expose-host` binary and updating both this table and
/// `SCENARIO_VERSION` if the fixture intentionally changed.
const GOLDEN_HASHES: [&str; 8] = [
    "e57aedbc335563a244bf1dd7a67ee28bba309a6e2a58aa5ac2933f342f024d3c",
    "e40d434c92dac9c9814ef079dbc9b53f7077c49e3137ebec5c89d94322975868",
    "023fabc04dbf002bdae2548c94fc4a39bca9117598d2d1e4c45a7df0cb1215d3",
    "b1cfe42062b2944c1845080a71f5b1a148549f9668adc9a8395271702d4b7dcf",
    "68786a390471ceb889370cc645e233263c712a6d147b289fa95f2911a02dad43",
    "5cc9a7ead3011821d944b19ffd26d1c0435a728f911c74108a414532a52c6be1",
    "b8a7ecf1623e43590b16de17a4e4bf18a01773f48cd78601db9545ab7ce0c0d5",
    "48803685bab7a52c96caf3fb201b52700dd4c1385c4d18f898a1f226f6e40db4",
];

#[test]
fn scenario_renders_to_golden_hashes() {
    assert_eq!(SCENARIO_VERSION, 1, "goldens are for scenario v1");
    assert_eq!(TIMESTEPS as usize, GOLDEN_HASHES.len());
    let run = run_scenario(&mut HeadlessBackend::new());
    let hashes: Vec<&str> = run.frame_hashes.iter().map(String::as_str).collect();
    assert_eq!(hashes, GOLDEN_HASHES);
}

#[test]
fn repeated_runs_are_identical() {
    let a = run_scenario(&mut HeadlessBackend::new());
    let b = run_scenario(&mut HeadlessBackend::new());
    assert_eq!(a.frame_hashes, b.frame_hashes);
    assert_eq!(a.scene, b.scene);
}
