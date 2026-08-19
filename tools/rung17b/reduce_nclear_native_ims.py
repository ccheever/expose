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

# @ref LLP 0157#17b-phone-call — TLV presence is independent of every u32 value.
IMSA_PRE_RE = re.compile(
    rb"imsa_pre_sockets attempt=([0-9]{1,2}) status=(-?[0-9]{1,3}) "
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
IMS_WDS_FINAL_CONTINUITY_INVALID_RE = re.compile(
    rb"ims_wds result=connection-continuity-invalid "
    rb"phase=(settings-immediate|settings-post-dfs|pre-socket|final-observation) "
    rb"attempt=(-1|[0-9]|1[0-6]) "
    rb"boundary=(response-observer|after-pre-loop|entry|slot-start|slot-post-subslots|window-end) "
    rb"status=(none|connected|unknown|disconnected|suspended|authenticating|reserved|mixed) "
    rb"reconfiguration=([01]) wrong_family=([01]) recovered=([01]) "
    rb"current_connected=([01]) malformed=([01]) drain=([01]) "
    rb"cause_shape=(none|basic|verbose|both) "
    rb"basic_end=(absent|client-end|network-end|regular-deactivation|filter-tft|other) "
    rb"verbose_type=(absent|mip|internal|cm|3gpp|ppp|ehrpd|ipv6|other) "
    rb"verbose_end=(absent|pdn-inactivity-timer|mpit-expired|network-initiated|app-preempted|regular-deactivation|data-policy|radio-mobility|resource-interface|filter-tft|auth-profile|protocol|protocol-timeout|client-end|explicit-deactivation|other) "
    rb"bearer_age_5s_bucket=(absent|[0-9]|1[0-9]|2[0-3]|24plus) "
    rb"final_age_3s_bucket=(absent|[0-9]|1[0-5]|16plus)"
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
IMS_WDS_FINAL_PASSIVE_CONNECT_INVALID_RE = re.compile(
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
    rb"verbose_end=(absent|pdn-inactivity-timer|mpit-expired|network-initiated|app-preempted|regular-deactivation|data-policy|radio-mobility|resource-interface|filter-tft|auth-profile|protocol|protocol-timeout|client-end|explicit-deactivation|other) "
    rb"bearer_age_5s_bucket=(absent|[0-9]|1[0-9]|2[0-3]|24plus)"
)
FINAL_OBSERVATION_EXPERIMENT = (
    "ims-owner-passive-connected-sole-post-dfs-settings-read-only"
)
HOST_REDUCTION_CONTRACT = (
    "first-required-substep-qmi-error-class-detail-closed-v3"
)
FINAL_OBSERVATION_STRATEGIES = {
    "paired-imsa-16x3s": {
        "paired": 1,
        "quiet": 0,
        "registration_requests": 16,
        "voice_requests": 16,
        "completion_code": 3,
        "transaction_delta": 32,
    },
    "quiet-wds-rx-16x3s": {
        "paired": 0,
        "quiet": 1,
        "registration_requests": 0,
        "voice_requests": 0,
        "completion_code": 4,
        "transaction_delta": 0,
    },
}
IMSA_FINAL_ENTRY_RE = re.compile(
    rb"ims_final_observation phase=entry "
    rb"strategy=(paired-imsa-16x3s|quiet-wds-rx-16x3s) "
    rb"slots=16 slot_ms=3000 subslot_ms=1000 request_deadline_ms=900 "
    rb"max_late_ms=100 window_ms=48000 scheduled_wds_drains=33 "
    rb"pre_samples=60 ims_wds_next_transaction=8 "
    rb"imsa_next_transaction=63 final_age_3s_bucket=absent"
)
IMSA_FINAL_SLOT_RE = re.compile(
    rb"ims_final_observation phase=slot "
    rb"strategy=(paired-imsa-16x3s|quiet-wds-rx-16x3s) "
    rb"slot=(0|[1-9]|1[0-5]) "
    rb"boundary=(slot-start|slot-post-subslots) "
    rb"wds_drains=(0|[1-9]|[12][0-9]|3[0-3]) "
    rb"imsa_registration_requests=(0|[1-9]|1[0-6]) "
    rb"imsa_voice_requests=(0|[1-9]|1[0-6]) "
    rb"ims_wds_next_transaction=8"
)
IMSA_FINAL_TERMINAL_RE = re.compile(
    rb"ims_final_observation phase=terminal "
    rb"strategy=(paired-imsa-16x3s|quiet-wds-rx-16x3s) "
    rb"slot=16 boundary=window-end result=complete final_window_status=0 "
    rb"completion_code=([34]) slots_completed=16 wds_drains=33 "
    rb"imsa_registration_requests=(0|[1-9]|1[0-6]) "
    rb"imsa_voice_requests=(0|[1-9]|1[0-6]) "
    rb"ready_samples=(0|[1-9]|1[0-6]) ims_wds_next_transaction=8 "
    rb"imsa_transaction_delta=(0|[1-9]|[12][0-9]|3[0-2]) "
    rb"final_age_3s_bucket=absent"
)
FINAL_OBSERVATION_FAILED_CHECKS = (
    "none",
    "internal-contract",
    "bootstrap-init-syshealth",
    "bootstrap-init-time-sync",
    "bootstrap-init-pdc-primary",
    "bootstrap-init-pdc-secondary",
    "bootstrap-init-pdc-qms",
    "bootstrap-init-voice-global",
    "bootstrap-init-voice-secondary",
    "bootstrap-init-voice-primary",
    "bootstrap-init-imss-primary",
    "bootstrap-init-imss-secondary",
    "bootstrap-init-imsa",
    "bootstrap-init-dfs-watch",
    "bootstrap-init-nas-primary",
    "bootstrap-init-nas-secondary",
    "bootstrap-init-wds-primary",
    "bootstrap-init-wds-secondary",
    "bootstrap-init-dsd-secondary",
    "bootstrap-init-dsd-primary",
    "uim-data-plane-dpm",
    "uim-data-plane-wda",
    "uim-data-plane-ipa",
    "uim-data-plane-uim-primary",
    "uim-data-plane-uim-query",
    "uim-data-plane-provisioning",
    "uim-data-plane-dms",
    "ims-owner-dfs-imss-rebind",
    "ims-owner-dfs-dsd-secondary-rebind",
    "ims-owner-dfs-admin-wds",
    "ims-owner-dfs-dsd-primary-rebind",
    "ims-owner-dfs-dsd-ims",
    "ims-owner-dfs-control",
    "ims-owner-dfs-wds",
    "ims-owner-dfs-qos-invariant",
    "ims-owner-dfs-link-observer",
    "ims-owner-dfs-wds-policy",
    "ims-owner-dfs-ipa-filter",
    "ims-owner-dfs-policy",
    "post-dfs-settings-link",
    "pre-window-registration-observed",
    "pre-window-query-failure",
    "pre-window-registration-missing",
    "pre-window-registration-nonzero",
    "pre-window-wds-continuity",
    "pre-window-dfs-socket-prepare",
    "pre-window-dfs-socket-query",
    "post-general-wds",
    "post-nas-health",
    "entry-imsa-fd",
    "entry-ims-wds-fd",
    "entry-imsa-transaction-not-63",
    "entry-ims-wds-transaction-not-8",
    "entry-observer-unseen",
    "entry-observer-transition",
    "entry-observer-malformed",
    "entry-observer-reconfiguration",
    "entry-observer-wrong-family",
    "entry-observer-failed",
    "entry-observer-not-current",
)
_FINAL_OBSERVATION_FAILED_CHECK_RE = b"|".join(
    re.escape(check.encode("ascii"))
    for check in FINAL_OBSERVATION_FAILED_CHECKS
)
IMSA_FINAL_INVALID_RE = re.compile(
    rb"ims_final_observation phase=invalid "
    rb"strategy=(paired-imsa-16x3s|quiet-wds-rx-16x3s) "
    rb"slot=(-1|0|[1-9]|1[0-6]) "
    rb"boundary=(entry|slot-start|slot-post-subslots|window-end) "
    rb"reason=(prerequisite|clock|deadline|wds-drain|wds-continuity|imsa-drain|registration-query|voice-query|transaction|observer) "
    rb"failed_check=(" + _FINAL_OBSERVATION_FAILED_CHECK_RE + rb") "
    rb"final_window_status=([12]) "
    rb"slots_completed=(0|[1-9]|1[0-6]) "
    rb"wds_drains=(0|[1-9]|[12][0-9]|3[0-3]) "
    rb"imsa_registration_requests=(0|[1-9]|1[0-6]) "
    rb"imsa_voice_requests=(0|[1-9]|1[0-6]) "
    rb"ims_wds_next_transaction=([0-9]{1,5}) "
    rb"final_age_3s_bucket=(absent|[0-9]|1[0-5]|16plus)"
)
LEGACY_NAS_TERMINAL_RE = re.compile(
    rb"legacy_nas_terminal phase=(open|bind|serving) "
    rb"outcome=(success|lookup-failed|transport-failed|response-status-1|"
    rb"response-status-minus-1|tlv-missing|tlv-duplicate|tlv-malformed|"
    rb"enum-invalid) attempts=(0|[1-7]) nas_serving_observation=([01]) "
    rb"nas_legacy_registration_one=([01])"
)
LEGACY_NAS_SERVING_FAILURE_OUTCOMES = frozenset(
    {
        "transport-failed",
        "response-status-1",
        "response-status-minus-1",
        "tlv-missing",
        "tlv-duplicate",
        "tlv-malformed",
        "enum-invalid",
    }
)
NAS_BEGIN_RE = re.compile(
    rb"bootstrap_nas subscription=([01]) full=([01])"
)
NAS_LOOKUP_FAILED_RE = re.compile(
    rb"bootstrap domain=nas lookup_failed errno=([^ ]+)"
)
NAS_TRANSPORT_FAILED_RE = re.compile(
    rb"bootstrap domain=([^ ]+) message=0x([^ ]+) "
    rb"transport_failed errno=([^ ]+)"
)
NAS_RESPONSE_RE = re.compile(
    rb"bootstrap domain=([^ ]+) message=0x([^ ]+) "
    rb"status=([^ ]+) qmi_error=([^ ]+) bytes=([^ ]+)"
)
NAS_FULL_SEQUENCE = (
    (b"nas-serving", b"0034", "serving", True),
    (b"nas-signal", b"006c", "signal", True),
    (b"nas-event", b"0002", "event", True),
    (b"nas-system-info", b"0070", "system-info", True),
    (b"nas-indications", b"0003", "indications", True),
    (b"nas-dual-standby", b"0075", "dual-standby", True),
    (b"nas-query-cc", b"00cc", "query-cc", True),
    (b"nas-query-4d", b"004d", "query-4d", True),
    (b"nas-query-ac", b"00ac", None, False),
    (b"nas-query-31", b"0031", None, False),
    (b"nas-query-43a", b"0043", None, False),
    (b"nas-query-43b", b"0043", None, False),
    (b"nas-query-150", b"0150", "query-150", True),
    (b"nas-query-7e", b"007e", "query-7e", True),
    (b"nas-query-7c", b"007c", "query-7c", True),
)
NAS_PRIMARY_FAILURE_PHASES = frozenset(
    {
        "bind-open",
        "bind",
        *(
            phase
            for _domain, _message, phase, required in NAS_FULL_SEQUENCE
            if required and phase is not None
        ),
    }
)
NAS_PRIMARY_FAILURE_OUTCOMES = frozenset(
    {
        "lookup-failed",
        "transport-failed",
        "response-status-1",
        "response-status-minus-1",
    }
)
NAS_PRIMARY_FAILURE_QMI_ERROR_CLASSES = frozenset(
    {
        "no-effect",
        "unsupported-command",
        "request-invalid",
        "state-unavailable",
        "other",
    }
)
NAS_QMI_ERROR_NO_EFFECT = frozenset({26})
NAS_QMI_ERROR_UNSUPPORTED_COMMAND = frozenset({25, 71, 94})
NAS_QMI_ERROR_REQUEST_INVALID_DETAILS = {
    1: "malformed-message",
    17: "missing-argument",
    19: "argument-too-long",
    45: "invalid-data-format",
    48: "invalid-argument",
    70: "invalid-operation",
}
NAS_QMI_ERROR_REQUEST_INVALID = frozenset(
    NAS_QMI_ERROR_REQUEST_INVALID_DETAILS
)
NAS_PRIMARY_FAILURE_QMI_ERROR_DETAILS = frozenset(
    NAS_QMI_ERROR_REQUEST_INVALID_DETAILS.values()
)
NAS_QMI_ERROR_STATE_UNAVAILABLE = frozenset(
    {23, 52, 53, 68, 74, 90, 93, 95, 116, 117, 118}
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

V9_OUTPUT_ORDER = tuple(
    name
    for name in OUTPUT_ORDER
    if name not in {"imsa_ready", "imsa_timeout", "imsa_final_status_success"}
)
V9_OUTPUT_ORDER = (
    *V9_OUTPUT_ORDER[:17],
    "imsa_final_paired_strategy",
    "imsa_final_quiet_strategy",
    "imsa_final_entry",
    "imsa_final_slot_start_records",
    "imsa_final_slot_post_records",
    "imsa_final_slots_completed",
    "ims_wds_final_window_drains",
    "imsa_final_registration_requests",
    "imsa_final_voice_requests",
    "imsa_final_ready_samples",
    "imsa_final_window_status",
    "imsa_final_completion_code",
    "imsa_final_transaction_delta",
    "imsa_final_terminal",
    *V9_OUTPUT_ORDER[17:],
)
V9_OUTPUT_ORDER = (
    *V9_OUTPUT_ORDER[:-3],
    "legacy_nas_terminal",
    "nas_serving_observation_success",
    "nas_legacy_registration_one",
    *V9_OUTPUT_ORDER[-3:],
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
QMI_CELLULAR_DONE_FIXED_KEYS = (
    *QMI_CELLULAR_DONE_KEYS[: QMI_CELLULAR_DONE_KEYS.index("nas")],
    "nas_serving_observation",
    "nas_legacy_registration_one",
    *QMI_CELLULAR_DONE_KEYS[QMI_CELLULAR_DONE_KEYS.index("nas") + 1 :],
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
    FINAL_OBSERVATION_STRATEGY_CONTRACT = "final_observation_strategy_contract"
    IMSA_FINAL_ENTRY_CONTRACT = "imsa_final_entry_contract"
    IMSA_FINAL_SLOT_CONTRACT = "imsa_final_slot_contract"
    IMSA_FINAL_TERMINAL_CONTRACT = "imsa_final_terminal_contract"
    IMSA_FINAL_INVALID_SHAPE = "imsa_final_invalid_shape"
    IMSA_FINAL_INVALID_ORDER = "imsa_final_invalid_order"
    IMSA_FINAL_OBSERVATION_INVALID = "imsa_final_observation_invalid"
    NAS_PRIMARY_PROJECTION_INVALID = "nas_primary_projection_invalid"
    LEGACY_NAS_TERMINAL_SHAPE = "legacy_nas_terminal_shape"
    LEGACY_NAS_TERMINAL_ORDER = "legacy_nas_terminal_order"
    LEGACY_NAS_TERMINAL_CONTRACT = "legacy_nas_terminal_contract"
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
        final_age_3s_bucket: str | None = None,
        final_progress: tuple[str, int, int, int, int, int] | None = None,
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
        if final_age_3s_bucket is not None:
            if final_age_3s_bucket not in {
                "absent", "0", "1", "2", "3", "4", "5", "6", "7",
                "8", "9", "10", "11", "12", "13", "14", "15",
                "16plus",
            }:
                raise TypeError("ContinuityError final age is outside its closed domain")
            self.detail += f" final_age_3s_bucket={final_age_3s_bucket}"
        if final_progress is not None:
            (
                strategy,
                slots_completed,
                wds_drains,
                registration_requests,
                voice_requests,
                final_window_status,
            ) = final_progress
            if strategy not in FINAL_OBSERVATION_STRATEGIES or any(
                value < 0 or value > 1000
                for value in (
                    slots_completed,
                    wds_drains,
                    registration_requests,
                    voice_requests,
                    final_window_status,
                )
            ):
                raise TypeError("ContinuityError final progress is outside its closed bound")
            self.detail += (
                f" strategy={strategy} slots_completed={slots_completed} "
                f"wds_drains={wds_drains} "
                f"imsa_registration_requests={registration_requests} "
                f"imsa_voice_requests={voice_requests} "
                f"final_window_status={final_window_status}"
            )
        super().__init__(ErrorCode.IMS_WDS_CONTINUITY_INVALID)


class FinalObservationError(ReduceError):
    """One closed fixed-window execution failure, never raw timing or errno."""

    def __init__(
        self,
        strategy: str,
        slot: int,
        boundary: str,
        reason: str,
        failed_check: str,
        final_window_status: int,
        slots_completed: int,
        wds_drains: int,
        registration_requests: int,
        voice_requests: int,
        ims_wds_next_transaction: int,
        final_age_3s_bucket: str,
        nas_primary_failure_phase: str | None = None,
        nas_primary_failure_outcome: str | None = None,
        nas_primary_failure_qmi_error_class: str | None = None,
        nas_primary_failure_qmi_error_detail: str | None = None,
        post_nas_failure_phase: str | None = None,
        post_nas_failure_outcome: str | None = None,
        post_nas_attempts: int | None = None,
    ) -> None:
        if strategy not in FINAL_OBSERVATION_STRATEGIES:
            raise TypeError("FinalObservationError strategy is not closed")
        if slot < -1 or slot > 16 or boundary not in {
            "entry", "slot-start", "slot-post-subslots", "window-end"
        }:
            raise TypeError("FinalObservationError boundary is not closed")
        if reason not in {
            "prerequisite", "clock", "deadline", "wds-drain",
            "wds-continuity", "imsa-drain", "registration-query",
            "voice-query", "transaction", "observer",
        }:
            raise TypeError("FinalObservationError reason is not closed")
        if failed_check not in FINAL_OBSERVATION_FAILED_CHECKS:
            raise TypeError("FinalObservationError failed check is not closed")
        if failed_check == "bootstrap-init-nas-primary":
            if (
                nas_primary_failure_phase not in NAS_PRIMARY_FAILURE_PHASES
                or nas_primary_failure_outcome
                not in NAS_PRIMARY_FAILURE_OUTCOMES
            ):
                raise TypeError(
                    "FinalObservationError NAS projection is not closed"
                )
            if nas_primary_failure_outcome == "response-status-1":
                if (
                    nas_primary_failure_qmi_error_class
                    not in NAS_PRIMARY_FAILURE_QMI_ERROR_CLASSES
                ):
                    raise TypeError(
                        "FinalObservationError NAS QMI error class is not closed"
                    )
                if nas_primary_failure_qmi_error_class == "request-invalid":
                    if (
                        nas_primary_failure_qmi_error_detail
                        not in NAS_PRIMARY_FAILURE_QMI_ERROR_DETAILS
                    ):
                        raise TypeError(
                            "FinalObservationError NAS QMI error detail is not closed"
                        )
                elif nas_primary_failure_qmi_error_detail is not None:
                    raise TypeError(
                        "FinalObservationError NAS QMI error detail has no matching class"
                    )
            elif (
                nas_primary_failure_qmi_error_class is not None
                or nas_primary_failure_qmi_error_detail is not None
            ):
                raise TypeError(
                    "FinalObservationError NAS QMI projection has no matching outcome"
                )
        elif (
            nas_primary_failure_phase is not None
            or nas_primary_failure_outcome is not None
            or nas_primary_failure_qmi_error_class is not None
            or nas_primary_failure_qmi_error_detail is not None
        ):
            raise TypeError(
                "FinalObservationError NAS projection has no matching check"
            )
        if failed_check == "post-nas-health":
            if (
                post_nas_failure_phase is None
                or post_nas_failure_outcome is None
                or type(post_nas_attempts) is not int
                or not _legacy_nas_terminal_valid(
                    post_nas_failure_phase,
                    post_nas_failure_outcome,
                    post_nas_attempts,
                    1,
                    0,
                )
            ):
                raise TypeError(
                    "FinalObservationError post-NAS projection is not closed"
                )
        elif (
            post_nas_failure_phase is not None
            or post_nas_failure_outcome is not None
            or post_nas_attempts is not None
        ):
            raise TypeError(
                "FinalObservationError post-NAS projection has no matching check"
            )
        if final_window_status not in {1, 2} or any(
            value < 0 or value > 65535
            for value in (
                slots_completed,
                wds_drains,
                registration_requests,
                voice_requests,
                ims_wds_next_transaction,
            )
        ):
            raise TypeError("FinalObservationError counters are outside their closed bound")
        if final_age_3s_bucket not in {
            "absent", "0", "1", "2", "3", "4", "5", "6", "7",
            "8", "9", "10", "11", "12", "13", "14", "15",
            "16plus",
        }:
            raise TypeError("FinalObservationError final age is not closed")
        self.detail = (
            f"strategy={strategy} slot={slot} boundary={boundary} "
            f"reason={reason} failed_check={failed_check} "
            f"final_window_status={final_window_status} "
            f"slots_completed={slots_completed} wds_drains={wds_drains} "
            f"imsa_registration_requests={registration_requests} "
            f"imsa_voice_requests={voice_requests} "
            f"ims_wds_next_transaction={ims_wds_next_transaction} "
            f"final_age_3s_bucket={final_age_3s_bucket}"
        )
        if failed_check == "bootstrap-init-nas-primary":
            self.detail += (
                f" nas_primary_failure_phase={nas_primary_failure_phase} "
                f"nas_primary_failure_outcome={nas_primary_failure_outcome}"
            )
            if nas_primary_failure_qmi_error_class is not None:
                self.detail += (
                    " nas_primary_failure_qmi_error_class="
                    f"{nas_primary_failure_qmi_error_class}"
                )
            if nas_primary_failure_qmi_error_detail is not None:
                self.detail += (
                    " nas_primary_failure_qmi_error_detail="
                    f"{nas_primary_failure_qmi_error_detail}"
                )
        if failed_check == "post-nas-health":
            self.detail += (
                f" post_nas_failure_phase={post_nas_failure_phase} "
                f"post_nas_failure_outcome={post_nas_failure_outcome} "
                f"post_nas_attempts={post_nas_attempts}"
            )
        super().__init__(ErrorCode.IMSA_FINAL_OBSERVATION_INVALID)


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
        "cm": frozenset(
            {
                "pdn-inactivity-timer",
                "protocol-timeout",
                "client-end",
                "regular-deactivation",
                "explicit-deactivation",
                "radio-mobility",
                "other",
            }
        ),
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


def _final_age_reachable(
    status: str, slot: int, boundary: str, final_age_3s_bucket: str
) -> bool:
    """Join first non-CONNECTED consumption to its scheduled RX boundary."""
    if status not in NONCONNECTED_STATUS_CLASSES:
        return final_age_3s_bucket == "absent"
    if boundary == "entry":
        return slot == -1 and final_age_3s_bucket == "absent"
    if boundary in {"slot-start", "slot-post-subslots"}:
        return 0 <= slot < 16 and final_age_3s_bucket == str(slot)
    return (
        boundary == "window-end"
        and slot == 16
        and final_age_3s_bucket == "16plus"
    )


def _final_continuity_has_semantic_failure(
    status: str, flags: tuple[int, ...]
) -> bool:
    """Exclude a final-window receive failure presented as bearer poison."""
    reconfiguration, wrong_family, _recovered, _connected, malformed, _drain = flags
    if status == "connected":
        return bool(reconfiguration or wrong_family or malformed)
    if status == "none":
        return malformed == 1
    return status in NONCONNECTED_STATUS_CLASSES


def _final_wds_failure_progress(
    strategy: str, slot: int, boundary: str
) -> tuple[int, int, int, int] | None:
    """Return slots, drains, registration, and voice before a failed drain."""
    paired = strategy == "paired-imsa-16x3s"
    if boundary == "entry" and slot == -1:
        return (0, 0, 0, 0)
    if boundary == "slot-start" and 1 <= slot < 16:
        requests = slot if paired else 0
        return (slot, 2 * slot, requests, requests)
    if boundary == "slot-post-subslots" and 0 <= slot < 16:
        requests = slot + 1 if paired else 0
        return (slot, 2 * slot + 1, requests, requests)
    if boundary == "window-end" and slot == 16:
        requests = 16 if paired else 0
        return (16, 32, requests, requests)
    return None


def _canonical_decimal(raw: bytes, maximum: int) -> int | None:
    if (
        len(raw) > len(str(maximum))
        or re.fullmatch(rb"0|[1-9][0-9]*", raw) is None
    ):
        return None
    value = int(raw)
    return value if value <= maximum else None


def _canonical_signed_decimal(
    raw: bytes, minimum: int, maximum: int
) -> int | None:
    if (
        len(raw) > max(len(str(minimum)), len(str(maximum)))
        or re.fullmatch(rb"0|[1-9][0-9]*|-[1-9][0-9]*", raw) is None
    ):
        return None
    value = int(raw)
    return value if minimum <= value <= maximum else None


def _nas_qmi_error_class(qmi_error: int) -> str:
    """Collapse one nonzero QMI error into the admitted closed vocabulary."""
    if type(qmi_error) is not int or not 1 <= qmi_error <= 65535:
        raise ValueError("NAS QMI error is outside the nonzero u16 domain")
    if qmi_error in NAS_QMI_ERROR_NO_EFFECT:
        return "no-effect"
    if qmi_error in NAS_QMI_ERROR_UNSUPPORTED_COMMAND:
        return "unsupported-command"
    if qmi_error in NAS_QMI_ERROR_REQUEST_INVALID:
        return "request-invalid"
    if qmi_error in NAS_QMI_ERROR_STATE_UNAVAILABLE:
        return "state-unavailable"
    return "other"


def _nas_qmi_error_detail(qmi_error: int) -> str | None:
    """Retain one closed detail only for a request-invalid QMI error."""
    qmi_error_class = _nas_qmi_error_class(qmi_error)
    if qmi_error_class != "request-invalid":
        return None
    return NAS_QMI_ERROR_REQUEST_INVALID_DETAILS[qmi_error]


def _nas_line_body(line: bytes) -> bytes | None:
    """Remove exactly one producer line ending, never a permissive rstrip."""
    if line.endswith(b"\r\n"):
        body = line[:-2]
    elif line.endswith(b"\n"):
        body = line[:-1]
    else:
        return None
    if b"\r" in body or b"\n" in body:
        return None
    return body


def _legacy_nas_terminal_valid(
    phase: str,
    outcome: str,
    attempts: int,
    nas_serving_observation: int,
    nas_legacy_registration_one: int,
) -> bool:
    """Accept only states constructible by the native terminal classifier."""
    if outcome == "success":
        return (
            phase == "serving"
            and 1 <= attempts <= 7
            and nas_serving_observation == 0
            and nas_legacy_registration_one in {0, 1}
        )
    if nas_serving_observation != 1 or nas_legacy_registration_one != 0:
        return False
    if phase == "open":
        return outcome == "lookup-failed" and attempts == 0
    if phase == "bind":
        return (
            outcome
            in {
                "transport-failed",
                "response-status-1",
                "response-status-minus-1",
            }
            and attempts == 0
        )
    return (
        phase == "serving"
        and outcome in LEGACY_NAS_SERVING_FAILURE_OUTCOMES
        and 1 <= attempts <= 7
    )


class LegacyNasTerminalProjection:
    """Retain one closed legacy-NAS health result and one informational bit."""

    # @ref LLP 0157#17b-phone-call — legacy NAS registration is informational;
    # only a single well-formed terminal serving exchange is a health gate.
    def __init__(self) -> None:
        self.terminal: tuple[str, str, int, int, int] | None = None

    def consume(self, line: bytes) -> None:
        if self.terminal is not None:
            raise ReduceError(ErrorCode.LEGACY_NAS_TERMINAL_ORDER)
        body = _nas_line_body(line)
        match = (
            LEGACY_NAS_TERMINAL_RE.fullmatch(body)
            if body is not None
            else None
        )
        if match is None:
            raise ReduceError(ErrorCode.LEGACY_NAS_TERMINAL_SHAPE)
        phase, outcome = (
            match.group(index).decode("ascii") for index in (1, 2)
        )
        attempts, observation, registration_one = (
            int(match.group(index)) for index in (3, 4, 5)
        )
        if not _legacy_nas_terminal_valid(
            phase, outcome, attempts, observation, registration_one
        ):
            raise ReduceError(ErrorCode.LEGACY_NAS_TERMINAL_SHAPE)
        self.terminal = (
            phase,
            outcome,
            attempts,
            observation,
            registration_one,
        )

    def require_health_success(self) -> tuple[int, int]:
        if self.terminal is None or self.terminal[1] != "success":
            raise ReduceError(ErrorCode.LEGACY_NAS_TERMINAL_CONTRACT)
        return self.terminal[3], self.terminal[4]

    def final_projection(
        self, failed_check: str, reason: str
    ) -> tuple[str, str, int] | None:
        dms_index = FINAL_OBSERVATION_FAILED_CHECKS.index(
            "uim-data-plane-dms"
        )
        health_index = FINAL_OBSERVATION_FAILED_CHECKS.index(
            "post-nas-health"
        )
        failed_index = FINAL_OBSERVATION_FAILED_CHECKS.index(failed_check)
        if reason == "prerequisite" and failed_index < dms_index:
            return None
        if reason == "prerequisite" and failed_index == dms_index:
            if self.terminal is not None:
                raise ReduceError(ErrorCode.LEGACY_NAS_TERMINAL_CONTRACT)
            return None
        if reason == "prerequisite" and failed_index < health_index:
            if self.terminal is None:
                raise ReduceError(ErrorCode.LEGACY_NAS_TERMINAL_CONTRACT)
            return None
        if reason == "prerequisite" and failed_index == health_index:
            if self.terminal is None or self.terminal[1] == "success":
                raise ReduceError(ErrorCode.LEGACY_NAS_TERMINAL_CONTRACT)
            return self.terminal[0], self.terminal[1], self.terminal[2]
        self.require_health_success()
        return None


class NasPrimaryProjection:
    """Validate the fixed NAS bootstrap and retain one closed primary cause."""

    # @ref LLP 0157#17b-phone-call — derive one first-required NAS failure and
    # its closed QMI-error class/detail without retaining the raw code or
    # identity.
    def __init__(self) -> None:
        self.state = "before-primary-bind"
        self.started = False
        self.primary_bind_success: bool | None = None
        self.secondary_bind_success: bool | None = None
        self.secondary_failure = False
        self.full_index = 0
        self.primary_failure: (
            tuple[str, str, str | None, str | None] | None
        ) = None

    @staticmethod
    def _invalid() -> None:
        raise ReduceError(ErrorCode.NAS_PRIMARY_PROJECTION_INVALID)

    @staticmethod
    def _request_result(
        body: bytes,
    ) -> tuple[bytes, bytes, str | None, str | None, str | None] | None:
        transport = NAS_TRANSPORT_FAILED_RE.fullmatch(body)
        if transport is not None:
            errno_value = _canonical_signed_decimal(
                transport.group(3), INT32_MIN, INT32_MAX
            )
            if errno_value is None:
                NasPrimaryProjection._invalid()
            return (
                transport.group(1),
                transport.group(2),
                "transport-failed",
                None,
                None,
            )

        response = NAS_RESPONSE_RE.fullmatch(body)
        if response is None:
            return None
        status = response.group(3)
        qmi_error = _canonical_decimal(response.group(4), 65535)
        response_bytes = _canonical_decimal(response.group(5), 1024)
        if (
            status not in {b"-1", b"0", b"1"}
            or qmi_error is None
            or response_bytes is None
            or (status == b"0" and qmi_error != 0)
            or (status == b"1" and qmi_error == 0)
        ):
            NasPrimaryProjection._invalid()
        outcome = {
            b"-1": "response-status-minus-1",
            b"0": None,
            b"1": "response-status-1",
        }[status]
        qmi_error_class = (
            _nas_qmi_error_class(qmi_error) if status == b"1" else None
        )
        qmi_error_detail = (
            _nas_qmi_error_detail(qmi_error) if status == b"1" else None
        )
        return (
            response.group(1),
            response.group(2),
            outcome,
            qmi_error_class,
            qmi_error_detail,
        )

    def _latch_primary(
        self,
        phase: str,
        outcome: str | None,
        qmi_error_class: str | None = None,
        qmi_error_detail: str | None = None,
    ) -> None:
        if outcome == "response-status-1":
            if qmi_error_class not in NAS_PRIMARY_FAILURE_QMI_ERROR_CLASSES:
                self._invalid()
            if qmi_error_class == "request-invalid":
                if qmi_error_detail not in NAS_PRIMARY_FAILURE_QMI_ERROR_DETAILS:
                    self._invalid()
            elif qmi_error_detail is not None:
                self._invalid()
        elif qmi_error_class is not None or qmi_error_detail is not None:
            self._invalid()
        if outcome is not None and self.primary_failure is None:
            self.primary_failure = (
                phase,
                outcome,
                qmi_error_class,
                qmi_error_detail,
            )

    def _latch_secondary(self, outcome: str | None) -> None:
        if outcome is not None:
            self.secondary_failure = True

    def _after_secondary_bind(self) -> None:
        if self.primary_bind_success:
            self.state = "before-primary-full"
        elif self.secondary_bind_success:
            self.state = "before-secondary-full"
        else:
            self.state = "settled"

    def _consume_bind_open(
        self,
        body: bytes,
        subscription: int,
        next_result_state: str,
    ) -> None:
        lookup = NAS_LOOKUP_FAILED_RE.fullmatch(body)
        if lookup is not None:
            if _canonical_signed_decimal(
                lookup.group(1), INT32_MIN, INT32_MAX
            ) is None:
                self._invalid()
            if subscription == 0:
                self.primary_bind_success = False
                self._latch_primary("bind-open", "lookup-failed")
                self.state = "before-secondary-bind"
            else:
                self.secondary_bind_success = False
                self._latch_secondary("lookup-failed")
                self._after_secondary_bind()
            return

        begin = NAS_BEGIN_RE.fullmatch(body)
        if (
            begin is None
            or int(begin.group(1)) != subscription
            or begin.group(2) != b"0"
        ):
            self._invalid()
        self.state = next_result_state

    def _consume_bind_result(self, body: bytes, subscription: int) -> None:
        result = self._request_result(body)
        if (
            result is None
            or result[0] != b"nas-bind"
            or result[1] != b"0045"
        ):
            self._invalid()
        success = result[2] is None
        if subscription == 0:
            self.primary_bind_success = success
            self._latch_primary("bind", result[2], result[3], result[4])
            self.state = "before-secondary-bind"
        else:
            self.secondary_bind_success = success
            self._latch_secondary(result[2])
            self._after_secondary_bind()

    def _consume_full_begin(self, body: bytes, subscription: int) -> None:
        begin = NAS_BEGIN_RE.fullmatch(body)
        if (
            begin is None
            or int(begin.group(1)) != subscription
            or begin.group(2) != b"1"
        ):
            self._invalid()
        self.full_index = 0
        self.state = (
            "primary-full-result"
            if subscription == 0
            else "secondary-full-result"
        )

    def _consume_full_result(self, body: bytes, subscription: int) -> None:
        if self.full_index >= len(NAS_FULL_SEQUENCE):
            self._invalid()
        domain, message, phase, required = NAS_FULL_SEQUENCE[self.full_index]
        result = self._request_result(body)
        if result is None or result[0] != domain or result[1] != message:
            self._invalid()
        if subscription == 0 and required and phase is not None:
            self._latch_primary(
                phase, result[2], result[3], result[4]
            )
        elif subscription == 1 and required:
            self._latch_secondary(result[2])
        self.full_index += 1
        if self.full_index != len(NAS_FULL_SEQUENCE):
            return
        if subscription == 0 and self.secondary_bind_success:
            self.state = "before-secondary-full"
        else:
            self.state = "settled"

    def consume(self, line: bytes) -> None:
        if not line.startswith((b"bootstrap_nas", b"bootstrap domain=nas")):
            return
        self.started = True
        body = _nas_line_body(line)
        if body is None:
            self._invalid()
        if self.state == "before-primary-bind":
            self._consume_bind_open(body, 0, "primary-bind-result")
        elif self.state == "primary-bind-result":
            self._consume_bind_result(body, 0)
        elif self.state == "before-secondary-bind":
            self._consume_bind_open(body, 1, "secondary-bind-result")
        elif self.state == "secondary-bind-result":
            self._consume_bind_result(body, 1)
        elif self.state == "before-primary-full":
            self._consume_full_begin(body, 0)
        elif self.state == "primary-full-result":
            self._consume_full_result(body, 0)
        elif self.state == "before-secondary-full":
            self._consume_full_begin(body, 1)
        elif self.state == "secondary-full-result":
            self._consume_full_result(body, 1)
        else:
            self._invalid()

    def _require_settled(self, require_started: bool) -> None:
        if (require_started and not self.started) or (
            self.started and self.state != "settled"
        ):
            self._invalid()

    def require_settled(self, require_started: bool) -> None:
        self._require_settled(require_started)

    def require_success(self, require_started: bool) -> None:
        self._require_settled(require_started)
        if self.primary_failure is not None or self.secondary_failure:
            self._invalid()

    def final_projection(
        self,
        failed_check: str,
        reason: str,
        require_started: bool,
    ) -> tuple[str, str, str | None, str | None] | None:
        self._require_settled(require_started)
        primary_index = FINAL_OBSERVATION_FAILED_CHECKS.index(
            "bootstrap-init-nas-primary"
        )
        secondary_index = FINAL_OBSERVATION_FAILED_CHECKS.index(
            "bootstrap-init-nas-secondary"
        )
        failed_index = FINAL_OBSERVATION_FAILED_CHECKS.index(failed_check)
        if failed_index < primary_index and reason == "prerequisite":
            return None
        if failed_index == primary_index:
            if self.primary_failure is None:
                self._invalid()
            return self.primary_failure
        if failed_index == secondary_index:
            if self.primary_failure is not None or not self.secondary_failure:
                self._invalid()
            return None
        if self.primary_failure is not None or self.secondary_failure:
            self._invalid()
        return None


def reduce_stream(
    source: BinaryIO,
    expected_experiment: str | None = None,
    expected_strategy: str | None = None,
    expected_host_contract: str | None = None,
) -> bytes:
    # @ref LLP 0157#17b-phone-call — an unattended native diagnostic may
    # retain only bounded registration/control facts and never raw QMI bodies.
    if expected_experiment is not None and expected_experiment not in EXPERIMENT_SCHEDULES:
        raise ReduceError(ErrorCode.EXPERIMENT_CONTRACT)
    fixed_window = expected_strategy is not None
    if fixed_window and expected_experiment != FINAL_OBSERVATION_EXPERIMENT:
        raise ReduceError(ErrorCode.EXPERIMENT_CONTRACT)
    if fixed_window and expected_strategy not in FINAL_OBSERVATION_STRATEGIES:
        raise ReduceError(ErrorCode.FINAL_OBSERVATION_STRATEGY_CONTRACT)
    if (
        expected_host_contract is not None
        and expected_host_contract != HOST_REDUCTION_CONTRACT
    ):
        raise ReduceError(ErrorCode.NAS_PRIMARY_PROJECTION_INVALID)
    require_nas_projection = expected_host_contract == HOST_REDUCTION_CONTRACT
    strategy_contract = (
        FINAL_OBSERVATION_STRATEGIES[expected_strategy]
        if expected_strategy is not None
        else None
    )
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
    output_order = V9_OUTPUT_ORDER if fixed_window else OUTPUT_ORDER
    counts = {name: 0 for name in output_order}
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
    pre_registration_present_count = 0
    pre_registration_observed = False
    final_registration_present = False
    final_window_state = "before-entry"
    final_window_slot = 0
    final_window_wds_drains = 0
    final_window_registration_requests = 0
    final_window_voice_requests = 0
    final_window_ready_samples = 0
    pending_registration_ready = False
    pending_final_query_deadline_possible = False
    pending_final_continuity: dict[str, object] | None = None
    nas_projection = NasPrimaryProjection()
    legacy_nas_projection = LegacyNasTerminalProjection()
    legacy_nas_prefix_snapshot: tuple[object, ...] | None = None
    legacy_nas_prefix_joined = False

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

    def fixed_window_prefix_complete() -> bool:
        return (
            fixed_window
            and qmi_started
            and diagnostic_mode_seen
            and ims_owner_connection_seen
            and owner_full_prefix_complete()
            and next_pre_attempt == 60
            and counts["imsa_pre_samples"] == 60
            and counts["imsa_pre_registration_max"] == 0
            and counts["imsa_query_failures"] == 0
            and pre_registration_present_count == 60
            and not pre_registration_observed
            and next_dfs_query == 0
            and not final_started
            and not final_terminal_seen
            and not cellular_done_seen
            and not call_done_seen
        )

    def owner_ready_prefix_complete() -> bool:
        return (
            fixed_window
            and qmi_started
            and diagnostic_mode_seen
            and ims_owner_connection_seen
            and owner_pre_dfs_schedule_complete()
            and ims_owner_ready_seen
            and settings_seen == bool(expected_wds_settings)
        )

    def pre_records_accounted() -> bool:
        return (
            counts["imsa_pre_samples"] + counts["imsa_query_failures"]
            == next_pre_attempt
        )

    def fixed_window_pre_final_context() -> bool:
        """Close the broad producer state allowed at the query-NAS return."""
        return (
            fixed_window
            and qmi_started
            and diagnostic_mode_seen
            and not final_started
            and not final_terminal_seen
            and not cellular_done_seen
            and not call_done_seen
            and final_window_state == "before-entry"
            and final_window_slot == 0
            and final_window_wds_drains == 0
            and final_window_registration_requests == 0
            and final_window_voice_requests == 0
            and final_window_ready_samples == 0
            and next_registration_attempt == 0
            and next_voice_attempt == 0
            and pending_voice_attempt is None
            and not final_registration_present
            and not pending_registration_ready
            and not pending_final_query_deadline_possible
            and pending_final_continuity is None
            and pre_records_accounted()
            and counts["voice_dial_records"] == 0
            and counts["voice_dial_disabled_records"] == 0
            and counts["qmi_cellular_done"] == 0
            and counts["qmi_call_done"] == 0
            and counts["payload_done"] == 0
            and counts["payload_fail_fast"] == 0
            and (
                fixed_window_settled_prefix()
                or (
                    ims_owner_connection_seen
                    and not ims_owner_immediate_settings_seen
                    and not ims_owner_ready_seen
                    and not settings_seen
                    and not wds_ready_seen
                    and dfs_phase_index == 0
                    and not ims_owner_post_dfs_settings_seen
                    and not ims_owner_post_dfs_link_configured_seen
                    and next_pre_attempt == 0
                    and next_dfs_query == 0
                )
            )
        )

    def fixed_window_prefix_state() -> tuple[object, ...]:
        """Freeze every recognized state value that predates final entry."""
        return (
            tuple(counts.items()),
            dfs_phase_index,
            next_dfs_query,
            next_pre_attempt,
            next_registration_attempt,
            next_voice_attempt,
            pending_voice_attempt,
            qmi_started,
            diagnostic_mode_seen,
            ims_owner_connection_seen,
            ims_owner_immediate_settings_seen,
            ims_owner_settings_deferred_seen,
            ims_owner_ready_seen,
            settings_seen,
            ims_owner_post_dfs_settings_seen,
            ims_owner_post_dfs_link_configured_seen,
            wds_ready_seen,
            pre_closed,
            final_started,
            final_terminal_seen,
            cellular_done_seen,
            call_done_seen,
            pre_registration_present,
            pre_registration_present_count,
            pre_registration_observed,
            final_registration_present,
            final_window_state,
            final_window_slot,
            final_window_wds_drains,
            final_window_registration_requests,
            final_window_voice_requests,
            final_window_ready_samples,
            pending_registration_ready,
            pending_final_query_deadline_possible,
            (
                nas_projection.state,
                nas_projection.started,
                nas_projection.primary_bind_success,
                nas_projection.secondary_bind_success,
                nas_projection.secondary_failure,
                nas_projection.full_index,
                nas_projection.primary_failure,
            ),
        )

    def require_legacy_nas_prefix_join() -> None:
        """Join the query terminal to the first fixed-window boundary."""
        nonlocal legacy_nas_prefix_joined
        if legacy_nas_prefix_snapshot is None or legacy_nas_prefix_joined:
            return
        if fixed_window_prefix_state() != legacy_nas_prefix_snapshot:
            raise ReduceError(ErrorCode.LEGACY_NAS_TERMINAL_ORDER)
        legacy_nas_prefix_joined = True

    def fixed_window_settled_prefix() -> bool:
        """Recognize a producer terminal before the fixed-window entry gate."""
        if (
            not fixed_window
            or not qmi_started
            or not diagnostic_mode_seen
            or final_started
            or final_terminal_seen
            or cellular_done_seen
            or call_done_seen
            or not pre_records_accounted()
        ):
            return False
        if next_pre_attempt != 0:
            if not owner_full_prefix_complete():
                return False
            if pre_registration_observed:
                return pre_closed and 1 <= next_pre_attempt <= 60
            return next_pre_attempt == 60 and next_dfs_query == 0
        if next_dfs_query != 0:
            return False
        if (
            ims_owner_post_dfs_settings_seen
            or ims_owner_post_dfs_link_configured_seen
        ):
            # The sole-owner producer prints the two success records
            # back-to-back and then necessarily enters the pre loop.
            return False
        if dfs_phase_index != 0:
            return (
                owner_ready_prefix_complete()
                and wds_ready_seen
                and dfs_phase_index <= len(DFS_PHASE_ORDER)
            )
        if wds_ready_seen:
            return owner_ready_prefix_complete()
        if ims_owner_ready_seen:
            return owner_ready_prefix_complete()
        if (
            ims_owner_connection_seen
            or ims_owner_immediate_settings_seen
            or ims_owner_settings_deferred_seen
        ):
            return False
        return True

    def fixed_window_prerequisite_order_ok(
        failed_check: str, ims_wds_next_transaction: int
    ) -> bool:
        common_checks = frozenset(FINAL_OBSERVATION_FAILED_CHECKS[2:34])
        owner_blockers = {
            "bootstrap-init-dsd-secondary",
            "bootstrap-init-dsd-primary",
            "uim-data-plane-dpm",
            "uim-data-plane-wda",
            "uim-data-plane-ipa",
            "uim-data-plane-dms",
            "ims-owner-dfs-dsd-secondary-rebind",
            "ims-owner-dfs-admin-wds",
            "ims-owner-dfs-dsd-primary-rebind",
            "ims-owner-dfs-dsd-ims",
            "ims-owner-dfs-control",
        }
        full_prefix_checks = {
            "post-general-wds",
            "post-nas-health",
            "entry-imsa-fd",
            "entry-ims-wds-fd",
            "entry-imsa-transaction-not-63",
            "entry-ims-wds-transaction-not-8",
            "entry-observer-unseen",
            "entry-observer-transition",
            "entry-observer-malformed",
            "entry-observer-reconfiguration",
            "entry-observer-wrong-family",
            "entry-observer-failed",
            "entry-observer-not-current",
        }
        no_post_or_pre = (
            not ims_owner_post_dfs_settings_seen
            and not ims_owner_post_dfs_link_configured_seen
            and next_pre_attempt == 0
            and next_dfs_query == 0
        )
        if failed_check in common_checks:
            if (
                not fixed_window_settled_prefix()
                and not legacy_nas_prefix_joined
            ):
                return False
            if failed_check in owner_blockers:
                return (
                    not ims_owner_connection_seen
                    and ims_wds_next_transaction == 0
                )
            if failed_check == "ims-owner-dfs-wds":
                if ims_owner_ready_seen:
                    return False
            if next_pre_attempt != 0:
                return ims_wds_next_transaction == 8
            if dfs_phase_index == len(DFS_PHASE_ORDER):
                return ims_wds_next_transaction in {7, 8}
            if ims_owner_connection_seen:
                return ims_wds_next_transaction == 7
            return 0 <= ims_wds_next_transaction <= 7
        if failed_check == "ims-owner-dfs-qos-invariant":
            # run_wds_ims cannot return success while its QoS out-parameter
            # remains failed, so this header token has no live producer path.
            return False
        if failed_check in {
            "ims-owner-dfs-link-observer",
            "ims-owner-dfs-wds-policy",
        }:
            return (
                owner_ready_prefix_complete()
                and not wds_ready_seen
                and dfs_phase_index == 0
                and no_post_or_pre
                and ims_wds_next_transaction == 7
            )
        if failed_check == "ims-owner-dfs-ipa-filter":
            return (
                owner_ready_prefix_complete()
                and wds_ready_seen
                and dfs_phase_index == 0
                and no_post_or_pre
                and ims_wds_next_transaction == 7
            )
        if failed_check == "ims-owner-dfs-policy":
            return (
                owner_ready_prefix_complete()
                and wds_ready_seen
                and 0 <= dfs_phase_index < len(DFS_PHASE_ORDER)
                and no_post_or_pre
                and ims_wds_next_transaction == 7
            )
        if failed_check == "post-dfs-settings-link":
            return (
                owner_ready_prefix_complete()
                and wds_ready_seen
                and dfs_phase_index == len(DFS_PHASE_ORDER)
                and no_post_or_pre
                and ims_wds_next_transaction in {7, 8}
            )
        pre_prefix = (
            owner_full_prefix_complete()
            and pre_records_accounted()
            and not final_started
            and not final_terminal_seen
            and not cellular_done_seen
            and not call_done_seen
            and ims_wds_next_transaction == 8
        )
        if failed_check == "pre-window-registration-observed":
            return (
                pre_prefix
                and pre_registration_observed
                and pre_closed
                and 1 <= next_pre_attempt <= 60
            )
        if failed_check == "pre-window-query-failure":
            return (
                pre_prefix
                and next_pre_attempt == 60
                and counts["imsa_query_failures"] > 0
                and not pre_registration_observed
                and next_dfs_query == 0
            )
        if failed_check == "pre-window-registration-missing":
            return (
                pre_prefix
                and next_pre_attempt == 60
                and counts["imsa_pre_samples"] == 60
                and counts["imsa_query_failures"] == 0
                and pre_registration_present_count < 60
                and not pre_registration_observed
                and next_dfs_query == 0
            )
        if failed_check == "pre-window-registration-nonzero":
            return (
                pre_prefix
                and next_pre_attempt == 60
                and counts["imsa_pre_samples"] == 60
                and counts["imsa_query_failures"] == 0
                and pre_registration_present_count == 60
                and counts["imsa_pre_registration_max"] > 0
                and not pre_registration_observed
                and next_dfs_query == 0
            )
        if failed_check in {
            "pre-window-wds-continuity",
            "pre-window-dfs-socket-prepare",
            "pre-window-dfs-socket-query",
        }:
            # Pre continuity has already produced a terminal ContinuityError.
            # The DFS socket checks can only fail after registration 1/2,
            # which is the earlier registration-observed prerequisite.
            return False
        if failed_check in full_prefix_checks:
            if not fixed_window_prefix_complete():
                return False
            if failed_check == "entry-ims-wds-transaction-not-8":
                return ims_wds_next_transaction != 8
            return ims_wds_next_transaction == 8
        return False

    def fixed_window_invalid_order_ok(
        slot: int,
        boundary: str,
        reason: str,
        failed_check: str,
        slots_completed: int,
        wds_drains: int,
        registration_requests: int,
        voice_requests: int,
        ims_wds_next_transaction: int,
    ) -> bool:
        base = (
            slots_completed == counts.get("imsa_final_slots_completed", 0)
            and registration_requests == final_window_registration_requests
            and voice_requests == final_window_voice_requests
        )
        if final_window_state == "before-entry":
            return (
                qmi_started
                and diagnostic_mode_seen
                and slot == -1
                and boundary == "entry"
                and slots_completed == 0
                and registration_requests == 0
                and voice_requests == 0
                and (
                    (
                        reason == "prerequisite"
                        and wds_drains == 0
                        and fixed_window_prerequisite_order_ok(
                            failed_check, ims_wds_next_transaction
                        )
                    )
                    or (
                        reason == "wds-drain"
                        and fixed_window_prefix_complete()
                        and wds_drains == 0
                        and ims_wds_next_transaction == 8
                    )
                    or (
                        reason == "clock"
                        and fixed_window_prefix_complete()
                        and wds_drains == 1
                        and ims_wds_next_transaction == 8
                    )
                )
            )
        if not base or ims_wds_next_transaction != 8:
            return False
        if final_window_state == "expect-slot-start":
            if slot != final_window_slot or boundary != "slot-start":
                return False
            if reason == "clock":
                return wds_drains == final_window_wds_drains
            if reason == "deadline":
                return wds_drains in {
                    final_window_wds_drains,
                    final_window_wds_drains + (1 if slot > 0 else 0),
                }
            if reason == "wds-drain":
                return slot > 0 and wds_drains == final_window_wds_drains
            if reason == "imsa-drain":
                expected = final_window_wds_drains + (1 if slot > 0 else 0)
                return wds_drains == expected
            return False
        if final_window_state == "expect-registration":
            return (
                slot == final_window_slot
                and boundary == "slot-start"
                and reason
                in {"clock", "deadline", "registration-query", "transaction"}
                and wds_drains == final_window_wds_drains
            )
        if final_window_state == "expect-invalid-registration":
            return (
                slot == final_window_slot
                and boundary == "slot-start"
                and (
                    reason == "registration-query"
                    or (
                        reason == "deadline"
                        and pending_final_query_deadline_possible
                    )
                )
                and wds_drains == final_window_wds_drains
            )
        if final_window_state == "expect-voice":
            return (
                slot == final_window_slot
                and boundary == "slot-start"
                and reason
                in {
                    "deadline",
                    "imsa-drain",
                    "clock",
                    "voice-query",
                    "transaction",
                }
                and wds_drains == final_window_wds_drains
            )
        if final_window_state == "expect-invalid-voice":
            return (
                slot == final_window_slot
                and boundary == "slot-start"
                and (
                    reason == "voice-query"
                    or (
                        reason == "deadline"
                        and pending_final_query_deadline_possible
                    )
                )
                and wds_drains == final_window_wds_drains
            )
        if final_window_state == "expect-slot-post":
            if slot != final_window_slot:
                return False
            if (
                not strategy_contract["paired"]
                and boundary == "slot-start"
                and reason in {"deadline", "imsa-drain"}
            ):
                return wds_drains == final_window_wds_drains
            if boundary != "slot-post-subslots":
                return False
            if reason == "deadline":
                return wds_drains in {
                    final_window_wds_drains,
                    final_window_wds_drains + 1,
                }
            if reason == "wds-drain":
                return wds_drains == final_window_wds_drains
            if reason == "imsa-drain":
                return wds_drains == final_window_wds_drains + 1
            return False
        if final_window_state == "expect-terminal":
            if slot != 16 or boundary != "window-end":
                return False
            if reason == "deadline":
                return wds_drains in {
                    final_window_wds_drains,
                    final_window_wds_drains + 1,
                }
            if reason == "wds-drain":
                return wds_drains == final_window_wds_drains
            if reason in {"imsa-drain", "transaction"}:
                return wds_drains == final_window_wds_drains + 1
            return False
        return False

    while True:
        line = source.readline(MAX_LINE_BYTES + 1)
        if not line:
            break
        consumed += len(line)
        if consumed > MAX_INPUT_BYTES:
            raise ReduceError(ErrorCode.INPUT_BYTES_BOUND)
        if len(line) > MAX_LINE_BYTES:
            raise ReduceError(ErrorCode.INPUT_LINE_BOUND)

        if fixed_window:
            nas_projection.consume(line)
        stripped = line.rstrip(b"\r\n")
        if pending_final_continuity is not None and not stripped.startswith(
            b"ims_final_observation phase=invalid "
        ):
            raise ReduceError(ErrorCode.IMSA_FINAL_INVALID_ORDER)
        if stripped.startswith(b"ims_final_observation ") and not stripped.startswith(
            (
                b"ims_final_observation phase=entry ",
                b"ims_final_observation phase=slot ",
                b"ims_final_observation phase=terminal ",
                b"ims_final_observation phase=invalid ",
            )
        ):
            raise ReduceError(ErrorCode.IMSA_FINAL_INVALID_SHAPE)
        if fixed_window and line.startswith(b"legacy_nas_terminal"):
            if (
                not fixed_window_pre_final_context()
                or legacy_nas_prefix_snapshot is not None
            ):
                raise ReduceError(ErrorCode.LEGACY_NAS_TERMINAL_ORDER)
            nas_projection.require_settled(require_nas_projection)
            legacy_nas_projection.consume(line)
            terminal = legacy_nas_projection.terminal
            if terminal is None:
                raise ReduceError(ErrorCode.INTERNAL)
            counts["legacy_nas_terminal"] = 1
            counts["nas_serving_observation_success"] = int(
                terminal[3] == 0
            )
            counts["nas_legacy_registration_one"] = terminal[4]
            legacy_nas_prefix_snapshot = fixed_window_prefix_state()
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
            if legacy_nas_prefix_snapshot is not None:
                raise ReduceError(ErrorCode.LEGACY_NAS_TERMINAL_ORDER)
            nas_projection.require_success(require_nas_projection)
            match = (
                IMS_WDS_FINAL_PASSIVE_CONNECT_INVALID_RE.fullmatch(stripped)
                if fixed_window
                else IMS_WDS_PASSIVE_CONNECT_INVALID_RE.fullmatch(stripped)
            )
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
        if line.startswith(b"ims_final_observation phase=entry "):
            require_legacy_nas_prefix_join()
            legacy_nas_projection.require_health_success()
            nas_projection.require_success(require_nas_projection)
            match = IMSA_FINAL_ENTRY_RE.fullmatch(stripped)
            strategy = (
                match.group(1).decode("ascii") if match is not None else None
            )
            if (
                not fixed_window
                or match is None
                or strategy != expected_strategy
                or final_window_state != "before-entry"
                or not fixed_window_prefix_complete()
            ):
                raise ReduceError(ErrorCode.IMSA_FINAL_ENTRY_CONTRACT)
            final_started = True
            pre_closed = True
            final_window_state = "expect-slot-start"
            final_window_wds_drains = 1
            counts["imsa_final_paired_strategy"] = int(
                strategy == "paired-imsa-16x3s"
            )
            counts["imsa_final_quiet_strategy"] = int(
                strategy == "quiet-wds-rx-16x3s"
            )
            counts["imsa_final_entry"] = 1
            counts["ims_wds_final_window_drains"] = 1

        if line.startswith(b"ims_final_observation phase=slot "):
            match = IMSA_FINAL_SLOT_RE.fullmatch(stripped)
            if match is None or not fixed_window:
                raise ReduceError(ErrorCode.IMSA_FINAL_SLOT_CONTRACT)
            strategy = match.group(1).decode("ascii")
            slot = int(match.group(2))
            boundary = match.group(3).decode("ascii")
            wds_drains = int(match.group(4))
            registration_requests = int(match.group(5))
            voice_requests = int(match.group(6))
            if strategy != expected_strategy or slot != final_window_slot:
                raise ReduceError(ErrorCode.IMSA_FINAL_SLOT_CONTRACT)
            if boundary == "slot-start":
                expected_wds_drains = 2 * slot + 1
                expected_requests = slot if strategy_contract["paired"] else 0
                if (
                    final_window_state != "expect-slot-start"
                    or wds_drains != expected_wds_drains
                    or registration_requests != expected_requests
                    or voice_requests != expected_requests
                    or final_window_wds_drains
                    + (1 if slot > 0 else 0)
                    != expected_wds_drains
                ):
                    raise ReduceError(ErrorCode.IMSA_FINAL_SLOT_CONTRACT)
                final_window_wds_drains = wds_drains
                counts["ims_wds_final_window_drains"] = wds_drains
                counts["imsa_final_slot_start_records"] += 1
                final_window_state = (
                    "expect-registration"
                    if strategy_contract["paired"]
                    else "expect-slot-post"
                )
            else:
                expected_wds_drains = 2 * slot + 2
                expected_requests = slot + 1 if strategy_contract["paired"] else 0
                if (
                    final_window_state != "expect-slot-post"
                    or wds_drains != expected_wds_drains
                    or registration_requests != expected_requests
                    or voice_requests != expected_requests
                    or final_window_wds_drains + 1 != expected_wds_drains
                    or final_window_registration_requests != expected_requests
                    or final_window_voice_requests != expected_requests
                ):
                    raise ReduceError(ErrorCode.IMSA_FINAL_SLOT_CONTRACT)
                final_window_wds_drains = wds_drains
                counts["ims_wds_final_window_drains"] = wds_drains
                counts["imsa_final_slot_post_records"] += 1
                counts["imsa_final_slots_completed"] += 1
                final_window_slot += 1
                final_window_state = (
                    "expect-terminal"
                    if final_window_slot == 16
                    else "expect-slot-start"
                )

        if line.startswith(b"ims_final_observation phase=terminal "):
            legacy_nas_projection.require_health_success()
            nas_projection.require_success(require_nas_projection)
            match = IMSA_FINAL_TERMINAL_RE.fullmatch(stripped)
            if match is None or not fixed_window:
                raise ReduceError(ErrorCode.IMSA_FINAL_TERMINAL_CONTRACT)
            strategy = match.group(1).decode("ascii")
            completion_code = int(match.group(2))
            registration_requests = int(match.group(3))
            voice_requests = int(match.group(4))
            ready_samples = int(match.group(5))
            transaction_delta = int(match.group(6))
            if (
                strategy != expected_strategy
                or final_window_state != "expect-terminal"
                or counts["imsa_final_slot_start_records"] != 16
                or counts["imsa_final_slot_post_records"] != 16
                or counts["imsa_final_slots_completed"] != 16
                or final_window_wds_drains != 32
                or registration_requests
                != strategy_contract["registration_requests"]
                or voice_requests != strategy_contract["voice_requests"]
                or registration_requests != final_window_registration_requests
                or voice_requests != final_window_voice_requests
                or ready_samples != final_window_ready_samples
                or completion_code != strategy_contract["completion_code"]
                or transaction_delta != strategy_contract["transaction_delta"]
                or (not strategy_contract["paired"] and ready_samples != 0)
            ):
                raise ReduceError(ErrorCode.IMSA_FINAL_TERMINAL_CONTRACT)
            final_window_wds_drains = 33
            counts["ims_wds_final_window_drains"] = 33
            counts["imsa_final_registration_requests"] = registration_requests
            counts["imsa_final_voice_requests"] = voice_requests
            counts["imsa_final_ready_samples"] = ready_samples
            counts["imsa_final_window_status"] = 0
            counts["imsa_final_completion_code"] = completion_code
            counts["imsa_final_transaction_delta"] = transaction_delta
            counts["imsa_final_terminal"] = 1
            final_window_state = "terminal"
            final_terminal_seen = True

        if line.startswith(b"ims_final_observation phase=invalid "):
            match = IMSA_FINAL_INVALID_RE.fullmatch(stripped)
            if match is None or not fixed_window:
                raise ReduceError(ErrorCode.IMSA_FINAL_INVALID_SHAPE)
            strategy = match.group(1).decode("ascii")
            slot = int(match.group(2))
            boundary = match.group(3).decode("ascii")
            reason = match.group(4).decode("ascii")
            failed_check = match.group(5).decode("ascii")
            final_window_status = int(match.group(6))
            slots_completed = int(match.group(7))
            wds_drains = int(match.group(8))
            registration_requests = int(match.group(9))
            voice_requests = int(match.group(10))
            ims_wds_next_transaction = _canonical_decimal(
                match.group(11), 65535
            )
            final_age_3s_bucket = match.group(12).decode("ascii")
            if (
                strategy != expected_strategy
                or ims_wds_next_transaction is None
                or (reason == "prerequisite") != (failed_check != "none")
                or (reason == "wds-continuity")
                != (final_window_status == 2)
                or (reason != "wds-continuity" and final_age_3s_bucket != "absent")
            ):
                raise ReduceError(ErrorCode.IMSA_FINAL_INVALID_SHAPE)
            require_legacy_nas_prefix_join()
            nas_primary_projection = nas_projection.final_projection(
                failed_check, reason, require_nas_projection
            )
            if pending_final_continuity is not None:
                expected_progress = _final_wds_failure_progress(
                    strategy, slot, boundary
                )
                if (
                    reason != "wds-continuity"
                    or expected_progress is None
                    or (
                        slots_completed,
                        wds_drains,
                        registration_requests,
                        voice_requests,
                    )
                    != expected_progress
                    or ims_wds_next_transaction != 8
                    or slot != pending_final_continuity["attempt"]
                    or boundary != pending_final_continuity["boundary"]
                    or final_age_3s_bucket
                    != pending_final_continuity["final_age_3s_bucket"]
                ):
                    raise ReduceError(ErrorCode.IMSA_FINAL_INVALID_ORDER)
                legacy_nas_projection.final_projection(failed_check, reason)
                continuity = pending_final_continuity
                raise ContinuityError(
                    str(continuity["phase"]),
                    int(continuity["attempt"]),
                    str(continuity["boundary"]),
                    str(continuity["status"]),
                    *continuity["flags"],
                    str(continuity["cause_shape"]),
                    str(continuity["basic_end"]),
                    str(continuity["verbose_type"]),
                    str(continuity["verbose_end"]),
                    str(continuity["bearer_age_5s_bucket"]),
                    continuity["progress"],
                    final_age_3s_bucket,
                    (
                        strategy,
                        slots_completed,
                        wds_drains,
                        registration_requests,
                        voice_requests,
                        final_window_status,
                    ),
                )
            if reason == "wds-continuity" or not fixed_window_invalid_order_ok(
                slot,
                boundary,
                reason,
                failed_check,
                slots_completed,
                wds_drains,
                registration_requests,
                voice_requests,
                ims_wds_next_transaction,
            ):
                raise ReduceError(ErrorCode.IMSA_FINAL_INVALID_ORDER)
            post_nas_projection = legacy_nas_projection.final_projection(
                failed_check, reason
            )
            raise FinalObservationError(
                strategy,
                slot,
                boundary,
                reason,
                failed_check,
                final_window_status,
                slots_completed,
                wds_drains,
                registration_requests,
                voice_requests,
                ims_wds_next_transaction,
                final_age_3s_bucket,
                *(
                    nas_primary_projection
                    if nas_primary_projection is not None
                    else (None, None, None, None)
                ),
                *(
                    post_nas_projection
                    if post_nas_projection is not None
                    else (None, None, None)
                ),
            )
        if line.startswith(b"ims_wds result=connection-continuity-invalid"):
            nas_projection.require_success(require_nas_projection)
            match = (
                IMS_WDS_FINAL_CONTINUITY_INVALID_RE.fullmatch(stripped)
                if fixed_window
                else IMS_WDS_CONTINUITY_INVALID_RE.fullmatch(stripped)
            )
            if match is None:
                raise ReduceError(ErrorCode.IMS_WDS_CONTINUITY_INVALID_SHAPE)
            phase = match.group(1).decode("ascii")
            attempt = int(match.group(2))
            boundary = match.group(3).decode("ascii")
            status = match.group(4).decode("ascii")
            flags = tuple(int(value) for value in match.groups()[4:10])
            semantic_fields = tuple(
                value.decode("ascii") for value in match.groups()[10:]
            )
            if fixed_window:
                (
                    cause_shape,
                    basic_end,
                    verbose_type,
                    verbose_end,
                    bearer_age_5s_bucket,
                    final_age_3s_bucket,
                ) = semantic_fields
            else:
                (
                    cause_shape,
                    basic_end,
                    verbose_type,
                    verbose_end,
                    bearer_age_5s_bucket,
                ) = semantic_fields
                final_age_3s_bucket = None
            if legacy_nas_prefix_snapshot is not None:
                if phase != "final-observation":
                    raise ReduceError(ErrorCode.LEGACY_NAS_TERMINAL_ORDER)
                require_legacy_nas_prefix_join()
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
                    not fixed_window
                    and phase == "final"
                    and (
                        attempt < 0
                        or boundary not in {"before-registration", "after-voice"}
                    )
                )
                or (
                    fixed_window
                    and phase == "final-observation"
                    and not (
                        (attempt == -1 and boundary == "entry")
                        or (
                            1 <= attempt < 16
                            and boundary == "slot-start"
                        )
                        or (
                            0 <= attempt < 16
                            and boundary == "slot-post-subslots"
                        )
                        or (attempt == 16 and boundary == "window-end")
                    )
                )
                or (
                    phase == "final-observation"
                    and not _final_continuity_has_semantic_failure(
                        status, flags
                    )
                )
                or (
                    phase != "final-observation"
                    and status == "connected"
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
                or (
                    fixed_window
                    and (
                        (
                            phase == "final-observation"
                            and not _final_age_reachable(
                                status,
                                attempt,
                                boundary,
                                final_age_3s_bucket,
                            )
                        )
                        or (
                            phase != "final-observation"
                            and final_age_3s_bucket != "absent"
                        )
                    )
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
            elif phase == "final-observation":
                expected_progress = _final_wds_failure_progress(
                    expected_strategy, attempt, boundary
                )
                if boundary == "entry":
                    state_ok = (
                        final_window_state == "before-entry"
                        and fixed_window_prefix_complete()
                    )
                elif boundary == "slot-start":
                    state_ok = (
                        final_window_state == "expect-slot-start"
                        and final_window_slot == attempt
                    )
                elif boundary == "slot-post-subslots":
                    state_ok = (
                        final_window_state == "expect-slot-post"
                        and final_window_slot == attempt
                    )
                else:
                    state_ok = (
                        final_window_state == "expect-terminal"
                        and final_window_slot == 16
                    )
                order_ok = (
                    full_prefix
                    and expected_progress is not None
                    and state_ok
                    and expected_progress
                    == (
                        counts["imsa_final_slots_completed"],
                        final_window_wds_drains,
                        final_window_registration_requests,
                        final_window_voice_requests,
                    )
                    and pre_attempts == 60
                    and counts["imsa_pre_samples"] == 60
                    and counts["imsa_pre_registration_max"] == 0
                    and counts["imsa_query_failures"] == 0
                    and pending_voice_attempt is None
                    and next_dfs_query == 0
                    and accounted_records
                    == 60
                    + final_window_registration_requests
                    + final_window_voice_requests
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
            if phase == "final-observation":
                pending_final_continuity = {
                    "phase": phase,
                    "attempt": attempt,
                    "boundary": boundary,
                    "status": status,
                    "flags": flags,
                    "cause_shape": cause_shape,
                    "basic_end": basic_end,
                    "verbose_type": verbose_type,
                    "verbose_end": verbose_end,
                    "bearer_age_5s_bucket": bearer_age_5s_bucket,
                    "final_age_3s_bucket": final_age_3s_bucket,
                    "progress": progress,
                }
                continue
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
                final_age_3s_bucket,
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
            registration_present = int(match.group(6))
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
                UINT32_MAX if fixed_window else 2,
                ErrorCode.IMSA_PRE_DOMAIN,
                ErrorCode.IMSA_PRE_TUPLE,
            )
            if not success:
                if registration_present != 0:
                    raise ReduceError(ErrorCode.IMSA_PRE_TUPLE)
                counts["imsa_query_failures"] += 1
            else:
                if (
                    registration_present == 0
                    and registration != UINT32_MAX
                ):
                    raise ReduceError(ErrorCode.IMSA_PRE_TUPLE)
                counts["imsa_pre_samples"] += 1
                if registration_present == 1:
                    pre_registration_present = True
                    pre_registration_present_count += 1
                    counts["imsa_pre_registration_max"] = max(
                        counts["imsa_pre_registration_max"], registration
                    )
                    if registration in {1, 2}:
                        pre_registration_observed = True
                        pre_closed = True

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
            if fixed_window and (
                not strategy_contract["paired"]
                or final_window_state != "expect-registration"
                or attempt != final_window_slot
            ):
                raise ReduceError(ErrorCode.IMSA_FINAL_SLOT_CONTRACT)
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
                if fixed_window:
                    final_window_registration_requests += 1
                    pending_final_query_deadline_possible = status == -1
                    final_window_state = "expect-invalid-registration"
                else:
                    pending_voice_attempt = attempt
            else:
                counts["imsa_registration_samples"] += 1
                if registration != UINT32_MAX:
                    final_registration_present = True
                    counts["imsa_registration_max"] = max(
                        counts["imsa_registration_max"], registration
                    )
                pending_voice_attempt = attempt
                if fixed_window:
                    final_window_registration_requests += 1
                    pending_final_query_deadline_possible = False
                    pending_registration_ready = (
                        registration == 2 and technology == 1
                    )
                    final_window_state = "expect-voice"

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
            if fixed_window and (
                not strategy_contract["paired"]
                or final_window_state != "expect-voice"
                or attempt != final_window_slot
            ):
                raise ReduceError(ErrorCode.IMSA_FINAL_SLOT_CONTRACT)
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
                if fixed_window:
                    final_window_voice_requests += 1
                    pending_final_query_deadline_possible = status == -1
                    pending_registration_ready = False
                    final_window_state = "expect-invalid-voice"
            else:
                counts["imsa_voice_samples"] += 1
                if service == 2 and technology == 1:
                    counts["imsa_voice_available_wwan_samples"] += 1
                if fixed_window:
                    final_window_voice_requests += 1
                    pending_final_query_deadline_possible = False
                    if (
                        pending_registration_ready
                        and service == 2
                        and technology == 1
                    ):
                        final_window_ready_samples += 1
                    pending_registration_ready = False
                    final_window_state = "expect-slot-post"

        if line.startswith(b"imsa_ready "):
            if fixed_window:
                raise ReduceError(ErrorCode.IMSA_TERMINAL_CONTRACT)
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
            if (
                fixed_window
                or stripped != VOICE_DIAL_DISABLED
                or counts["voice_dial_disabled_records"]
            ):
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
            if fixed_window and (
                not all(fields[key] == 0 for key in IMS_UPSTREAM_KEYS)
                or fields["imsa_pre_sockets"] != 1
                or fields["dfs_socket_prepare"] != 1
                or fields["dfs_sockets"] != 1
                or fields["prerequisites_ok"] != 0
                or fields["imsa_status"]
                != strategy_contract["completion_code"]
                or fields["dial_authorization"] != 1
                or fields["outgoing_call"] != 1
                or fields["incoming_call"] != 1
            ):
                raise ReduceError(ErrorCode.CALL_DONE_SHAPE)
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
                (
                    QMI_CELLULAR_DONE_FIXED_KEYS
                    if fixed_window
                    else QMI_CELLULAR_DONE_KEYS
                ),
            )
            if fields is None:
                raise ReduceError(ErrorCode.CELLULAR_DONE_SHAPE)
            if cellular_done_seen or call_done_seen or not final_terminal_seen:
                raise ReduceError(ErrorCode.CELLULAR_DONE_ORDER)
            if fixed_window:
                terminal_observation, terminal_registration = (
                    legacy_nas_projection.require_health_success()
                )
                if (
                    terminal_observation != 0
                    or fields["nas_serving_observation"] != 0
                    or fields["nas_legacy_registration_one"] not in {0, 1}
                    or fields["nas_legacy_registration_one"]
                    != terminal_registration
                    or any(
                        value != 0
                        for key, value in fields.items()
                        if key
                        not in {
                            "nas_serving_observation",
                            "nas_legacy_registration_one",
                        }
                    )
                ):
                    raise ReduceError(ErrorCode.CELLULAR_DONE_SHAPE)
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

    if fixed_window:
        nas_projection.require_success(require_nas_projection)
        legacy_nas_projection.require_health_success()
    if pending_final_continuity is not None:
        raise ReduceError(ErrorCode.IMSA_FINAL_INVALID_ORDER)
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
    if fixed_window:
        if (
            final_window_state != "terminal"
            or not final_terminal_seen
            or counts["imsa_final_paired_strategy"]
            != strategy_contract["paired"]
            or counts["imsa_final_quiet_strategy"]
            != strategy_contract["quiet"]
            or counts["imsa_final_entry"] != 1
            or counts["imsa_final_slot_start_records"] != 16
            or counts["imsa_final_slot_post_records"] != 16
            or counts["imsa_final_slots_completed"] != 16
            or counts["ims_wds_final_window_drains"] != 33
            or counts["imsa_final_registration_requests"]
            != strategy_contract["registration_requests"]
            or counts["imsa_final_voice_requests"]
            != strategy_contract["voice_requests"]
            or counts["imsa_final_window_status"] != 0
            or counts["imsa_final_completion_code"]
            != strategy_contract["completion_code"]
            or counts["imsa_final_transaction_delta"]
            != strategy_contract["transaction_delta"]
            or counts["imsa_final_terminal"] != 1
            or counts["imsa_registration_samples"]
            != strategy_contract["registration_requests"]
            or counts["imsa_voice_samples"]
            != strategy_contract["voice_requests"]
            or counts["imsa_query_failures"] != 0
            or counts["dfs_socket_query_batches"] != 0
            or counts["voice_dial_records"] != 0
            or counts["voice_dial_disabled_records"] != 0
            or counts["legacy_nas_terminal"] != 1
            or counts["nas_serving_observation_success"] != 1
            or counts["nas_legacy_registration_one"] not in {0, 1}
            or counts["qmi_call_done"] != 1
            or counts["qmi_cellular_done"] != 1
            or counts["payload_done"] != 1
            or counts["payload_fail_fast"] != 0
        ):
            raise ReduceError(ErrorCode.IMSA_FINAL_TERMINAL_CONTRACT)
    _validate_partial_imsa_presence(
        counts, pre_registration_present, final_registration_present
    )
    counts["dfs_policy_success_steps"] = dfs_phase_index
    return "".join(
        f"{name}={counts[name]}\n" for name in output_order
    ).encode("ascii")


def main() -> int:
    try:
        if len(sys.argv) != 4 or sys.argv[1] != FINAL_OBSERVATION_EXPERIMENT:
            raise ReduceError(ErrorCode.EXPERIMENT_CONTRACT)
        if sys.argv[2] not in FINAL_OBSERVATION_STRATEGIES:
            raise ReduceError(ErrorCode.FINAL_OBSERVATION_STRATEGY_CONTRACT)
        if sys.argv[3] != HOST_REDUCTION_CONTRACT:
            raise ReduceError(ErrorCode.NAS_PRIMARY_PROJECTION_INVALID)
        sys.stdout.buffer.write(
            reduce_stream(
                sys.stdin.buffer, sys.argv[1], sys.argv[2], sys.argv[3]
            )
        )
        sys.stdout.buffer.flush()
        return 0
    except ReduceError as error:
        detail = (
            f" {error.detail}"
            if isinstance(
                error,
                (ContinuityError, PassiveConnectError, FinalObservationError),
            )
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
