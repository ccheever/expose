//! An exact2 app on Expose's exact2 UI layer, headless: boot a baked plan with
//! the Expose recorder as exact2's painter, scroll the list the way the
//! Android driver does (whole device pixels a frame), composite every frame
//! with the CPU compositor and write the ones asked for as PNGs, and report
//! what each frame cost the producer (exact2's work plus recording).
//!
//! `<app>-desktop [--out DIR] [--frames N] [--step PX] [--shots 0,10,…]
//!  [--size WxH] [--scale S] [--no-composite] [--live N]`; `EXACT_ASSETS`
//! names the directory the plan's `assets/…` resolve under. `--live N`
//! (the heavy list) runs N live ticks at rest instead of scrolling: the
//! clock advances 250 ms a step and each step's timers and frame are timed.

use expose_exact2::{Keep, Recorder};
use std::sync::{Arc, Mutex, OnceLock};
use std::time::Instant;

type Shared = Arc<Mutex<Keep>>;
static SINK: OnceLock<(Shared, (u32, u32))> = OnceLock::new();

fn make() -> Result<Box<dyn exact_linux::paint::Backend>, String> {
    let (sink, size) = SINK.get().ok_or("no sink")?;
    Ok(Box::new(Recorder::new(sink.clone(), *size)))
}

fn arg(name: &str) -> Option<String> {
    let args: Vec<String> = std::env::args().collect();
    args.iter()
        .position(|a| a == name)
        .and_then(|i| args.get(i + 1).cloned())
}

fn write_png(path: &std::path::Path, (w, h): (u32, u32), rgba: &[u8]) {
    // Premultiplied over an opaque clear: the alpha is 255 everywhere.
    let file = std::fs::File::create(path).expect("png file");
    let mut enc = png::Encoder::new(std::io::BufWriter::new(file), w, h);
    enc.set_color(png::ColorType::Rgba);
    enc.set_depth(png::BitDepth::Eight);
    enc.write_header()
        .and_then(|mut wr| wr.write_image_data(rgba))
        .expect("png");
}

/// Run app `D` from its baked plan with the command line's options.
pub fn main<D: exact_runner::DataSource + Default + 'static>(
    plan: &'static [u8],
    compat: &'static str,
) {
    let out = std::path::PathBuf::from(arg("--out").unwrap_or_else(|| "shots".into()));
    let frames: usize = arg("--frames").and_then(|v| v.parse().ok()).unwrap_or(120);
    let step: f32 = arg("--step").and_then(|v| v.parse().ok()).unwrap_or(40.0);
    let scale: f32 = arg("--scale").and_then(|v| v.parse().ok()).unwrap_or(3.0);
    let (pw, ph) = arg("--size")
        .and_then(|v| {
            let (a, b) = v.split_once('x')?;
            Some((a.parse().ok()?, b.parse().ok()?))
        })
        .unwrap_or((1260u32, 2800u32));
    let shots: Vec<usize> = arg("--shots")
        .map(|v| v.split(',').filter_map(|s| s.parse().ok()).collect())
        .unwrap_or_else(|| vec![0, frames.saturating_sub(1)]);
    // Producer costs only (profiling): composite just the shots.
    let no_composite = std::env::args().any(|a| a == "--no-composite");
    std::fs::create_dir_all(&out).expect("out dir");

    let sink: Shared = Arc::new(Mutex::new(Keep::default()));
    SINK.set((sink.clone(), (pw, ph))).ok();
    std::env::set_var("EXACT_PAINTER", "custom");
    std::env::set_var("EXACT_SCALE", scale.to_string());
    exact_linux::presenter::set_custom_painter("expose", make);
    let viewport = (pw as f32 / scale, ph as f32 / scale);
    // `--boots N`: boot N times and report each (profiling the cold path).
    if let Some(n) = arg("--boots").and_then(|v| v.parse::<usize>().ok()) {
        let mut ms = Vec::new();
        for _ in 0..n {
            let mut config = exact_linux::app::Config::from_env(plan, compat);
            config.scale = scale;
            config.size = viewport;
            let t = Instant::now();
            let (mut p, _) =
                exact_linux::app::boot_presenter::<D>(&mut config, viewport).expect("boot");
            let _ = p.frame();
            ms.push(t.elapsed().as_secs_f64() * 1000.0);
        }
        ms.sort_by(f64::total_cmp);
        println!(
            "boot + first frame: min {:.1} median {:.1} ms over {n}",
            ms[0],
            ms[n / 2]
        );
        return;
    }
    let mut config = exact_linux::app::Config::from_env(plan, compat);
    config.scale = scale;
    config.size = viewport;
    let t = Instant::now();
    let (mut p, err) = exact_linux::app::boot_presenter::<D>(&mut config, viewport).expect("boot");
    if let Some(e) = err {
        eprintln!("boot: {e}");
    }
    let boot_ms = t.elapsed().as_secs_f64() * 1000.0;
    p.wait_images(std::time::Duration::from_millis(500));

    if let Some(n) = arg("--live").and_then(|v| v.parse::<usize>().ok()) {
        live(&mut p, n);
        return;
    }
    let mut compositor = expose_display::cpu::Compositor::new();
    let center = (viewport.0 / 2.0, viewport.1 / 2.0);
    if std::env::var("EXPOSE_IMAGES").is_ok() {
        println!("images: {}", p.images().diagnostics());
    }
    let mut uploaded = 0;
    let mut produce_ms = Vec::with_capacity(frames);
    let mut scroll_ms = Vec::with_capacity(frames);
    let mut paint_ms = Vec::with_capacity(frames);
    for i in 0..frames {
        let t = Instant::now();
        if i > 0 {
            p.wheel_at(center.0, center.1, 0.0, step / scale);
        }
        let t1 = Instant::now();
        let _ = p.frame();
        let t2 = Instant::now();
        produce_ms.push((t2 - t).as_secs_f64() * 1000.0);
        scroll_ms.push((t1 - t).as_secs_f64() * 1000.0);
        paint_ms.push((t2 - t1).as_secs_f64() * 1000.0);
        p.poll_images();
        let frame = sink.lock().unwrap().0.pop().expect("a frame per paint");
        uploaded += frame.images.len();
        if !no_composite || shots.contains(&i) {
            compositor.apply(&frame);
        }
        if shots.contains(&i) {
            let path = out.join(format!("frame-{i:04}.png"));
            write_png(&path, compositor.size, &compositor.pixels);
            println!(
                "{}: {} ops, {} immediate instances, {} new layers, {} freed, {} pictures uploaded so far",
                path.display(),
                frame.ops.len(),
                frame.immediate.instances.len(),
                frame.layers.len(),
                frame.freed.len(),
                uploaded
            );
        }
    }
    let stat = |v: &[f64]| {
        let mut v = v[1..].to_vec();
        v.sort_by(f64::total_cmp);
        let sum: f64 = v.iter().sum();
        format!(
            "mean {:.3} p50 {:.3} p90 {:.3} p99 {:.3} max {:.3}",
            sum / v.len() as f64,
            v[v.len() / 2],
            v[v.len() * 9 / 10],
            v[v.len() * 99 / 100],
            v[v.len() - 1]
        )
    };
    println!("scroll (wheel_at): {}", stat(&scroll_ms));
    println!("paint  (frame):    {}", stat(&paint_ms));
    let mut sorted = produce_ms[1..].to_vec();
    sorted.sort_by(f64::total_cmp);
    let pct = |q: f64| sorted[((sorted.len() - 1) as f64 * q) as usize];
    println!(
        "boot {boot_ms:.1} ms; first frame {:.2} ms; scroll frames ({} px each): p50 {:.3} p90 {:.3} max {:.3} ms",
        produce_ms[0],
        step,
        pct(0.5),
        pct(0.9),
        sorted.last().copied().unwrap_or(0.0)
    );
}

/// `--live N`: N steps of 250 ms at rest, each one's timers (the tick: the
/// data source, the runner, layout) and its frame timed apart.
fn live<D: exact_runner::DataSource + Default + 'static>(
    p: &mut exact_linux::presenter::Presenter<D>,
    n: usize,
) {
    let mut now = 0.0;
    let (mut ticks, mut frames) = (Vec::new(), Vec::new());
    for _ in 0..n {
        now += 250.0;
        let t = Instant::now();
        let (_, err) = p.clock(now);
        if let Some(e) = err {
            eprintln!("clock: {e}");
        }
        let t1 = Instant::now();
        let _ = p.frame();
        ticks.push((t1 - t).as_secs_f64() * 1000.0);
        frames.push(t1.elapsed().as_secs_f64() * 1000.0);
        SINK.get().unwrap().0.lock().unwrap().0.clear();
    }
    let rows: Vec<usize> = p.host().collections().iter().map(|c| c.count).collect();
    println!("{n} steps; list rows now {rows:?}");
    for (name, v) in [("tick", &mut ticks), ("frame", &mut frames)] {
        let v = &mut v[8..];
        v.sort_by(f64::total_cmp);
        println!(
            "{name}: mean {:.3} p50 {:.3} p90 {:.3} max {:.3} ms",
            v.iter().sum::<f64>() / v.len() as f64,
            v[v.len() / 2],
            v[v.len() * 9 / 10],
            v[v.len() - 1]
        );
    }
}
