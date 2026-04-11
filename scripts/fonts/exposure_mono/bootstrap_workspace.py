#!/usr/bin/env python3
# @ref LLP 0098#proposed-repository-layout — create the tracked mono workspace layout, stable specimens, and glyph manifest before font drawing begins
# @ref LLP 0098#glyph-tracking-model — keep coverage state explicit from the start rather than discovering later what is and is not in scope

from __future__ import annotations

import argparse
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from common import (
    BUILD_DIR,
    MANIFEST_DIR,
    MONO_DIR,
    QA_DIR,
    RESEARCH_DIR,
    SPECIMENS_DIR,
    SRC_DIR,
    CoverageEntry,
    ensure_dir,
    expand_coverage_entries,
    format_codepoint,
    glyph_name_for_codepoint,
    load_config,
    unicode_name,
    write_csv,
)


SPECIMENS: dict[str, str] = {
    "ascii.txt": """ !\"#$%&'()*+,-./
0123456789:;<=>?
@ABCDEFGHIJKLMNO
PQRSTUVWXYZ[\\]^_
`abcdefghijklmno
pqrstuvwxyz{|}~
""",
    "ambiguity.txt": """0 O o
1 l I |
2 Z
5 S
8 B
() [] {}
` ' "
/ \\\\
rn m
cl d
""",
    "rust.txt": """fn parse_socket_path(input: &str) -> Result<PathBuf, Error> {
    let mut entries: Vec<&str> = input.split(':').collect();
    entries.retain(|item| !item.trim().is_empty());
    Ok(entries.iter().map(PathBuf::from).collect::<Vec<_>>().join(\"::\"))
}
""",
    "javascript.txt": """export async function loadConfig(path = \"./config.json\") {
  const response = await fetch(path, { cache: \"no-store\" });
  if (!response.ok) throw new Error(`HTTP ${response.status}`);
  return JSON.parse(await response.text());
}
""",
    "shell.txt": """#!/usr/bin/env bash
set -euo pipefail
export PS1='\\u@expose \\W %# '
for target in src docs tests; do
  printf '%s\\n' \"$target\"
done
""",
    "logs.txt": """2026-04-10T10:42:13.118Z INFO  compositor[4711]: frame=832 deadline_ms=8.33
2026-04-10T10:42:13.121Z WARN  terminal[5120]: glyph_missing cp=0x2593 fallback=JetBrainsMono
2026-04-10T10:42:13.144Z ERROR build[7312]: failed to open /tmp/expose/font-report.json
""",
    "hexdump.txt": """00000000  7f 45 4c 46 02 01 01 00  00 00 00 00 00 00 00 00  |.ELF............|
00000010  03 00 b7 00 01 00 00 00  80 05 40 00 00 00 00 00  |..........@.....|
00000020  40 00 00 00 00 00 00 00  d0 9f 00 00 00 00 00 00  |@...............|
""",
    "markdown.txt": """# Exposure Mono Review

- build script: `scripts/fonts/exposure_mono/build_font.py`
- fallback: `JetBrains Mono`
- status: **bootstrap**

| Key | Value |
| --- | --- |
| UPM | 2048 |
| Cell | 9 x 15 |
""",
    "table.txt": """PID   RSS_MB  STATE   CMD
4711   72.4  RUN     compositor
5120   18.7  IDLE    terminal
7312  105.9  RUN     build-font
""",
    "box-drawing.txt": """┌─────────────┬─────────────┐
│ left pane   │ right pane  │
├─────────────┼─────────────┤
│ logs        │ preview     │
└─────────────┴─────────────┘
""",
    "block-elements.txt": """progress: ▏▎▍▌▋▊▉█
levels:   ▁▂▃▄▅▆▇█
mix:      ░▒▓██▓▒░
""",
    "braille.txt": """Braille cells:
⣀⣄⣤⣦⣶⣷⣿
⠁⠃⠇⠏⠟⠿⡿
""",
    "powerline.txt": """ main  src/fonts/exposure_mono  build-font
 14:42  warm-cache
""",
    "i18n.txt": """façade déjà vu
smörgåsbord naїve
Διαγνωστικά / пример / zażółć
""",
}


def rows_for_manifest(entries: list[CoverageEntry], control_codepoints: set[int]) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    rows.append(
        {
            "codepoint_or_sequence": ".notdef",
            "glyph_name": ".notdef",
            "tier": "meta",
            "category": "required-meta",
            "unicode_name": "",
            "source_kind": "drawn",
            "status": "unstarted",
            "manual_hint_priority": "high",
            "review_required": "true",
            "notes": "required fallback glyph",
        }
    )
    for entry in entries:
        rows.append(
            {
                "codepoint_or_sequence": format_codepoint(entry.codepoint),
                "glyph_name": glyph_name_for_codepoint(entry.codepoint),
                "tier": entry.tier,
                "category": entry.category,
                "unicode_name": unicode_name(entry.codepoint),
                "source_kind": entry.source_kind,
                "status": "unstarted",
                "manual_hint_priority": "high" if entry.codepoint in control_codepoints else "normal",
                "review_required": "true" if entry.codepoint in control_codepoints or entry.tier == "A" else "false",
                "notes": "",
            }
        )
    return rows


def write_specimens(force: bool = False) -> None:
    ensure_dir(SPECIMENS_DIR)
    for filename, contents in SPECIMENS.items():
        target = SPECIMENS_DIR / filename
        if target.exists() and not force:
            continue
        target.write_text(contents, encoding="utf-8")


def ensure_layout() -> None:
    for path in [
        MONO_DIR / "config",
        MONO_DIR / "refs" / "9x15",
        MONO_DIR / "refs" / "benchmarks",
        RESEARCH_DIR / "metrics",
        RESEARCH_DIR / "glyph-analysis",
        RESEARCH_DIR / "review-sheets",
        SRC_DIR / "ufo",
        SRC_DIR / "designspace",
        BUILD_DIR / "ttf",
        BUILD_DIR / "otf",
        BUILD_DIR / "reports",
        QA_DIR / "renders",
        QA_DIR / "diffs",
        QA_DIR / "terminal",
        MANIFEST_DIR,
    ]:
        ensure_dir(path)


def main() -> None:
    parser = argparse.ArgumentParser(description="Bootstrap the tracked Exposure Mono workspace.")
    parser.add_argument("--force", action="store_true", help="Overwrite tracked specimen and manifest outputs.")
    args = parser.parse_args()

    config = load_config()
    ensure_layout()
    write_specimens(force=args.force)
    entries = expand_coverage_entries(config)
    control_codepoints = set(config["control_codepoints"])
    manifest_path = MANIFEST_DIR / "glyphs.csv"
    if args.force or not manifest_path.exists():
        write_csv(
            manifest_path,
            [
                "codepoint_or_sequence",
                "glyph_name",
                "tier",
                "category",
                "unicode_name",
                "source_kind",
                "status",
                "manual_hint_priority",
                "review_required",
                "notes",
            ],
            rows_for_manifest(entries, control_codepoints),
        )

    print("Bootstrapped Exposure Mono workspace at", MONO_DIR)


if __name__ == "__main__":
    main()
