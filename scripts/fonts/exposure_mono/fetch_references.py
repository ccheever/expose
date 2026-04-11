#!/usr/bin/env python3
# @ref LLP 0098#execution-phases — fetch and vendor the 9x15 corpus and benchmark fonts before drawing anything
# @ref LLP 0098#deliverables — keep provenance and licensing alongside the vendored reference assets

from __future__ import annotations

import argparse
import shutil
import sys
import tempfile
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from common import MONO_DIR, ensure_dir, load_config, run, write_json


def copy_reference_files(repo_dir: Path, files: list[str], destination: Path) -> list[str]:
    copied: list[str] = []
    ensure_dir(destination)
    for relative_path in files:
        source = repo_dir / relative_path
        target = destination / source.name
        if not source.exists():
            raise FileNotFoundError(f"missing upstream file: {relative_path}")
        shutil.copy2(source, target)
        copied.append(target.name)
    return copied


def fetch_repo(url: str, refresh: bool = False) -> tuple[Path, str]:
    temp_dir = Path(tempfile.mkdtemp(prefix="exposure-mono-ref-"))
    repo_dir = temp_dir / "repo"
    clone_args = ["git", "clone", "--depth", "1", url, str(repo_dir)]
    run(clone_args)
    if refresh:
        run(["git", "-C", str(repo_dir), "fetch", "--depth", "1", "origin", "HEAD"])
    commit = run(["git", "-C", str(repo_dir), "rev-parse", "HEAD"]).stdout.strip()
    return repo_dir, commit


def main() -> None:
    parser = argparse.ArgumentParser(description="Fetch and vendor Exposure Mono reference assets.")
    parser.add_argument("--refresh", action="store_true", help="Re-fetch upstream references even if destination files already exist.")
    args = parser.parse_args()

    config = load_config()
    refs_root = ensure_dir(MONO_DIR / "refs")

    xorg_repo_dir, xorg_commit = fetch_repo(config["reference_repos"]["xorg_misc_misc"], refresh=args.refresh)
    xorg_dest = refs_root / "9x15"
    xorg_files = copy_reference_files(xorg_repo_dir, config["reference_files"]["xorg_misc_misc"], xorg_dest)
    write_json(
        xorg_dest / "source.json",
        {
            "repo": config["reference_repos"]["xorg_misc_misc"],
            "commit": xorg_commit,
            "files": xorg_files,
        },
    )

    benchmark_repo_dir, benchmark_commit = fetch_repo(config["reference_repos"]["jetbrains_mono"], refresh=args.refresh)
    benchmark_dest = refs_root / "benchmarks"
    benchmark_files = copy_reference_files(benchmark_repo_dir, config["reference_files"]["jetbrains_mono"], benchmark_dest)
    write_json(
        benchmark_dest / "source.json",
        {
            "repo": config["reference_repos"]["jetbrains_mono"],
            "commit": benchmark_commit,
            "files": benchmark_files,
        },
    )

    print("Vendored 9x15 and JetBrains Mono references into", refs_root)


if __name__ == "__main__":
    main()
