#!/usr/bin/env python3
"""Reduce one native IMSS enable-edge run without retaining modem payloads."""

from __future__ import annotations

import io
import re
import stat
import sys
from typing import BinaryIO


MAX_INPUT_BYTES = 64 * 1024 * 1024
MAX_LINE_BYTES = 64 * 1024
ARMS = {"reserve", "send"}
INT32_MAX = (1 << 31) - 1
INT64_MIN = -(1 << 63)
INT64_MAX = (1 << 63) - 1
UINT32_MAX = (1 << 32) - 1
CONTRACT_CODES = frozenset({
    "action-cardinality", "action-order", "arm", "call-ascii",
    "call-cardinality", "call-duplicate", "call-number", "call-order",
    "call-target", "call-token", "call-values", "cellular-cardinality",
    "cellular-number", "cellular-values", "continuity-progress",
    "continuity-values", "disabled-order", "disabled-shape",
    "disabled-terminal-cardinality", "disabled-terminal-values",
    "final-cardinality", "final-row", "imsa-pre-cardinality",
    "imsa-pre-row", "imsa-pre-started", "imsa-pre-timeout", "input-cap",
    "invocation", "io-error", "line-ending", "line-shape", "pre-arm",
    "pre-cardinality", "ready-order", "ready-without-row",
    "recognized-prefix-malformed", "short-timeout", "terminal-order",
    "terminal-prefix", "unexpected-disabled", "unterminated-line",
    "value-error", "wrapper-after-terminal", "wrapper-buffered-result",
    "wrapper-control-shape", "wrapper-control-values", "wrapper-early",
    "wrapper-failed-wait", "wrapper-optional-stat", "wrapper-payload-done",
    "wrapper-pre-ticks", "wrapper-snapshot-shape",
    "wrapper-snapshot-values", "wrapper-stage0-exit-shape",
    "wrapper-stage0-exit-values", "wrapper-status", "wrapper-tick-order",
    "wrapper-tick-shape", "wrapper-tick-start", "wrapper-tick-truncated",
    "wrapper-truncated",
})

ACTION_PRE_RE = re.compile(
    rb"imss_registration_enable arm=(reserve|send) phase=pre "
    rb"message=0x0090 status=0 qmi_error=0 present=1 enabled=([01]) "
    rb"bytes=([1-9][0-9]{0,3})"
)
ACTION_POST_RE = re.compile(
    rb"imss_registration_enable arm=(reserve|send) phase=post "
    rb"message=0x0090 status=0 qmi_error=0 present=1 enabled=([01]) "
    rb"bytes=([1-9][0-9]{0,3})"
)
ACTION_SET_SEND_RE = re.compile(
    rb"imss_registration_enable arm=send phase=set message=0x008f "
    rb"requested=1 status=0 qmi_error=0 bytes=14 set_requests=1 "
    rb"transactions_reserved=0"
)
ACTION_SET_RESERVE = (
    b"imss_registration_enable arm=reserve phase=set message=0x008f "
    b"requested=1 result=reserved set_requests=0 transactions_reserved=1"
)
ACTION_WAIT_RE = re.compile(
    rb"imss_registration_enable arm=(reserve|send) phase=wait "
    rb"result=complete interval_ms=250"
)
ACTION_DONE_RE = re.compile(
    rb"imss_registration_enable arm=(reserve|send) result=complete "
    rb"pre_enabled=1 post_enabled=1 set_requests=([01]) "
    rb"transactions_reserved=([01]) value_delta=0"
)
ACTION_DISABLED_RE = re.compile(
    rb"imss_registration_enable arm=(reserve|send) "
    rb"result=refused-baseline-disabled pre_enabled=0 set_requests=0"
)
IMSA_PRE_RE = re.compile(
    rb"imsa_pre_sockets attempt=([0-9]{1,3}) status=(-?[0-9]{1,3}) "
    rb"qmi_error=([0-9]{1,5}) registration=([0-9]{1,10}) "
    rb"technology=([0-9]{1,10}) registration_present=([01])"
)
IMSA_REG_RE = re.compile(
    rb"imsa_registration attempt=([0-9]{1,2}) status=(-?[0-9]{1,3}) "
    rb"qmi_error=([0-9]{1,5}) registration=([0-9]{1,10}) "
    rb"technology=([0-9]{1,10})"
)
IMSA_VOICE_RE = re.compile(
    rb"imsa_voice attempt=([0-9]{1,2}) status=(-?[0-9]{1,3}) "
    rb"qmi_error=([0-9]{1,5}) service=([0-9]{1,10}) "
    rb"technology=([0-9]{1,10})"
)
IMSA_PRE_TIMEOUT = b"imsa_pre_sockets result=timeout registration_required=1-or-2"
IMSA_READY = b"imsa_ready registration=registered service=available technology=wwan"
IMSA_READY_TIMEOUT = (
    b"imsa_ready result=timeout registration_required=2 "
    b"service_required=2 technology_required=1"
)
IMS_WDS_CONTINUITY_RE = re.compile(
    rb"ims_wds result=connection-continuity-invalid "
    rb"phase=(settings-immediate|settings-post-dfs|pre-socket|final) "
    rb"attempt=(-1|[0-9]|1[0-5]) "
    rb"boundary=(response-observer|after-pre-loop|before-registration|after-voice) "
    rb"status=(none|connected|unknown|disconnected|suspended|authenticating|reserved|mixed) "
    rb"reconfiguration=([01]) wrong_family=([01]) recovered=([01]) "
    rb"current_connected=([01]) malformed=([01]) drain=([01]) "
    rb"cause_shape=(none|basic|verbose|both) "
    rb"basic_end=(absent|client-end|network-end|regular-deactivation|filter-tft|other) "
    rb"verbose_type=(absent|mip|internal|cm|3gpp|ppp|ehrpd|ipv6|other) "
    rb"verbose_end=(absent|pdn-inactivity-timer|mpit-expired|network-initiated|app-preempted|regular-deactivation|data-policy|radio-mobility|resource-interface|filter-tft|auth-profile|protocol|protocol-timeout|client-end|explicit-deactivation|other) "
    rb"bearer_age_5s_bucket=(absent|[0-9]|1[0-9]|2[0-3]|24plus)"
)
BUFFERED_RESULT_RE = re.compile(
    rb"EXPOSE payload event=payload_qmi_cellular_buffered_result status=([01]) "
    rb"signal=0 timed_out=0 group_quiescent=yes replay=exact "
    rb"retired_at_start=yes"
)
FAILED_WAIT = (
    b"EXPOSE payload event=payload_command_failed line=79 optional=1 "
    b"text=wait-qmi-cellular-buffered ims_diagnostic "
    b"/tmp/expose-control/qmi-cellular.txt"
)
POST_QMI_WLAN0_MISSING = (
    b"EXPOSE payload event=payload_stat_optional_missing "
    b"label=wlan0_absent_after_qmi path=/sys/class/net/wlan0"
)
POST_QMI_WLAN0_STAT_RE = re.compile(
    rb"EXPOSE payload event=payload_stat "
    rb"label=wlan0_absent_after_qmi mode=(0|[1-7][0-7]{0,5}) "
    rb"dir=([01]) reg=([01]) blk=([01]) "
    rb"size=(0|-?[1-9][0-9]{0,18}) "
    rb"path=/sys/class/net/wlan0"
)
PAYLOAD_DONE_RE = re.compile(
    rb"EXPOSE payload event=payload_done script=/expose-rc lines=81 "
    rb"failures=([01])"
)
_CANONICAL_INT_RE = rb"(?:0|-?[1-9][0-9]{0,9})"
STAGE0_PAYLOAD_EXIT_RE = re.compile(
    rb"EXPOSE stage0 event=stage0_payload_exit pid=(" + _CANONICAL_INT_RE +
    rb") timed_out=(" + _CANONICAL_INT_RE + rb") status=(" +
    _CANONICAL_INT_RE + rb") elapsed=(" + _CANONICAL_INT_RE + rb")"
)
STAGE0_PAYLOAD_SNAPSHOT_RE = re.compile(
    rb"EXPOSE stage0 event=stage0_control_payload_snapshot by_name=(" +
    _CANONICAL_INT_RE + rb") metadata_entries=(" + _CANONICAL_INT_RE +
    rb") tmp_entries=(" + _CANONICAL_INT_RE + rb")"
)
STAGE0_CONTROL_DONE_RE = re.compile(
    rb"EXPOSE stage0 event=stage0_control_done seconds=(" +
    _CANONICAL_INT_RE + rb") metadata=(" + _CANONICAL_INT_RE + rb")"
)
STAGE0_TICK_RE = re.compile(
    rb"EXPOSE stage0 tick=(" + _CANONICAL_INT_RE +
    rb") command=status\|reboot\|panic"
)
WRAPPER_TAIL_PREFIXES = (
    b"EXPOSE payload event=payload_qmi_cellular_buffered_result ",
    b"EXPOSE payload event=payload_command_failed line=79 ",
    b"EXPOSE payload event=payload_stat_optional_missing "
        b"label=wlan0_absent_after_qmi ",
    b"EXPOSE payload event=payload_stat label=wlan0_absent_after_qmi ",
    b"EXPOSE payload event=payload_done script=/expose-rc ",
    b"EXPOSE stage0 event=stage0_payload_exit ",
    b"EXPOSE stage0 event=stage0_control_payload_snapshot ",
    b"EXPOSE stage0 event=stage0_control_done ",
    b"EXPOSE stage0 tick=",
)
CALL_PREFIX = b"qmi_call_done "
CALL_KEYS = (
    "imss_primary", "imss_secondary", "imss_rebind", "imsa_init",
    "dfs_watch", "dsd_secondary_rebind", "admin_wds",
    "dsd_primary_rebind", "dsd_ims", "ims_control", "ims_qos",
    "ims_wds", "ims_link_observer", "wds_policy", "dfs_policy",
    "imss_registration_enable_status", "imsa_pre_sockets",
    "dfs_socket_prepare", "dfs_sockets", "prerequisites_ok",
    "imsa_status", "dial_authorization", "outgoing_call",
    "incoming_call", "android_stack", "target",
)
CELLULAR_PREFIX = b"qmi_cellular_done "
CELLULAR_KEYS = (
    "pdc_primary", "pdc_secondary", "pdc_qms", "time_sync",
    "voice_global", "voice_primary", "voice_secondary", "nas_primary",
    "nas_secondary", "wds_primary", "wds_secondary", "dsd_primary",
    "dsd_secondary", "uim_primary", "uim", "provisioning", "dpm",
    "wda", "ipa", "ipa_filter", "syshealth", "dms",
    "nas_serving_observation", "nas_legacy_registration_one", "wds",
    "ui_config", "ui_proof",
)


class ContractError(Exception):
    def __init__(self, code: str):
        if code not in CONTRACT_CODES:
            raise ValueError("unlisted contract code")
        self.code = code
        super().__init__(code)


def _read_lines(source: BinaryIO) -> list[bytes]:
    data = source.read(MAX_INPUT_BYTES + 1)
    if len(data) > MAX_INPUT_BYTES:
        raise ContractError("input-cap")
    if not data:
        return []
    first_lf = data.find(b"\n")
    if first_lf < 0:
        raise ContractError("unterminated-line")
    ending = b"\r\n" if first_lf > 0 and data[first_lf - 1] == 0x0d else b"\n"
    lines = data.split(ending)
    terminated = lines[-1] == b""
    bodies = lines[:-1] if terminated else lines
    result: list[bytes] = []
    for body in bodies:
        if len(body) + len(ending) > MAX_LINE_BYTES:
            raise ContractError("line-shape")
        if b"\r" in body or b"\n" in body:
            raise ContractError("line-ending")
        result.append(body)
    if not terminated:
        raise ContractError("unterminated-line")
    return result


def _parse_fields(body: bytes, prefix: bytes,
        keys: tuple[str, ...]) -> dict[str, str]:
    if not body.startswith(prefix):
        raise ContractError("terminal-prefix")
    fields: dict[str, str] = {}
    for token in body[len(prefix):].split(b" "):
        if token.count(b"=") != 1:
            raise ContractError("call-token")
        key_raw, value_raw = token.split(b"=", 1)
        try:
            key = key_raw.decode("ascii")
            value = value_raw.decode("ascii")
        except UnicodeDecodeError as error:
            raise ContractError("call-ascii") from error
        if key in fields:
            raise ContractError("call-duplicate")
        fields[key] = value
    if tuple(fields) != keys:
        raise ContractError("terminal-order")
    return fields


def _parse_call(body: bytes) -> dict[str, str]:
    fields = _parse_fields(body, CALL_PREFIX, CALL_KEYS)
    if fields["android_stack"] != "false" or fields["target"] != "diagnostic-none":
        raise ContractError("call-target")
    numeric = CALL_KEYS[:-2]
    if any(not fields[key].isdigit() for key in numeric):
        raise ContractError("call-number")
    return fields


def _parse_cellular(body: bytes) -> dict[str, str]:
    fields = _parse_fields(body, CELLULAR_PREFIX, CELLULAR_KEYS)
    if any(not fields[key].isdigit() for key in CELLULAR_KEYS):
        raise ContractError("cellular-number")
    return fields


def _cellular_values_are_admitted(fields: dict[str, str]) -> bool:
    """Close bootstrap status while preserving the typed NAS observation."""
    # A parsed serving-system response sets the legacy-registration indicator
    # to either zero or one; it is an observation value, not a failure status.
    # @ref LLP 0157#imss-registration-enable-edge — keep the paired action
    # gate strict without rejecting a healthy NAS registration observation.
    if fields["nas_legacy_registration_one"] not in {"0", "1"}:
        return False
    return all(value == "0" for key, value in fields.items()
        if key != "nas_legacy_registration_one")


def _continuity_cause_is_reachable(groups: tuple[bytes, ...]) -> bool:
    """Validate the lossy public cause vocabulary without naming a cause."""
    cause_shape, basic_end, verbose_type, verbose_end, bearer_age = (
        value.decode("ascii") for value in groups[10:15])
    verbose_end_by_type = {
        "absent": {"absent"},
        "internal": {
            "pdn-inactivity-timer", "mpit-expired", "network-initiated",
            "app-preempted", "data-policy", "radio-mobility",
            "resource-interface", "other",
        },
        "3gpp": {
            "regular-deactivation", "filter-tft", "auth-profile",
            "protocol", "other",
        },
        "mip": {"other"},
        "cm": {
            "pdn-inactivity-timer", "protocol-timeout", "client-end",
            "regular-deactivation", "explicit-deactivation",
            "radio-mobility", "other",
        },
        "ppp": {"other"},
        "ehrpd": {"other"},
        "ipv6": {"other"},
        "other": {"other"},
    }
    if verbose_end not in verbose_end_by_type.get(verbose_type, set()):
        return False
    presence = (basic_end != "absent", verbose_type != "absent")
    if {
            "none": (False, False), "basic": (True, False),
            "verbose": (False, True), "both": (True, True),
            }.get(cause_shape) != presence:
        return False
    return bearer_age != "absent"


def _target_disconnect_position(groups: tuple[bytes, ...]) -> tuple[int, str] | None:
    """Return the final-query position for the inherited strict target tuple."""
    phase = groups[0].decode("ascii")
    attempt = int(groups[1])
    boundary = groups[2].decode("ascii")
    status = groups[3].decode("ascii")
    flags = tuple(int(value) for value in groups[4:10])
    # This is the v19 target predicate retained through v36. Cause and age are
    # descriptive only after their closed vocabulary is proven reachable.
    # @ref LLP 0157#imss-registration-enable-edge — a fresh reserve may release
    # the real action only after this known persistent IMS-bearer endpoint.
    if (phase != "final" or status != "disconnected" or
            not 0 <= attempt <= 15 or
            flags != (0, 0, 0, 0, 0, 0) or
            boundary not in {"before-registration", "after-voice"} or
            not _continuity_cause_is_reachable(groups)):
        return None
    return attempt, boundary


def _post_qmi_wlan0_stat_valid(body: bytes) -> bool:
    """Validate either successful stat-optional branch and retain neither."""
    if body == POST_QMI_WLAN0_MISSING:
        return True
    match = POST_QMI_WLAN0_STAT_RE.fullmatch(body)
    if match is None:
        return False
    mode = int(match.group(1), 8)
    is_dir, is_reg, is_block = (
        int(value) for value in match.groups()[1:4])
    size = int(match.group(5))
    file_type = mode & 0o170000
    return (
        mode <= 0o177777 and INT64_MIN <= size <= INT64_MAX and
        is_dir == int(file_type == stat.S_IFDIR) and
        is_reg == int(file_type == stat.S_IFREG) and
        is_block == int(file_type == stat.S_IFBLK)
    )


def _validate_wrapper_tail(lines: list[bytes], call_ordinal: int,
        expected_status: int) -> None:
    """Require the exact buffered-child and PID1 completion suffix to EOF."""
    if expected_status not in {0, 1}:
        raise ContractError("wrapper-status")
    pre_call_ticks: list[int] = []
    for body in lines[:call_ordinal + 1]:
        tick_match = STAGE0_TICK_RE.fullmatch(body)
        if tick_match is not None:
            pre_call_ticks.append(int(tick_match.group(1)))
            continue
        if any(body.startswith(prefix) for prefix in WRAPPER_TAIL_PREFIXES):
            raise ContractError("wrapper-early")
    # The compiled PID1 lane attempts one nonblocking prompt in each outer
    # slot before its same-slot payload dispatch. Dispatch is fixed to slot
    # 0, 1, or 2, so independently visible prompts form only an increasing
    # subsequence of those slots and must precede the first post-call prompt.
    # @ref LLP 0157#imss-registration-enable-edge — close PID1 chronology
    if (any(tick not in {0, 1, 2} for tick in pre_call_ticks) or
            pre_call_ticks != sorted(set(pre_call_ticks))):
        raise ContractError("wrapper-pre-ticks")

    tail = lines[call_ordinal + 1:]
    index = 0

    def take() -> bytes:
        nonlocal index
        if index >= len(tail):
            raise ContractError("wrapper-truncated")
        body = tail[index]
        index += 1
        return body

    match = BUFFERED_RESULT_RE.fullmatch(take())
    if match is None or int(match.group(1)) != expected_status:
        raise ContractError("wrapper-buffered-result")
    if expected_status == 1 and take() != FAILED_WAIT:
        raise ContractError("wrapper-failed-wait")
    if not _post_qmi_wlan0_stat_valid(take()):
        raise ContractError("wrapper-optional-stat")
    match = PAYLOAD_DONE_RE.fullmatch(take())
    if match is None or int(match.group(1)) != expected_status:
        raise ContractError("wrapper-payload-done")

    match = STAGE0_PAYLOAD_EXIT_RE.fullmatch(take())
    if match is None:
        raise ContractError("wrapper-stage0-exit-shape")
    pid, timed_out, status_value, elapsed = (
        int(value) for value in match.groups())
    if (not 1 <= pid <= INT32_MAX or timed_out != 0 or
            status_value != expected_status or not 0 <= elapsed <= 420):
        raise ContractError("wrapper-stage0-exit-values")

    match = STAGE0_PAYLOAD_SNAPSHOT_RE.fullmatch(take())
    if match is None:
        raise ContractError("wrapper-snapshot-shape")
    by_name, metadata_entries, tmp_entries = (
        int(value) for value in match.groups())
    if any(value < -1 or value > INT32_MAX
            for value in (by_name, metadata_entries, tmp_entries)):
        raise ContractError("wrapper-snapshot-values")

    match = STAGE0_CONTROL_DONE_RE.fullmatch(take())
    if match is None:
        raise ContractError("wrapper-control-shape")
    seconds, metadata = (int(value) for value in match.groups())
    if (seconds != 420 or metadata not in {0, 1} or
            (metadata == 0 and metadata_entries != -1) or
            (metadata == 1 and not -1 <= metadata_entries <= INT32_MAX)):
        raise ContractError("wrapper-control-values")

    next_tick: int | None = None
    while index < len(tail):
        match = STAGE0_TICK_RE.fullmatch(take())
        if match is None:
            raise ContractError("wrapper-tick-shape")
        tick = int(match.group(1))
        if next_tick is None:
            if tick not in {1, 2, 3}:
                raise ContractError("wrapper-tick-start")
            if pre_call_ticks and pre_call_ticks[-1] >= tick:
                raise ContractError("wrapper-pre-ticks")
        elif tick != next_tick:
            raise ContractError("wrapper-tick-order")
        if tick == 10:
            if index != len(tail):
                raise ContractError("wrapper-after-terminal")
            return
        next_tick = tick + 1
    raise ContractError("wrapper-tick-truncated")


def reduce_stream(source: BinaryIO, expected_arm: str) -> str:
    if expected_arm not in ARMS:
        raise ContractError("arm")
    lines = _read_lines(source)
    relevant: list[tuple[int, str, object]] = []
    malformed_prefixes = (
        b"imss_registration_enable ", b"imsa_pre_sockets ",
        b"imsa_registration ", b"imsa_voice ", b"imsa_ready ",
        b"ims_wds result=connection-continuity-invalid ",
        b"qmi_call_done ", b"qmi_cellular_done ",
    )

    for ordinal, body in enumerate(lines):
        match = ACTION_PRE_RE.fullmatch(body)
        if match:
            relevant.append((ordinal, "pre", match.groups()))
            continue
        match = ACTION_POST_RE.fullmatch(body)
        if match:
            relevant.append((ordinal, "post", match.groups()))
            continue
        if body == ACTION_SET_RESERVE:
            relevant.append((ordinal, "set-reserve", None))
            continue
        if ACTION_SET_SEND_RE.fullmatch(body):
            relevant.append((ordinal, "set-send", None))
            continue
        match = ACTION_WAIT_RE.fullmatch(body)
        if match:
            relevant.append((ordinal, "wait", match.groups()))
            continue
        match = ACTION_DONE_RE.fullmatch(body)
        if match:
            relevant.append((ordinal, "action-done", match.groups()))
            continue
        match = ACTION_DISABLED_RE.fullmatch(body)
        if match:
            relevant.append((ordinal, "action-disabled", match.groups()))
            continue
        match = IMSA_PRE_RE.fullmatch(body)
        if match:
            relevant.append((ordinal, "imsa-pre", match.groups()))
            continue
        if body == IMSA_PRE_TIMEOUT:
            relevant.append((ordinal, "imsa-pre-timeout", None))
            continue
        match = IMSA_REG_RE.fullmatch(body)
        if match:
            relevant.append((ordinal, "imsa-reg", match.groups()))
            continue
        match = IMSA_VOICE_RE.fullmatch(body)
        if match:
            relevant.append((ordinal, "imsa-voice", match.groups()))
            continue
        if body == IMSA_READY:
            relevant.append((ordinal, "ready", None))
            continue
        if body == IMSA_READY_TIMEOUT:
            relevant.append((ordinal, "ready-timeout", None))
            continue
        match = IMS_WDS_CONTINUITY_RE.fullmatch(body)
        if match:
            relevant.append((ordinal, "continuity", match.groups()))
            continue
        if body.startswith(CALL_PREFIX):
            relevant.append((ordinal, "call", _parse_call(body)))
            continue
        if body.startswith(CELLULAR_PREFIX):
            relevant.append((ordinal, "cellular", _parse_cellular(body)))
            continue
        if any(body.startswith(prefix) for prefix in WRAPPER_TAIL_PREFIXES):
            continue
        if any(body.startswith(prefix) for prefix in malformed_prefixes):
            raise ContractError("recognized-prefix-malformed")

    by_kind: dict[str, list[tuple[int, object]]] = {}
    for ordinal, kind, value in relevant:
        by_kind.setdefault(kind, []).append((ordinal, value))

    pre = by_kind.get("pre", [])
    if len(pre) != 1:
        raise ContractError("pre-cardinality")
    pre_ordinal, pre_groups = pre[0]
    pre_arm = pre_groups[0].decode("ascii")
    pre_enabled = int(pre_groups[1])
    pre_bytes = int(pre_groups[2])
    if pre_arm != expected_arm or not 18 <= pre_bytes <= 512:
        raise ContractError("pre-arm")

    disabled = by_kind.get("action-disabled", [])
    if pre_enabled == 0:
        if len(disabled) != 1 or any(by_kind.get(kind) for kind in (
                "post", "set-reserve", "set-send", "action-done",
                "wait", "imsa-pre", "imsa-reg", "imsa-voice", "ready",
                "ready-timeout", "continuity")):
            raise ContractError("disabled-shape")
        disabled_ordinal, groups = disabled[0]
        if groups[0].decode("ascii") != expected_arm or disabled_ordinal <= pre_ordinal:
            raise ContractError("disabled-order")
        cellular_rows = by_kind.get("cellular", [])
        calls = by_kind.get("call", [])
        if len(cellular_rows) != 1 or len(calls) != 1:
            raise ContractError("disabled-terminal-cardinality")
        cellular_ordinal, cellular = cellular_rows[0]
        call_ordinal, call = calls[0]
        if (not disabled_ordinal < cellular_ordinal < call_ordinal or
                not _cellular_values_are_admitted(cellular) or
                any(call[key] != "0" for key in CALL_KEYS[:14]) or
                call["dfs_policy"] != "1" or
                call["imss_registration_enable_status"] != "2" or
                call["imsa_pre_sockets"] != "1" or
                call["dfs_socket_prepare"] != "1" or
                call["dfs_sockets"] != "1" or
                call["prerequisites_ok"] != "0" or
                call["imsa_status"] != "2" or
                call["dial_authorization"] != "1" or
                call["outgoing_call"] != "1" or
                call["incoming_call"] != "1"):
            raise ContractError("disabled-terminal-values")
        _validate_wrapper_tail(lines, call_ordinal, 1)
        outcome = "baseline-disabled"
        return "\n".join((
            "schema=nclear-imss-enable-edge-v3",
            f"arm={expected_arm}",
            "baseline_enabled=0",
            "set_requests=0",
            "transactions_reserved=0",
            "value_delta=0",
            "imsa_pre_attempts=0",
            "imsa_registration_max=0",
            "imsa_state1_seen=0",
            "imsa_state2_seen=0",
            "imsa_voice_ready_wwan=0",
            f"outcome={outcome}",
        )) + "\n"

    if disabled:
        raise ContractError("unexpected-disabled")
    post = by_kind.get("post", [])
    wait = by_kind.get("wait", [])
    done = by_kind.get("action-done", [])
    selected_set = by_kind.get(
        "set-send" if expected_arm == "send" else "set-reserve", [])
    wrong_set = by_kind.get(
        "set-reserve" if expected_arm == "send" else "set-send", [])
    if (len(post) != 1 or len(wait) != 1 or len(done) != 1 or
            len(selected_set) != 1 or wrong_set):
        raise ContractError("action-cardinality")
    post_ordinal, post_groups = post[0]
    set_ordinal = selected_set[0][0]
    wait_ordinal, wait_groups = wait[0]
    done_ordinal, done_groups = done[0]
    set_requests = 1 if expected_arm == "send" else 0
    if (post_groups[0].decode("ascii") != expected_arm or
            int(post_groups[1]) != 1 or
            not 18 <= int(post_groups[2]) <= 512 or
            done_groups[0].decode("ascii") != expected_arm or
            int(done_groups[1]) != set_requests or
            int(done_groups[2]) != 1 - set_requests or
            wait_groups[0].decode("ascii") != expected_arm or
            not pre_ordinal < set_ordinal < wait_ordinal < post_ordinal <
                done_ordinal):
        raise ContractError("action-order")

    pre_rows = by_kind.get("imsa-pre", [])
    pre_registrations: list[int] = []
    for expected_attempt, (ordinal, groups) in enumerate(pre_rows):
        attempt, status, error, registration, technology, present = map(int,
            groups)
        if (attempt != expected_attempt or status != 0 or error != 0 or
                present != 1 or registration not in {0, 1, 2} or
                technology not in {0, 1, 2, 3, UINT32_MAX} or
                ordinal <= done_ordinal):
            raise ContractError("imsa-pre-row")
        pre_registrations.append(registration)
    if not pre_rows or len(pre_rows) > 60:
        raise ContractError("imsa-pre-cardinality")
    pre_timeout = by_kind.get("imsa-pre-timeout", [])
    started = any(value in {1, 2} for value in pre_registrations)
    if started:
        if (pre_timeout or pre_registrations[-1] not in {1, 2} or
                any(value != 0 for value in pre_registrations[:-1])):
            raise ContractError("imsa-pre-started")
        pre_terminal_ordinal = pre_rows[-1][0]
    elif len(pre_rows) != 60 or len(pre_timeout) != 1 or \
            pre_timeout[0][0] <= pre_rows[-1][0] or \
            any(value != 0 for value in pre_registrations):
        raise ContractError("imsa-pre-timeout")
    else:
        pre_terminal_ordinal = pre_timeout[0][0]

    reg_rows = by_kind.get("imsa-reg", [])
    voice_rows = by_kind.get("imsa-voice", [])
    ready = by_kind.get("ready", [])
    ready_timeout = by_kind.get("ready-timeout", [])
    continuity = by_kind.get("continuity", [])
    if (len(reg_rows) != len(voice_rows) or len(reg_rows) > 16 or
            (len(ready), len(ready_timeout), len(continuity)) not in {
                (1, 0, 0), (0, 1, 0), (0, 0, 1),
            } or
            not continuity and len(reg_rows) < 1):
        raise ContractError("final-cardinality")
    voice_ready = 0
    registrations = list(pre_registrations)
    last_pair_ready = False
    previous_ordinal = pre_terminal_ordinal
    for expected_attempt, ((reg_ord, reg_groups),
            (voice_ord, voice_groups)) in enumerate(zip(reg_rows, voice_rows)):
        ra, rs, re, registration, rt = map(int, reg_groups)
        va, vs, ve, service, vt = map(int, voice_groups)
        if (ra != expected_attempt or va != expected_attempt or
                rs != 0 or re != 0 or vs != 0 or ve != 0 or
                registration not in {0, 1, 2, UINT32_MAX} or
                rt not in {0, 1, 2, 3, UINT32_MAX} or
                service not in {0, 1, 2, UINT32_MAX} or
                vt not in {0, 1, 2, 3, UINT32_MAX} or
                not previous_ordinal < reg_ord < voice_ord):
            raise ContractError("final-row")
        previous_ordinal = voice_ord
        registrations.append(registration)
        last_pair_ready = (registration == 2 and service == 2 and
            rt == 1 and vt == 1)
        if last_pair_ready:
            voice_ready += 1

    if ready and (voice_ready != 1 or not last_pair_ready):
        raise ContractError("ready-without-row")
    if ready_timeout and (len(reg_rows) != 16 or voice_ready != 0):
        raise ContractError("short-timeout")
    if continuity:
        continuity_ordinal, continuity_groups = continuity[0]
        position = _target_disconnect_position(continuity_groups)
        if position is None:
            raise ContractError("continuity-values")
        attempt, boundary = position
        expected_pairs = attempt + int(boundary == "after-voice")
        if len(reg_rows) != expected_pairs or voice_ready != 0:
            raise ContractError("continuity-progress")
        terminal_ordinal = continuity_ordinal
    else:
        terminal_ordinal = (ready or ready_timeout)[0][0]
    if terminal_ordinal <= previous_ordinal:
        raise ContractError("ready-order")

    cellular_rows = by_kind.get("cellular", [])
    if len(cellular_rows) != 1:
        raise ContractError("cellular-cardinality")
    cellular_ordinal, cellular = cellular_rows[0]
    if cellular_ordinal <= terminal_ordinal or \
            not _cellular_values_are_admitted(cellular):
        raise ContractError("cellular-values")
    calls = by_kind.get("call", [])
    if len(calls) != 1:
        raise ContractError("call-cardinality")
    call_ordinal, call = calls[0]
    if call_ordinal <= cellular_ordinal:
        raise ContractError("call-order")
    expected_pre_status = 0 if started else 1
    expected_dfs = 0 if started else 1
    expected_ready_status = 2 if continuity else (0 if ready else 1)
    required_zero = CALL_KEYS[:15]
    # This targetless diagnostic deliberately leaves the later dial gate
    # closed even when the independent IMSA observer succeeds. Observation
    # success must never be confused with call authority.
    if any(call[key] != "0" for key in required_zero) or \
            call["imss_registration_enable_status"] != "0" or \
            call["imsa_pre_sockets"] != str(expected_pre_status) or \
            call["dfs_socket_prepare"] != str(expected_dfs) or \
            call["dfs_sockets"] != str(expected_dfs) or \
            call["prerequisites_ok"] != "0" or \
            call["imsa_status"] != str(expected_ready_status) or \
            call["dial_authorization"] != "1" or \
            call["outgoing_call"] != "1" or call["incoming_call"] != "1":
        raise ContractError("call-values")
    _validate_wrapper_tail(lines, call_ordinal, 1 if continuity else 0)

    registration_max = max(value for value in registrations
        if value != UINT32_MAX)
    if continuity:
        outcome = "target-disconnected"
    elif ready:
        outcome = "registered-voice-ready"
    elif registration_max > 0:
        outcome = "registration-started-not-voice-ready"
    else:
        outcome = "clean-state0-timeout"
    return "\n".join((
        "schema=nclear-imss-enable-edge-v3",
        f"arm={expected_arm}",
        "baseline_enabled=1",
        f"set_requests={set_requests}",
        f"transactions_reserved={1 - set_requests}",
        "value_delta=0",
        f"imsa_pre_attempts={len(pre_rows)}",
        f"imsa_registration_max={registration_max}",
        f"imsa_state1_seen={int(1 in registrations)}",
        f"imsa_state2_seen={int(2 in registrations)}",
        f"imsa_voice_ready_wwan={int(voice_ready > 0)}",
        f"outcome={outcome}",
    )) + "\n"


def main(argv: list[str]) -> int:
    if len(argv) != 2 or argv[1] not in ARMS:
        print("imss_enable_contract code=invocation", file=sys.stderr)
        return 2
    try:
        output = reduce_stream(sys.stdin.buffer, argv[1])
        sys.stdout.write(output)
    except ContractError as error:
        print(f"imss_enable_contract code={error.code}", file=sys.stderr)
        return 1
    except OSError:
        print("imss_enable_contract code=io-error", file=sys.stderr)
        return 1
    except ValueError:
        print("imss_enable_contract code=value-error", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
