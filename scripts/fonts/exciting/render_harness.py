#!/usr/bin/env python3
"""Render deterministic Exciting specimens through Expose's shipping rasterizer."""

from __future__ import annotations

import argparse
import binascii
import hashlib
import json
import math
import os
import pathlib
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import unicodedata
import zlib
from dataclasses import dataclass
from typing import Iterable, Sequence


REPO_ROOT = pathlib.Path(__file__).resolve().parents[3]
DEFAULT_CONFIG = REPO_ROOT / "fonts" / "exciting" / "config" / "build-config.json"
HARNESS_ROOT = REPO_ROOT / "fonts" / "exciting" / "harness"
DEFAULT_STRINGS = ["nnoonn", "HHOO", "noon", "HOHO", "onHO", "10:08", "HOOnnoOH"]
DEFAULT_PADDING_PX = 12
GRID_COLUMNS = 4


@dataclass(frozen=True)
class SpecimenJob:
    text: str
    size_px: float
    size_label: str
    polarity: str
    slug: str
    ppm_path: pathlib.Path
    png_path: pathlib.Path


def ensure_dir(path: pathlib.Path) -> pathlib.Path:
    path.mkdir(parents=True, exist_ok=True)
    return path


def run(cmd: Sequence[str], cwd: pathlib.Path) -> None:
    print("+", " ".join(str(part) for part in cmd))
    completed = subprocess.run(
        list(cmd),
        cwd=str(cwd),
        text=True,
        capture_output=True,
    )
    if completed.stdout:
        print(completed.stdout.rstrip())
    if completed.stderr:
        print(completed.stderr.rstrip(), file=sys.stderr)
    if completed.returncode != 0:
        raise SystemExit(completed.returncode)


def png_chunk(kind: bytes, payload: bytes) -> bytes:
    body = kind + payload
    return struct.pack(">I", len(payload)) + body + struct.pack(">I", binascii.crc32(body))


def ppm_to_png(source: pathlib.Path, destination: pathlib.Path) -> None:
    # Copied from scripts/render-rung2-text-samples.py so harness conversion
    # uses the repository's existing dependency-free, deterministic encoder.
    with source.open("rb") as input_file:
        if input_file.readline() != b"P6\n":
            raise ValueError(f"{source} is not a binary PPM")
        width, height = map(int, input_file.readline().split())
        if input_file.readline() != b"255\n":
            raise ValueError(f"{source} is not 8-bit RGB")
        pixels = input_file.read()
    row_bytes = width * 3
    if len(pixels) != row_bytes * height:
        raise ValueError(f"{source} pixel length does not match {width}x{height}")
    scanlines = b"".join(
        b"\x00" + pixels[row * row_bytes : (row + 1) * row_bytes]
        for row in range(height)
    )
    png = b"\x89PNG\r\n\x1a\n"
    png += png_chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
    png += png_chunk(b"IDAT", zlib.compress(scanlines, level=9))
    png += png_chunk(b"IEND", b"")
    destination.write_bytes(png)


def read_ppm(path: pathlib.Path) -> tuple[int, int, bytes]:
    with path.open("rb") as input_file:
        if input_file.readline() != b"P6\n":
            raise ValueError(f"{path} is not a binary PPM")
        width, height = map(int, input_file.readline().split())
        if input_file.readline() != b"255\n":
            raise ValueError(f"{path} is not 8-bit RGB")
        pixels = input_file.read()
    if len(pixels) != width * height * 3:
        raise ValueError(f"{path} pixel length does not match {width}x{height}")
    return width, height, pixels


def write_rgb_png(path: pathlib.Path, width: int, height: int, pixels: bytes) -> None:
    row_bytes = width * 3
    scanlines = b"".join(
        b"\x00" + pixels[row * row_bytes : (row + 1) * row_bytes]
        for row in range(height)
    )
    png = b"\x89PNG\r\n\x1a\n"
    png += png_chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
    png += png_chunk(b"IDAT", zlib.compress(scanlines, level=9))
    png += png_chunk(b"IEND", b"")
    path.write_bytes(png)


FONT_5X7 = {
    " ": ("00000",) * 7,
    "-": ("00000", "00000", "00000", "11111", "00000", "00000", "00000"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ":": ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    "?": ("01110", "10001", "00001", "00010", "00100", "00000", "00100"),
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00010", "00100", "01000", "11111"),
    "3": ("11110", "00001", "00001", "01110", "00001", "00001", "11110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "10000", "11110", "00001", "00001", "11110"),
    "6": ("01110", "10000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00001", "01110"),
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01111", "10000", "10000", "10000", "10000", "10000", "01111"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01111", "10000", "10000", "10111", "10001", "10001", "01111"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "J": ("00001", "00001", "00001", "00001", "10001", "10001", "01110"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "10101", "01010"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
}


def draw_text(
    pixels: bytearray,
    image_width: int,
    x: int,
    y: int,
    text: str,
    color: tuple[int, int, int],
    scale: int = 2,
) -> None:
    cursor = x
    for character in text.upper():
        rows = FONT_5X7.get(character, FONT_5X7["?"])
        for row, bits in enumerate(rows):
            for column, bit in enumerate(bits):
                if bit != "1":
                    continue
                for dy in range(scale):
                    for dx in range(scale):
                        index = ((y + row * scale + dy) * image_width + cursor + column * scale + dx) * 3
                        pixels[index : index + 3] = bytes(color)
        cursor += 6 * scale


def text_width(text: str, scale: int = 2) -> int:
    return max(0, len(text) * 6 * scale - scale)


def fill_rect(
    pixels: bytearray,
    image_width: int,
    x: int,
    y: int,
    width: int,
    height: int,
    color: tuple[int, int, int],
) -> None:
    row = bytes(color) * width
    for destination_y in range(y, y + height):
        start = (destination_y * image_width + x) * 3
        pixels[start : start + width * 3] = row


def paste_rgb(
    destination: bytearray,
    destination_width: int,
    x: int,
    y: int,
    source_width: int,
    source_height: int,
    source: bytes,
) -> None:
    for source_y in range(source_height):
        source_start = source_y * source_width * 3
        destination_start = ((y + source_y) * destination_width + x) * 3
        destination[destination_start : destination_start + source_width * 3] = source[
            source_start : source_start + source_width * 3
        ]


def compose_grid(jobs: Sequence[SpecimenJob], candidate_id: str, destination: pathlib.Path) -> None:
    images = [read_ppm(job.ppm_path) for job in jobs]
    captions = [f"{job.text}  {job.size_label}PX {job.polarity}" for job in jobs]
    title = f"SPECIMEN {candidate_id}"
    margin = 12
    caption_height = 14
    cell_width = max(
        max(width for width, _, _ in images),
        max(text_width(caption) for caption in captions),
    ) + margin * 2
    cell_height = max(height for _, height, _ in images) + caption_height + margin * 3
    rows = math.ceil(len(jobs) / GRID_COLUMNS)
    title_height = 38
    grid_width = max(cell_width * GRID_COLUMNS, text_width(title) + margin * 2)
    grid_height = title_height + cell_height * rows
    pixels = bytearray(bytes((214, 217, 222)) * grid_width * grid_height)
    draw_text(pixels, grid_width, margin, 10, title, (30, 35, 43), 2)

    for index, (job, image, caption) in enumerate(zip(jobs, images, captions)):
        column = index % GRID_COLUMNS
        row = index // GRID_COLUMNS
        cell_x = column * cell_width
        cell_y = title_height + row * cell_height
        fill_rect(pixels, grid_width, cell_x + 1, cell_y + 1, cell_width - 2, cell_height - 2, (244, 245, 247))
        draw_text(pixels, grid_width, cell_x + margin, cell_y + margin, caption, (30, 35, 43), 2)
        image_width, image_height, image_pixels = image
        image_x = cell_x + (cell_width - image_width) // 2
        image_y = cell_y + margin * 2 + caption_height
        paste_rgb(pixels, grid_width, image_x, image_y, image_width, image_height, image_pixels)

    write_rgb_png(destination, grid_width, grid_height, bytes(pixels))


def sha256(path: pathlib.Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as input_file:
        for chunk in iter(lambda: input_file.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def specimen_slug(text: str) -> str:
    ascii_text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")
    slug = re.sub(r"[^a-z0-9]+", "-", ascii_text.lower()).strip("-")
    if slug:
        return slug
    codepoints = "-".join(f"u{ord(character):04x}" for character in text)
    return codepoints or "empty"


def format_size(size_px: float) -> str:
    if size_px.is_integer():
        return str(int(size_px))
    return format(size_px, ".6g")


def parse_sizes(raw_sizes: str) -> list[float]:
    sizes = []
    for value in raw_sizes.split(","):
        try:
            size = float(value)
        except ValueError as error:
            raise ValueError(f"invalid size {value!r}") from error
        if not math.isfinite(size) or size <= 0:
            raise ValueError(f"size must be finite and positive, got {value!r}")
        sizes.append(size)
    if not sizes:
        raise ValueError("--sizes must contain at least one size")
    if len({format_size(size) for size in sizes}) != len(sizes):
        raise ValueError("--sizes contains duplicate filename labels")
    return sizes


def parse_tracking(raw: str) -> str | float | None:
    """'none' -> None, 'display' -> the renderer's size-dependent ramp, else an em value."""
    value = raw.strip().lower()
    if value == "none":
        return None
    if value == "display":
        return "display"
    try:
        tracking = float(value)
    except ValueError as error:
        raise ValueError(f"--tracking must be 'none', 'display', or an em value, got {raw!r}") from error
    if not math.isfinite(tracking):
        raise ValueError("--tracking em value must be finite")
    return tracking


def tracking_field(tracking: str | float | None) -> dict:
    """The optional per-job field; omitted entirely when tracking is off so
    existing batches and manifests stay byte-identical."""
    return {} if tracking is None else {"tracking": tracking}


def load_strings(path: pathlib.Path) -> list[str]:
    strings = path.read_text(encoding="utf-8").splitlines()
    if not strings:
        raise ValueError(f"{path} contains no specimen strings")
    return strings


def harness_binary() -> pathlib.Path:
    target_setting = os.environ.get("CARGO_TARGET_DIR")
    target_dir = pathlib.Path(target_setting).expanduser() if target_setting else REPO_ROOT / "target"
    if not target_dir.is_absolute():
        target_dir = REPO_ROOT / target_dir
    binary = target_dir / "debug" / "font_harness"
    if not binary.exists():
        run(
            [
                "cargo",
                "build",
                "--offline",
                "-p",
                "expose-backend-headless",
                "--features",
                "font-harness",
            ],
            REPO_ROOT,
        )
    if not binary.is_file():
        raise FileNotFoundError(f"cargo did not create {binary}")
    return binary


def relative_to_repo(path: pathlib.Path) -> str:
    try:
        return str(path.resolve().relative_to(REPO_ROOT))
    except ValueError:
        return str(path.resolve())


def build_jobs(
    strings: Iterable[str],
    sizes: Iterable[float],
    temporary_dir: pathlib.Path,
    unlabeled_dir: pathlib.Path,
) -> list[SpecimenJob]:
    jobs = []
    output_names = set()
    for text in strings:
        slug = specimen_slug(text)
        for size_px in sizes:
            size_label = format_size(size_px)
            for polarity in ("dark", "light"):
                filename = f"{size_label}px-{polarity}-{slug}.png"
                if filename in output_names:
                    raise ValueError(f"specimen strings/sizes collide at output filename {filename}")
                output_names.add(filename)
                jobs.append(
                    SpecimenJob(
                        text=text,
                        size_px=size_px,
                        size_label=size_label,
                        polarity=polarity,
                        slug=slug,
                        ppm_path=temporary_dir / f"{len(jobs):04d}.ppm",
                        png_path=unlabeled_dir / filename,
                    )
                )
    return jobs


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--font", required=True, type=pathlib.Path)
    parser.add_argument("--id", required=True, dest="candidate_id")
    parser.add_argument("--config", type=pathlib.Path, default=DEFAULT_CONFIG)
    parser.add_argument("--sizes")
    parser.add_argument("--strings-file", type=pathlib.Path)
    parser.add_argument(
        "--tracking",
        default="none",
        help="letter tracking per job: 'none' (default), 'display' for Exciting's "
        "size-dependent ramp, or an em value such as -0.02",
    )
    args = parser.parse_args()

    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", args.candidate_id):
        parser.error("--id must contain only letters, digits, dot, underscore, or hyphen")
    font_path = args.font.resolve()
    if not font_path.is_file():
        parser.error(f"font does not exist: {font_path}")
    config_path = args.config.resolve()
    try:
        config = json.loads(config_path.read_text(encoding="utf-8"))
        raw_sizes = args.sizes or ",".join(str(size) for size in config["size_ladder_px"])
        sizes = parse_sizes(raw_sizes)
        strings = load_strings(args.strings_file.resolve()) if args.strings_file else list(DEFAULT_STRINGS)
        tracking = parse_tracking(args.tracking)
    except (OSError, ValueError, KeyError, json.JSONDecodeError) as error:
        parser.error(str(error))

    output_dir = HARNESS_ROOT / args.candidate_id
    if output_dir.exists():
        shutil.rmtree(output_dir)
    labeled_dir = ensure_dir(output_dir / "labeled")
    unlabeled_dir = ensure_dir(output_dir / "unlabeled")

    with tempfile.TemporaryDirectory(prefix="expose-font-harness-") as temporary:
        temporary_dir = pathlib.Path(temporary)
        try:
            jobs = build_jobs(strings, sizes, temporary_dir, unlabeled_dir)
        except ValueError as error:
            parser.error(str(error))
        batch = {
            "jobs": [
                {
                    "font": str(font_path),
                    "text": job.text,
                    "size_px": job.size_px,
                    "polarity": job.polarity,
                    "out": str(job.ppm_path),
                    "padding_px": DEFAULT_PADDING_PX,
                    **tracking_field(tracking),
                }
                for job in jobs
            ]
        }
        batch_path = temporary_dir / "jobs.json"
        batch_path.write_text(json.dumps(batch, ensure_ascii=False, sort_keys=True), encoding="utf-8")
        run([str(harness_binary()), "--batch", str(batch_path)], REPO_ROOT)

        for job in jobs:
            ppm_to_png(job.ppm_path, job.png_path)
        grid_path = labeled_dir / "grid.png"
        compose_grid(jobs, args.candidate_id, grid_path)

    png_paths = sorted(output_dir.rglob("*.png"))
    manifest = {
        "candidate_id": args.candidate_id,
        "config": relative_to_repo(config_path),
        "font": relative_to_repo(font_path),
        "font_sha256": sha256(font_path),
        "jobs": [
            {
                "out": relative_to_repo(job.png_path),
                "padding_px": DEFAULT_PADDING_PX,
                "polarity": job.polarity,
                "size_px": job.size_px,
                "text": job.text,
                **tracking_field(tracking),
            }
            for job in jobs
        ],
        "png_sha256": {
            str(path.relative_to(output_dir)): sha256(path)
            for path in png_paths
        },
    }
    manifest_path = output_dir / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(relative_to_repo(grid_path))
    print(relative_to_repo(manifest_path))


if __name__ == "__main__":
    main()
