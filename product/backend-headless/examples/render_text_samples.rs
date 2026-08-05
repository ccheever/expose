use std::fs::{self, File};
use std::io::{BufWriter, Write};
use std::path::{Path, PathBuf};

use expose_backend_headless::{HeadlessBackend, TextRasterizer};
use expose_scene::backend::{Frame, RenderBackend};
use expose_scene::{Color, Content, LayerId, Op, Rect, Scene, SurfaceId, Transaction};

struct SceneBuilder {
    width: u32,
    height: u32,
    next_layer: u64,
    ops: Vec<Op>,
}

impl SceneBuilder {
    fn new(width: u32, height: u32, background: Color) -> Self {
        let surface = SurfaceId(1);
        Self {
            width,
            height,
            next_layer: 2,
            ops: vec![
                Op::CreateSurface {
                    surface,
                    rect: Rect::new(0.0, 0.0, width as f32, height as f32),
                },
                Op::CreateLayer {
                    surface,
                    layer: LayerId(1),
                    rect: Rect::new(0.0, 0.0, width as f32, height as f32),
                    content: Content::Solid(background),
                },
            ],
        }
    }

    fn layer(&mut self, rect: Rect, content: Content) {
        self.ops.push(Op::CreateLayer {
            surface: SurfaceId(1),
            layer: LayerId(self.next_layer),
            rect,
            content,
        });
        self.next_layer += 1;
    }

    #[allow(clippy::too_many_arguments)]
    fn text(
        &mut self,
        x: f32,
        y: f32,
        width: f32,
        text: &str,
        size: f32,
        weight: u16,
        color: Color,
    ) {
        self.layer(
            Rect::new(x, y, width, size * 1.35),
            Content::StyledGlyphBlocks {
                text: text.to_owned(),
                color,
                font_size: size,
                font_weight: weight,
            },
        );
    }

    fn build(self) -> Scene {
        let mut transaction = Transaction::new();
        transaction.ops = self.ops;
        let mut scene = Scene::new();
        scene.apply(&transaction).unwrap();
        scene
    }

    fn dimensions(&self) -> (u32, u32) {
        (self.width, self.height)
    }
}

fn specimen() -> (Scene, u32, u32) {
    let ink = Color::rgb(25, 31, 43);
    let secondary = Color::rgb(91, 101, 118);
    let accent = Color::rgb(37, 99, 235);
    let mut sample = SceneBuilder::new(960, 720, Color::rgb(247, 248, 250));

    sample.text(60.0, 40.0, 840.0, "Exposure Sans on Expose", 44.0, 700, ink);
    sample.text(
        60.0,
        100.0,
        840.0,
        "Pure-Rust CPU outlines · grayscale antialiasing · embedded static faces",
        16.0,
        400,
        secondary,
    );
    sample.layer(
        Rect::new(60.0, 138.0, 840.0, 1.0),
        Content::Solid(Color::rgb(218, 222, 229)),
    );

    sample.text(60.0, 168.0, 380.0, "UI size ladder", 14.0, 700, accent);
    for (index, size) in [12.0, 14.0, 16.0, 20.0, 24.0, 32.0].into_iter().enumerate() {
        sample.text(
            60.0,
            202.0 + index as f32 * 50.0,
            440.0,
            &format!("{size:>2.0}px  Aa  Settings & privacy"),
            size,
            if size >= 24.0 { 700 } else { 400 },
            ink,
        );
    }

    sample.text(
        520.0,
        168.0,
        380.0,
        "Static weight instances",
        14.0,
        700,
        accent,
    );
    sample.text(
        520.0,
        204.0,
        380.0,
        "400 Regular · Quiet hierarchy",
        22.0,
        400,
        ink,
    );
    sample.text(
        520.0,
        246.0,
        380.0,
        "700 Bold · Strong hierarchy",
        22.0,
        700,
        ink,
    );

    sample.text(
        520.0,
        312.0,
        380.0,
        "Paragraph at 17px / 400",
        14.0,
        700,
        accent,
    );
    for (index, line) in [
        "Readable text is the first point where",
        "the panel stops looking like a hardware",
        "test and starts looking like a phone.",
        "Exposure Sans keeps that moment ours.",
    ]
    .into_iter()
    .enumerate()
    {
        sample.text(
            520.0,
            348.0 + index as f32 * 26.0,
            380.0,
            line,
            17.0,
            400,
            ink,
        );
    }

    sample.layer(
        Rect::new(520.0, 482.0, 380.0, 150.0),
        Content::RoundedRect {
            fill: Color::rgb(255, 255, 255),
            border: Some(Color::rgb(226, 229, 235)),
            border_width: 1.0,
            radius: 18.0,
        },
    );
    sample.text(548.0, 506.0, 324.0, "Wi-Fi", 18.0, 700, ink);
    sample.text(548.0, 538.0, 324.0, "Expose Lab", 15.0, 400, secondary);
    sample.layer(
        Rect::new(548.0, 576.0, 132.0, 36.0),
        Content::RoundedRect {
            fill: accent,
            border: None,
            border_width: 0.0,
            radius: 18.0,
        },
    );
    sample.text(
        581.0,
        583.0,
        90.0,
        "Connect",
        15.0,
        700,
        Color::rgb(255, 255, 255),
    );

    let dimensions = sample.dimensions();
    (sample.build(), dimensions.0, dimensions.1)
}

fn exact_counter() -> (Scene, u32, u32) {
    let mut sample = SceneBuilder::new(320, 240, Color::rgb(17, 24, 39));
    sample.text(
        20.0,
        18.0,
        280.0,
        "EXPOSE / EXACT",
        12.0,
        700,
        Color::rgb(148, 163, 184),
    );
    sample.text(
        111.0,
        77.0,
        130.0,
        "Count: 0",
        24.0,
        700,
        Color::rgb(249, 250, 251),
    );
    sample.layer(
        Rect::new(88.0, 128.0, 144.0, 48.0),
        Content::RoundedRect {
            fill: Color::rgb(37, 99, 235),
            border: Some(Color::rgb(96, 165, 250)),
            border_width: 1.0,
            radius: 8.0,
        },
    );
    sample.text(
        121.0,
        141.0,
        100.0,
        "Increment",
        16.0,
        400,
        Color::rgb(255, 255, 255),
    );
    let dimensions = sample.dimensions();
    (sample.build(), dimensions.0, dimensions.1)
}

fn write_ppm(path: &Path, frame: &Frame) -> std::io::Result<()> {
    let mut output = BufWriter::new(File::create(path)?);
    write!(output, "P6\n{} {}\n255\n", frame.width, frame.height)?;
    for pixel in frame.pixels.chunks_exact(4) {
        output.write_all(&pixel[..3])?;
    }
    output.flush()
}

fn render(path: PathBuf, scene: Scene, width: u32, height: u32) -> std::io::Result<()> {
    let mut backend = HeadlessBackend::with_text_rasterizer(TextRasterizer::ExposureSans);
    let frame = backend.render(&scene, width, height);
    write_ppm(&path, &frame)
}

fn main() -> std::io::Result<()> {
    let output = std::env::args_os()
        .nth(1)
        .map(PathBuf::from)
        .unwrap_or_else(|| PathBuf::from("target/rung2-text-samples"));
    fs::create_dir_all(&output)?;
    let (scene, width, height) = specimen();
    render(
        output.join("exposure-sans-specimen.ppm"),
        scene,
        width,
        height,
    )?;
    let (scene, width, height) = exact_counter();
    render(
        output.join("exposure-sans-exact-counter.ppm"),
        scene,
        width,
        height,
    )?;
    Ok(())
}
