//! Expose host binary.
//!
//! With no arguments it preserves the deterministic headless report used by
//! CI. `--window` presents the same product scene in an interactive native
//! window and routes pointer/keyboard events through `expose-input`. On Linux,
//! `--drm` presents the same scene through a caller-named, exactly profiled KMS
//! route, optionally proves each frame with atomic writeback, and can hold the
//! final scanout for attended observation.

use std::io;
#[cfg(feature = "window")]
use std::io::Write;
#[cfg(feature = "window")]
use std::time::Instant;

use expose_backend_headless::HeadlessBackend;
#[cfg(feature = "window")]
use expose_backend_window::{HostWindow, WindowBackend};
#[cfg(feature = "window")]
use expose_host::{handle_routed_event, scenario_semantics_for_scene, HEIGHT, ROOT_SURFACE, WIDTH};
use expose_host::{run_scenario, scenario_semantics, SCENARIO_NAME, SCENARIO_VERSION};
#[cfg(feature = "window")]
use expose_input::InputRouter;
#[cfg(any(feature = "window", target_os = "linux"))]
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
        [mode, ..] if mode == "--drm" => {
            let options = match parse_drm_options(&args) {
                Ok(options) => options,
                Err(error) => {
                    eprintln!("expose-host: {error}");
                    print_usage();
                    std::process::exit(2);
                }
            };
            if let Err(error) = run_drm(
                options.node,
                options.profile_path,
                options.capture_path,
                options.hold_seconds,
            ) {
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

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
struct DrmOptions<'a> {
    node: &'a str,
    profile_path: &'a str,
    capture_path: Option<&'a str>,
    hold_seconds: u64,
}

fn parse_drm_options(args: &[String]) -> Result<DrmOptions<'_>, String> {
    if args.len() < 4 || args[0] != "--drm" || args[2] != "--profile" {
        return Err("--drm requires <node> --profile <profile>".to_owned());
    }
    let mut capture_path = None;
    let mut hold_seconds = None;
    let mut index = 4;
    while index < args.len() {
        let flag = args[index].as_str();
        let value = args
            .get(index + 1)
            .ok_or_else(|| format!("{flag} requires a value"))?;
        match flag {
            "--capture" => {
                if capture_path.replace(value.as_str()).is_some() {
                    return Err("--capture may be specified only once".to_owned());
                }
            }
            "--hold-seconds" => {
                if hold_seconds.is_some() {
                    return Err("--hold-seconds may be specified only once".to_owned());
                }
                hold_seconds = Some(
                    value
                        .parse::<u64>()
                        .map_err(|_| "--hold-seconds must be a nonnegative integer".to_owned())?,
                );
            }
            _ => return Err(format!("unknown DRM option {flag}")),
        }
        index += 2;
    }
    Ok(DrmOptions {
        node: &args[1],
        profile_path: &args[3],
        capture_path,
        hold_seconds: hold_seconds.unwrap_or(0),
    })
}

#[cfg(target_os = "linux")]
fn run_drm(
    node: &str,
    profile_path: &str,
    capture_path: Option<&str>,
    hold_seconds: u64,
) -> Result<(), Box<dyn std::error::Error>> {
    use std::fs::{self, OpenOptions};
    use std::os::fd::OwnedFd;
    use std::thread;
    use std::time::Duration;

    use expose_backend_drm::{prepare_xrgb8888, DrmConfig, DrmPresenter};
    use expose_backend_drm_linux::DrmSession;
    use expose_backend_drm_linux_sys::{LinuxDrmProfile, LinuxKernelDrm};
    use expose_scene::hash::sha256_hex;

    let document = fs::read_to_string(profile_path)?;
    let profile = LinuxDrmProfile::parse(&document)?;
    let writeback = match capture_path {
        Some(_) => Some(profile.writeback().ok_or_else(|| {
            io::Error::new(
                io::ErrorKind::InvalidInput,
                "--capture requires a DRM profile with writeback_present=true",
            )
        })?),
        None => None,
    };
    let route = profile.pinned().route();
    let config = DrmConfig::new(
        route.connector_id(),
        route.crtc_id(),
        route.plane_id(),
        route.width(),
        route.height(),
    )?;
    let file = OpenOptions::new().read(true).write(true).open(node)?;
    let mut owner = LinuxKernelDrm::from_owned_fd(OwnedFd::from(file));
    if let Some(writeback) = writeback {
        owner = owner.with_writeback(writeback);
    }
    let session = DrmSession::new(profile.pinned().clone(), owner);
    let mut presenter = DrmPresenter::new(config, session);

    let mut backend = HeadlessBackend::new();
    let mut scene = Scene::new();
    scene.apply(&initial_transaction())?;
    let mut final_capture = None;
    match writeback {
        Some(writeback) => println!(
            "DRM scene proof node={node} mode={}x{} connector={} crtc={} plane={} capture=writeback writeback={}",
            route.width(),
            route.height(),
            route.connector_id(),
            route.crtc_id(),
            route.plane_id(),
            writeback.connector_id(),
        ),
        None => println!(
            "DRM scene presentation node={node} mode={}x{} connector={} crtc={} plane={} capture=disabled",
            route.width(),
            route.height(),
            route.connector_id(),
            route.crtc_id(),
            route.plane_id(),
        ),
    }
    for step in 0..TIMESTEPS {
        scene.apply(&step_transaction(step))?;
        let frame = backend.render(&scene, route.width(), route.height());
        presenter.present(&frame)?;
        if writeback.is_some() {
            let expected = prepare_xrgb8888(presenter.config(), &frame)?;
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
        } else {
            println!(
                "drm.frame[{step}] rgba_sha256={} presented=true capture=skipped",
                frame.sha256_hex(),
            );
        }
    }

    if let Some(capture_path) = capture_path {
        let capture = final_capture.ok_or_else(|| io::Error::other("no DRM frame was captured"))?;
        write_capture_ppm(capture_path, &capture)?;
        println!("drm.capture={capture_path}");
    } else {
        println!("drm.capture=skipped");
    }

    // The Nothing Phone failure signature is that atomic commits succeed and
    // the framebuffer latches while VSYNC=0 and frame counters never advance.
    // The project has no positive control showing what those counters look
    // like while a panel genuinely scans out; this held DRM-master run is that
    // control, sampled without disturbing the latched framebuffer.
    let start_sequence = presenter.transport_mut().kernel_mut().vblank_sequence()?;
    println!(
        "drm.vblank[0] crtc={} sequence={} advancing=n/a",
        route.crtc_id(),
        start_sequence
    );
    let mut previous_sequence = start_sequence;
    let mut final_sequence = start_sequence;
    for sample in 1..=hold_seconds {
        thread::sleep(Duration::from_secs(1));
        let sequence = presenter.transport_mut().kernel_mut().vblank_sequence()?;
        let sample_delta = sequence.wrapping_sub(previous_sequence);
        println!(
            "drm.vblank[{sample}] crtc={} sequence={} advancing={} delta={sample_delta}",
            route.crtc_id(),
            sequence,
            sample_delta != 0,
        );
        previous_sequence = sequence;
        final_sequence = sequence;
    }
    let total_delta = final_sequence.wrapping_sub(start_sequence);
    println!(
        "DRM vblank final: crtc={} advanced={} delta={} over hold_seconds={} (start={} end={})",
        route.crtc_id(),
        total_delta != 0,
        total_delta,
        hold_seconds,
        start_sequence,
        final_sequence,
    );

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
    _capture_path: Option<&str>,
    _hold_seconds: u64,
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
#[cfg(feature = "window")]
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

#[cfg(not(feature = "window"))]
fn run_window() -> Result<(), Box<dyn std::error::Error>> {
    Err(io::Error::new(
        io::ErrorKind::Unsupported,
        "window mode is unavailable in this build",
    )
    .into())
}

fn print_usage() {
    eprintln!("Usage: expose-host [--window | --drm <node> --profile <profile> [--capture <ppm>] [--hold-seconds <n>]]");
    eprintln!("  no arguments  print deterministic headless evidence");
    eprintln!("  --window      open the interactive Expose host surface");
    eprintln!("  --drm         present through an exact caller-named DRM route");
    eprintln!("  --capture     compare XR24 through writeback and save the final PPM");
    eprintln!("  --hold-seconds keep DRM master and the final framebuffer latched for n seconds");
}

#[cfg(test)]
mod tests {
    use super::*;

    fn args(values: &[&str]) -> Vec<String> {
        values.iter().map(|value| (*value).to_owned()).collect()
    }

    #[test]
    fn drm_options_make_capture_and_hold_independently_optional() {
        let required = args(&["--drm", "/dev/dri/card0", "--profile", "amd.profile"]);
        assert_eq!(
            parse_drm_options(&required).unwrap(),
            DrmOptions {
                node: "/dev/dri/card0",
                profile_path: "amd.profile",
                capture_path: None,
                hold_seconds: 0,
            }
        );

        let all = args(&[
            "--drm",
            "/dev/dri/card1",
            "--profile",
            "vkms.profile",
            "--hold-seconds",
            "3",
            "--capture",
            "frame.ppm",
        ]);
        assert_eq!(
            parse_drm_options(&all).unwrap(),
            DrmOptions {
                node: "/dev/dri/card1",
                profile_path: "vkms.profile",
                capture_path: Some("frame.ppm"),
                hold_seconds: 3,
            }
        );
    }

    #[test]
    fn drm_options_reject_ambiguous_or_invalid_optional_values() {
        let duplicate = args(&[
            "--drm",
            "/dev/dri/card0",
            "--profile",
            "profile",
            "--capture",
            "one.ppm",
            "--capture",
            "two.ppm",
        ]);
        assert!(parse_drm_options(&duplicate).is_err());

        let negative = args(&[
            "--drm",
            "/dev/dri/card0",
            "--profile",
            "profile",
            "--hold-seconds",
            "-1",
        ]);
        assert!(parse_drm_options(&negative).is_err());
    }
}
