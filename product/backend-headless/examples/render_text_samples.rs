use std::fs::{self, File};
use std::io::{BufWriter, Write};
use std::path::{Path, PathBuf};

use expose_backend_headless::{HeadlessBackend, TextRasterizer};
use expose_scene::backend::{Frame, RenderBackend};
use expose_scene::{
    Color, Content, LayerId, Op, Rect, Scene, SurfaceId, TextRole, Transaction, Transform,
};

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
                role: TextRole::Text,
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
        "Pure-Rust CPU outlines · grayscale antialiasing · variable face",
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
        "Variable weight instances",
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
        "The words should be what we remember.",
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

    sample.text(
        60.0,
        680.0,
        840.0,
        "Derived from Inter · © 2016 The Inter Project Authors · SIL OFL 1.1",
        12.0,
        400,
        secondary,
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

// @ref LLP 0092#quiet-ui-comparison — identical content and layout isolate the typography changes.
pub(crate) fn quiet_ui(dark: bool, scale: u32) -> (Scene, u32, u32) {
    let (background, ink, secondary, rule, accent) = if dark {
        (
            Color::rgb(24, 25, 27),
            Color::rgb(237, 238, 240),
            Color::rgb(168, 171, 177),
            Color::rgb(59, 61, 65),
            Color::rgb(120, 177, 255),
        )
    } else {
        (
            Color::rgb(250, 250, 249),
            Color::rgb(32, 33, 36),
            Color::rgb(105, 108, 115),
            Color::rgb(222, 223, 225),
            Color::rgb(32, 99, 187),
        )
    };
    let mut sample = SceneBuilder::new(900, 580, background);
    sample.text(36.0, 26.0, 350.0, "Settings", 28.0, 600, ink);
    sample.text(36.0, 70.0, 350.0, "Connections", 13.0, 500, secondary);
    for (i, (label, value)) in [
        ("Wi-Fi", "Home network"),
        ("Bluetooth", "Connected"),
        ("Mobile service", "Personal"),
        ("Notifications", "Sounds and badges"),
    ]
    .into_iter()
    .enumerate()
    {
        let y = 108.0 + i as f32 * 68.0;
        sample.text(36.0, y, 350.0, label, 17.0, 500, ink);
        sample.text(36.0, y + 25.0, 350.0, value, 14.0, 400, secondary);
        sample.layer(Rect::new(36.0, y + 55.0, 344.0, 1.0), Content::Solid(rule));
    }
    sample.text(36.0, 405.0, 344.0, "Available networks", 17.0, 600, ink);
    sample.text(36.0, 443.0, 220.0, "Studio", 17.0, 400, ink);
    sample.text(297.0, 444.0, 83.0, "Connect", 15.0, 500, accent);
    sample.text(
        36.0,
        487.0,
        344.0,
        "Last checked just now",
        12.0,
        400,
        secondary,
    );
    sample.layer(Rect::new(420.0, 32.0, 1.0, 480.0), Content::Solid(rule));
    sample.text(464.0, 27.0, 400.0, "A little room to think", 24.0, 600, ink);
    sample.text(
        464.0,
        70.0,
        400.0,
        "Notes · Today, 9:41",
        13.0,
        400,
        secondary,
    );
    for (i, line) in [
        "We took the long way home along the river.",
        "The shops were closing, and someone had",
        "left a bicycle beside the bakery window.",
        "There was nothing particular to hurry for.",
        "",
        "I want to remember the ordinary things:",
        "the light on the water, a conversation that",
        "wandered, the feeling of having enough time.",
        "",
        "Tomorrow can have its own list. For now,",
        "there is dinner to make and a book to finish.",
    ]
    .into_iter()
    .enumerate()
    {
        sample.text(464.0, 112.0 + i as f32 * 25.0, 400.0, line, 16.0, 400, ink);
    }
    sample.text(
        464.0,
        431.0,
        400.0,
        "Bring bread, coffee, and something for lunch.",
        14.0,
        400,
        ink,
    );
    sample.text(
        464.0,
        466.0,
        400.0,
        "Saved on this device",
        12.0,
        400,
        secondary,
    );
    sample.text(
        36.0,
        545.0,
        830.0,
        "Exposure Sans derives from Inter · © 2016 The Inter Project Authors · SIL OFL 1.1",
        11.0,
        400,
        secondary,
    );
    // Render the scene at device density, including text outlines, rather than resizing a bitmap.
    let s = scale as f32;
    if let Op::CreateSurface { rect, .. } = &mut sample.ops[0] {
        rect.w *= s;
        rect.h *= s;
    }
    for id in 1..sample.next_layer {
        sample.ops.push(Op::SetTransform {
            layer: LayerId(id),
            transform: Transform {
                sx: s,
                sy: s,
                tx: 0.0,
                ty: 0.0,
            },
        });
    }
    (sample.build(), 900 * scale, 580 * scale)
}

pub(crate) fn write_ppm(path: &Path, frame: &Frame) -> std::io::Result<()> {
    let mut output = BufWriter::new(File::create(path)?);
    write!(output, "P6\n{} {}\n255\n", frame.width, frame.height)?;
    for pixel in frame.pixels.chunks_exact(4) {
        output.write_all(&pixel[..3])?;
    }
    output.flush()
}

// @ref LLP 0092#v4-refinement-candidate — proof small text, weights, punctuation and supported scripts.
pub(crate) fn font_details(dark: bool, scale: u32) -> (Scene, u32, u32) {
    let (background, ink, secondary, rule) = if dark {
        (
            Color::rgb(24, 25, 27),
            Color::rgb(237, 238, 240),
            Color::rgb(168, 171, 177),
            Color::rgb(59, 61, 65),
        )
    } else {
        (
            Color::rgb(250, 250, 249),
            Color::rgb(32, 33, 36),
            Color::rgb(105, 108, 115),
            Color::rgb(222, 223, 225),
        )
    };
    let mut sample = SceneBuilder::new(900, 820, background);
    sample.text(32.0, 24.0, 400.0, "Caption to heading", 22.0, 600, ink);
    for (i, size) in [11.0, 12.0, 13.0, 14.0, 16.0, 17.0, 20.0, 24.0, 28.0, 32.0]
        .into_iter()
        .enumerate()
    {
        let y = 74.0 + i as f32 * 61.0;
        sample.text(
            32.0,
            y,
            400.0,
            &format!("{size:.0}px  Settings 09:41"),
            size,
            400,
            ink,
        );
        sample.text(
            32.0,
            y + (size * 1.25 + 8.0).max(36.0),
            400.0,
            "Saved just now · Bluetooth connected",
            11.0,
            400,
            secondary,
        );
    }
    sample.layer(Rect::new(446.0, 28.0, 1.0, 722.0), Content::Solid(rule));
    sample.text(478.0, 24.0, 390.0, "Weights and details", 22.0, 600, ink);
    for (i, weight) in [400, 500, 600, 700].into_iter().enumerate() {
        sample.text(
            478.0,
            74.0 + i as f32 * 39.0,
            390.0,
            &format!("{weight}  Available networks"),
            17.0,
            weight,
            ink,
        );
    }
    for (i, text) in [
        "Il1 O0 · rn m · cl d · fi fl ft tt",
        "a e c s g · o n H · ŕn ŕí ñ ï",
        "9:41  12:34  100%  −12.50  €29",
        "(Settings) [Saved] {Wi-Fi}",
        "“A quiet word…” — isn't it?",
        "café · naïve · Ångström · École",
        "Ελληνικά · Καλημέρα · Ώρα",
        "Кириллица · Привет · Йогурт",
        "X\u{0301} · a\u{0308} · Z\u{0307} · e\u{0323} · r\u{0308}n",
    ]
    .into_iter()
    .enumerate()
    {
        sample.text(478.0, 264.0 + i as f32 * 34.0, 390.0, text, 17.0, 400, ink);
    }
    for (i, text) in [
        "We took the long way home.",
        "There was nothing to hurry for.",
        "The ordinary things were enough.",
    ]
    .into_iter()
    .enumerate()
    {
        sample.text(478.0, 616.0 + i as f32 * 27.0, 390.0, text, 16.0, 400, ink);
    }
    sample.text(
        32.0,
        778.0,
        830.0,
        "Exposure Sans derives from Inter · © 2016 The Inter Project Authors · SIL OFL 1.1",
        11.0,
        400,
        secondary,
    );
    let s = scale as f32;
    if let Op::CreateSurface { rect, .. } = &mut sample.ops[0] {
        rect.w *= s;
        rect.h *= s;
    }
    for id in 1..sample.next_layer {
        sample.ops.push(Op::SetTransform {
            layer: LayerId(id),
            transform: Transform {
                sx: s,
                sy: s,
                tx: 0.0,
                ty: 0.0,
            },
        });
    }
    (sample.build(), 900 * scale, 820 * scale)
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
    for dark in [false, true] {
        for scale in [1, 2] {
            let (scene, width, height) = quiet_ui(dark, scale);
            let polarity = if dark { "dark" } else { "light" };
            render(
                output.join(format!("quiet-ui-{polarity}-{scale}x.ppm")),
                scene,
                width,
                height,
            )?;
        }
    }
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
