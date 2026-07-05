#!/usr/bin/env python3
"""Classify a P-GREEN Cynthion keyboard-correlation run.

The correlation wrapper records three independent views of an attended keypress
window:

* macOS CGEvent keydown events;
* macOS parsed Dell HID element values;
* macOS raw Dell HID input reports;
* Cynthion USB pcap endpoint-1 interrupt-IN reports.

This script reduces those logs to a classification so the next action is based
on evidence instead of guessing which layer missed the keypress.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path


def parse_key_values(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    if not path.exists():
        return values
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if "=" not in line:
            continue
        key, value = line.split("=", 1)
        values[key.strip()] = value.strip()
    return values


def parse_monitor_log(path: Path) -> dict[str, int | str]:
    result: dict[str, int | str] = {
        "raw_hid_events": 0,
        "raw_hid_printed": 0,
        "raw_hid_nonzero_reports": 0,
        "raw_hid_nonzero_only": "unknown",
    }
    if not path.exists():
        result["raw_hid_missing"] = 1
        return result

    nonzero_reports = 0
    complete_re = re.compile(
        r"monitor_complete events=(?P<events>\d+) printed=(?P<printed>\d+) nonzero_only=(?P<nonzero_only>\w+)"
    )
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if " nonzero=yes " in f" {line} ":
            nonzero_reports += 1
        match = complete_re.search(line)
        if match:
            result["raw_hid_events"] = int(match.group("events"))
            result["raw_hid_printed"] = int(match.group("printed"))
            result["raw_hid_nonzero_only"] = match.group("nonzero_only")
    result["raw_hid_nonzero_reports"] = nonzero_reports
    return result


def parse_event_log(path: Path) -> dict[str, int | str]:
    result: dict[str, int | str] = {
        "event_monitor_events": 0,
        "event_monitor_printed": 0,
        "event_monitor_keydowns": 0,
        "event_monitor_keydown_only": "unknown",
    }
    if not path.exists():
        result["event_monitor_missing"] = 1
        return result

    keydowns = 0
    complete_re = re.compile(
        r"event_monitor_complete events=(?P<events>\d+) printed=(?P<printed>\d+) keydown_only=(?P<keydown_only>\w+)"
    )
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if " type=keydown " in f" {line} ":
            keydowns += 1
        match = complete_re.search(line)
        if match:
            result["event_monitor_events"] = int(match.group("events"))
            result["event_monitor_printed"] = int(match.group("printed"))
            result["event_monitor_keydown_only"] = match.group("keydown_only")
    result["event_monitor_keydowns"] = keydowns
    return result


def parse_value_log(path: Path) -> dict[str, int | str]:
    result: dict[str, int | str] = {
        "value_hid_values": 0,
        "value_hid_printed": 0,
        "value_hid_nonzero_values": 0,
        "value_hid_nonzero_only": "unknown",
    }
    if not path.exists():
        result["value_hid_missing"] = 1
        return result

    complete_re = re.compile(
        r"value_monitor_complete values=(?P<values>\d+) printed=(?P<printed>\d+) nonzero=(?P<nonzero>\d+) nonzero_only=(?P<nonzero_only>\w+)"
    )
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        match = complete_re.search(line)
        if match:
            result["value_hid_values"] = int(match.group("values"))
            result["value_hid_printed"] = int(match.group("printed"))
            result["value_hid_nonzero_values"] = int(match.group("nonzero"))
            result["value_hid_nonzero_only"] = match.group("nonzero_only")
    return result


def parse_all_keyboards_log(path: Path) -> dict[str, int | str]:
    result: dict[str, int | str] = {
        "all_keyboard_devices": 0,
        "all_keyboard_events": 0,
        "all_keyboard_printed": 0,
        "all_keyboard_nonzero_reports": 0,
        "all_keyboard_dell_nonzero_reports": 0,
        "all_keyboard_non_dell_nonzero_reports": 0,
        "all_keyboard_nonzero_only": "unknown",
    }
    if not path.exists():
        result["all_keyboard_missing"] = 1
        return result

    complete_re = re.compile(
        r"all_keyboard_report_monitor_complete devices=(?P<devices>\d+) events=(?P<events>\d+) "
        r"printed=(?P<printed>\d+) nonzero=(?P<nonzero>\d+) nonzero_only=(?P<nonzero_only>\w+)"
    )
    event_re = re.compile(
        r"\bvendor=(?P<vendor>0x[0-9a-fA-F]+)\s+product=(?P<product>0x[0-9a-fA-F]+)\s+"
        r"location=(?P<location>0x[0-9a-fA-F]+).*?\bnonzero=yes\b"
    )
    dell_nonzero = 0
    non_dell_nonzero = 0
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        match = complete_re.search(line)
        if match:
            result["all_keyboard_devices"] = int(match.group("devices"))
            result["all_keyboard_events"] = int(match.group("events"))
            result["all_keyboard_printed"] = int(match.group("printed"))
            result["all_keyboard_nonzero_reports"] = int(match.group("nonzero"))
            result["all_keyboard_nonzero_only"] = match.group("nonzero_only")
        event_match = event_re.search(line)
        if not event_match:
            continue
        vendor = event_match.group("vendor").lower()
        product = event_match.group("product").lower()
        location = event_match.group("location").lower()
        if vendor == "0x413c" and product == "0x2113" and location == "0x100000":
            dell_nonzero += 1
        else:
            non_dell_nonzero += 1
    result["all_keyboard_dell_nonzero_reports"] = dell_nonzero
    result["all_keyboard_non_dell_nonzero_reports"] = non_dell_nonzero
    return result


def payload_is_nonzero(payload: str) -> bool:
    if payload == "<zero-length>":
        return False
    if not payload:
        return False
    try:
        data = bytes.fromhex(payload)
    except ValueError:
        return True
    return any(byte != 0 for byte in data)


def parse_pcap_summary(path: Path) -> dict[str, int | str]:
    result: dict[str, int | str] = {
        "pcap_records": 0,
        "pcap_duration_s": "0",
        "pcap_ep1_in_polls": 0,
        "pcap_ep1_in_total": 0,
        "pcap_ep1_in_nonzero_payloads": 0,
        "pcap_out_ep0_nonzero_payloads": 0,
        "pcap_nonzero_data_payloads": 0,
    }
    if not path.exists():
        result["pcap_summary_missing"] = 1
        return result

    current_token: str | None = None
    payload_re = re.compile(r"^\s{4}(?P<payload>\S+) count=(?P<count>\d+)")
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if line.startswith("records="):
            parts = line.split()
            result["pcap_records"] = int(parts[0].split("=", 1)[1])
            for part in parts[1:]:
                if part.startswith("duration_s="):
                    result["pcap_duration_s"] = part.split("=", 1)[1]
        elif re.match(r"IN addr=\d+ endpoint=1 count=\d+$", line.strip()):
            match_count = re.search(r"count=(\d+)", line)
            if match_count:
                result["pcap_ep1_in_polls"] = int(result["pcap_ep1_in_polls"]) + int(match_count.group(1))
        elif re.match(r"IN addr=\d+ endpoint=1 ", line.strip()):
            current_token = "in_ep1"
            match_total = re.search(r"total=(\d+)", line)
            if match_total:
                result["pcap_ep1_in_total"] = int(result["pcap_ep1_in_total"]) + int(match_total.group(1))
        elif re.match(r"OUT addr=\d+ endpoint=0 ", line.strip()):
            current_token = "out_ep0"
        elif line.startswith("  ") and not line.startswith("    "):
            current_token = None
        elif line.startswith("nonzero_data_payloads="):
            result["pcap_nonzero_data_payloads"] = int(line.split("=", 1)[1])

        match = payload_re.match(line)
        if not match or current_token is None:
            continue
        payload = match.group("payload")
        count = int(match.group("count"))
        if payload_is_nonzero(payload):
            if current_token == "in_ep1":
                result["pcap_ep1_in_nonzero_payloads"] = int(result["pcap_ep1_in_nonzero_payloads"]) + count
            elif current_token == "out_ep0":
                result["pcap_out_ep0_nonzero_payloads"] = int(result["pcap_out_ep0_nonzero_payloads"]) + count
    return result


def classify(values: dict[str, int | str]) -> tuple[str, str, str]:
    event_keydowns = int(values.get("event_monitor_keydowns", 0))
    value_nonzero = int(values.get("value_hid_nonzero_values", 0))
    raw_nonzero = int(values.get("raw_hid_nonzero_reports", 0))
    all_keyboard_nonzero = int(values.get("all_keyboard_nonzero_reports", 0))
    all_keyboard_non_dell_nonzero = int(values.get("all_keyboard_non_dell_nonzero_reports", 0))
    pcap_ep1_nonzero = int(values.get("pcap_ep1_in_nonzero_payloads", 0))
    pcap_ep1_total = int(values.get("pcap_ep1_in_total", 0))
    pcap_ep1_polls = int(values.get("pcap_ep1_in_polls", 0))
    host_hid_nonzero = raw_nonzero > 0 or value_nonzero > 0
    console_locked = str(values.get("mac_console_locked", "unknown")).lower() == "yes"
    session_locked = str(values.get("mac_session_screen_locked", "unknown")).lower() == "yes"

    if pcap_ep1_nonzero > 0 and host_hid_nonzero:
        return (
            "KEY_REPORT_BASELINE_PASS",
            "yes",
            "Cynthion and macOS Dell HID both observed nonzero key evidence.",
        )
    if pcap_ep1_nonzero > 0:
        return (
            "PCAP_KEY_REPORT_UNCORRELATED",
            "review",
            "Cynthion saw nonzero endpoint-1 input, but macOS Dell HID did not; inspect timing and payload shape.",
        )
    if raw_nonzero > 0 and value_nonzero > 0:
        return (
            "HOST_HID_KEY_INPUT_NO_PCAP_KEY_REPORT",
            "no",
            "macOS raw Dell HID and parsed Dell HID values saw nonzero key evidence, but Cynthion endpoint-1 remained idle.",
        )
    if raw_nonzero > 0:
        return (
            "RAW_HID_ONLY_KEY_INPUT",
            "no",
            "macOS raw Dell HID saw nonzero reports, but parsed Dell HID values and Cynthion endpoint-1 remained idle.",
        )
    if value_nonzero > 0:
        return (
            "VALUE_HID_ONLY_KEY_INPUT",
            "no",
            "macOS parsed Dell HID values saw nonzero key evidence, but raw Dell HID and Cynthion endpoint-1 remained idle.",
        )
    if all_keyboard_non_dell_nonzero > 0:
        return (
            "OTHER_KEYBOARD_INPUT_NO_DELL_OR_PCAP",
            "no",
            "macOS saw nonzero raw HID reports from a non-Dell keyboard path, while Dell HID and Cynthion endpoint-1 remained idle.",
        )
    if all_keyboard_nonzero > 0:
        return (
            "ALL_KEYBOARDS_HID_INPUT_NO_DELL_OR_PCAP",
            "no",
            "macOS saw nonzero raw HID keyboard reports in the all-keyboards monitor, while the Dell-specific HID monitors and Cynthion endpoint-1 remained idle.",
        )
    if event_keydowns > 0:
        return (
            "HOST_EVENT_ONLY_KEY_INPUT",
            "no",
            "macOS saw keydown events, but Dell HID values, raw Dell HID, and Cynthion endpoint-1 remained idle.",
        )
    if console_locked or session_locked:
        return (
            "LOCKED_MAC_NO_KEYPRESS_OBSERVED",
            "no",
            "The Mac was locked during the run, and no keypress evidence appeared in event, Dell HID value, raw HID, or pcap logs.",
        )
    if pcap_ep1_total > 0 or pcap_ep1_polls > 0:
        return (
            "NO_KEYPRESS_OBSERVED_IDLE_POLLING",
            "no",
            "Endpoint-1 polling was present, but no keypress data appeared in event, Dell HID value, raw HID, or pcap logs.",
        )
    return (
        "NO_KEYPRESS_OBSERVED_NO_ENDPOINT1_POLLING",
        "no",
        "No keypress evidence appeared, and endpoint-1 polling was absent from the pcap summary.",
    )


def emit(values: dict[str, int | str]) -> None:
    classification, ready, note = classify(values)
    output: dict[str, int | str] = {
        "classification": classification,
        "ready_for_phone_cynthion_baseline": ready,
        **values,
        "classification_note": note,
    }
    for key in sorted(output):
        print(f"{key}={output[key]}")


def run_self_test() -> int:
    cases: list[tuple[str, dict[str, int | str], str, str]] = [
        (
            "locked_no_keypress",
            {
                "mac_console_locked": "Yes",
                "mac_session_screen_locked": "Yes",
                "event_monitor_keydowns": 0,
                "value_hid_nonzero_values": 0,
                "raw_hid_nonzero_reports": 0,
                "pcap_ep1_in_nonzero_payloads": 0,
                "pcap_ep1_in_total": 1215,
            },
            "LOCKED_MAC_NO_KEYPRESS_OBSERVED",
            "no",
        ),
        (
            "key_report_pass_despite_locked_console",
            {
                "mac_console_locked": "Yes",
                "mac_session_screen_locked": "Yes",
                "event_monitor_keydowns": 0,
                "value_hid_nonzero_values": 1,
                "raw_hid_nonzero_reports": 1,
                "pcap_ep1_in_nonzero_payloads": 1,
                "pcap_ep1_in_total": 10,
            },
            "KEY_REPORT_BASELINE_PASS",
            "yes",
        ),
        (
            "other_keyboard_input",
            {
                "event_monitor_keydowns": 1,
                "value_hid_nonzero_values": 0,
                "raw_hid_nonzero_reports": 0,
                "all_keyboard_nonzero_reports": 2,
                "all_keyboard_non_dell_nonzero_reports": 2,
                "pcap_ep1_in_nonzero_payloads": 0,
                "pcap_ep1_in_total": 10,
            },
            "OTHER_KEYBOARD_INPUT_NO_DELL_OR_PCAP",
            "no",
        ),
        (
            "host_event_only",
            {
                "event_monitor_keydowns": 1,
                "value_hid_nonzero_values": 0,
                "raw_hid_nonzero_reports": 0,
                "pcap_ep1_in_nonzero_payloads": 0,
                "pcap_ep1_in_total": 10,
            },
            "HOST_EVENT_ONLY_KEY_INPUT",
            "no",
        ),
        (
            "idle_polling",
            {
                "event_monitor_keydowns": 0,
                "value_hid_nonzero_values": 0,
                "raw_hid_nonzero_reports": 0,
                "pcap_ep1_in_nonzero_payloads": 0,
                "pcap_ep1_in_total": 10,
            },
            "NO_KEYPRESS_OBSERVED_IDLE_POLLING",
            "no",
        ),
        (
            "idle_token_polling_without_data_payloads",
            {
                "event_monitor_keydowns": 0,
                "value_hid_nonzero_values": 0,
                "raw_hid_nonzero_reports": 0,
                "pcap_ep1_in_nonzero_payloads": 0,
                "pcap_ep1_in_total": 0,
                "pcap_ep1_in_polls": 30007,
            },
            "NO_KEYPRESS_OBSERVED_IDLE_POLLING",
            "no",
        ),
    ]

    failed = 0
    for name, values, expected_classification, expected_ready in cases:
        classification, ready, _note = classify(values)
        ok = classification == expected_classification and ready == expected_ready
        print(
            f"self_test_case={name} classification={classification} "
            f"ready={ready} expected_classification={expected_classification} "
            f"expected_ready={expected_ready} result={'pass' if ok else 'fail'}"
        )
        if not ok:
            failed += 1
    print(f"self_test={'pass' if failed == 0 else 'fail'}")
    return 0 if failed == 0 else 1


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run_dir", nargs="?", type=Path, help="Local correlation run directory")
    parser.add_argument("--self-test", action="store_true", help="Run built-in classifier regression checks")
    args = parser.parse_args(argv)

    if args.self_test:
        return run_self_test()
    if args.run_dir is None:
        parser.error("run_dir is required unless --self-test is used")

    run_dir = args.run_dir
    if not run_dir.is_dir():
        print(f"error=run_dir_missing:{run_dir}", file=sys.stderr)
        return 2

    summary = parse_key_values(run_dir / "run-summary.txt")
    values: dict[str, int | str] = {
        "run_dir": str(run_dir),
        "run_name": summary.get("run_name", run_dir.name),
        "monitor_rc": summary.get("monitor_rc", "missing"),
        "event_rc": summary.get("event_rc", "missing"),
        "value_rc": summary.get("value_rc", "missing"),
        "all_keyboards_rc": summary.get("all_keyboards_rc", "missing"),
        "led_rc": summary.get("led_rc", "missing"),
        "capture_rc": summary.get("capture_rc", "missing"),
        "mac_console_locked": summary.get("mac_console_locked", "unknown"),
        "mac_session_screen_locked": summary.get("mac_session_screen_locked", "unknown"),
        "mac_session_screen_locked_time_epoch": summary.get("mac_session_screen_locked_time_epoch", "unknown"),
        "mac_console_user": summary.get("mac_console_user", "unknown"),
        "mac_frontmost_app": summary.get("mac_frontmost_app", "unknown"),
        "mac_lock_signal_conflict": summary.get("mac_lock_signal_conflict", "unknown"),
    }
    values.update(parse_monitor_log(Path(summary.get("local_monitor_log", run_dir / "mac-hid-keyboard-report-monitor.log"))))
    values.update(parse_value_log(Path(summary.get("local_value_monitor_log", run_dir / "mac-hid-keyboard-value-monitor.log"))))
    values.update(parse_all_keyboards_log(Path(summary.get("local_all_keyboards_monitor_log", run_dir / "mac-hid-all-keyboard-report-monitor.log"))))
    values.update(parse_event_log(Path(summary.get("local_event_monitor_log", run_dir / "mac-key-event-monitor.log"))))
    values.update(parse_pcap_summary(Path(summary.get("local_summary_log", run_dir / "pcap-summary.txt"))))
    emit(values)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
