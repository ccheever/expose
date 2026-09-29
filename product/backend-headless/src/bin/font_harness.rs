use std::collections::{BTreeMap, HashMap};
use std::env;
use std::ffi::OsStr;
use std::fs::{self, File};
use std::io::{BufWriter, Write};
use std::path::{Path, PathBuf};

use expose_backend_headless::font_harness::{
    display_tracking_em, FitMode, OriginOffset, Polarity, RgbBitmap, RuntimeFont,
};

#[derive(Debug)]
struct Job {
    font: PathBuf,
    text: String,
    size_px: f32,
    polarity: Polarity,
    out: PathBuf,
    padding_px: u32,
    weight: Option<f32>,
    optical_size: Option<f32>,
    tracking_em: f32,
    origin: OriginOffset,
    fit: FitMode,
}

fn main() {
    if let Err(error) = run() {
        eprintln!("font_harness: {error}");
        std::process::exit(1);
    }
}

fn run() -> Result<(), String> {
    let arguments: Vec<_> = env::args_os().collect();
    if arguments.len() == 2 && arguments[1] == OsStr::new("--capabilities") {
        println!("{{\"origin_offsets_px\":true,\"fit\":[\"off\",\"vertical\"],\"device_scale\":true}}");
        return Ok(());
    }
    if arguments.len() != 3 || arguments[1] != OsStr::new("--batch") {
        return Err("usage: font_harness --batch jobs.json | --capabilities".to_owned());
    }
    let batch_path = PathBuf::from(&arguments[2]);
    let batch_bytes = fs::read(&batch_path)
        .map_err(|error| format!("could not read {}: {error}", batch_path.display()))?;
    let batch_text = std::str::from_utf8(&batch_bytes)
        .map_err(|error| format!("{} is not UTF-8 JSON: {error}", batch_path.display()))?;
    let jobs = jobs_from_json(JsonParser::new(batch_text).parse()?)?;

    let mut fonts = HashMap::<PathBuf, Vec<u8>>::new();
    for job in &jobs {
        if !fonts.contains_key(&job.font) {
            let bytes = fs::read(&job.font)
                .map_err(|error| format!("could not read font {}: {error}", job.font.display()))?;
            fonts.insert(job.font.clone(), bytes);
        }
    }

    for (index, job) in jobs.iter().enumerate() {
        render_job(job, &fonts).map_err(|error| format!("job {} failed: {error}", index + 1))?;
    }
    Ok(())
}

fn render_job(job: &Job, fonts: &HashMap<PathBuf, Vec<u8>>) -> Result<(), String> {
    let bytes = fonts
        .get(&job.font)
        .ok_or_else(|| format!("font bytes disappeared for {}", job.font.display()))?;
    let mut font = RuntimeFont::from_bytes(bytes)
        .map_err(|error| format!("{}: {error}", job.font.display()))?;
    font.set_fit(job.fit);
    for (tag, value) in [(*b"wght", job.weight), (*b"opsz", job.optical_size)] {
        if let Some(value) = value {
            font.set_variation(tag, value)
                .map_err(|error| error.to_string())?;
        }
    }
    let bitmap = font
        .render_rgb_tracked_at(
            &job.text,
            job.size_px,
            job.padding_px,
            job.polarity,
            job.tracking_em,
            job.origin,
        )
        .map_err(|error| format!("text {:?} at {}px: {error}", job.text, job.size_px))?;
    write_ppm(&job.out, &bitmap)
}

fn write_ppm(path: &Path, bitmap: &RgbBitmap) -> Result<(), String> {
    if let Some(parent) = path
        .parent()
        .filter(|parent| !parent.as_os_str().is_empty())
    {
        fs::create_dir_all(parent)
            .map_err(|error| format!("could not create {}: {error}", parent.display()))?;
    }
    let file = File::create(path)
        .map_err(|error| format!("could not create {}: {error}", path.display()))?;
    let mut output = BufWriter::new(file);
    write!(output, "P6\n{} {}\n255\n", bitmap.width, bitmap.height)
        .map_err(|error| format!("could not write {}: {error}", path.display()))?;
    output
        .write_all(&bitmap.pixels)
        .and_then(|()| output.flush())
        .map_err(|error| format!("could not write {}: {error}", path.display()))
}

fn jobs_from_json(value: JsonValue) -> Result<Vec<Job>, String> {
    let root = value.object("batch root")?;
    let values = root
        .get("jobs")
        .ok_or_else(|| "batch root is missing \"jobs\"".to_owned())?
        .array("jobs")?;
    values
        .iter()
        .enumerate()
        .map(|(index, value)| job_from_json(value, index + 1))
        .collect()
}

fn job_from_json(value: &JsonValue, index: usize) -> Result<Job, String> {
    let object = value.object(&format!("jobs[{index}]"))?;
    let field = |name: &str| {
        object
            .get(name)
            .ok_or_else(|| format!("jobs[{index}] is missing {name:?}"))
    };
    let font = PathBuf::from(field("font")?.string("font")?);
    let text = field("text")?.string("text")?.to_owned();
    let size = field("size_px")?.number("size_px")?;
    if !size.is_finite() || size <= 0.0 || size > f32::MAX as f64 {
        return Err(format!(
            "jobs[{index}].size_px must be a finite positive f32"
        ));
    }
    let polarity = match field("polarity")?.string("polarity")? {
        "dark" => Polarity::Dark,
        "light" => Polarity::Light,
        other => {
            return Err(format!(
                "jobs[{index}].polarity must be \"dark\" or \"light\", got {other:?}"
            ))
        }
    };
    let out = PathBuf::from(field("out")?.string("out")?);
    let padding = field("padding_px")?.number("padding_px")?;
    if padding < 0.0 || padding > u32::MAX as f64 || padding.fract() != 0.0 {
        return Err(format!("jobs[{index}].padding_px must be a u32"));
    }
    let axis = |name: &str| -> Result<Option<f32>, String> {
        object
            .get(name)
            .map(|value| {
                let value = value.number(name)? as f32;
                if !value.is_finite() {
                    return Err(format!("jobs[{index}].{name} must be finite"));
                }
                Ok(value)
            })
            .transpose()
    };
    // Optional device scale (device pixels per logical pixel, default 1). The
    // display ramp is keyed to the logical size, so a 17px button renders
    // with the same tracking at 1x and at phone density.
    let device_scale = match object.get("device_scale") {
        None => 1.0,
        Some(value) => {
            let scale = value.number("device_scale")?;
            if !scale.is_finite() || scale <= 0.0 || scale > 16.0 {
                return Err(format!("jobs[{index}].device_scale must be in (0, 16]"));
            }
            scale
        }
    };
    // Optional letter tracking: an em value, or "display" for Exciting's
    // size-dependent ramp. Absent means no tracking.
    let tracking_em = match object.get("tracking") {
        None => 0.0,
        Some(JsonValue::String(mode)) if mode == "display" => {
            display_tracking_em((size / device_scale) as f32)
        }
        Some(JsonValue::String(other)) => {
            return Err(format!(
                "jobs[{index}].tracking must be a number in em or \"display\", got {other:?}"
            ))
        }
        Some(JsonValue::Number(value)) => {
            if !value.is_finite() || value.abs() > f32::MAX as f64 {
                return Err(format!("jobs[{index}].tracking must be a finite f32"));
            }
            *value as f32
        }
        Some(_) => {
            return Err(format!(
                "jobs[{index}].tracking must be a number in em or \"display\""
            ))
        }
    };
    // Optional origin phases are device pixels, applied before scan conversion.
    let origin_coordinate = |name: &str| -> Result<f32, String> {
        let value = object
            .get(name)
            .map(|value| value.number(name))
            .transpose()?
            .unwrap_or(0.0);
        if !value.is_finite()
            || !(0.0..1.0).contains(&value)
            || !(0.0..1.0).contains(&(value as f32))
        {
            return Err(format!("jobs[{index}].{name} must be finite and in [0, 1)"));
        }
        Ok(value as f32)
    };
    Ok(Job {
        font,
        text,
        size_px: size as f32,
        polarity,
        out,
        padding_px: padding as u32,
        weight: axis("weight")?,
        optical_size: axis("optical_size")?,
        tracking_em,
        origin: OriginOffset {
            x_px: origin_coordinate("origin_x_px")?,
            y_px: origin_coordinate("origin_y_px")?,
        },
        // Optional small-size fitting: "vertical" or "off" (the default).
        fit: match object.get("fit") {
            None => FitMode::Off,
            Some(JsonValue::String(mode)) if mode == "off" => FitMode::Off,
            Some(JsonValue::String(mode)) if mode == "vertical" => FitMode::Vertical,
            Some(other) => {
                return Err(format!(
                    "jobs[{index}].fit must be \"vertical\" or \"off\", got {other:?}"
                ))
            }
        },
    })
}

#[derive(Debug)]
enum JsonValue {
    Object(BTreeMap<String, JsonValue>),
    Array(Vec<JsonValue>),
    String(String),
    Number(f64),
    Bool,
    Null,
}

impl JsonValue {
    fn object(&self, context: &str) -> Result<&BTreeMap<String, JsonValue>, String> {
        match self {
            Self::Object(value) => Ok(value),
            _ => Err(format!("{context} must be a JSON object")),
        }
    }

    fn array(&self, context: &str) -> Result<&[JsonValue], String> {
        match self {
            Self::Array(value) => Ok(value),
            _ => Err(format!("{context} must be a JSON array")),
        }
    }

    fn string(&self, context: &str) -> Result<&str, String> {
        match self {
            Self::String(value) => Ok(value),
            _ => Err(format!("{context} must be a JSON string")),
        }
    }

    fn number(&self, context: &str) -> Result<f64, String> {
        match self {
            Self::Number(value) => Ok(*value),
            _ => Err(format!("{context} must be a JSON number")),
        }
    }
}

struct JsonParser<'input> {
    input: &'input str,
    offset: usize,
}

impl<'input> JsonParser<'input> {
    fn new(input: &'input str) -> Self {
        Self { input, offset: 0 }
    }

    fn parse(mut self) -> Result<JsonValue, String> {
        self.skip_whitespace();
        let value = self.parse_value()?;
        self.skip_whitespace();
        if self.offset != self.input.len() {
            return self.error("trailing data after JSON value");
        }
        Ok(value)
    }

    fn parse_value(&mut self) -> Result<JsonValue, String> {
        self.skip_whitespace();
        match self.peek_char() {
            Some('{') => self.parse_object(),
            Some('[') => self.parse_array(),
            Some('"') => self.parse_string().map(JsonValue::String),
            Some('t') => self.parse_literal("true", JsonValue::Bool),
            Some('f') => self.parse_literal("false", JsonValue::Bool),
            Some('n') => self.parse_literal("null", JsonValue::Null),
            Some('-' | '0'..='9') => self.parse_number().map(JsonValue::Number),
            Some(character) => self.error(&format!("unexpected character {character:?}")),
            None => self.error("unexpected end of JSON"),
        }
    }

    fn parse_object(&mut self) -> Result<JsonValue, String> {
        self.expect_char('{')?;
        let mut object = BTreeMap::new();
        self.skip_whitespace();
        if self.consume_char('}') {
            return Ok(JsonValue::Object(object));
        }
        loop {
            self.skip_whitespace();
            if self.peek_char() != Some('"') {
                return self.error("object key must be a string");
            }
            let key = self.parse_string()?;
            self.skip_whitespace();
            self.expect_char(':')?;
            let value = self.parse_value()?;
            object.insert(key, value);
            self.skip_whitespace();
            if self.consume_char('}') {
                break;
            }
            self.expect_char(',')?;
        }
        Ok(JsonValue::Object(object))
    }

    fn parse_array(&mut self) -> Result<JsonValue, String> {
        self.expect_char('[')?;
        let mut array = Vec::new();
        self.skip_whitespace();
        if self.consume_char(']') {
            return Ok(JsonValue::Array(array));
        }
        loop {
            array.push(self.parse_value()?);
            self.skip_whitespace();
            if self.consume_char(']') {
                break;
            }
            self.expect_char(',')?;
        }
        Ok(JsonValue::Array(array))
    }

    fn parse_string(&mut self) -> Result<String, String> {
        self.expect_char('"')?;
        let mut output = String::new();
        loop {
            let character = self.next_char().ok_or_else(|| {
                format!("JSON error at byte {}: unterminated string", self.offset)
            })?;
            match character {
                '"' => return Ok(output),
                '\\' => match self.next_char() {
                    Some('"') => output.push('"'),
                    Some('\\') => output.push('\\'),
                    Some('/') => output.push('/'),
                    Some('b') => output.push('\u{0008}'),
                    Some('f') => output.push('\u{000c}'),
                    Some('n') => output.push('\n'),
                    Some('r') => output.push('\r'),
                    Some('t') => output.push('\t'),
                    Some('u') => output.push(self.parse_unicode_escape()?),
                    Some(escape) => {
                        return self.error(&format!("invalid string escape \\{escape}"))
                    }
                    None => return self.error("unterminated string escape"),
                },
                character if character <= '\u{001f}' => {
                    return self.error("unescaped control character in string")
                }
                character => output.push(character),
            }
        }
    }

    fn parse_unicode_escape(&mut self) -> Result<char, String> {
        let first = self.parse_hex_quad()?;
        let codepoint = if (0xd800..=0xdbff).contains(&first) {
            if !self.input[self.offset..].starts_with("\\u") {
                return self.error("high surrogate is missing its low surrogate");
            }
            self.offset += 2;
            let second = self.parse_hex_quad()?;
            if !(0xdc00..=0xdfff).contains(&second) {
                return self.error("invalid low surrogate");
            }
            0x10000 + ((u32::from(first) - 0xd800) << 10) + (u32::from(second) - 0xdc00)
        } else if (0xdc00..=0xdfff).contains(&first) {
            return self.error("unexpected low surrogate");
        } else {
            u32::from(first)
        };
        char::from_u32(codepoint)
            .ok_or_else(|| format!("JSON error at byte {}: invalid Unicode escape", self.offset))
    }

    fn parse_hex_quad(&mut self) -> Result<u16, String> {
        let end = self.offset.saturating_add(4);
        let digits = self.input.get(self.offset..end).ok_or_else(|| {
            format!(
                "JSON error at byte {}: incomplete Unicode escape",
                self.offset
            )
        })?;
        if !digits.bytes().all(|byte| byte.is_ascii_hexdigit()) {
            return self.error("invalid Unicode escape");
        }
        self.offset = end;
        u16::from_str_radix(digits, 16).map_err(|error| error.to_string())
    }

    fn parse_number(&mut self) -> Result<f64, String> {
        let start = self.offset;
        if self.consume_char('-') && self.peek_char().is_none() {
            return self.error("incomplete number");
        }
        match self.peek_char() {
            Some('0') => {
                self.next_char();
                if matches!(self.peek_char(), Some('0'..='9')) {
                    return self.error("leading zero in number");
                }
            }
            Some('1'..='9') => {
                while matches!(self.peek_char(), Some('0'..='9')) {
                    self.next_char();
                }
            }
            _ => return self.error("invalid number"),
        }
        if self.consume_char('.') {
            if !matches!(self.peek_char(), Some('0'..='9')) {
                return self.error("fraction has no digits");
            }
            while matches!(self.peek_char(), Some('0'..='9')) {
                self.next_char();
            }
        }
        if matches!(self.peek_char(), Some('e' | 'E')) {
            self.next_char();
            if matches!(self.peek_char(), Some('+' | '-')) {
                self.next_char();
            }
            if !matches!(self.peek_char(), Some('0'..='9')) {
                return self.error("exponent has no digits");
            }
            while matches!(self.peek_char(), Some('0'..='9')) {
                self.next_char();
            }
        }
        self.input[start..self.offset]
            .parse::<f64>()
            .map_err(|error| format!("JSON error at byte {start}: invalid number: {error}"))
    }

    fn parse_literal(&mut self, literal: &str, value: JsonValue) -> Result<JsonValue, String> {
        if self.input[self.offset..].starts_with(literal) {
            self.offset += literal.len();
            Ok(value)
        } else {
            self.error(&format!("expected {literal}"))
        }
    }

    fn skip_whitespace(&mut self) {
        while matches!(self.peek_char(), Some(' ' | '\n' | '\r' | '\t')) {
            self.next_char();
        }
    }

    fn expect_char(&mut self, expected: char) -> Result<(), String> {
        if self.consume_char(expected) {
            Ok(())
        } else {
            self.error(&format!("expected {expected:?}"))
        }
    }

    fn consume_char(&mut self, expected: char) -> bool {
        if self.peek_char() == Some(expected) {
            self.next_char();
            true
        } else {
            false
        }
    }

    fn peek_char(&self) -> Option<char> {
        self.input[self.offset..].chars().next()
    }

    fn next_char(&mut self) -> Option<char> {
        let character = self.peek_char()?;
        self.offset += character.len_utf8();
        Some(character)
    }

    fn error<T>(&self, message: &str) -> Result<T, String> {
        Err(format!("JSON error at byte {}: {message}", self.offset))
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn job_with_fields(fields: &str) -> Result<Job, String> {
        let json = format!(
            r#"{{"font":"fixture.ttf","text":"e","size_px":17,"polarity":"dark","out":"specimen.ppm","padding_px":12{fields}}}"#
        );
        job_from_json(&JsonParser::new(&json).parse()?, 1)
    }

    #[test]
    fn batch_origins_default_to_zero_and_accept_independent_fractional_coordinates() {
        assert_eq!(job_with_fields("").unwrap().origin, OriginOffset::default());
        for (fields, origin) in [
            (
                r#", "origin_x_px": 0.25"#,
                OriginOffset {
                    x_px: 0.25,
                    y_px: 0.0,
                },
            ),
            (
                r#", "origin_y_px": 0.5"#,
                OriginOffset {
                    x_px: 0.0,
                    y_px: 0.5,
                },
            ),
            (
                r#", "origin_x_px": 0.75, "origin_y_px": 0.25"#,
                OriginOffset {
                    x_px: 0.75,
                    y_px: 0.25,
                },
            ),
        ] {
            assert_eq!(job_with_fields(fields).unwrap().origin, origin);
        }
    }

    #[test]
    fn batch_origins_reject_wrong_types_and_values_outside_the_fractional_domain() {
        for field in ["origin_x_px", "origin_y_px"] {
            for value in [
                "1",
                "-0.25",
                "-1e-100",
                "1e999",
                "0.99999999999",
                "null",
                "true",
                "\"0.25\"",
            ] {
                let fields = format!(", {field:?}: {value}");
                let error = job_with_fields(&fields).unwrap_err();
                assert!(error.contains(field), "{fields}: {error}");
            }
        }
    }
}
