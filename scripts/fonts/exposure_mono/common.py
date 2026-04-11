#!/usr/bin/env python3
# @ref LLP 0098#working-decisions — keep the mono workspace scriptable, tiered, and driven by an explicit metric scaffold
# @ref LLP 0098#proposed-repository-layout — centralize repo paths and coverage metadata so every mono script uses the same workspace contract

from __future__ import annotations

import csv
import json
import subprocess
import sys
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable


REPO_ROOT = Path(__file__).resolve().parents[3]
MONO_DIR = REPO_ROOT / "fonts" / "exposure-mono"
CONFIG_PATH = MONO_DIR / "config" / "build-config.json"
REFS_DIR = MONO_DIR / "refs"
RESEARCH_DIR = MONO_DIR / "research"
SRC_DIR = MONO_DIR / "src"
BUILD_DIR = MONO_DIR / "build"
QA_DIR = MONO_DIR / "qa"
SPECIMENS_DIR = MONO_DIR / "specimens"
MANIFEST_DIR = MONO_DIR / "manifests"
SCRIPTS_DIR = Path(__file__).resolve().parent


@dataclass(frozen=True)
class CoverageEntry:
    codepoint: int
    tier: str
    category: str
    source_kind: str


def load_config() -> dict:
    with CONFIG_PATH.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def ensure_dir(path: Path) -> Path:
    path.mkdir(parents=True, exist_ok=True)
    return path


def run(cmd: list[str], cwd: Path | None = None, allow_failure: bool = False) -> subprocess.CompletedProcess[str]:
    print("+", " ".join(str(part) for part in cmd))
    completed = subprocess.run(
        cmd,
        cwd=str(cwd) if cwd else None,
        text=True,
        capture_output=True,
    )
    if completed.stdout:
        print(completed.stdout.rstrip())
    if completed.stderr:
        print(completed.stderr.rstrip(), file=sys.stderr)
    if completed.returncode != 0 and not allow_failure:
        raise SystemExit(completed.returncode)
    return completed


def venv_tool(name: str) -> str:
    return str(Path(sys.executable).resolve().parent / name)


def glyph_name_for_codepoint(codepoint: int) -> str:
    if codepoint <= 0xFFFF:
        return f"uni{codepoint:04X}"
    return f"u{codepoint:05X}"


def format_codepoint(codepoint: int) -> str:
    return f"U+{codepoint:04X}"


def unicode_name(codepoint: int) -> str:
    return unicodedata.name(chr(codepoint), "")


def iter_codepoints(spec: dict) -> Iterable[int]:
    if "start" in spec and "end" in spec:
        yield from range(spec["start"], spec["end"] + 1)
        return
    for codepoint in spec.get("codepoints", []):
        yield codepoint


def source_kind_for_category(category: str) -> str:
    if category in {"box-drawing", "block-elements", "braille", "powerline"}:
        return "programmatic"
    if category in {"latin-1", "developer-punctuation"}:
        return "component"
    return "drawn"


def expand_coverage_entries(config: dict) -> list[CoverageEntry]:
    entries: list[CoverageEntry] = []
    for tier, specs in config["coverage_tiers"].items():
        for spec in specs:
            category = spec["category"]
            source_kind = source_kind_for_category(category)
            for codepoint in iter_codepoints(spec):
                entries.append(
                    CoverageEntry(
                        codepoint=codepoint,
                        tier=tier,
                        category=category,
                        source_kind=source_kind,
                    )
                )
    return entries


def write_json(path: Path, payload: object) -> None:
    ensure_dir(path.parent)
    with path.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, indent=2, sort_keys=True)
        handle.write("\n")


def write_csv(path: Path, fieldnames: list[str], rows: Iterable[dict[str, object]]) -> None:
    ensure_dir(path.parent)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


def load_manifest_rows(path: Path | None = None) -> list[dict[str, str]]:
    manifest_path = path or (MANIFEST_DIR / "glyphs.csv")
    if not manifest_path.exists():
        return []
    with manifest_path.open("r", encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))
