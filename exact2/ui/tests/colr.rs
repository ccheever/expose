//! A COLRv1 emoji from a font file named by `EXPOSE_EMOJI_FONT` (Android's
//! Noto Color Emoji), drawn by the recorder's glyph path; skipped without it.

#[test]
fn colrv1_emoji_draws_in_colour() {
    let Ok(path) = std::env::var("EXPOSE_EMOJI_FONT") else {
        return;
    };
    let data = std::fs::read(path).expect("font");
    let font = skrifa::FontRef::new(&data).expect("font");
    use skrifa::MetadataProvider;
    let gid = font.charmap().map('😂').expect("😂 in the font");
    let mut masks = expose_exact2::Masks::new(512);
    let g = masks.glyph(1, &data, 0, &[], gid.to_u32(), 48.0, 0, false);
    let expose_exact2::Glyph::Color(c) = g else {
        panic!("not a colour glyph");
    };
    let (_, w, h, rgba) = masks.new_colors.pop().expect("pixels");
    assert_eq!((w, h), (c.width, c.height));
    let opaque = rgba.chunks(4).filter(|p| p[3] > 200).count();
    let yellow = rgba
        .chunks(4)
        .filter(|p| p[3] > 200 && p[0] > 180 && p[1] > 120 && p[2] < 90)
        .count();
    assert!(opaque > (w * h / 4) as usize, "{opaque} of {}", w * h);
    assert!(yellow > opaque / 4, "a yellow face: {yellow} of {opaque}");
    if let Ok(out) = std::env::var("EXPOSE_EMOJI_PNG") {
        let file = std::fs::File::create(out).unwrap();
        let mut enc = png::Encoder::new(std::io::BufWriter::new(file), w, h);
        enc.set_color(png::ColorType::Rgba);
        enc.write_header().unwrap().write_image_data(&rgba).unwrap();
    }
}
