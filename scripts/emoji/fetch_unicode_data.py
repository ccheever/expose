#!/usr/bin/env python3
from __future__ import annotations

import argparse
from pathlib import Path

from emoji_pipeline import download_unicode_emoji_test


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Download Unicode emoji-test.txt into assets/emoji/unicode.")
    parser.add_argument(
        "--url",
        default="https://unicode.org/Public/emoji/latest/emoji-test.txt",
        help="Official Unicode emoji-test.txt URL.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("assets/emoji/unicode/emoji-test.txt"),
        help="Where to write emoji-test.txt.",
    )
    parser.add_argument(
        "--metadata-output",
        type=Path,
        default=Path("assets/emoji/unicode/source.json"),
        help="Where to write download metadata.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    metadata = download_unicode_emoji_test(args.url, args.output, args.metadata_output)
    print(f"Downloaded {args.url} -> {args.output}")
    print(f"Saved metadata -> {args.metadata_output}")
    print(f"Payload size: {metadata['size_bytes']} bytes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
