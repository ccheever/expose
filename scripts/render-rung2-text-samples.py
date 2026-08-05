#!/usr/bin/env python3
"""Render LLP 0157 rung-2 owner samples without image-library dependencies."""

from __future__ import annotations

import argparse
import binascii
import pathlib
import struct
import subprocess
import tempfile
import zlib


REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT = REPO_ROOT / "docs" / "text-rasterization-samples"


def png_chunk(kind: bytes, payload: bytes) -> bytes:
    body = kind + payload
    return struct.pack(">I", len(payload)) + body + struct.pack(">I", binascii.crc32(body))


def ppm_to_png(source: pathlib.Path, destination: pathlib.Path) -> None:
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


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=pathlib.Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="expose-rung2-") as temporary:
        temporary_path = pathlib.Path(temporary)
        subprocess.run(
            [
                "cargo",
                "run",
                "--offline",
                "-p",
                "expose-backend-headless",
                "--example",
                "render_text_samples",
                "--",
                str(temporary_path),
            ],
            cwd=REPO_ROOT,
            check=True,
        )
        for source in sorted(temporary_path.glob("*.ppm")):
            destination = args.output / f"{source.stem}.png"
            ppm_to_png(source, destination)
            print(destination.relative_to(REPO_ROOT))


if __name__ == "__main__":
    main()
