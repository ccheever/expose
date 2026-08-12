#!/usr/bin/env python3
"""Render deterministic Exposure Sans candidate specimens.

@ref LLP 0160#the-specimen-harness — tune fonts through the rasterizer Expose ships.
@ref fonts/exposure-sans/SPEC.md#stage-a-render_specimenspy — Stage A output and stacking contract.
"""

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
import zlib
from dataclasses import dataclass
from typing import Iterable, Sequence


REPO_ROOT = pathlib.Path(__file__).resolve().parents[3]
EXPOSURE_SANS_ROOT = REPO_ROOT / "fonts" / "exposure-sans"
CANDIDATE_ROOT = EXPOSURE_SANS_ROOT / "build" / "candidates"
SPECIMEN_ROOT = EXPOSURE_SANS_ROOT / "specimens"
HARNESS_ROOT = EXPOSURE_SANS_ROOT / "harness"
DEFAULT_SIZES = (12.0, 14.0, 16.0, 17.0, 20.0, 24.0, 32.0)
DEFAULT_PADDING_PX = 12
GRID_COLUMNS = 4
GRID_PREVIEW_WIDTH = 480
GRID_PREVIEW_HEIGHT = 240


@dataclass(frozen=True)
class FontSpec:
    path: pathlib.Path
    weight: str


@dataclass(frozen=True)
class LineJob:
    specimen_path: pathlib.Path
    slug: str
    line_number: int
    text: str
    font: FontSpec
    size_px: float
    size_label: str
    polarity: str
    ppm_path: pathlib.Path


@dataclass(frozen=True)
class RenderedSpecimen:
    specimen_path: pathlib.Path
    slug: str
    font: FontSpec
    size_px: float
    size_label: str
    polarity: str
    line_count: int
    line_advance_px: int
    ppm_path: pathlib.Path
    png_path: pathlib.Path


def ensure_dir(path: pathlib.Path) -> pathlib.Path:
    path.mkdir(parents=True, exist_ok=True)
    return path


def png_chunk(kind: bytes, payload: bytes) -> bytes:
    body = kind + payload
    return struct.pack(">I", len(payload)) + body + struct.pack(">I", binascii.crc32(body))


def ppm_to_png(source: pathlib.Path, destination: pathlib.Path) -> None:
    """Encode P6 RGB as PNG without timestamps or dependency-specific metadata."""
    width, height, pixels = read_ppm(source)
    row_bytes = width * 3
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


def write_ppm(path: pathlib.Path, width: int, height: int, pixels: bytes) -> None:
    if len(pixels) != width * height * 3:
        raise ValueError(f"pixel length does not match {width}x{height}")
    with path.open("wb") as output_file:
        output_file.write(f"P6\n{width} {height}\n255\n".encode("ascii"))
        output_file.write(pixels)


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


def resize_to_fit(
    width: int,
    height: int,
    pixels: bytes,
    maximum_width: int,
    maximum_height: int,
) -> tuple[int, int, bytes]:
    scale = min(maximum_width / width, maximum_height / height, 1.0)
    if scale == 1.0:
        return width, height, pixels
    target_width = max(1, math.floor(width * scale))
    target_height = max(1, math.floor(height * scale))
    resized = bytearray(target_width * target_height * 3)
    for target_y in range(target_height):
        source_y = min(height - 1, target_y * height // target_height)
        for target_x in range(target_width):
            source_x = min(width - 1, target_x * width // target_width)
            source_offset = (source_y * width + source_x) * 3
            target_offset = (target_y * target_width + target_x) * 3
            resized[target_offset : target_offset + 3] = pixels[source_offset : source_offset + 3]
    return target_width, target_height, bytes(resized)


def compose_grid(
    renders: Sequence[RenderedSpecimen], candidate_id: str, destination: pathlib.Path
) -> None:
    margin = 12
    caption_height = 14
    title_height = 38
    images = [
        resize_to_fit(*read_ppm(render.ppm_path), GRID_PREVIEW_WIDTH, GRID_PREVIEW_HEIGHT)
        for render in renders
    ]
    captions = [
        f"{render.slug} {render.size_label}PX {render.font.weight} {render.polarity}"
        for render in renders
    ]
    title = f"SPECIMEN {candidate_id}"
    if not renders:
        width = max(text_width(title) + margin * 2, 320)
        height = title_height
        pixels = bytearray(bytes((214, 217, 222)) * width * height)
        draw_text(pixels, width, margin, 10, title, (30, 35, 43), 2)
        write_rgb_png(destination, width, height, bytes(pixels))
        return

    cell_width = max(
        max(width for width, _, _ in images),
        max(text_width(caption) for caption in captions),
    ) + margin * 2
    cell_height = max(height for _, height, _ in images) + caption_height + margin * 3
    rows = math.ceil(len(renders) / GRID_COLUMNS)
    grid_width = max(cell_width * GRID_COLUMNS, text_width(title) + margin * 2)
    grid_height = title_height + cell_height * rows
    pixels = bytearray(bytes((214, 217, 222)) * grid_width * grid_height)
    draw_text(pixels, grid_width, margin, 10, title, (30, 35, 43), 2)

    for index, (image, caption) in enumerate(zip(images, captions)):
        column = index % GRID_COLUMNS
        row = index // GRID_COLUMNS
        cell_x = column * cell_width
        cell_y = title_height + row * cell_height
        fill_rect(
            pixels,
            grid_width,
            cell_x + 1,
            cell_y + 1,
            cell_width - 2,
            cell_height - 2,
            (244, 245, 247),
        )
        draw_text(pixels, grid_width, cell_x + margin, cell_y + margin, caption, (30, 35, 43), 2)
        image_width, image_height, image_pixels = image
        image_x = cell_x + (cell_width - image_width) // 2
        image_y = cell_y + margin * 2 + caption_height
        paste_rgb(
            pixels,
            grid_width,
            image_x,
            image_y,
            image_width,
            image_height,
            image_pixels,
        )

    write_rgb_png(destination, grid_width, grid_height, bytes(pixels))


def sha256(path: pathlib.Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as input_file:
        for chunk in iter(lambda: input_file.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def format_size(size_px: float) -> str:
    if size_px.is_integer():
        return str(int(size_px))
    return format(size_px, ".6g")


def parse_sizes(raw_sizes: str) -> list[float]:
    sizes = []
    for raw_value in raw_sizes.split(","):
        value = raw_value.strip()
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


def harness_binary() -> pathlib.Path:
    target_setting = os.environ.get("CARGO_TARGET_DIR")
    target_dir = pathlib.Path(target_setting).expanduser() if target_setting else REPO_ROOT / "target"
    if not target_dir.is_absolute():
        target_dir = REPO_ROOT / target_dir
    binary = target_dir / "debug" / "font_harness"
    if not binary.is_file():
        raise FileNotFoundError(
            f"font harness does not exist at {binary}; build it separately before rendering"
        )
    return binary


def relative_to_repo(path: pathlib.Path) -> str:
    try:
        return str(path.resolve().relative_to(REPO_ROOT))
    except ValueError:
        return str(path.resolve())


def background_byte(polarity: str) -> int:
    return 255 if polarity == "dark" else 0


def build_jobs(
    specimen_path: pathlib.Path,
    lines: Iterable[str],
    fonts: Sequence[FontSpec],
    sizes: Sequence[float],
    temporary_dir: pathlib.Path,
) -> list[LineJob]:
    jobs = []
    slug = specimen_path.stem
    for font in fonts:
        for size_px in sizes:
            size_label = format_size(size_px)
            for polarity in ("dark", "light"):
                for line_number, line in enumerate(lines, 1):
                    jobs.append(
                        LineJob(
                            specimen_path=specimen_path,
                            slug=slug,
                            line_number=line_number,
                            text=line,
                            font=font,
                            size_px=size_px,
                            size_label=size_label,
                            polarity=polarity,
                            ppm_path=temporary_dir
                            / slug
                            / f"{font.weight}-{size_label}-{polarity}-{line_number:03d}.ppm",
                        )
                    )
    return jobs


def batch_payload(jobs: Sequence[LineJob]) -> dict[str, object]:
    return {
        "jobs": [
            {
                "font": str(job.font.path),
                "text": job.text,
                "size_px": job.size_px,
                "polarity": job.polarity,
                "out": str(job.ppm_path),
                "padding_px": 0,
            }
            for job in jobs
        ]
    }


def run_batch(binary: pathlib.Path, jobs: Sequence[LineJob], batch_path: pathlib.Path) -> subprocess.CompletedProcess[str]:
    batch_path.parent.mkdir(parents=True, exist_ok=True)
    for job in jobs:
        job.ppm_path.parent.mkdir(parents=True, exist_ok=True)
    batch_path.write_text(
        json.dumps(batch_payload(jobs), ensure_ascii=False, sort_keys=True),
        encoding="utf-8",
    )
    return subprocess.run(
        [str(binary), "--batch", str(batch_path)],
        cwd=str(REPO_ROOT),
        text=True,
        capture_output=True,
    )


def normalized_error(completed: subprocess.CompletedProcess[str], temporary_dir: pathlib.Path) -> str:
    message = (completed.stderr or completed.stdout or f"font_harness exited {completed.returncode}").strip()
    return message.replace(str(temporary_dir), "<temporary>").replace(str(REPO_ROOT), ".")


def failed_job_index(message: str) -> int | None:
    match = re.search(r"\bjob (\d+) failed:", message)
    return int(match.group(1)) - 1 if match else None


def compose_lines(
    line_jobs: Sequence[LineJob],
    line_advance_px: int,
    polarity: str,
    destination: pathlib.Path,
) -> None:
    images = [read_ppm(job.ppm_path) for job in line_jobs]
    content_width = max(width for width, _, _ in images)
    content_height = max(
        index * line_advance_px + height for index, (_, height, _) in enumerate(images)
    )
    width = content_width + DEFAULT_PADDING_PX * 2
    height = content_height + DEFAULT_PADDING_PX * 2
    pixels = bytearray(bytes((background_byte(polarity),)) * width * height * 3)
    for index, (image_width, image_height, image_pixels) in enumerate(images):
        paste_rgb(
            pixels,
            width,
            DEFAULT_PADDING_PX,
            DEFAULT_PADDING_PX + index * line_advance_px,
            image_width,
            image_height,
            image_pixels,
        )
    write_ppm(destination, width, height, bytes(pixels))


def render_successful_specimen(
    jobs: Sequence[LineJob],
    lines: Sequence[str],
    unlabeled_dir: pathlib.Path,
    temporary_dir: pathlib.Path,
) -> list[RenderedSpecimen]:
    renders = []
    by_key: dict[tuple[str, str, str], list[LineJob]] = {}
    for job in jobs:
        key = (job.font.weight, job.size_label, job.polarity)
        by_key.setdefault(key, []).append(job)

    for line_jobs in by_key.values():
        first = line_jobs[0]
        line_advance_px = round(first.size_px * 1.5)
        filename = (
            f"{first.size_label}px-{first.font.weight}-{first.polarity}-{first.slug}.png"
        )
        png_path = unlabeled_dir / filename
        ppm_path = temporary_dir / "composed" / f"{filename}.ppm"
        ppm_path.parent.mkdir(parents=True, exist_ok=True)
        compose_lines(line_jobs, line_advance_px, first.polarity, ppm_path)
        ppm_to_png(ppm_path, png_path)
        renders.append(
            RenderedSpecimen(
                specimen_path=first.specimen_path,
                slug=first.slug,
                font=first.font,
                size_px=first.size_px,
                size_label=first.size_label,
                polarity=first.polarity,
                line_count=len(lines),
                line_advance_px=line_advance_px,
                ppm_path=ppm_path,
                png_path=png_path,
            )
        )
    return renders


def resolve_inputs(args: argparse.Namespace, parser: argparse.ArgumentParser) -> tuple[str, list[FontSpec]]:
    if args.candidate is not None:
        if args.candidate_id is not None:
            parser.error("--id is only valid with --font")
        candidate_id = args.candidate
        candidate_dir = CANDIDATE_ROOT / candidate_id
        fonts = [
            FontSpec(candidate_dir / "ExposureSans-Regular.ttf", "w400"),
            FontSpec(candidate_dir / "ExposureSans-Bold.ttf", "w700"),
        ]
    else:
        if args.candidate_id is None:
            parser.error("--font requires --id")
        candidate_id = args.candidate_id
        fonts = [FontSpec(args.font.resolve(), "w400")]

    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", candidate_id):
        parser.error("id must contain only letters, digits, dot, underscore, or hyphen")
    for font in fonts:
        if not font.path.is_file():
            parser.error(f"font does not exist: {font.path}")
    return candidate_id, fonts


def main() -> None:
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--candidate")
    mode.add_argument("--font", type=pathlib.Path)
    parser.add_argument("--id", dest="candidate_id")
    parser.add_argument("--sizes", default=",".join(format_size(size) for size in DEFAULT_SIZES))
    parser.add_argument("--strict", action="store_true")
    args = parser.parse_args()

    candidate_id, fonts = resolve_inputs(args, parser)
    try:
        sizes = parse_sizes(args.sizes)
        binary = harness_binary()
    except (OSError, ValueError) as error:
        parser.error(str(error))

    specimen_paths = sorted(SPECIMEN_ROOT.glob("*.txt"))
    if not specimen_paths:
        parser.error(f"no specimen files found under {SPECIMEN_ROOT}")

    output_dir = HARNESS_ROOT / candidate_id
    if output_dir.exists():
        shutil.rmtree(output_dir)
    labeled_dir = ensure_dir(output_dir / "labeled")
    unlabeled_dir = ensure_dir(output_dir / "unlabeled")

    renders: list[RenderedSpecimen] = []
    failures: list[dict[str, object]] = []
    specimen_records: list[dict[str, object]] = []

    with tempfile.TemporaryDirectory(prefix="exposure-sans-harness-") as temporary:
        temporary_dir = pathlib.Path(temporary)
        for specimen_index, specimen_path in enumerate(specimen_paths):
            lines = specimen_path.read_text(encoding="utf-8").splitlines()
            if not lines:
                failures.append(
                    {
                        "specimen": relative_to_repo(specimen_path),
                        "slug": specimen_path.stem,
                        "error": "specimen contains no lines",
                    }
                )
                specimen_records.append(
                    {
                        "path": relative_to_repo(specimen_path),
                        "slug": specimen_path.stem,
                        "line_count": 0,
                        "status": "skipped",
                    }
                )
                continue

            jobs = build_jobs(specimen_path, lines, fonts, sizes, temporary_dir / "lines")
            completed = run_batch(
                binary,
                jobs,
                temporary_dir / "batches" / f"{specimen_index:03d}-{specimen_path.stem}.json",
            )
            missing_index = next(
                (index for index, job in enumerate(jobs) if not job.ppm_path.is_file()),
                None,
            )
            if completed.returncode != 0 or missing_index is not None:
                error = normalized_error(completed, temporary_dir)
                index = failed_job_index(error)
                if index is None:
                    index = missing_index
                failure: dict[str, object] = {
                    "specimen": relative_to_repo(specimen_path),
                    "slug": specimen_path.stem,
                    "error": error or "font_harness did not write every requested PPM",
                }
                if index is not None and 0 <= index < len(jobs):
                    job = jobs[index]
                    failure.update(
                        {
                            "line_number": job.line_number,
                            "text": job.text,
                            "size_px": job.size_px,
                            "weight": job.font.weight,
                            "polarity": job.polarity,
                        }
                    )
                failures.append(failure)
                specimen_records.append(
                    {
                        "path": relative_to_repo(specimen_path),
                        "slug": specimen_path.stem,
                        "line_count": len(lines),
                        "status": "skipped",
                    }
                )
                continue

            renders.extend(
                render_successful_specimen(jobs, lines, unlabeled_dir, temporary_dir)
            )
            specimen_records.append(
                {
                    "path": relative_to_repo(specimen_path),
                    "slug": specimen_path.stem,
                    "line_count": len(lines),
                    "status": "rendered",
                }
            )

        grid_path = labeled_dir / "grid.png"
        compose_grid(renders, candidate_id, grid_path)

        png_paths = sorted(output_dir.rglob("*.png"))
        manifest = {
            "candidate_id": candidate_id,
            "fonts": [
                {
                    "path": relative_to_repo(font.path),
                    "weight": font.weight,
                    "sha256": sha256(font.path),
                }
                for font in fonts
            ],
            "sizes_px": sizes,
            "padding_px": DEFAULT_PADDING_PX,
            "specimens": specimen_records,
            "renders": [
                {
                    "out": relative_to_repo(render.png_path),
                    "specimen": relative_to_repo(render.specimen_path),
                    "slug": render.slug,
                    "size_px": render.size_px,
                    "weight": render.font.weight,
                    "polarity": render.polarity,
                    "line_count": render.line_count,
                    "line_advance_px": render.line_advance_px,
                }
                for render in renders
            ],
            "failures": failures,
            "png_sha256": {
                str(path.relative_to(output_dir)): sha256(path) for path in png_paths
            },
        }
        manifest_path = output_dir / "manifest.json"
        manifest_path.write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )

    print(relative_to_repo(grid_path))
    print(relative_to_repo(manifest_path))
    if failures:
        print(f"skipped {len(failures)} specimen(s); see manifest failures", file=sys.stderr)
        if args.strict:
            raise SystemExit(1)


if __name__ == "__main__":
    main()
