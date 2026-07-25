//! Expose host binary.
//!
//! With no arguments it preserves the deterministic headless report used by
//! CI. `--window` presents the same product scene in an interactive native
//! window and routes pointer/keyboard events through `expose-input`.

use std::io::{self, Write};
use std::time::Instant;

use expose_backend_headless::HeadlessBackend;
use expose_backend_window::{HostWindow, WindowBackend};
use expose_host::{
    handle_routed_event, run_scenario, scenario_semantics, scenario_semantics_for_scene, HEIGHT,
    ROOT_SURFACE, SCENARIO_NAME, SCENARIO_VERSION, WIDTH,
};
use expose_input::InputRouter;
use expose_scene::backend::RenderBackend;

fn main() {
    let args: Vec<String> = std::env::args().skip(1).collect();
    match args.as_slice() {
        [] => run_headless(),
        [arg] if arg == "--window" => {
            if let Err(error) = run_window() {
                eprintln!("expose-host: {error}");
                std::process::exit(1);
            }
        }
        [arg] if arg == "--help" || arg == "-h" => print_usage(),
        _ => {
            print_usage();
            std::process::exit(2);
        }
    }
}

fn run_headless() {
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

/// @ref LLP 0138#workstream-c-build-a-host-runnable-product-slice — the
/// developer-visible path presents the shared scene and routes native events
/// through the same product input boundary used by the deterministic tests.
fn run_window() -> Result<(), Box<dyn std::error::Error>> {
    let mut router = InputRouter::new();
    router.set_focus(Some(ROOT_SURFACE));
    let mut backend = WindowBackend::new();
    let window_started = Instant::now();
    let mut window = HostWindow::new(
        "Expose — arrows move, click changes pixels, Esc closes",
        WIDTH,
        HEIGHT,
    )?;
    let window_startup_us = window_started.elapsed().as_micros() as u64;

    // Run the same versioned fixture used by CI before entering the interactive
    // loop. This makes the visible backend's identity, goldens, and bounded
    // metrics explicit without growing an unbounded per-frame report.
    let mut run = run_scenario(&mut backend);
    run.metrics.startup_us = run.metrics.startup_us.saturating_add(window_startup_us);

    println!("Expose host window");
    println!("  Left/Right: move the orange rectangle");
    println!("  Click main surface: recolor it blue");
    println!("  Click status bar, then Enter: change OK to ACK");
    println!("  Escape or close button: exit");
    println!();
    println!("window render baseline {SCENARIO_NAME} v{SCENARIO_VERSION}");
    for (i, hash) in run.frame_hashes.iter().enumerate() {
        println!("frame[{i}].sha256={hash}");
    }
    println!();
    print!("{}", run.metrics.to_text());

    let mut scene = run.scene;
    let mut semantic_dump = scenario_semantics_for_scene(&scene).dump();
    println!();
    print!("{semantic_dump}");
    io::stdout().flush()?;

    while window.is_open() {
        let frame = backend.render(&scene, WIDTH, HEIGHT);
        window.present(&frame)?;

        for event in window.input_events() {
            let Some(routed) = router.route(&scene, event) else {
                continue;
            };
            let Some(transaction) = handle_routed_event(&scene, &routed) else {
                continue;
            };
            scene.apply(&transaction)?;

            // @ref LLP 0138#workstream-c-build-a-host-runnable-product-slice —
            // the attended path emits semantic state from the same scene that
            // produced its visible pixels.
            let updated_semantic_dump = scenario_semantics_for_scene(&scene).dump();
            if updated_semantic_dump != semantic_dump {
                println!();
                print!("{updated_semantic_dump}");
                io::stdout().flush()?;
                semantic_dump = updated_semantic_dump;
            }
        }
    }

    Ok(())
}

fn print_usage() {
    eprintln!("Usage: expose-host [--window]");
    eprintln!("  no arguments  print deterministic headless evidence");
    eprintln!("  --window      open the interactive Expose host surface");
}
