#!/usr/bin/env python3
"""Project an N-CLEAR native IMS diagnostic stream to fixed safe counters.

The ACM input may contain raw modem and stage-0 diagnostics.  This reducer
never echoes an input line: it recognizes only a small set of numeric/status
records and emits one canonical aggregate projection.
"""

from __future__ import annotations

import re
import sys
from typing import BinaryIO


MAX_INPUT_BYTES = 64 * 1024 * 1024
MAX_LINE_BYTES = 64 * 1024
UINT32_MAX = (1 << 32) - 1
INT32_MIN = -(1 << 31)
INT32_MAX = (1 << 31) - 1

IMSA_PRE_RE = re.compile(
    rb"imsa_pre_sockets attempt=([0-9]{1,2}) status=(-?[0-9]{1,3}) "
    rb"qmi_error=([0-9]{1,5}) registration=([0-9]{1,10}) "
    rb"technology=([0-9]{1,10})"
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
DFS_POLICY_RE = re.compile(
    rb"bootstrap domain=dfs-policy-"
    rb"(endpoint|ipv6|enable|indications|query) "
    rb"message=0x[0-9a-f]{4} status=0 qmi_error=0 bytes=[0-9]{1,5}"
)
DFS_QUERY_RE = re.compile(
    rb"dfs_socket_query index=([0-9]{1,2}) modem_items=([0-9]{1,3}) "
    rb"native_matches=([0-9]{1,3}) result=replied"
)
QMI_BEGIN = b"qmi_cellular_begin transport=qrtr android_stack=false"
DIAGNOSTIC_MODE = (
    b"qmi_cellular_mode ims_bootstrap_diagnostic=1 "
    b"call_action=compile-time-disabled target_credit=none"
)
WDS_POLICY_READY_RE = re.compile(
    rb"wds_policy result=ready mux=2 family=ipv6 "
    rb"dormancy_bytes=[0-9]{1,5} fd=[0-9]{1,5}"
)
WDS_POLICY_SETTINGS_RE = re.compile(
    rb"wds_policy phase=settings-diagnostic status=0 qmi_error=0 bytes=[0-9]{1,5}"
)
IMSA_READY = b"imsa_ready registration=registered service=available technology=wwan"
IMSA_TIMEOUT = (
    b"imsa_ready result=timeout registration_required=2 "
    b"service_required=2 technology_required=1"
)
VOICE_DIAL_DISABLED = (
    b"voice_dial result=compile-time-disabled diagnostic_bootstrap_only=1"
)
PAYLOAD_DONE = (
    b"EXPOSE payload event=payload_done script=/expose-rc lines=80 failures=0"
)
DFS_PHASE_ORDER = (b"endpoint", b"ipv6", b"enable", b"indications", b"query")

OUTPUT_ORDER = (
    "qmi_begin",
    "diagnostic_mode",
    "wds_policy_ready",
    "wds_policy_settings_success",
    "dfs_policy_success_steps",
    "imsa_pre_samples",
    "imsa_pre_registration_max",
    "imsa_registration_samples",
    "imsa_registration_max",
    "imsa_voice_samples",
    "imsa_voice_available_wwan_samples",
    "imsa_query_failures",
    "imsa_ready",
    "imsa_timeout",
    "dfs_socket_query_batches",
    "voice_dial_records",
    "voice_dial_disabled_records",
    "dsd_initial_success",
    "ims_upstream_chain_success",
    "imsa_pre_gate_success",
    "dfs_socket_path_success",
    "imsa_final_status_success",
    "diagnostic_call_path_disabled",
    "qmi_call_done",
    "qmi_cellular_done",
    "payload_done",
    "payload_fail_fast",
)

QMI_CALL_DONE_KEYS = (
    "imss_primary",
    "imss_secondary",
    "imss_rebind",
    "imsa_init",
    "dfs_watch",
    "dsd_secondary_rebind",
    "admin_wds",
    "dsd_primary_rebind",
    "dsd_ims",
    "ims_control",
    "ims_qos",
    "ims_wds",
    "ims_link_observer",
    "wds_policy",
    "dfs_policy",
    "imsa_pre_sockets",
    "dfs_socket_prepare",
    "dfs_sockets",
    "prerequisites_ok",
    "imsa_status",
    "dial_authorization",
    "outgoing_call",
    "incoming_call",
)
QMI_CELLULAR_DONE_KEYS = (
    "pdc_primary",
    "pdc_secondary",
    "pdc_qms",
    "time_sync",
    "voice_global",
    "voice_primary",
    "voice_secondary",
    "nas_primary",
    "nas_secondary",
    "wds_primary",
    "wds_secondary",
    "dsd_primary",
    "dsd_secondary",
    "uim_primary",
    "uim",
    "provisioning",
    "dpm",
    "wda",
    "ipa",
    "ipa_filter",
    "syshealth",
    "dms",
    "nas",
    "wds",
    "ui_config",
    "ui_proof",
)
IMS_UPSTREAM_KEYS = (
    "imss_primary",
    "imss_secondary",
    "imss_rebind",
    "imsa_init",
    "dfs_watch",
    "dsd_secondary_rebind",
    "admin_wds",
    "dsd_primary_rebind",
    "dsd_ims",
    "ims_control",
    "ims_qos",
    "ims_wds",
    "ims_link_observer",
    "wds_policy",
    "dfs_policy",
)


class ReduceError(Exception):
    """The bounded input contract failed."""


def _marker_tail(line: bytes, marker: bytes) -> bytes | None:
    if not line.startswith(marker):
        return None
    tail = line.rstrip(b"\r\n")
    if not tail or len(tail) > MAX_LINE_BYTES:
        return None
    return tail


def _valid_u32(value: int) -> bool:
    return 0 <= value <= UINT32_MAX


def _parse_fixed_int_record(
    tail: bytes,
    prefix: bytes,
    keys: tuple[str, ...],
    suffix: tuple[bytes, ...] = (),
) -> dict[str, int] | None:
    """Parse one exact, ordered, bounded native status record."""
    if not tail.startswith(prefix):
        return None
    pieces = tail[len(prefix) :].split(b" ")
    if len(pieces) != len(keys) + len(suffix):
        return None
    values: dict[str, int] = {}
    for piece, key in zip(pieces, keys):
        expected = key.encode("ascii") + b"="
        if not piece.startswith(expected):
            return None
        raw = piece[len(expected) :]
        if re.fullmatch(rb"-?[0-9]{1,10}", raw) is None:
            return None
        value = int(raw)
        if not INT32_MIN <= value <= INT32_MAX:
            return None
        values[key] = value
    if tuple(pieces[len(keys) :]) != suffix:
        return None
    return values


def reduce_stream(source: BinaryIO) -> bytes:
    # @ref LLP 0157#17b-phone-call — an unattended native diagnostic may
    # retain only bounded registration/control facts and never raw QMI bodies.
    counts = {name: 0 for name in OUTPUT_ORDER}
    counts["imsa_pre_registration_max"] = 0
    counts["imsa_registration_max"] = 0
    consumed = 0
    dfs_phase_index = 0
    next_dfs_query = 0
    next_pre_attempt = 0
    next_registration_attempt = 0
    next_voice_attempt = 0
    pending_voice_attempt: int | None = None
    qmi_started = False
    diagnostic_mode_seen = False
    settings_seen = False
    wds_ready_seen = False
    pre_closed = False
    final_started = False
    final_terminal_seen = False
    cellular_done_seen = False
    call_done_seen = False

    while True:
        line = source.readline(MAX_LINE_BYTES + 1)
        if not line:
            break
        consumed += len(line)
        if consumed > MAX_INPUT_BYTES:
            raise ReduceError("input exceeds the bounded diagnostic limit")
        if len(line) > MAX_LINE_BYTES:
            raise ReduceError("input contains an overlong diagnostic line")

        stripped = line.rstrip(b"\r\n")
        if line.startswith(b"qmi_cellular_begin "):
            if stripped != QMI_BEGIN or qmi_started:
                raise ReduceError("QMI begin marker is malformed or duplicated")
            qmi_started = True
            counts["qmi_begin"] = 1
        if line.startswith(b"qmi_cellular_mode "):
            if stripped != DIAGNOSTIC_MODE or not qmi_started or diagnostic_mode_seen:
                raise ReduceError("diagnostic mode marker is malformed or reordered")
            diagnostic_mode_seen = True
            counts["diagnostic_mode"] = 1
        if line.startswith(b"wds_policy phase=settings-diagnostic"):
            if (
                WDS_POLICY_SETTINGS_RE.fullmatch(stripped) is None
                or not diagnostic_mode_seen
                or settings_seen
                or wds_ready_seen
            ):
                raise ReduceError("WDS settings marker is malformed or reordered")
            settings_seen = True
            counts["wds_policy_settings_success"] = 1
        if line.startswith(b"wds_policy result=ready "):
            if (
                WDS_POLICY_READY_RE.fullmatch(stripped) is None
                or not diagnostic_mode_seen
                or wds_ready_seen
            ):
                raise ReduceError("WDS policy marker is malformed or reordered")
            wds_ready_seen = True
            counts["wds_policy_ready"] = 1

        tail = _marker_tail(line, b"bootstrap domain=dfs-policy-")
        if tail is not None:
            match = DFS_POLICY_RE.fullmatch(tail)
            if (
                match is None
                or not wds_ready_seen
                or dfs_phase_index >= len(DFS_PHASE_ORDER)
                or match.group(1) != DFS_PHASE_ORDER[dfs_phase_index]
            ):
                raise ReduceError("DFS policy phases are malformed or reordered")
            dfs_phase_index += 1

        tail = _marker_tail(line, b"imsa_pre_sockets attempt=")
        if tail is not None:
            match = IMSA_PRE_RE.fullmatch(tail)
            if match is None:
                raise ReduceError("malformed IMSA pre-socket record")
            attempt = int(match.group(1))
            status = int(match.group(2))
            qmi_error = int(match.group(3))
            registration = int(match.group(4))
            technology = int(match.group(5))
            if (
                dfs_phase_index != len(DFS_PHASE_ORDER)
                or pre_closed
                or final_started
                or attempt != next_pre_attempt
                or attempt >= 60
            ):
                raise ReduceError("IMSA pre-socket attempts are not canonical")
            next_pre_attempt += 1
            if status != 0 or qmi_error != 0:
                counts["imsa_query_failures"] += 1
            elif registration > 2 or technology > 3:
                raise ReduceError("IMSA pre-socket enum is outside its domain")
            else:
                counts["imsa_pre_samples"] += 1
                counts["imsa_pre_registration_max"] = max(
                    counts["imsa_pre_registration_max"], registration
                )

        tail = _marker_tail(line, b"imsa_registration attempt=")
        if tail is not None:
            match = IMSA_REG_RE.fullmatch(tail)
            if match is None:
                raise ReduceError("malformed IMSA registration record")
            attempt = int(match.group(1))
            status = int(match.group(2))
            qmi_error = int(match.group(3))
            registration = int(match.group(4))
            technology = int(match.group(5))
            if (
                dfs_phase_index != len(DFS_PHASE_ORDER)
                or next_pre_attempt == 0
                or final_terminal_seen
                or attempt != next_registration_attempt
                or attempt >= 16
                or pending_voice_attempt is not None
            ):
                raise ReduceError("IMSA registration attempts are not canonical")
            pre_closed = True
            final_started = True
            next_registration_attempt += 1
            pending_voice_attempt = attempt
            if status != 0 or qmi_error != 0:
                counts["imsa_query_failures"] += 1
            elif registration > 2 or technology > 3:
                raise ReduceError("IMSA registration enum is outside its domain")
            else:
                counts["imsa_registration_samples"] += 1
                counts["imsa_registration_max"] = max(
                    counts["imsa_registration_max"], registration
                )

        tail = _marker_tail(line, b"imsa_voice attempt=")
        if tail is not None:
            match = IMSA_VOICE_RE.fullmatch(tail)
            if match is None:
                raise ReduceError("malformed IMSA voice record")
            attempt = int(match.group(1))
            status = int(match.group(2))
            qmi_error = int(match.group(3))
            service = int(match.group(4))
            technology = int(match.group(5))
            if (
                attempt != next_voice_attempt
                or pending_voice_attempt != attempt
                or attempt >= 16
            ):
                raise ReduceError("IMSA voice attempts are not canonical")
            next_voice_attempt += 1
            pending_voice_attempt = None
            if status != 0 or qmi_error != 0:
                counts["imsa_query_failures"] += 1
            elif service > 2 or technology > 3:
                raise ReduceError("IMSA voice enum is outside its domain")
            else:
                counts["imsa_voice_samples"] += 1
                if service == 2 and technology == 1:
                    counts["imsa_voice_available_wwan_samples"] += 1

        if line.startswith(b"imsa_ready "):
            if (
                not final_started
                or pending_voice_attempt is not None
                or final_terminal_seen
                or stripped not in {IMSA_READY, IMSA_TIMEOUT}
            ):
                raise ReduceError("IMSA terminal marker is malformed or reordered")
            final_terminal_seen = True
            if stripped == IMSA_READY:
                counts["imsa_ready"] = 1
            else:
                counts["imsa_timeout"] = 1

        tail = _marker_tail(line, b"dfs_socket_query index=")
        if tail is not None:
            match = DFS_QUERY_RE.fullmatch(tail)
            if (
                match is None
                or next_pre_attempt == 0
                or final_started
                or int(match.group(1)) != next_dfs_query
                or next_dfs_query >= 8
            ):
                raise ReduceError("DFS socket query batches are malformed or reordered")
            pre_closed = True
            next_dfs_query += 1
            counts["dfs_socket_query_batches"] += 1

        if _marker_tail(line, b"voice_dial target=") is not None:
            counts["voice_dial_records"] += 1
        if line.startswith(b"voice_dial result=compile-time-disabled"):
            if stripped != VOICE_DIAL_DISABLED or counts["voice_dial_disabled_records"]:
                raise ReduceError("disabled dial marker is malformed or duplicated")
            counts["voice_dial_disabled_records"] = 1

        tail = _marker_tail(line, b"qmi_call_done ")
        if tail is not None:
            fields = _parse_fixed_int_record(
                tail,
                b"qmi_call_done ",
                QMI_CALL_DONE_KEYS,
                (b"android_stack=false", b"target=attended-peer"),
            )
            if fields is None:
                raise ReduceError("native call completion record is malformed")
            if not cellular_done_seen or call_done_seen or not final_terminal_seen:
                raise ReduceError("native call completion record is reordered")
            call_done_seen = True
            counts["qmi_call_done"] = 1
            if all(fields[key] == 0 for key in IMS_UPSTREAM_KEYS):
                counts["ims_upstream_chain_success"] = 1
            if fields["imsa_pre_sockets"] == 0:
                counts["imsa_pre_gate_success"] = 1
            if (
                fields["dfs_socket_prepare"] == 0
                and fields["dfs_sockets"] == 0
            ):
                counts["dfs_socket_path_success"] = 1
            if fields["imsa_status"] == 0:
                counts["imsa_final_status_success"] = 1
            if (
                fields["dial_authorization"] == 1
                and fields["outgoing_call"] == 1
                and fields["incoming_call"] == 1
            ):
                counts["diagnostic_call_path_disabled"] = 1

        tail = _marker_tail(line, b"qmi_cellular_done ")
        if tail is not None:
            fields = _parse_fixed_int_record(
                tail,
                b"qmi_cellular_done ",
                QMI_CELLULAR_DONE_KEYS,
            )
            if fields is None:
                raise ReduceError("native cellular completion record is malformed")
            if cellular_done_seen or call_done_seen or not final_terminal_seen:
                raise ReduceError("native cellular completion record is reordered")
            cellular_done_seen = True
            counts["qmi_cellular_done"] = 1
            if fields["dsd_primary"] == 0 and fields["dsd_secondary"] == 0:
                counts["dsd_initial_success"] = 1
        if line.startswith(b"EXPOSE payload event=payload_done"):
            if (
                stripped != PAYLOAD_DONE
                or not call_done_seen
                or counts["payload_done"]
            ):
                raise ReduceError("payload completion marker is malformed or reordered")
            counts["payload_done"] = 1
        if line.startswith(b"EXPOSE payload event=payload_fail_fast_stop"):
            counts["payload_fail_fast"] += 1

    if pending_voice_attempt is not None:
        raise ReduceError("IMSA registration record lacks its paired voice record")
    counts["dfs_policy_success_steps"] = dfs_phase_index
    return "".join(
        f"{name}={counts[name]}\n" for name in OUTPUT_ORDER
    ).encode("ascii")


def main() -> int:
    try:
        sys.stdout.buffer.write(reduce_stream(sys.stdin.buffer))
        sys.stdout.buffer.flush()
        return 0
    except (OSError, ReduceError):
        print("native IMS diagnostic reduction failed", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
