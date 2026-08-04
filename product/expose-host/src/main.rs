//! Expose host binary.
//!
//! With no arguments it preserves the deterministic headless report used by
//! CI. `--window` presents the same product scene in an interactive native
//! window and routes pointer/keyboard events through `expose-input`. On Linux,
//! `--drm` presents the same scene through a caller-named, exactly profiled KMS
//! route and proves each frame with atomic writeback.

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

#[cfg(target_os = "linux")]
use expose_host::{initial_transaction, step_transaction, TIMESTEPS};
#[cfg(target_os = "linux")]
use expose_scene::Scene;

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
        [mode, node, profile_flag, profile, capture_flag, capture]
            if mode == "--drm" && profile_flag == "--profile" && capture_flag == "--capture" =>
        {
            if let Err(error) = run_drm(node, profile, capture) {
                eprintln!("expose-host: {error}");
                std::process::exit(1);
            }
        }
        _ => {
            print_usage();
            std::process::exit(2);
        }
    }
}

#[cfg(target_os = "linux")]
fn run_drm(
    node: &str,
    profile_path: &str,
    capture_path: &str,
) -> Result<(), Box<dyn std::error::Error>> {
    use std::fs::{self, OpenOptions};
    use std::os::fd::OwnedFd;

    use expose_backend_drm::{prepare_xrgb8888, DrmConfig, DrmPresenter};
    use expose_backend_drm_linux::DrmSession;
    use expose_backend_drm_linux_sys::{LinuxDrmProfile, LinuxKernelDrm};
    use expose_scene::hash::sha256_hex;

    let document = fs::read_to_string(profile_path)?;
    let profile = LinuxDrmProfile::parse(&document)?;
    let writeback = profile.writeback().ok_or_else(|| {
        io::Error::new(
            io::ErrorKind::InvalidInput,
            "DRM profile has no writeback connector pins",
        )
    })?;
    let route = profile.pinned().route();
    let config = DrmConfig::new(
        route.connector_id(),
        route.crtc_id(),
        route.plane_id(),
        route.width(),
        route.height(),
    )?;
    let file = OpenOptions::new().read(true).write(true).open(node)?;
    let owner = LinuxKernelDrm::from_owned_fd(OwnedFd::from(file)).with_writeback(writeback);
    let session = DrmSession::new(profile.pinned().clone(), owner);
    let mut presenter = DrmPresenter::new(config, session);

    let mut backend = HeadlessBackend::new();
    let mut scene = Scene::new();
    scene.apply(&initial_transaction())?;
    let mut final_capture = None;
    println!(
        "DRM scene proof node={node} mode={}x{} connector={} crtc={} plane={} writeback={}",
        route.width(),
        route.height(),
        route.connector_id(),
        route.crtc_id(),
        route.plane_id(),
        writeback.connector_id(),
    );
    for step in 0..TIMESTEPS {
        scene.apply(&step_transaction(step))?;
        let frame = backend.render(&scene, route.width(), route.height());
        let expected = prepare_xrgb8888(presenter.config(), &frame)?;
        presenter.present(&frame)?;
        let capture = presenter
            .transport_mut()
            .kernel_mut()
            .capture_current_crtc(profile.pinned().completion().timeout_millis())?;
        if capture.pixels() != expected.pixels() {
            return Err(io::Error::other(format!(
                "writeback bytes differ from HeadlessBackend XR24 at frame {step}: expected_sha256={} captured_sha256={}",
                sha256_hex(expected.pixels()),
                sha256_hex(capture.pixels()),
            ))
            .into());
        }
        println!(
            "drm.frame[{step}] rgba_sha256={} xr24_sha256={} completion_slot={} writeback_equal=true",
            frame.sha256_hex(),
            sha256_hex(capture.pixels()),
            capture.completion_slot(),
        );
        final_capture = Some(capture);
    }

    let capture = final_capture.ok_or_else(|| io::Error::other("no DRM frame was presented"))?;
    write_capture_ppm(capture_path, &capture)?;
    println!("drm.capture={capture_path}");
    let mut session = presenter.into_transport();
    if let Err(error) = session.shutdown() {
        return Err(io::Error::other(error.to_string()).into());
    }
    Ok(())
}

#[cfg(target_os = "linux")]
fn write_capture_ppm(
    path: &str,
    capture: &expose_backend_drm_linux_sys::WritebackCapture,
) -> io::Result<()> {
    let mut bytes = format!("P6\n{} {}\n255\n", capture.width(), capture.height()).into_bytes();
    bytes.reserve(capture.pixels().len() / 4 * 3);
    for pixel in capture.pixels().chunks_exact(4) {
        bytes.extend_from_slice(&[pixel[2], pixel[1], pixel[0]]);
    }
    std::fs::write(path, bytes)
}

#[cfg(not(target_os = "linux"))]
fn run_drm(
    _node: &str,
    _profile_path: &str,
    _capture_path: &str,
) -> Result<(), Box<dyn std::error::Error>> {
    Err(io::Error::new(
        io::ErrorKind::Unsupported,
        "Linux DRM mode is unavailable on this target",
    )
    .into())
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
    eprintln!("Usage: expose-host [--window | --drm <node> --profile <profile> --capture <ppm>]");
    eprintln!("  no arguments  print deterministic headless evidence");
    eprintln!("  --window      open the interactive Expose host surface");
    eprintln!("  --drm         present through an exact caller-named DRM route and writeback");
}
