#!/usr/bin/env python3
"""Project an N-CLEAR native IMS diagnostic stream to fixed safe counters.

The ACM input may contain raw modem and stage-0 diagnostics.  This reducer
never echoes an input line: it recognizes only a small set of numeric/status
records and emits one canonical aggregate projection.
"""

from __future__ import annotations

from enum import Enum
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
IMS_OWNER_STATUS_REQUEST_RE = re.compile(
    rb"ims_wds phase=status attempt=0 status=2"
)
IMS_OWNER_CONNECTED_INDICATION = (
    b"ims_wds phase=status-indication owner=ims-ipv6 status=2 "
    b"reconfiguration=0 family=ipv6-or-unspecified next_transaction=7"
)
IMS_OWNER_IMMEDIATE_SETTINGS_RE = re.compile(
    rb"ims_wds phase=settings-immediate-diagnostic owner=ims-ipv6 "
    rb"transaction=([78]) status=0 qmi_error=0"
)
IMS_OWNER_SETTINGS_DEFERRED = (
    b"ims_wds phase=settings-deferred-diagnostic owner=ims-ipv6 "
    b"next_transaction=7 status=deferred-until-post-dfs"
)
IMS_OWNER_CONNECTED_RE = re.compile(
    rb"ims_wds result=connected ipv4_fd=[0-9]{1,5} ipv6_fd=[0-9]{1,5} "
    rb"mux=2 family=ipv6 subscription=secondary interface=rmnet_data1"
)
IMS_OWNER_DEFERRED_READY_RE = re.compile(
    rb"ims_wds result=owner-connected ipv4_fd=[0-9]{1,5} "
    rb"ipv6_fd=[0-9]{1,5} mux=2 family=ipv6 "
    rb"subscription=secondary interface=rmnet_data1 link=deferred"
)
IMS_OWNER_POST_DFS_SETTINGS_RE = re.compile(
    rb"ims_wds phase=settings-post-dfs-diagnostic owner=ims-ipv6 "
    rb"transaction=([789]) status=0 qmi_error=0"
)
IMS_OWNER_POST_DFS_LINK_CONFIGURED = (
    b"ims_wds phase=link-configured-post-dfs-diagnostic owner=ims-ipv6 "
    b"transaction=7 status=0"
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
PAYLOAD_DONE_RE = re.compile(
    rb"EXPOSE payload event=payload_done script=/expose-rc lines=80 "
    rb"failures=([0-9]{1,2})"
)
IMS_WDS_CONTINUITY_INVALID_RE = re.compile(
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
    rb"verbose_end=(absent|pdn-inactivity-timer|mpit-expired|network-initiated|app-preempted|regular-deactivation|data-policy|radio-mobility|resource-interface|filter-tft|auth-profile|protocol|other) "
    rb"bearer_age_5s_bucket=(absent|[0-9]|1[0-9]|2[0-3]|24plus)"
)
IMS_WDS_PASSIVE_CONNECT_INVALID_RE = re.compile(
    rb"ims_wds result=passive-connect-invalid experiment=passive-connected "
    rb"phase=passive-connect "
    rb"boundary=(before-start|start-response|start-response-observer|post-start-wait|post-observation) "
    rb"reason=(owner-setup|start-transport|start-result|timeout|wire|transport|malformed|not-connected|reconfiguration|wrong-family|transaction-invariant|observer-invariant) "
    rb"wait_started=([01]) "
    rb"status=(none|connected|unknown|disconnected|suspended|authenticating|reserved|mixed) "
    rb"seen=([01]) reconfiguration=([01]) wrong_family=([01]) "
    rb"recovered=([01]) current_connected=([01]) malformed=([01]) "
    rb"cause_shape=(none|basic|verbose|both) "
    rb"basic_end=(absent|client-end|network-end|regular-deactivation|filter-tft|other) "
    rb"verbose_type=(absent|mip|internal|cm|3gpp|ppp|ehrpd|ipv6|other) "
    rb"verbose_end=(absent|pdn-inactivity-timer|mpit-expired|network-initiated|app-preempted|regular-deactivation|data-policy|radio-mobility|resource-interface|filter-tft|auth-profile|protocol|other) "
    rb"bearer_age_5s_bucket=(absent|[0-9]|1[0-9]|2[0-3]|24plus)"
)
DFS_PHASE_ORDER = (b"endpoint", b"ipv6", b"enable", b"indications", b"query")
EXPERIMENT_SCHEDULES = {
    "disabled-baseline": (0, 0, 1, 0, 8, 0),
    "all-settings-read-only": (1, 0, 1, 0, 8, 0),
    "ims-owner-post-dfs-settings-read-only": (0, 1, 1, 0, 8, 9),
    "ims-owner-passive-connected-post-dfs-settings-read-only": (0, 1, 0, 1, 7, 8),
    "ims-owner-passive-connected-sole-post-dfs-settings-read-only": (
        0, 1, 0, 1, 0, 7,
    ),
}

OUTPUT_ORDER = (
    "qmi_begin",
    "diagnostic_mode",
    "wds_policy_ready",
    "wds_policy_settings_success",
    "ims_owner_connection_status_request_success",
    "ims_owner_connected_indication_success",
    "ims_owner_immediate_settings_transaction",
    "dfs_policy_success_steps",
    "ims_owner_post_dfs_settings_success",
    "ims_owner_post_dfs_settings_transaction",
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


class ErrorCode(str, Enum):
    INPUT_BYTES_BOUND = "input_bytes_bound"
    INPUT_LINE_BOUND = "input_line_bound"
    BEGIN_CONTRACT = "begin_contract"
    MODE_CONTRACT = "mode_contract"
    EXPERIMENT_CONTRACT = "experiment_contract"
    IMS_OWNER_CONNECTION_CONTRACT = "ims_owner_connection_contract"
    IMS_OWNER_PASSIVE_CONNECT_INVALID_SHAPE = "ims_owner_passive_connect_invalid_shape"
    IMS_OWNER_PASSIVE_CONNECT_INVALID_ORDER = "ims_owner_passive_connect_invalid_order"
    IMS_OWNER_PASSIVE_CONNECT_INVALID = "ims_owner_passive_connect_invalid"
    IMS_WDS_CONTINUITY_INVALID_SHAPE = "ims_wds_continuity_invalid_shape"
    IMS_WDS_CONTINUITY_ORDER = "ims_wds_continuity_order"
    IMS_WDS_CONTINUITY_INVALID = "ims_wds_continuity_invalid"
    IMS_OWNER_IMMEDIATE_SETTINGS_CONTRACT = "ims_owner_immediate_settings_contract"
    IMS_OWNER_SETTINGS_DEFERRED_CONTRACT = "ims_owner_settings_deferred_contract"
    IMS_OWNER_READY_CONTRACT = "ims_owner_ready_contract"
    WDS_SETTINGS_CONTRACT = "wds_settings_contract"
    WDS_READY_CONTRACT = "wds_ready_contract"
    DFS_POLICY_CONTRACT = "dfs_policy_contract"
    IMS_OWNER_POST_DFS_SETTINGS_CONTRACT = "ims_owner_post_dfs_settings_contract"
    IMS_OWNER_POST_DFS_LINK_CONTRACT = "ims_owner_post_dfs_link_contract"
    IMSA_PRE_SHAPE = "imsa_pre_shape"
    IMSA_PRE_ORDER = "imsa_pre_order"
    IMSA_PRE_DOMAIN = "imsa_pre_domain"
    IMSA_PRE_TUPLE = "imsa_pre_tuple"
    IMSA_PRE_NO_REGISTRATION = "imsa_pre_no_registration"
    IMSA_REGISTRATION_SHAPE = "imsa_registration_shape"
    IMSA_REGISTRATION_BEFORE_DFS = "imsa_registration_before_dfs"
    IMSA_REGISTRATION_WITHOUT_PRE = "imsa_registration_without_pre"
    IMSA_REGISTRATION_AFTER_TERMINAL = "imsa_registration_after_terminal"
    IMSA_REGISTRATION_ATTEMPT_SEQUENCE = "imsa_registration_attempt_sequence"
    IMSA_REGISTRATION_PREVIOUS_VOICE = "imsa_registration_previous_voice"
    IMSA_REGISTRATION_DOMAIN = "imsa_registration_domain"
    IMSA_REGISTRATION_TUPLE = "imsa_registration_tuple"
    IMSA_REGISTRATION_NO_STATUS = "imsa_registration_no_status"
    IMSA_VOICE_SHAPE = "imsa_voice_shape"
    IMSA_VOICE_ORDER = "imsa_voice_order"
    IMSA_VOICE_DOMAIN = "imsa_voice_domain"
    IMSA_VOICE_TUPLE = "imsa_voice_tuple"
    IMSA_TERMINAL_CONTRACT = "imsa_terminal_contract"
    DFS_SOCKET_CONTRACT = "dfs_socket_contract"
    DIAL_DISABLED_CONTRACT = "dial_disabled_contract"
    CALL_DONE_SHAPE = "call_done_shape"
    CALL_DONE_ORDER = "call_done_order"
    CELLULAR_DONE_SHAPE = "cellular_done_shape"
    CELLULAR_DONE_ORDER = "cellular_done_order"
    PAYLOAD_DONE_SHAPE = "payload_done_shape"
    PAYLOAD_DONE_FAILURES = "payload_done_failures"
    PAYLOAD_DONE_ORDER = "payload_done_order"
    PAYLOAD_DONE_DUPLICATE = "payload_done_duplicate"
    IMSA_PAIR_EOF = "imsa_pair_eof"
    IO = "io"
    INTERNAL = "internal"


class ReduceError(Exception):
    """The bounded input contract failed with one closed, non-input code."""

    def __init__(self, code: ErrorCode):
        if not isinstance(code, ErrorCode):
            raise TypeError("ReduceError requires a closed ErrorCode")
        self.code = code
        super().__init__(code.value)


class ContinuityError(ReduceError):
    """One privacy-safe, closed WDS continuity classification."""

    # @ref LLP 0157#17b-phone-call — continuity failure retains only the
    # bounded semantic progress already earned before the invalid transition.
    def __init__(
        self,
        phase: str,
        attempt: int,
        boundary: str,
        status: str,
        reconfiguration: int,
        wrong_family: int,
        recovered: int,
        current_connected: int,
        malformed: int,
        drain: int,
        cause_shape: str,
        basic_end: str,
        verbose_type: str,
        verbose_end: str,
        bearer_age_5s_bucket: str,
        progress: tuple[int, int, int, int, int, int, int, int, int],
    ) -> None:
        (
            dfs_steps,
            pre_samples,
            pre_registration_max,
            registration_samples,
            registration_max,
            voice_samples,
            voice_available_wwan_samples,
            query_failures,
            dfs_socket_batches,
        ) = progress
        if any(value < 0 or value > 1000 for value in progress):
            raise TypeError("ContinuityError progress is outside its closed bound")
        self.detail = (
            f"phase={phase} attempt={attempt} boundary={boundary} "
            f"status={status} reconfiguration={reconfiguration} "
            f"wrong_family={wrong_family} recovered={recovered} "
            f"current_connected={current_connected} malformed={malformed} "
            f"drain={drain} cause_shape={cause_shape} "
            f"basic_end={basic_end} verbose_type={verbose_type} "
            f"verbose_end={verbose_end} "
            f"bearer_age_5s_bucket={bearer_age_5s_bucket} "
            f"dfs_policy_success_steps={dfs_steps} "
            f"imsa_pre_samples={pre_samples} "
            f"imsa_pre_registration_max={pre_registration_max} "
            f"imsa_registration_samples={registration_samples} "
            f"imsa_registration_max={registration_max} "
            f"imsa_voice_samples={voice_samples} "
            f"imsa_voice_available_wwan_samples={voice_available_wwan_samples} "
            f"imsa_query_failures={query_failures} "
            f"dfs_socket_query_batches={dfs_socket_batches}"
        )
        super().__init__(ErrorCode.IMS_WDS_CONTINUITY_INVALID)


class PassiveConnectError(ReduceError):
    """One privacy-safe, closed failure before passive CONNECTED credit."""

    # @ref LLP 0157#17b-phone-call — an early passive failure may retain only
    # its fixed stage/category and bounded WDS observer state, never errno or
    # packet, bearer, endpoint, or subscriber data.
    def __init__(
        self,
        boundary: str,
        reason: str,
        wait_started: int,
        status: str,
        seen: int,
        reconfiguration: int,
        wrong_family: int,
        recovered: int,
        current_connected: int,
        malformed: int,
        cause_shape: str,
        basic_end: str,
        verbose_type: str,
        verbose_end: str,
        bearer_age_5s_bucket: str,
    ) -> None:
        self.detail = (
            f"boundary={boundary} reason={reason} wait_started={wait_started} "
            f"status={status} seen={seen} reconfiguration={reconfiguration} "
            f"wrong_family={wrong_family} recovered={recovered} "
            f"current_connected={current_connected} malformed={malformed} "
            f"cause_shape={cause_shape} basic_end={basic_end} "
            f"verbose_type={verbose_type} verbose_end={verbose_end} "
            f"bearer_age_5s_bucket={bearer_age_5s_bucket}"
        )
        super().__init__(ErrorCode.IMS_OWNER_PASSIVE_CONNECT_INVALID)


def _marker_tail(line: bytes, marker: bytes) -> bytes | None:
    if not line.startswith(marker):
        return None
    tail = line.rstrip(b"\r\n")
    if not tail or len(tail) > MAX_LINE_BYTES:
        return None
    return tail


def _valid_u32(value: int) -> bool:
    return 0 <= value <= UINT32_MAX


def _imsa_response_success(
    status: int,
    qmi_error: int,
    primary: int,
    technology: int,
    primary_max: int,
    domain_code: ErrorCode,
    tuple_code: ErrorCode,
) -> bool:
    primary_allowed = primary == UINT32_MAX or 0 <= primary <= primary_max
    technology_allowed = technology == UINT32_MAX or 0 <= technology <= 3
    if (
        status not in {-1, 0, 1}
        or not 0 <= qmi_error <= 65535
        or not primary_allowed
        or not technology_allowed
    ):
        raise ReduceError(domain_code)
    if status == 0:
        if qmi_error != 0:
            raise ReduceError(tuple_code)
        return True
    if primary != UINT32_MAX or technology != UINT32_MAX:
        raise ReduceError(tuple_code)
    if status == -1:
        if qmi_error != 65535:
            raise ReduceError(tuple_code)
    elif qmi_error == 0:
        raise ReduceError(tuple_code)
    return False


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


def _validate_partial_imsa_presence(
    counts: dict[str, int],
    pre_registration_present: bool,
    final_registration_present: bool,
) -> None:
    if counts["imsa_pre_samples"] and not pre_registration_present:
        raise ReduceError(ErrorCode.IMSA_PRE_NO_REGISTRATION)
    if counts["imsa_registration_samples"] and not final_registration_present:
        raise ReduceError(ErrorCode.IMSA_REGISTRATION_NO_STATUS)


def _imsa_records_accounted(counts: dict[str, int]) -> int:
    return (
        counts["imsa_pre_samples"]
        + counts["imsa_registration_samples"]
        + counts["imsa_voice_samples"]
        + counts["imsa_query_failures"]
    )


def _passive_observation_state_reachable(
    status: str,
    seen: int,
    reconfiguration: int,
    wrong_family: int,
    recovered: int,
    current_connected: int,
    malformed: int,
) -> bool:
    bits = (
        seen,
        reconfiguration,
        wrong_family,
        recovered,
        current_connected,
        malformed,
    )
    if any(value not in {0, 1} for value in bits):
        return False
    if status == "none":
        return (
            seen == 0
            and reconfiguration == 0
            and wrong_family == 0
            and recovered == 0
            and current_connected == 0
        )
    if status == "connected":
        return seen == 1 and recovered == 0 and current_connected == 1
    if status in {
        "unknown",
        "disconnected",
        "suspended",
        "authenticating",
        "reserved",
        "mixed",
    }:
        return (
            (current_connected == 0 or recovered == 1)
            and (recovered == 0 or seen == 1)
        )
    return False


NONCONNECTED_STATUS_CLASSES = frozenset(
    {
        "unknown",
        "disconnected",
        "suspended",
        "authenticating",
        "reserved",
        "mixed",
    }
)


def _cause_shape_reachable(
    cause_shape: str,
    basic_end: str,
    verbose_type: str,
    verbose_end: str,
) -> bool:
    verbose_end_by_type = {
        "absent": frozenset({"absent"}),
        "internal": frozenset(
            {
                "pdn-inactivity-timer",
                "mpit-expired",
                "network-initiated",
                "app-preempted",
                "data-policy",
                "radio-mobility",
                "resource-interface",
                "other",
            }
        ),
        "3gpp": frozenset(
            {
                "regular-deactivation",
                "filter-tft",
                "auth-profile",
                "protocol",
                "other",
            }
        ),
        "mip": frozenset({"other"}),
        "cm": frozenset({"other"}),
        "ppp": frozenset({"other"}),
        "ehrpd": frozenset({"other"}),
        "ipv6": frozenset({"other"}),
        "other": frozenset({"other"}),
    }
    if verbose_end not in verbose_end_by_type.get(verbose_type, frozenset()):
        return False
    basic_present = basic_end != "absent"
    verbose_present = verbose_type != "absent"
    return {
        "none": (False, False),
        "basic": (True, False),
        "verbose": (False, True),
        "both": (True, True),
    }.get(cause_shape) == (basic_present, verbose_present)


def _continuity_cause_state_reachable(
    status: str,
    cause_shape: str,
    basic_end: str,
    verbose_type: str,
    verbose_end: str,
    bearer_age_5s_bucket: str,
) -> bool:
    if not _cause_shape_reachable(
        cause_shape, basic_end, verbose_type, verbose_end
    ):
        return False
    if status in NONCONNECTED_STATUS_CLASSES:
        return bearer_age_5s_bucket != "absent"
    return cause_shape == "none" and bearer_age_5s_bucket == "absent"


def _passive_cause_state_reachable(
    status: str,
    cause_shape: str,
    basic_end: str,
    verbose_type: str,
    verbose_end: str,
    bearer_age_5s_bucket: str,
) -> bool:
    if bearer_age_5s_bucket != "absent" or not _cause_shape_reachable(
        cause_shape, basic_end, verbose_type, verbose_end
    ):
        return False
    return status in NONCONNECTED_STATUS_CLASSES or cause_shape == "none"


def _passive_connect_reason_shape(
    boundary: str,
    reason: str,
    wait_started: int,
    status: str,
    seen: int,
    reconfiguration: int,
    wrong_family: int,
    recovered: int,
    current_connected: int,
    malformed: int,
) -> bool:
    state = (
        status,
        seen,
        reconfiguration,
        wrong_family,
        recovered,
        current_connected,
        malformed,
    )
    zero = ("none", 0, 0, 0, 0, 0, 0)
    clean_connected = ("connected", 1, 0, 0, 0, 1, 0)
    if not _passive_observation_state_reachable(*state):
        return False
    if reason == "owner-setup":
        return boundary == "before-start" and wait_started == 0 and state == zero
    if reason in {"start-transport", "start-result"}:
        return boundary == "start-response" and wait_started == 0
    if reason in {"timeout", "wire", "transport"}:
        return (
            boundary == "post-start-wait"
            and wait_started == 1
            and state == zero
        )
    if boundary == "start-response-observer" and wait_started == 0:
        if reason == "malformed":
            return malformed == 1
        if reason == "not-connected":
            return status in {
                "unknown",
                "disconnected",
                "suspended",
                "authenticating",
                "reserved",
                "mixed",
            }
        if reason == "reconfiguration":
            return seen == 1 and reconfiguration == 1 and status != "none"
        if reason == "wrong-family":
            return seen == 1 and wrong_family == 1 and status != "none"
        if reason == "transaction-invariant":
            return state == clean_connected
        return False
    if boundary == "post-observation" and wait_started == 1:
        if reason == "malformed":
            return state == ("none", 0, 0, 0, 0, 0, 1)
        if reason == "not-connected":
            return (
                status
                in {
                    "unknown",
                    "disconnected",
                    "suspended",
                    "authenticating",
                    "reserved",
                }
                and seen == 0
                and recovered == 0
                and current_connected == 0
                and malformed == 0
            )
        if reason == "reconfiguration":
            return (
                status == "connected"
                and seen == 1
                and reconfiguration == 1
                and recovered == 0
                and current_connected == 1
                and malformed == 0
            )
        if reason == "wrong-family":
            return state == ("connected", 1, 0, 1, 0, 1, 0)
        if reason == "transaction-invariant":
            return state == clean_connected
    return False


def reduce_stream(
    source: BinaryIO, expected_experiment: str | None = None
) -> bytes:
    # @ref LLP 0157#17b-phone-call — an unattended native diagnostic may
    # retain only bounded registration/control facts and never raw QMI bodies.
    if (
        expected_experiment is not None
        and expected_experiment not in EXPERIMENT_SCHEDULES
    ):
        raise ReduceError(ErrorCode.EXPERIMENT_CONTRACT)
    (
        expected_wds_settings,
        expected_post_dfs,
        expected_status_request,
        expected_passive,
        expected_immediate_transaction,
        expected_post_dfs_transaction,
    ) = (
        EXPERIMENT_SCHEDULES[expected_experiment]
        if expected_experiment is not None
        else (None, None, None, None, None, None)
    )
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
    ims_owner_connection_seen = False
    ims_owner_immediate_settings_seen = False
    ims_owner_settings_deferred_seen = False
    ims_owner_ready_seen = False
    settings_seen = False
    ims_owner_post_dfs_settings_seen = False
    ims_owner_post_dfs_link_configured_seen = False
    wds_ready_seen = False
    pre_closed = False
    final_started = False
    final_terminal_seen = False
    cellular_done_seen = False
    call_done_seen = False
    pre_registration_present = False
    final_registration_present = False

    def owner_pre_dfs_schedule_complete() -> bool:
        if expected_immediate_transaction == 0:
            return (
                ims_owner_settings_deferred_seen
                and not ims_owner_immediate_settings_seen
            )
        if expected_immediate_transaction is not None:
            return (
                ims_owner_immediate_settings_seen
                and not ims_owner_settings_deferred_seen
                and counts["ims_owner_immediate_settings_transaction"]
                == expected_immediate_transaction
            )
        return ims_owner_immediate_settings_seen != ims_owner_settings_deferred_seen

    def owner_post_dfs_schedule_complete() -> bool:
        if expected_post_dfs is not None and (
            ims_owner_post_dfs_settings_seen != bool(expected_post_dfs)
        ):
            return False
        if expected_post_dfs_transaction is not None and (
            counts["ims_owner_post_dfs_settings_transaction"]
            != expected_post_dfs_transaction
        ):
            return False
        if ims_owner_settings_deferred_seen:
            return (
                ims_owner_post_dfs_settings_seen
                and ims_owner_post_dfs_link_configured_seen
            )
        return not ims_owner_post_dfs_link_configured_seen

    def owner_full_prefix_complete() -> bool:
        return (
            owner_pre_dfs_schedule_complete()
            and (expected_experiment is None or ims_owner_ready_seen)
            and (
                expected_wds_settings is None
                or settings_seen == bool(expected_wds_settings)
            )
            and wds_ready_seen
            and dfs_phase_index == len(DFS_PHASE_ORDER)
            and owner_post_dfs_schedule_complete()
        )

    while True:
        line = source.readline(MAX_LINE_BYTES + 1)
        if not line:
            break
        consumed += len(line)
        if consumed > MAX_INPUT_BYTES:
            raise ReduceError(ErrorCode.INPUT_BYTES_BOUND)
        if len(line) > MAX_LINE_BYTES:
            raise ReduceError(ErrorCode.INPUT_LINE_BOUND)

        stripped = line.rstrip(b"\r\n")
        if line.startswith(b"qmi_cellular_begin "):
            if stripped != QMI_BEGIN or qmi_started:
                raise ReduceError(ErrorCode.BEGIN_CONTRACT)
            qmi_started = True
            counts["qmi_begin"] = 1
        if line.startswith(b"qmi_cellular_mode "):
            if stripped != DIAGNOSTIC_MODE or not qmi_started or diagnostic_mode_seen:
                raise ReduceError(ErrorCode.MODE_CONTRACT)
            diagnostic_mode_seen = True
            counts["diagnostic_mode"] = 1
        if line.startswith(b"ims_wds phase=status "):
            if (
                IMS_OWNER_STATUS_REQUEST_RE.fullmatch(stripped) is None
                or expected_status_request == 0
                or not diagnostic_mode_seen
                or ims_owner_connection_seen
                or ims_owner_immediate_settings_seen
                or ims_owner_settings_deferred_seen
                or wds_ready_seen
            ):
                raise ReduceError(ErrorCode.IMS_OWNER_CONNECTION_CONTRACT)
            ims_owner_connection_seen = True
            counts["ims_owner_connection_status_request_success"] = 1
        if line.startswith(b"ims_wds phase=status-indication "):
            if (
                stripped != IMS_OWNER_CONNECTED_INDICATION
                or expected_passive == 0
                or not diagnostic_mode_seen
                or ims_owner_connection_seen
                or ims_owner_immediate_settings_seen
                or ims_owner_settings_deferred_seen
                or wds_ready_seen
            ):
                raise ReduceError(ErrorCode.IMS_OWNER_CONNECTION_CONTRACT)
            ims_owner_connection_seen = True
            counts["ims_owner_connected_indication_success"] = 1
        if line.startswith(b"ims_wds result=passive-connect-invalid"):
            match = IMS_WDS_PASSIVE_CONNECT_INVALID_RE.fullmatch(stripped)
            if match is None:
                raise ReduceError(
                    ErrorCode.IMS_OWNER_PASSIVE_CONNECT_INVALID_SHAPE
                )
            boundary = match.group(1).decode("ascii")
            reason = match.group(2).decode("ascii")
            wait_started = int(match.group(3))
            status = match.group(4).decode("ascii")
            (
                seen,
                reconfiguration,
                wrong_family,
                recovered,
                current_connected,
                malformed,
            ) = (int(value) for value in match.groups()[4:10])
            (
                cause_shape,
                basic_end,
                verbose_type,
                verbose_end,
                bearer_age_5s_bucket,
            ) = (value.decode("ascii") for value in match.groups()[10:])
            reason_shape_ok = _passive_connect_reason_shape(
                boundary,
                reason,
                wait_started,
                status,
                seen,
                reconfiguration,
                wrong_family,
                recovered,
                current_connected,
                malformed,
            )
            if not reason_shape_ok or not _passive_cause_state_reachable(
                status,
                cause_shape,
                basic_end,
                verbose_type,
                verbose_end,
                bearer_age_5s_bucket,
            ):
                raise ReduceError(
                    ErrorCode.IMS_OWNER_PASSIVE_CONNECT_INVALID_SHAPE
                )
            if (
                not qmi_started
                or not diagnostic_mode_seen
                or expected_passive == 0
                or ims_owner_connection_seen
                or ims_owner_immediate_settings_seen
                or ims_owner_settings_deferred_seen
                or settings_seen
                or wds_ready_seen
                or dfs_phase_index != 0
                or ims_owner_post_dfs_settings_seen
                or ims_owner_post_dfs_link_configured_seen
                or next_pre_attempt != 0
                or next_registration_attempt != 0
                or next_voice_attempt != 0
                or pending_voice_attempt is not None
                or next_dfs_query != 0
                or final_started
                or final_terminal_seen
                or cellular_done_seen
                or call_done_seen
            ):
                raise ReduceError(
                    ErrorCode.IMS_OWNER_PASSIVE_CONNECT_INVALID_ORDER
                )
            raise PassiveConnectError(
                boundary,
                reason,
                wait_started,
                status,
                seen,
                reconfiguration,
                wrong_family,
                recovered,
                current_connected,
                malformed,
                cause_shape,
                basic_end,
                verbose_type,
                verbose_end,
                bearer_age_5s_bucket,
            )
        if line.startswith(b"ims_wds result=connection-continuity-invalid"):
            match = IMS_WDS_CONTINUITY_INVALID_RE.fullmatch(stripped)
            if match is None:
                raise ReduceError(ErrorCode.IMS_WDS_CONTINUITY_INVALID_SHAPE)
            phase = match.group(1).decode("ascii")
            attempt = int(match.group(2))
            boundary = match.group(3).decode("ascii")
            status = match.group(4).decode("ascii")
            flags = tuple(int(value) for value in match.groups()[4:10])
            (
                cause_shape,
                basic_end,
                verbose_type,
                verbose_end,
                bearer_age_5s_bucket,
            ) = (value.decode("ascii") for value in match.groups()[10:])
            if (
                (
                    phase in {"settings-immediate", "settings-post-dfs"}
                    and (attempt != -1 or boundary != "response-observer")
                )
                or (
                    phase == "pre-socket"
                    and (attempt != -1 or boundary != "after-pre-loop")
                )
                or (
                    phase == "final"
                    and (attempt < 0 or boundary not in {"before-registration", "after-voice"})
                )
                or (
                    status == "connected"
                    and not any(flags[0:2] + flags[4:6])
                )
                or (flags[2] and status in {"none", "connected"})
                or not _continuity_cause_state_reachable(
                    status,
                    cause_shape,
                    basic_end,
                    verbose_type,
                    verbose_end,
                    bearer_age_5s_bucket,
                )
            ):
                raise ReduceError(ErrorCode.IMS_WDS_CONTINUITY_INVALID_SHAPE)
            pre_attempts = next_pre_attempt
            registration_attempts = next_registration_attempt
            voice_attempts = next_voice_attempt
            accounted_records = _imsa_records_accounted(counts)
            full_prefix = (
                qmi_started
                and diagnostic_mode_seen
                and ims_owner_connection_seen
                and owner_full_prefix_complete()
                and not final_terminal_seen
                and not cellular_done_seen
                and not call_done_seen
            )
            if phase == "settings-immediate":
                order_ok = (
                    qmi_started
                    and diagnostic_mode_seen
                    and ims_owner_connection_seen
                    and expected_immediate_transaction != 0
                    and not ims_owner_immediate_settings_seen
                    and not ims_owner_settings_deferred_seen
                    and not ims_owner_ready_seen
                    and not settings_seen
                    and not wds_ready_seen
                    and dfs_phase_index == 0
                    and not ims_owner_post_dfs_settings_seen
                    and not ims_owner_post_dfs_link_configured_seen
                    and pre_attempts == 0
                    and registration_attempts == 0
                    and voice_attempts == 0
                    and pending_voice_attempt is None
                    and next_dfs_query == 0
                    and not final_started
                    and not final_terminal_seen
                    and not cellular_done_seen
                    and not call_done_seen
                )
            elif phase == "settings-post-dfs":
                order_ok = (
                    qmi_started
                    and diagnostic_mode_seen
                    and ims_owner_connection_seen
                    and owner_pre_dfs_schedule_complete()
                    and (expected_experiment is None or ims_owner_ready_seen)
                    and (
                        expected_wds_settings is None
                        or settings_seen == bool(expected_wds_settings)
                    )
                    and wds_ready_seen
                    and dfs_phase_index == len(DFS_PHASE_ORDER)
                    and expected_post_dfs != 0
                    and not ims_owner_post_dfs_settings_seen
                    and not ims_owner_post_dfs_link_configured_seen
                    and pre_attempts == 0
                    and registration_attempts == 0
                    and voice_attempts == 0
                    and pending_voice_attempt is None
                    and next_dfs_query == 0
                    and not final_started
                    and not final_terminal_seen
                    and not cellular_done_seen
                    and not call_done_seen
                )
            elif phase == "pre-socket":
                order_ok = (
                    full_prefix
                    and 1 <= pre_attempts <= 60
                    and registration_attempts == 0
                    and voice_attempts == 0
                    and pending_voice_attempt is None
                    and next_dfs_query == 0
                    and not final_started
                    and accounted_records == pre_attempts
                )
            elif boundary == "before-registration":
                order_ok = (
                    full_prefix
                    and pre_attempts > 0
                    and registration_attempts == attempt
                    and voice_attempts == attempt
                    and pending_voice_attempt is None
                    and accounted_records == pre_attempts + 2 * attempt
                )
            else:
                order_ok = (
                    full_prefix
                    and pre_attempts > 0
                    and final_started
                    and registration_attempts == attempt + 1
                    and voice_attempts == attempt + 1
                    and pending_voice_attempt is None
                    and accounted_records == pre_attempts + 2 * (attempt + 1)
                )
            if not order_ok:
                raise ReduceError(ErrorCode.IMS_WDS_CONTINUITY_ORDER)
            if (
                status == "none"
                or (status == "connected" and flags[3] != 1)
                or (
                    status
                    in {
                        "unknown",
                        "disconnected",
                        "suspended",
                        "authenticating",
                        "reserved",
                        "mixed",
                    }
                    and flags[3] == 1
                    and flags[2] != 1
                )
            ):
                raise ReduceError(ErrorCode.IMS_WDS_CONTINUITY_INVALID_SHAPE)
            _validate_partial_imsa_presence(
                counts, pre_registration_present, final_registration_present
            )
            progress = (
                dfs_phase_index,
                counts["imsa_pre_samples"],
                counts["imsa_pre_registration_max"],
                counts["imsa_registration_samples"],
                counts["imsa_registration_max"],
                counts["imsa_voice_samples"],
                counts["imsa_voice_available_wwan_samples"],
                counts["imsa_query_failures"],
                counts["dfs_socket_query_batches"],
            )
            raise ContinuityError(
                phase,
                attempt,
                boundary,
                status,
                *flags,
                cause_shape,
                basic_end,
                verbose_type,
                verbose_end,
                bearer_age_5s_bucket,
                progress,
            )
        if line.startswith(b"ims_wds phase=settings-immediate-diagnostic "):
            match = IMS_OWNER_IMMEDIATE_SETTINGS_RE.fullmatch(stripped)
            expected_transaction = (
                expected_immediate_transaction
                if expected_immediate_transaction is not None
                else (
                    8
                    if counts["ims_owner_connection_status_request_success"] == 1
                    else 7
                )
            )
            if (
                match is None
                or not ims_owner_connection_seen
                or expected_transaction == 0
                or ims_owner_immediate_settings_seen
                or ims_owner_settings_deferred_seen
                or ims_owner_ready_seen
                or settings_seen
                or wds_ready_seen
                or dfs_phase_index != 0
                or ims_owner_post_dfs_settings_seen
                or ims_owner_post_dfs_link_configured_seen
                or int(match.group(1)) != expected_transaction
            ):
                raise ReduceError(
                    ErrorCode.IMS_OWNER_IMMEDIATE_SETTINGS_CONTRACT
                )
            ims_owner_immediate_settings_seen = True
            counts["ims_owner_immediate_settings_transaction"] = int(
                match.group(1)
            )
        if line.startswith(b"ims_wds phase=settings-deferred-diagnostic "):
            if (
                stripped != IMS_OWNER_SETTINGS_DEFERRED
                or expected_experiment
                != "ims-owner-passive-connected-sole-post-dfs-settings-read-only"
                or not ims_owner_connection_seen
                or counts["ims_owner_connected_indication_success"] != 1
                or ims_owner_immediate_settings_seen
                or ims_owner_settings_deferred_seen
                or ims_owner_ready_seen
                or settings_seen
                or wds_ready_seen
                or dfs_phase_index != 0
                or ims_owner_post_dfs_settings_seen
                or ims_owner_post_dfs_link_configured_seen
                or next_pre_attempt != 0
                or final_started
            ):
                raise ReduceError(ErrorCode.IMS_OWNER_SETTINGS_DEFERRED_CONTRACT)
            ims_owner_settings_deferred_seen = True
        if line.startswith(b"ims_wds result=connected "):
            if (
                IMS_OWNER_CONNECTED_RE.fullmatch(stripped) is None
                or expected_immediate_transaction == 0
                or not ims_owner_connection_seen
                or not ims_owner_immediate_settings_seen
                or ims_owner_settings_deferred_seen
                or ims_owner_ready_seen
                or settings_seen
                or wds_ready_seen
                or dfs_phase_index != 0
                or ims_owner_post_dfs_settings_seen
                or ims_owner_post_dfs_link_configured_seen
                or next_pre_attempt != 0
                or final_started
            ):
                raise ReduceError(ErrorCode.IMS_OWNER_READY_CONTRACT)
            ims_owner_ready_seen = True
        if line.startswith(b"ims_wds result=owner-connected "):
            if (
                IMS_OWNER_DEFERRED_READY_RE.fullmatch(stripped) is None
                or expected_experiment
                != "ims-owner-passive-connected-sole-post-dfs-settings-read-only"
                or not ims_owner_connection_seen
                or ims_owner_immediate_settings_seen
                or not ims_owner_settings_deferred_seen
                or ims_owner_ready_seen
                or settings_seen
                or wds_ready_seen
                or dfs_phase_index != 0
                or ims_owner_post_dfs_settings_seen
                or ims_owner_post_dfs_link_configured_seen
                or next_pre_attempt != 0
                or final_started
            ):
                raise ReduceError(ErrorCode.IMS_OWNER_READY_CONTRACT)
            ims_owner_ready_seen = True
        if line.startswith(b"wds_policy phase=settings-diagnostic"):
            if (
                WDS_POLICY_SETTINGS_RE.fullmatch(stripped) is None
                or expected_wds_settings == 0
                or not diagnostic_mode_seen
                or not owner_pre_dfs_schedule_complete()
                or (expected_experiment is not None and not ims_owner_ready_seen)
                or settings_seen
                or wds_ready_seen
            ):
                raise ReduceError(ErrorCode.WDS_SETTINGS_CONTRACT)
            settings_seen = True
            counts["wds_policy_settings_success"] = 1
        if line.startswith(b"wds_policy result=ready "):
            if (
                WDS_POLICY_READY_RE.fullmatch(stripped) is None
                or not diagnostic_mode_seen
                or not owner_pre_dfs_schedule_complete()
                or (expected_experiment is not None and not ims_owner_ready_seen)
                or (
                    expected_wds_settings is not None
                    and settings_seen != expected_wds_settings
                )
                or wds_ready_seen
            ):
                raise ReduceError(ErrorCode.WDS_READY_CONTRACT)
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
                raise ReduceError(ErrorCode.DFS_POLICY_CONTRACT)
            dfs_phase_index += 1

        if line.startswith(b"ims_wds phase=settings-post-dfs-diagnostic"):
            match = IMS_OWNER_POST_DFS_SETTINGS_RE.fullmatch(stripped)
            post_dfs_transaction = int(match.group(1)) if match else -1
            required_post_dfs_transaction = (
                expected_post_dfs_transaction
                if expected_post_dfs_transaction is not None
                else (
                    7
                    if ims_owner_settings_deferred_seen
                    else counts["ims_owner_immediate_settings_transaction"] + 1
                )
            )
            if (
                match is None
                or expected_post_dfs == 0
                or not owner_pre_dfs_schedule_complete()
                or (expected_experiment is not None and not ims_owner_ready_seen)
                or (
                    expected_wds_settings is not None
                    and settings_seen != bool(expected_wds_settings)
                )
                or not wds_ready_seen
                or dfs_phase_index != len(DFS_PHASE_ORDER)
                or ims_owner_post_dfs_settings_seen
                or ims_owner_post_dfs_link_configured_seen
                or next_pre_attempt != 0
                or final_started
                or post_dfs_transaction != required_post_dfs_transaction
            ):
                raise ReduceError(
                    ErrorCode.IMS_OWNER_POST_DFS_SETTINGS_CONTRACT
                )
            ims_owner_post_dfs_settings_seen = True
            counts["ims_owner_post_dfs_settings_success"] = 1
            counts["ims_owner_post_dfs_settings_transaction"] = int(
                match.group(1)
            )
        if line.startswith(
            b"ims_wds phase=link-configured-post-dfs-diagnostic "
        ):
            if (
                stripped != IMS_OWNER_POST_DFS_LINK_CONFIGURED
                or expected_experiment
                != "ims-owner-passive-connected-sole-post-dfs-settings-read-only"
                or not ims_owner_connection_seen
                or not ims_owner_settings_deferred_seen
                or not ims_owner_ready_seen
                or ims_owner_immediate_settings_seen
                or not wds_ready_seen
                or dfs_phase_index != len(DFS_PHASE_ORDER)
                or not ims_owner_post_dfs_settings_seen
                or counts["ims_owner_post_dfs_settings_transaction"] != 7
                or ims_owner_post_dfs_link_configured_seen
                or next_pre_attempt != 0
                or final_started
            ):
                raise ReduceError(ErrorCode.IMS_OWNER_POST_DFS_LINK_CONTRACT)
            ims_owner_post_dfs_link_configured_seen = True

        tail = _marker_tail(line, b"imsa_pre_sockets attempt=")
        if tail is not None:
            match = IMSA_PRE_RE.fullmatch(tail)
            if match is None:
                raise ReduceError(ErrorCode.IMSA_PRE_SHAPE)
            attempt = int(match.group(1))
            status = int(match.group(2))
            qmi_error = int(match.group(3))
            registration = int(match.group(4))
            technology = int(match.group(5))
            if (
                not owner_full_prefix_complete()
                or pre_closed
                or final_started
                or attempt != next_pre_attempt
                or attempt >= 60
            ):
                raise ReduceError(ErrorCode.IMSA_PRE_ORDER)
            next_pre_attempt += 1
            success = _imsa_response_success(
                status,
                qmi_error,
                registration,
                technology,
                2,
                ErrorCode.IMSA_PRE_DOMAIN,
                ErrorCode.IMSA_PRE_TUPLE,
            )
            if not success:
                counts["imsa_query_failures"] += 1
            else:
                counts["imsa_pre_samples"] += 1
                if registration != UINT32_MAX:
                    pre_registration_present = True
                    counts["imsa_pre_registration_max"] = max(
                        counts["imsa_pre_registration_max"], registration
                    )

        tail = _marker_tail(line, b"imsa_registration attempt=")
        if tail is not None:
            match = IMSA_REG_RE.fullmatch(tail)
            if match is None:
                raise ReduceError(ErrorCode.IMSA_REGISTRATION_SHAPE)
            attempt = int(match.group(1))
            status = int(match.group(2))
            qmi_error = int(match.group(3))
            registration = int(match.group(4))
            technology = int(match.group(5))
            if dfs_phase_index != len(DFS_PHASE_ORDER):
                raise ReduceError(ErrorCode.IMSA_REGISTRATION_BEFORE_DFS)
            if next_pre_attempt == 0:
                raise ReduceError(ErrorCode.IMSA_REGISTRATION_WITHOUT_PRE)
            if final_terminal_seen:
                raise ReduceError(ErrorCode.IMSA_REGISTRATION_AFTER_TERMINAL)
            if attempt != next_registration_attempt or attempt >= 16:
                raise ReduceError(
                    ErrorCode.IMSA_REGISTRATION_ATTEMPT_SEQUENCE
                )
            if pending_voice_attempt is not None:
                raise ReduceError(
                    ErrorCode.IMSA_REGISTRATION_PREVIOUS_VOICE
                )
            pre_closed = True
            final_started = True
            next_registration_attempt += 1
            pending_voice_attempt = attempt
            success = _imsa_response_success(
                status,
                qmi_error,
                registration,
                technology,
                2,
                ErrorCode.IMSA_REGISTRATION_DOMAIN,
                ErrorCode.IMSA_REGISTRATION_TUPLE,
            )
            if not success:
                counts["imsa_query_failures"] += 1
            else:
                counts["imsa_registration_samples"] += 1
                if registration != UINT32_MAX:
                    final_registration_present = True
                    counts["imsa_registration_max"] = max(
                        counts["imsa_registration_max"], registration
                    )

        tail = _marker_tail(line, b"imsa_voice attempt=")
        if tail is not None:
            match = IMSA_VOICE_RE.fullmatch(tail)
            if match is None:
                raise ReduceError(ErrorCode.IMSA_VOICE_SHAPE)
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
                raise ReduceError(ErrorCode.IMSA_VOICE_ORDER)
            next_voice_attempt += 1
            pending_voice_attempt = None
            success = _imsa_response_success(
                status,
                qmi_error,
                service,
                technology,
                2,
                ErrorCode.IMSA_VOICE_DOMAIN,
                ErrorCode.IMSA_VOICE_TUPLE,
            )
            if not success:
                counts["imsa_query_failures"] += 1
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
                raise ReduceError(ErrorCode.IMSA_TERMINAL_CONTRACT)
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
                raise ReduceError(ErrorCode.DFS_SOCKET_CONTRACT)
            pre_closed = True
            next_dfs_query += 1
            counts["dfs_socket_query_batches"] += 1

        if _marker_tail(line, b"voice_dial target=") is not None:
            counts["voice_dial_records"] += 1
        if line.startswith(b"voice_dial result=compile-time-disabled"):
            if stripped != VOICE_DIAL_DISABLED or counts["voice_dial_disabled_records"]:
                raise ReduceError(ErrorCode.DIAL_DISABLED_CONTRACT)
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
                raise ReduceError(ErrorCode.CALL_DONE_SHAPE)
            if not cellular_done_seen or call_done_seen or not final_terminal_seen:
                raise ReduceError(ErrorCode.CALL_DONE_ORDER)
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
                raise ReduceError(ErrorCode.CELLULAR_DONE_SHAPE)
            if cellular_done_seen or call_done_seen or not final_terminal_seen:
                raise ReduceError(ErrorCode.CELLULAR_DONE_ORDER)
            cellular_done_seen = True
            counts["qmi_cellular_done"] = 1
            if fields["dsd_primary"] == 0 and fields["dsd_secondary"] == 0:
                counts["dsd_initial_success"] = 1
        if line.startswith(b"EXPOSE payload event=payload_done"):
            match = PAYLOAD_DONE_RE.fullmatch(stripped)
            if match is None:
                raise ReduceError(ErrorCode.PAYLOAD_DONE_SHAPE)
            if counts["payload_done"]:
                raise ReduceError(ErrorCode.PAYLOAD_DONE_DUPLICATE)
            if int(match.group(1)) != 0:
                raise ReduceError(ErrorCode.PAYLOAD_DONE_FAILURES)
            if not call_done_seen:
                raise ReduceError(ErrorCode.PAYLOAD_DONE_ORDER)
            if stripped != PAYLOAD_DONE:
                raise ReduceError(ErrorCode.PAYLOAD_DONE_SHAPE)
            counts["payload_done"] = 1
        if line.startswith(b"EXPOSE payload event=payload_fail_fast_stop"):
            counts["payload_fail_fast"] += 1

    if pending_voice_attempt is not None:
        raise ReduceError(ErrorCode.IMSA_PAIR_EOF)
    if expected_experiment is not None and (
        ims_owner_connection_seen is not True
        or not ims_owner_ready_seen
        or counts["ims_owner_connection_status_request_success"]
        != expected_status_request
        or counts["ims_owner_connected_indication_success"] != expected_passive
        or settings_seen != bool(expected_wds_settings)
        or ims_owner_immediate_settings_seen
        != (expected_immediate_transaction != 0)
        or ims_owner_settings_deferred_seen
        != (expected_immediate_transaction == 0)
        or counts["ims_owner_immediate_settings_transaction"]
        != expected_immediate_transaction
        or ims_owner_post_dfs_settings_seen != bool(expected_post_dfs)
        or counts["ims_owner_post_dfs_settings_transaction"]
        != expected_post_dfs_transaction
        or ims_owner_post_dfs_link_configured_seen
        != (expected_immediate_transaction == 0)
    ):
        raise ReduceError(ErrorCode.EXPERIMENT_CONTRACT)
    _validate_partial_imsa_presence(
        counts, pre_registration_present, final_registration_present
    )
    counts["dfs_policy_success_steps"] = dfs_phase_index
    return "".join(
        f"{name}={counts[name]}\n" for name in OUTPUT_ORDER
    ).encode("ascii")


def main() -> int:
    try:
        if len(sys.argv) != 2 or sys.argv[1] not in EXPERIMENT_SCHEDULES:
            raise ReduceError(ErrorCode.EXPERIMENT_CONTRACT)
        sys.stdout.buffer.write(reduce_stream(sys.stdin.buffer, sys.argv[1]))
        sys.stdout.buffer.flush()
        return 0
    except ReduceError as error:
        detail = (
            f" {error.detail}"
            if isinstance(error, (ContinuityError, PassiveConnectError))
            else ""
        )
        print(
            f"native IMS diagnostic reduction failed code={error.code.value}{detail}",
            file=sys.stderr,
        )
        return 1
    except OSError:
        print(
            f"native IMS diagnostic reduction failed code={ErrorCode.IO.value}",
            file=sys.stderr,
        )
        return 1
    except Exception:
        print(
            f"native IMS diagnostic reduction failed code={ErrorCode.INTERNAL.value}",
            file=sys.stderr,
        )
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
