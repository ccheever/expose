#!/usr/bin/env python3
"""Reduce one native IMSS enable-edge run without retaining modem payloads."""

from __future__ import annotations

import io
import re
import sys
from typing import BinaryIO


MAX_INPUT_BYTES = 32 * 1024 * 1024
MAX_LINE_BYTES = 4096
ARMS = {"reserve", "send"}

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
    pass


def _read_lines(source: BinaryIO) -> list[bytes]:
    data = source.read(MAX_INPUT_BYTES + 1)
    if len(data) > MAX_INPUT_BYTES:
        raise ContractError("input-cap")
    lines = data.splitlines(keepends=True)
    if data and (not lines or not lines[-1].endswith(b"\n")):
        raise ContractError("unterminated-line")
    result: list[bytes] = []
    for raw in lines:
        if len(raw) > MAX_LINE_BYTES or not raw.endswith(b"\n"):
            raise ContractError("line-shape")
        body = raw[:-1]
        if body.endswith(b"\r") or b"\r" in body or b"\n" in body:
            raise ContractError("line-ending")
        result.append(body)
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


def reduce_stream(source: BinaryIO, expected_arm: str) -> str:
    if expected_arm not in ARMS:
        raise ContractError("arm")
    lines = _read_lines(source)
    relevant: list[tuple[int, str, object]] = []
    malformed_prefixes = (
        b"imss_registration_enable ", b"imsa_pre_sockets ",
        b"imsa_registration ", b"imsa_voice ", b"imsa_ready ",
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
        if body.startswith(CALL_PREFIX):
            relevant.append((ordinal, "call", _parse_call(body)))
            continue
        if body.startswith(CELLULAR_PREFIX):
            relevant.append((ordinal, "cellular", _parse_cellular(body)))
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
                "ready-timeout")):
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
                any(cellular[key] != "0" for key in CELLULAR_KEYS) or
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
        outcome = "baseline-disabled"
        return "\n".join((
            "schema=nclear-imss-enable-edge-v1",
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
                technology not in {0, 1, 0xFFFFFFFF} or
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
    if len(reg_rows) != len(voice_rows) or not 1 <= len(reg_rows) <= 16:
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
                registration not in {0, 1, 2} or rt not in {0, 1} or
                service not in {0, 1, 2} or vt not in {0, 1} or
                not previous_ordinal < reg_ord < voice_ord):
            raise ContractError("final-row")
        previous_ordinal = voice_ord
        registrations.append(registration)
        last_pair_ready = (registration == 2 and service == 2 and
            rt == 1 and vt == 1)
        if last_pair_ready:
            voice_ready += 1

    ready = by_kind.get("ready", [])
    ready_timeout = by_kind.get("ready-timeout", [])
    if (len(ready), len(ready_timeout)) not in {(1, 0), (0, 1)}:
        raise ContractError("ready-terminal")
    if ready and (voice_ready != 1 or not last_pair_ready):
        raise ContractError("ready-without-row")
    if ready_timeout and (len(reg_rows) != 16 or voice_ready != 0):
        raise ContractError("short-timeout")
    terminal_ordinal = (ready or ready_timeout)[0][0]
    if terminal_ordinal <= previous_ordinal:
        raise ContractError("ready-order")

    cellular_rows = by_kind.get("cellular", [])
    if len(cellular_rows) != 1:
        raise ContractError("cellular-cardinality")
    cellular_ordinal, cellular = cellular_rows[0]
    if cellular_ordinal <= terminal_ordinal or \
            any(cellular[key] != "0" for key in CELLULAR_KEYS):
        raise ContractError("cellular-values")
    calls = by_kind.get("call", [])
    if len(calls) != 1:
        raise ContractError("call-cardinality")
    call_ordinal, call = calls[0]
    if call_ordinal <= cellular_ordinal:
        raise ContractError("call-order")
    expected_pre_status = 0 if started else 1
    expected_dfs = 0 if started else 1
    expected_ready_status = 0 if ready else 1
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

    registration_max = max(registrations)
    if ready:
        outcome = "registered-voice-ready"
    elif registration_max > 0:
        outcome = "registration-started-not-voice-ready"
    else:
        outcome = "clean-state0-timeout"
    return "\n".join((
        "schema=nclear-imss-enable-edge-v1",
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
        print("imss_enable_contract", file=sys.stderr)
        return 2
    try:
        output = reduce_stream(sys.stdin.buffer, argv[1])
    except (ContractError, OSError, ValueError):
        print("imss_enable_contract", file=sys.stderr)
        return 1
    sys.stdout.write(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
