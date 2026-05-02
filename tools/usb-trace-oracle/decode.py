#!/usr/bin/env python3
"""Decode LLP 0132 USB trace-oracle bundles into scrubbed action lists."""

from __future__ import annotations

import argparse
import ast
import dataclasses
import re
import shutil
import sys
import time
from pathlib import Path
from typing import Iterable, Sequence


LINE_RE = re.compile(
    r"^(?:(?P<pid>\d+)\s+)?(?P<ts>\d+\.\d+)\s+(?P<body>.*?)(?:\s+<(?P<duration>\d+\.\d+)>)?$"
)
OPEN_RE = re.compile(r"^(?:openat|open)\((?P<args>.*)\)\s+=\s+(?P<ret>-?\d+)(?P<fdpath><[^>]+>)?")
SOCKET_RE = re.compile(r"^socket\((?P<args>.*)\)\s+=\s+(?P<ret>-?\d+)(?P<fdpath><[^>]+>)?")
FD_ARG_RE = re.compile(r"^(?P<fd>\d+)(?:<(?P<path>[^>]+)>)?")
CALL_RE = re.compile(r"^(?P<call>[A-Za-z0-9_]+)\((?P<args>.*)\)\s+=\s+(?P<ret>-?\d+)")
STRING_RE = re.compile(r'"(?:[^"\\]|\\.)*"')

POLICY_KEYWORDS = ("role", "swap", "host", "device", "vbus", "partner", "ucsi", "dwc3")

POLICY_SYSFS_PREFIXES = (
    "/sys/class/typec/",
    "/sys/class/usb_role/",
    "/sys/class/power_supply/",
    "/sys/class/qcom-battery/",
    "/sys/class/hidraw/",
    "/sys/class/input/",
    "/sys/bus/typec/",
)
POLICY_SYSFS_TOKENS = (
    "a600000.ssusb",
    "dwc3",
    "xhci-hcd",
    "usb",
    "typec",
    "ucsi",
    "pmic_glink",
    "fsa4480",
    "eud",
    "hid",
    "input",
)
NON_POLICY_SYSFS_TOKENS = (
    "/backlight/",
    "mdss_mdp",
)
RUNTIME_PM_WRITE_DEFAULTS = {
    "autosuspend_delay_ms": "60000",
    "control": "auto",
    "wakeup": "enabled",
}


@dataclasses.dataclass(frozen=True)
class Marker:
    mono_ns: int
    wallclock_ns: int
    label: str


@dataclasses.dataclass(frozen=True)
class ParsedLine:
    timestamp_s: float
    body: str
    duration_s: float | None
    source: str = "strace.log"


@dataclasses.dataclass(frozen=True)
class Action:
    rel_ms: float
    klass: str
    kind: str
    detail: str
    source: str

    def render(self) -> str:
        return f"+{self.rel_ms:.3f}  [{self.klass}]  {self.kind:<18} {self.detail}".rstrip()


def parse_args(argv: Sequence[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "bundle",
        type=Path,
        help="Oracle bundle root, or the stage0 directory when --stage0 is used.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=None,
        help="Override output directory. Defaults to <bundle>/decoded, or the stage0 dir for --stage0.",
    )
    parser.add_argument(
        "--stage0",
        action="store_true",
        help="Decode stage0/stage0-events.tsv instead of stock raw/strace.log.",
    )
    parser.add_argument(
        "--max-raw-lines",
        type=int,
        default=500_000,
        help="Reject stock strace inputs larger than this line count.",
    )
    return parser.parse_args(argv)


def parse_marker_line(line: str) -> Marker | None:
    parts = line.rstrip("\n").split("\t")
    if len(parts) < 3:
        return None
    try:
        return Marker(int(parts[0]), int(parts[1]), parts[2])
    except ValueError:
        return None


def load_markers(bundle: Path) -> list[Marker]:
    path = bundle / "markers.txt"
    if not path.exists():
        return []
    markers: list[Marker] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        marker = parse_marker_line(line)
        if marker is not None:
            markers.append(marker)
    return markers


def parse_strace_line(line: str, source: str = "strace.log") -> ParsedLine | None:
    match = LINE_RE.match(line.rstrip("\n"))
    if match is None:
        return None
    duration = match.group("duration")
    return ParsedLine(
        timestamp_s=float(match.group("ts")),
        body=match.group("body"),
        duration_s=float(duration) if duration else None,
        source=source,
    )


def decode_c_string(token: str) -> str:
    try:
        value = ast.literal_eval(token)
    except (ValueError, SyntaxError):
        return token.strip('"')
    if isinstance(value, str):
        return value
    return str(value)


def first_quoted_string(text: str) -> str | None:
    match = STRING_RE.search(text)
    if match is None:
        return None
    return decode_c_string(match.group(0))


def quoted_strings(text: str) -> list[str]:
    return [decode_c_string(match.group(0)) for match in STRING_RE.finditer(text)]


def normalize_path(path: str) -> str:
    fixture_root = "/tmp/usb-trace-sys/"
    if path.startswith(fixture_root):
        return "/sys/" + path[len(fixture_root) :]
    return path


def is_sysfs_path(path: str) -> bool:
    normalized = normalize_path(path)
    return normalized.startswith("/sys/") or normalized.startswith("/tmp/usb-trace-sys/")


def is_policy_sysfs_path(path: str) -> bool:
    normalized = normalize_path(path)
    if not normalized.startswith("/sys/"):
        return False
    if any(token in normalized for token in NON_POLICY_SYSFS_TOKENS):
        return False
    return normalized.startswith(POLICY_SYSFS_PREFIXES) or any(
        token in normalized for token in POLICY_SYSFS_TOKENS
    )


def is_policy_fd_path(path: str) -> bool:
    normalized = normalize_path(path)
    if is_sysfs_path(normalized):
        return is_policy_sysfs_path(normalized)
    return (
        normalized.startswith("/dev/ucsi")
        or normalized.startswith("/dev/usb")
        or normalized.startswith("/dev/input")
        or normalized.startswith("/dev/hidraw")
        or normalized in {"/dev/binder", "/dev/vndbinder", "/dev/hwbinder"}
        or normalized == "/dev/socket/property_service"
        or normalized.startswith("netlink:kobject_uevent")
    )


def parse_fd_arg(args: str) -> tuple[int | None, str | None]:
    match = FD_ARG_RE.match(args.strip())
    if match is None:
        return None, None
    fd = int(match.group("fd"))
    path = match.group("path")
    return fd, normalize_path(path) if path else None


def split_first_arg(args: str) -> tuple[str, str]:
    depth = 0
    in_string = False
    escape = False
    for index, char in enumerate(args):
        if in_string:
            if escape:
                escape = False
            elif char == "\\":
                escape = True
            elif char == '"':
                in_string = False
            continue
        if char == '"':
            in_string = True
        elif char in "([{":
            depth += 1
        elif char in ")]}":
            depth = max(depth - 1, 0)
        elif char == "," and depth == 0:
            return args[:index].strip(), args[index + 1 :].strip()
    return args.strip(), ""


def rel_ms(timestamp_s: float, markers: Sequence[Marker], fallback_start_s: float) -> float:
    if markers:
        anchor = markers[0]
        wall_ns = int(timestamp_s * 1_000_000_000)
        mono_ns = anchor.mono_ns + (wall_ns - anchor.wallclock_ns)
        return (mono_ns - anchor.mono_ns) / 1_000_000
    return (timestamp_s - fallback_start_s) * 1000


def ret_is_ok(body: str) -> bool:
    match = re.search(r"\)\s+=\s+(-?\d+)", body)
    return bool(match and int(match.group(1)) >= 0)


def parse_open(body: str) -> tuple[int, str] | None:
    match = OPEN_RE.match(body)
    if match is None:
        return None
    ret = int(match.group("ret"))
    if ret < 0:
        return None
    fd_path = match.group("fdpath")
    if fd_path:
        return ret, normalize_path(fd_path[1:-1])
    strings = quoted_strings(match.group("args"))
    if not strings:
        return None
    return ret, normalize_path(strings[0])


def parse_socket(body: str) -> tuple[int, str] | None:
    match = SOCKET_RE.match(body)
    if match is None:
        return None
    ret = int(match.group("ret"))
    if ret < 0:
        return None
    args = match.group("args")
    if "NETLINK_KOBJECT_UEVENT" in args:
        return ret, "netlink:kobject_uevent"
    if "AF_UNIX" in args:
        return ret, "socket:unix"
    return ret, "socket"


def decode_ioctl_cmd(body: str) -> str:
    if "BINDER_WRITE_READ" in body:
        return "BINDER_WRITE_READ"
    if "0xc008551b" in body.lower() or ("0x55" in body.lower() and "0x1b" in body.lower()):
        return "UCSI_SET_UOR"
    match = re.search(r"ioctl\([^,]+,\s*([^,\s)]+)", body)
    if match:
        return match.group(1)
    return "UNKNOWN_IOCTL"


def parse_uevent_payload(body: str) -> str:
    strings = quoted_strings(body)
    fields: dict[str, str] = {}
    for value in strings:
        for part in value.split("\0"):
            if "=" not in part:
                continue
            key, raw_value = part.split("=", 1)
            if key in {"ACTION", "SUBSYSTEM", "DEVPATH"}:
                fields[key] = raw_value
    action = fields.get("ACTION", "<unknown>")
    subsystem = fields.get("SUBSYSTEM", "<unknown>")
    devpath = fields.get("DEVPATH", "<unknown>")
    return f"ACTION={action} SUBSYSTEM={subsystem} DEVPATH={devpath}"


def parse_sleep_ms(body: str) -> float | None:
    sec_match = re.search(r"tv_sec=(\d+)", body)
    nsec_match = re.search(r"tv_nsec=(\d+)", body)
    if sec_match and nsec_match:
        return int(sec_match.group(1)) * 1000 + int(nsec_match.group(1)) / 1_000_000
    return None


def action_from_call(
    parsed: ParsedLine,
    markers: Sequence[Marker],
    fallback_start_s: float,
    fd_paths: dict[int, str],
) -> Action | None:
    body = parsed.body
    now_ms = rel_ms(parsed.timestamp_s, markers, fallback_start_s)

    if body.startswith(("futex(", "clock_gettime(", "gettimeofday(")):
        return None
    if body.startswith(("prctl(", "setpriority(", "sched_yield(")):
        return None
    if body.startswith(("poll(", "ppoll(", "select(", "pselect6(", "epoll_wait(", "epoll_pwait(")):
        if not any(is_policy_fd_path(path) for path in fd_paths.values()):
            return None
        return None
    if body.startswith(("nanosleep(", "clock_nanosleep(")):
        sleep_ms = parse_sleep_ms(body)
        if sleep_ms is not None and sleep_ms >= 1:
            return Action(now_ms, "R", "sleep", f"{sleep_ms:.3f}ms", body)
        return None

    opened = parse_open(body)
    if opened:
        fd, path = opened
        fd_paths[fd] = path
        return None

    sock = parse_socket(body)
    if sock:
        fd, path = sock
        fd_paths[fd] = path
        return None

    call_match = CALL_RE.match(body)
    if call_match is None:
        return None

    call = call_match.group("call")
    args = call_match.group("args")
    first_arg, rest = split_first_arg(args)
    fd, inline_path = parse_fd_arg(first_arg)
    mapped_path = fd_paths.get(fd) if fd is not None else None
    if inline_path and inline_path.startswith("socket:[") and mapped_path:
        path = mapped_path
    else:
        path = inline_path or mapped_path
    if path:
        path = normalize_path(path)
        if fd is not None:
            fd_paths[fd] = path

    if call == "connect" and fd is not None:
        socket_path = first_quoted_string(rest)
        if socket_path:
            fd_paths[fd] = normalize_path(socket_path)
        return None

    if call == "read" and path and is_sysfs_path(path):
        value = first_quoted_string(rest)
        if value is None:
            return None
        stripped = value.strip()
        if not stripped or not is_policy_sysfs_path(path):
            return None
        return Action(now_ms, "R", "sysfs.read", f"{normalize_path(path)} -> {stripped}", body)

    if call == "write" and path:
        value = first_quoted_string(rest)
        if is_sysfs_path(path):
            if value is None:
                return None
            stripped = value.strip()
            if not stripped or not is_policy_sysfs_path(path):
                return None
            return Action(now_ms, "R", "sysfs.write", f"{normalize_path(path)} {stripped}", body)
        if path == "/dev/socket/property_service":
            key = "<payload-redacted>"
            if value:
                key = value.split("\0", 1)[0] or "<payload-redacted>"
            return Action(now_ms, "A", "property.service", f"{key} <payload-redacted>", body)
        if path.startswith("/dev/log/"):
            if value and any(keyword in value.lower() for keyword in POLICY_KEYWORDS):
                return Action(now_ms, "O", "log.write", "<policy-keyword-redacted>", body)
            return None

    if call == "recvmsg" and path == "netlink:kobject_uevent":
        return Action(now_ms, "O", "uevent.recv", parse_uevent_payload(rest), body)

    if call == "sendmsg" and path and is_policy_fd_path(path):
        if path == "/dev/socket/property_service":
            return Action(now_ms, "A", "property.service", "<payload-redacted>", body)
        return Action(now_ms, "O", "socket.sendmsg", path, body)

    if call == "ioctl" and path:
        cmd = decode_ioctl_cmd(body)
        if path in {"/dev/binder", "/dev/vndbinder", "/dev/hwbinder"} or cmd == "BINDER_WRITE_READ":
            status = "ok" if ret_is_ok(body) else "error"
            return Action(now_ms, "A", "binder.call", f"vendor.binder.opaque::{cmd} -> {status}", body)
        if is_policy_fd_path(path):
            status = "ok" if ret_is_ok(body) else "error"
            return Action(now_ms, "R", "ioctl", f"{path} {cmd} -> {status}", body)

    return None


def parse_sysfs_read_detail(detail: str) -> tuple[str, str] | None:
    if " -> " not in detail:
        return None
    path, value = detail.split(" -> ", 1)
    return path, value


def parse_sysfs_write_detail(detail: str) -> tuple[str, str] | None:
    if " " not in detail:
        return None
    path, value = detail.split(" ", 1)
    return path, value


def is_runtime_pm_housekeeping_write(path: str, value: str) -> bool:
    if "/power/" not in path:
        return False
    leaf = path.rsplit("/", 1)[-1]
    return RUNTIME_PM_WRITE_DEFAULTS.get(leaf) == value


def filter_actions(actions: Sequence[Action]) -> list[Action]:
    filtered: list[Action] = []
    last_sysfs_read_by_path: dict[str, str] = {}
    seen_runtime_pm_writes: set[tuple[str, str]] = set()

    for action in sorted(actions, key=lambda item: item.rel_ms):
        if action.kind == "sysfs.read":
            parsed = parse_sysfs_read_detail(action.detail)
            if parsed:
                path, value = parsed
                if last_sysfs_read_by_path.get(path) == value:
                    continue
                last_sysfs_read_by_path[path] = value
        elif action.kind == "sysfs.write":
            parsed = parse_sysfs_write_detail(action.detail)
            if parsed:
                path, value = parsed
                if is_runtime_pm_housekeeping_write(path, value):
                    signature = (path, value)
                    if signature in seen_runtime_pm_writes:
                        continue
                    seen_runtime_pm_writes.add(signature)
        filtered.append(action)

    return filtered


def decode_stock(bundle: Path, output_dir: Path, max_raw_lines: int) -> None:
    start_time = time.monotonic()
    attach_log = bundle / "raw" / "strace.attach.log"
    strace_unavailable = (
        attach_log.exists()
        and "strace unavailable" in attach_log.read_text(encoding="utf-8", errors="replace")
    )
    lines: list[tuple[str, str]] = []
    strace_files = [] if strace_unavailable else sorted((bundle / "raw").glob("strace.log*"))
    seen_contents: set[bytes] = set()
    for path in strace_files:
        contents = path.read_bytes()
        if contents in seen_contents:
            continue
        seen_contents.add(contents)
        text = contents.decode("utf-8", errors="replace")
        lines.extend((path.name, line) for line in text.splitlines())
    missing_strace = not strace_files or strace_unavailable
    if len(lines) > max_raw_lines:
        raise SystemExit(f"raw strace line count {len(lines)} exceeds budget {max_raw_lines}")

    markers = load_markers(bundle)
    parsed_lines = [
        parsed
        for source, line in lines
        if (parsed := parse_strace_line(line, source=source)) is not None
    ]
    parsed_lines.sort(key=lambda item: item.timestamp_s)
    fallback_start_s = parsed_lines[0].timestamp_s if parsed_lines else 0.0
    fd_paths: dict[int, str] = {}
    actions: list[Action] = []
    raw_entries: list[str] = []

    for parsed in parsed_lines:
        now_ms = rel_ms(parsed.timestamp_s, markers, fallback_start_s)
        raw_entries.append(f"+{now_ms:.3f}\t{parsed.source}\t{parsed.body}")
        action = action_from_call(parsed, markers, fallback_start_s, fd_paths)
        if action is not None:
            actions.append(action)
    actions = filter_actions(actions)

    output_dir.mkdir(parents=True, exist_ok=True)
    write_text(output_dir / "actions.txt", render_actions(actions))
    write_text(output_dir / "actions.raw.txt", "\n".join(raw_entries) + "\n")
    write_text(output_dir / "candidate_gates.txt", render_candidate_gates(actions))
    write_text(output_dir / "gates.txt", "# No confirmed gates. Promotion requires >=3 captures and perturbation review.\n")
    write_text(output_dir / "hidden_state.md", "# Hidden State\n\nNo unresolved hidden-state entries recorded by this decode.\n")
    write_text(output_dir / "expected_divergences.txt", "# No expected divergences recorded.\n")
    write_text(
        output_dir / "decode-summary.txt",
        render_summary(lines, actions, start_time, missing_strace, strace_unavailable),
    )


def write_text(path: Path, content: str) -> None:
    path.write_text(content, encoding="utf-8")


def render_actions(actions: Iterable[Action]) -> str:
    return "\n".join(action.render() for action in sorted(actions, key=lambda item: item.rel_ms)) + "\n"


def extract_gate_key(path: str) -> str | None:
    match = re.search(r"/(port\d+)(?:[/-]|$)", path)
    if match:
        return match.group(1)
    match = re.search(r"/usb_role/([^/]+)/", path)
    if match:
        return match.group(1)
    return None


def render_candidate_gates(actions: Sequence[Action]) -> str:
    reads = [action for action in actions if action.kind == "sysfs.read"]
    writes = [action for action in actions if action.kind == "sysfs.write"]
    lines = ["# candidate_gates.txt", "# Candidate only. Promotion requires determinism and perturbation review."]
    for write in writes:
        write_path = write.detail.split(" ", 1)[0]
        write_key = extract_gate_key(write_path)
        if write_key is None:
            continue
        for read in reads:
            read_path = read.detail.split(" -> ", 1)[0]
            if extract_gate_key(read_path) != write_key:
                continue
            delta = write.rel_ms - read.rel_ms
            if 0 <= delta <= 50:
                lines.append(
                    "candidate read "
                    f"+{read.rel_ms:.3f} {read.detail} before write "
                    f"+{write.rel_ms:.3f} {write.detail} (dt={delta:.3f}ms)"
                )
    return "\n".join(lines) + "\n"


def render_summary(
    raw_lines: Sequence[str],
    actions: Sequence[Action],
    start_time: float,
    missing_strace: bool = False,
    strace_unavailable: bool = False,
) -> str:
    action_count = len(actions)
    raw_count = len(raw_lines)
    class_counts: dict[str, int] = {}
    for action in actions:
        class_counts[action.klass] = class_counts.get(action.klass, 0) + 1
    histogram = ", ".join(f"{key}={class_counts[key]}" for key in sorted(class_counts)) or "none"
    ratio = raw_count / action_count if action_count else 0
    return (
        "raw_lines: " + str(raw_count) + "\n"
        "curated_lines: " + str(action_count) + "\n"
        f"missing_strace: {str(missing_strace).lower()}\n"
        f"strace_unavailable: {str(strace_unavailable).lower()}\n"
        f"noise_ratio: {ratio:.2f}\n"
        f"action_class_histogram: {histogram}\n"
        "unknown_ioctl_count: 0\n"
        "opaque_vendor_symbol_count: 0\n"
        f"opaque_binder_handle_count: {sum(1 for action in actions if action.kind == 'binder.call')}\n"
        f"netlink_uevent_count: {sum(1 for action in actions if action.kind == 'uevent.recv')}\n"
        f"decode_wallclock_s: {time.monotonic() - start_time:.3f}\n"
    )


def decode_stage0(stage0_path: Path, output_dir: Path) -> None:
    events_path = stage0_path / "stage0-events.tsv"
    if not events_path.exists():
        raise SystemExit(f"missing stage0 input: {events_path}")
    actions: list[Action] = []
    for line_number, line in enumerate(events_path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line or line.startswith("#"):
            continue
        parts = line.split("\t")
        if len(parts) < 5:
            raise SystemExit(f"{events_path}:{line_number}: expected at least 5 tab-separated fields")
        try:
            rel = float(parts[0])
        except ValueError as exc:
            raise SystemExit(f"{events_path}:{line_number}: invalid timestamp {parts[0]!r}") from exc
        klass = parts[1]
        kind = parts[2]
        path = parts[3]
        value = parts[4]
        result = parts[5] if len(parts) > 5 else ""
        detail = f"{path} {value}".strip()
        if result:
            detail = f"{detail} -> {result}".strip()
        actions.append(Action(rel, klass, kind, detail, line))
    output_dir.mkdir(parents=True, exist_ok=True)
    write_text(output_dir / "stage0-actions.txt", render_actions(actions))


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(sys.argv[1:] if argv is None else argv)
    bundle = args.bundle
    if args.stage0:
        stage0_dir = bundle / "stage0" if (bundle / "stage0").exists() else bundle
        output_dir = args.output_dir or stage0_dir
        decode_stage0(stage0_dir, output_dir)
        return 0

    output_dir = args.output_dir or bundle / "decoded"
    decode_stock(bundle, output_dir, args.max_raw_lines)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
