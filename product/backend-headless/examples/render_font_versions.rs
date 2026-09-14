//! Inter-derived Exposure Sans studies, © 2016 The Inter Project Authors, SIL OFL 1.1.
//! @ref LLP 0092#preserved-versions-and-san-francisco-studies — identical product scenes, separate fonts.

#[allow(dead_code)]
#[path = "render_text_samples.rs"]
mod samples;

use expose_backend_headless::HeadlessBackend;
use expose_scene::backend::RenderBackend;
use std::path::PathBuf;

fn main() -> std::io::Result<()> {
    let output = std::env::args_os()
        .nth(1)
        .map(PathBuf::from)
        .unwrap_or_else(|| PathBuf::from("target/font-versions"));
    std::fs::create_dir_all(&output)?;
    // An optional trial file is held for this short-lived proof process only.
    // Production continues to embed its selected font and never loads a path.
    let trial = std::env::args_os().nth(2);
    let static_family = trial.as_ref().map(PathBuf::from).filter(|p| p.is_dir());
    let fonts: Vec<(&str, &'static [u8])> = if let Some(path) = trial {
        let path = static_family.as_ref().map_or_else(
            || PathBuf::from(path),
            |p| p.join("ExposureSansOriginal-Regular.ttf"),
        );
        let bytes: &'static [u8] = Box::leak(std::fs::read(path)?.into_boxed_slice());
        vec![("trial", bytes)]
    } else {
        vec![
            (
                "v1",
                include_bytes!("../../../fonts/exposure-sans/versions/ExposureSans-QuietV1.ttf"),
            ),
            (
                "v2",
                include_bytes!("../../../fonts/exposure-sans/versions/ExposureSans-V2.ttf"),
            ),
            (
                "v3",
                include_bytes!("../../../fonts/exposure-sans/versions/ExposureSans-V3.ttf"),
            ),
            (
                "v4",
                include_bytes!("../../../fonts/exposure-sans/versions/ExposureSans-V4.ttf"),
            ),
            (
                "v4-italic",
                include_bytes!("../../../fonts/exposure-sans/versions/ExposureSans-V4Italic.ttf"),
            ),
        ]
    };
    for (version, bytes) in fonts {
        let mut backend = if let Some(directory) = &static_family {
            let mut weights = Vec::new();
            for (style, weight) in [("Medium", 500), ("Semibold", 600), ("Bold", 700)] {
                let bytes: &'static [u8] = Box::leak(
                    std::fs::read(directory.join(format!("ExposureSansOriginal-{style}.ttf")))?
                        .into_boxed_slice(),
                );
                weights.push((weight, bytes));
            }
            HeadlessBackend::with_study_font_weights(bytes, &weights)
        } else {
            HeadlessBackend::with_study_font(bytes)
        }
        .expect("valid study font");
        for dark in [false, true] {
            for density in [1, 2] {
                let theme = if dark { "dark" } else { "light" };
                if version != "v4-italic" {
                    let (scene, width, height) = samples::quiet_ui(dark, density);
                    let frame = backend.render(&scene, width, height);
                    samples::write_ppm(
                        &output.join(format!("{version}-{theme}-{density}x.ppm")),
                        &frame,
                    )?;
                }
                let (scene, width, height) = samples::font_details(dark, density);
                let frame = backend.render(&scene, width, height);
                samples::write_ppm(
                    &output.join(format!("details-{version}-{theme}-{density}x.ppm")),
                    &frame,
                )?;
            }
        }
    }
    Ok(())
}
