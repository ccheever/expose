//! Expose host binary: applies the scripted scenario fixture, renders it
//! headlessly, and prints golden frame hashes, metrics, and the semantic
//! tree dump.

use expose_backend_headless::HeadlessBackend;
use expose_host::{run_scenario, scenario_semantics, SCENARIO_NAME, SCENARIO_VERSION};

fn main() {
    let mut backend = HeadlessBackend::new();
    let run = run_scenario(&mut backend);

    println!("scenario {SCENARIO_NAME} v{SCENARIO_VERSION}");
    for (i, hash) in run.frame_hashes.iter().enumerate() {
        println!("frame[{i}].sha256={hash}");
    }
    println!();
    print!("{}", run.metrics.to_text());
    println!();
    print!("{}", scenario_semantics().dump());
}
