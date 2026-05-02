#!/usr/bin/env python3
"""Regression tests for LLP 0132 trace-oracle decoding."""

from __future__ import annotations

import importlib.util
import shutil
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parent
DECODE_PATH = ROOT / "decode.py"


def load_decode_module():
    spec = importlib.util.spec_from_file_location("usb_trace_oracle_decode", DECODE_PATH)
    assert spec is not None
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def copy_fixture(tmp_path: Path) -> Path:
    source = ROOT / "test-capture"
    target = tmp_path / "fixture"
    shutil.copytree(source, target)
    return target


def test_decode_synthetic_stock_capture(tmp_path: Path) -> None:
    decode = load_decode_module()
    bundle = copy_fixture(tmp_path)

    assert decode.main([str(bundle)]) == 0

    actual = (bundle / "decoded" / "actions.txt").read_text(encoding="utf-8")
    expected = (bundle / "expected" / "actions.txt").read_text(encoding="utf-8")
    assert actual == expected

    gates = (bundle / "decoded" / "candidate_gates.txt").read_text(encoding="utf-8")
    assert "/sys/class/typec/port0/data_role -> device" in gates
    assert "/sys/class/typec/port0/preferred_role source" in gates

    summary = (bundle / "decoded" / "decode-summary.txt").read_text(encoding="utf-8")
    assert "raw_lines: 19" in summary
    assert "netlink_uevent_count: 1" in summary
    assert "opaque_binder_handle_count: 1" in summary


def test_decode_stage0_events(tmp_path: Path) -> None:
    decode = load_decode_module()
    bundle = copy_fixture(tmp_path)

    assert decode.main(["--stage0", str(bundle / "stage0")]) == 0

    actual = (bundle / "stage0" / "stage0-actions.txt").read_text(encoding="utf-8")
    expected = (bundle / "expected" / "stage0-actions.txt").read_text(encoding="utf-8")
    assert actual == expected


def test_decode_idle_capture_without_strace(tmp_path: Path) -> None:
    decode = load_decode_module()
    bundle = tmp_path / "idle"
    (bundle / "raw").mkdir(parents=True)
    (bundle / "markers.txt").write_text(
        "100000000000\t1770000000000000000\tPRE_idle_no_hub\n",
        encoding="utf-8",
    )

    assert decode.main([str(bundle)]) == 0

    assert (bundle / "decoded" / "actions.txt").read_text(encoding="utf-8") == "\n"
    summary = (bundle / "decoded" / "decode-summary.txt").read_text(encoding="utf-8")
    assert "missing_strace: true" in summary
    assert "strace_unavailable: false" in summary
    assert "curated_lines: 0" in summary


def test_decode_reads_all_strace_thread_files_once(tmp_path: Path) -> None:
    decode = load_decode_module()
    bundle = copy_fixture(tmp_path)
    raw = bundle / "raw"
    base = raw / "strace.log"

    shutil.copyfile(base, raw / "strace.log.1111")
    (raw / "strace.log.2222").write_text(
        "\n".join(
            [
                '2222 1770000000.019000 openat(AT_FDCWD, "/tmp/usb-trace-sys/class/typec/port0/mode", O_RDONLY|O_CLOEXEC) = 42</tmp/usb-trace-sys/class/typec/port0/mode> <0.000010>',
                '2222 1770000000.020000 read(42</tmp/usb-trace-sys/class/typec/port0/mode>, "dfp\\n", 4096) = 4 <0.000020>',
            ]
        )
        + "\n",
        encoding="utf-8",
    )

    assert decode.main([str(bundle)]) == 0

    actions = (bundle / "decoded" / "actions.txt").read_text(encoding="utf-8")
    assert "/sys/class/typec/port0/mode -> dfp" in actions

    summary = (bundle / "decoded" / "decode-summary.txt").read_text(encoding="utf-8")
    assert "raw_lines: 21" in summary
