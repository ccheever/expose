#!/usr/bin/env python3
"""Project an N-CLEAR native IMS diagnostic stream to fixed safe counters.

The ACM input may contain raw modem and stage-0 diagnostics.  This reducer
never echoes an input line: it recognizes only a small set of numeric/status
records and emits one canonical aggregate projection.
"""

from __future__ import annotations

from enum import Enum
import io
import re
import sys
from typing import BinaryIO


MAX_INPUT_BYTES = 64 * 1024 * 1024
MAX_LINE_BYTES = 64 * 1024
UINT32_MAX = (1 << 32) - 1
INT32_MIN = -(1 << 31)
INT32_MAX = (1 << 31) - 1
INT64_MIN = -(1 << 63)
INT64_MAX = (1 << 63) - 1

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
WMS_TRANSPORT_REGISTRATION_SUCCESS = (
    b"bootstrap domain=wms-transport-registration message=0x004a "
    b"status=0 qmi_error=0 registration_present=1 bytes=18"
)
WMS_TRANSPORT_REGISTRATION_PROJECTION = (
    "exact-service5-message004a-empty-request-success-after-post-dfs-link-"
    "before-imsa-pre-registration-value-dropped-no-raw-v1"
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
# @ref LLP 0157#v19-nas-automatic-registration-package-discriminator — v19's
# exact recipe has 81 physical lines, while its sealed private-v18 replay must
# retain the historical 80-line contract.
V19_PAYLOAD_DONE = (
    b"EXPOSE payload event=payload_done script=/expose-rc lines=81 failures=0"
)
V23_PAYLOAD_DONE = V19_PAYLOAD_DONE
V25_PAYLOAD_DONE = V23_PAYLOAD_DONE
V26_PAYLOAD_DONE = V25_PAYLOAD_DONE
V27_PAYLOAD_DONE = V26_PAYLOAD_DONE
V28_PAYLOAD_DONE = V27_PAYLOAD_DONE
V29_PAYLOAD_DONE = V28_PAYLOAD_DONE
V26_INVALID_VOICE_DIAL_GATE = b"voice_dial_gate prerequisites_ok=0"
# The targetless public diagnostic uses the same never-reassigned producer
# variable at the pre-continuity gate and qmi_call_done. Bootstrap succeeds,
# but target admission is deliberately false, so the exact successful lane is
# also zero. Keep the semantic names distinct even though the bytes coincide.
V27_SUCCESS_VOICE_DIAL_GATE = b"voice_dial_gate prerequisites_ok=0"
V34_VOICE_DIAL_GATE_RE = re.compile(
    rb"voice_dial_gate prerequisites_ok=(0|1)"
)
V26_INVALID_BUFFERED_RESULT = (
    b"EXPOSE payload event=payload_qmi_cellular_buffered_result status=1 "
    b"signal=0 timed_out=0 group_quiescent=yes replay=exact "
    b"retired_at_start=yes"
)
V26_INVALID_WLAN0_ABSENT = (
    b"EXPOSE payload event=payload_stat_optional_missing "
    b"label=wlan0_absent_after_qmi path=/sys/class/net/wlan0"
)
# @ref LLP 0157#v35-post-qmi-failed-buffered-wait-wrapper-tail-normalization
# — validate and discard the one source-linked wrapper failure closure rather
# than treating its fixed command marker, recipe count, and child status as
# three independently admissible relaxations.
V35_INVALID_WAIT_COMMAND_FAILED = (
    b"EXPOSE payload event=payload_command_failed line=79 optional=1 "
    b"text=wait-qmi-cellular-buffered ims_diagnostic "
    b"/tmp/expose-control/qmi-cellular.txt"
)
V35_INVALID_PAYLOAD_DONE = (
    b"EXPOSE payload event=payload_done script=/expose-rc "
    b"lines=81 failures=1"
)
# @ref LLP 0157#v32-post-qmi-wlan0-optional-stat-tail-normalization — accept
# both command-success branches while retaining neither the branch nor values.
V32_POST_QMI_WLAN0_STAT_SUCCESS_RE = re.compile(
    rb"EXPOSE payload event=payload_stat "
    rb"label=wlan0_absent_after_qmi mode=(0|[1-7][0-7]{0,5}) "
    rb"dir=([01]) reg=([01]) blk=([01]) "
    rb"size=(0|-?[1-9][0-9]{0,18}) "
    rb"path=/sys/class/net/wlan0"
)


def _v32_post_qmi_wlan0_optional_stat_valid(body: bytes) -> bool:
    """Validate either successful stat-optional ACM shape; retain no branch."""
    if body == V26_INVALID_WLAN0_ABSENT:
        return True
    match = V32_POST_QMI_WLAN0_STAT_SUCCESS_RE.fullmatch(body)
    if match is None:
        return False
    mode = int(match.group(1), 8)
    is_dir, is_reg, is_block = (
        int(value) for value in match.groups()[1:4]
    )
    size = int(match.group(5))
    file_type = mode & 0o170000
    return (
        mode <= 0o177777
        and INT64_MIN <= size <= INT64_MAX
        and is_dir == int(file_type == 0o040000)
        and is_reg == int(file_type == 0o100000)
        and is_block == int(file_type == 0o060000)
    )


# @ref LLP 0157#v28-closed-pid1-payload-completion-tail-projection — validate
# the pinned PID1 completion sequence while retaining none of its transient
# process identifiers, elapsed values, directory counts, or tick values.
_V28_CANONICAL_INT_RE = rb"(?:0|-?[1-9][0-9]{0,9})"
V28_STAGE0_PAYLOAD_EXIT_PREFIX = b"EXPOSE stage0 event=stage0_payload_exit "
V28_STAGE0_PAYLOAD_EXIT_RE = re.compile(
    rb"EXPOSE stage0 event=stage0_payload_exit pid=("
    + _V28_CANONICAL_INT_RE
    + rb") timed_out=("
    + _V28_CANONICAL_INT_RE
    + rb") status=("
    + _V28_CANONICAL_INT_RE
    + rb") elapsed=("
    + _V28_CANONICAL_INT_RE
    + rb")"
)
V28_STAGE0_PAYLOAD_SNAPSHOT_PREFIX = (
    b"EXPOSE stage0 event=stage0_control_payload_snapshot "
)
V28_STAGE0_PAYLOAD_SNAPSHOT_RE = re.compile(
    rb"EXPOSE stage0 event=stage0_control_payload_snapshot by_name=("
    + _V28_CANONICAL_INT_RE
    + rb") metadata_entries=("
    + _V28_CANONICAL_INT_RE
    + rb") tmp_entries=("
    + _V28_CANONICAL_INT_RE
    + rb")"
)
V28_STAGE0_CONTROL_DONE_PREFIX = (
    b"EXPOSE stage0 event=stage0_control_done "
)
V28_STAGE0_CONTROL_DONE_RE = re.compile(
    rb"EXPOSE stage0 event=stage0_control_done seconds=("
    + _V28_CANONICAL_INT_RE
    + rb") metadata=("
    + _V28_CANONICAL_INT_RE
    + rb")"
)
V28_STAGE0_TICK_PREFIX = b"EXPOSE stage0 tick="
V28_STAGE0_TICK_RE = re.compile(
    rb"EXPOSE stage0 tick=("
    + _V28_CANONICAL_INT_RE
    + rb") command=status\|reboot\|panic"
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
IMS_WDS_LIVENESS_CONTINUITY_INVALID_RE = re.compile(
    rb"ims_wds result=connection-continuity-invalid "
    rb"phase=nas-auto-register-liveness attempt=4 boundary=slot-idle "
    rb"status=(none|connected|unknown|disconnected|suspended|authenticating|reserved|mixed) "
    rb"reconfiguration=([01]) wrong_family=([01]) recovered=([01]) "
    rb"current_connected=([01]) malformed=([01]) drain=([01]) "
    rb"cause_shape=(none|basic|verbose|both) "
    rb"basic_end=(absent|client-end|network-end|regular-deactivation|filter-tft|other) "
    rb"verbose_type=(absent|mip|internal|cm|3gpp|ppp|ehrpd|ipv6|other) "
    rb"verbose_end=(absent|pdn-inactivity-timer|mpit-expired|network-initiated|app-preempted|regular-deactivation|data-policy|radio-mobility|resource-interface|filter-tft|auth-profile|protocol|protocol-timeout|client-end|explicit-deactivation|other) "
    rb"bearer_age_5s_bucket=(absent|[0-9]|1[0-9]|2[0-3]|24plus) "
    rb"final_age_3s_bucket=absent"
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
_V16_FINAL_OBSERVATION_EXPERIMENT = (
    "ims-owner-passive-connected-sole-post-dfs-settings-read-only"
)
_V18_FINAL_OBSERVATION_EXPERIMENT = (
    "ims-owner-passive-connected-sole-post-dfs-pre-imsa-60x1s-read-only"
)
_V25_FINAL_OBSERVATION_EXPERIMENT = (
    "ims-owner-quiet-pre-nas-omit-register-tail-query-63s-quiet-final-read-only"
)
_V26_FINAL_OBSERVATION_EXPERIMENT = (
    "ims-owner-quiet-pre-nas-reserve-tail-late-ims-rs-110s-quiet-final-read-only"
)
_V29_FINAL_OBSERVATION_EXPERIMENT = (
    "ims-owner-quiet-pre-nas-reserve-tail-reserve-late-ims-rs-110s-"
    "nas-owner-lifetime-quiet-final-read-only"
)
FINAL_OBSERVATION_EXPERIMENT = (
    "ims-owner-quiet-pre-nas-reserve-tail-reserve-late-ims-rs-110s-"
    "close-nas-owner-at-cutoff-second-same-owner-ims-wds-start-"
    "quiet-final-read-only"
)
WMS_TRANSPORT_REGISTRATION_EXPERIMENT = (
    "post-dfs-wms-transport-registration-query-quiet-pre-no-dial-read-only"
)
_V18_HOST_REDUCTION_CONTRACT = (
    "first-required-substep-qmi-error-class-detail-closed-v3"
)
HOST_REDUCTION_CONTRACT = (
    "first-required-substep-qmi-error-class-detail-closed-v8"
)
V25_CELLULAR_DONE_INVALID_PROJECTION = (
    "producer-marker-joined-closed-first-gate-pre-entry-blocker-no-raw-v2"
)
V26_CELLULAR_DONE_INVALID_PROJECTION = (
    "producer-marker-joined-closed-first-gate-pre-entry-blocker-"
    "ims-link-liveness-no-raw-v3"
)
V29_CELLULAR_DONE_INVALID_PROJECTION = (
    "producer-marker-joined-closed-first-gate-pre-entry-blocker-"
    "ims-link-liveness-nas-owner-lifetime-no-raw-v4"
)
CELLULAR_DONE_INVALID_PROJECTION = (
    "producer-marker-joined-closed-first-gate-pre-entry-blocker-"
    "ims-link-liveness-nas-owner-lifetime-ims-wds-second-start-"
    "no-raw-v5"
)
IMS_LINK_LIVENESS_PROJECTION = (
    "producer-c0-plus110-slot4-single-rs-no-raw-closed-v1"
)
NAS_AUTO_REGISTER_ORDER_PROJECTION = (
    "closed-checkpoint-subordinate-error-code-no-raw-v1"
)
STAGE0_PAYLOAD_COMPLETION_PROJECTION = (
    "pid1-exit-snapshot-control-done-consecutive-ticks-through10-eof-"
    "no-raw-v1"
)
NAS_OWNER_LIFETIME_PROJECTION = (
    "producer-a0-plus63000-clean-wds-close-vs-retain-through-continuity-"
    "no-raw-closed-v1"
)
IMS_WDS_SECOND_START_PROJECTION = (
    "same-owner-tx8-reserve-vs-accepted-start-a0-plus46000-two-drains-"
    "no-raw-closed-v1"
)
IMS_WDS_SECOND_START_ORDER_PROJECTION = (
    "closed-checkpoint-subordinate-error-code-no-raw-v1"
)
POST_QMI_WLAN0_OPTIONAL_STAT_PROJECTION = (
    "fixed-label-path-optional-missing-marker-or-stat-success-values-"
    "validated-dropped-no-raw-v1"
)
NAS_AUTO_REGISTER_CONTINUITY_ORDER_PROJECTION = (
    "closed-checkpoint-subordinate-error-code-no-raw-v1"
)
NAS_AUTO_REGISTER_VOICE_GATE_STATE_PROJECTION = (
    "closed-checkpoint-subordinate-error-code-source-ordered-"
    "first-failed-check-no-raw-v1"
)
POST_QMI_CELLULAR_FAILED_WAIT_TAIL_PROJECTION = (
    "fixed-status1-buffered-wait-command-failed-line79-payload-done-"
    "failures1-stage0-exit-status1-values-validated-dropped-no-raw-v1"
)
IMS_WDS_SECOND_START_REJECTION_CLASS_PROJECTION = (
    "result1-error26-no-effect-result1-other-nonzero-error-noncanonical-"
    "rejected-pair-values-validated-dropped-no-raw-v1"
)
POLL_NAS_TAIL_STRATEGY = "poll-nas-tail-24"
RESERVE_NAS_TAIL_STRATEGY = "reserve-nas-tail-24"
NAS_STRATEGIES = {
    POLL_NAS_TAIL_STRATEGY: {
        "poll": 1,
        "reserve": 0,
        "action_sent": 0,
        "action_responses": 0,
        "action_reserved": 1,
        "tail_sent_per_group": 4,
        "tail_responses_per_group": 4,
        "tail_reserved_per_group": 0,
        "total_sent": 29,
        "total_responses": 29,
        "total_reserved": 1,
    },
    RESERVE_NAS_TAIL_STRATEGY: {
        "poll": 0,
        "reserve": 1,
        "action_sent": 0,
        "action_responses": 0,
        "action_reserved": 1,
        "tail_sent_per_group": 0,
        "tail_responses_per_group": 0,
        "tail_reserved_per_group": 4,
        "total_sent": 5,
        "total_responses": 5,
        "total_reserved": 25,
    },
}
NAS_TAIL_STRATEGIES = NAS_STRATEGIES
V26_NAS_TAIL_STRATEGIES = (RESERVE_NAS_TAIL_STRATEGY,)
RESERVE_LATE_IMS_RS_STRATEGY = "reserve-late-ims-rs-once"
SEND_LATE_IMS_RS_STRATEGY = "send-late-ims-rs-once"
IMS_LINK_LIVENESS_STRATEGIES = {
    RESERVE_LATE_IMS_RS_STRATEGY: {
        "reserve": 1,
        "send": 0,
        "send_successes": 0,
    },
    SEND_LATE_IMS_RS_STRATEGY: {
        "reserve": 0,
        "send": 1,
        "send_successes": 1,
    },
}
CLOSE_NAS_OWNER_AT_CUTOFF_STRATEGY = "close-nas-owner-at-cutoff"
RETAIN_NAS_OWNER_THROUGH_CONTINUITY_STRATEGY = (
    "retain-nas-owner-through-continuity"
)
NAS_OWNER_LIFETIME_STRATEGIES = {
    CLOSE_NAS_OWNER_AT_CUTOFF_STRATEGY: {
        "close_at_cutoff": 1,
        "retain_through_continuity": 0,
        "owner_closed_at_cutoff": 1,
        "owner_retained_at_cutoff": 0,
        "owner_released_after_continuity": 0,
    },
    RETAIN_NAS_OWNER_THROUGH_CONTINUITY_STRATEGY: {
        "close_at_cutoff": 0,
        "retain_through_continuity": 1,
        "owner_closed_at_cutoff": 0,
        "owner_retained_at_cutoff": 1,
        "owner_released_after_continuity": 1,
    },
}
RESERVE_SECOND_SAME_OWNER_IMS_WDS_START_STRATEGY = (
    "reserve-second-same-owner-ims-wds-start"
)
SEND_SECOND_SAME_OWNER_IMS_WDS_START_ONCE_STRATEGY = (
    "send-second-same-owner-ims-wds-start-once"
)
IMS_WDS_SECOND_START_STRATEGIES = {
    RESERVE_SECOND_SAME_OWNER_IMS_WDS_START_STRATEGY: {
        "reserve": 1,
        "send": 0,
        "response_successes": 0,
        "accepted": 0,
    },
    SEND_SECOND_SAME_OWNER_IMS_WDS_START_ONCE_STRATEGY: {
        "reserve": 0,
        "send": 1,
        "response_successes": 1,
        "accepted": 1,
    },
}

# The bounded syshealth responder is a forked child that shares the producer's
# stdout.  Its records can therefore cross a parent-side owner-release or
# readiness boundary, but the child itself still has one closed lifecycle.
# Parse and discard every dynamic value so such scheduling cannot become a
# public discriminator.
#
# @ref LLP 0157#v29-a0-plus63000-nas-owner-lifetime-discriminator — a valid
# asynchronous syshealth suffix may delay the next parent record, but cannot
# discharge or reorder the owner-release/readiness obligation.
_V29_CANONICAL_UINT_RE = rb"(?:0|[1-9][0-9]{0,9})"
_V29_CANONICAL_POSITIVE_RE = rb"(?:[1-9][0-9]{0,9})"
V29_SYSHEALTH_PREFIX = b"syshealth "
V29_SYSHEALTH_LAUNCHED_RE = re.compile(
    rb"syshealth result=launched pid=(" + _V29_CANONICAL_POSITIVE_RE + rb")"
)
V29_SYSHEALTH_FORK_FAILURE_RE = re.compile(
    rb"syshealth result=fork-failed errno=("
    + _V29_CANONICAL_POSITIVE_RE
    + rb")"
)
V29_SYSHEALTH_SETUP_FAILURE_RE = re.compile(
    rb"syshealth result=(socket-failed|getname-failed|publish-failed) "
    rb"errno=(" + _V29_CANONICAL_POSITIVE_RE + rb")"
)
V29_SYSHEALTH_PUBLISHED_RE = re.compile(
    rb"syshealth result=published service=60 version=1 instance=0 node=("
    + _V29_CANONICAL_UINT_RE
    + rb") port=("
    + _V29_CANONICAL_UINT_RE
    + rb")"
)
V29_SYSHEALTH_RECEIVE_FAILURE_RE = re.compile(
    rb"syshealth result=receive-failed errno=("
    + _V29_CANONICAL_POSITIVE_RE
    + rb") handled=("
    + _V29_CANONICAL_UINT_RE
    + rb")"
)
V29_SYSHEALTH_REPLY_FAILURE_RE = re.compile(
    rb"syshealth message=0x([0-9a-f]{4}) request_bytes=("
    + _V29_CANONICAL_UINT_RE
    + rb") result=reply-failed errno=("
    + _V29_CANONICAL_POSITIVE_RE
    + rb")"
)
V29_SYSHEALTH_ACKNOWLEDGED_RE = re.compile(
    rb"syshealth message=0x([0-9a-f]{4}) request_bytes=("
    + _V29_CANONICAL_UINT_RE
    + rb") result=acknowledged node=("
    + _V29_CANONICAL_UINT_RE
    + rb") port=("
    + _V29_CANONICAL_UINT_RE
    + rb") handled=("
    + _V29_CANONICAL_UINT_RE
    + rb")"
)
V29_SYSHEALTH_DONE_RE = re.compile(
    rb"syshealth result=done handled=("
    + _V29_CANONICAL_UINT_RE
    + rb") idle=("
    + _V29_CANONICAL_UINT_RE
    + rb")"
)

# @ref LLP 0157#v29-a0-plus63000-nas-owner-lifetime-discriminator — project
# only the fixed owner action and eventual close relation; descriptor values,
# queued indications, errno, and absolute timestamps never enter evidence.
NAS_OWNER_LIFETIME_CUTOFF_TERMINAL_RE = re.compile(
    rb"nas_owner_lifetime phase=cutoff-terminal "
    rb"strategy=(close-nas-owner-at-cutoff|retain-nas-owner-through-continuity) "
    rb"slot=7 boundary=cutoff-action result=complete "
    rb"cutoff_status=0 nas_requests_sent=5 nas_responses=5 "
    rb"nas_transactions_reserved=25 nas_slots_completed=7 "
    rb"nas_drain_checkpoints=15 nas_next_transaction=31 "
    rb"ims_wds_next_transaction=8 imsa_next_transaction=3 "
    rb"action_origin_age_ms=63000 action_deadline_ms=100 deadline_met=1 "
    rb"entry_wds_drains=1 owner_closed_at_cutoff=([01]) "
    rb"owner_retained_at_cutoff=([01])"
)
NAS_OWNER_LIFETIME_CUTOFF_TERMINAL_FIELD_NAMES = (
    "strategy",
    "slot",
    "boundary",
    "result",
    "cutoff_status",
    "nas_requests_sent",
    "nas_responses",
    "nas_transactions_reserved",
    "nas_slots_completed",
    "nas_drain_checkpoints",
    "nas_next_transaction",
    "ims_wds_next_transaction",
    "imsa_next_transaction",
    "action_origin_age_ms",
    "action_deadline_ms",
    "deadline_met",
    "entry_wds_drains",
    "owner_closed_at_cutoff",
    "owner_retained_at_cutoff",
)
NAS_OWNER_LIFETIME_CONTINUITY_RELEASE_RE = re.compile(
    rb"nas_owner_lifetime phase=continuity-release "
    rb"strategy=(close-nas-owner-at-cutoff|retain-nas-owner-through-continuity) "
    rb"boundary=continuity-release result=complete owner_lifetime_status=0 "
    rb"owner_released_after_continuity=([01]) total_close_calls=1"
)
NAS_OWNER_LIFETIME_CONTINUITY_RELEASE_FIELD_NAMES = (
    "strategy",
    "boundary",
    "result",
    "owner_lifetime_status",
    "owner_released_after_continuity",
    "total_close_calls",
)
NAS_OWNER_LIFETIME_INVALID_RE = re.compile(
    rb"nas_owner_lifetime phase=invalid "
    rb"strategy=(close-nas-owner-at-cutoff|retain-nas-owner-through-continuity) "
    rb"slot=(-1|7) boundary=(cutoff-action|continuity-release) "
    rb"reason=(internal-contract|clock-invalid|deadline-missed|wds-drain-invalid|wds-continuity-loss|owner-close-failed) "
    rb"failed_check=(terminal-progress|action-origin|action-deadline|entry-wds-drain|entry-wds-continuity|owner-action|continuity-release) "
    rb"owner_lifetime_status=([12]) "
    rb"nas_requests_sent=5 nas_responses=5 "
    rb"nas_transactions_reserved=25 nas_slots_completed=7 "
    rb"nas_drain_checkpoints=15 nas_next_transaction=31 "
    rb"ims_wds_next_transaction=8 imsa_next_transaction=3 "
    rb"action_origin_age_ms=63000 action_deadline_ms=100 "
    rb"deadline_met=([01]) entry_wds_drains=([01]) "
    rb"owner_closed_at_cutoff=([01]) owner_retained_at_cutoff=([01]) "
    rb"owner_released_after_continuity=([01]) total_close_calls=([01])"
)
NAS_OWNER_LIFETIME_INVALID_FIELD_NAMES = (
    "strategy",
    "slot",
    "boundary",
    "reason",
    "failed_check",
    "owner_lifetime_status",
    "nas_requests_sent",
    "nas_responses",
    "nas_transactions_reserved",
    "nas_slots_completed",
    "nas_drain_checkpoints",
    "nas_next_transaction",
    "ims_wds_next_transaction",
    "imsa_next_transaction",
    "action_origin_age_ms",
    "action_deadline_ms",
    "deadline_met",
    "entry_wds_drains",
    "owner_closed_at_cutoff",
    "owner_retained_at_cutoff",
    "owner_released_after_continuity",
    "total_close_calls",
)
NAS_OWNER_LIFETIME_CUTOFF_TERMINAL_V30_RE = re.compile(
    NAS_OWNER_LIFETIME_CUTOFF_TERMINAL_RE.pattern.replace(
        rb"ims_wds_next_transaction=8", rb"ims_wds_next_transaction=9"
    )
)
NAS_OWNER_LIFETIME_INVALID_V30_RE = re.compile(
    NAS_OWNER_LIFETIME_INVALID_RE.pattern.replace(
        rb"ims_wds_next_transaction=8", rb"ims_wds_next_transaction=9"
    )
)
NAS_OWNER_LIFETIME_INVALID_ALLOWLIST = (
    (
        "cutoff-action",
        (
            ("internal-contract", "terminal-progress"),
            ("clock-invalid", "action-origin"),
            ("deadline-missed", "action-deadline"),
            ("wds-drain-invalid", "entry-wds-drain"),
            ("wds-continuity-loss", "entry-wds-continuity"),
            ("internal-contract", "owner-action"),
            ("owner-close-failed", "owner-action"),
        ),
    ),
    (
        "continuity-release",
        (
            ("internal-contract", "continuity-release"),
            ("owner-close-failed", "continuity-release"),
        ),
    ),
)
_V29_NAS_OWNER_LIFETIME_INVALID_ALLOWED = {
    boundary: frozenset(pairs)
    for boundary, pairs in NAS_OWNER_LIFETIME_INVALID_ALLOWLIST
}
NAS_OWNER_LIFETIME_INVALID_DETAIL_FIELDS = (
    "boundary",
    "reason",
    "failed_check",
)

# Exact source-call-site rows.  The final six-tuple is, in order,
# deadline_met, entry_wds_drains, closed_at_cutoff, retained_at_cutoff,
# released_after_continuity, and total_close_calls.
_V29_NAS_OWNER_LIFETIME_INVALID_ROWS = frozenset(
    {
        # Common cutoff failures before the treatment is credited.
        *(
            (strategy, "cutoff-action", reason, check, status, progress)
            for strategy in NAS_OWNER_LIFETIME_STRATEGIES
            for reason, check, status, progress in (
                ("internal-contract", "terminal-progress", 1, (0, 0, 0, 0, 0, 0)),
                ("clock-invalid", "action-origin", 1, (0, 0, 0, 0, 0, 0)),
                ("deadline-missed", "action-deadline", 1, (0, 0, 0, 0, 0, 0)),
                ("wds-drain-invalid", "entry-wds-drain", 1, (0, 0, 0, 0, 0, 0)),
                ("wds-continuity-loss", "entry-wds-continuity", 2, (0, 1, 0, 0, 0, 0)),
                ("deadline-missed", "action-deadline", 1, (0, 1, 0, 0, 0, 0)),
            )
        ),
        (
            RETAIN_NAS_OWNER_THROUGH_CONTINUITY_STRATEGY,
            "cutoff-action",
            "internal-contract",
            "owner-action",
            1,
            (0, 1, 0, 0, 0, 0),
        ),
        (
            CLOSE_NAS_OWNER_AT_CUTOFF_STRATEGY,
            "cutoff-action",
            "owner-close-failed",
            "owner-action",
            1,
            (0, 1, 0, 0, 0, 1),
        ),
        (
            CLOSE_NAS_OWNER_AT_CUTOFF_STRATEGY,
            "cutoff-action",
            "deadline-missed",
            "action-deadline",
            1,
            (0, 1, 1, 0, 0, 1),
        ),
        (
            RETAIN_NAS_OWNER_THROUGH_CONTINUITY_STRATEGY,
            "cutoff-action",
            "deadline-missed",
            "action-deadline",
            1,
            (0, 1, 0, 1, 0, 0),
        ),
        (
            CLOSE_NAS_OWNER_AT_CUTOFF_STRATEGY,
            "continuity-release",
            "internal-contract",
            "continuity-release",
            1,
            (1, 1, 1, 0, 0, 1),
        ),
        (
            RETAIN_NAS_OWNER_THROUGH_CONTINUITY_STRATEGY,
            "continuity-release",
            "internal-contract",
            "continuity-release",
            1,
            (1, 1, 0, 1, 0, 0),
        ),
        (
            RETAIN_NAS_OWNER_THROUGH_CONTINUITY_STRATEGY,
            "continuity-release",
            "owner-close-failed",
            "continuity-release",
            1,
            (1, 1, 0, 1, 0, 1),
        ),
    }
)

IMS_WDS_OWNER_LIFETIME_CONTINUITY_INVALID_RE = re.compile(
    rb"ims_wds result=connection-continuity-invalid "
    rb"phase=nas-owner-lifetime attempt=7 boundary=cutoff-action "
    rb"status=(none|connected|unknown|disconnected|suspended|authenticating|reserved|mixed) "
    rb"reconfiguration=([01]) wrong_family=([01]) recovered=([01]) "
    rb"current_connected=([01]) malformed=([01]) drain=([01]) "
    rb"cause_shape=(none|basic|verbose|both) "
    rb"basic_end=(absent|client-end|network-end|regular-deactivation|filter-tft|other) "
    rb"verbose_type=(absent|mip|internal|cm|3gpp|ppp|ehrpd|ipv6|other) "
    rb"verbose_end=(absent|pdn-inactivity-timer|mpit-expired|network-initiated|app-preempted|regular-deactivation|data-policy|radio-mobility|resource-interface|filter-tft|auth-profile|protocol|protocol-timeout|client-end|explicit-deactivation|other) "
    rb"bearer_age_5s_bucket=(absent|[0-9]|1[0-9]|2[0-3]|24plus) "
    rb"final_age_3s_bucket=absent"
)

# @ref LLP 0157#v30-a0-plus46000-accepted-second-same-owner-ims-wds-start-discriminator
# — admit only the fixed tx8 reserve/send action and its closed acceptance
# relation.  The response handle, packet bytes, QMI error, indications, errno,
# and all absolute timestamps are parsed only into private FSM state or dropped.
IMS_WDS_SECOND_START_TERMINAL_RE = re.compile(
    rb"ims_wds_second_start phase=terminal "
    rb"strategy=(reserve-second-same-owner-ims-wds-start|send-second-same-owner-ims-wds-start-once) "
    rb"slot=5 boundary=action-terminal result=complete second_start_status=0 "
    rb"nas_requests_sent=5 nas_responses=5 nas_transactions_reserved=21 "
    rb"nas_slots_completed=5 nas_drain_checkpoints=12 "
    rb"nas_next_transaction=27 ims_wds_next_transaction=9 "
    rb"imsa_next_transaction=3 action_origin_offset_ms=46000 "
    rb"send_deadline_ms=100 response_window_ms=900 "
    rb"action_deadline_ms=1000 deadline_met=1 wds_drains=2 "
    rb"transactions_reserved=([01]) requests_sent=([01]) "
    rb"response_successes=([01]) accepted=([01])"
)
IMS_WDS_SECOND_START_TERMINAL_FIELD_NAMES = (
    "strategy",
    "slot",
    "boundary",
    "result",
    "second_start_status",
    "nas_requests_sent",
    "nas_responses",
    "nas_transactions_reserved",
    "nas_slots_completed",
    "nas_drain_checkpoints",
    "nas_next_transaction",
    "ims_wds_next_transaction",
    "imsa_next_transaction",
    "action_origin_offset_ms",
    "send_deadline_ms",
    "response_window_ms",
    "action_deadline_ms",
    "deadline_met",
    "wds_drains",
    "transactions_reserved",
    "requests_sent",
    "response_successes",
    "accepted",
)
IMS_WDS_SECOND_START_INVALID_RE = re.compile(
    rb"ims_wds_second_start phase=invalid "
    rb"strategy=(reserve-second-same-owner-ims-wds-start|send-second-same-owner-ims-wds-start-once) "
    rb"slot=5 boundary=(action-entry|action-window|action-terminal) "
    rb"reason=(internal-contract|clock-invalid|deadline-missed|wds-drain-invalid|wds-continuity-loss|wds-pump-invalid|start-send-failed|start-response-invalid|start-rejected) "
    rb"failed_check=(action-entry|action-origin|send-deadline|entry-wds-drain|entry-wds-continuity|start-reserve|start-request|start-send|action-window-rx|action-window-continuity|start-response-deadline|start-response|start-result|start-handle|exit-wds-drain|exit-wds-continuity|action-deadline) "
    rb"second_start_status=([12]) nas_requests_sent=5 nas_responses=5 "
    rb"nas_transactions_reserved=21 nas_slots_completed=5 "
    rb"nas_drain_checkpoints=12 nas_next_transaction=27 "
    rb"ims_wds_next_transaction=([89]) imsa_next_transaction=3 "
    rb"action_origin_offset_ms=46000 send_deadline_ms=100 "
    rb"response_window_ms=900 action_deadline_ms=1000 deadline_met=0 "
    rb"wds_drains=([0-2]) transactions_reserved=([01]) "
    rb"requests_sent=([01]) response_successes=([01]) accepted=([01])"
)
IMS_WDS_SECOND_START_INVALID_FIELD_NAMES = (
    "strategy",
    "slot",
    "boundary",
    "reason",
    "failed_check",
    "second_start_status",
    "nas_requests_sent",
    "nas_responses",
    "nas_transactions_reserved",
    "nas_slots_completed",
    "nas_drain_checkpoints",
    "nas_next_transaction",
    "ims_wds_next_transaction",
    "imsa_next_transaction",
    "action_origin_offset_ms",
    "send_deadline_ms",
    "response_window_ms",
    "action_deadline_ms",
    "deadline_met",
    "wds_drains",
    "transactions_reserved",
    "requests_sent",
    "response_successes",
    "accepted",
)
V36_IMS_WDS_SECOND_START_REJECTION_CLASSES = (
    "not-applicable",
    "canonical-no-effect",
    "canonical-other-error",
    "noncanonical-rejected-pair",
)
V36_IMS_WDS_SECOND_START_INVALID_RE = re.compile(
    rb"ims_wds_second_start phase=invalid "
    rb"strategy=(reserve-second-same-owner-ims-wds-start|send-second-same-owner-ims-wds-start-once) "
    rb"slot=5 boundary=(action-entry|action-window|action-terminal) "
    rb"reason=(internal-contract|clock-invalid|deadline-missed|wds-drain-invalid|wds-continuity-loss|wds-pump-invalid|start-send-failed|start-response-invalid|start-rejected) "
    rb"failed_check=(action-entry|action-origin|send-deadline|entry-wds-drain|entry-wds-continuity|start-reserve|start-request|start-send|action-window-rx|action-window-continuity|start-response-deadline|start-response|start-result|start-handle|exit-wds-drain|exit-wds-continuity|action-deadline) "
    rb"rejection_class=(not-applicable|canonical-no-effect|canonical-other-error|noncanonical-rejected-pair) "
    rb"second_start_status=([12]) nas_requests_sent=5 nas_responses=5 "
    rb"nas_transactions_reserved=21 nas_slots_completed=5 "
    rb"nas_drain_checkpoints=12 nas_next_transaction=27 "
    rb"ims_wds_next_transaction=([89]) imsa_next_transaction=3 "
    rb"action_origin_offset_ms=46000 send_deadline_ms=100 "
    rb"response_window_ms=900 action_deadline_ms=1000 deadline_met=0 "
    rb"wds_drains=([0-2]) transactions_reserved=([01]) "
    rb"requests_sent=([01]) response_successes=([01]) accepted=([01])"
)
V36_IMS_WDS_SECOND_START_INVALID_FIELD_NAMES = (
    *IMS_WDS_SECOND_START_INVALID_FIELD_NAMES[:5],
    "rejection_class",
    *IMS_WDS_SECOND_START_INVALID_FIELD_NAMES[5:],
)
IMS_WDS_SECOND_START_INVALID_ALLOWLIST = (
    (
        "action-entry",
        (
            ("internal-contract", "action-entry"),
            ("clock-invalid", "action-origin"),
            ("deadline-missed", "send-deadline"),
            ("wds-drain-invalid", "entry-wds-drain"),
            ("wds-continuity-loss", "entry-wds-continuity"),
            ("internal-contract", "start-reserve"),
            ("internal-contract", "start-request"),
            ("start-send-failed", "start-send"),
        ),
    ),
    (
        "action-window",
        (
            ("wds-pump-invalid", "action-window-rx"),
            ("wds-continuity-loss", "action-window-continuity"),
            ("deadline-missed", "start-response-deadline"),
            ("start-response-invalid", "start-response"),
            ("start-rejected", "start-result"),
            ("start-response-invalid", "start-handle"),
        ),
    ),
    (
        "action-terminal",
        (
            ("wds-drain-invalid", "exit-wds-drain"),
            ("wds-continuity-loss", "exit-wds-continuity"),
            ("deadline-missed", "action-deadline"),
        ),
    ),
)
_V30_IMS_WDS_SECOND_START_INVALID_ALLOWED = {
    boundary: frozenset(pairs)
    for boundary, pairs in IMS_WDS_SECOND_START_INVALID_ALLOWLIST
}
IMS_WDS_SECOND_START_INVALID_DETAIL_FIELDS = (
    "boundary",
    "reason",
    "failed_check",
)

# Exact producer call-site rows.  The final tuple is, in order,
# ims_wds_next_transaction, wds_drains, transactions_reserved, requests_sent,
# response_successes, accepted.  It deliberately retains distinct pre- and
# post-acceptance transition rows without exposing the received handle.
_V30_IMS_WDS_SECOND_START_INVALID_ROWS = frozenset(
    {
        *(
            (strategy, boundary, reason, check, status, progress)
            for strategy in IMS_WDS_SECOND_START_STRATEGIES
            for boundary, reason, check, status, progress in (
                ("action-entry", "internal-contract", "action-entry", 1, (8, 0, 0, 0, 0, 0)),
                ("action-entry", "clock-invalid", "action-origin", 1, (8, 0, 0, 0, 0, 0)),
                ("action-entry", "deadline-missed", "send-deadline", 1, (8, 0, 0, 0, 0, 0)),
                ("action-entry", "deadline-missed", "send-deadline", 1, (8, 1, 0, 0, 0, 0)),
                ("action-entry", "wds-drain-invalid", "entry-wds-drain", 1, (8, 0, 0, 0, 0, 0)),
                ("action-entry", "wds-continuity-loss", "entry-wds-continuity", 2, (8, 1, 0, 0, 0, 0)),
            )
        ),
        (
            RESERVE_SECOND_SAME_OWNER_IMS_WDS_START_STRATEGY,
            "action-entry", "internal-contract", "start-reserve", 1,
            (8, 1, 0, 0, 0, 0),
        ),
        *(
            (
                RESERVE_SECOND_SAME_OWNER_IMS_WDS_START_STRATEGY,
                boundary, reason, check, status, progress,
            )
            for boundary, reason, check, status, progress in (
                ("action-window", "wds-pump-invalid", "action-window-rx", 1, (9, 1, 1, 0, 0, 0)),
                ("action-window", "wds-continuity-loss", "action-window-continuity", 2, (9, 1, 1, 0, 0, 0)),
                ("action-terminal", "wds-drain-invalid", "exit-wds-drain", 1, (9, 1, 1, 0, 0, 0)),
                ("action-terminal", "wds-continuity-loss", "exit-wds-continuity", 2, (9, 2, 1, 0, 0, 0)),
                ("action-terminal", "deadline-missed", "action-deadline", 1, (9, 2, 1, 0, 0, 0)),
            )
        ),
        (
            SEND_SECOND_SAME_OWNER_IMS_WDS_START_ONCE_STRATEGY,
            "action-entry", "internal-contract", "start-request", 1,
            (8, 1, 0, 0, 0, 0),
        ),
        (
            SEND_SECOND_SAME_OWNER_IMS_WDS_START_ONCE_STRATEGY,
            "action-entry", "start-send-failed", "start-send", 1,
            (9, 1, 0, 0, 0, 0),
        ),
        *(
            (
                SEND_SECOND_SAME_OWNER_IMS_WDS_START_ONCE_STRATEGY,
                "action-window", reason, check, status, progress,
            )
            for reason, check, status in (
                ("wds-pump-invalid", "action-window-rx", 1),
                ("wds-continuity-loss", "action-window-continuity", 2),
            )
            for progress in ((9, 1, 0, 1, 0, 0), (9, 1, 0, 1, 1, 1))
        ),
        *(
            (
                SEND_SECOND_SAME_OWNER_IMS_WDS_START_ONCE_STRATEGY,
                "action-window", reason, check, 1,
                (9, 1, 0, 1, 0, 0),
            )
            for reason, check in (
                ("deadline-missed", "start-response-deadline"),
                ("start-response-invalid", "start-response"),
                ("start-rejected", "start-result"),
                ("start-response-invalid", "start-handle"),
            )
        ),
        *(
            (
                SEND_SECOND_SAME_OWNER_IMS_WDS_START_ONCE_STRATEGY,
                boundary, reason, check, status, progress,
            )
            for boundary, reason, check, status, progress in (
                ("action-terminal", "wds-drain-invalid", "exit-wds-drain", 1, (9, 1, 0, 1, 1, 1)),
                ("action-terminal", "wds-continuity-loss", "exit-wds-continuity", 2, (9, 2, 0, 1, 1, 1)),
                ("action-terminal", "deadline-missed", "action-deadline", 1, (9, 2, 0, 1, 1, 1)),
            )
        ),
    }
)

_V36_IMS_WDS_SECOND_START_REJECTION_TARGET = (
    SEND_SECOND_SAME_OWNER_IMS_WDS_START_ONCE_STRATEGY,
    "action-window",
    "start-rejected",
    "start-result",
    1,
    (9, 1, 0, 1, 0, 0),
)
_V36_IMS_WDS_SECOND_START_TARGET_REJECTION_CLASSES = (
    "canonical-no-effect",
    "canonical-other-error",
    "noncanonical-rejected-pair",
)
_V36_IMS_WDS_SECOND_START_INVALID_ROWS = frozenset(
    (
        strategy,
        boundary,
        reason,
        failed_check,
        rejection_class,
        status,
        progress,
    )
    for strategy, boundary, reason, failed_check, status, progress
    in _V30_IMS_WDS_SECOND_START_INVALID_ROWS
    for rejection_class in (
        _V36_IMS_WDS_SECOND_START_TARGET_REJECTION_CLASSES
        if (
            strategy,
            boundary,
            reason,
            failed_check,
            status,
            progress,
        )
        == _V36_IMS_WDS_SECOND_START_REJECTION_TARGET
        else ("not-applicable",)
    )
)
V36_IMS_WDS_SECOND_START_INVALID_ARM_DETAIL_ALLOWLIST = tuple(
    (
        strategy,
        tuple(
            sorted(
                {
                    (boundary, reason, failed_check, rejection_class)
                    for (
                        row_strategy,
                        boundary,
                        reason,
                        failed_check,
                        rejection_class,
                        _status,
                        _progress,
                    ) in _V36_IMS_WDS_SECOND_START_INVALID_ROWS
                    if row_strategy == strategy
                }
            )
        ),
    )
    for strategy in IMS_WDS_SECOND_START_STRATEGIES
)
V36_IMS_WDS_SECOND_START_INVALID_DETAIL_ALLOWLIST = tuple(
    sorted(
        {
            detail
            for _strategy, details
            in V36_IMS_WDS_SECOND_START_INVALID_ARM_DETAIL_ALLOWLIST
            for detail in details
        }
    )
)
_V36_IMS_WDS_SECOND_START_INVALID_ALLOWED = frozenset(
    V36_IMS_WDS_SECOND_START_INVALID_DETAIL_ALLOWLIST
)
V36_IMS_WDS_SECOND_START_INVALID_DETAIL_FIELDS = (
    "boundary",
    "reason",
    "failed_check",
    "rejection_class",
)

IMS_WDS_SECOND_START_CONTINUITY_INVALID_RE = re.compile(
    rb"ims_wds result=connection-continuity-invalid "
    rb"phase=ims-wds-second-start attempt=5 "
    rb"boundary=(action-entry|action-window|action-terminal) "
    rb"status=(none|connected|unknown|disconnected|suspended|authenticating|reserved|mixed) "
    rb"reconfiguration=([01]) wrong_family=([01]) recovered=([01]) "
    rb"current_connected=([01]) malformed=([01]) drain=([01]) "
    rb"cause_shape=(none|basic|verbose|both) "
    rb"basic_end=(absent|client-end|network-end|regular-deactivation|filter-tft|other) "
    rb"verbose_type=(absent|mip|internal|cm|3gpp|ppp|ehrpd|ipv6|other) "
    rb"verbose_end=(absent|pdn-inactivity-timer|mpit-expired|network-initiated|app-preempted|regular-deactivation|data-policy|radio-mobility|resource-interface|filter-tft|auth-profile|protocol|protocol-timeout|client-end|explicit-deactivation|other) "
    rb"bearer_age_5s_bucket=(absent|[0-9]|1[0-9]|2[0-3]|24plus) "
    rb"final_age_3s_bucket=absent"
)

# @ref LLP 0157#v26-c0-plus110-late-ims-router-solicitation-discriminator — the producer
# reports only a closed, source-local C0+110 s action projection.  No address,
# packet bytes, errno, response, or absolute/raw timestamp reaches public
# output; invalid detail retains only the canonical bounded origin offset and
# fixed contract ages/deadline.
IMS_LINK_LIVENESS_TERMINAL_RE = re.compile(
    rb"ims_link_liveness phase=terminal "
    rb"strategy=(reserve-late-ims-rs-once|send-late-ims-rs-once) "
    rb"slot=(0|[1-9][0-9]{0,5}) boundary=(slot-idle) result=(complete) "
    rb"liveness_status=(0|[1-9][0-9]{0,5}) "
    rb"nas_requests_sent=(0|[1-9][0-9]{0,5}) "
    rb"nas_responses=(0|[1-9][0-9]{0,5}) "
    rb"nas_transactions_reserved=(0|[1-9][0-9]{0,5}) "
    rb"nas_slots_completed=(0|[1-9][0-9]{0,5}) "
    rb"nas_drain_checkpoints=(0|[1-9][0-9]{0,5}) "
    rb"nas_next_transaction=(0|[1-9][0-9]{0,5}) "
    rb"ims_wds_next_transaction=(0|[1-9][0-9]{0,5}) "
    rb"imsa_next_transaction=(0|[1-9][0-9]{0,5}) "
    rb"first_connected_age_ms=(0|[1-9][0-9]{0,5}) "
    rb"action_origin_offset_ms=(0|[1-9][0-9]{0,5}) "
    rb"action_deadline_ms=(0|[1-9][0-9]{0,5}) "
    rb"deadline_met=([01]) interface_ready=([01]) source_ready=([01]) "
    rb"socket_ready=([01]) packet_ready=([01]) "
    rb"entry_wds_drains=(0|[1-9][0-9]{0,5}) packet_reserved=([01]) "
    rb"packet_sent=([01]) send_successes=(0|[1-9][0-9]{0,5})"
)
IMS_LINK_LIVENESS_INVALID_RE = re.compile(
    rb"ims_link_liveness phase=invalid "
    rb"strategy=(reserve-late-ims-rs-once|send-late-ims-rs-once) "
    rb"slot=(-1|4) boundary=(prepare|slot-idle) "
    rb"reason=(internal-contract|interface-not-ready|source-not-ready|socket-not-ready|packet-not-ready|clock-invalid|deadline-missed|wds-drain-invalid|wds-continuity-loss|send-failed|socket-close-failed) "
    rb"failed_check=(internal-contract|action-origin|interface-ready|source-ready|socket-ready|packet-ready|action-deadline|interface-revalidate|source-revalidate|entry-wds-drain|entry-wds-continuity|packet-reserve|packet-send|socket-close|terminal-progress) "
    rb"liveness_status=([12]) "
    rb"nas_requests_sent=(0|[1-9][0-9]{0,5}) "
    rb"nas_responses=(0|[1-9][0-9]{0,5}) "
    rb"nas_transactions_reserved=(0|[1-9][0-9]{0,5}) "
    rb"nas_slots_completed=(0|[1-9][0-9]{0,5}) "
    rb"nas_drain_checkpoints=(0|[1-9][0-9]{0,5}) "
    rb"nas_next_transaction=(0|[1-9][0-9]{0,5}) "
    rb"ims_wds_next_transaction=(0|[1-9][0-9]{0,5}) "
    rb"imsa_next_transaction=(0|[1-9][0-9]{0,5}) "
    rb"first_connected_age_ms=(0|[1-9][0-9]{0,5}) "
    rb"action_origin_offset_ms=(0|[1-9][0-9]{0,5}) "
    rb"action_deadline_ms=(0|[1-9][0-9]{0,5}) "
    rb"deadline_met=([01]) interface_ready=([01]) source_ready=([01]) "
    rb"socket_ready=([01]) packet_ready=([01]) "
    rb"entry_wds_drains=(0|[1-9][0-9]{0,5}) packet_reserved=([01]) "
    rb"packet_sent=([01]) send_successes=(0|[1-9][0-9]{0,5})"
)
IMS_LINK_LIVENESS_FIELD_NAMES = (
    "strategy",
    "slot",
    "boundary",
    "reason",
    "failed_check",
    "liveness_status",
    "nas_requests_sent",
    "nas_responses",
    "nas_transactions_reserved",
    "nas_slots_completed",
    "nas_drain_checkpoints",
    "nas_next_transaction",
    "ims_wds_next_transaction",
    "imsa_next_transaction",
    "first_connected_age_ms",
    "action_origin_offset_ms",
    "action_deadline_ms",
    "deadline_met",
    "interface_ready",
    "source_ready",
    "socket_ready",
    "packet_ready",
    "entry_wds_drains",
    "packet_reserved",
    "packet_sent",
    "send_successes",
)
IMS_LINK_LIVENESS_TERMINAL_FIELD_NAMES = (
    "strategy",
    "slot",
    "boundary",
    "result",
    *IMS_LINK_LIVENESS_FIELD_NAMES[5:],
)
IMS_LINK_LIVENESS_INVALID_BOUNDARIES = ("prepare", "slot-idle")
IMS_LINK_LIVENESS_INVALID_REASONS = (
    "internal-contract",
    "interface-not-ready",
    "source-not-ready",
    "socket-not-ready",
    "packet-not-ready",
    "clock-invalid",
    "deadline-missed",
    "wds-drain-invalid",
    "wds-continuity-loss",
    "send-failed",
    "socket-close-failed",
)
IMS_LINK_LIVENESS_INVALID_FAILED_CHECKS = (
    "internal-contract",
    "action-origin",
    "interface-ready",
    "source-ready",
    "socket-ready",
    "packet-ready",
    "action-deadline",
    "interface-revalidate",
    "source-revalidate",
    "entry-wds-drain",
    "entry-wds-continuity",
    "packet-reserve",
    "packet-send",
    "socket-close",
    "terminal-progress",
)
IMS_LINK_LIVENESS_INVALID_REASON_BY_CHECK = {
    "internal-contract": "internal-contract",
    "action-origin": "clock-invalid",
    "interface-ready": "interface-not-ready",
    "source-ready": "source-not-ready",
    "socket-ready": "socket-not-ready",
    "packet-ready": "packet-not-ready",
    "action-deadline": "deadline-missed",
    "interface-revalidate": "interface-not-ready",
    "source-revalidate": "source-not-ready",
    "entry-wds-drain": "wds-drain-invalid",
    "entry-wds-continuity": "wds-continuity-loss",
    "packet-reserve": "internal-contract",
    "packet-send": "send-failed",
    "socket-close": "socket-close-failed",
    "terminal-progress": "internal-contract",
}

# @ref LLP 0157#images-155-and-156-results-and-v23-nas-tail-query-discriminator
# — the cursor advances over both wire transactions and local reservations;
# equal cursors therefore never imply equal wire cardinality.
NAS_AUTO_REGISTER_PREFIX_RE = re.compile(
    rb"nas_auto_register phase=prefix-terminal "
    rb"strategy=(poll-nas-tail-24|reserve-nas-tail-24) "
    rb"result=complete common_prefix_requests=5 common_prefix_responses=5 "
    rb"nas_legacy_registration_one=0 nas_requests_sent=5 nas_responses=5 "
    rb"nas_transactions_reserved=0 nas_indications_consumed=(0|[1-9]|[1-5][0-9]|6[0-4]) "
    rb"nas_next_transaction=6 ims_wds_next_transaction=8 imsa_next_transaction=3"
)
NAS_AUTO_REGISTER_ENTRY_RE = re.compile(
    rb"nas_auto_register phase=entry "
    rb"strategy=(poll-nas-tail-24|reserve-nas-tail-24) "
    rb"slots=7 slot_ms=9000 request_window_ms=900 rx_cutoff_ms=1000 "
    rb"tail_cutoff_ms=63000 horizon_ms=111000 nas_receive_cap=64 "
    rb"ims_wds_drains=1 imsa_drain_checkpoints=1 "
    rb"nas_requests_sent=5 nas_responses=5 nas_transactions_reserved=0 "
    rb"nas_indications_consumed=(0|[1-9]|[1-5][0-9]|6[0-4]) "
    rb"nas_next_transaction=6 ims_wds_next_transaction=8 imsa_next_transaction=3"
)
NAS_AUTO_REGISTER_SLOT_RE = re.compile(
    rb"nas_auto_register phase=slot "
    rb"strategy=(poll-nas-tail-24|reserve-nas-tail-24) "
    rb"slot=([0-6]) boundary=slot-end request_sent=([0-4]) "
    rb"response_successes=([0-4]) transaction_reserved=([0-4]) "
    rb"nas_legacy_registration_one=([01]) "
    rb"nas_requests_sent=([0-9]|1[0-9]|2[0-9]) "
    rb"nas_responses=([0-9]|1[0-9]|2[0-9]) "
    rb"nas_transactions_reserved=([0-9]|1[0-9]|2[0-5]) nas_slots_completed=([1-7]) "
    rb"nas_drain_checkpoints=([2468]|1[024]) "
    rb"nas_indications_consumed=(0|[1-9]|[1-5][0-9]|6[0-4]) "
    rb"nas_next_transaction=(7|11|15|19|23|27|31) "
    rb"ims_wds_next_transaction=8 imsa_next_transaction=3"
)
NAS_AUTO_REGISTER_CUTOFF_RE = re.compile(
    rb"nas_auto_register phase=cutoff "
    rb"strategy=(poll-nas-tail-24|reserve-nas-tail-24) "
    rb"slot=7 boundary=window-end result=complete action_window_status=0 "
    rb"nas_requests_sent=(5|29) nas_responses=(5|29) "
    rb"nas_transactions_reserved=(1|25) nas_slots_completed=7 "
    rb"nas_drain_checkpoints=15 "
    rb"nas_indications_consumed=(0|[1-9]|[1-5][0-9]|6[0-4]) "
    rb"nas_next_transaction=31 owner_closed=1 "
    rb"ims_wds_next_transaction=8 imsa_next_transaction=3"
)
NAS_AUTO_REGISTER_CUTOFF_V29_RE = re.compile(
    rb"nas_auto_register phase=cutoff "
    rb"strategy=(reserve-nas-tail-24) "
    rb"slot=7 boundary=window-end result=complete action_window_status=0 "
    rb"nas_requests_sent=5 nas_responses=5 "
    rb"nas_transactions_reserved=25 nas_slots_completed=7 "
    rb"nas_drain_checkpoints=15 "
    rb"nas_indications_consumed=(0|[1-9]|[1-5][0-9]|6[0-4]) "
    rb"nas_next_transaction=31 owner_closed=([01]) "
    rb"ims_wds_next_transaction=8 imsa_next_transaction=3"
)
# V30 advances only the existing IMS-WDS owner's transaction cursor.  Keep
# historical regexes byte-for-byte and use closed v30 variants at the exact
# post-treatment records so old streams cannot be reinterpreted.
NAS_AUTO_REGISTER_SLOT_V30_RE = re.compile(
    NAS_AUTO_REGISTER_SLOT_RE.pattern.replace(
        rb"ims_wds_next_transaction=8",
        rb"ims_wds_next_transaction=([89])",
    )
)
NAS_AUTO_REGISTER_CUTOFF_V30_RE = re.compile(
    NAS_AUTO_REGISTER_CUTOFF_V29_RE.pattern.replace(
        rb"ims_wds_next_transaction=8", rb"ims_wds_next_transaction=9"
    )
)
_NAS_AUTO_REGISTER_INVALID_BOUNDARY_RE = (
    rb"prefix-open|prefix-bind-response|prefix-serving-response|"
    rb"prefix-system-response|prefix-signal-response|prefix-rf-band-response|"
    rb"entry-imsa-drain|entry-wds-drain|origin|slot-start|request-window|"
    rb"rx-cutoff|slot-end|window-end|owner-close"
)
_NAS_AUTO_REGISTER_INVALID_REASON_RE = (
    rb"internal-contract|lookup|transport|response-status|response-shape|"
    rb"serving-state|imsa-drain|wds-drain|wds-continuity|clock|deadline|"
    rb"unexpected-response|unexpected-packet-type|peer-mismatch|"
    rb"packet-oversize|wire-invalid|indication-cap|transaction|owner-close"
)
_NAS_AUTO_REGISTER_FAILED_CHECK_RE = (
    rb"internal-contract|prefix-open|prefix-bind-send|prefix-bind-response|"
    rb"prefix-serving-send|prefix-serving-response|prefix-system-send|"
    rb"prefix-system-response|prefix-signal-send|prefix-signal-response|"
    rb"prefix-rf-band-send|prefix-rf-band-response|entry-imsa-drain|"
    rb"entry-wds-drain|entry-wds-continuity|origin-clock|slot-start-clock|"
    rb"slot-start-deadline|treatment-reserve|request-send|request-response|"
    rb"request-window-rx|request-window-deadline|rx-cutoff-rx|"
    rb"rx-cutoff-deadline|slot-end-deadline|transaction|window-end-clock|"
    rb"window-end-deadline|window-end-rx|owner-close"
)
NAS_AUTO_REGISTER_INVALID_RE = re.compile(
    rb"nas_auto_register phase=invalid "
    rb"strategy=(poll-nas-tail-24|reserve-nas-tail-24) "
    rb"slot=(-1|[0-7]) boundary=("
    + _NAS_AUTO_REGISTER_INVALID_BOUNDARY_RE
    + rb") reason=("
    + _NAS_AUTO_REGISTER_INVALID_REASON_RE
    + rb") failed_check=("
    + _NAS_AUTO_REGISTER_FAILED_CHECK_RE
    + rb") action_window_status=([12]) "
    rb"nas_requests_sent=([0-9]|1[0-9]|2[0-9]) "
    rb"nas_responses=([0-9]|1[0-9]|2[0-9]) "
    rb"nas_transactions_reserved=([0-9]|1[0-9]|2[0-5]) nas_slots_completed=([0-7]) "
    rb"nas_drain_checkpoints=(0|[1-9]|1[0-5]) "
    rb"nas_indications_consumed=(0|[1-9]|[1-5][0-9]|6[0-4]) "
    rb"nas_legacy_registration_one=([01]) "
    rb"nas_next_transaction=([1-9]|[12][0-9]|3[01]) owner_closed=([01]) "
    rb"ims_wds_drains=([01]) imsa_drain_checkpoints=([01]) "
    rb"ims_wds_next_transaction=8 imsa_next_transaction=3"
)
NAS_AUTO_REGISTER_INVALID_V30_RE = re.compile(
    NAS_AUTO_REGISTER_INVALID_RE.pattern.replace(
        rb"ims_wds_next_transaction=8",
        rb"ims_wds_next_transaction=([89])",
    )
)
NAS_AUTO_REGISTER_CONTINUITY_ENTRY_RE = re.compile(
    rb"nas_auto_register_continuity phase=entry "
    rb"strategy=(poll-nas-tail-24|reserve-nas-tail-24) "
    rb"boundary=final-entry result=begin nas_next_transaction=31 "
    rb"ims_wds_next_transaction=8 imsa_next_transaction=3"
)

_CONTINUITY_STATUS_RE = (
    rb"none|connected|unknown|disconnected|suspended|authenticating|reserved|mixed"
)
_CONTINUITY_CAUSE_SHAPE_RE = rb"none|basic|verbose|both"
_CONTINUITY_BASIC_END_RE = (
    rb"absent|client-end|network-end|regular-deactivation|filter-tft|other"
)
_CONTINUITY_VERBOSE_TYPE_RE = (
    rb"absent|mip|internal|cm|3gpp|ppp|ehrpd|ipv6|other"
)
_CONTINUITY_VERBOSE_END_RE = (
    rb"absent|pdn-inactivity-timer|mpit-expired|network-initiated|"
    rb"app-preempted|regular-deactivation|data-policy|radio-mobility|"
    rb"resource-interface|filter-tft|auth-profile|protocol|protocol-timeout|"
    rb"client-end|explicit-deactivation|other"
)
NAS_AUTO_REGISTER_CONTINUITY_TERMINAL_RE = re.compile(
    rb"nas_auto_register_continuity phase=terminal "
    rb"strategy=(poll-nas-tail-24|reserve-nas-tail-24) "
    rb"boundary=(final-entry|slot-start|slot-post-subslots|final-cutoff) "
    rb"result=(target-disconnected|non-target|survived) "
    rb"continuity_status=([023]) "
    rb"final_slots_completed=(0|[1-9]|1[0-6]) "
    rb"final_wds_drains=(0|[1-9]|[12][0-9]|3[0-3]) status=("
    + _CONTINUITY_STATUS_RE
    + rb") reconfiguration=([01]) wrong_family=([01]) recovered=([01]) "
    rb"current_connected=([01]) malformed=0 drain=0 cause_shape=("
    + _CONTINUITY_CAUSE_SHAPE_RE
    + rb") basic_end=("
    + _CONTINUITY_BASIC_END_RE
    + rb") verbose_type=("
    + _CONTINUITY_VERBOSE_TYPE_RE
    + rb") verbose_end=("
    + _CONTINUITY_VERBOSE_END_RE
    + rb") bearer_age_5s_bucket=(absent|[0-9]|1[0-9]|2[0-3]|24plus) "
    rb"final_age_3s_bucket=(absent|[0-9]|1[0-5]|16plus) "
    rb"nas_next_transaction=31 ims_wds_next_transaction=8 "
    rb"imsa_next_transaction=3"
)
NAS_AUTO_REGISTER_CONTINUITY_INVALID_RE = re.compile(
    rb"nas_auto_register_continuity phase=invalid "
    rb"strategy=(poll-nas-tail-24|reserve-nas-tail-24) "
    rb"boundary=(final-entry|slot-start|slot-post-subslots|final-cutoff) "
    rb"result=infrastructure-invalid continuity_status=1 "
    rb"final_slots_completed=(0|[1-9]|1[0-6]) "
    rb"final_wds_drains=(0|[1-9]|[12][0-9]|3[0-3]) status=("
    + _CONTINUITY_STATUS_RE
    + rb") reconfiguration=([01]) wrong_family=([01]) recovered=([01]) "
    rb"current_connected=([01]) malformed=([01]) drain=([01]) cause_shape=("
    + _CONTINUITY_CAUSE_SHAPE_RE
    + rb") basic_end=("
    + _CONTINUITY_BASIC_END_RE
    + rb") verbose_type=("
    + _CONTINUITY_VERBOSE_TYPE_RE
    + rb") verbose_end=("
    + _CONTINUITY_VERBOSE_END_RE
    + rb") bearer_age_5s_bucket=(absent|[0-9]|1[0-9]|2[0-3]|24plus) "
    rb"final_age_3s_bucket=(absent|[0-9]|1[0-5]|16plus) "
    rb"nas_next_transaction=31 ims_wds_next_transaction=8 "
    rb"imsa_next_transaction=3"
)
NAS_AUTO_REGISTER_CONTINUITY_ENTRY_V30_RE = re.compile(
    NAS_AUTO_REGISTER_CONTINUITY_ENTRY_RE.pattern.replace(
        rb"ims_wds_next_transaction=8", rb"ims_wds_next_transaction=9"
    )
)
NAS_AUTO_REGISTER_CONTINUITY_TERMINAL_V30_RE = re.compile(
    NAS_AUTO_REGISTER_CONTINUITY_TERMINAL_RE.pattern.replace(
        rb"ims_wds_next_transaction=8", rb"ims_wds_next_transaction=9"
    )
)
NAS_AUTO_REGISTER_CONTINUITY_INVALID_V30_RE = re.compile(
    NAS_AUTO_REGISTER_CONTINUITY_INVALID_RE.pattern.replace(
        rb"ims_wds_next_transaction=8", rb"ims_wds_next_transaction=9"
    )
)
NAS_AUTO_REGISTER_READINESS_SLOT_RE = re.compile(
    rb"nas_auto_register_readiness phase=slot "
    rb"strategy=(poll-nas-tail-24|reserve-nas-tail-24) "
    rb"slot=([01]) boundary=slot-end query=(registration|voice) "
    rb"response_success=1 registration_ready=([01]) voice_ready_wwan=([01]) "
    rb"slots_completed=([12]) imsa_next_transaction=([45])"
)
NAS_AUTO_REGISTER_READINESS_TERMINAL_RE = re.compile(
    rb"nas_auto_register_readiness phase=terminal "
    rb"strategy=(poll-nas-tail-24|reserve-nas-tail-24) "
    rb"result=complete readiness_status=0 slots_completed=2 "
    rb"registration_requests=1 voice_requests=1 response_successes=2 "
    rb"registration_ready=([01]) voice_ready_wwan=([01]) "
    rb"imsa_next_transaction=5"
)
_NAS_READINESS_INVALID_BOUNDARY_RE = (
    rb"entry|registration-request|registration-slot-end|voice-request|"
    rb"voice-slot-end|terminal"
)
_NAS_READINESS_INVALID_REASON_RE = (
    rb"internal-contract|clock|deadline|transport|peer-mismatch|packet-oversize|"
    rb"wire-invalid|unexpected-response|unexpected-packet-type|"
    rb"unexpected-indication|indication-cap|response-status|response-shape|"
    rb"transaction"
)
_NAS_READINESS_FAILED_CHECK_RE = (
    rb"internal-contract|entry-transaction|origin-clock|slot-start-deadline|"
    rb"request-send|request-response|request-window-rx|slot-end-rx|"
    rb"slot-end-deadline|terminal-transaction"
)
NAS_AUTO_REGISTER_READINESS_INVALID_RE = re.compile(
    rb"nas_auto_register_readiness phase=invalid "
    rb"strategy=(poll-nas-tail-24|reserve-nas-tail-24) "
    rb"slot=(-1|[0-2]) boundary=("
    + _NAS_READINESS_INVALID_BOUNDARY_RE
    + rb") reason=("
    + _NAS_READINESS_INVALID_REASON_RE
    + rb") failed_check=("
    + _NAS_READINESS_FAILED_CHECK_RE
    + rb") readiness_status=1 slots_completed=([0-2]) "
    rb"registration_requests=([0-2]) voice_requests=([0-2]) "
    rb"response_successes=([0-2]) registration_ready=([01]) "
    rb"voice_ready_wwan=([01]) imsa_next_transaction=([3-5])"
)

CONTINUITY_BOUNDARY_CODES = {
    "final-entry": 1,
    "slot-start": 2,
    "slot-post-subslots": 3,
    "final-cutoff": 4,
}
CONTINUITY_STATUS_CODES = {
    "none": 0,
    "connected": 1,
    "unknown": 2,
    "disconnected": 3,
    "suspended": 4,
    "authenticating": 5,
    "reserved": 6,
    "mixed": 7,
}
CONTINUITY_CAUSE_SHAPE_CODES = {
    "none": 0,
    "basic": 1,
    "verbose": 2,
    "both": 3,
}
CONTINUITY_BASIC_END_CODES = {
    "absent": 0,
    "client-end": 1,
    "network-end": 2,
    "regular-deactivation": 3,
    "filter-tft": 4,
    "other": 5,
}
CONTINUITY_VERBOSE_TYPE_CODES = {
    "absent": 0,
    "mip": 1,
    "internal": 2,
    "cm": 3,
    "3gpp": 4,
    "ppp": 5,
    "ehrpd": 6,
    "ipv6": 7,
    "other": 8,
}
CONTINUITY_VERBOSE_END_CODES = {
    value: index
    for index, value in enumerate(
        (
            "absent",
            "pdn-inactivity-timer",
            "mpit-expired",
            "network-initiated",
            "app-preempted",
            "regular-deactivation",
            "data-policy",
            "radio-mobility",
            "resource-interface",
            "filter-tft",
            "auth-profile",
            "protocol",
            "protocol-timeout",
            "client-end",
            "explicit-deactivation",
            "other",
        )
    )
}
PRE_WINDOW_STRATEGIES = {
    "query-imsa-registration-60x1s": {
        "query": 1,
        "quiet": 0,
        "requests": 60,
        "responses": 60,
        "present": 60,
        "transaction_delta": 60,
        "final_transaction": 63,
    },
    "quiet-imsa-rx-60x1s": {
        "query": 0,
        "quiet": 1,
        "requests": 0,
        "responses": 0,
        "present": 0,
        "transaction_delta": 0,
        "final_transaction": 3,
    },
}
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

IMSA_PRE_WINDOW_ENTRY_RE = re.compile(
    rb"imsa_pre_window phase=entry "
    rb"strategy=(query-imsa-registration-60x1s|quiet-imsa-rx-60x1s) "
    rb"slots=60 slot_ms=1000 request_deadline_ms=900 max_late_ms=100 "
    rb"window_ms=60000 scheduled_imsa_drain_checkpoints=61 "
    rb"scheduled_ims_wds_drains=2 imsa_drain_checkpoints=1 "
    rb"ims_wds_drains=1 imsa_next_transaction=3 "
    rb"ims_wds_next_transaction=8"
)
IMSA_PRE_WINDOW_SLOT_RE = re.compile(
    rb"imsa_pre_window phase=slot "
    rb"strategy=(query-imsa-registration-60x1s|quiet-imsa-rx-60x1s) "
    rb"slot=(0|[1-9]|[1-5][0-9]) boundary=slot-end "
    rb"request_sent=([01]) response_success=([01]) "
    rb"registration_present=([01]) registration_zero=([01]) "
    rb"slots_completed=(0|[1-9]|[1-5][0-9]|60) "
    rb"imsa_drain_checkpoints=(0|[1-9]|[1-5][0-9]|6[01]) "
    rb"ims_wds_drains=([0-2]) "
    rb"imsa_registration_requests=(0|[1-9]|[1-5][0-9]|60) "
    rb"imsa_response_successes=(0|[1-9]|[1-5][0-9]|60) "
    rb"imsa_registration_present=(0|[1-9]|[1-5][0-9]|60) "
    rb"imsa_registration_nonzero=([01]) "
    rb"imsa_next_transaction=(3|[4-9]|[1-5][0-9]|6[0-3]) "
    rb"ims_wds_next_transaction=8"
)
IMSA_PRE_WINDOW_TERMINAL_RE = re.compile(
    rb"imsa_pre_window phase=terminal "
    rb"strategy=(query-imsa-registration-60x1s|quiet-imsa-rx-60x1s) "
    rb"slot=60 boundary=window-end result=complete pre_window_status=0 "
    rb"slots_completed=60 imsa_drain_checkpoints=61 ims_wds_drains=2 "
    rb"imsa_registration_requests=(0|60) "
    rb"imsa_response_successes=(0|60) "
    rb"imsa_registration_present=(0|60) "
    rb"imsa_registration_nonzero=0 imsa_transaction_delta=(0|60) "
    rb"ims_wds_transaction_delta=0 imsa_next_transaction=(3|63) "
    rb"ims_wds_next_transaction=8"
)
IMSA_PRE_WINDOW_POST_DELAY_RE = re.compile(
    rb"imsa_pre_window phase=post-delay "
    rb"strategy=(query-imsa-registration-60x1s|quiet-imsa-rx-60x1s) "
    rb"delay_ms=8000 result=complete imsa_next_transaction=(3|63) "
    rb"ims_wds_next_transaction=8"
)
PRE_WINDOW_FAILED_CHECKS = frozenset(
    {
        "internal-contract",
        "entry-imsa-drain",
        "entry-wds-drain",
        "entry-wds-continuity",
        "origin-clock",
        "slot-start-clock",
        "slot-start-deadline",
        "registration-send",
        "registration-response",
        "registration-missing",
        "registration-nonzero",
        "request-window-rx",
        "request-window-deadline",
        "slot-end-rx",
        "slot-end-deadline",
        "unexpected-response",
        "transaction",
        "cutoff-clock",
        "cutoff-wds-drain",
        "cutoff-wds-continuity",
        "post-delay-clock",
        "post-delay-deadline",
    }
)
_PRE_WINDOW_FAILED_CHECK_RE = b"|".join(
    re.escape(check.encode("ascii")) for check in sorted(PRE_WINDOW_FAILED_CHECKS)
)
# @ref LLP 0157#v18-imsa-message-identity-and-entry-drain-classification —
# retain only a producer-reachable closed class and bounded indication count.
ENTRY_IMSA_DRAIN_FAILURE_CLASSES = (
    "receive-stopped",
    "receive-transport",
    "peer-mismatch",
    "packet-oversize",
    "wire-invalid",
    "unexpected-indication",
    "indication-cap",
    "unexpected-bootstrap-bind-response",
    "unexpected-bootstrap-indications-response",
    "unexpected-other-response",
    "unexpected-packet-type",
)
_ENTRY_IMSA_DRAIN_FAILURE_CLASS_RE = b"|".join(
    re.escape(value.encode("ascii"))
    for value in ENTRY_IMSA_DRAIN_FAILURE_CLASSES
)
IMSA_PRE_WINDOW_INVALID_RE = re.compile(
    rb"imsa_pre_window phase=invalid "
    rb"strategy=(query-imsa-registration-60x1s|quiet-imsa-rx-60x1s) "
    rb"slot=(-1|0|[1-9]|[1-5][0-9]|60) "
    rb"boundary=(entry|slot-start|request-window|slot-end|window-end|post-delay) "
    rb"reason=(internal-contract|clock|deadline|imsa-drain|unexpected-response|registration-transport|registration-response|registration-missing|registration-nonzero|transaction|wds-drain|wds-continuity|observer) "
    rb"failed_check=(" + _PRE_WINDOW_FAILED_CHECK_RE + rb") "
    rb"pre_window_status=([12]) "
    rb"slots_completed=(0|[1-9]|[1-5][0-9]|60) "
    rb"imsa_drain_checkpoints=(0|[1-9]|[1-5][0-9]|6[01]) "
    rb"ims_wds_drains=([0-2]) "
    rb"imsa_registration_requests=(0|[1-9]|[1-5][0-9]|60) "
    rb"imsa_response_successes=(0|[1-9]|[1-5][0-9]|60) "
    rb"imsa_registration_present=(0|[1-9]|[1-5][0-9]|60) "
    rb"imsa_registration_nonzero=([01]) "
    rb"imsa_next_transaction=(0|[1-9]|[1-5][0-9]|6[0-3]) "
    rb"ims_wds_next_transaction=8"
    rb"(?: entry_imsa_drain_failure_class=("
    + _ENTRY_IMSA_DRAIN_FAILURE_CLASS_RE
    + rb") entry_imsa_indications_consumed=(0|[1-9]|[1-5][0-9]|6[0-4]))?"
)
IMS_WDS_PRE_WINDOW_CONTINUITY_INVALID_RE = re.compile(
    rb"ims_wds result=connection-continuity-invalid phase=pre-window "
    rb"attempt=(-1|60) boundary=(entry|window-end) "
    rb"status=(none|connected|unknown|disconnected|suspended|authenticating|reserved|mixed) "
    rb"reconfiguration=([01]) wrong_family=([01]) recovered=([01]) "
    rb"current_connected=([01]) malformed=([01]) drain=([01]) "
    rb"cause_shape=(none|basic|verbose|both) "
    rb"basic_end=(absent|client-end|network-end|regular-deactivation|filter-tft|other) "
    rb"verbose_type=(absent|mip|internal|cm|3gpp|ppp|ehrpd|ipv6|other) "
    rb"verbose_end=(absent|pdn-inactivity-timer|mpit-expired|network-initiated|app-preempted|regular-deactivation|data-policy|radio-mobility|resource-interface|filter-tft|auth-profile|protocol|protocol-timeout|client-end|explicit-deactivation|other) "
    rb"bearer_age_5s_bucket=(absent|[0-9]|1[0-9]|2[0-3]|24plus) "
    rb"final_age_3s_bucket=absent"
)
IMS_WDS_NAS_AUTO_REGISTER_CONTINUITY_RE = re.compile(
    rb"ims_wds result=connection-continuity-invalid "
    rb"phase=nas-auto-register attempt=-1 boundary=entry "
    rb"status=(none|connected|unknown|disconnected|suspended|authenticating|reserved|mixed) "
    rb"reconfiguration=([01]) wrong_family=([01]) recovered=([01]) "
    rb"current_connected=([01]) malformed=([01]) drain=([01]) "
    rb"cause_shape=(none|basic|verbose|both) "
    rb"basic_end=(absent|client-end|network-end|regular-deactivation|filter-tft|other) "
    rb"verbose_type=(absent|mip|internal|cm|3gpp|ppp|ehrpd|ipv6|other) "
    rb"verbose_end=(absent|pdn-inactivity-timer|mpit-expired|network-initiated|app-preempted|regular-deactivation|data-policy|radio-mobility|resource-interface|filter-tft|auth-profile|protocol|protocol-timeout|client-end|explicit-deactivation|other) "
    rb"bearer_age_5s_bucket=(absent|[0-9]|1[0-9]|2[0-3]|24plus) "
    rb"final_age_3s_bucket=absent"
)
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
_V16_FINAL_OBSERVATION_FAILED_CHECKS = (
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
FINAL_OBSERVATION_FAILED_CHECKS = (
    *_V16_FINAL_OBSERVATION_FAILED_CHECKS[:40],
    "pre-window-incomplete",
    *_V16_FINAL_OBSERVATION_FAILED_CHECKS[45:51],
    "entry-imsa-transaction-mismatch",
    *_V16_FINAL_OBSERVATION_FAILED_CHECKS[52:],
)
# @ref LLP 0157#v17-pre-window-imsa-package-discriminator — before PRE, the
# exact first-failure position determines whether IMSA initialization already
# fixed the next transaction at 3; the QoS invariant cannot be first.
_PRE_NOT_ATTEMPTED_FAILED_CHECK_ORDER = tuple(
    check
    for check in FINAL_OBSERVATION_FAILED_CHECKS[2:40]
    if check != "ims-owner-dfs-qos-invariant"
)
PRE_NOT_ATTEMPTED_FAILED_CHECKS = frozenset(
    _PRE_NOT_ATTEMPTED_FAILED_CHECK_ORDER
)
PRE_NOT_ATTEMPTED_IMSA_TRANSACTION_THREE_CHECKS = frozenset(
    check
    for check in _PRE_NOT_ATTEMPTED_FAILED_CHECK_ORDER
    if FINAL_OBSERVATION_FAILED_CHECKS.index(check)
    > FINAL_OBSERVATION_FAILED_CHECKS.index("bootstrap-init-imsa")
)
# @ref LLP 0157#v17-pre-window-imsa-package-discriminator — a completed PRE
# is itself proof of the owner/data dependency chain and the unchanged live
# descriptor, observer, and transaction state; contradictory first failures
# are producer-impossible evidence rather than diagnostic outcomes.
PRE_COMPLETION_IMPOSSIBLE_FAILED_CHECKS = frozenset(
    {
        "internal-contract",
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
        "ims-owner-dfs-wds",
        "ims-owner-dfs-qos-invariant",
        "ims-owner-dfs-link-observer",
        "ims-owner-dfs-wds-policy",
        "ims-owner-dfs-ipa-filter",
        "ims-owner-dfs-policy",
        "post-dfs-settings-link",
        "pre-window-incomplete",
        "pre-window-dfs-socket-prepare",
        "pre-window-dfs-socket-query",
        "entry-imsa-fd",
        "entry-ims-wds-fd",
        "entry-imsa-transaction-mismatch",
        "entry-ims-wds-transaction-not-8",
        "entry-observer-unseen",
        "entry-observer-transition",
        "entry-observer-malformed",
        "entry-observer-reconfiguration",
        "entry-observer-wrong-family",
        "entry-observer-failed",
        "entry-observer-not-current",
    }
)
_FINAL_OBSERVATION_FAILED_CHECK_RE = b"|".join(
    re.escape(check.encode("ascii"))
    for check in _V16_FINAL_OBSERVATION_FAILED_CHECKS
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

V17_OUTPUT_ORDER = (
    *V9_OUTPUT_ORDER[:10],
    "imsa_pre_query_strategy",
    "imsa_pre_quiet_strategy",
    "imsa_pre_entry",
    "imsa_pre_slot_records",
    "imsa_pre_terminal",
    "imsa_pre_window_status",
    "imsa_pre_post_delay",
    "imsa_pre_slots_completed",
    "imsa_pre_drain_checkpoints",
    "ims_wds_pre_window_drains",
    "imsa_pre_registration_requests",
    "imsa_pre_response_successes",
    "imsa_pre_registration_present",
    "imsa_pre_registration_nonzero",
    "imsa_pre_transaction_delta",
    "ims_wds_pre_window_transaction_delta",
    "imsa_pre_final_transaction",
    *V9_OUTPUT_ORDER[17:42],
    "legacy_nas_attempts",
    *V9_OUTPUT_ORDER[42:],
)
V17_OUTPUT_ORDER = tuple(
    name
    for name in V17_OUTPUT_ORDER
    if name not in {"imsa_pre_gate_success", "dfs_socket_path_success"}
)

V19_OUTPUT_ORDER = (
    *V17_OUTPUT_ORDER[:10],
    "imsa_pre_quiet_strategy",
    *V17_OUTPUT_ORDER[12:27],
    "nas_tail_poll24_strategy",
    "nas_tail_reserve24_strategy",
    "nas_auto_register_prefix_terminal",
    "nas_auto_register_entry",
    "nas_auto_register_slot_records",
    "nas_auto_register_cutoff",
    "nas_auto_register_window_status",
    "nas_auto_register_slots_completed",
    "nas_auto_register_drain_checkpoints",
    "nas_auto_register_entry_wds_drains",
    "nas_auto_register_entry_imsa_drains",
    "nas_auto_register_common_prefix_requests",
    "nas_auto_register_common_prefix_responses",
    "nas_auto_register_action_requests",
    "nas_auto_register_action_responses",
    "nas_tail_transactions_reserved",
    "nas_tail_groups",
    "nas_tail_requests",
    "nas_tail_responses",
    "nas_auto_register_total_requests",
    "nas_auto_register_total_responses",
    "nas_auto_register_indications_consumed",
    "nas_auto_register_owner_closed",
    "nas_auto_register_final_transaction",
    "nas_legacy_registration_one",
    *V17_OUTPUT_ORDER[27:41],
    "nas_auto_register_continuity_entry",
    "nas_auto_register_continuity_terminal",
    "nas_auto_register_continuity_survived",
    "nas_auto_register_primary_disconnect",
    "nas_auto_register_non_target_semantic",
    "nas_auto_register_continuity_boundary_code",
    "nas_auto_register_continuity_status_code",
    "nas_auto_register_continuity_reconfiguration",
    "nas_auto_register_continuity_wrong_family",
    "nas_auto_register_continuity_recovered",
    "nas_auto_register_continuity_current_connected",
    "nas_auto_register_continuity_cause_shape_code",
    "nas_auto_register_continuity_basic_end_code",
    "nas_auto_register_continuity_verbose_type_code",
    "nas_auto_register_continuity_verbose_end_code",
    "nas_auto_register_continuity_bearer_age_code",
    "nas_auto_register_continuity_final_age_code",
    "nas_auto_register_continuity_final_slots_completed",
    "nas_auto_register_continuity_final_wds_drains",
    "nas_auto_register_readiness_applicable",
    "nas_auto_register_readiness_slot_records",
    "nas_auto_register_readiness_terminal",
    "nas_auto_register_readiness_status",
    "nas_auto_register_readiness_registration_requests",
    "nas_auto_register_readiness_voice_requests",
    "nas_auto_register_readiness_response_successes",
    "nas_auto_register_registration_ready",
    "nas_auto_register_voice_ready_wwan",
    "nas_auto_register_readiness_final_transaction",
    *(
        name
        for name in V17_OUTPUT_ORDER[41:]
        if name
        not in {
            "legacy_nas_terminal",
            "legacy_nas_attempts",
            "nas_legacy_registration_one",
        }
    ),
)
V23_OUTPUT_ORDER = V19_OUTPUT_ORDER
V25_OUTPUT_ORDER = V23_OUTPUT_ORDER
V26_IMS_LINK_LIVENESS_OUTPUT_FIELDS = (
    "ims_link_liveness_reserve_rs_strategy",
    "ims_link_liveness_send_rs_strategy",
    "ims_link_liveness_terminal",
    "ims_link_liveness_slot",
    "ims_link_liveness_deadline_met",
    "ims_link_liveness_entry_wds_drains",
    "ims_link_liveness_packets_reserved",
    "ims_link_liveness_packets_sent",
    "ims_link_liveness_send_successes",
)
_V26_IMS_LINK_LIVENESS_OUTPUT_INDEX = (
    V25_OUTPUT_ORDER.index("nas_legacy_registration_one") + 1
)
V26_OUTPUT_ORDER = (
    *V25_OUTPUT_ORDER[:_V26_IMS_LINK_LIVENESS_OUTPUT_INDEX],
    *V26_IMS_LINK_LIVENESS_OUTPUT_FIELDS,
    *V25_OUTPUT_ORDER[_V26_IMS_LINK_LIVENESS_OUTPUT_INDEX:],
)
V27_OUTPUT_ORDER = V26_OUTPUT_ORDER
V28_OUTPUT_ORDER = V27_OUTPUT_ORDER
V29_NAS_OWNER_LIFETIME_OUTPUT_FIELDS = (
    "nas_owner_lifetime_close_at_cutoff_strategy",
    "nas_owner_lifetime_retain_through_continuity_strategy",
    "nas_owner_lifetime_cutoff_terminal",
    "nas_owner_lifetime_deadline_met",
    "nas_owner_lifetime_entry_wds_drains",
    "nas_owner_lifetime_owner_closed_at_cutoff",
    "nas_owner_lifetime_owner_retained_at_cutoff",
    "nas_owner_lifetime_owner_released_after_continuity",
    "nas_owner_lifetime_total_close_calls",
)
_V29_NAS_OWNER_LIFETIME_OUTPUT_INDEX = V28_OUTPUT_ORDER.index(
    "imsa_final_paired_strategy"
)
V29_OUTPUT_ORDER = (
    *V28_OUTPUT_ORDER[:_V29_NAS_OWNER_LIFETIME_OUTPUT_INDEX],
    *V29_NAS_OWNER_LIFETIME_OUTPUT_FIELDS,
    *V28_OUTPUT_ORDER[_V29_NAS_OWNER_LIFETIME_OUTPUT_INDEX:],
)
V30_IMS_WDS_SECOND_START_OUTPUT_FIELDS = (
    "ims_wds_second_start_reserve_strategy",
    "ims_wds_second_start_send_strategy",
    "ims_wds_second_start_terminal",
    "ims_wds_second_start_deadline_met",
    "ims_wds_second_start_wds_drains",
    "ims_wds_second_start_transactions_reserved",
    "ims_wds_second_start_requests_sent",
    "ims_wds_second_start_response_successes",
    "ims_wds_second_start_accepted",
)
_V30_IMS_WDS_SECOND_START_OUTPUT_INDEX = V29_OUTPUT_ORDER.index(
    "imsa_final_paired_strategy"
)
V30_OUTPUT_ORDER = (
    *V29_OUTPUT_ORDER[:_V30_IMS_WDS_SECOND_START_OUTPUT_INDEX],
    *V30_IMS_WDS_SECOND_START_OUTPUT_FIELDS,
    *V29_OUTPUT_ORDER[_V30_IMS_WDS_SECOND_START_OUTPUT_INDEX:],
)
V31_OUTPUT_ORDER = V30_OUTPUT_ORDER
V32_OUTPUT_ORDER = V31_OUTPUT_ORDER
V33_OUTPUT_ORDER = V32_OUTPUT_ORDER
V34_OUTPUT_ORDER = V33_OUTPUT_ORDER
V35_OUTPUT_ORDER = V34_OUTPUT_ORDER
V36_OUTPUT_ORDER = V35_OUTPUT_ORDER
_V37_WMS_OUTPUT_INDEX = V36_OUTPUT_ORDER.index(
    "ims_owner_post_dfs_settings_transaction"
) + 1
V37_OUTPUT_ORDER = (
    *V36_OUTPUT_ORDER[:_V37_WMS_OUTPUT_INDEX],
    "wms_transport_registration_success",
    *V36_OUTPUT_ORDER[_V37_WMS_OUTPUT_INDEX:],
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
QMI_CALL_DONE_V17_KEYS = (
    *QMI_CALL_DONE_KEYS[: QMI_CALL_DONE_KEYS.index("imsa_pre_sockets")],
    "imsa_pre_window_status",
    *QMI_CALL_DONE_KEYS[QMI_CALL_DONE_KEYS.index("imsa_pre_sockets") + 1 :],
)
QMI_CALL_DONE_V19_KEYS = (
    *QMI_CALL_DONE_V17_KEYS[
        : QMI_CALL_DONE_V17_KEYS.index("imsa_pre_window_status") + 1
    ],
    "nas_action_status",
    "nas_continuity_status",
    "nas_readiness_status",
    *QMI_CALL_DONE_V17_KEYS[
        QMI_CALL_DONE_V17_KEYS.index("imsa_pre_window_status") + 1 :
    ],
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
QMI_CELLULAR_DONE_V19_KEYS = (
    *QMI_CELLULAR_DONE_FIXED_KEYS[
        : QMI_CELLULAR_DONE_FIXED_KEYS.index("dms") + 1
    ],
    "nas_action_status",
    "nas_continuity_status",
    "nas_readiness_status",
    *QMI_CELLULAR_DONE_FIXED_KEYS[
        QMI_CELLULAR_DONE_FIXED_KEYS.index("dms") + 1 :
    ],
)
QMI_CELLULAR_DONE_V26_KEYS = (
    *QMI_CELLULAR_DONE_V19_KEYS[
        : QMI_CELLULAR_DONE_V19_KEYS.index("nas_action_status") + 1
    ],
    "ims_link_liveness_status",
    *QMI_CELLULAR_DONE_V19_KEYS[
        QMI_CELLULAR_DONE_V19_KEYS.index("nas_action_status") + 1 :
    ],
)
QMI_CELLULAR_DONE_V29_KEYS = (
    *QMI_CELLULAR_DONE_V26_KEYS[
        : QMI_CELLULAR_DONE_V26_KEYS.index("ims_link_liveness_status") + 1
    ],
    "nas_owner_lifetime_status",
    *QMI_CELLULAR_DONE_V26_KEYS[
        QMI_CELLULAR_DONE_V26_KEYS.index("ims_link_liveness_status") + 1 :
    ],
)
QMI_CELLULAR_DONE_V30_KEYS = (
    *QMI_CELLULAR_DONE_V29_KEYS[
        : QMI_CELLULAR_DONE_V29_KEYS.index("nas_owner_lifetime_status") + 1
    ],
    "ims_wds_second_start_status",
    *QMI_CELLULAR_DONE_V29_KEYS[
        QMI_CELLULAR_DONE_V29_KEYS.index("nas_owner_lifetime_status") + 1 :
    ],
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
    IMS_LINK_LIVENESS_SHAPE = "ims_link_liveness_shape"
    IMS_LINK_LIVENESS_ORDER = "ims_link_liveness_order"
    IMS_LINK_LIVENESS_INVALID = "ims_link_liveness_invalid"
    NAS_OWNER_LIFETIME_SHAPE = "nas_owner_lifetime_shape"
    NAS_OWNER_LIFETIME_ORDER = "nas_owner_lifetime_order"
    NAS_OWNER_LIFETIME_INVALID = "nas_owner_lifetime_invalid"
    IMS_WDS_SECOND_START_SHAPE = "ims_wds_second_start_shape"
    IMS_WDS_SECOND_START_ORDER = "ims_wds_second_start_order"
    IMS_WDS_SECOND_START_INVALID = "ims_wds_second_start_invalid"
    STAGE0_PAYLOAD_COMPLETION_INVALID = "stage0_payload_completion_invalid"
    NAS_AUTO_REGISTER_SHAPE = "nas_auto_register_shape"
    NAS_AUTO_REGISTER_ORDER = "nas_auto_register_order"
    NAS_AUTO_REGISTER_INVALID = "nas_auto_register_invalid"
    NAS_AUTO_REGISTER_CONTINUITY_SHAPE = (
        "nas_auto_register_continuity_shape"
    )
    NAS_AUTO_REGISTER_CONTINUITY_ORDER = (
        "nas_auto_register_continuity_order"
    )
    NAS_AUTO_REGISTER_CONTINUITY_INVALID = (
        "nas_auto_register_continuity_invalid"
    )
    NAS_AUTO_REGISTER_READINESS_SHAPE = "nas_auto_register_readiness_shape"
    NAS_AUTO_REGISTER_READINESS_ORDER = "nas_auto_register_readiness_order"
    NAS_AUTO_REGISTER_READINESS_INVALID = (
        "nas_auto_register_readiness_invalid"
    )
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
    WMS_TRANSPORT_REGISTRATION_CONTRACT = (
        "wms_transport_registration_contract"
    )
    IMSA_PRE_SHAPE = "imsa_pre_shape"
    IMSA_PRE_ORDER = "imsa_pre_order"
    IMSA_PRE_DOMAIN = "imsa_pre_domain"
    IMSA_PRE_TUPLE = "imsa_pre_tuple"
    IMSA_PRE_NO_REGISTRATION = "imsa_pre_no_registration"
    IMSA_PRE_WINDOW_SHAPE = "imsa_pre_window_shape"
    IMSA_PRE_WINDOW_ORDER = "imsa_pre_window_order"
    IMSA_PRE_WINDOW_INVALID = "imsa_pre_window_invalid"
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
    CELLULAR_DONE_INVALID = "cellular_done_invalid"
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


class V19ProjectionError(ReduceError):
    """One normalized v19 failure receipt assembled from closed fields."""

    def __init__(self, code: ErrorCode, fields: tuple[tuple[str, object], ...]):
        if code not in {
            ErrorCode.NAS_AUTO_REGISTER_INVALID,
            ErrorCode.NAS_AUTO_REGISTER_CONTINUITY_INVALID,
            ErrorCode.NAS_AUTO_REGISTER_READINESS_INVALID,
            ErrorCode.CELLULAR_DONE_INVALID,
            ErrorCode.IMS_LINK_LIVENESS_INVALID,
        }:
            raise TypeError("v19 projection error requires a v19 invalid code")
        if not fields or any(
            not isinstance(key, str)
            or not key
            or not isinstance(value, (str, int))
            for key, value in fields
        ):
            raise TypeError("v19 projection error requires closed fields")
        self.detail = " ".join(f"{key}={value}" for key, value in fields)
        super().__init__(code)


# @ref LLP 0157#v27-closed-nas-order-checkpoint-projection — expose only the
# frozen throw site and a subordinate closed ErrorCode; never exception detail.
class NasAutoRegisterOrderError(ReduceError):
    """One v27 closed throw-site receipt with no source text or raw value."""

    def __init__(self, checkpoint: str, subordinate_code: ErrorCode):
        allowed = _V27_NAS_AUTO_REGISTER_ORDER_ALLOWED.get(checkpoint)
        if allowed is None or subordinate_code not in allowed:
            raise TypeError("invalid v27 NAS order checkpoint/subordinate pair")
        self.checkpoint = checkpoint
        self.subordinate_code = subordinate_code
        self.detail = (
            f"checkpoint={checkpoint} subordinate_code={subordinate_code.value}"
        )
        super().__init__(ErrorCode.NAS_AUTO_REGISTER_ORDER)


V28_STAGE0_PAYLOAD_COMPLETION_ALLOWLIST = (
    ("payload-exit", ("shape", "order", "relation")),
    ("payload-snapshot", ("shape", "order", "relation")),
    ("control-done", ("shape", "order", "relation")),
    ("tail-ticks", ("shape", "order", "relation")),
    ("terminal-eof", ("order",)),
)
_V28_STAGE0_PAYLOAD_COMPLETION_ALLOWED = {
    checkpoint: frozenset(reasons)
    for checkpoint, reasons in V28_STAGE0_PAYLOAD_COMPLETION_ALLOWLIST
}
V28_STAGE0_PAYLOAD_COMPLETION_DETAIL_FIELDS = (
    "checkpoint",
    "reason",
)


# @ref LLP 0157#v28-closed-pid1-payload-completion-tail-projection — expose
# only the closed tail checkpoint and failure class; all parsed values vanish.
class Stage0PayloadCompletionError(ReduceError):
    """One v28 closed PID1 completion-tail receipt with no raw value."""

    def __init__(self, checkpoint: str, reason: str):
        allowed = _V28_STAGE0_PAYLOAD_COMPLETION_ALLOWED.get(checkpoint)
        if allowed is None or reason not in allowed:
            raise TypeError("invalid v28 payload completion checkpoint/reason")
        self.checkpoint = checkpoint
        self.reason = reason
        self.detail = f"checkpoint={checkpoint} reason={reason}"
        super().__init__(ErrorCode.STAGE0_PAYLOAD_COMPLETION_INVALID)


# @ref LLP 0157#v29-a0-plus63000-nas-owner-lifetime-discriminator — expose
# only the frozen owner-action boundary and source-local failure class.
class NasOwnerLifetimeError(ReduceError):
    """One v29 closed owner-lifetime failure with no descriptor or raw value."""

    def __init__(self, boundary: str, reason: str, failed_check: str):
        allowed = _V29_NAS_OWNER_LIFETIME_INVALID_ALLOWED.get(boundary)
        if allowed is None or (reason, failed_check) not in allowed:
            raise TypeError("invalid v29 owner-lifetime failure tuple")
        self.boundary = boundary
        self.reason = reason
        self.failed_check = failed_check
        self.detail = (
            f"boundary={boundary} reason={reason} failed_check={failed_check}"
        )
        super().__init__(ErrorCode.NAS_OWNER_LIFETIME_INVALID)


# @ref LLP 0157#v30-a0-plus46000-accepted-second-same-owner-ims-wds-start-discriminator
# — expose only the closed action boundary and source-local failure class.
class ImsWdsSecondStartError(ReduceError):
    """One v30 closed second-Start failure with no handle or raw value."""

    def __init__(self, boundary: str, reason: str, failed_check: str):
        allowed = _V30_IMS_WDS_SECOND_START_INVALID_ALLOWED.get(boundary)
        if allowed is None or (reason, failed_check) not in allowed:
            raise TypeError("invalid v30 second-Start failure tuple")
        self.boundary = boundary
        self.reason = reason
        self.failed_check = failed_check
        self.detail = (
            f"boundary={boundary} reason={reason} failed_check={failed_check}"
        )
        super().__init__(ErrorCode.IMS_WDS_SECOND_START_INVALID)


# @ref LLP 0157#v36-privacy-closed-ims-wds-second-start-rejection-class-projection
# — expose only the producer-validated rejection class; the result/error pair,
# handle, packet, and branch-local values remain private.
class V36ImsWdsSecondStartError(ImsWdsSecondStartError):
    """One v36 second-Start failure with one closed rejection class."""

    def __init__(
        self,
        boundary: str,
        reason: str,
        failed_check: str,
        rejection_class: str,
    ):
        if (
            boundary,
            reason,
            failed_check,
            rejection_class,
        ) not in _V36_IMS_WDS_SECOND_START_INVALID_ALLOWED:
            raise TypeError("invalid v36 second-Start failure detail")
        self.boundary = boundary
        self.reason = reason
        self.failed_check = failed_check
        self.rejection_class = rejection_class
        self.detail = (
            f"boundary={boundary} reason={reason} failed_check={failed_check} "
            f"rejection_class={rejection_class}"
        )
        ReduceError.__init__(self, ErrorCode.IMS_WDS_SECOND_START_INVALID)


# @ref LLP 0157#v31-closed-ims-wds-second-start-order-checkpoint-projection
# — expose only the frozen throw site and subordinate closed class; parsed
# values and producer text remain private.
V31_IMS_WDS_SECOND_START_ORDER_SUBORDINATE_ALLOWLIST = (
    ("action-await", ("unexpected-parent-record",)),
    ("action-terminal", ("producer-state", "strategy-tuple")),
    (
        "action-invalid",
        ("producer-state", "row-tuple", "predecessor-relation"),
    ),
    (
        "wds-predecessor",
        ("producer-state", "continuity-relation", "invalid-adjacency"),
    ),
    ("post-terminal-slot", ("next-parent-record",)),
    (
        "invalid-tail",
        (
            "voice-gate",
            "marker-order",
            "buffered-result",
            "wlan0-absence",
            "payload-done",
        ),
    ),
    (
        "cellular-join",
        (
            "nonaxis-status",
            "marker-state",
            "done-relation",
            "qmi-status",
        ),
    ),
    ("terminal-eof", ("incomplete",)),
)
_V31_IMS_WDS_SECOND_START_ORDER_ALLOWED = {
    checkpoint: frozenset(subordinate_codes)
    for checkpoint, subordinate_codes
    in V31_IMS_WDS_SECOND_START_ORDER_SUBORDINATE_ALLOWLIST
}
V35_IMS_WDS_SECOND_START_ORDER_SUBORDINATE_ALLOWLIST = tuple(
    (
        checkpoint,
        (
            *subordinate_codes[:3],
            "failed-wait-marker",
            *subordinate_codes[3:],
        )
        if checkpoint == "invalid-tail"
        else subordinate_codes,
    )
    for checkpoint, subordinate_codes
    in V31_IMS_WDS_SECOND_START_ORDER_SUBORDINATE_ALLOWLIST
)
_V35_IMS_WDS_SECOND_START_ORDER_ALLOWED = {
    checkpoint: frozenset(subordinate_codes)
    for checkpoint, subordinate_codes
    in V35_IMS_WDS_SECOND_START_ORDER_SUBORDINATE_ALLOWLIST
}
V31_IMS_WDS_SECOND_START_ORDER_DETAIL_FIELDS = (
    "checkpoint",
    "subordinate_code",
)
V35_IMS_WDS_SECOND_START_ORDER_DETAIL_FIELDS = (
    V31_IMS_WDS_SECOND_START_ORDER_DETAIL_FIELDS
)


class ImsWdsSecondStartOrderError(ReduceError):
    """One v31 closed second-Start throw-site receipt with no raw value."""

    _allowed = _V31_IMS_WDS_SECOND_START_ORDER_ALLOWED

    def __init__(self, checkpoint: str, subordinate_code: str):
        allowed = self._allowed.get(checkpoint)
        if allowed is None or subordinate_code not in allowed:
            raise TypeError(
                "invalid v31 second-Start order checkpoint/subordinate pair"
            )
        self.checkpoint = checkpoint
        self.subordinate_code = subordinate_code
        self.detail = (
            f"checkpoint={checkpoint} subordinate_code={subordinate_code}"
        )
        super().__init__(ErrorCode.IMS_WDS_SECOND_START_ORDER)


class V35ImsWdsSecondStartOrderError(ImsWdsSecondStartOrderError):
    """One v35 extended order receipt; all detail remains closed."""

    _allowed = _V35_IMS_WDS_SECOND_START_ORDER_ALLOWED


# The three private-v18 adapters may retain only the caught closed ErrorCode;
# all private exception detail is deliberately discarded.  This is the exact
# source-static error domain of the sealed v18 reducer call graph, including
# its four structured exception classes.  The three argument-contract codes
# stay admitted because the private core also emits them for transformed
# schedule, final-strategy, and NAS-projection state.
V27_PRIVATE_ADAPTER_SUBORDINATE_CODES = (
    ErrorCode.BEGIN_CONTRACT,
    ErrorCode.CALL_DONE_ORDER,
    ErrorCode.CALL_DONE_SHAPE,
    ErrorCode.CELLULAR_DONE_ORDER,
    ErrorCode.CELLULAR_DONE_SHAPE,
    ErrorCode.DFS_POLICY_CONTRACT,
    ErrorCode.DFS_SOCKET_CONTRACT,
    ErrorCode.DIAL_DISABLED_CONTRACT,
    ErrorCode.EXPERIMENT_CONTRACT,
    ErrorCode.FINAL_OBSERVATION_STRATEGY_CONTRACT,
    ErrorCode.IMSA_FINAL_ENTRY_CONTRACT,
    ErrorCode.IMSA_FINAL_INVALID_ORDER,
    ErrorCode.IMSA_FINAL_INVALID_SHAPE,
    ErrorCode.IMSA_FINAL_OBSERVATION_INVALID,
    ErrorCode.IMSA_FINAL_SLOT_CONTRACT,
    ErrorCode.IMSA_FINAL_TERMINAL_CONTRACT,
    ErrorCode.IMSA_PAIR_EOF,
    ErrorCode.IMSA_PRE_DOMAIN,
    ErrorCode.IMSA_PRE_NO_REGISTRATION,
    ErrorCode.IMSA_PRE_ORDER,
    ErrorCode.IMSA_PRE_SHAPE,
    ErrorCode.IMSA_PRE_TUPLE,
    ErrorCode.IMSA_PRE_WINDOW_INVALID,
    ErrorCode.IMSA_PRE_WINDOW_ORDER,
    ErrorCode.IMSA_PRE_WINDOW_SHAPE,
    ErrorCode.IMSA_REGISTRATION_AFTER_TERMINAL,
    ErrorCode.IMSA_REGISTRATION_ATTEMPT_SEQUENCE,
    ErrorCode.IMSA_REGISTRATION_BEFORE_DFS,
    ErrorCode.IMSA_REGISTRATION_DOMAIN,
    ErrorCode.IMSA_REGISTRATION_NO_STATUS,
    ErrorCode.IMSA_REGISTRATION_PREVIOUS_VOICE,
    ErrorCode.IMSA_REGISTRATION_SHAPE,
    ErrorCode.IMSA_REGISTRATION_TUPLE,
    ErrorCode.IMSA_REGISTRATION_WITHOUT_PRE,
    ErrorCode.IMSA_TERMINAL_CONTRACT,
    ErrorCode.IMSA_VOICE_DOMAIN,
    ErrorCode.IMSA_VOICE_ORDER,
    ErrorCode.IMSA_VOICE_SHAPE,
    ErrorCode.IMSA_VOICE_TUPLE,
    ErrorCode.IMS_OWNER_CONNECTION_CONTRACT,
    ErrorCode.IMS_OWNER_IMMEDIATE_SETTINGS_CONTRACT,
    ErrorCode.IMS_OWNER_PASSIVE_CONNECT_INVALID,
    ErrorCode.IMS_OWNER_PASSIVE_CONNECT_INVALID_ORDER,
    ErrorCode.IMS_OWNER_PASSIVE_CONNECT_INVALID_SHAPE,
    ErrorCode.IMS_OWNER_POST_DFS_LINK_CONTRACT,
    ErrorCode.IMS_OWNER_POST_DFS_SETTINGS_CONTRACT,
    ErrorCode.IMS_OWNER_READY_CONTRACT,
    ErrorCode.IMS_OWNER_SETTINGS_DEFERRED_CONTRACT,
    ErrorCode.IMS_WDS_CONTINUITY_INVALID,
    ErrorCode.IMS_WDS_CONTINUITY_INVALID_SHAPE,
    ErrorCode.IMS_WDS_CONTINUITY_ORDER,
    ErrorCode.INPUT_BYTES_BOUND,
    ErrorCode.INPUT_LINE_BOUND,
    ErrorCode.INTERNAL,
    ErrorCode.LEGACY_NAS_TERMINAL_ORDER,
    ErrorCode.MODE_CONTRACT,
    ErrorCode.NAS_PRIMARY_PROJECTION_INVALID,
    ErrorCode.PAYLOAD_DONE_DUPLICATE,
    ErrorCode.PAYLOAD_DONE_FAILURES,
    ErrorCode.PAYLOAD_DONE_ORDER,
    ErrorCode.PAYLOAD_DONE_SHAPE,
    ErrorCode.WDS_READY_CONTRACT,
    ErrorCode.WDS_SETTINGS_CONTRACT,
)
_V27_PRE_WINDOW_ADAPTER_SUBORDINATE_CODES = tuple(
    code
    for code in V27_PRIVATE_ADAPTER_SUBORDINATE_CODES
    if code
    not in {
        ErrorCode.IMSA_PRE_WINDOW_ORDER,
        ErrorCode.IMSA_PRE_WINDOW_SHAPE,
    }
)
_V33_CONTINUITY_INVALID_PRIVATE_ADAPTER_SUBORDINATE_CODES = tuple(
    code
    for code in V27_PRIVATE_ADAPTER_SUBORDINATE_CODES
    if code
    not in {
        ErrorCode.IMSA_FINAL_OBSERVATION_INVALID,
        ErrorCode.IMS_WDS_CONTINUITY_INVALID,
    }
)
_V33_FINISH_OBSERVED_CORE_SUBORDINATE_CODES = tuple(
    code
    for code in V27_PRIVATE_ADAPTER_SUBORDINATE_CODES
    if code != ErrorCode.IMS_WDS_CONTINUITY_INVALID
)


# @ref LLP 0157#v33-closed-nas-auto-register-continuity-order-checkpoint-projection
# — retain only the unique reducer throw site and a closed subordinate ErrorCode;
# all producer records, parsed values, and private exception detail vanish.
V33_NAS_AUTO_REGISTER_CONTINUITY_ORDER_SUBORDINATE_ALLOWLIST = (
    (
        "continuity-terminal-position",
        (ErrorCode.NAS_AUTO_REGISTER_CONTINUITY_ORDER,),
    ),
    (
        "continuity-terminal-wds-required",
        (ErrorCode.NAS_AUTO_REGISTER_CONTINUITY_ORDER,),
    ),
    (
        "continuity-invalid-position-or-final-record",
        (ErrorCode.NAS_AUTO_REGISTER_CONTINUITY_ORDER,),
    ),
    (
        "continuity-invalid-final-relation",
        (ErrorCode.NAS_AUTO_REGISTER_CONTINUITY_ORDER,),
    ),
    (
        "voice-gate-to-continuity-entry",
        (ErrorCode.NAS_AUTO_REGISTER_CONTINUITY_ORDER,),
    ),
    (
        "cutoff-to-voice-gate",
        (ErrorCode.NAS_AUTO_REGISTER_CONTINUITY_ORDER,),
    ),
    (
        "final-wds-to-final-invalid",
        (ErrorCode.NAS_AUTO_REGISTER_CONTINUITY_ORDER,),
    ),
    (
        "voice-gate-state",
        (ErrorCode.NAS_AUTO_REGISTER_CONTINUITY_ORDER,),
    ),
    (
        "continuity-entry-state",
        (ErrorCode.NAS_AUTO_REGISTER_CONTINUITY_ORDER,),
    ),
    (
        "final-wds-state",
        (ErrorCode.NAS_AUTO_REGISTER_CONTINUITY_ORDER,),
    ),
    (
        "final-invalid-duplicate",
        (ErrorCode.NAS_AUTO_REGISTER_CONTINUITY_ORDER,),
    ),
    (
        "final-invalid-translation",
        (ErrorCode.NAS_AUTO_REGISTER_CONTINUITY_ORDER,),
    ),
    (
        "continuity-terminal-state",
        (ErrorCode.NAS_AUTO_REGISTER_CONTINUITY_ORDER,),
    ),
    (
        "continuity-terminal-final-kind",
        (ErrorCode.NAS_AUTO_REGISTER_CONTINUITY_ORDER,),
    ),
    (
        "continuity-terminal-final-invalid-required",
        (ErrorCode.NAS_AUTO_REGISTER_CONTINUITY_ORDER,),
    ),
    (
        "continuity-terminal-final-invalid-relation",
        (ErrorCode.NAS_AUTO_REGISTER_CONTINUITY_ORDER,),
    ),
    (
        "continuity-invalid-state",
        (ErrorCode.NAS_AUTO_REGISTER_CONTINUITY_ORDER,),
    ),
    (
        "continuity-invalid-private-start",
        (ErrorCode.NAS_AUTO_REGISTER_CONTINUITY_ORDER,),
    ),
    (
        "continuity-invalid-private-core",
        _V33_CONTINUITY_INVALID_PRIVATE_ADAPTER_SUBORDINATE_CODES,
    ),
    (
        "continuity-invalid-private-unexpected-success",
        (ErrorCode.NAS_AUTO_REGISTER_CONTINUITY_ORDER,),
    ),
    (
        "payload-done-state",
        (ErrorCode.NAS_AUTO_REGISTER_CONTINUITY_ORDER,),
    ),
    ("finish-actual-core", V27_PRIVATE_ADAPTER_SUBORDINATE_CODES),
    (
        "finish-observed-core",
        _V33_FINISH_OBSERVED_CORE_SUBORDINATE_CODES,
    ),
    (
        "finish-observed-unexpected-success",
        (ErrorCode.NAS_AUTO_REGISTER_CONTINUITY_ORDER,),
    ),
    ("finish-synthetic-core", V27_PRIVATE_ADAPTER_SUBORDINATE_CODES),
)
_V33_NAS_AUTO_REGISTER_CONTINUITY_ORDER_ALLOWED = {
    checkpoint: frozenset(subordinate_codes)
    for checkpoint, subordinate_codes
    in V33_NAS_AUTO_REGISTER_CONTINUITY_ORDER_SUBORDINATE_ALLOWLIST
}
V33_NAS_AUTO_REGISTER_CONTINUITY_ORDER_DETAIL_FIELDS = (
    "checkpoint",
    "subordinate_code",
)


class NasAutoRegisterContinuityOrderError(ReduceError):
    """One v33 closed continuity-order receipt with no producer value."""

    def __init__(self, checkpoint: str, subordinate_code: ErrorCode):
        allowed = _V33_NAS_AUTO_REGISTER_CONTINUITY_ORDER_ALLOWED.get(
            checkpoint
        )
        if allowed is None or subordinate_code not in allowed:
            raise TypeError(
                "invalid v33 continuity-order checkpoint/subordinate pair"
            )
        self.checkpoint = checkpoint
        self.subordinate_code = subordinate_code
        self.detail = (
            f"checkpoint={checkpoint} subordinate_code={subordinate_code.value}"
        )
        super().__init__(ErrorCode.NAS_AUTO_REGISTER_CONTINUITY_ORDER)


# @ref LLP 0157#v34-closed-voice-gate-state-source-ordered-first-failed-check-projection
# — refine only the composite voice-gate checkpoint; every other v33 pair
# receives the neutral closed value and no producer record or state value.
V34_VOICE_GATE_STATE_FAILED_CHECKS = (
    "gate-record-exact",
    "gate-required",
    "gate-not-seen",
    "gate-not-pending",
    "action-cutoff",
    "continuity-before-entry",
)
V34_NAS_AUTO_REGISTER_CONTINUITY_ORDER_DETAIL_ALLOWLIST = tuple(
    (
        checkpoint,
        subordinate_code,
        failed_check,
    )
    for checkpoint, subordinate_codes
    in V33_NAS_AUTO_REGISTER_CONTINUITY_ORDER_SUBORDINATE_ALLOWLIST
    for subordinate_code in subordinate_codes
    for failed_check in (
        V34_VOICE_GATE_STATE_FAILED_CHECKS
        if (
            checkpoint == "voice-gate-state"
            and subordinate_code
            == ErrorCode.NAS_AUTO_REGISTER_CONTINUITY_ORDER
        )
        else ("not-applicable",)
    )
)
_V34_NAS_AUTO_REGISTER_CONTINUITY_ORDER_ALLOWED = frozenset(
    V34_NAS_AUTO_REGISTER_CONTINUITY_ORDER_DETAIL_ALLOWLIST
)
V34_NAS_AUTO_REGISTER_CONTINUITY_ORDER_DETAIL_FIELDS = (
    "checkpoint",
    "subordinate_code",
    "failed_check",
)


class V34NasAutoRegisterContinuityOrderError(
    NasAutoRegisterContinuityOrderError
):
    """One v34 closed continuity-order receipt with a finite failed check."""

    def __init__(
        self,
        checkpoint: str,
        subordinate_code: ErrorCode,
        failed_check: str,
    ):
        if (
            checkpoint,
            subordinate_code,
            failed_check,
        ) not in _V34_NAS_AUTO_REGISTER_CONTINUITY_ORDER_ALLOWED:
            raise TypeError(
                "invalid v34 continuity-order checkpoint/subordinate/check pair"
            )
        super().__init__(checkpoint, subordinate_code)
        self.failed_check = failed_check
        self.detail = (
            f"checkpoint={checkpoint} subordinate_code={subordinate_code.value} "
            f"failed_check={failed_check}"
        )


_V27_DIRECT_NAS_ORDER_CHECKPOINTS = (
    "cellular-before-prefix-state",
    "cellular-dms-relation",
    "cellular-pre-window-relation",
    "cellular-cutoff-state",
    "cellular-terminal-status-relation",
    "cellular-success-marker-forbidden",
    "cellular-generic-failure-domain",
    "cellular-action-state",
    "cellular-invalid-marker-required",
    "cellular-pre-window-blocker-domain",
    "cellular-blocker-relation",
    "cellular-marker-relation",
    "cellular-liveness-pre-status",
    "cellular-liveness-marker-fsm",
    "cellular-liveness-status-relation",
    "action-entry-wds-adjacency",
    "cellular-invalid-marker-state",
    "prefix-terminal-state",
    "action-entry-state",
    "action-slot-state",
    "action-cutoff-state",
    "action-invalid-reachability",
    "action-invalid-wds-relation",
    "action-invalid-wds-unexpected",
    "cellular-done-duplicate",
    "cellular-liveness-done-status",
    "call-without-cellular",
    "call-without-continuity",
    "terminal-eof-state",
)
V27_NAS_AUTO_REGISTER_ORDER_SUBORDINATE_ALLOWLIST = (
    ("upstream-success-adapter", V27_PRIVATE_ADAPTER_SUBORDINATE_CODES),
    ("completed-action-prefix-adapter", V27_PRIVATE_ADAPTER_SUBORDINATE_CODES),
    *((checkpoint, (ErrorCode.NAS_AUTO_REGISTER_ORDER,))
      for checkpoint in _V27_DIRECT_NAS_ORDER_CHECKPOINTS),
    ("post-payload", (ErrorCode.PAYLOAD_DONE_DUPLICATE,)),
    ("cellular-invalid-marker-adjacency", (ErrorCode.CELLULAR_DONE_ORDER,)),
    ("cellular-done-adjacency", (ErrorCode.CALL_DONE_ORDER,)),
    ("legacy-terminal-forbidden", (ErrorCode.LEGACY_NAS_TERMINAL_ORDER,)),
    ("pre-window-state", (ErrorCode.IMSA_PRE_WINDOW_ORDER,)),
    ("pre-window-adapter", _V27_PRE_WINDOW_ADAPTER_SUBORDINATE_CODES),
)
_V27_NAS_AUTO_REGISTER_ORDER_ALLOWED = {
    checkpoint: frozenset(codes)
    for checkpoint, codes in V27_NAS_AUTO_REGISTER_ORDER_SUBORDINATE_ALLOWLIST
}
V27_NAS_AUTO_REGISTER_ORDER_DETAIL_FIELDS = (
    "checkpoint",
    "subordinate_code",
)


def _nas_auto_register_order_error(
    projection: str | None,
    checkpoint: str,
    subordinate_code: ErrorCode = ErrorCode.NAS_AUTO_REGISTER_ORDER,
) -> ReduceError:
    """Keep v26 code-only behavior; structure only the admitted v27 lane."""
    if projection is None:
        return ReduceError(ErrorCode.NAS_AUTO_REGISTER_ORDER)
    if projection != NAS_AUTO_REGISTER_ORDER_PROJECTION:
        return ReduceError(ErrorCode.INTERNAL)
    return NasAutoRegisterOrderError(checkpoint, subordinate_code)


def _ims_wds_second_start_order_error(
    projection: str | None,
    checkpoint: str,
    subordinate_code: str,
) -> ReduceError:
    """Keep v30 code-only behavior; structure only the admitted v31 lane."""
    if projection is None:
        return ReduceError(ErrorCode.IMS_WDS_SECOND_START_ORDER)
    if projection != IMS_WDS_SECOND_START_ORDER_PROJECTION:
        return ReduceError(ErrorCode.INTERNAL)
    return ImsWdsSecondStartOrderError(checkpoint, subordinate_code)


def _v35_ims_wds_second_start_order_error(
    failed_wait_tail_projection: str | None,
    checkpoint: str,
    subordinate_code: str,
) -> ReduceError:
    """Admit v35's sole new pair only under its exact final projection."""
    if (
        failed_wait_tail_projection
        != POST_QMI_CELLULAR_FAILED_WAIT_TAIL_PROJECTION
    ):
        return ReduceError(ErrorCode.INTERNAL)
    return V35ImsWdsSecondStartOrderError(checkpoint, subordinate_code)


def _nas_auto_register_continuity_order_error(
    projection: str | None,
    checkpoint: str,
    subordinate_code: ErrorCode = ErrorCode.NAS_AUTO_REGISTER_CONTINUITY_ORDER,
) -> ReduceError:
    """Keep v32 code-only behavior; structure only the admitted v33 lane."""
    if projection is None:
        return ReduceError(ErrorCode.NAS_AUTO_REGISTER_CONTINUITY_ORDER)
    if projection != NAS_AUTO_REGISTER_CONTINUITY_ORDER_PROJECTION:
        return ReduceError(ErrorCode.INTERNAL)
    return NasAutoRegisterContinuityOrderError(checkpoint, subordinate_code)


def _v34_nas_auto_register_continuity_order_error(
    checkpoint: str,
    subordinate_code: ErrorCode,
    failed_check: str = "not-applicable",
) -> V34NasAutoRegisterContinuityOrderError:
    """Construct only one of v34's finite checkpoint/detail triples."""
    return V34NasAutoRegisterContinuityOrderError(
        checkpoint,
        subordinate_code,
        failed_check,
    )


def _v34_voice_gate_state_failed_check(
    body: bytes,
    voice_dial_gate_required: bool,
    voice_dial_gate_seen: bool,
    voice_dial_gate_pending: bool,
    action_state: str,
    continuity_state: str,
) -> str | None:
    """Return the first failed closed gate check; retain no parsed value."""
    if V34_VOICE_DIAL_GATE_RE.fullmatch(body) is None:
        raise ReduceError(ErrorCode.NAS_AUTO_REGISTER_CONTINUITY_SHAPE)
    checks = (
        ("gate-record-exact", body == V27_SUCCESS_VOICE_DIAL_GATE),
        ("gate-required", voice_dial_gate_required),
        ("gate-not-seen", not voice_dial_gate_seen),
        ("gate-not-pending", not voice_dial_gate_pending),
        ("action-cutoff", action_state == "cutoff"),
        ("continuity-before-entry", continuity_state == "before-entry"),
    )
    return next((name for name, passed in checks if not passed), None)


# Public v19 never exposes a private v18 detailed exception.  Keep this small
# allowlist explicit so the runner cannot silently re-admit a historical code
# when the private adapter evolves.
PUBLIC_V19_CODE_ONLY_ERROR_CODES = frozenset(
    {
        ErrorCode.INPUT_BYTES_BOUND,
        ErrorCode.INPUT_LINE_BOUND,
        ErrorCode.EXPERIMENT_CONTRACT,
        ErrorCode.FINAL_OBSERVATION_STRATEGY_CONTRACT,
        ErrorCode.NAS_PRIMARY_PROJECTION_INVALID,
        ErrorCode.NAS_AUTO_REGISTER_SHAPE,
        ErrorCode.NAS_AUTO_REGISTER_ORDER,
        ErrorCode.NAS_AUTO_REGISTER_CONTINUITY_SHAPE,
        ErrorCode.NAS_AUTO_REGISTER_CONTINUITY_ORDER,
        ErrorCode.NAS_AUTO_REGISTER_READINESS_SHAPE,
        ErrorCode.NAS_AUTO_REGISTER_READINESS_ORDER,
        ErrorCode.IMSA_PRE_WINDOW_SHAPE,
        ErrorCode.IMSA_PRE_WINDOW_ORDER,
        ErrorCode.CELLULAR_DONE_SHAPE,
        ErrorCode.CALL_DONE_SHAPE,
        ErrorCode.IO,
        ErrorCode.INTERNAL,
    }
)
PUBLIC_V19_STRUCTURED_ERROR_CODES = frozenset(
    {
        ErrorCode.IMSA_PRE_WINDOW_INVALID,
        ErrorCode.NAS_AUTO_REGISTER_INVALID,
        ErrorCode.NAS_AUTO_REGISTER_CONTINUITY_INVALID,
        ErrorCode.NAS_AUTO_REGISTER_READINESS_INVALID,
        ErrorCode.CELLULAR_DONE_INVALID,
    }
)
PUBLIC_V23_CODE_ONLY_ERROR_CODES = PUBLIC_V19_CODE_ONLY_ERROR_CODES
PUBLIC_V23_STRUCTURED_ERROR_CODES = PUBLIC_V19_STRUCTURED_ERROR_CODES
PUBLIC_V25_CODE_ONLY_ERROR_CODES = PUBLIC_V23_CODE_ONLY_ERROR_CODES
PUBLIC_V25_STRUCTURED_ERROR_CODES = PUBLIC_V23_STRUCTURED_ERROR_CODES
PUBLIC_V26_CODE_ONLY_ERROR_CODES = frozenset(
    {
        *PUBLIC_V25_CODE_ONLY_ERROR_CODES,
        ErrorCode.IMS_LINK_LIVENESS_SHAPE,
        ErrorCode.IMS_LINK_LIVENESS_ORDER,
    }
)
PUBLIC_V26_STRUCTURED_ERROR_CODES = frozenset(
    {
        *PUBLIC_V25_STRUCTURED_ERROR_CODES,
        ErrorCode.IMS_LINK_LIVENESS_INVALID,
    }
)
PUBLIC_V27_CODE_ONLY_ERROR_CODES = frozenset(
    code
    for code in PUBLIC_V26_CODE_ONLY_ERROR_CODES
    if code != ErrorCode.NAS_AUTO_REGISTER_ORDER
)
PUBLIC_V27_STRUCTURED_ERROR_CODES = frozenset(
    {*PUBLIC_V26_STRUCTURED_ERROR_CODES, ErrorCode.NAS_AUTO_REGISTER_ORDER}
)
PUBLIC_V28_CODE_ONLY_ERROR_CODES = PUBLIC_V27_CODE_ONLY_ERROR_CODES
PUBLIC_V28_STRUCTURED_ERROR_CODES = frozenset(
    {
        *PUBLIC_V27_STRUCTURED_ERROR_CODES,
        ErrorCode.STAGE0_PAYLOAD_COMPLETION_INVALID,
    }
)
PUBLIC_V29_CODE_ONLY_ERROR_CODES = frozenset(
    {
        *PUBLIC_V28_CODE_ONLY_ERROR_CODES,
        ErrorCode.NAS_OWNER_LIFETIME_SHAPE,
        ErrorCode.NAS_OWNER_LIFETIME_ORDER,
    }
)
PUBLIC_V29_STRUCTURED_ERROR_CODES = frozenset(
    {
        *PUBLIC_V28_STRUCTURED_ERROR_CODES,
        ErrorCode.NAS_OWNER_LIFETIME_INVALID,
    }
)
PUBLIC_V30_CODE_ONLY_ERROR_CODES = frozenset(
    {
        *PUBLIC_V29_CODE_ONLY_ERROR_CODES,
        ErrorCode.IMS_WDS_SECOND_START_SHAPE,
        ErrorCode.IMS_WDS_SECOND_START_ORDER,
    }
)
PUBLIC_V30_STRUCTURED_ERROR_CODES = frozenset(
    {
        *PUBLIC_V29_STRUCTURED_ERROR_CODES,
        ErrorCode.IMS_WDS_SECOND_START_INVALID,
    }
)
PUBLIC_V31_CODE_ONLY_ERROR_CODES = frozenset(
    code
    for code in PUBLIC_V30_CODE_ONLY_ERROR_CODES
    if code != ErrorCode.IMS_WDS_SECOND_START_ORDER
)
PUBLIC_V31_STRUCTURED_ERROR_CODES = frozenset(
    {
        *PUBLIC_V30_STRUCTURED_ERROR_CODES,
        ErrorCode.IMS_WDS_SECOND_START_ORDER,
    }
)
PUBLIC_V32_CODE_ONLY_ERROR_CODES = PUBLIC_V31_CODE_ONLY_ERROR_CODES
PUBLIC_V32_STRUCTURED_ERROR_CODES = PUBLIC_V31_STRUCTURED_ERROR_CODES
PUBLIC_V33_CODE_ONLY_ERROR_CODES = frozenset(
    code
    for code in PUBLIC_V32_CODE_ONLY_ERROR_CODES
    if code != ErrorCode.NAS_AUTO_REGISTER_CONTINUITY_ORDER
)
PUBLIC_V33_STRUCTURED_ERROR_CODES = frozenset(
    {
        *PUBLIC_V32_STRUCTURED_ERROR_CODES,
        ErrorCode.NAS_AUTO_REGISTER_CONTINUITY_ORDER,
    }
)
PUBLIC_V34_CODE_ONLY_ERROR_CODES = PUBLIC_V33_CODE_ONLY_ERROR_CODES
PUBLIC_V34_STRUCTURED_ERROR_CODES = PUBLIC_V33_STRUCTURED_ERROR_CODES
PUBLIC_V35_CODE_ONLY_ERROR_CODES = PUBLIC_V34_CODE_ONLY_ERROR_CODES
PUBLIC_V35_STRUCTURED_ERROR_CODES = PUBLIC_V34_STRUCTURED_ERROR_CODES
PUBLIC_V36_CODE_ONLY_ERROR_CODES = PUBLIC_V35_CODE_ONLY_ERROR_CODES
PUBLIC_V36_STRUCTURED_ERROR_CODES = PUBLIC_V35_STRUCTURED_ERROR_CODES
PUBLIC_V37_CODE_ONLY_ERROR_CODES = frozenset(
    {
        *PUBLIC_V36_CODE_ONLY_ERROR_CODES,
        ErrorCode.WMS_TRANSPORT_REGISTRATION_CONTRACT,
    }
)
PUBLIC_V37_STRUCTURED_ERROR_CODES = PUBLIC_V36_STRUCTURED_ERROR_CODES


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
        if failed_check not in _V16_FINAL_OBSERVATION_FAILED_CHECKS:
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


class PreWindowError(ReduceError):
    """One closed pre-window failure with only bounded progress retained."""

    def __init__(
        self,
        strategy: str,
        slot: int,
        boundary: str,
        reason: str,
        failed_check: str,
        pre_window_status: int,
        slots_completed: int,
        imsa_drain_checkpoints: int,
        ims_wds_drains: int,
        registration_requests: int,
        response_successes: int,
        registration_present: int,
        registration_nonzero: int,
        imsa_next_transaction: int,
        wds_projection: tuple[
            str, int, int, int, int, int, int, str, str, str, str, str
        ]
        | None = None,
        entry_imsa_drain_failure_class: str | None = None,
        entry_imsa_indications_consumed: int | None = None,
    ) -> None:
        if (
            strategy not in PRE_WINDOW_STRATEGIES
            or slot < -1
            or slot > 60
            or boundary
            not in {
                "entry",
                "slot-start",
                "request-window",
                "slot-end",
                "window-end",
                "post-delay",
            }
            or reason
            not in {
                "internal-contract",
                "clock",
                "deadline",
                "imsa-drain",
                "unexpected-response",
                "registration-transport",
                "registration-response",
                "registration-missing",
                "registration-nonzero",
                "transaction",
                "wds-drain",
                "wds-continuity",
                "observer",
            }
            or failed_check not in PRE_WINDOW_FAILED_CHECKS
            or pre_window_status not in {1, 2}
            or any(
                value < 0 or value > 63
                for value in (
                    slots_completed,
                    imsa_drain_checkpoints,
                    ims_wds_drains,
                    registration_requests,
                    response_successes,
                    registration_present,
                    registration_nonzero,
                    imsa_next_transaction,
                )
            )
        ):
            raise TypeError("PreWindowError fields are outside the closed contract")
        self.detail = (
            f"strategy={strategy} slot={slot} boundary={boundary} "
            f"reason={reason} failed_check={failed_check} "
            f"pre_window_status={pre_window_status} "
            f"slots_completed={slots_completed} "
            f"imsa_drain_checkpoints={imsa_drain_checkpoints} "
            f"ims_wds_drains={ims_wds_drains} "
            f"imsa_registration_requests={registration_requests} "
            f"imsa_response_successes={response_successes} "
            f"imsa_registration_present={registration_present} "
            f"imsa_registration_nonzero={registration_nonzero} "
            f"imsa_next_transaction={imsa_next_transaction} "
            "ims_wds_next_transaction=8"
        )
        is_entry_imsa_drain = (
            slot == -1
            and boundary == "entry"
            and reason == "imsa-drain"
            and failed_check == "entry-imsa-drain"
            and pre_window_status == 1
            and (
                slots_completed,
                imsa_drain_checkpoints,
                ims_wds_drains,
                registration_requests,
                response_successes,
                registration_present,
                registration_nonzero,
                imsa_next_transaction,
            )
            == (0, 0, 0, 0, 0, 0, 0, 3)
        )
        if is_entry_imsa_drain:
            if (
                entry_imsa_drain_failure_class
                not in ENTRY_IMSA_DRAIN_FAILURE_CLASSES
                or type(entry_imsa_indications_consumed) is not int
                or not 0 <= entry_imsa_indications_consumed <= 64
                or (
                    entry_imsa_drain_failure_class == "indication-cap"
                )
                != (entry_imsa_indications_consumed == 64)
            ):
                raise TypeError(
                    "PreWindowError entry IMSA drain projection is not closed"
                )
            self.detail += (
                " entry_imsa_drain_failure_class="
                f"{entry_imsa_drain_failure_class} "
                "entry_imsa_indications_consumed="
                f"{entry_imsa_indications_consumed}"
            )
        elif (
            entry_imsa_drain_failure_class is not None
            or entry_imsa_indications_consumed is not None
        ):
            raise TypeError(
                "PreWindowError entry IMSA drain projection has no matching check"
            )
        wds_failed_checks = {
            "entry-wds-drain",
            "entry-wds-continuity",
            "cutoff-wds-drain",
            "cutoff-wds-continuity",
        }
        if (failed_check in wds_failed_checks) != (wds_projection is not None):
            raise TypeError("PreWindowError WDS projection has no matching check")
        if wds_projection is not None:
            (
                status,
                reconfiguration,
                wrong_family,
                recovered,
                current_connected,
                malformed,
                drain,
                cause_shape,
                basic_end,
                verbose_type,
                verbose_end,
                bearer_age_5s_bucket,
            ) = wds_projection
            if (
                status
                not in {
                    "none",
                    "connected",
                    "unknown",
                    "disconnected",
                    "suspended",
                    "authenticating",
                    "reserved",
                    "mixed",
                }
                or any(
                    type(value) is not int or value not in {0, 1}
                    for value in (
                        reconfiguration,
                        wrong_family,
                        recovered,
                        current_connected,
                        malformed,
                        drain,
                    )
                )
                or cause_shape not in {"none", "basic", "verbose", "both"}
                or basic_end
                not in {
                    "absent",
                    "client-end",
                    "network-end",
                    "regular-deactivation",
                    "filter-tft",
                    "other",
                }
                or verbose_type
                not in {
                    "absent",
                    "mip",
                    "internal",
                    "cm",
                    "3gpp",
                    "ppp",
                    "ehrpd",
                    "ipv6",
                    "other",
                }
                or verbose_end
                not in {
                    "absent",
                    "pdn-inactivity-timer",
                    "mpit-expired",
                    "network-initiated",
                    "app-preempted",
                    "regular-deactivation",
                    "data-policy",
                    "radio-mobility",
                    "resource-interface",
                    "filter-tft",
                    "auth-profile",
                    "protocol",
                    "protocol-timeout",
                    "client-end",
                    "explicit-deactivation",
                    "other",
                }
                or bearer_age_5s_bucket
                not in {
                    "absent",
                    "0",
                    "1",
                    "2",
                    "3",
                    "4",
                    "5",
                    "6",
                    "7",
                    "8",
                    "9",
                    "10",
                    "11",
                    "12",
                    "13",
                    "14",
                    "15",
                    "16",
                    "17",
                    "18",
                    "19",
                    "20",
                    "21",
                    "22",
                    "23",
                    "24plus",
                }
            ):
                raise TypeError("PreWindowError WDS projection is not closed")
            self.detail += (
                f" status={status} reconfiguration={reconfiguration} "
                f"wrong_family={wrong_family} recovered={recovered} "
                f"current_connected={current_connected} malformed={malformed} "
                f"drain={drain} cause_shape={cause_shape} "
                f"basic_end={basic_end} verbose_type={verbose_type} "
                f"verbose_end={verbose_end} "
                f"bearer_age_5s_bucket={bearer_age_5s_bucket}"
            )
        super().__init__(ErrorCode.IMSA_PRE_WINDOW_INVALID)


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
    tail = _exact_record_body(line)
    if tail is None:
        return None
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
    *,
    canonical_decimal: bool = False,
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
        decimal_pattern = (
            rb"(?:0|-?[1-9][0-9]{0,9})"
            if canonical_decimal
            else rb"-?[0-9]{1,10}"
        )
        if re.fullmatch(decimal_pattern, raw) is None:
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


# @ref LLP 0157#v17-pre-window-imsa-package-discriminator — the immutable
# retained-owner CONNECTED origin puts hard lower bounds on later age buckets.
def _bearer_age_5s_at_least(bucket: str, minimum: int) -> bool:
    return bucket == "24plus" or (
        bucket != "absent" and bucket.isdecimal() and int(bucket) >= minimum
    )


def _v17_pre_bearer_age_reachable(
    status: str, attempt: int, boundary: str, bucket: str
) -> bool:
    if status not in NONCONNECTED_STATUS_CLASSES:
        return bucket == "absent"
    if attempt == -1 and boundary == "entry":
        return bucket != "absent"
    if attempt == 60 and boundary == "window-end":
        return _bearer_age_5s_at_least(bucket, 12)
    return False


def _v17_final_bearer_age_reachable(
    status: str, attempt: int, boundary: str, bucket: str
) -> bool:
    if status not in NONCONNECTED_STATUS_CLASSES:
        return bucket == "absent"
    if attempt == -1 and boundary == "entry":
        minimum = 13
    elif 1 <= attempt < 16 and boundary == "slot-start":
        minimum = (68 + 3 * attempt) // 5
    elif 0 <= attempt < 16 and boundary == "slot-post-subslots":
        minimum = (70 + 3 * attempt) // 5
    elif attempt == 16 and boundary == "window-end":
        minimum = 23
    else:
        return False
    return _bearer_age_5s_at_least(bucket, minimum)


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


def _exact_record_body(line: bytes) -> bytes | None:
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
        body = _exact_record_body(line)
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
        dms_index = _V16_FINAL_OBSERVATION_FAILED_CHECKS.index(
            "uim-data-plane-dms"
        )
        health_index = _V16_FINAL_OBSERVATION_FAILED_CHECKS.index(
            "post-nas-health"
        )
        failed_index = _V16_FINAL_OBSERVATION_FAILED_CHECKS.index(failed_check)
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
        self.secondary_lookup_failed = False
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
                self.secondary_lookup_failed = True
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
        body = _exact_record_body(line)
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
        primary_index = _V16_FINAL_OBSERVATION_FAILED_CHECKS.index(
            "bootstrap-init-nas-primary"
        )
        secondary_index = _V16_FINAL_OBSERVATION_FAILED_CHECKS.index(
            "bootstrap-init-nas-secondary"
        )
        failed_index = _V16_FINAL_OBSERVATION_FAILED_CHECKS.index(failed_check)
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


def _reduce_stream_core(
    source: BinaryIO,
    expected_experiment: str | None = None,
    expected_strategy: str | None = None,
    expected_host_contract: str | None = None,
    *,
    allow_v19_combined_final_wds_drain: bool = False,
) -> bytes:
    # @ref LLP 0157#17b-phone-call — an unattended native diagnostic may
    # retain only bounded registration/control facts and never raw QMI bodies.
    if expected_experiment is not None and expected_experiment not in EXPERIMENT_SCHEDULES:
        raise ReduceError(ErrorCode.EXPERIMENT_CONTRACT)
    fixed_window = expected_strategy is not None
    if fixed_window and expected_experiment != _V16_FINAL_OBSERVATION_EXPERIMENT:
        raise ReduceError(ErrorCode.EXPERIMENT_CONTRACT)
    if fixed_window and expected_strategy not in FINAL_OBSERVATION_STRATEGIES:
        raise ReduceError(ErrorCode.FINAL_OBSERVATION_STRATEGY_CONTRACT)
    if (
        expected_host_contract is not None
        and expected_host_contract != _V18_HOST_REDUCTION_CONTRACT
    ):
        raise ReduceError(ErrorCode.NAS_PRIMARY_PROJECTION_INVALID)
    require_nas_projection = (
        expected_host_contract == _V18_HOST_REDUCTION_CONTRACT
    )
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
        common_checks = frozenset(_V16_FINAL_OBSERVATION_FAILED_CHECKS[2:34])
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
        stripped = _exact_record_body(line)
        if stripped is None:
            if line.startswith(b"ims_final_observation "):
                raise ReduceError(ErrorCode.IMSA_FINAL_INVALID_SHAPE)
            if line.startswith(b"imsa_pre_sockets "):
                raise ReduceError(ErrorCode.IMSA_PRE_SHAPE)
            raise ReduceError(ErrorCode.INPUT_LINE_BOUND)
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
            pending_flags = (
                pending_final_continuity["flags"]
                if pending_final_continuity is not None
                else ()
            )
            # A v19 drain may first consume a semantic disconnect and then
            # fail on a later packet.  The public endpoint is infrastructure,
            # but its immediately preceding WDS marker remains authoritative.
            # @ref LLP 0157#v19-nas-automatic-registration-package-discriminator
            combined_final_wds_drain = (
                allow_v19_combined_final_wds_drain
                and reason == "wds-drain"
                and isinstance(pending_flags, tuple)
                and len(pending_flags) == 6
                and (pending_flags[4] == 1 or pending_flags[5] == 1)
            )
            if (
                strategy != expected_strategy
                or ims_wds_next_transaction is None
                or (reason == "prerequisite") != (failed_check != "none")
                or (reason == "wds-continuity")
                != (final_window_status == 2)
                or (
                    reason != "wds-continuity"
                    and final_age_3s_bucket != "absent"
                    and not combined_final_wds_drain
                )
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
                    reason
                    != (
                        "wds-drain"
                        if combined_final_wds_drain
                        else "wds-continuity"
                    )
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


def _pre_window_base_progress(
    strategy: str, slots_completed: int, ims_wds_drains: int = 1
) -> tuple[int, int, int, int, int, int, int, int]:
    query = strategy == "query-imsa-registration-60x1s"
    requests = slots_completed if query else 0
    return (
        slots_completed,
        slots_completed + 1,
        ims_wds_drains,
        requests,
        requests,
        requests,
        0,
        3 + slots_completed if query else 3,
    )


def _pre_window_invalid_reachable(
    strategy: str,
    state: str,
    completed_slots: int,
    values: tuple[object, ...],
    pending_wds: dict[str, object] | None,
) -> bool:
    (
        slot,
        boundary,
        reason,
        failed_check,
        status,
        slots_completed,
        checkpoints,
        wds_drains,
        requests,
        successes,
        present,
        nonzero,
        imsa_transaction,
    ) = values
    progress = (
        slots_completed,
        checkpoints,
        wds_drains,
        requests,
        successes,
        present,
        nonzero,
        imsa_transaction,
    )
    expected_reason = {
        "internal-contract": "internal-contract",
        "entry-imsa-drain": "imsa-drain",
        "entry-wds-drain": "wds-drain",
        "entry-wds-continuity": "wds-continuity",
        "origin-clock": "clock",
        "slot-start-clock": "clock",
        "slot-start-deadline": "deadline",
        "registration-send": "registration-transport",
        "registration-response": "registration-response",
        "registration-missing": "registration-missing",
        "registration-nonzero": "registration-nonzero",
        "request-window-rx": "imsa-drain",
        "request-window-deadline": "deadline",
        "slot-end-rx": "imsa-drain",
        "slot-end-deadline": "deadline",
        "unexpected-response": "unexpected-response",
        "transaction": "transaction",
        "cutoff-clock": "clock",
        "cutoff-wds-drain": "wds-drain",
        "cutoff-wds-continuity": "wds-continuity",
        "post-delay-clock": "clock",
        "post-delay-deadline": "deadline",
    }[failed_check]
    if reason != expected_reason:
        return False
    wds_checks = {
        "entry-wds-drain": (-1, "entry", "drain"),
        "entry-wds-continuity": (-1, "entry", "semantic"),
        "cutoff-wds-drain": (60, "window-end", "drain"),
        "cutoff-wds-continuity": (60, "window-end", "semantic"),
    }
    if failed_check in wds_checks:
        expected_attempt, expected_boundary, expected_kind = wds_checks[failed_check]
        if (
            pending_wds is None
            or pending_wds["attempt"] != expected_attempt
            or pending_wds["boundary"] != expected_boundary
            or pending_wds["kind"] != expected_kind
        ):
            return False
    elif pending_wds is not None:
        return False
    if (reason == "wds-continuity") != (status == 2):
        return False
    if reason != "wds-continuity" and status != 1:
        return False

    zero = (0, 0, 0, 0, 0, 0, 0, 3)
    entry_wds = (0, 1, 0, 0, 0, 0, 0, 3)
    if failed_check == "internal-contract":
        return (
            state == "before-entry"
            and slot == -1
            and boundary == "entry"
            and progress[:7] == zero[:7]
            and 0 <= progress[7] <= 3
        )
    if failed_check == "entry-imsa-drain":
        return state == "before-entry" and slot == -1 and boundary == "entry" and progress == zero
    if failed_check in {"entry-wds-drain", "entry-wds-continuity"}:
        return state == "before-entry" and slot == -1 and boundary == "entry" and progress == entry_wds
    if failed_check == "origin-clock":
        return (
            state == "before-entry"
            and completed_slots == 0
            and slot == -1
            and boundary == "entry"
            and progress == _pre_window_base_progress(strategy, 0)
        )

    query = strategy == "query-imsa-registration-60x1s"
    if slot != completed_slots:
        return False
    base = _pre_window_base_progress(strategy, completed_slots)
    if query:
        sent = (
            completed_slots,
            completed_slots + 1,
            1,
            completed_slots + 1,
            completed_slots,
            completed_slots,
            0,
            completed_slots + 4,
        )
        missing = (
            completed_slots,
            completed_slots + 1,
            1,
            completed_slots + 1,
            completed_slots + 1,
            completed_slots,
            0,
            completed_slots + 4,
        )
        valid = (
            completed_slots,
            completed_slots + 1,
            1,
            completed_slots + 1,
            completed_slots + 1,
            completed_slots + 1,
            0,
            completed_slots + 4,
        )
        nonzero_progress = (*valid[:6], 1, valid[7])
    else:
        sent = missing = valid = nonzero_progress = ()

    if failed_check in {"slot-start-clock", "slot-start-deadline"}:
        return state == "active" and boundary == "slot-start" and progress == base
    if failed_check == "registration-send":
        return query and state == "active" and boundary == "slot-start" and progress == base
    if failed_check == "registration-response":
        return query and state == "active" and boundary == "request-window" and progress == sent
    if failed_check == "registration-missing":
        return query and state == "active" and boundary == "request-window" and progress == missing
    if failed_check == "registration-nonzero":
        return query and state == "active" and boundary == "request-window" and progress == nonzero_progress
    if failed_check in {"request-window-rx", "request-window-deadline"}:
        allowed = {sent, valid} if query else {base}
        return state == "active" and boundary == "request-window" and progress in allowed
    if failed_check in {"slot-end-rx", "slot-end-deadline"}:
        return state == "active" and boundary == "slot-end" and progress == (valid if query else base)
    if failed_check == "unexpected-response":
        allowed = {sent, valid} if query else {base}
        return state == "active" and boundary in {"request-window", "slot-end"} and progress in allowed
    if failed_check == "transaction":
        if state == "active" and boundary == "slot-start" and progress == base:
            return True
        if query and state == "active" and boundary == "request-window" and progress == sent:
            return True
        full = _pre_window_base_progress(strategy, 60)
        return slot == 60 and boundary == "window-end" and completed_slots == 60 and progress == full

    full = _pre_window_base_progress(strategy, 60)
    if failed_check in {"cutoff-clock", "cutoff-wds-drain", "cutoff-wds-continuity"}:
        return (
            state == "active"
            and completed_slots == 60
            and slot == 60
            and boundary == "window-end"
            and progress == full
        )
    if failed_check in {"post-delay-clock", "post-delay-deadline"}:
        return (
            state == "terminal"
            and completed_slots == 60
            and slot == 60
            and boundary == "post-delay"
            and progress == _pre_window_base_progress(strategy, 60, 2)
        )
    return False


def _translate_v17_final_record(
    stripped: bytes, pre_strategy: str, pre_completed: bool
) -> tuple[bytes, str | None]:
    phase_match = re.match(rb"ims_final_observation phase=([^ ]+) ", stripped)
    if phase_match is None:
        raise ReduceError(ErrorCode.IMSA_FINAL_INVALID_SHAPE)
    phase = phase_match.group(1)
    prefix = (
        b"ims_final_observation phase="
        + phase
        + b" strategy=quiet-wds-rx-16x3s pre_strategy="
        + pre_strategy.encode("ascii")
        + b" "
    )
    if not stripped.startswith(prefix):
        raise ReduceError(ErrorCode.FINAL_OBSERVATION_STRATEGY_CONTRACT)
    translated = (
        b"ims_final_observation phase="
        + phase
        + b" strategy=quiet-wds-rx-16x3s "
        + stripped[len(prefix) :]
    )
    final_transaction = PRE_WINDOW_STRATEGIES[pre_strategy]["final_transaction"]
    transaction_field = f"imsa_next_transaction={final_transaction}".encode("ascii")
    mapped_failed_check: str | None = None
    if phase == b"entry":
        if (
            not pre_completed
            or b"pre_samples=" in translated
            or translated.count(transaction_field) != 1
            or translated.count(b" ims_wds_next_transaction=8 ") != 1
        ):
            raise ReduceError(ErrorCode.IMSA_FINAL_ENTRY_CONTRACT)
        translated = translated.replace(
            b" ims_wds_next_transaction=8 ",
            b" pre_samples=60 ims_wds_next_transaction=8 ",
            1,
        )
        translated = translated.replace(
            transaction_field, b"imsa_next_transaction=63", 1
        )
    elif phase == b"terminal":
        needle = transaction_field + b" imsa_transaction_delta="
        if translated.count(needle) != 1:
            raise ReduceError(ErrorCode.IMSA_FINAL_TERMINAL_CONTRACT)
        translated = translated.replace(needle, b"imsa_transaction_delta=", 1)
    elif phase == b"invalid":
        failed_check_matches = re.findall(rb" failed_check=([^ ]+) ", translated)
        if len(failed_check_matches) != 1:
            raise ReduceError(ErrorCode.IMSA_FINAL_INVALID_SHAPE)
        failed_check = failed_check_matches[0].decode("ascii")
        if failed_check not in FINAL_OBSERVATION_FAILED_CHECKS:
            raise ReduceError(ErrorCode.IMSA_FINAL_INVALID_SHAPE)
        transaction_match = re.search(
            rb" imsa_next_transaction=(0|[1-9]|[1-5][0-9]|6[0-3]) "
            rb"ims_wds_next_transaction=",
            translated,
        )
        if transaction_match is None:
            raise ReduceError(ErrorCode.IMSA_FINAL_INVALID_SHAPE)
        observed_transaction = int(transaction_match.group(1))
        transaction_check = "entry-imsa-transaction-mismatch"
        if not pre_completed:
            if (
                failed_check not in PRE_NOT_ATTEMPTED_FAILED_CHECKS
                or observed_transaction > 3
                or (
                    failed_check
                    in PRE_NOT_ATTEMPTED_IMSA_TRANSACTION_THREE_CHECKS
                    and observed_transaction != 3
                )
            ):
                raise ReduceError(ErrorCode.IMSA_FINAL_INVALID_ORDER)
        if pre_completed:
            if (
                failed_check in PRE_COMPLETION_IMPOSSIBLE_FAILED_CHECKS
                or observed_transaction != final_transaction
            ):
                raise ReduceError(ErrorCode.IMSA_FINAL_INVALID_ORDER)
        private_failed_check = {
            "pre-window-incomplete": "post-general-wds",
            transaction_check: "entry-imsa-transaction-not-63",
        }.get(failed_check, failed_check)
        if private_failed_check != failed_check:
            public_token = f" failed_check={failed_check} ".encode("ascii")
            private_token = (
                f" failed_check={private_failed_check} ".encode("ascii")
            )
            if translated.count(public_token) != 1:
                raise ReduceError(ErrorCode.IMSA_FINAL_INVALID_SHAPE)
            translated = translated.replace(public_token, private_token, 1)
            mapped_failed_check = failed_check
        needle = transaction_match.group(0)[1:]
        translated = translated.replace(
            needle,
            b"ims_wds_next_transaction=",
            1,
        )
    elif phase != b"slot":
        raise ReduceError(ErrorCode.IMSA_FINAL_INVALID_SHAPE)
    return translated + b"\n", mapped_failed_check


def _prepare_v17_stream(
    source: BinaryIO, pre_strategy: str
) -> tuple[io.BytesIO, dict[str, int], str | None]:
    contract = PRE_WINDOW_STRATEGIES[pre_strategy]
    projection = {
        "imsa_pre_query_strategy": contract["query"],
        "imsa_pre_quiet_strategy": contract["quiet"],
        "imsa_pre_entry": 0,
        "imsa_pre_slot_records": 0,
        "imsa_pre_terminal": 0,
        "imsa_pre_window_status": 3,
        "imsa_pre_post_delay": 0,
        "imsa_pre_slots_completed": 0,
        "imsa_pre_drain_checkpoints": 0,
        "ims_wds_pre_window_drains": 0,
        "imsa_pre_registration_requests": 0,
        "imsa_pre_response_successes": 0,
        "imsa_pre_registration_present": 0,
        "imsa_pre_registration_nonzero": 0,
        "imsa_pre_transaction_delta": 0,
        "ims_wds_pre_window_transaction_delta": 0,
        "imsa_pre_final_transaction": 0,
        "legacy_nas_attempts": 0,
    }
    transformed = io.BytesIO()
    consumed = 0
    state = "before-entry"
    completed_slots = 0
    post_dfs_link_seen = False
    prefix_qmi_seen = False
    prefix_mode_seen = False
    prefix_connection_seen = False
    prefix_deferred_seen = False
    prefix_owner_seen = False
    prefix_wds_seen = False
    prefix_dfs_index = 0
    prefix_post_settings_seen = False
    pending_wds: dict[str, object] | None = None
    mapped_final_failed_check: str | None = None
    saw_final = False
    saw_legacy_nas = False

    while True:
        line = source.readline(MAX_LINE_BYTES + 1)
        if not line:
            break
        consumed += len(line)
        if consumed > MAX_INPUT_BYTES:
            raise ReduceError(ErrorCode.INPUT_BYTES_BOUND)
        if len(line) > MAX_LINE_BYTES:
            raise ReduceError(ErrorCode.INPUT_LINE_BOUND)
        stripped = _exact_record_body(line)
        if stripped is None:
            if line.startswith(b"imsa_pre_window "):
                raise ReduceError(ErrorCode.IMSA_PRE_WINDOW_SHAPE)
            if line.startswith(b"ims_final_observation "):
                raise ReduceError(ErrorCode.IMSA_FINAL_INVALID_SHAPE)
            raise ReduceError(ErrorCode.INPUT_LINE_BOUND)

        if pending_wds is not None and not stripped.startswith(
            b"imsa_pre_window phase=invalid "
        ):
            raise ReduceError(ErrorCode.IMSA_PRE_WINDOW_ORDER)

        if stripped.startswith(b"qmi_cellular_begin "):
            if stripped != QMI_BEGIN or prefix_qmi_seen or state != "before-entry":
                raise ReduceError(ErrorCode.IMSA_PRE_WINDOW_ORDER)
            prefix_qmi_seen = True
        if stripped.startswith(b"qmi_cellular_mode "):
            if (
                stripped != DIAGNOSTIC_MODE
                or not prefix_qmi_seen
                or prefix_mode_seen
                or state != "before-entry"
            ):
                raise ReduceError(ErrorCode.IMSA_PRE_WINDOW_ORDER)
            prefix_mode_seen = True
        if stripped.startswith(b"ims_wds phase=status-indication "):
            if (
                stripped != IMS_OWNER_CONNECTED_INDICATION
                or not prefix_mode_seen
                or prefix_connection_seen
                or state != "before-entry"
            ):
                raise ReduceError(ErrorCode.IMSA_PRE_WINDOW_ORDER)
            prefix_connection_seen = True
        if stripped.startswith(b"ims_wds phase=status "):
            raise ReduceError(ErrorCode.IMSA_PRE_WINDOW_ORDER)
        if stripped.startswith(b"ims_wds phase=settings-deferred-diagnostic "):
            if (
                stripped != IMS_OWNER_SETTINGS_DEFERRED
                or not prefix_connection_seen
                or prefix_deferred_seen
                or state != "before-entry"
            ):
                raise ReduceError(ErrorCode.IMSA_PRE_WINDOW_ORDER)
            prefix_deferred_seen = True
        if stripped.startswith(b"ims_wds phase=settings-immediate-diagnostic "):
            raise ReduceError(ErrorCode.IMSA_PRE_WINDOW_ORDER)
        if stripped.startswith(b"ims_wds result=owner-connected "):
            if (
                IMS_OWNER_DEFERRED_READY_RE.fullmatch(stripped) is None
                or not prefix_deferred_seen
                or prefix_owner_seen
                or state != "before-entry"
            ):
                raise ReduceError(ErrorCode.IMSA_PRE_WINDOW_ORDER)
            prefix_owner_seen = True
        if stripped.startswith(b"wds_policy result=ready "):
            if (
                WDS_POLICY_READY_RE.fullmatch(stripped) is None
                or not prefix_owner_seen
                or prefix_wds_seen
                or state != "before-entry"
            ):
                raise ReduceError(ErrorCode.IMSA_PRE_WINDOW_ORDER)
            prefix_wds_seen = True
        if stripped.startswith(b"wds_policy phase=settings-diagnostic "):
            raise ReduceError(ErrorCode.IMSA_PRE_WINDOW_ORDER)
        if stripped.startswith(b"bootstrap domain=dfs-policy-"):
            match = DFS_POLICY_RE.fullmatch(stripped)
            if (
                match is None
                or not prefix_wds_seen
                or state != "before-entry"
                or prefix_dfs_index >= len(DFS_PHASE_ORDER)
                or match.group(1) != DFS_PHASE_ORDER[prefix_dfs_index]
            ):
                raise ReduceError(ErrorCode.IMSA_PRE_WINDOW_ORDER)
            prefix_dfs_index += 1
        if stripped.startswith(
            b"ims_wds phase=settings-post-dfs-diagnostic "
        ):
            match = IMS_OWNER_POST_DFS_SETTINGS_RE.fullmatch(stripped)
            if (
                match is None
                or int(match.group(1)) != 7
                or prefix_dfs_index != len(DFS_PHASE_ORDER)
                or prefix_post_settings_seen
                or state != "before-entry"
            ):
                raise ReduceError(ErrorCode.IMSA_PRE_WINDOW_ORDER)
            prefix_post_settings_seen = True
        if stripped.startswith(
            b"ims_wds phase=link-configured-post-dfs-diagnostic "
        ):
            if (
                stripped != IMS_OWNER_POST_DFS_LINK_CONFIGURED
                or not prefix_post_settings_seen
                or post_dfs_link_seen
                or state != "before-entry"
            ):
                raise ReduceError(ErrorCode.IMSA_PRE_WINDOW_ORDER)
            post_dfs_link_seen = True

        common_complete = (
            prefix_qmi_seen
            and prefix_mode_seen
            and prefix_connection_seen
            and prefix_deferred_seen
            and prefix_owner_seen
            and prefix_wds_seen
            and prefix_dfs_index == len(DFS_PHASE_ORDER)
            and prefix_post_settings_seen
            and post_dfs_link_seen
        )

        if stripped.startswith(b"imsa_pre_sockets "):
            raise ReduceError(ErrorCode.IMSA_PRE_WINDOW_SHAPE)

        if stripped.startswith(
            b"ims_wds result=connection-continuity-invalid phase=pre-window "
        ):
            match = IMS_WDS_PRE_WINDOW_CONTINUITY_INVALID_RE.fullmatch(stripped)
            if (
                match is None
                or pending_wds is not None
                or not common_complete
                or saw_legacy_nas
                or saw_final
            ):
                raise ReduceError(ErrorCode.IMS_WDS_CONTINUITY_INVALID_SHAPE)
            attempt = int(match.group(1))
            boundary = match.group(2).decode("ascii")
            status = match.group(3).decode("ascii")
            flags = tuple(int(value) for value in match.groups()[3:9])
            (
                cause_shape,
                basic_end,
                verbose_type,
                verbose_end,
                bearer_age,
            ) = (value.decode("ascii") for value in match.groups()[9:])
            semantic = _final_continuity_has_semantic_failure(status, flags)
            # @ref LLP 0157#v17-pre-window-imsa-package-discriminator — a
            # recovered transition retains its nonconnected/mixed status; a
            # CONNECTED PRE projection therefore cannot also be recovered.
            state_reachable = (
                status != "none"
                and not (
                    status == "connected"
                    and (flags[3] != 1 or flags[2] != 0)
                )
                and not (
                    status in NONCONNECTED_STATUS_CLASSES
                    and flags[3] == 1
                    and flags[2] != 1
                )
                and _continuity_cause_state_reachable(
                    status,
                    cause_shape,
                    basic_end,
                    verbose_type,
                    verbose_end,
                    bearer_age,
                )
                and _v17_pre_bearer_age_reachable(
                    status, attempt, boundary, bearer_age
                )
            )
            drain_failure = flags[5] == 1 and not semantic
            position_ok = (
                attempt == -1
                and boundary == "entry"
                and state == "before-entry"
            ) or (
                attempt == 60
                and boundary == "window-end"
                and state == "active"
                and completed_slots == 60
            )
            if not state_reachable or not position_ok or not (semantic or drain_failure):
                raise ReduceError(ErrorCode.IMS_WDS_CONTINUITY_INVALID_SHAPE)
            pending_wds = {
                "attempt": attempt,
                "boundary": boundary,
                "kind": "semantic" if semantic else "drain",
                "projection": (status, *flags, cause_shape, basic_end,
                               verbose_type, verbose_end, bearer_age),
            }
            continue

        if stripped.startswith(
            b"ims_wds result=connection-continuity-invalid "
            b"phase=final-observation "
        ):
            match = IMS_WDS_FINAL_CONTINUITY_INVALID_RE.fullmatch(stripped)
            if match is not None and state == "post-delay":
                status = match.group(4).decode("ascii")
                attempt = int(match.group(2))
                boundary = match.group(3).decode("ascii")
                bearer_age = match.group(15).decode("ascii")
                if not _v17_final_bearer_age_reachable(
                    status, attempt, boundary, bearer_age
                ):
                    raise ReduceError(
                        ErrorCode.IMS_WDS_CONTINUITY_INVALID_SHAPE
                    )

        if stripped.startswith(b"imsa_pre_window phase=entry "):
            match = IMSA_PRE_WINDOW_ENTRY_RE.fullmatch(stripped)
            if (
                match is None
                or match.group(1).decode("ascii") != pre_strategy
                or state != "before-entry"
                or not common_complete
                or saw_final
                or saw_legacy_nas
            ):
                raise ReduceError(ErrorCode.IMSA_PRE_WINDOW_ORDER)
            state = "active"
            projection["imsa_pre_entry"] = 1
            projection["imsa_pre_drain_checkpoints"] = 1
            projection["ims_wds_pre_window_drains"] = 1
            continue

        if stripped.startswith(b"imsa_pre_window phase=slot "):
            match = IMSA_PRE_WINDOW_SLOT_RE.fullmatch(stripped)
            if match is None:
                raise ReduceError(ErrorCode.IMSA_PRE_WINDOW_SHAPE)
            values = tuple(int(value) for value in match.groups()[1:])
            slot = values[0]
            k = slot + 1
            expected_bit = contract["query"]
            expected_requests = k if expected_bit else 0
            expected_transaction = 3 + k if expected_bit else 3
            if (
                match.group(1).decode("ascii") != pre_strategy
                or state != "active"
                or slot != completed_slots
                or values[1:5] != (expected_bit,) * 4
                or values[5] != k
                or values[6] != k + 1
                or values[7] != 1
                or values[8:11] != (expected_requests,) * 3
                or values[11] != 0
                or values[12] != expected_transaction
            ):
                raise ReduceError(ErrorCode.IMSA_PRE_WINDOW_ORDER)
            completed_slots = k
            projection["imsa_pre_slot_records"] = k
            projection["imsa_pre_slots_completed"] = k
            projection["imsa_pre_drain_checkpoints"] = k + 1
            projection["imsa_pre_registration_requests"] = expected_requests
            projection["imsa_pre_response_successes"] = expected_requests
            projection["imsa_pre_registration_present"] = expected_requests
            projection["imsa_pre_final_transaction"] = expected_transaction
            continue

        if stripped.startswith(b"imsa_pre_window phase=terminal "):
            match = IMSA_PRE_WINDOW_TERMINAL_RE.fullmatch(stripped)
            if match is None:
                raise ReduceError(ErrorCode.IMSA_PRE_WINDOW_SHAPE)
            observed = tuple(int(value) for value in match.groups()[1:])
            expected = (
                contract["requests"],
                contract["responses"],
                contract["present"],
                contract["transaction_delta"],
                contract["final_transaction"],
            )
            if (
                match.group(1).decode("ascii") != pre_strategy
                or state != "active"
                or completed_slots != 60
                or observed != expected
            ):
                raise ReduceError(ErrorCode.IMSA_PRE_WINDOW_ORDER)
            state = "terminal"
            projection["imsa_pre_terminal"] = 1
            projection["imsa_pre_window_status"] = 0
            projection["ims_wds_pre_window_drains"] = 2
            projection["imsa_pre_transaction_delta"] = contract[
                "transaction_delta"
            ]
            projection["ims_wds_pre_window_transaction_delta"] = 0
            for attempt in range(60):
                transformed.write(
                    b"imsa_pre_sockets attempt="
                    + str(attempt).encode("ascii")
                    + b" status=0 qmi_error=0 registration=0 "
                    b"technology=4294967295 registration_present=1\n"
                )
            continue

        if stripped.startswith(b"imsa_pre_window phase=post-delay "):
            match = IMSA_PRE_WINDOW_POST_DELAY_RE.fullmatch(stripped)
            if (
                match is None
                or match.group(1).decode("ascii") != pre_strategy
                or int(match.group(2)) != contract["final_transaction"]
                or state != "terminal"
            ):
                raise ReduceError(ErrorCode.IMSA_PRE_WINDOW_ORDER)
            state = "post-delay"
            projection["imsa_pre_post_delay"] = 1
            continue

        if stripped.startswith(b"imsa_pre_window phase=invalid "):
            match = IMSA_PRE_WINDOW_INVALID_RE.fullmatch(stripped)
            if match is None:
                raise ReduceError(ErrorCode.IMSA_PRE_WINDOW_SHAPE)
            strategy = match.group(1).decode("ascii")
            values = (
                int(match.group(2)),
                match.group(3).decode("ascii"),
                match.group(4).decode("ascii"),
                match.group(5).decode("ascii"),
                *(int(match.group(index)) for index in range(6, 15)),
            )
            entry_imsa_drain_failure_class = (
                match.group(15).decode("ascii")
                if match.group(15) is not None
                else None
            )
            entry_imsa_indications_consumed = (
                int(match.group(16)) if match.group(16) is not None else None
            )
            is_entry_imsa_drain = values == (
                -1,
                "entry",
                "imsa-drain",
                "entry-imsa-drain",
                1,
                0,
                0,
                0,
                0,
                0,
                0,
                0,
                3,
            )
            has_entry_imsa_drain_projection = (
                entry_imsa_drain_failure_class is not None
            )
            if (
                is_entry_imsa_drain != has_entry_imsa_drain_projection
                or (
                    has_entry_imsa_drain_projection
                    and (
                        entry_imsa_drain_failure_class == "indication-cap"
                    )
                    != (entry_imsa_indications_consumed == 64)
                )
            ):
                raise ReduceError(ErrorCode.IMSA_PRE_WINDOW_SHAPE)
            if (
                strategy != pre_strategy
                or not common_complete
                or saw_legacy_nas
                or saw_final
                or not _pre_window_invalid_reachable(
                strategy, state, completed_slots, values, pending_wds
                )
            ):
                raise ReduceError(ErrorCode.IMSA_PRE_WINDOW_ORDER)
            raise PreWindowError(
                strategy,
                *values,
                entry_imsa_drain_failure_class=(
                    entry_imsa_drain_failure_class
                ),
                entry_imsa_indications_consumed=(
                    entry_imsa_indications_consumed
                ),
                wds_projection=(
                    pending_wds["projection"]
                    if pending_wds is not None
                    else None
                ),
            )

        if stripped.startswith(b"imsa_pre_window "):
            raise ReduceError(ErrorCode.IMSA_PRE_WINDOW_SHAPE)

        if stripped.startswith(b"legacy_nas_terminal "):
            if saw_final:
                raise ReduceError(ErrorCode.LEGACY_NAS_TERMINAL_ORDER)
            if state not in {"before-entry", "post-delay"}:
                raise ReduceError(ErrorCode.IMSA_PRE_WINDOW_ORDER)
            match = LEGACY_NAS_TERMINAL_RE.fullmatch(stripped)
            if match is not None:
                projection["legacy_nas_attempts"] = int(match.group(3))
            saw_legacy_nas = True

        if stripped.startswith(b"ims_final_observation "):
            is_invalid = stripped.startswith(
                b"ims_final_observation phase=invalid "
            )
            if is_invalid and state == "before-entry" and common_complete:
                raise ReduceError(ErrorCode.IMSA_FINAL_INVALID_ORDER)
            if not is_invalid and state != "post-delay":
                raise ReduceError(ErrorCode.IMSA_PRE_WINDOW_ORDER)
            if state not in {"before-entry", "post-delay"}:
                raise ReduceError(ErrorCode.IMSA_PRE_WINDOW_ORDER)
            saw_final = True
            translated_final, mapped_failed_check = _translate_v17_final_record(
                stripped, pre_strategy, state == "post-delay"
            )
            if mapped_failed_check is not None:
                mapped_final_failed_check = mapped_failed_check
            if is_invalid and state == "before-entry":
                observed_transaction = re.search(
                    rb" imsa_next_transaction=(0|[1-3]) "
                    rb"ims_wds_next_transaction=",
                    stripped,
                )
                if observed_transaction is None:
                    raise ReduceError(ErrorCode.IMSA_FINAL_INVALID_SHAPE)
                projection["imsa_pre_final_transaction"] = int(
                    observed_transaction.group(1)
                )
                projection["imsa_pre_window_status"] = 3
            transformed.write(translated_final)
            continue

        if stripped.startswith(b"qmi_call_done "):
            fields = _parse_fixed_int_record(
                stripped,
                b"qmi_call_done ",
                QMI_CALL_DONE_V17_KEYS,
                (b"android_stack=false", b"target=diagnostic-none"),
            )
            if fields is None:
                raise ReduceError(ErrorCode.CALL_DONE_SHAPE)
            translated = stripped.replace(
                b"imsa_pre_window_status=0", b"imsa_pre_sockets=1", 1
            ).replace(b"target=diagnostic-none", b"target=attended-peer", 1)
            transformed.write(translated + b"\n")
            continue

        transformed.write(line)

    if pending_wds is not None or state in {"active", "terminal"}:
        raise ReduceError(ErrorCode.IMSA_PRE_WINDOW_ORDER)
    transformed.seek(0)
    return transformed, projection, mapped_final_failed_check


def _reproject_v17_final_error(
    error: FinalObservationError, mapped_failed_check: object
) -> None:
    if mapped_failed_check is None:
        return
    if not isinstance(mapped_failed_check, str):
        raise ReduceError(ErrorCode.INTERNAL)
    private_failed_check = {
        "pre-window-incomplete": "post-general-wds",
        "entry-imsa-transaction-mismatch": "entry-imsa-transaction-not-63",
    }.get(mapped_failed_check)
    if private_failed_check is None:
        raise ReduceError(ErrorCode.INTERNAL)
    private_token = f"failed_check={private_failed_check}"
    public_token = f"failed_check={mapped_failed_check}"
    if error.detail.count(private_token) != 1:
        raise ReduceError(ErrorCode.INTERNAL)
    error.detail = error.detail.replace(private_token, public_token, 1)


def _reproject_v17_final_continuity(error: ContinuityError) -> None:
    private_pre = " imsa_pre_samples=60 imsa_pre_registration_max=0"
    if error.detail.count(private_pre) != 1 or any(
        error.detail.count(f" {name}=") != 1
        for name in (
            "imsa_registration_samples",
            "imsa_voice_samples",
            "imsa_registration_requests",
            "imsa_voice_requests",
        )
    ):
        raise ReduceError(ErrorCode.INTERNAL)
    error.detail = error.detail.replace(private_pre, "", 1)


def _reduce_v18_stream(
    source: BinaryIO,
    expected_experiment: str | None = None,
    expected_strategy: str | None = None,
    expected_host_contract: str | None = None,
    *,
    allow_v19_combined_final_wds_drain: bool = False,
) -> bytes:
    """Reduce only the one exact v17 fixed contract."""
    if expected_experiment != _V18_FINAL_OBSERVATION_EXPERIMENT:
        raise ReduceError(ErrorCode.EXPERIMENT_CONTRACT)
    if expected_strategy not in PRE_WINDOW_STRATEGIES:
        raise ReduceError(ErrorCode.FINAL_OBSERVATION_STRATEGY_CONTRACT)
    if expected_host_contract != _V18_HOST_REDUCTION_CONTRACT:
        raise ReduceError(ErrorCode.NAS_PRIMARY_PROJECTION_INVALID)
    prepared, projection, mapped_failed_check = _prepare_v17_stream(
        source, expected_strategy
    )
    pre_suffix = (
        f" pre_strategy={expected_strategy} "
        f"imsa_pre_window_status={projection['imsa_pre_window_status']} "
        f"imsa_pre_post_delay={projection['imsa_pre_post_delay']} "
        f"imsa_pre_slots_completed={projection['imsa_pre_slots_completed']} "
        "imsa_pre_drain_checkpoints="
        f"{projection['imsa_pre_drain_checkpoints']} "
        f"ims_wds_pre_window_drains={projection['ims_wds_pre_window_drains']} "
        "imsa_pre_registration_requests="
        f"{projection['imsa_pre_registration_requests']} "
        "imsa_pre_response_successes="
        f"{projection['imsa_pre_response_successes']} "
        "imsa_pre_registration_present="
        f"{projection['imsa_pre_registration_present']} "
        "imsa_pre_registration_nonzero="
        f"{projection['imsa_pre_registration_nonzero']} "
        "imsa_pre_transaction_delta="
        f"{projection['imsa_pre_transaction_delta']} "
        "ims_wds_pre_window_transaction_delta="
        f"{projection['ims_wds_pre_window_transaction_delta']} "
        "imsa_pre_final_transaction="
        f"{projection['imsa_pre_final_transaction']} "
        f"legacy_nas_attempts={projection['legacy_nas_attempts']}"
    )
    try:
        core = _reduce_stream_core(
            prepared,
            _V16_FINAL_OBSERVATION_EXPERIMENT,
            "quiet-wds-rx-16x3s",
            _V18_HOST_REDUCTION_CONTRACT,
            allow_v19_combined_final_wds_drain=(
                allow_v19_combined_final_wds_drain
            ),
        )
    except FinalObservationError as error:
        _reproject_v17_final_error(
            error, mapped_failed_check
        )
        error.detail += pre_suffix
        raise
    except ContinuityError as error:
        if error.detail.startswith("phase=final-observation "):
            _reproject_v17_final_continuity(error)
            error.detail += pre_suffix
        raise
    core_values: dict[str, int] = {}
    for line in core.decode("ascii").splitlines():
        key, raw = line.split("=", 1)
        core_values[key] = int(raw)
    values = {**core_values, **projection}
    return "".join(
        f"{name}={values[name]}\n" for name in V17_OUTPUT_ORDER
    ).encode("ascii")


def _closed_bucket_code(value: str, cap: str) -> int:
    if value == "absent":
        return 0
    if value == cap:
        return int(cap.removesuffix("plus")) + 1
    if value.isdecimal():
        number = int(value)
        cap_number = int(cap.removesuffix("plus"))
        if 0 <= number < cap_number:
            return number + 1
    raise ReduceError(ErrorCode.NAS_AUTO_REGISTER_CONTINUITY_SHAPE)


def _render_fixed_int_record(
    prefix: bytes,
    keys: tuple[str, ...],
    fields: dict[str, int],
    suffix: tuple[bytes, ...] = (),
) -> bytes:
    if set(fields) != set(keys):
        raise ReduceError(ErrorCode.INTERNAL)
    pieces = [
        key.encode("ascii") + b"=" + str(fields[key]).encode("ascii")
        for key in keys
    ]
    return prefix + b" ".join((*pieces, *suffix)) + b"\n"


def _quiet_final_adapter_lines() -> list[bytes]:
    """Build the private v18-shaped quiet final used only by the core adapter."""
    lines = [
        b"ims_final_observation phase=entry strategy=quiet-wds-rx-16x3s "
        b"pre_strategy=quiet-imsa-rx-60x1s slots=16 slot_ms=3000 "
        b"subslot_ms=1000 request_deadline_ms=900 max_late_ms=100 "
        b"window_ms=48000 scheduled_wds_drains=33 "
        b"ims_wds_next_transaction=8 imsa_next_transaction=3 "
        b"final_age_3s_bucket=absent\n"
    ]
    for slot in range(16):
        for boundary, drains in (
            ("slot-start", 2 * slot + 1),
            ("slot-post-subslots", 2 * slot + 2),
        ):
            lines.append(
                (
                    "ims_final_observation phase=slot "
                    "strategy=quiet-wds-rx-16x3s "
                    "pre_strategy=quiet-imsa-rx-60x1s "
                    f"slot={slot} boundary={boundary} wds_drains={drains} "
                    "imsa_registration_requests=0 imsa_voice_requests=0 "
                    "ims_wds_next_transaction=8\n"
                ).encode("ascii")
            )
    lines.append(
        b"ims_final_observation phase=terminal "
        b"strategy=quiet-wds-rx-16x3s "
        b"pre_strategy=quiet-imsa-rx-60x1s slot=16 boundary=window-end "
        b"result=complete final_window_status=0 completion_code=4 "
        b"slots_completed=16 wds_drains=33 imsa_registration_requests=0 "
        b"imsa_voice_requests=0 ready_samples=0 ims_wds_next_transaction=8 "
        b"imsa_next_transaction=3 imsa_transaction_delta=0 "
        b"final_age_3s_bucket=absent\n"
    )
    return lines


def _private_v18_done_suffix(legacy_one: int) -> list[bytes]:
    cellular = {key: 0 for key in QMI_CELLULAR_DONE_FIXED_KEYS}
    cellular["nas_legacy_registration_one"] = legacy_one
    call = {key: 0 for key in QMI_CALL_DONE_V17_KEYS}
    call.update(
        {
            "imsa_pre_window_status": 0,
            "dfs_socket_prepare": 1,
            "dfs_sockets": 1,
            "imsa_status": 4,
            "dial_authorization": 1,
            "outgoing_call": 1,
            "incoming_call": 1,
        }
    )
    return [
        _render_fixed_int_record(
            b"qmi_cellular_done ", QMI_CELLULAR_DONE_FIXED_KEYS, cellular
        ),
        _render_fixed_int_record(
            b"qmi_call_done ", QMI_CALL_DONE_V17_KEYS, call,
            (b"android_stack=false", b"target=diagnostic-none"),
        ),
        b"EXPOSE payload event=payload_done script=/expose-rc "
        b"lines=80 failures=0\n",
    ]


def _private_v18_success_suffix(legacy_one: int) -> list[bytes]:
    return [
        b"legacy_nas_terminal phase=serving outcome=success attempts=7 "
        b"nas_serving_observation=0 nas_legacy_registration_one="
        + str(legacy_one).encode("ascii")
        + b"\n",
        *_quiet_final_adapter_lines(),
        *_private_v18_done_suffix(legacy_one),
    ]


def _require_v19_upstream_success(
    transformed: list[bytes], legacy_one: int = 0,
    nas_auto_register_order_projection: str | None = None,
) -> None:
    private = io.BytesIO(
        b"".join((*transformed, *_private_v18_success_suffix(legacy_one)))
    )
    try:
        _reduce_v18_stream(
            private,
            _V18_FINAL_OBSERVATION_EXPERIMENT,
            "quiet-imsa-rx-60x1s",
            _V18_HOST_REDUCTION_CONTRACT,
        )
    except ReduceError as error:
        raise _nas_auto_register_order_error(
            nas_auto_register_order_projection,
            "upstream-success-adapter",
            error.code,
        ) from error


def _require_v19_completed_action_prefix(
    transformed: list[bytes], legacy_one: int,
    nas_auto_register_order_projection: str | None = None,
) -> None:
    """Seal the private common/PRE/action adapter before final observation."""
    private = io.BytesIO(
        b"".join(
            (
                *transformed,
                *_quiet_final_adapter_lines(),
                *_private_v18_done_suffix(legacy_one),
            )
        )
    )
    try:
        _reduce_v18_stream(
            private,
            _V18_FINAL_OBSERVATION_EXPERIMENT,
            "quiet-imsa-rx-60x1s",
            _V18_HOST_REDUCTION_CONTRACT,
        )
    except ReduceError as error:
        raise _nas_auto_register_order_error(
            nas_auto_register_order_projection,
            "completed-action-prefix-adapter",
            error.code,
        ) from error


def _v19_continuity_position(
    boundary: str, slots: int, drains: int, *, survived: bool
) -> tuple[int, str] | None:
    if survived:
        return (16, "window-end") if (
            boundary == "final-cutoff" and slots == 16 and drains == 33
        ) else None
    if boundary == "final-entry" and slots == 0 and drains == 0:
        return -1, "entry"
    if (
        boundary == "slot-start"
        and 1 <= slots < 16
        and drains == 2 * slots
    ):
        return slots, "slot-start"
    if (
        boundary == "slot-post-subslots"
        and 0 <= slots < 16
        and drains == 2 * slots + 1
    ):
        return slots, "slot-post-subslots"
    if boundary == "final-cutoff" and slots == 16 and drains == 32:
        return 16, "window-end"
    return None


def _v19_wds_projection(
    body: bytes,
) -> tuple[int, str, str, tuple[int, ...], tuple[str, ...]] | None:
    match = IMS_WDS_FINAL_CONTINUITY_INVALID_RE.fullmatch(body)
    if match is None or match.group(1) != b"final-observation":
        return None
    attempt = int(match.group(2))
    boundary = match.group(3).decode("ascii")
    status = match.group(4).decode("ascii")
    flags = tuple(int(value) for value in match.groups()[4:10])
    semantic = tuple(value.decode("ascii") for value in match.groups()[10:])
    return attempt, boundary, status, flags, semantic


def _v19_validate_continuity_terminal(
    match: re.Match[bytes],
    wds: tuple[int, str, str, tuple[int, ...], tuple[str, ...]] | None,
    nas_auto_register_continuity_order_projection: str | None = None,
) -> dict[str, int | str]:
    boundary = match.group(2).decode("ascii")
    result = match.group(3).decode("ascii")
    continuity_status = int(match.group(4))
    slots = int(match.group(5))
    drains = int(match.group(6))
    status = match.group(7).decode("ascii")
    flags = tuple(int(match.group(index)) for index in range(8, 12))
    cause = tuple(match.group(index).decode("ascii") for index in range(12, 18))
    survived = result == "survived"
    if continuity_status != {
        "survived": 0,
        "target-disconnected": 2,
        "non-target": 3,
    }[result]:
        raise ReduceError(ErrorCode.NAS_AUTO_REGISTER_CONTINUITY_SHAPE)
    position = _v19_continuity_position(
        boundary, slots, drains, survived=survived
    )
    if position is None:
        raise _nas_auto_register_continuity_order_error(
            nas_auto_register_continuity_order_projection,
            "continuity-terminal-position",
        )
    if survived:
        if (
            wds is not None
            or status != "connected"
            or flags != (0, 0, 0, 1)
            or cause != (
                "none", "absent", "absent", "absent", "absent", "absent"
            )
        ):
            raise ReduceError(ErrorCode.NAS_AUTO_REGISTER_CONTINUITY_SHAPE)
    else:
        if wds is None:
            raise _nas_auto_register_continuity_order_error(
                nas_auto_register_continuity_order_projection,
                "continuity-terminal-wds-required",
            )
        wds_attempt, wds_boundary, wds_status, wds_flags, wds_cause = wds
        terminal_flags = (*flags, 0, 0)
        if (
            (wds_attempt, wds_boundary) != position
            or wds_status != status
            or wds_flags != terminal_flags
            or wds_cause != cause
            or not _final_continuity_has_semantic_failure(
                status, terminal_flags
            )
            or not _continuity_cause_state_reachable(status, *cause[:5])
            or not _final_age_reachable(status, *position, cause[5])
            or not _v17_final_bearer_age_reachable(
                status, *position, cause[4]
            )
        ):
            raise ReduceError(ErrorCode.NAS_AUTO_REGISTER_CONTINUITY_SHAPE)
        primary = (
            status == "disconnected"
            and flags == (0, 0, 0, 0)
        )
        if (result == "target-disconnected") != primary:
            raise ReduceError(ErrorCode.NAS_AUTO_REGISTER_CONTINUITY_SHAPE)
        if result not in {"target-disconnected", "non-target"}:
            raise ReduceError(ErrorCode.NAS_AUTO_REGISTER_CONTINUITY_SHAPE)
    return {
        "result": result,
        "boundary": boundary,
        "slots": slots,
        "drains": drains,
        "status": status,
        "reconfiguration": flags[0],
        "wrong_family": flags[1],
        "recovered": flags[2],
        "current_connected": flags[3],
        "cause_shape": cause[0],
        "basic_end": cause[1],
        "verbose_type": cause[2],
        "verbose_end": cause[3],
        "bearer_age": cause[4],
        "final_age": cause[5],
    }


def _v19_validate_continuity_invalid(
    match: re.Match[bytes],
    wds: tuple[int, str, str, tuple[int, ...], tuple[str, ...]] | None,
    final_invalid: dict[str, int | str] | None,
    nas_auto_register_continuity_order_projection: str | None = None,
) -> None:
    boundary = match.group(2).decode("ascii")
    slots = int(match.group(3))
    drains = int(match.group(4))
    status = match.group(5).decode("ascii")
    flags = tuple(int(match.group(index)) for index in range(6, 12))
    cause = tuple(
        match.group(index).decode("ascii") for index in range(12, 18)
    )
    position = (
        (0, "slot-start")
        if boundary == "slot-start" and slots == 0 and drains == 0
        else _v19_continuity_position(
            boundary, slots, drains, survived=False
        )
    )
    if position is None or final_invalid is None:
        raise _nas_auto_register_continuity_order_error(
            nas_auto_register_continuity_order_projection,
            "continuity-invalid-position-or-final-record",
        )
    attempt, old_boundary = position
    if (
        final_invalid["slot"] != attempt
        or final_invalid["boundary"] != old_boundary
        or final_invalid["status"] != 1
        or final_invalid["reason"] == "wds-continuity"
        or final_invalid["slots"] != slots
        or final_invalid["registration_requests"] != 0
        or final_invalid["voice_requests"] != 0
        or final_invalid["wds_transaction"] != 8
        or final_invalid["final_age"] != cause[5]
        or not _continuity_cause_state_reachable(status, *cause[:5])
        or not _final_age_reachable(status, attempt, old_boundary, cause[5])
    ):
        raise _nas_auto_register_continuity_order_error(
            nas_auto_register_continuity_order_projection,
            "continuity-invalid-final-relation",
        )
    expected_drain = int(final_invalid["reason"] == "wds-drain")
    if flags[5] != expected_drain:
        raise ReduceError(ErrorCode.NAS_AUTO_REGISTER_CONTINUITY_SHAPE)
    if wds is not None:
        wds_attempt, wds_boundary, wds_status, wds_flags, wds_cause = wds
        if (
            (wds_attempt, wds_boundary) != position
            or wds_status != status
            or wds_flags[:5] != flags[:5]
            or expected_drain != 1
            or (wds_flags[4] != 1 and wds_flags[5] != 1)
            or wds_cause != cause
        ):
            raise ReduceError(ErrorCode.NAS_AUTO_REGISTER_CONTINUITY_SHAPE)
    elif (
        status != "connected"
        or flags[:5] != (0, 0, 0, 1, 0)
        or cause != (
            "none", "absent", "absent", "absent", "absent", "absent"
        )
    ):
        raise ReduceError(ErrorCode.NAS_AUTO_REGISTER_CONTINUITY_SHAPE)


def _v19_action_invalid_reachable(
    strategy: str,
    state: str,
    credited_slots: int,
    credited_indications: int,
    credited_legacy_one: int,
    values: tuple[int | str, ...],
) -> bool:
    (
        slot,
        boundary,
        reason,
        failed_check,
        status,
        sent,
        responses,
        reserved,
        completed,
        drains,
        indications,
        legacy_one,
        transaction,
        owner_closed,
        wds_drains,
        imsa_drains,
    ) = values
    contract = NAS_STRATEGIES[strategy]
    receive_reasons = {
        "transport",
        "response-status",
        "response-shape",
        "serving-state",
        "deadline",
        "unexpected-response",
        "unexpected-packet-type",
        "peer-mismatch",
        "packet-oversize",
        "wire-invalid",
        "indication-cap",
    }
    no_response_reasons = {
        "transport",
        "deadline",
        "unexpected-response",
        "unexpected-packet-type",
        "peer-mismatch",
        "packet-oversize",
        "wire-invalid",
        "indication-cap",
    }
    if failed_check == "owner-close":
        expected = (
            contract["total_sent"],
            contract["total_responses"],
            contract["total_reserved"],
            7,
            15,
            credited_legacy_one,
            31,
        )
        observed = (
            sent,
            responses,
            reserved,
            completed,
            drains,
            legacy_one,
            transaction,
        )
        return (
            state == "active"
            and credited_slots == 7
            and slot == 7
            and boundary == "owner-close"
            and reason == "transaction"
            and status == 1
            and indications >= credited_indications
            and indications <= 64
            and legacy_one == credited_legacy_one
            and owner_closed == 1
            and wds_drains == 1
            and imsa_drains == 1
            and observed != expected
        )
    if (
        responses > sent
        or sent - responses > 1
        or transaction != sent + reserved + 1
        or reserved > contract["total_reserved"]
        or indications > 64
        or indications < credited_indications
        or (credited_legacy_one and not legacy_one)
        or (strategy == RESERVE_NAS_TAIL_STRATEGY and legacy_one != 0)
        or (reason == "indication-cap" and indications != 64)
    ):
        return False
    base_zero = (
        sent,
        responses,
        reserved,
        completed,
        drains,
        indications,
        legacy_one,
        transaction,
        wds_drains,
        imsa_drains,
    )
    if failed_check == "internal-contract":
        return (
            state == "before-prefix"
            and slot == -1
            and boundary == "prefix-open"
            and base_zero == (0, 0, 0, 0, 0, 0, 0, 1, 0, 0)
            and (
                (reason == "internal-contract" and owner_closed == 0)
                or (reason == "transaction" and owner_closed == 1)
            )
            and status == 1
        )
    if failed_check == "prefix-open":
        return (
            state == "before-prefix"
            and slot == -1
            and boundary == "prefix-open"
            and reason == "lookup"
            and base_zero == (0, 0, 0, 0, 0, 0, 0, 1, 0, 0)
            and owner_closed == 0
            and status == 1
        )
    prefix_steps = {
        "bind": (0, "prefix-bind-response"),
        "serving": (1, "prefix-serving-response"),
        "system": (2, "prefix-system-response"),
        "signal": (3, "prefix-signal-response"),
        "rf-band": (4, "prefix-rf-band-response"),
    }
    for name, (prior, expected_boundary) in prefix_steps.items():
        send_check = f"prefix-{name}-send"
        response_check = f"prefix-{name}-response"
        if failed_check not in {send_check, response_check}:
            continue
        common = (
            state == "before-prefix"
            and slot == -1
            and boundary == expected_boundary
            and status == 1
            and reserved == 0
            and completed == 0
            and drains == 0
            and legacy_one == 0
            and owner_closed == 1
            and wds_drains == 0
            and imsa_drains == 0
        )
        if not common:
            return False
        if failed_check == send_check:
            return (
                reason == "transport"
                and sent == prior
                and responses == prior
                and transaction == prior + 1
                and (prior != 0 or indications == 0)
            )
        if (
            reason == "clock"
            and sent == prior
            and responses == prior
            and transaction == prior + 1
            and (prior != 0 or indications == 0)
        ):
            return True
        if (
            reason in receive_reasons - {"serving-state"}
            and sent == prior + 1
            and responses == prior
            and transaction == prior + 2
        ):
            return True
        return (
            name == "serving"
            and reason == "serving-state"
            and sent == prior + 1
            and responses in {prior, prior + 1}
            and transaction == prior + 2
        )
    if (
        state == "before-prefix"
        and failed_check == "transaction"
        and slot == -1
        and boundary == "prefix-rf-band-response"
    ):
        return (
            reason == "transaction"
            and status == 1
            and base_zero == (5, 5, 0, 0, 0, indications, 0, 6, 0, 0)
            and owner_closed == 1
        )

    entry_base = (5, 5, 0, 0, 0, legacy_one, 6)
    if failed_check == "entry-imsa-drain":
        return (
            state == "prefix"
            and slot == -1
            and boundary == "entry-imsa-drain"
            and reason == "imsa-drain"
            and status == 1
            and (sent, responses, reserved, completed, drains, legacy_one,
                 transaction) == entry_base
            and indications == credited_indications
            and owner_closed == 1
            and wds_drains == 0
            and imsa_drains == 0
        )
    if failed_check in {"entry-wds-drain", "entry-wds-continuity"}:
        semantic = failed_check == "entry-wds-continuity"
        return (
            state == "prefix"
            and slot == -1
            and boundary == "entry-wds-drain"
            and reason == ("wds-continuity" if semantic else "wds-drain")
            and status == (2 if semantic else 1)
            and (sent, responses, reserved, completed, drains, legacy_one,
                 transaction) == entry_base
            and indications == credited_indications
            and owner_closed == 1
            and wds_drains == 0
            and imsa_drains == 1
        )
    if failed_check == "origin-clock":
        return (
            state == "prefix"
            and slot == -1
            and boundary == "origin"
            and reason == "clock"
            and status == 1
            and (sent, responses, reserved, completed, drains, legacy_one,
                 transaction) == entry_base
            and indications == credited_indications
            and owner_closed == 1
            and wds_drains == 1
            and imsa_drains == 1
        )
    if status == 2:
        return False

    if state != "active" or owner_closed != 1 or wds_drains != 1 or imsa_drains != 1:
        return False
    if slot == 7:
        final_progress = (
            contract["total_sent"],
            contract["total_responses"],
            contract["total_reserved"],
            7,
        )
        if (
            (sent, responses, reserved, completed) != final_progress
            or transaction != 31
            or legacy_one != credited_legacy_one
            or credited_slots != 7
        ):
            return False
        if failed_check == "window-end-rx":
            return (
                boundary == "window-end"
                and reason in no_response_reasons
                and drains == 14
            )
        return False

    if slot != credited_slots or not 0 <= slot < 7:
        return False
    prior_tail_groups = max(0, slot - 1)
    base_sent = 5 + contract["tail_sent_per_group"] * prior_tail_groups
    base_responses = (
        5 + contract["tail_responses_per_group"] * prior_tail_groups
    )
    base_reserved = (
        0
        if slot == 0
        else 1 + contract["tail_reserved_per_group"] * prior_tail_groups
    )
    base = (
        base_sent,
        base_responses,
        base_reserved,
        slot,
        2 * slot,
        base_sent + base_reserved + 1,
    )
    if legacy_one and slot == 0:
        return False
    def legacy_reachable(response_count: int) -> bool:
        if credited_legacy_one:
            return legacy_one == 1
        if slot == 0 or response_count == base_responses:
            return legacy_one == 0
        return legacy_one in {0, 1}

    if failed_check in {"slot-start-clock", "slot-start-deadline"}:
        return (
            boundary == "slot-start"
            and reason == (
                "clock" if failed_check == "slot-start-clock" else "deadline"
            )
            and (sent, responses, reserved, completed, drains, transaction)
            == base
            and legacy_reachable(responses)
            and indications == credited_indications
        )
    if failed_check == "treatment-reserve":
        if boundary != "request-window" or reason != "transaction":
            return False
        if slot == 0:
            expected_reservation_progress = {base}
        elif strategy == RESERVE_NAS_TAIL_STRATEGY:
            expected_reservation_progress = {
                (
                    base_sent,
                    base_responses,
                    base_reserved + ordinal,
                    slot,
                    2 * slot,
                    base_sent + base_reserved + ordinal + 1,
                )
                for ordinal in range(4)
            }
        else:
            return False
        return (
            (sent, responses, reserved, completed, drains, transaction)
            in expected_reservation_progress
            and legacy_one == 0
            and indications == credited_indications
        )
    if (
        failed_check in {"request-send", "request-response"}
        or (failed_check == "transaction" and boundary != "slot-end")
    ):
        if slot == 0:
            if failed_check == "transaction":
                return (
                    boundary == "slot-start"
                    and reason == "transaction"
                    and (sent, responses, reserved, completed, drains,
                         transaction) == base
                    and legacy_one == 0
                    and indications == credited_indications
                )
            return False
        if strategy != POLL_NAS_TAIL_STRATEGY:
            return False
        for ordinal in range(4):
            before = (
                base_sent + ordinal,
                base_responses + ordinal,
                base_reserved,
                slot,
                2 * slot,
                base_sent + base_reserved + ordinal + 1,
            )
            after_send = (
                base_sent + ordinal + 1,
                base_responses + ordinal,
                base_reserved,
                slot,
                2 * slot,
                base_sent + base_reserved + ordinal + 2,
            )
            if (
                failed_check == "transaction"
                and reason == "transaction"
                and boundary == "request-window"
                and (sent, responses, reserved, completed, drains,
                     transaction) == before
                and legacy_reachable(responses)
                and (
                    ordinal != 0
                    or indications == credited_indications
                )
            ):
                return True
            if (
                failed_check == "request-send"
                and reason == "transport"
                and boundary == "request-window"
                and (sent, responses, reserved, completed, drains,
                     transaction) == before
                and legacy_reachable(responses)
                and (
                    ordinal != 0
                    or indications == credited_indications
                )
            ):
                return True
            if (
                failed_check == "request-response"
                and reason in (
                    receive_reasons
                    if ordinal == 0
                    else receive_reasons - {"serving-state"}
                )
                and boundary == "request-window"
                and (sent, responses, reserved, completed, drains,
                     transaction) == after_send
                and legacy_reachable(responses)
            ):
                return True
        return False
    full_sent = base_sent + (
        contract["action_sent"]
        if slot == 0
        else contract["tail_sent_per_group"]
    )
    full_responses = base_responses + (
        contract["action_responses"]
        if slot == 0
        else contract["tail_responses_per_group"]
    )
    full_reserved = base_reserved + (
        contract["action_reserved"]
        if slot == 0
        else contract["tail_reserved_per_group"]
    )
    full = (
        full_sent,
        full_responses,
        full_reserved,
        slot,
        full_sent + full_reserved + 1,
    )
    if not legacy_reachable(responses):
        return False
    if failed_check == "request-window-rx":
        return (
            boundary == "request-window"
            and reason in no_response_reasons
            and (sent, responses, reserved, completed, transaction) == full
            and drains == 2 * slot
        )
    if failed_check == "rx-cutoff-rx":
        return (
            boundary == "rx-cutoff"
            and reason in no_response_reasons
            and (sent, responses, reserved, completed, transaction) == full
            and drains == 2 * slot + 1
        )
    if failed_check == "slot-end-deadline":
        return (
            boundary == "slot-end"
            and reason == "deadline"
            and (sent, responses, reserved, completed, transaction) == full
            and drains == 2 * slot + 2
        )
    if failed_check == "transaction":
        return (
            boundary == "slot-end"
            and reason == "transaction"
            and (sent, responses, reserved, completed, transaction)
            == (full_sent, full_responses, full_reserved, slot + 1,
                full_sent + full_reserved + 1)
            and drains == 2 * slot + 2
        )
    return False


# @ref LLP 0157#v30-a0-plus46000-accepted-second-same-owner-ims-wds-start-discriminator
# — the shared NAS package remains tx8 through slot-5 RX cutoff and advances
# to tx9 only after the accepted/reserved second-Start action.
def _v30_action_invalid_wds_cursor_reachable(
    state: str,
    credited_slots: int,
    second_start_state: str,
    values: tuple[int | str, ...],
    observed_wds_transaction: int,
) -> bool:
    """Join a generic NAS failure to the tx8 -> tx9 treatment boundary."""
    slot = int(values[0])
    boundary = str(values[1])
    failed_check = str(values[3])
    slot5_post_action = (
        slot == 5
        and boundary == "slot-end"
        and failed_check in {"slot-end-deadline", "transaction"}
    )
    if second_start_state == "before":
        if observed_wds_transaction != 8:
            return False
        if state != "active":
            return credited_slots == 0
        if credited_slots < 5:
            return True
        return credited_slots == 5 and not slot5_post_action
    if second_start_state != "terminal" or observed_wds_transaction != 9:
        return False
    if state != "active" or credited_slots < 5:
        return False
    return credited_slots > 5 or slot5_post_action


# @ref LLP 0157#v30-a0-plus46000-accepted-second-same-owner-ims-wds-start-discriminator
# — preserve actual bounded progress on either negated exact-progress guard;
# the common reporter normalizes only owner_closed before emitting the record.
def _v30_defensive_nas_progress_guard_reachable(
    state: str,
    credited_slots: int,
    second_start_state: str,
    values: tuple[int | str, ...],
) -> bool:
    """Admit the two negated exact-progress guards after owner normalization."""
    (
        slot,
        boundary,
        reason,
        failed_check,
        status,
        _sent,
        _responses,
        _reserved,
        _completed,
        _drains,
        _indications,
        _legacy_one,
        _transaction,
        owner_closed,
        _wds_drains,
        _imsa_drains,
    ) = values
    if (
        state != "active"
        or reason != "transaction"
        or failed_check != "transaction"
        or status != 1
        or owner_closed != 1
    ):
        return False
    # report_nas_auto_register_invalid() closes the owner before printing.
    # Consequently even the nominal printed tuple is reachable when the sole
    # pre-report mismatch was owner_closed=1.  Other bounded mismatches remain
    # visible as their actual values and must not be replaced by nominal facts.
    # The regex has already enforced the closed schedule-derived domains
    # (NAS tx 1..31, WDS tx 8|9, IMSA tx 3); invariant-corruption values beyond
    # those domains remain code-only SHAPE failures rather than widening the
    # structured detail surface to arbitrary uint16 values.
    return (
        second_start_state == "before"
        and credited_slots == 5
        and slot == 5
        and boundary == "rx-cutoff"
    ) or (
        second_start_state == "terminal"
        and credited_slots == 7
        and slot == 7
        and boundary == "window-end"
    )


def _v19_readiness_invalid_reachable(
    values: tuple[int | str, ...],
    credited_slots: int,
    credited_registration_ready: int,
    credited_voice_ready: int,
) -> bool:
    (
        slot,
        boundary,
        reason,
        failed_check,
        completed,
        registration_requests,
        voice_requests,
        responses,
        registration_ready,
        voice_ready,
        transaction,
    ) = values
    progress = (
        completed,
        registration_requests,
        voice_requests,
        responses,
        registration_ready,
        voice_ready,
        transaction,
    )
    if (
        responses > registration_requests + voice_requests
        or registration_requests > 1
        or voice_requests > 1
        or credited_slots not in {0, 1, 2}
        or credited_registration_ready not in {0, 1}
        or credited_voice_ready not in {0, 1}
    ):
        return False
    entry = (0, 0, 0, 0, 0, 0, 3)
    if failed_check == "entry-transaction":
        # The defensive entry guard also covers unprojected pointer/fd/name
        # inputs.  Its sole printable, configured-v19 snapshot is therefore
        # admitted even though the upstream cursor itself is three.
        return (
            credited_slots == 0
            and slot == -1
            and boundary == "entry"
            and reason == "internal-contract"
            and progress == entry
        )
    if failed_check == "origin-clock":
        return (
            credited_slots == 0
            and slot == -1
            and boundary == "entry"
            and reason == "clock"
            and progress == entry
        )
    if failed_check == "internal-contract":
        return False

    if slot in {0, 1} and credited_slots == slot:
        expected_boundary = (
            "registration-request" if slot == 0 else "voice-request"
        )
        slot_end_boundary = (
            "registration-slot-end" if slot == 0 else "voice-slot-end"
        )
        base = (
            0,
            0,
            0,
            0,
            0,
            0,
            3,
        ) if slot == 0 else (
            1,
            1,
            0,
            1,
            credited_registration_ready,
            0,
            4,
        )
        if failed_check == "slot-start-deadline":
            return (
                boundary == expected_boundary
                and reason in {"clock", "deadline"}
                and progress == base
            )
        if failed_check == "request-send":
            return (
                boundary == expected_boundary
                and reason == "transport"
                and progress == base
            )

        after_send = list(base)
        after_send[1 if slot == 0 else 2] += 1
        after_send[6] += 1
        after_send_tuple = tuple(after_send)
        request_window_reasons = {
            "deadline",
            "transport",
            "peer-mismatch",
            "packet-oversize",
            "wire-invalid",
            "unexpected-response",
            "unexpected-packet-type",
            "unexpected-indication",
            "indication-cap",
        }
        if failed_check == "request-window-rx":
            return (
                boundary == expected_boundary
                and reason in request_window_reasons
                and progress == after_send_tuple
            )
        if failed_check == "request-response":
            return (
                boundary == expected_boundary
                and reason in {"response-status", "response-shape"}
                and progress == after_send_tuple
            )

        after_response = list(after_send)
        after_response[3] += 1
        if slot == 0:
            if voice_ready != 0:
                return False
            after_response[4] = registration_ready
        else:
            if registration_ready != credited_registration_ready:
                return False
            after_response[5] = voice_ready
        after_response_tuple = tuple(after_response)
        if failed_check == "slot-end-deadline":
            return (
                boundary == slot_end_boundary
                and reason == "deadline"
                and progress == after_response_tuple
            )
        if failed_check == "slot-end-rx":
            return (
                boundary == slot_end_boundary
                and reason in request_window_reasons - {"deadline"}
                and progress == after_response_tuple
            )
        return False

    if failed_check == "terminal-transaction":
        expected = (
            2,
            1,
            1,
            2,
            credited_registration_ready,
            credited_voice_ready,
            5,
        )
        return (
            credited_slots == 2
            and slot == 2
            and boundary == "terminal"
            and reason == "transaction"
            and registration_ready == credited_registration_ready
            and voice_ready == credited_voice_ready
            and progress != expected
        )
    return False


def _v19_failure_fields(
    names: tuple[str, ...], values: tuple[object, ...]
) -> tuple[tuple[str, object], ...]:
    if len(names) != len(values):
        raise ReduceError(ErrorCode.INTERNAL)
    return tuple(zip(names, values))


_V19_CELLULAR_DONE_GENERIC_KEYS = tuple(
    key
    for key in QMI_CELLULAR_DONE_FIXED_KEYS
    if key
    not in {
        "dms",
        "nas_serving_observation",
        "nas_legacy_registration_one",
        "wds",
    }
)
V19_CELLULAR_DONE_INVALID_FIELD_NAMES = (
    "strategy",
    "failed_gate",
    "action_state",
    "action_slots_completed",
    "continuity_state",
    "continuity_result",
    "readiness_slots_completed",
    "dms_success",
    "imsa_pre_window_status",
    "post_general_wds_success",
    "nas_action_status",
    "nas_continuity_status",
    "nas_readiness_status",
    "nas_serving_observation",
    "nas_legacy_registration_one",
    "expected_nas_legacy_registration_one",
    "cellular_fixed_failure",
)
V19_CELLULAR_DONE_INVALID_FAILED_GATES = frozenset(
    {
        "dms",
        "pre-window",
        "post-general-wds",
        "cellular-fixed",
    }
)
V19_CELLULAR_DONE_INVALID_ACTION_STATES = frozenset(
    {"before-prefix", "cutoff"}
)
V19_CELLULAR_DONE_INVALID_CONTINUITY_STATES = frozenset(
    {"before-entry", "terminal"}
)
V19_CELLULAR_DONE_INVALID_CONTINUITY_RESULTS = frozenset(
    {"absent", "survived", "target-disconnected", "non-target"}
)
V19_CELLULAR_DONE_INVALID_FIXED_FAILURES = ("none", "syshealth")
V22_CELLULAR_DONE_INVALID_MARKER_PREFIX = (
    b"nas_auto_register_cellular_done phase=invalid "
)
V22_CELLULAR_DONE_INVALID_MARKER_FAMILY = (
    "nas-auto-register-cellular-done-invalid-v1"
)
V22_CELLULAR_DONE_INVALID_FIELD_NAMES = (
    V19_CELLULAR_DONE_INVALID_FIELD_NAMES
)
V22_CELLULAR_DONE_INVALID_FAILED_GATES = (
    V19_CELLULAR_DONE_INVALID_FAILED_GATES
)
V22_CELLULAR_DONE_INVALID_FIELD_ORDER = (
    "cellular-done-invalid-17-field-order-v1"
)
V22_CELLULAR_DONE_INVALID_FIELD_COUNT = 17
V22_CELLULAR_DONE_INVALID_CARDINALITY = (
    "exactly-one-on-projected-failure-otherwise-zero"
)
V23_CELLULAR_DONE_INVALID_MARKER_PREFIX = (
    V22_CELLULAR_DONE_INVALID_MARKER_PREFIX
)
V23_CELLULAR_DONE_INVALID_MARKER_FAMILY = (
    V22_CELLULAR_DONE_INVALID_MARKER_FAMILY
)
V23_CELLULAR_DONE_INVALID_FIELD_NAMES = V22_CELLULAR_DONE_INVALID_FIELD_NAMES
V23_CELLULAR_DONE_INVALID_FAILED_GATES = (
    V22_CELLULAR_DONE_INVALID_FAILED_GATES
)
V23_CELLULAR_DONE_INVALID_FIELD_ORDER = V22_CELLULAR_DONE_INVALID_FIELD_ORDER
V23_CELLULAR_DONE_INVALID_FIELD_COUNT = V22_CELLULAR_DONE_INVALID_FIELD_COUNT
V23_CELLULAR_DONE_INVALID_CARDINALITY = (
    V22_CELLULAR_DONE_INVALID_CARDINALITY
)
# @ref LLP 0157#v25-closed-pre-entry-blocker-projection — the producer's
# source-local blocker is joined to the existing marker/done pair; the
# reducer never reconstructs the private PRE prefix.
V25_CELLULAR_DONE_INVALID_MARKER_PREFIX = (
    V23_CELLULAR_DONE_INVALID_MARKER_PREFIX
)
V25_CELLULAR_DONE_INVALID_MARKER_FAMILY = (
    V23_CELLULAR_DONE_INVALID_MARKER_FAMILY
)
V25_CELLULAR_DONE_INVALID_FIELD_NAMES = (
    *V23_CELLULAR_DONE_INVALID_FIELD_NAMES[:2],
    "pre_window_entry_blocker",
    *V23_CELLULAR_DONE_INVALID_FIELD_NAMES[2:],
)
V25_CELLULAR_DONE_INVALID_FAILED_GATES = (
    V23_CELLULAR_DONE_INVALID_FAILED_GATES
)
V25_CELLULAR_DONE_INVALID_PRE_WINDOW_ENTRY_BLOCKERS = (
    "not-reached",
    "ims-wds-prefix",
    "dfs-policy-prefix",
    "post-dfs-settings",
    "none",
)
V25_CELLULAR_DONE_INVALID_FIELD_ORDER = (
    "cellular-done-invalid-18-field-order-v2"
)
V25_CELLULAR_DONE_INVALID_FIELD_COUNT = 18
V25_CELLULAR_DONE_INVALID_CARDINALITY = (
    V23_CELLULAR_DONE_INVALID_CARDINALITY
)
V25_NAS_AUTO_REGISTER_CELLULAR_DONE_INVALID_RE = re.compile(
    V25_CELLULAR_DONE_INVALID_MARKER_PREFIX
    + rb"strategy=(poll-nas-tail-24|reserve-nas-tail-24) "
    rb"failed_gate=(dms|pre-window|post-general-wds|cellular-fixed) "
    rb"pre_window_entry_blocker=(not-reached|ims-wds-prefix|dfs-policy-prefix|post-dfs-settings|none) "
    rb"action_state=(before-prefix|cutoff) "
    rb"action_slots_completed=(0|7) "
    rb"continuity_state=(before-entry|terminal) "
    rb"continuity_result=(absent|survived|target-disconnected|non-target) "
    rb"readiness_slots_completed=(0|2) "
    rb"dms_success=([01]) imsa_pre_window_status=(0|3) "
    rb"post_general_wds_success=([01]) nas_action_status=(0|3) "
    rb"nas_continuity_status=(0|2|3|4) "
    rb"nas_readiness_status=(0|2) nas_serving_observation=([01]) "
    rb"nas_legacy_registration_one=([01]) "
    rb"expected_nas_legacy_registration_one=([01]) "
    rb"cellular_fixed_failure=(none|syshealth)"
)
V26_CELLULAR_DONE_INVALID_MARKER_PREFIX = (
    V25_CELLULAR_DONE_INVALID_MARKER_PREFIX
)
V26_CELLULAR_DONE_INVALID_MARKER_FAMILY = (
    V25_CELLULAR_DONE_INVALID_MARKER_FAMILY
)
V26_CELLULAR_DONE_INVALID_FIELD_NAMES = (
    *V25_CELLULAR_DONE_INVALID_FIELD_NAMES[
        : V25_CELLULAR_DONE_INVALID_FIELD_NAMES.index("nas_action_status") + 1
    ],
    "ims_link_liveness_status",
    *V25_CELLULAR_DONE_INVALID_FIELD_NAMES[
        V25_CELLULAR_DONE_INVALID_FIELD_NAMES.index("nas_action_status") + 1 :
    ],
)
V26_CELLULAR_DONE_INVALID_FAILED_GATES = frozenset(
    {*V25_CELLULAR_DONE_INVALID_FAILED_GATES, "ims-link-liveness"}
)
V26_CELLULAR_DONE_INVALID_PRE_WINDOW_ENTRY_BLOCKERS = (
    V25_CELLULAR_DONE_INVALID_PRE_WINDOW_ENTRY_BLOCKERS
)
V26_CELLULAR_DONE_INVALID_FIELD_ORDER = (
    "cellular-done-invalid-19-field-order-v3"
)
V26_CELLULAR_DONE_INVALID_FIELD_COUNT = 19
V26_CELLULAR_DONE_INVALID_CARDINALITY = (
    V25_CELLULAR_DONE_INVALID_CARDINALITY
)
V26_NAS_AUTO_REGISTER_CELLULAR_DONE_INVALID_RE = re.compile(
    V26_CELLULAR_DONE_INVALID_MARKER_PREFIX
    + rb"strategy=(reserve-nas-tail-24) "
    rb"failed_gate=(dms|pre-window|post-general-wds|ims-link-liveness|cellular-fixed) "
    rb"pre_window_entry_blocker=(not-reached|ims-wds-prefix|dfs-policy-prefix|post-dfs-settings|none) "
    rb"action_state=(before-prefix|liveness-prepare|liveness-slot4|cutoff) "
    rb"action_slots_completed=(0|4|7) "
    rb"continuity_state=(before-entry|terminal) "
    rb"continuity_result=(absent|survived|target-disconnected|non-target) "
    rb"readiness_slots_completed=(0|2) "
    rb"dms_success=([01]) imsa_pre_window_status=(0|3) "
    rb"post_general_wds_success=([01]) nas_action_status=([0-3]) "
    rb"ims_link_liveness_status=([0-3]) "
    rb"nas_continuity_status=(0|2|3|4) "
    rb"nas_readiness_status=(0|2) nas_serving_observation=([01]) "
    rb"nas_legacy_registration_one=([01]) "
    rb"expected_nas_legacy_registration_one=([01]) "
    rb"cellular_fixed_failure=(none|syshealth)"
)
# @ref LLP 0157#v29-a0-plus63000-nas-owner-lifetime-discriminator — one
# source-local owner status extends the marker/done join without admitting a
# descriptor, close result, queued packet, or raw timing value.
V29_CELLULAR_DONE_INVALID_MARKER_PREFIX = (
    V26_CELLULAR_DONE_INVALID_MARKER_PREFIX
)
V29_CELLULAR_DONE_INVALID_MARKER_FAMILY = (
    V26_CELLULAR_DONE_INVALID_MARKER_FAMILY
)
V29_CELLULAR_DONE_INVALID_FIELD_NAMES = (
    *V26_CELLULAR_DONE_INVALID_FIELD_NAMES[
        : V26_CELLULAR_DONE_INVALID_FIELD_NAMES.index(
            "ims_link_liveness_status"
        ) + 1
    ],
    "nas_owner_lifetime_status",
    *V26_CELLULAR_DONE_INVALID_FIELD_NAMES[
        V26_CELLULAR_DONE_INVALID_FIELD_NAMES.index(
            "ims_link_liveness_status"
        ) + 1 :
    ],
)
V29_CELLULAR_DONE_INVALID_FAILED_GATES = frozenset(
    {*V26_CELLULAR_DONE_INVALID_FAILED_GATES, "nas-owner-lifetime"}
)
V29_CELLULAR_DONE_INVALID_PRE_WINDOW_ENTRY_BLOCKERS = (
    V26_CELLULAR_DONE_INVALID_PRE_WINDOW_ENTRY_BLOCKERS
)
V29_CELLULAR_DONE_INVALID_FIELD_ORDER = (
    "cellular-done-invalid-20-field-order-v4"
)
V29_CELLULAR_DONE_INVALID_FIELD_COUNT = 20
V29_CELLULAR_DONE_INVALID_CARDINALITY = (
    V26_CELLULAR_DONE_INVALID_CARDINALITY
)
V29_NAS_AUTO_REGISTER_CELLULAR_DONE_INVALID_RE = re.compile(
    V29_CELLULAR_DONE_INVALID_MARKER_PREFIX
    + rb"strategy=(reserve-nas-tail-24) "
    rb"failed_gate=(dms|pre-window|post-general-wds|ims-link-liveness|nas-owner-lifetime|cellular-fixed) "
    rb"pre_window_entry_blocker=(not-reached|ims-wds-prefix|dfs-policy-prefix|post-dfs-settings|none) "
    rb"action_state=(before-prefix|liveness-prepare|liveness-slot4|owner-cutoff|owner-release|cutoff) "
    rb"action_slots_completed=(0|4|7) "
    rb"continuity_state=(before-entry|terminal) "
    rb"continuity_result=(absent|survived|target-disconnected|non-target|infrastructure-invalid) "
    rb"readiness_slots_completed=(0|2) "
    rb"dms_success=([01]) imsa_pre_window_status=(0|3) "
    rb"post_general_wds_success=([01]) nas_action_status=([0-3]) "
    rb"ims_link_liveness_status=([0-3]) "
    rb"nas_owner_lifetime_status=([0-3]) "
    rb"nas_continuity_status=([0-4]) "
    rb"nas_readiness_status=(0|2) nas_serving_observation=([01]) "
    rb"nas_legacy_registration_one=([01]) "
    rb"expected_nas_legacy_registration_one=([01]) "
    rb"cellular_fixed_failure=(none|syshealth)"
)
# @ref LLP 0157#v30-a0-plus46000-accepted-second-same-owner-ims-wds-start-discriminator
# — the producer joins one closed second-Start status into the existing
# first-gate marker without retaining a handle, response, or indication.
V30_CELLULAR_DONE_INVALID_MARKER_PREFIX = (
    V29_CELLULAR_DONE_INVALID_MARKER_PREFIX
)
V30_CELLULAR_DONE_INVALID_MARKER_FAMILY = (
    V29_CELLULAR_DONE_INVALID_MARKER_FAMILY
)
V30_CELLULAR_DONE_INVALID_FIELD_NAMES = (
    *V29_CELLULAR_DONE_INVALID_FIELD_NAMES[
        : V29_CELLULAR_DONE_INVALID_FIELD_NAMES.index(
            "nas_owner_lifetime_status"
        ) + 1
    ],
    "ims_wds_second_start_status",
    *V29_CELLULAR_DONE_INVALID_FIELD_NAMES[
        V29_CELLULAR_DONE_INVALID_FIELD_NAMES.index(
            "nas_owner_lifetime_status"
        ) + 1 :
    ],
)
V30_CELLULAR_DONE_INVALID_FAILED_GATES = frozenset(
    {*V29_CELLULAR_DONE_INVALID_FAILED_GATES, "ims-wds-second-start"}
)
V30_CELLULAR_DONE_INVALID_PRE_WINDOW_ENTRY_BLOCKERS = (
    V29_CELLULAR_DONE_INVALID_PRE_WINDOW_ENTRY_BLOCKERS
)
V30_CELLULAR_DONE_INVALID_FIELD_ORDER = (
    "cellular-done-invalid-21-field-order-v5"
)
V30_CELLULAR_DONE_INVALID_FIELD_COUNT = 21
V30_CELLULAR_DONE_INVALID_CARDINALITY = (
    V29_CELLULAR_DONE_INVALID_CARDINALITY
)
V30_NAS_AUTO_REGISTER_CELLULAR_DONE_INVALID_RE = re.compile(
    V30_CELLULAR_DONE_INVALID_MARKER_PREFIX
    + rb"strategy=(reserve-nas-tail-24) "
    rb"failed_gate=(dms|pre-window|post-general-wds|ims-link-liveness|nas-owner-lifetime|ims-wds-second-start|cellular-fixed) "
    rb"pre_window_entry_blocker=(not-reached|ims-wds-prefix|dfs-policy-prefix|post-dfs-settings|none) "
    rb"action_state=(before-prefix|liveness-prepare|liveness-slot4|ims-wds-second-start|owner-cutoff|owner-release|cutoff) "
    rb"action_slots_completed=(0|4|5|7) "
    rb"continuity_state=(before-entry|terminal) "
    rb"continuity_result=(absent|survived|target-disconnected|non-target|infrastructure-invalid) "
    rb"readiness_slots_completed=(0|2) "
    rb"dms_success=([01]) imsa_pre_window_status=(0|3) "
    rb"post_general_wds_success=([01]) nas_action_status=([0-3]) "
    rb"ims_link_liveness_status=([0-3]) "
    rb"nas_owner_lifetime_status=([0-3]) "
    rb"ims_wds_second_start_status=([0-3]) "
    rb"nas_continuity_status=([0-4]) "
    rb"nas_readiness_status=(0|2) nas_serving_observation=([01]) "
    rb"nas_legacy_registration_one=([01]) "
    rb"expected_nas_legacy_registration_one=([01]) "
    rb"cellular_fixed_failure=(none|syshealth)"
)
_V19_CALL_SIGNED_STATUS_KEYS = frozenset(
    {
        "imss_primary",
        "imss_secondary",
        "imsa_init",
        "dfs_watch",
        "dsd_ims",
        "dfs_policy",
    }
)
_V19_CALL_BOOLEAN_STATUS_KEYS = frozenset(
    {
        "imss_rebind",
        "dsd_secondary_rebind",
        "admin_wds",
        "dsd_primary_rebind",
        "ims_control",
        "ims_qos",
        "ims_wds",
        "ims_link_observer",
        "wds_policy",
    }
)


def _v19_done_numeric_domains_reachable(
    cellular: dict[str, int], call: dict[str, int]
) -> None:
    if (
        any(
            cellular[key] not in {-1, 0, 1}
            for key in (*_V19_CELLULAR_DONE_GENERIC_KEYS, "dms", "wds")
            if key != "syshealth"
        )
        or cellular["syshealth"] not in {0, 1}
        or cellular["ui_config"] != 0
        or cellular["ui_proof"] != 0
    ):
        raise ReduceError(ErrorCode.CELLULAR_DONE_SHAPE)
    if any(
        call[key] not in {-1, 0, 1}
        for key in _V19_CALL_SIGNED_STATUS_KEYS
    ) or any(
        call[key] not in {0, 1}
        for key in _V19_CALL_BOOLEAN_STATUS_KEYS
    ):
        raise ReduceError(ErrorCode.CALL_DONE_SHAPE)


def _parse_v25_cellular_done_invalid_marker(
    body: bytes,
) -> tuple[tuple[str, object], ...]:
    match = V25_NAS_AUTO_REGISTER_CELLULAR_DONE_INVALID_RE.fullmatch(body)
    if match is None:
        raise ReduceError(ErrorCode.NAS_AUTO_REGISTER_SHAPE)
    values: tuple[object, ...] = (
        match.group(1).decode("ascii"),
        match.group(2).decode("ascii"),
        match.group(3).decode("ascii"),
        match.group(4).decode("ascii"),
        int(match.group(5)),
        match.group(6).decode("ascii"),
        match.group(7).decode("ascii"),
        int(match.group(8)),
        *(int(match.group(index)) for index in range(9, 18)),
        match.group(18).decode("ascii"),
    )
    return _v19_failure_fields(V25_CELLULAR_DONE_INVALID_FIELD_NAMES, values)


def _parse_v26_cellular_done_invalid_marker(
    body: bytes,
) -> tuple[tuple[str, object], ...]:
    match = V26_NAS_AUTO_REGISTER_CELLULAR_DONE_INVALID_RE.fullmatch(body)
    if match is None:
        raise ReduceError(ErrorCode.NAS_AUTO_REGISTER_SHAPE)
    values: tuple[object, ...] = (
        match.group(1).decode("ascii"),
        match.group(2).decode("ascii"),
        match.group(3).decode("ascii"),
        match.group(4).decode("ascii"),
        int(match.group(5)),
        match.group(6).decode("ascii"),
        match.group(7).decode("ascii"),
        int(match.group(8)),
        *(int(match.group(index)) for index in range(9, 19)),
        match.group(19).decode("ascii"),
    )
    return _v19_failure_fields(V26_CELLULAR_DONE_INVALID_FIELD_NAMES, values)


def _parse_v29_cellular_done_invalid_marker(
    body: bytes,
) -> tuple[tuple[str, object], ...]:
    match = V29_NAS_AUTO_REGISTER_CELLULAR_DONE_INVALID_RE.fullmatch(body)
    if match is None:
        raise ReduceError(ErrorCode.NAS_AUTO_REGISTER_SHAPE)
    values: tuple[object, ...] = (
        match.group(1).decode("ascii"),
        match.group(2).decode("ascii"),
        match.group(3).decode("ascii"),
        match.group(4).decode("ascii"),
        int(match.group(5)),
        match.group(6).decode("ascii"),
        match.group(7).decode("ascii"),
        int(match.group(8)),
        *(int(match.group(index)) for index in range(9, 20)),
        match.group(20).decode("ascii"),
    )
    return _v19_failure_fields(V29_CELLULAR_DONE_INVALID_FIELD_NAMES, values)


def _parse_v30_cellular_done_invalid_marker(
    body: bytes,
) -> tuple[tuple[str, object], ...]:
    match = V30_NAS_AUTO_REGISTER_CELLULAR_DONE_INVALID_RE.fullmatch(body)
    if match is None:
        raise ReduceError(ErrorCode.NAS_AUTO_REGISTER_SHAPE)
    values: tuple[object, ...] = (
        match.group(1).decode("ascii"),
        match.group(2).decode("ascii"),
        match.group(3).decode("ascii"),
        match.group(4).decode("ascii"),
        int(match.group(5)),
        match.group(6).decode("ascii"),
        match.group(7).decode("ascii"),
        int(match.group(8)),
        *(int(match.group(index)) for index in range(9, 21)),
        match.group(21).decode("ascii"),
    )
    return _v19_failure_fields(V30_CELLULAR_DONE_INVALID_FIELD_NAMES, values)


def _v25_cellular_done_marker_matches_fsm(
    fields: tuple[tuple[str, object], ...],
    nas_strategy: str,
    action_state: str,
    action_slots: int,
    continuity_state: str,
    continuity: dict[str, int | str] | None,
    readiness_slots: int,
    readiness_terminal: bool,
    legacy_one: int,
) -> bool:
    marker = dict(fields)
    if marker["strategy"] != nas_strategy:
        return False
    gate = marker["failed_gate"]
    if gate in {"dms", "pre-window", "post-general-wds"}:
        triplet = {
            "dms": (0, 3, 0),
            "pre-window": (1, 3, 0),
            "post-general-wds": (1, 0, 0),
        }[str(gate)]
        blocker = marker["pre_window_entry_blocker"]
        blocker_matches = (
            blocker
            in {"ims-wds-prefix", "dfs-policy-prefix", "post-dfs-settings"}
            if gate == "pre-window"
            else blocker
            == {"dms": "not-reached", "post-general-wds": "none"}[gate]
        )
        return (
            action_state == "before-prefix"
            and action_slots == 0
            and continuity_state == "before-entry"
            and continuity is None
            and readiness_slots == 0
            and not readiness_terminal
            and legacy_one == 0
            and tuple(marker[name] for name in (
                "action_state",
                "action_slots_completed",
                "continuity_state",
                "continuity_result",
                "readiness_slots_completed",
            )) == ("before-prefix", 0, "before-entry", "absent", 0)
            and tuple(marker[name] for name in (
                "dms_success",
                "imsa_pre_window_status",
                "post_general_wds_success",
            )) == triplet
            and blocker_matches
            and tuple(marker[name] for name in (
                "nas_action_status",
                "nas_continuity_status",
                "nas_readiness_status",
                "nas_serving_observation",
                "nas_legacy_registration_one",
                "expected_nas_legacy_registration_one",
                "cellular_fixed_failure",
            )) == (3, 4, 2, 1, 0, 0, "none")
        )
    if gate != "cellular-fixed" or continuity is None:
        return False
    result = str(continuity["result"])
    expected_continuity, expected_readiness = {
        "survived": (0, 0),
        "target-disconnected": (2, 2),
        "non-target": (3, 2),
    }[result]
    expected_readiness_slots = 2 if result == "survived" else 0
    return (
        action_state == "cutoff"
        and action_slots == 7
        and continuity_state == "terminal"
        and readiness_slots == expected_readiness_slots
        and readiness_terminal == (result == "survived")
        and tuple(marker[name] for name in (
            "action_state",
            "action_slots_completed",
            "continuity_state",
            "continuity_result",
            "readiness_slots_completed",
            "pre_window_entry_blocker",
            "dms_success",
            "imsa_pre_window_status",
            "post_general_wds_success",
            "nas_action_status",
            "nas_continuity_status",
            "nas_readiness_status",
            "nas_serving_observation",
            "nas_legacy_registration_one",
            "expected_nas_legacy_registration_one",
            "cellular_fixed_failure",
        )) == (
            "cutoff", 7, "terminal", result, expected_readiness_slots,
            "none",
            1, 0, 1, 0, expected_continuity, expected_readiness, 0,
            legacy_one, legacy_one, "syshealth",
        )
    )


def _v25_cellular_done_invalid_fields(
    marker_fields: tuple[tuple[str, object], ...] | None,
    nas_strategy: str,
    action_state: str,
    action_slots: int,
    continuity_state: str,
    continuity: dict[str, int | str] | None,
    readiness_slots: int,
    readiness_terminal: bool,
    legacy_one: int,
    cellular: dict[str, int],
    call: dict[str, int],
    nas_auto_register_order_projection: str | None = None,
) -> tuple[tuple[str, object], ...] | None:
    """Join one authoritative producer marker to its exact done pair."""
    _v19_done_numeric_domains_reachable(cellular, call)
    if any(
        cellular[key] != call[key]
        for key in (
            "nas_action_status",
            "nas_continuity_status",
            "nas_readiness_status",
        )
    ) or any(
        call[key] != expected
        for key, expected in {
            "dfs_socket_prepare": 1,
            "dfs_sockets": 1,
            "prerequisites_ok": 0,
            "dial_authorization": 1,
            "outgoing_call": 1,
            "incoming_call": 1,
        }.items()
    ):
        raise ReduceError(ErrorCode.CALL_DONE_SHAPE)

    failed_gate: str
    fixed_failure = "none"
    generic_failures = tuple(
        key
        for key in _V19_CELLULAR_DONE_GENERIC_KEYS
        if cellular[key] != 0
    )
    if action_state == "before-prefix":
        pre_status = call["imsa_pre_window_status"]
        if (
            action_slots != 0
            or continuity_state != "before-entry"
            or continuity is not None
            or readiness_slots != 0
            or readiness_terminal
            or legacy_one != 0
            or cellular["nas_action_status"] != 3
            or cellular["nas_continuity_status"] != 4
            or cellular["nas_readiness_status"] != 2
            or cellular["nas_serving_observation"] != 1
            or cellular["nas_legacy_registration_one"] != 0
            or call["imsa_status"] != 2
            or cellular["wds"] == 0
        ):
            raise _nas_auto_register_order_error(
                nas_auto_register_order_projection,
                "cellular-before-prefix-state",
            )
        if cellular["dms"] != 0:
            if pre_status != 3 or cellular["wds"] != 1:
                raise _nas_auto_register_order_error(
                    nas_auto_register_order_projection,
                    "cellular-dms-relation",
                )
            failed_gate = "dms"
        elif pre_status == 3:
            if cellular["wds"] != 1:
                raise _nas_auto_register_order_error(
                    nas_auto_register_order_projection,
                    "cellular-pre-window-relation",
                )
            failed_gate = "pre-window"
        elif pre_status == 0:
            failed_gate = "post-general-wds"
        else:
            raise ReduceError(ErrorCode.CALL_DONE_SHAPE)
        result = "absent"
    elif action_state == "cutoff":
        if (
            action_slots != 7
            or continuity_state != "terminal"
            or continuity is None
            or call["imsa_pre_window_status"] != 0
            or cellular["dms"] != 0
            or cellular["wds"] != 0
            or any(call[key] != 0 for key in IMS_UPSTREAM_KEYS)
        ):
            raise _nas_auto_register_order_error(
                nas_auto_register_order_projection,
                "cellular-cutoff-state",
            )
        result = str(continuity["result"])
        expected_continuity, expected_readiness, expected_imsa = {
            "survived": (0, 0, 4),
            "target-disconnected": (2, 2, 5),
            "non-target": (3, 2, 6),
        }[result]
        if (
            cellular["nas_action_status"] != 0
            or cellular["nas_continuity_status"] != expected_continuity
            or cellular["nas_readiness_status"] != expected_readiness
            or cellular["nas_serving_observation"] != 0
            or cellular["nas_legacy_registration_one"] != legacy_one
            or call["imsa_status"] != expected_imsa
            or (
                result == "survived"
                and (readiness_slots != 2 or not readiness_terminal)
            )
            or (
                result != "survived"
                and (readiness_slots != 0 or readiness_terminal)
            )
        ):
            raise _nas_auto_register_order_error(
                nas_auto_register_order_projection,
                "cellular-terminal-status-relation",
            )
        if not generic_failures:
            if marker_fields is not None:
                raise _nas_auto_register_order_error(
                    nas_auto_register_order_projection,
                    "cellular-success-marker-forbidden",
                )
            return None
        if generic_failures != ("syshealth",):
            raise _nas_auto_register_order_error(
                nas_auto_register_order_projection,
                "cellular-generic-failure-domain",
            )
        failed_gate = "cellular-fixed"
        fixed_failure = "syshealth"
    else:
        raise _nas_auto_register_order_error(
            nas_auto_register_order_projection,
            "cellular-action-state",
        )

    if marker_fields is None:
        raise _nas_auto_register_order_error(
            nas_auto_register_order_projection,
            "cellular-invalid-marker-required",
        )
    marker = dict(marker_fields)
    blocker = marker.get("pre_window_entry_blocker")
    if failed_gate == "pre-window":
        if blocker not in {
            "ims-wds-prefix",
            "dfs-policy-prefix",
            "post-dfs-settings",
        }:
            raise _nas_auto_register_order_error(
                nas_auto_register_order_projection,
                "cellular-pre-window-blocker-domain",
            )
    elif blocker != {
        "dms": "not-reached",
        "post-general-wds": "none",
        "cellular-fixed": "none",
    }[failed_gate]:
        raise _nas_auto_register_order_error(
            nas_auto_register_order_projection,
            "cellular-blocker-relation",
        )

    # @ref LLP 0157#v25-closed-pre-entry-blocker-projection — preserve the
    # producer's closed source-local class; never infer it from raw prefix.
    expected_fields = _v19_failure_fields(
        V25_CELLULAR_DONE_INVALID_FIELD_NAMES,
        (
            nas_strategy, failed_gate, blocker, action_state, action_slots,
            continuity_state, result, readiness_slots,
            int(cellular["dms"] == 0), call["imsa_pre_window_status"],
            int(cellular["wds"] == 0), cellular["nas_action_status"],
            cellular["nas_continuity_status"],
            cellular["nas_readiness_status"],
            cellular["nas_serving_observation"],
            cellular["nas_legacy_registration_one"], legacy_one,
            fixed_failure,
        ),
    )
    if marker_fields != expected_fields:
        raise _nas_auto_register_order_error(
            nas_auto_register_order_projection,
            "cellular-marker-relation",
        )
    return marker_fields


def _v26_cellular_done_marker_matches_fsm(
    fields: tuple[tuple[str, object], ...],
    nas_strategy: str,
    action_state: str,
    action_slots: int,
    continuity_state: str,
    continuity: dict[str, int | str] | None,
    readiness_slots: int,
    readiness_terminal: bool,
    legacy_one: int,
    ims_link_liveness_state: str,
    ims_link_liveness_invalid_fields: (
        tuple[tuple[str, object], ...] | None
    ),
) -> bool:
    marker = dict(fields)
    gate = marker["failed_gate"]
    if gate != "ims-link-liveness":
        expected_status = 0 if gate == "cellular-fixed" else 3
        legacy_fields = tuple(
            (name, value)
            for name, value in fields
            if name != "ims_link_liveness_status"
        )
        return (
            marker["ims_link_liveness_status"] == expected_status
            and ims_link_liveness_state
            == ("terminal" if expected_status == 0 else "before")
            and _v25_cellular_done_marker_matches_fsm(
                legacy_fields,
                nas_strategy,
                action_state,
                action_slots,
                continuity_state,
                continuity,
                readiness_slots,
                readiness_terminal,
                legacy_one,
            )
        )
    if ims_link_liveness_invalid_fields is None:
        return False
    invalid = dict(ims_link_liveness_invalid_fields)
    boundary = invalid["boundary"]
    expected_action_state, expected_action_slots, expected_parser_state = {
        "prepare": ("liveness-prepare", 0, "active"),
        "slot-idle": ("liveness-slot4", 4, "active"),
    }[str(boundary)]
    status = int(invalid["liveness_status"])
    return (
        nas_strategy == RESERVE_NAS_TAIL_STRATEGY
        and marker["strategy"] == nas_strategy
        and ims_link_liveness_state == "invalid"
        and action_state == expected_parser_state
        and action_slots == expected_action_slots
        and continuity_state == "before-entry"
        and continuity is None
        and readiness_slots == 0
        and not readiness_terminal
        and legacy_one == 0
        and tuple(
            marker[name]
            for name in V26_CELLULAR_DONE_INVALID_FIELD_NAMES[1:]
        )
        == (
            "ims-link-liveness",
            "none",
            expected_action_state,
            expected_action_slots,
            "before-entry",
            "absent",
            0,
            1,
            0,
            1,
            status,
            status,
            4,
            2,
            0,
            0,
            0,
            "none",
        )
    )


def _v29_cellular_done_marker_matches_fsm(
    fields: tuple[tuple[str, object], ...],
    nas_strategy: str,
    action_state: str,
    action_slots: int,
    continuity_state: str,
    continuity: dict[str, int | str] | None,
    readiness_slots: int,
    readiness_terminal: bool,
    legacy_one: int,
    ims_link_liveness_state: str,
    ims_link_liveness_invalid_fields: (
        tuple[tuple[str, object], ...] | None
    ),
    nas_owner_lifetime_state: str,
    nas_owner_lifetime_invalid_fields: (
        tuple[tuple[str, object], ...] | None
    ),
) -> bool:
    marker = dict(fields)
    gate = marker["failed_gate"]
    if gate != "nas-owner-lifetime":
        legacy_fields = tuple(
            (
                name,
                "cutoff"
                if gate == "cellular-fixed"
                and name == "action_state"
                and value == "owner-release"
                else value,
            )
            for name, value in fields
            if name != "nas_owner_lifetime_status"
        )
        expected_owner_status = (
            0 if nas_owner_lifetime_state == "released" else 3
        )
        return (
            marker["nas_owner_lifetime_status"] == expected_owner_status
            and nas_owner_lifetime_state
            == ("released" if expected_owner_status == 0 else "before")
            and _v26_cellular_done_marker_matches_fsm(
                legacy_fields,
                nas_strategy,
                action_state,
                action_slots,
                continuity_state,
                continuity,
                readiness_slots,
                readiness_terminal,
                legacy_one,
                ims_link_liveness_state,
                ims_link_liveness_invalid_fields,
            )
        )

    if nas_owner_lifetime_invalid_fields is None:
        return False
    invalid = dict(nas_owner_lifetime_invalid_fields)
    boundary = str(invalid["boundary"])
    status = int(invalid["owner_lifetime_status"])
    if boundary == "cutoff-action":
        expected = (
            "nas-owner-lifetime",
            "none",
            "owner-cutoff",
            7,
            "before-entry",
            "absent",
            0,
            1,
            0,
            1,
            status,
            0,
            status,
            4,
            2,
            0,
            0,
            0,
            "none",
        )
        state_reachable = (
            action_state == "active"
            and action_slots == 7
            and continuity_state == "before-entry"
            and continuity is None
        )
    else:
        if continuity is None:
            return False
        result = str(continuity["result"])
        continuity_status = {
            "survived": 0,
            "infrastructure-invalid": 1,
            "target-disconnected": 2,
            "non-target": 3,
        }.get(result)
        if continuity_status is None:
            return False
        expected = (
            "nas-owner-lifetime",
            "none",
            "owner-release",
            7,
            "terminal",
            result,
            0,
            1,
            0,
            1,
            0,
            0,
            1,
            continuity_status,
            2,
            0,
            0,
            0,
            "none",
        )
        state_reachable = (
            action_state == "cutoff"
            and action_slots == 7
            and continuity_state == "terminal"
            and status == 1
        )
    return (
        nas_strategy == RESERVE_NAS_TAIL_STRATEGY
        and marker["strategy"] == nas_strategy
        and nas_owner_lifetime_state == "invalid"
        and ims_link_liveness_state == "terminal"
        and readiness_slots == 0
        and not readiness_terminal
        and legacy_one == 0
        and state_reachable
        and tuple(
            marker[name]
            for name in V29_CELLULAR_DONE_INVALID_FIELD_NAMES[1:]
        )
        == expected
    )


def _v30_cellular_done_marker_matches_fsm(
    fields: tuple[tuple[str, object], ...],
    nas_strategy: str,
    action_state: str,
    action_slots: int,
    continuity_state: str,
    continuity: dict[str, int | str] | None,
    readiness_slots: int,
    readiness_terminal: bool,
    legacy_one: int,
    ims_link_liveness_state: str,
    ims_link_liveness_invalid_fields: (
        tuple[tuple[str, object], ...] | None
    ),
    nas_owner_lifetime_state: str,
    nas_owner_lifetime_invalid_fields: (
        tuple[tuple[str, object], ...] | None
    ),
    ims_wds_second_start_state: str,
    ims_wds_second_start_invalid_fields: (
        tuple[tuple[str, object], ...] | None
    ),
) -> bool:
    marker = dict(fields)
    gate = str(marker["failed_gate"])
    if gate != "ims-wds-second-start":
        legacy_fields = tuple(
            (name, value)
            for name, value in fields
            if name != "ims_wds_second_start_status"
        )
        expected_status = 0 if ims_wds_second_start_state == "terminal" else 3
        return (
            marker["ims_wds_second_start_status"] == expected_status
            and ims_wds_second_start_state
            == ("terminal" if expected_status == 0 else "before")
            and _v29_cellular_done_marker_matches_fsm(
                legacy_fields,
                nas_strategy,
                action_state,
                action_slots,
                continuity_state,
                continuity,
                readiness_slots,
                readiness_terminal,
                legacy_one,
                ims_link_liveness_state,
                ims_link_liveness_invalid_fields,
                nas_owner_lifetime_state,
                nas_owner_lifetime_invalid_fields,
            )
        )

    if ims_wds_second_start_invalid_fields is None:
        return False
    invalid = dict(ims_wds_second_start_invalid_fields)
    status = int(invalid["second_start_status"])
    return (
        nas_strategy == RESERVE_NAS_TAIL_STRATEGY
        and marker["strategy"] == nas_strategy
        and ims_wds_second_start_state == "invalid"
        and action_state == "active"
        and action_slots == 5
        and continuity_state == "before-entry"
        and continuity is None
        and readiness_slots == 0
        and not readiness_terminal
        and legacy_one == 0
        and ims_link_liveness_state == "terminal"
        and nas_owner_lifetime_state == "before"
        and tuple(
            marker[name]
            for name in V30_CELLULAR_DONE_INVALID_FIELD_NAMES[1:]
        )
        == (
            "ims-wds-second-start",
            "none",
            "ims-wds-second-start",
            5,
            "before-entry",
            "absent",
            0,
            1,
            0,
            1,
            status,
            0,
            3,
            status,
            4,
            2,
            0,
            0,
            0,
            "none",
        )
    )


def _v26_cellular_done_invalid_fields(
    marker_fields: tuple[tuple[str, object], ...] | None,
    nas_strategy: str,
    action_state: str,
    action_slots: int,
    continuity_state: str,
    continuity: dict[str, int | str] | None,
    readiness_slots: int,
    readiness_terminal: bool,
    legacy_one: int,
    ims_link_liveness_state: str,
    ims_link_liveness_invalid_fields: (
        tuple[tuple[str, object], ...] | None
    ),
    cellular: dict[str, int],
    call: dict[str, int],
    nas_auto_register_order_projection: str | None = None,
) -> tuple[tuple[str, object], ...] | None:
    liveness_status = cellular["ims_link_liveness_status"]
    legacy_cellular = {
        name: value
        for name, value in cellular.items()
        if name != "ims_link_liveness_status"
    }
    if ims_link_liveness_state != "invalid":
        legacy_marker = (
            tuple(
                (name, value)
                for name, value in marker_fields
                if name != "ims_link_liveness_status"
            )
            if marker_fields is not None
            else None
        )
        result = _v25_cellular_done_invalid_fields(
            legacy_marker,
            nas_strategy,
            action_state,
            action_slots,
            continuity_state,
            continuity,
            readiness_slots,
            readiness_terminal,
            legacy_one,
            legacy_cellular,
            call,
            nas_auto_register_order_projection,
        )
        expected_status = 0 if action_state == "cutoff" else 3
        if liveness_status != expected_status:
            raise _nas_auto_register_order_error(
                nas_auto_register_order_projection,
                "cellular-liveness-pre-status",
            )
        return marker_fields if result is not None else None

    if (
        marker_fields is None
        or ims_link_liveness_invalid_fields is None
        or not _v26_cellular_done_marker_matches_fsm(
            marker_fields,
            nas_strategy,
            action_state,
            action_slots,
            continuity_state,
            continuity,
            readiness_slots,
            readiness_terminal,
            legacy_one,
            ims_link_liveness_state,
            ims_link_liveness_invalid_fields,
        )
    ):
        raise _nas_auto_register_order_error(
            nas_auto_register_order_projection,
            "cellular-liveness-marker-fsm",
        )
    _v19_done_numeric_domains_reachable(legacy_cellular, call)
    if any(
        cellular[key] != call[key]
        for key in (
            "nas_action_status",
            "nas_continuity_status",
            "nas_readiness_status",
        )
    ) or any(
        call[key] != expected
        for key, expected in {
            "dfs_socket_prepare": 1,
            "dfs_sockets": 1,
            "prerequisites_ok": 0,
            "imsa_status": 2,
            "dial_authorization": 1,
            "outgoing_call": 1,
            "incoming_call": 1,
        }.items()
    ):
        raise ReduceError(ErrorCode.CALL_DONE_SHAPE)
    generic_failures = tuple(
        key
        for key in _V19_CELLULAR_DONE_GENERIC_KEYS
        if legacy_cellular[key] != 0
    )
    if (
        any(call[key] != 0 for key in IMS_UPSTREAM_KEYS)
        or generic_failures not in {(), ("syshealth",)}
        or legacy_cellular["dms"] != 0
        or legacy_cellular["wds"] != 0
        or legacy_cellular["nas_serving_observation"] != 0
        or legacy_cellular["nas_legacy_registration_one"] != 0
        or liveness_status
        != dict(ims_link_liveness_invalid_fields)["liveness_status"]
    ):
        raise _nas_auto_register_order_error(
            nas_auto_register_order_projection,
            "cellular-liveness-status-relation",
        )
    return marker_fields


def _v29_cellular_done_invalid_fields(
    marker_fields: tuple[tuple[str, object], ...] | None,
    nas_strategy: str,
    action_state: str,
    action_slots: int,
    continuity_state: str,
    continuity: dict[str, int | str] | None,
    readiness_slots: int,
    readiness_terminal: bool,
    legacy_one: int,
    ims_link_liveness_state: str,
    ims_link_liveness_invalid_fields: (
        tuple[tuple[str, object], ...] | None
    ),
    nas_owner_lifetime_state: str,
    nas_owner_lifetime_invalid_fields: (
        tuple[tuple[str, object], ...] | None
    ),
    cellular: dict[str, int],
    call: dict[str, int],
    nas_auto_register_order_projection: str | None = None,
) -> tuple[tuple[str, object], ...] | None:
    owner_status = cellular["nas_owner_lifetime_status"]
    legacy_cellular = {
        name: value
        for name, value in cellular.items()
        if name != "nas_owner_lifetime_status"
    }
    owner_invalid = (
        nas_owner_lifetime_state == "invalid"
        or (
            marker_fields is not None
            and dict(marker_fields)["failed_gate"] == "nas-owner-lifetime"
        )
    )
    if not owner_invalid:
        legacy_marker = (
            tuple(
                (
                    name,
                    "cutoff"
                    if dict(marker_fields)["failed_gate"] == "cellular-fixed"
                    and name == "action_state"
                    and value == "owner-release"
                    else value,
                )
                for name, value in marker_fields
                if name != "nas_owner_lifetime_status"
            )
            if marker_fields is not None
            else None
        )
        result = _v26_cellular_done_invalid_fields(
            legacy_marker,
            nas_strategy,
            action_state,
            action_slots,
            continuity_state,
            continuity,
            readiness_slots,
            readiness_terminal,
            legacy_one,
            ims_link_liveness_state,
            ims_link_liveness_invalid_fields,
            legacy_cellular,
            call,
            nas_auto_register_order_projection,
        )
        expected_owner_status = (
            0 if nas_owner_lifetime_state == "released" else 3
        )
        if owner_status != expected_owner_status:
            raise ReduceError(ErrorCode.NAS_OWNER_LIFETIME_ORDER)
        return marker_fields if result is not None else None

    if (
        marker_fields is None
        or nas_owner_lifetime_invalid_fields is None
        or not _v29_cellular_done_marker_matches_fsm(
            marker_fields,
            nas_strategy,
            action_state,
            action_slots,
            continuity_state,
            continuity,
            readiness_slots,
            readiness_terminal,
            legacy_one,
            ims_link_liveness_state,
            ims_link_liveness_invalid_fields,
            nas_owner_lifetime_state,
            nas_owner_lifetime_invalid_fields,
        )
    ):
        raise ReduceError(ErrorCode.NAS_OWNER_LIFETIME_ORDER)
    _v19_done_numeric_domains_reachable(legacy_cellular, call)
    invalid = dict(nas_owner_lifetime_invalid_fields)
    boundary = str(invalid["boundary"])
    invalid_status = int(invalid["owner_lifetime_status"])
    if boundary == "cutoff-action":
        expected_nas_action = invalid_status
        expected_continuity = 4
        expected_imsa = 2
        expected_prerequisites = 0
    else:
        if continuity is None:
            raise ReduceError(ErrorCode.NAS_OWNER_LIFETIME_ORDER)
        expected_nas_action = 0
        expected_continuity = {
            "survived": 0,
            "infrastructure-invalid": 1,
            "target-disconnected": 2,
            "non-target": 3,
        }[str(continuity["result"])]
        expected_imsa = {
            "survived": 4,
            "infrastructure-invalid": 2,
            "target-disconnected": 5,
            "non-target": 6,
        }[str(continuity["result"])]
        # qmi_call_done retains exactly the same targetless diagnostic
        # no-dial projection (0) as the earlier producer-local gate.
        expected_prerequisites = 0
    generic_failures = tuple(
        key
        for key in _V19_CELLULAR_DONE_GENERIC_KEYS
        if legacy_cellular[key] != 0
    )
    if (
        any(
            cellular[key] != call[key]
            for key in (
                "nas_action_status",
                "nas_continuity_status",
                "nas_readiness_status",
            )
        )
        or any(call[key] != 0 for key in IMS_UPSTREAM_KEYS)
        or generic_failures not in {(), ("syshealth",)}
        or legacy_cellular["dms"] != 0
        or legacy_cellular["wds"] != 0
        or legacy_cellular["nas_serving_observation"] != 0
        or legacy_cellular["nas_legacy_registration_one"] != 0
        or legacy_cellular["ims_link_liveness_status"] != 0
        or owner_status != invalid_status
        or cellular["nas_action_status"] != expected_nas_action
        or cellular["nas_continuity_status"] != expected_continuity
        or cellular["nas_readiness_status"] != 2
        or any(
            call[key] != expected
            for key, expected in {
                "dfs_socket_prepare": 1,
                "dfs_sockets": 1,
                "prerequisites_ok": expected_prerequisites,
                "imsa_status": expected_imsa,
                "dial_authorization": 1,
                "outgoing_call": 1,
                "incoming_call": 1,
            }.items()
        )
    ):
        raise ReduceError(ErrorCode.NAS_OWNER_LIFETIME_ORDER)
    return marker_fields


def _v30_cellular_done_invalid_fields(
    marker_fields: tuple[tuple[str, object], ...] | None,
    nas_strategy: str,
    action_state: str,
    action_slots: int,
    continuity_state: str,
    continuity: dict[str, int | str] | None,
    readiness_slots: int,
    readiness_terminal: bool,
    legacy_one: int,
    ims_link_liveness_state: str,
    ims_link_liveness_invalid_fields: (
        tuple[tuple[str, object], ...] | None
    ),
    nas_owner_lifetime_state: str,
    nas_owner_lifetime_invalid_fields: (
        tuple[tuple[str, object], ...] | None
    ),
    ims_wds_second_start_state: str,
    ims_wds_second_start_invalid_fields: (
        tuple[tuple[str, object], ...] | None
    ),
    cellular: dict[str, int],
    call: dict[str, int],
    nas_auto_register_order_projection: str | None = None,
    ims_wds_second_start_order_projection: str | None = None,
) -> tuple[tuple[str, object], ...] | None:
    second_start_status = cellular["ims_wds_second_start_status"]
    legacy_cellular = {
        name: value
        for name, value in cellular.items()
        if name != "ims_wds_second_start_status"
    }
    second_start_invalid = (
        ims_wds_second_start_state == "invalid"
        or (
            marker_fields is not None
            and dict(marker_fields)["failed_gate"] == "ims-wds-second-start"
        )
    )
    if not second_start_invalid:
        legacy_marker = (
            tuple(
                (name, value)
                for name, value in marker_fields
                if name != "ims_wds_second_start_status"
            )
            if marker_fields is not None
            else None
        )
        result = _v29_cellular_done_invalid_fields(
            legacy_marker,
            nas_strategy,
            action_state,
            action_slots,
            continuity_state,
            continuity,
            readiness_slots,
            readiness_terminal,
            legacy_one,
            ims_link_liveness_state,
            ims_link_liveness_invalid_fields,
            nas_owner_lifetime_state,
            nas_owner_lifetime_invalid_fields,
            legacy_cellular,
            call,
            nas_auto_register_order_projection,
        )
        expected_status = 0 if ims_wds_second_start_state == "terminal" else 3
        if second_start_status != expected_status:
            raise _ims_wds_second_start_order_error(
                ims_wds_second_start_order_projection,
                "cellular-join",
                "nonaxis-status",
            )
        return marker_fields if result is not None else None

    if (
        marker_fields is None
        or ims_wds_second_start_invalid_fields is None
        or not _v30_cellular_done_marker_matches_fsm(
            marker_fields,
            nas_strategy,
            action_state,
            action_slots,
            continuity_state,
            continuity,
            readiness_slots,
            readiness_terminal,
            legacy_one,
            ims_link_liveness_state,
            ims_link_liveness_invalid_fields,
            nas_owner_lifetime_state,
            nas_owner_lifetime_invalid_fields,
            ims_wds_second_start_state,
            ims_wds_second_start_invalid_fields,
        )
    ):
        raise _ims_wds_second_start_order_error(
            ims_wds_second_start_order_projection,
            "cellular-join",
            "marker-state",
        )
    _v19_done_numeric_domains_reachable(legacy_cellular, call)
    invalid_status = int(
        dict(ims_wds_second_start_invalid_fields)["second_start_status"]
    )
    generic_failures = tuple(
        key
        for key in _V19_CELLULAR_DONE_GENERIC_KEYS
        if legacy_cellular[key] != 0
    )
    if (
        any(
            cellular[key] != call[key]
            for key in (
                "nas_action_status",
                "nas_continuity_status",
                "nas_readiness_status",
            )
        )
        or any(call[key] != 0 for key in IMS_UPSTREAM_KEYS)
        or generic_failures not in {(), ("syshealth",)}
        or legacy_cellular["dms"] != 0
        or legacy_cellular["wds"] != 0
        or legacy_cellular["nas_serving_observation"] != 0
        or legacy_cellular["nas_legacy_registration_one"] != 0
        or legacy_cellular["ims_link_liveness_status"] != 0
        or legacy_cellular["nas_owner_lifetime_status"] != 3
        or second_start_status != invalid_status
        or cellular["nas_action_status"] != invalid_status
        or cellular["nas_continuity_status"] != 4
        or cellular["nas_readiness_status"] != 2
        or any(
            call[key] != expected
            for key, expected in {
                "dfs_socket_prepare": 1,
                "dfs_sockets": 1,
                "prerequisites_ok": 0,
                "imsa_status": 2,
                "dial_authorization": 1,
                "outgoing_call": 1,
                "incoming_call": 1,
            }.items()
        )
    ):
        raise _ims_wds_second_start_order_error(
            ims_wds_second_start_order_projection,
            "cellular-join",
            "done-relation",
        )
    return marker_fields


def _parse_v26_ims_link_liveness_terminal(
    body: bytes, expected_strategy: str
) -> dict[str, int | str]:
    match = IMS_LINK_LIVENESS_TERMINAL_RE.fullmatch(body)
    if match is None:
        raise ReduceError(ErrorCode.IMS_LINK_LIVENESS_SHAPE)
    fields: dict[str, int | str] = {
        "strategy": match.group(1).decode("ascii"),
        "slot": int(match.group(2)),
        "boundary": match.group(3).decode("ascii"),
        "result": match.group(4).decode("ascii"),
        "liveness_status": int(match.group(5)),
        "nas_requests_sent": int(match.group(6)),
        "nas_responses": int(match.group(7)),
        "nas_transactions_reserved": int(match.group(8)),
        "nas_slots_completed": int(match.group(9)),
        "nas_drain_checkpoints": int(match.group(10)),
        "nas_next_transaction": int(match.group(11)),
        "ims_wds_next_transaction": int(match.group(12)),
        "imsa_next_transaction": int(match.group(13)),
        "first_connected_age_ms": int(match.group(14)),
        "action_origin_offset_ms": int(match.group(15)),
        "action_deadline_ms": int(match.group(16)),
        "deadline_met": int(match.group(17)),
        "interface_ready": int(match.group(18)),
        "source_ready": int(match.group(19)),
        "socket_ready": int(match.group(20)),
        "packet_ready": int(match.group(21)),
        "entry_wds_drains": int(match.group(22)),
        "packet_reserved": int(match.group(23)),
        "packet_sent": int(match.group(24)),
        "send_successes": int(match.group(25)),
    }
    contract = IMS_LINK_LIVENESS_STRATEGIES[expected_strategy]
    if (
        fields["strategy"] != expected_strategy
        or fields["slot"] != 4
        or fields["boundary"] != "slot-idle"
        or fields["result"] != "complete"
        or fields["liveness_status"] != 0
        or tuple(
            fields[name]
            for name in (
                "nas_requests_sent",
                "nas_responses",
                "nas_transactions_reserved",
                "nas_slots_completed",
                "nas_drain_checkpoints",
                "nas_next_transaction",
                "ims_wds_next_transaction",
                "imsa_next_transaction",
            )
        ) != (5, 5, 17, 4, 10, 23, 8, 3)
        or fields["first_connected_age_ms"] != 110000
        or not 37000 <= int(fields["action_origin_offset_ms"]) <= 44900
        or fields["action_deadline_ms"] != 100
        or fields["deadline_met"] != 1
        or fields["interface_ready"] != 1
        or fields["source_ready"] != 1
        or fields["socket_ready"] != 1
        or fields["packet_ready"] != 1
        or fields["entry_wds_drains"] != 1
        or fields["packet_reserved"] != contract["reserve"]
        or fields["packet_sent"] != contract["send"]
        or fields["send_successes"] != contract["send_successes"]
    ):
        raise ReduceError(ErrorCode.IMS_LINK_LIVENESS_ORDER)
    return fields


def _parse_v26_ims_link_liveness_wds_invalid(body: bytes) -> str:
    """Classify the sole raw predecessor required by the two WDS rows."""
    match = IMS_WDS_LIVENESS_CONTINUITY_INVALID_RE.fullmatch(body)
    if match is None:
        raise ReduceError(ErrorCode.IMS_LINK_LIVENESS_SHAPE)
    status = match.group(1).decode("ascii")
    flags = tuple(int(match.group(index)) for index in range(2, 8))
    cause = tuple(
        match.group(index).decode("ascii") for index in range(8, 13)
    )
    semantic = _final_continuity_has_semantic_failure(status, flags)
    infrastructure = flags[4] == 1 or flags[5] == 1
    if (
        (flags[2] and status in {"none", "connected"})
        or not _continuity_cause_state_reachable(status, *cause)
        or not (semantic or infrastructure)
    ):
        raise ReduceError(ErrorCode.IMS_LINK_LIVENESS_ORDER)
    return "infrastructure" if infrastructure else "semantic"


def _parse_v29_nas_owner_lifetime_wds_invalid(body: bytes) -> str:
    """Classify the sole raw predecessor admitted by two owner rows."""
    match = IMS_WDS_OWNER_LIFETIME_CONTINUITY_INVALID_RE.fullmatch(body)
    if match is None:
        raise ReduceError(ErrorCode.NAS_OWNER_LIFETIME_SHAPE)
    status = match.group(1).decode("ascii")
    flags = tuple(int(match.group(index)) for index in range(2, 8))
    cause = tuple(
        match.group(index).decode("ascii") for index in range(8, 13)
    )
    semantic = _final_continuity_has_semantic_failure(status, flags)
    infrastructure = flags[4] == 1 or flags[5] == 1
    if (
        (flags[2] and status in {"none", "connected"})
        or not _continuity_cause_state_reachable(status, *cause)
        or not (semantic or infrastructure)
    ):
        raise ReduceError(ErrorCode.NAS_OWNER_LIFETIME_ORDER)
    return "infrastructure" if infrastructure else "semantic"


def _parse_v26_ims_link_liveness_invalid(
    body: bytes, expected_strategy: str
) -> tuple[tuple[str, object], ...]:
    match = IMS_LINK_LIVENESS_INVALID_RE.fullmatch(body)
    if match is None:
        raise ReduceError(ErrorCode.IMS_LINK_LIVENESS_SHAPE)
    values: tuple[object, ...] = (
        match.group(1).decode("ascii"),
        int(match.group(2)),
        match.group(3).decode("ascii"),
        match.group(4).decode("ascii"),
        match.group(5).decode("ascii"),
        *(int(match.group(index)) for index in range(6, 15)),
        int(match.group(15)),
        int(match.group(16)),
        int(match.group(17)),
        *(int(match.group(index)) for index in range(18, 27)),
    )
    fields = dict(_v19_failure_fields(IMS_LINK_LIVENESS_FIELD_NAMES, values))
    check = str(fields["failed_check"])
    if check not in IMS_LINK_LIVENESS_INVALID_REASON_BY_CHECK:
        raise ReduceError(ErrorCode.IMS_LINK_LIVENESS_ORDER)
    boundary = str(fields["boundary"])
    status = 2 if check == "entry-wds-continuity" else 1
    progress = {
        "prepare": (5, 5, 0, 0, 0, 6, 8, 3),
        "slot-idle": (5, 5, 17, 4, 10, 23, 8, 3),
    }[boundary]
    offset = int(fields["action_origin_offset_ms"])
    ready = tuple(
        int(fields[name])
        for name in (
            "deadline_met",
            "interface_ready",
            "source_ready",
            "socket_ready",
            "packet_ready",
            "entry_wds_drains",
            "packet_reserved",
            "packet_sent",
            "send_successes",
        )
    )
    zero = (0, 0, 0, 0, 0, 0, 0, 0, 0)
    prepare_prefixes = {
        "interface-ready": zero,
        "source-ready": (0, 1, 0, 0, 0, 0, 0, 0, 0),
        "socket-ready": (0, 1, 1, 0, 0, 0, 0, 0, 0),
        "packet-ready": (0, 1, 1, 1, 0, 0, 0, 0, 0),
    }
    pre_action = (0, 1, 1, 1, 1, 0, 0, 0, 0)
    post_drain = (0, 1, 1, 1, 1, 1, 0, 0, 0)
    arm = IMS_LINK_LIVENESS_STRATEGIES[expected_strategy]
    post_action = (
        0, 1, 1, 1, 1, 1,
        arm["reserve"], arm["send"], arm["send_successes"],
    )
    closed = (
        1, 1, 1, 1, 1, 1,
        arm["reserve"], arm["send"], arm["send_successes"],
    )
    valid_offset = 37000 <= offset <= 44900
    reachable = False
    if boundary == "prepare":
        if check == "action-origin":
            reachable = offset == 0 and ready == zero
        elif check in prepare_prefixes:
            reachable = valid_offset and ready == prepare_prefixes[check]
        elif check == "internal-contract":
            reachable = valid_offset and ready == zero
    elif boundary == "slot-idle" and valid_offset:
        if check == "action-deadline":
            reachable = ready in {pre_action, post_drain, post_action}
        elif check in {
            "interface-revalidate",
            "source-revalidate",
            "entry-wds-drain",
            "entry-wds-continuity",
        }:
            reachable = ready == pre_action
        elif check == "packet-reserve":
            reachable = (
                expected_strategy == RESERVE_LATE_IMS_RS_STRATEGY
                and ready == post_drain
            )
        elif check == "packet-send":
            reachable = (
                expected_strategy == SEND_LATE_IMS_RS_STRATEGY
                and ready == post_drain
            )
        elif check == "socket-close":
            reachable = ready == closed
        elif check == "terminal-progress":
            reachable = ready in {pre_action, post_drain, closed}
    if (
        fields["strategy"] != expected_strategy
        or fields["slot"] != {"prepare": -1, "slot-idle": 4}[boundary]
        or fields["reason"] != IMS_LINK_LIVENESS_INVALID_REASON_BY_CHECK[check]
        or fields["liveness_status"] != status
        or tuple(
            fields[name]
            for name in (
                "nas_requests_sent",
                "nas_responses",
                "nas_transactions_reserved",
                "nas_slots_completed",
                "nas_drain_checkpoints",
                "nas_next_transaction",
                "ims_wds_next_transaction",
                "imsa_next_transaction",
            )
        )
        != progress
        or fields["first_connected_age_ms"] != 110000
        or fields["action_deadline_ms"] != 100
        or not reachable
    ):
        raise ReduceError(ErrorCode.IMS_LINK_LIVENESS_ORDER)
    return _v19_failure_fields(
        IMS_LINK_LIVENESS_FIELD_NAMES,
        tuple(fields[name] for name in IMS_LINK_LIVENESS_FIELD_NAMES),
    )


def _parse_v29_nas_owner_lifetime_cutoff_terminal(
    body: bytes, expected_strategy: str, *, v30: bool = False
) -> dict[str, int | str]:
    match = (
        NAS_OWNER_LIFETIME_CUTOFF_TERMINAL_V30_RE
        if v30
        else NAS_OWNER_LIFETIME_CUTOFF_TERMINAL_RE
    ).fullmatch(body)
    if match is None:
        raise ReduceError(ErrorCode.NAS_OWNER_LIFETIME_SHAPE)
    fields: dict[str, int | str] = {
        "strategy": match.group(1).decode("ascii"),
        "slot": 7,
        "boundary": "cutoff-action",
        "result": "complete",
        "cutoff_status": 0,
        "nas_requests_sent": 5,
        "nas_responses": 5,
        "nas_transactions_reserved": 25,
        "nas_slots_completed": 7,
        "nas_drain_checkpoints": 15,
        "nas_next_transaction": 31,
        "ims_wds_next_transaction": 9 if v30 else 8,
        "imsa_next_transaction": 3,
        "action_origin_age_ms": 63000,
        "action_deadline_ms": 100,
        "deadline_met": 1,
        "entry_wds_drains": 1,
        "owner_closed_at_cutoff": int(match.group(2)),
        "owner_retained_at_cutoff": int(match.group(3)),
    }
    contract = NAS_OWNER_LIFETIME_STRATEGIES.get(expected_strategy)
    if (
        contract is None
        or fields["strategy"] != expected_strategy
        or fields["owner_closed_at_cutoff"]
        != contract["owner_closed_at_cutoff"]
        or fields["owner_retained_at_cutoff"]
        != contract["owner_retained_at_cutoff"]
    ):
        raise ReduceError(ErrorCode.NAS_OWNER_LIFETIME_ORDER)
    return fields


def _parse_v29_nas_owner_lifetime_continuity_release(
    body: bytes, expected_strategy: str
) -> dict[str, int | str]:
    match = NAS_OWNER_LIFETIME_CONTINUITY_RELEASE_RE.fullmatch(body)
    if match is None:
        raise ReduceError(ErrorCode.NAS_OWNER_LIFETIME_SHAPE)
    fields: dict[str, int | str] = {
        "strategy": match.group(1).decode("ascii"),
        "boundary": "continuity-release",
        "result": "complete",
        "owner_lifetime_status": 0,
        "owner_released_after_continuity": int(match.group(2)),
        "total_close_calls": 1,
    }
    contract = NAS_OWNER_LIFETIME_STRATEGIES.get(expected_strategy)
    if (
        contract is None
        or fields["strategy"] != expected_strategy
        or fields["owner_released_after_continuity"]
        != contract["owner_released_after_continuity"]
    ):
        raise ReduceError(ErrorCode.NAS_OWNER_LIFETIME_ORDER)
    return fields


def _parse_v29_nas_owner_lifetime_invalid(
    body: bytes, expected_strategy: str, *, v30: bool = False
) -> tuple[tuple[str, object], ...]:
    match = (
        NAS_OWNER_LIFETIME_INVALID_V30_RE
        if v30
        else NAS_OWNER_LIFETIME_INVALID_RE
    ).fullmatch(body)
    if match is None:
        raise ReduceError(ErrorCode.NAS_OWNER_LIFETIME_SHAPE)
    strategy = match.group(1).decode("ascii")
    slot = int(match.group(2))
    boundary = match.group(3).decode("ascii")
    reason = match.group(4).decode("ascii")
    failed_check = match.group(5).decode("ascii")
    status = int(match.group(6))
    progress = tuple(int(match.group(index)) for index in range(7, 13))
    if (
        strategy != expected_strategy
        or slot != {"cutoff-action": 7, "continuity-release": -1}[
            boundary
        ]
        or (
            strategy,
            boundary,
            reason,
            failed_check,
            status,
            progress,
        )
        not in _V29_NAS_OWNER_LIFETIME_INVALID_ROWS
    ):
        raise ReduceError(ErrorCode.NAS_OWNER_LIFETIME_ORDER)
    values: tuple[object, ...] = (
        strategy,
        slot,
        boundary,
        reason,
        failed_check,
        status,
        5,
        5,
        25,
        7,
        15,
        31,
        9 if v30 else 8,
        3,
        63000,
        100,
        *progress,
    )
    return _v19_failure_fields(
        NAS_OWNER_LIFETIME_INVALID_FIELD_NAMES, values
    )


def _parse_v30_ims_wds_second_start_terminal(
    body: bytes,
    expected_strategy: str,
    order_projection: str | None = None,
) -> dict[str, int | str]:
    match = IMS_WDS_SECOND_START_TERMINAL_RE.fullmatch(body)
    if match is None:
        raise ReduceError(ErrorCode.IMS_WDS_SECOND_START_SHAPE)
    fields: dict[str, int | str] = {
        "strategy": match.group(1).decode("ascii"),
        "slot": 5,
        "boundary": "action-terminal",
        "result": "complete",
        "second_start_status": 0,
        "nas_requests_sent": 5,
        "nas_responses": 5,
        "nas_transactions_reserved": 21,
        "nas_slots_completed": 5,
        "nas_drain_checkpoints": 12,
        "nas_next_transaction": 27,
        "ims_wds_next_transaction": 9,
        "imsa_next_transaction": 3,
        "action_origin_offset_ms": 46000,
        "send_deadline_ms": 100,
        "response_window_ms": 900,
        "action_deadline_ms": 1000,
        "deadline_met": 1,
        "wds_drains": 2,
        "transactions_reserved": int(match.group(2)),
        "requests_sent": int(match.group(3)),
        "response_successes": int(match.group(4)),
        "accepted": int(match.group(5)),
    }
    contract = IMS_WDS_SECOND_START_STRATEGIES.get(expected_strategy)
    if (
        contract is None
        or fields["strategy"] != expected_strategy
        or fields["transactions_reserved"] != contract["reserve"]
        or fields["requests_sent"] != contract["send"]
        or fields["response_successes"] != contract["response_successes"]
        or fields["accepted"] != contract["accepted"]
    ):
        raise _ims_wds_second_start_order_error(
            order_projection, "action-terminal", "strategy-tuple"
        )
    return fields


def _parse_v30_ims_wds_second_start_invalid(
    body: bytes,
    expected_strategy: str,
    order_projection: str | None = None,
) -> tuple[tuple[str, object], ...]:
    match = IMS_WDS_SECOND_START_INVALID_RE.fullmatch(body)
    if match is None:
        raise ReduceError(ErrorCode.IMS_WDS_SECOND_START_SHAPE)
    strategy = match.group(1).decode("ascii")
    boundary = match.group(2).decode("ascii")
    reason = match.group(3).decode("ascii")
    failed_check = match.group(4).decode("ascii")
    status = int(match.group(5))
    progress = tuple(int(match.group(index)) for index in range(6, 12))
    if (
        strategy != expected_strategy
        or (
            strategy,
            boundary,
            reason,
            failed_check,
            status,
            progress,
        )
        not in _V30_IMS_WDS_SECOND_START_INVALID_ROWS
    ):
        raise _ims_wds_second_start_order_error(
            order_projection, "action-invalid", "row-tuple"
        )
    values: tuple[object, ...] = (
        strategy,
        5,
        boundary,
        reason,
        failed_check,
        status,
        5,
        5,
        21,
        5,
        12,
        27,
        progress[0],
        3,
        46000,
        100,
        900,
        1000,
        0,
        *progress[1:],
    )
    return _v19_failure_fields(
        IMS_WDS_SECOND_START_INVALID_FIELD_NAMES, values
    )


def _parse_v36_ims_wds_second_start_invalid(
    body: bytes,
    expected_strategy: str,
    order_projection: str | None = None,
) -> tuple[tuple[str, object], ...]:
    """Validate v36's producer-classified row without retaining wire values."""
    match = V36_IMS_WDS_SECOND_START_INVALID_RE.fullmatch(body)
    if match is None:
        raise ReduceError(ErrorCode.IMS_WDS_SECOND_START_SHAPE)
    strategy = match.group(1).decode("ascii")
    boundary = match.group(2).decode("ascii")
    reason = match.group(3).decode("ascii")
    failed_check = match.group(4).decode("ascii")
    rejection_class = match.group(5).decode("ascii")
    status = int(match.group(6))
    progress = tuple(int(match.group(index)) for index in range(7, 13))
    if (
        strategy != expected_strategy
        or (
            strategy,
            boundary,
            reason,
            failed_check,
            rejection_class,
            status,
            progress,
        )
        not in _V36_IMS_WDS_SECOND_START_INVALID_ROWS
    ):
        if order_projection != IMS_WDS_SECOND_START_ORDER_PROJECTION:
            raise ReduceError(ErrorCode.INTERNAL)
        raise ImsWdsSecondStartOrderError(
            "action-invalid", "row-tuple"
        )
    values: tuple[object, ...] = (
        strategy,
        5,
        boundary,
        reason,
        failed_check,
        rejection_class,
        status,
        5,
        5,
        21,
        5,
        12,
        27,
        progress[0],
        3,
        46000,
        100,
        900,
        1000,
        0,
        *progress[1:],
    )
    return _v19_failure_fields(
        V36_IMS_WDS_SECOND_START_INVALID_FIELD_NAMES, values
    )


def _parse_v30_ims_wds_second_start_wds_invalid(
    body: bytes,
    order_projection: str | None = None,
) -> tuple[str, str]:
    """Classify the exact private WDS predecessor for v30 WDS rows."""
    match = IMS_WDS_SECOND_START_CONTINUITY_INVALID_RE.fullmatch(body)
    if match is None:
        raise ReduceError(ErrorCode.IMS_WDS_SECOND_START_SHAPE)
    boundary = match.group(1).decode("ascii")
    status = match.group(2).decode("ascii")
    flags = tuple(int(match.group(index)) for index in range(3, 9))
    cause = tuple(
        match.group(index).decode("ascii") for index in range(9, 14)
    )
    semantic = _final_continuity_has_semantic_failure(status, flags)
    infrastructure = flags[4] == 1 or flags[5] == 1
    if (
        (flags[2] and status in {"none", "connected"})
        or not _continuity_cause_state_reachable(status, *cause)
        or not (semantic or infrastructure)
    ):
        raise _ims_wds_second_start_order_error(
            order_projection, "wds-predecessor", "continuity-relation"
        )
    return ("infrastructure" if infrastructure else "semantic", boundary)


def _consume_v29_syshealth_record(
    body: bytes,
    parent_state: str,
    child_state: str,
    last_handled: int,
) -> tuple[str, str, int]:
    """Consume one source-valid private syshealth record.

    Parent launch and child setup are independent because the forked child can
    win the stdout race.  All parsed values remain FSM-local and are discarded.
    """
    launched = V29_SYSHEALTH_LAUNCHED_RE.fullmatch(body)
    if launched is not None:
        pid = int(launched.group(1))
        if parent_state != "before" or not 2 <= pid <= INT32_MAX:
            raise ReduceError(ErrorCode.NAS_OWNER_LIFETIME_ORDER)
        return "launched", child_state, last_handled

    fork_failure = V29_SYSHEALTH_FORK_FAILURE_RE.fullmatch(body)
    if fork_failure is not None:
        errno_value = int(fork_failure.group(1))
        if (
            parent_state != "before"
            or child_state != "before-setup"
            or not 1 <= errno_value <= 4095
        ):
            raise ReduceError(ErrorCode.NAS_OWNER_LIFETIME_ORDER)
        return "fork-failed", child_state, last_handled

    if parent_state == "fork-failed":
        raise ReduceError(ErrorCode.NAS_OWNER_LIFETIME_ORDER)

    if child_state in {"setup-failed", "receive-failed", "done"}:
        raise ReduceError(ErrorCode.NAS_OWNER_LIFETIME_ORDER)

    setup_failure = V29_SYSHEALTH_SETUP_FAILURE_RE.fullmatch(body)
    if setup_failure is not None:
        errno_value = int(setup_failure.group(2))
        if child_state != "before-setup" or not 1 <= errno_value <= 4095:
            raise ReduceError(ErrorCode.NAS_OWNER_LIFETIME_ORDER)
        return parent_state, "setup-failed", last_handled

    published = V29_SYSHEALTH_PUBLISHED_RE.fullmatch(body)
    if published is not None:
        node, port = (int(value) for value in published.groups())
        if (
            child_state != "before-setup"
            or node > UINT32_MAX
            or port > UINT32_MAX
        ):
            raise ReduceError(ErrorCode.NAS_OWNER_LIFETIME_ORDER)
        return parent_state, "published", last_handled

    receive_failure = V29_SYSHEALTH_RECEIVE_FAILURE_RE.fullmatch(body)
    if receive_failure is not None:
        errno_value, handled = (
            int(value) for value in receive_failure.groups()
        )
        if (
            child_state != "published"
            or not 1 <= errno_value <= 4095
            or not 0 <= handled <= 7
            or handled != last_handled
        ):
            raise ReduceError(ErrorCode.NAS_OWNER_LIFETIME_ORDER)
        return parent_state, "receive-failed", last_handled

    reply_failure = V29_SYSHEALTH_REPLY_FAILURE_RE.fullmatch(body)
    if reply_failure is not None:
        request_bytes = int(reply_failure.group(2))
        errno_value = int(reply_failure.group(3))
        if (
            child_state != "published"
            or not 7 <= request_bytes <= 256
            or not 1 <= errno_value <= 4095
        ):
            raise ReduceError(ErrorCode.NAS_OWNER_LIFETIME_ORDER)
        return parent_state, child_state, last_handled

    acknowledged = V29_SYSHEALTH_ACKNOWLEDGED_RE.fullmatch(body)
    if acknowledged is not None:
        request_bytes = int(acknowledged.group(2))
        node = int(acknowledged.group(3))
        port = int(acknowledged.group(4))
        handled = int(acknowledged.group(5))
        if (
            child_state != "published"
            or not 7 <= request_bytes <= 256
            or node > UINT32_MAX
            or port > UINT32_MAX
            or handled != last_handled + 1
            or not 1 <= handled <= 8
        ):
            raise ReduceError(ErrorCode.NAS_OWNER_LIFETIME_ORDER)
        return parent_state, child_state, handled

    done = V29_SYSHEALTH_DONE_RE.fullmatch(body)
    if done is not None:
        handled, idle = (int(value) for value in done.groups())
        relation = (
            (handled == 8 and idle == 0)
            or (0 <= handled <= 7 and 0 <= idle <= 3)
        )
        if (
            child_state != "published"
            or handled != last_handled
            or not relation
        ):
            raise ReduceError(ErrorCode.NAS_OWNER_LIFETIME_ORDER)
        return parent_state, "done", last_handled

    raise ReduceError(ErrorCode.NAS_OWNER_LIFETIME_ORDER)


_V28_STAGE0_PAYLOAD_COMPLETION_PREFIXES = (
    V28_STAGE0_PAYLOAD_EXIT_PREFIX,
    V28_STAGE0_PAYLOAD_SNAPSHOT_PREFIX,
    V28_STAGE0_CONTROL_DONE_PREFIX,
)
_V28_STAGE0_PAYLOAD_COMPLETION_EXPECTED_PREFIX = {
    "payload-exit": V28_STAGE0_PAYLOAD_EXIT_PREFIX,
    "payload-snapshot": V28_STAGE0_PAYLOAD_SNAPSHOT_PREFIX,
    "control-done": V28_STAGE0_CONTROL_DONE_PREFIX,
    "tail-ticks": V28_STAGE0_TICK_PREFIX,
}


def _consume_v28_stage0_payload_completion(
    body: bytes,
    state: str,
    metadata_entries: int | None,
    next_tick: int | None,
    expected_payload_exit_status: int = 0,
) -> tuple[str, int | None, int | None]:
    """Consume one exact PID1 tail record and retain only FSM-local values."""
    if expected_payload_exit_status not in {0, 1}:
        raise ReduceError(ErrorCode.INTERNAL)
    if state == "terminal-eof":
        raise Stage0PayloadCompletionError("terminal-eof", "order")
    expected_prefix = _V28_STAGE0_PAYLOAD_COMPLETION_EXPECTED_PREFIX.get(state)
    if expected_prefix is None:
        raise ReduceError(ErrorCode.INTERNAL)
    if not body.startswith(expected_prefix):
        raise Stage0PayloadCompletionError(state, "order")

    if state == "payload-exit":
        match = V28_STAGE0_PAYLOAD_EXIT_RE.fullmatch(body)
        if match is None:
            raise Stage0PayloadCompletionError(state, "shape")
        pid, timed_out, status, elapsed = (
            int(value) for value in match.groups()
        )
        if not (
            1 <= pid <= INT32_MAX
            and timed_out == 0
            and status == expected_payload_exit_status
            and 0 <= elapsed <= 420
        ):
            raise Stage0PayloadCompletionError(state, "relation")
        return "payload-snapshot", None, None

    if state == "payload-snapshot":
        match = V28_STAGE0_PAYLOAD_SNAPSHOT_RE.fullmatch(body)
        if match is None:
            raise Stage0PayloadCompletionError(state, "shape")
        by_name, parsed_metadata_entries, tmp_entries = (
            int(value) for value in match.groups()
        )
        if any(
            value < -1 or value > INT32_MAX
            for value in (by_name, parsed_metadata_entries, tmp_entries)
        ):
            raise Stage0PayloadCompletionError(state, "relation")
        return "control-done", parsed_metadata_entries, None

    if state == "control-done":
        match = V28_STAGE0_CONTROL_DONE_RE.fullmatch(body)
        if match is None:
            raise Stage0PayloadCompletionError(state, "shape")
        seconds, metadata = (int(value) for value in match.groups())
        if (
            seconds != 420
            or metadata not in {0, 1}
            or metadata_entries is None
            or (metadata == 0 and metadata_entries != -1)
            or (metadata == 1 and not -1 <= metadata_entries <= INT32_MAX)
        ):
            raise Stage0PayloadCompletionError(state, "relation")
        return "tail-ticks", None, None

    if state == "tail-ticks":
        match = V28_STAGE0_TICK_RE.fullmatch(body)
        if match is None:
            raise Stage0PayloadCompletionError(state, "shape")
        tick = int(match.group(1))
        if next_tick is None:
            if tick not in {1, 2, 3}:
                raise Stage0PayloadCompletionError(state, "relation")
        elif tick != next_tick:
            raise Stage0PayloadCompletionError(state, "relation")
        if tick == 10:
            return "terminal-eof", None, None
        return "tail-ticks", None, tick + 1

    raise ReduceError(ErrorCode.INTERNAL)


def _prepare_v19_stream(
    source: BinaryIO,
    nas_strategy: str,
    ims_link_liveness_strategy: str | None = None,
    nas_auto_register_order_projection: str | None = None,
    stage0_payload_completion_projection: str | None = None,
    nas_owner_lifetime_strategy: str | None = None,
    nas_owner_lifetime_projection: str | None = None,
    ims_wds_second_start_strategy: str | None = None,
    ims_wds_second_start_projection: str | None = None,
    ims_wds_second_start_order_projection: str | None = None,
    post_qmi_wlan0_optional_stat_projection: str | None = None,
    nas_auto_register_continuity_order_projection: str | None = None,
    nas_auto_register_voice_gate_state_projection: str | None = None,
    post_qmi_cellular_failed_wait_tail_projection: str | None = None,
    ims_wds_second_start_rejection_class_projection: str | None = None,
) -> tuple[io.BytesIO, io.BytesIO | None, dict[str, int], dict[str, int | str]]:
    contract = NAS_STRATEGIES[nas_strategy]
    v26 = ims_link_liveness_strategy is not None
    v28 = stage0_payload_completion_projection is not None
    v29 = nas_owner_lifetime_projection is not None
    v30 = ims_wds_second_start_projection is not None
    v32 = post_qmi_wlan0_optional_stat_projection is not None
    v34 = nas_auto_register_voice_gate_state_projection is not None
    v35 = post_qmi_cellular_failed_wait_tail_projection is not None
    v36 = ims_wds_second_start_rejection_class_projection is not None
    if v26 and ims_link_liveness_strategy not in IMS_LINK_LIVENESS_STRATEGIES:
        raise ReduceError(ErrorCode.FINAL_OBSERVATION_STRATEGY_CONTRACT)
    if v29 and nas_owner_lifetime_strategy not in NAS_OWNER_LIFETIME_STRATEGIES:
        raise ReduceError(ErrorCode.FINAL_OBSERVATION_STRATEGY_CONTRACT)
    if v30 and ims_wds_second_start_strategy not in IMS_WDS_SECOND_START_STRATEGIES:
        raise ReduceError(ErrorCode.FINAL_OBSERVATION_STRATEGY_CONTRACT)
    if (
        v34
        and nas_auto_register_voice_gate_state_projection
        != NAS_AUTO_REGISTER_VOICE_GATE_STATE_PROJECTION
    ):
        raise ReduceError(ErrorCode.INTERNAL)
    if (
        v34
        and nas_auto_register_continuity_order_projection
        != NAS_AUTO_REGISTER_CONTINUITY_ORDER_PROJECTION
    ):
        raise ReduceError(ErrorCode.INTERNAL)
    if (
        v35
        and (
            post_qmi_cellular_failed_wait_tail_projection
            != POST_QMI_CELLULAR_FAILED_WAIT_TAIL_PROJECTION
            or not v30
            or not v32
            or not v34
        )
    ):
        raise ReduceError(ErrorCode.INTERNAL)
    if (
        v36
        and (
            ims_wds_second_start_rejection_class_projection
            != IMS_WDS_SECOND_START_REJECTION_CLASS_PROJECTION
            or not v35
        )
    ):
        raise ReduceError(ErrorCode.INTERNAL)
    transformed: list[bytes] = []
    consumed = 0
    action_state = "before-prefix"
    action_slots = 0
    action_indications = 0
    legacy_one = 0
    action_entry_wds: tuple[
        str, tuple[int, ...], tuple[str, ...]
    ] | None = None
    continuity_state = "before-entry"
    continuity: dict[str, int | str] | None = None
    continuity_wds: tuple[int, str, str, tuple[int, ...], tuple[str, ...]] | None = None
    final_invalid_seen = False
    final_invalid_projection: dict[str, int | str] | None = None
    final_terminal_seen = False
    final_entry_seen = False
    final_slot_start_records = 0
    final_slot_post_records = 0
    private_final_start: int | None = None
    private_final_end: int | None = None
    readiness_slots = 0
    readiness_registration_ready = 0
    readiness_voice_ready = 0
    readiness_terminal = False
    call_done_seen = False
    cellular_done_seen = False
    cellular_invalid_marker_seen = False
    pending_cellular_invalid_fields: (
        tuple[tuple[str, object], ...] | None
    ) = None
    pending_cellular_fields: dict[str, int] | None = None
    payload_done_seen = False
    voice_dial_gate_required = False
    voice_dial_gate_seen = False
    voice_dial_gate_pending = False
    nas_owner_lifetime_voice_gate_seen = False
    stage0_payload_completion_state = "before"
    stage0_payload_completion_metadata_entries: int | None = None
    stage0_payload_completion_next_tick: int | None = None
    ims_link_liveness_state = "before" if v26 else "not-applicable"
    ims_link_liveness_terminal_pending = False
    ims_link_liveness_invalid_fields: (
        tuple[tuple[str, object], ...] | None
    ) = None
    ims_link_liveness_invalid_done = False
    ims_link_liveness_wds_invalid: str | None = None
    ims_link_liveness_invalid_voice_gate_seen = False
    ims_link_liveness_invalid_buffered_result_seen = False
    ims_link_liveness_invalid_wlan0_absent_seen = False
    ims_link_liveness_predecessor: str | None = None
    nas_owner_lifetime_state = "before" if v29 else "not-applicable"
    nas_owner_lifetime_cutoff_fields: dict[str, int | str] | None = None
    nas_owner_lifetime_release_fields: dict[str, int | str] | None = None
    nas_owner_lifetime_invalid_fields: (
        tuple[tuple[str, object], ...] | None
    ) = None
    nas_owner_lifetime_invalid_done = False
    nas_owner_lifetime_invalid_voice_gate_seen = False
    nas_owner_lifetime_invalid_buffered_result_seen = False
    nas_owner_lifetime_invalid_wlan0_absent_seen = False
    nas_owner_lifetime_wds_invalid: str | None = None
    nas_owner_lifetime_release_pending = False
    nas_owner_lifetime_post_release_expected: str | None = None
    ims_wds_second_start_state = "before" if v30 else "not-applicable"
    ims_wds_second_start_terminal_pending = False
    ims_wds_second_start_invalid_fields: (
        tuple[tuple[str, object], ...] | None
    ) = None
    ims_wds_second_start_invalid_done = False
    ims_wds_second_start_invalid_voice_gate_seen = False
    ims_wds_second_start_invalid_buffered_result_seen = False
    ims_wds_second_start_invalid_failed_wait_marker_seen = False
    ims_wds_second_start_invalid_wlan0_optional_stat_seen = False
    ims_wds_second_start_invalid_payload_failure_seen = False
    ims_wds_second_start_wds_invalid: tuple[str, str] | None = None
    v29_syshealth_parent_state = "before"
    v29_syshealth_child_state = "before-setup"
    v29_syshealth_last_handled = 0
    v29_syshealth_reaped = False
    pending_continuity_invalid_error: V19ProjectionError | None = None
    projection = {
        "nas_tail_poll24_strategy": contract["poll"],
        "nas_tail_reserve24_strategy": contract["reserve"],
        "nas_auto_register_prefix_terminal": 0,
        "nas_auto_register_entry": 0,
        "nas_auto_register_slot_records": 0,
        "nas_auto_register_cutoff": 0,
        "nas_auto_register_window_status": 3,
        "nas_auto_register_slots_completed": 0,
        "nas_auto_register_drain_checkpoints": 0,
        "nas_auto_register_entry_wds_drains": 0,
        "nas_auto_register_entry_imsa_drains": 0,
        "nas_auto_register_common_prefix_requests": 0,
        "nas_auto_register_common_prefix_responses": 0,
        "nas_auto_register_action_requests": 0,
        "nas_auto_register_action_responses": 0,
        "nas_tail_transactions_reserved": 0,
        "nas_tail_groups": 0,
        "nas_tail_requests": 0,
        "nas_tail_responses": 0,
        "nas_auto_register_total_requests": 0,
        "nas_auto_register_total_responses": 0,
        "nas_auto_register_indications_consumed": 0,
        "nas_auto_register_owner_closed": 0,
        "nas_auto_register_final_transaction": 0,
        "nas_legacy_registration_one": 0,
    }
    if v26:
        liveness_contract = IMS_LINK_LIVENESS_STRATEGIES[
            str(ims_link_liveness_strategy)
        ]
        projection.update(
            {
                "ims_link_liveness_reserve_rs_strategy": liveness_contract[
                    "reserve"
                ],
                "ims_link_liveness_send_rs_strategy": liveness_contract[
                    "send"
                ],
                "ims_link_liveness_terminal": 0,
                "ims_link_liveness_slot": 0,
                "ims_link_liveness_deadline_met": 0,
                "ims_link_liveness_entry_wds_drains": 0,
                "ims_link_liveness_packets_reserved": 0,
                "ims_link_liveness_packets_sent": 0,
                "ims_link_liveness_send_successes": 0,
            }
        )
    if v29:
        owner_contract = NAS_OWNER_LIFETIME_STRATEGIES[
            str(nas_owner_lifetime_strategy)
        ]
        projection.update(
            {
                "nas_owner_lifetime_close_at_cutoff_strategy": owner_contract[
                    "close_at_cutoff"
                ],
                "nas_owner_lifetime_retain_through_continuity_strategy": (
                    owner_contract["retain_through_continuity"]
                ),
                "nas_owner_lifetime_cutoff_terminal": 0,
                "nas_owner_lifetime_deadline_met": 0,
                "nas_owner_lifetime_entry_wds_drains": 0,
                "nas_owner_lifetime_owner_closed_at_cutoff": 0,
                "nas_owner_lifetime_owner_retained_at_cutoff": 0,
                "nas_owner_lifetime_owner_released_after_continuity": 0,
                "nas_owner_lifetime_total_close_calls": 0,
            }
        )
    if v30:
        second_start_contract = IMS_WDS_SECOND_START_STRATEGIES[
            str(ims_wds_second_start_strategy)
        ]
        projection.update(
            {
                "ims_wds_second_start_reserve_strategy": (
                    second_start_contract["reserve"]
                ),
                "ims_wds_second_start_send_strategy": (
                    second_start_contract["send"]
                ),
                "ims_wds_second_start_terminal": 0,
                "ims_wds_second_start_deadline_met": 0,
                "ims_wds_second_start_wds_drains": 0,
                "ims_wds_second_start_transactions_reserved": 0,
                "ims_wds_second_start_requests_sent": 0,
                "ims_wds_second_start_response_successes": 0,
                "ims_wds_second_start_accepted": 0,
            }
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
        body = _exact_record_body(line)
        if body is None:
            if v28 and payload_done_seen:
                checkpoint = stage0_payload_completion_state
                if checkpoint == "terminal-eof":
                    raise Stage0PayloadCompletionError(checkpoint, "order")
                expected_prefix = (
                    _V28_STAGE0_PAYLOAD_COMPLETION_EXPECTED_PREFIX.get(
                        checkpoint
                    )
                )
                reason = (
                    "shape"
                    if expected_prefix is not None
                    and line.startswith(expected_prefix)
                    else "order"
                )
                raise Stage0PayloadCompletionError(checkpoint, reason)
            if line.startswith(b"ims_link_liveness "):
                raise ReduceError(ErrorCode.IMS_LINK_LIVENESS_SHAPE)
            if line.startswith(b"nas_owner_lifetime "):
                raise ReduceError(ErrorCode.NAS_OWNER_LIFETIME_SHAPE)
            if line.startswith(b"ims_wds_second_start "):
                raise ReduceError(ErrorCode.IMS_WDS_SECOND_START_SHAPE)
            if line.startswith(b"nas_auto_register_readiness "):
                raise ReduceError(ErrorCode.NAS_AUTO_REGISTER_READINESS_SHAPE)
            if line.startswith(b"nas_auto_register_continuity "):
                raise ReduceError(ErrorCode.NAS_AUTO_REGISTER_CONTINUITY_SHAPE)
            if line.startswith(b"nas_auto_register "):
                raise ReduceError(ErrorCode.NAS_AUTO_REGISTER_SHAPE)
            raise ReduceError(ErrorCode.INPUT_LINE_BOUND)

        if v29 and body.startswith(b"syshealth"):
            if (
                v29_syshealth_reaped
                or (
                    (
                        V29_SYSHEALTH_LAUNCHED_RE.fullmatch(body) is not None
                        or V29_SYSHEALTH_FORK_FAILURE_RE.fullmatch(body)
                        is not None
                    )
                    and nas_owner_lifetime_state != "before"
                )
            ):
                raise ReduceError(ErrorCode.NAS_OWNER_LIFETIME_ORDER)
            (
                v29_syshealth_parent_state,
                v29_syshealth_child_state,
                v29_syshealth_last_handled,
            ) = _consume_v29_syshealth_record(
                body,
                v29_syshealth_parent_state,
                v29_syshealth_child_state,
                v29_syshealth_last_handled,
            )
            continue

        previous_ims_link_liveness_predecessor = (
            ims_link_liveness_predecessor
        )
        ims_link_liveness_predecessor = None

        if payload_done_seen and v28:
            (
                stage0_payload_completion_state,
                stage0_payload_completion_metadata_entries,
                stage0_payload_completion_next_tick,
            ) = _consume_v28_stage0_payload_completion(
                body,
                stage0_payload_completion_state,
                stage0_payload_completion_metadata_entries,
                stage0_payload_completion_next_tick,
                int(
                    v35
                    and ims_wds_second_start_state == "invalid"
                    and ims_wds_second_start_invalid_payload_failure_seen
                ),
            )
            continue

        if (
            v28
            and not payload_done_seen
            and body.startswith(_V28_STAGE0_PAYLOAD_COMPLETION_PREFIXES)
        ):
            raise Stage0PayloadCompletionError("payload-exit", "order")

        if payload_done_seen and v26:
            raise _nas_auto_register_order_error(
                nas_auto_register_order_projection,
                "post-payload",
                ErrorCode.PAYLOAD_DONE_DUPLICATE,
            )

        if ims_link_liveness_terminal_pending and not body.startswith(
            b"nas_auto_register phase=slot "
        ):
            raise ReduceError(ErrorCode.IMS_LINK_LIVENESS_ORDER)

        if ims_wds_second_start_terminal_pending and not body.startswith(
            (
                b"nas_auto_register phase=slot ",
                b"nas_auto_register phase=invalid ",
            )
        ):
            raise _ims_wds_second_start_order_error(
                ims_wds_second_start_order_projection,
                "post-terminal-slot",
                "next-parent-record",
            )

        if (
            v29
            and nas_owner_lifetime_state == "cutoff-terminal"
            and not body.startswith(b"nas_auto_register phase=cutoff ")
        ):
            raise ReduceError(ErrorCode.NAS_OWNER_LIFETIME_ORDER)

        if (
            v29
            and nas_owner_lifetime_release_pending
            and not body.startswith(b"nas_owner_lifetime ")
        ):
            raise ReduceError(ErrorCode.NAS_OWNER_LIFETIME_ORDER)

        if voice_dial_gate_pending and not body.startswith(
            b"nas_auto_register_continuity phase=entry "
        ):
            raise _nas_auto_register_continuity_order_error(
                nas_auto_register_continuity_order_projection,
                "voice-gate-to-continuity-entry",
            )

        if voice_dial_gate_required and not body.startswith(
            b"voice_dial_gate "
        ):
            raise _nas_auto_register_continuity_order_error(
                nas_auto_register_continuity_order_projection,
                "cutoff-to-voice-gate",
            )

        if nas_owner_lifetime_post_release_expected is not None:
            expected_prefixes = {
                "readiness-slot-0": (
                    b"nas_auto_register_readiness phase=slot "
                    b"strategy=reserve-nas-tail-24 slot=0 ",
                    b"nas_auto_register_readiness phase=invalid "
                    b"strategy=reserve-nas-tail-24 slot=0 ",
                    b"nas_auto_register_readiness phase=invalid "
                    b"strategy=reserve-nas-tail-24 slot=-1 ",
                ),
                "readiness-slot-1": (
                    b"nas_auto_register_readiness phase=slot "
                    b"strategy=reserve-nas-tail-24 slot=1 ",
                    b"nas_auto_register_readiness phase=invalid "
                    b"strategy=reserve-nas-tail-24 slot=1 ",
                ),
                "readiness-terminal": (
                    b"nas_auto_register_readiness phase=terminal "
                    b"strategy=reserve-nas-tail-24 ",
                    b"nas_auto_register_readiness phase=invalid "
                    b"strategy=reserve-nas-tail-24 slot=2 ",
                ),
                "terminal-cellular": (
                    b"qmi_cellular_done ",
                    V29_CELLULAR_DONE_INVALID_MARKER_PREFIX,
                ),
                "marker-cellular": (b"qmi_cellular_done ",),
            }.get(nas_owner_lifetime_post_release_expected)
            if expected_prefixes is None or not body.startswith(
                expected_prefixes
            ):
                raise ReduceError(ErrorCode.NAS_OWNER_LIFETIME_ORDER)

        if (
            ims_link_liveness_wds_invalid is not None
            and not body.startswith(b"ims_link_liveness phase=invalid ")
        ):
            raise ReduceError(ErrorCode.IMS_LINK_LIVENESS_ORDER)

        if (
            nas_owner_lifetime_wds_invalid is not None
            and not body.startswith(b"nas_owner_lifetime phase=invalid ")
        ):
            raise ReduceError(ErrorCode.NAS_OWNER_LIFETIME_ORDER)

        if (
            ims_wds_second_start_wds_invalid is not None
            and not body.startswith(b"ims_wds_second_start phase=invalid ")
        ):
            raise _ims_wds_second_start_order_error(
                ims_wds_second_start_order_projection,
                "wds-predecessor",
                "invalid-adjacency",
            )

        if (
            v30
            and action_state == "active"
            and action_slots == 5
            and ims_wds_second_start_state == "before"
            and ims_wds_second_start_wds_invalid is None
            and not body.startswith(
                (
                    b"ims_wds_second_start phase=terminal ",
                    b"ims_wds_second_start phase=invalid ",
                    b"ims_wds result=connection-continuity-invalid "
                    b"phase=ims-wds-second-start ",
                    b"nas_auto_register phase=invalid ",
                )
            )
        ):
            raise _ims_wds_second_start_order_error(
                ims_wds_second_start_order_projection,
                "action-await",
                "unexpected-parent-record",
            )

        if (
            v29
            and action_state == "active"
            and action_slots == 7
            and nas_owner_lifetime_state == "before"
            and nas_owner_lifetime_wds_invalid is None
            and not body.startswith(
                (
                    b"nas_owner_lifetime phase=cutoff-terminal ",
                    b"nas_owner_lifetime phase=invalid ",
                    b"ims_wds result=connection-continuity-invalid "
                    b"phase=nas-owner-lifetime ",
                    b"nas_auto_register phase=invalid ",
                )
            )
        ):
            raise ReduceError(ErrorCode.NAS_OWNER_LIFETIME_ORDER)

        # The action failure is retained until the producer's exact common
        # no-dial gate, joined cellular marker/done pair, payload completion,
        # and EOF have all arrived.  Do not let an otherwise ignored producer
        # line enter a structured receipt through this held path.
        if v26 and ims_link_liveness_state == "invalid":
            if not ims_link_liveness_invalid_voice_gate_seen:
                if body != V26_INVALID_VOICE_DIAL_GATE:
                    raise ReduceError(ErrorCode.IMS_LINK_LIVENESS_ORDER)
                ims_link_liveness_invalid_voice_gate_seen = True
                continue
            if (
                not cellular_invalid_marker_seen
                and not body.startswith(b"nas_auto_register_cellular_done ")
            ):
                raise ReduceError(ErrorCode.IMS_LINK_LIVENESS_ORDER)
            if (
                ims_link_liveness_invalid_done
            ):
                if not ims_link_liveness_invalid_buffered_result_seen:
                    if body != V26_INVALID_BUFFERED_RESULT:
                        raise ReduceError(ErrorCode.IMS_LINK_LIVENESS_ORDER)
                    ims_link_liveness_invalid_buffered_result_seen = True
                    continue
                if not ims_link_liveness_invalid_wlan0_absent_seen:
                    if body != V26_INVALID_WLAN0_ABSENT:
                        raise ReduceError(ErrorCode.IMS_LINK_LIVENESS_ORDER)
                    ims_link_liveness_invalid_wlan0_absent_seen = True
                    continue
                if not payload_done_seen and not body.startswith(
                    b"EXPOSE payload event=payload_done"
                ):
                    raise ReduceError(ErrorCode.IMS_LINK_LIVENESS_ORDER)

        # Owner failures are retained through the exact native/wrapper/PID1
        # completion chain.  Cutoff failures alone precede the already-fixed
        # no-dial gate; release failures occur after that gate and therefore
        # proceed directly to the delayed marker/done pair.
        if v29 and nas_owner_lifetime_state == "invalid":
            if not nas_owner_lifetime_invalid_voice_gate_seen:
                if body != V26_INVALID_VOICE_DIAL_GATE:
                    raise ReduceError(ErrorCode.NAS_OWNER_LIFETIME_ORDER)
                nas_owner_lifetime_invalid_voice_gate_seen = True
                continue
            if (
                not cellular_invalid_marker_seen
                and not body.startswith(b"nas_auto_register_cellular_done ")
            ):
                raise ReduceError(ErrorCode.NAS_OWNER_LIFETIME_ORDER)
            if nas_owner_lifetime_invalid_done:
                if not nas_owner_lifetime_invalid_buffered_result_seen:
                    if body != V26_INVALID_BUFFERED_RESULT:
                        raise ReduceError(ErrorCode.NAS_OWNER_LIFETIME_ORDER)
                    nas_owner_lifetime_invalid_buffered_result_seen = True
                    continue
                if not nas_owner_lifetime_invalid_wlan0_absent_seen:
                    if body != V26_INVALID_WLAN0_ABSENT:
                        raise ReduceError(ErrorCode.NAS_OWNER_LIFETIME_ORDER)
                    nas_owner_lifetime_invalid_wlan0_absent_seen = True
                    continue
                if not payload_done_seen and not body.startswith(
                    b"EXPOSE payload event=payload_done"
                ):
                    raise ReduceError(ErrorCode.NAS_OWNER_LIFETIME_ORDER)

        # A failed second Start is held through the exact no-dial, marker/done,
        # wrapper, PID1-tail, and EOF chain.  Valid syshealth child records have
        # already been consumed above and cannot discharge this parent order.
        if v30 and ims_wds_second_start_state == "invalid":
            if not ims_wds_second_start_invalid_voice_gate_seen:
                if body != V26_INVALID_VOICE_DIAL_GATE:
                    raise _ims_wds_second_start_order_error(
                        ims_wds_second_start_order_projection,
                        "invalid-tail",
                        "voice-gate",
                    )
                ims_wds_second_start_invalid_voice_gate_seen = True
                continue
            if (
                not cellular_invalid_marker_seen
                and not body.startswith(b"nas_auto_register_cellular_done ")
            ):
                raise _ims_wds_second_start_order_error(
                    ims_wds_second_start_order_projection,
                    "invalid-tail",
                    "marker-order",
                )
            if ims_wds_second_start_invalid_done:
                if not ims_wds_second_start_invalid_buffered_result_seen:
                    if body != V26_INVALID_BUFFERED_RESULT:
                        raise _ims_wds_second_start_order_error(
                            ims_wds_second_start_order_projection,
                            "invalid-tail",
                            "buffered-result",
                        )
                    ims_wds_second_start_invalid_buffered_result_seen = True
                    continue
                if (
                    v35
                    and not ims_wds_second_start_invalid_failed_wait_marker_seen
                ):
                    if body != V35_INVALID_WAIT_COMMAND_FAILED:
                        raise _v35_ims_wds_second_start_order_error(
                            post_qmi_cellular_failed_wait_tail_projection,
                            "invalid-tail",
                            "failed-wait-marker",
                        )
                    ims_wds_second_start_invalid_failed_wait_marker_seen = True
                    continue
                if not ims_wds_second_start_invalid_wlan0_optional_stat_seen:
                    optional_stat_valid = (
                        _v32_post_qmi_wlan0_optional_stat_valid(body)
                        if v32
                        else body == V26_INVALID_WLAN0_ABSENT
                    )
                    if not optional_stat_valid:
                        raise _ims_wds_second_start_order_error(
                            ims_wds_second_start_order_projection,
                            "invalid-tail",
                            "wlan0-absence",
                        )
                    ims_wds_second_start_invalid_wlan0_optional_stat_seen = True
                    continue
                if not payload_done_seen and not body.startswith(
                    b"EXPOSE payload event=payload_done"
                ):
                    raise _ims_wds_second_start_order_error(
                        ims_wds_second_start_order_projection,
                        "invalid-tail",
                        "payload-done",
                    )

        if (
            pending_cellular_invalid_fields is not None
            and pending_cellular_fields is None
            and not body.startswith(b"qmi_cellular_done ")
        ):
            raise _nas_auto_register_order_error(
                nas_auto_register_order_projection,
                "cellular-invalid-marker-adjacency",
                ErrorCode.CELLULAR_DONE_ORDER,
            )
        if pending_cellular_fields is not None and not body.startswith(
            b"qmi_call_done "
        ):
            raise _nas_auto_register_order_error(
                nas_auto_register_order_projection,
                "cellular-done-adjacency",
                ErrorCode.CALL_DONE_ORDER,
            )

        if (
            continuity_wds is not None
            and not final_invalid_seen
            and not body.startswith(
                b"ims_final_observation phase=invalid "
            )
        ):
            raise _nas_auto_register_continuity_order_error(
                nas_auto_register_continuity_order_projection,
                "final-wds-to-final-invalid",
            )

        if action_entry_wds is not None and not body.startswith(
            b"nas_auto_register phase=invalid "
        ):
            raise _nas_auto_register_order_error(
                nas_auto_register_order_projection,
                "action-entry-wds-adjacency",
            )

        if body.startswith(b"legacy_nas_terminal "):
            raise _nas_auto_register_order_error(
                nas_auto_register_order_projection,
                "legacy-terminal-forbidden",
                ErrorCode.LEGACY_NAS_TERMINAL_ORDER,
            )

        if body.startswith(
            b"ims_wds result=connection-continuity-invalid "
            b"phase=nas-auto-register-liveness "
        ):
            if (
                not v26
                or ims_link_liveness_state != "before"
                or ims_link_liveness_wds_invalid is not None
                or action_state != "active"
                or action_slots != 4
                or continuity_state != "before-entry"
                or previous_ims_link_liveness_predecessor != "slot-idle"
            ):
                raise ReduceError(ErrorCode.IMS_LINK_LIVENESS_ORDER)
            ims_link_liveness_wds_invalid = (
                _parse_v26_ims_link_liveness_wds_invalid(body)
            )
            ims_link_liveness_predecessor = "wds"
            continue

        if body.startswith(b"ims_link_liveness phase=terminal "):
            if (
                not v26
                or ims_link_liveness_strategy is None
                or ims_link_liveness_state != "before"
                or action_state != "active"
                or action_slots != 4
                or previous_ims_link_liveness_predecessor != "slot-idle"
            ):
                raise ReduceError(ErrorCode.IMS_LINK_LIVENESS_ORDER)
            fields = _parse_v26_ims_link_liveness_terminal(
                body, ims_link_liveness_strategy
            )
            ims_link_liveness_state = "terminal"
            ims_link_liveness_terminal_pending = True
            projection.update(
                {
                    "ims_link_liveness_terminal": 1,
                    "ims_link_liveness_slot": int(fields["slot"]),
                    "ims_link_liveness_deadline_met": int(
                        fields["deadline_met"]
                    ),
                    "ims_link_liveness_entry_wds_drains": int(
                        fields["entry_wds_drains"]
                    ),
                    "ims_link_liveness_packets_reserved": int(
                        fields["packet_reserved"]
                    ),
                    "ims_link_liveness_packets_sent": int(
                        fields["packet_sent"]
                    ),
                    "ims_link_liveness_send_successes": int(
                        fields["send_successes"]
                    ),
                }
            )
            continue

        if body.startswith(b"ims_link_liveness phase=invalid "):
            if (
                not v26
                or ims_link_liveness_strategy is None
                or ims_link_liveness_state != "before"
                or ims_link_liveness_invalid_fields is not None
                or continuity_state != "before-entry"
            ):
                raise ReduceError(ErrorCode.IMS_LINK_LIVENESS_ORDER)
            fields = _parse_v26_ims_link_liveness_invalid(
                body, ims_link_liveness_strategy
            )
            invalid = dict(fields)
            boundary = invalid["boundary"]
            check = invalid["failed_check"]
            expected_wds = {
                "entry-wds-drain": "infrastructure",
                "entry-wds-continuity": "semantic",
            }.get(str(check))
            if (
                (boundary == "prepare" and (
                    action_state != "active" or action_slots != 0
                ))
                or (boundary == "slot-idle" and (
                    action_state != "active" or action_slots != 4
                ))
                or previous_ims_link_liveness_predecessor
                != (
                    "prepare"
                    if boundary == "prepare"
                    else "wds" if expected_wds is not None else "slot-idle"
                )
                or ims_link_liveness_wds_invalid != expected_wds
            ):
                raise ReduceError(ErrorCode.IMS_LINK_LIVENESS_ORDER)
            ims_link_liveness_wds_invalid = None
            ims_link_liveness_state = "invalid"
            ims_link_liveness_invalid_fields = fields
            _require_v19_upstream_success(
                transformed,
                nas_auto_register_order_projection=(
                    nas_auto_register_order_projection
                ),
            )
            continue

        if body.startswith(b"ims_link_liveness "):
            raise ReduceError(ErrorCode.IMS_LINK_LIVENESS_SHAPE)

        if body.startswith(
            b"ims_wds result=connection-continuity-invalid "
            b"phase=ims-wds-second-start "
        ):
            if (
                not v30
                or ims_wds_second_start_state != "before"
                or ims_wds_second_start_wds_invalid is not None
                or action_state != "active"
                or action_slots != 5
                or continuity_state != "before-entry"
                or ims_link_liveness_state != "terminal"
                or nas_owner_lifetime_state != "before"
            ):
                raise _ims_wds_second_start_order_error(
                    ims_wds_second_start_order_projection,
                    "wds-predecessor",
                    "producer-state",
                )
            ims_wds_second_start_wds_invalid = (
                _parse_v30_ims_wds_second_start_wds_invalid(
                    body, ims_wds_second_start_order_projection
                )
            )
            continue

        if body.startswith(b"ims_wds_second_start phase=terminal "):
            if (
                not v30
                or ims_wds_second_start_strategy is None
                or ims_wds_second_start_state != "before"
                or action_state != "active"
                or action_slots != 5
                or continuity_state != "before-entry"
                or ims_link_liveness_state != "terminal"
                or nas_owner_lifetime_state != "before"
                or ims_wds_second_start_wds_invalid is not None
            ):
                raise _ims_wds_second_start_order_error(
                    ims_wds_second_start_order_projection,
                    "action-terminal",
                    "producer-state",
                )
            fields = _parse_v30_ims_wds_second_start_terminal(
                body,
                ims_wds_second_start_strategy,
                ims_wds_second_start_order_projection,
            )
            ims_wds_second_start_state = "terminal"
            ims_wds_second_start_terminal_pending = True
            projection.update(
                {
                    "ims_wds_second_start_terminal": 1,
                    "ims_wds_second_start_deadline_met": int(
                        fields["deadline_met"]
                    ),
                    "ims_wds_second_start_wds_drains": int(
                        fields["wds_drains"]
                    ),
                    "ims_wds_second_start_transactions_reserved": int(
                        fields["transactions_reserved"]
                    ),
                    "ims_wds_second_start_requests_sent": int(
                        fields["requests_sent"]
                    ),
                    "ims_wds_second_start_response_successes": int(
                        fields["response_successes"]
                    ),
                    "ims_wds_second_start_accepted": int(fields["accepted"]),
                }
            )
            continue

        if body.startswith(b"ims_wds_second_start phase=invalid "):
            if (
                not v30
                or ims_wds_second_start_strategy is None
                or ims_wds_second_start_state != "before"
                or ims_wds_second_start_invalid_fields is not None
                or action_state != "active"
                or action_slots != 5
                or continuity_state != "before-entry"
                or ims_link_liveness_state != "terminal"
                or nas_owner_lifetime_state != "before"
            ):
                raise _ims_wds_second_start_order_error(
                    ims_wds_second_start_order_projection,
                    "action-invalid",
                    "producer-state",
                )
            fields = (
                _parse_v36_ims_wds_second_start_invalid(
                    body,
                    ims_wds_second_start_strategy,
                    ims_wds_second_start_order_projection,
                )
                if v36
                else _parse_v30_ims_wds_second_start_invalid(
                    body,
                    ims_wds_second_start_strategy,
                    ims_wds_second_start_order_projection,
                )
            )
            invalid = dict(fields)
            failed_check = str(invalid["failed_check"])
            expected_wds = {
                "entry-wds-drain": "infrastructure",
                "entry-wds-continuity": "semantic",
                "action-window-continuity": "semantic",
                "exit-wds-drain": "infrastructure",
                "exit-wds-continuity": "semantic",
            }.get(failed_check)
            predecessor_boundary = (
                ims_wds_second_start_wds_invalid[1]
                if ims_wds_second_start_wds_invalid is not None
                else None
            )
            if (
                (
                    ims_wds_second_start_wds_invalid[0]
                    if ims_wds_second_start_wds_invalid is not None
                    else None
                )
                != expected_wds
                or (
                    expected_wds is not None
                    and predecessor_boundary != invalid["boundary"]
                )
            ):
                raise _ims_wds_second_start_order_error(
                    ims_wds_second_start_order_projection,
                    "action-invalid",
                    "predecessor-relation",
                )
            ims_wds_second_start_wds_invalid = None
            ims_wds_second_start_state = "invalid"
            ims_wds_second_start_invalid_fields = fields
            _require_v19_upstream_success(
                transformed,
                nas_auto_register_order_projection=(
                    nas_auto_register_order_projection
                ),
            )
            continue

        if body.startswith(b"ims_wds_second_start "):
            raise ReduceError(ErrorCode.IMS_WDS_SECOND_START_SHAPE)

        if body.startswith(
            b"ims_wds result=connection-continuity-invalid "
            b"phase=nas-owner-lifetime "
        ):
            if (
                not v29
                or nas_owner_lifetime_state != "before"
                or nas_owner_lifetime_wds_invalid is not None
                or action_state != "active"
                or action_slots != 7
                or continuity_state != "before-entry"
                or ims_link_liveness_state != "terminal"
                or (v30 and ims_wds_second_start_state != "terminal")
                or v29_syshealth_parent_state == "before"
            ):
                raise ReduceError(ErrorCode.NAS_OWNER_LIFETIME_ORDER)
            nas_owner_lifetime_wds_invalid = (
                _parse_v29_nas_owner_lifetime_wds_invalid(body)
            )
            continue

        if body.startswith(b"nas_owner_lifetime phase=cutoff-terminal "):
            if (
                not v29
                or nas_owner_lifetime_strategy is None
                or nas_owner_lifetime_state != "before"
                or action_state != "active"
                or action_slots != 7
                or continuity_state != "before-entry"
                or ims_link_liveness_state != "terminal"
                or (v30 and ims_wds_second_start_state != "terminal")
                or v29_syshealth_parent_state == "before"
            ):
                raise ReduceError(ErrorCode.NAS_OWNER_LIFETIME_ORDER)
            fields = _parse_v29_nas_owner_lifetime_cutoff_terminal(
                body, nas_owner_lifetime_strategy, v30=v30
            )
            nas_owner_lifetime_cutoff_fields = fields
            nas_owner_lifetime_state = "cutoff-terminal"
            projection.update(
                {
                    "nas_owner_lifetime_cutoff_terminal": 1,
                    "nas_owner_lifetime_deadline_met": int(
                        fields["deadline_met"]
                    ),
                    "nas_owner_lifetime_entry_wds_drains": int(
                        fields["entry_wds_drains"]
                    ),
                    "nas_owner_lifetime_owner_closed_at_cutoff": int(
                        fields["owner_closed_at_cutoff"]
                    ),
                    "nas_owner_lifetime_owner_retained_at_cutoff": int(
                        fields["owner_retained_at_cutoff"]
                    ),
                }
            )
            continue

        if body.startswith(b"nas_owner_lifetime phase=continuity-release "):
            if (
                not v29
                or nas_owner_lifetime_strategy is None
                or not nas_owner_lifetime_release_pending
                or nas_owner_lifetime_state != "cutoff"
                or continuity_state != "terminal"
                or continuity is None
            ):
                raise ReduceError(ErrorCode.NAS_OWNER_LIFETIME_ORDER)
            fields = _parse_v29_nas_owner_lifetime_continuity_release(
                body, nas_owner_lifetime_strategy
            )
            nas_owner_lifetime_release_fields = fields
            nas_owner_lifetime_state = "released"
            nas_owner_lifetime_release_pending = False
            nas_owner_lifetime_post_release_expected = (
                "readiness-slot-0"
                if continuity["result"] == "survived"
                else "terminal-cellular"
            )
            projection.update(
                {
                    "nas_owner_lifetime_owner_released_after_continuity": int(
                        fields["owner_released_after_continuity"]
                    ),
                    "nas_owner_lifetime_total_close_calls": int(
                        fields["total_close_calls"]
                    ),
                }
            )
            if pending_continuity_invalid_error is not None:
                raise pending_continuity_invalid_error
            continue

        if body.startswith(b"nas_owner_lifetime phase=invalid "):
            if (
                not v29
                or nas_owner_lifetime_strategy is None
                or nas_owner_lifetime_invalid_fields is not None
            ):
                raise ReduceError(ErrorCode.NAS_OWNER_LIFETIME_ORDER)
            fields = _parse_v29_nas_owner_lifetime_invalid(
                body, nas_owner_lifetime_strategy, v30=v30
            )
            invalid = dict(fields)
            boundary = str(invalid["boundary"])
            failed_check = str(invalid["failed_check"])
            expected_wds = {
                "entry-wds-drain": "infrastructure",
                "entry-wds-continuity": "semantic",
            }.get(failed_check)
            cutoff_reachable = (
                boundary == "cutoff-action"
                and nas_owner_lifetime_state == "before"
                and action_state == "active"
                and action_slots == 7
                and continuity_state == "before-entry"
                and continuity is None
                and not nas_owner_lifetime_release_pending
                and (not v30 or ims_wds_second_start_state == "terminal")
                and v29_syshealth_parent_state != "before"
            )
            release_reachable = (
                boundary == "continuity-release"
                and nas_owner_lifetime_state == "cutoff"
                and action_state == "cutoff"
                and continuity_state == "terminal"
                and continuity is not None
                and nas_owner_lifetime_release_pending
                and nas_owner_lifetime_voice_gate_seen
                and not voice_dial_gate_pending
            )
            if (
                not (cutoff_reachable or release_reachable)
                or nas_owner_lifetime_wds_invalid != expected_wds
            ):
                raise ReduceError(ErrorCode.NAS_OWNER_LIFETIME_ORDER)
            nas_owner_lifetime_wds_invalid = None
            nas_owner_lifetime_state = "invalid"
            nas_owner_lifetime_release_pending = False
            nas_owner_lifetime_invalid_fields = fields
            nas_owner_lifetime_invalid_voice_gate_seen = (
                boundary == "continuity-release"
                and nas_owner_lifetime_voice_gate_seen
                and not voice_dial_gate_pending
            )
            if cutoff_reachable:
                _require_v19_upstream_success(
                    transformed,
                    nas_auto_register_order_projection=(
                        nas_auto_register_order_projection
                    ),
                )
            continue

        if body.startswith(b"nas_owner_lifetime "):
            raise ReduceError(ErrorCode.NAS_OWNER_LIFETIME_SHAPE)

        if body.startswith(b"nas_auto_register_cellular_done "):
            fields = (
                _parse_v30_cellular_done_invalid_marker(body)
                if v30
                else _parse_v29_cellular_done_invalid_marker(body)
                if v29
                else _parse_v26_cellular_done_invalid_marker(body)
                if v26
                else _parse_v25_cellular_done_invalid_marker(body)
            )
            if (
                cellular_invalid_marker_seen
                or pending_cellular_invalid_fields is not None
                or pending_cellular_fields is not None
                or cellular_done_seen
                or call_done_seen
                or not (
                    _v30_cellular_done_marker_matches_fsm(
                        fields,
                        nas_strategy,
                        action_state,
                        action_slots,
                        continuity_state,
                        continuity,
                        readiness_slots,
                        readiness_terminal,
                        legacy_one,
                        ims_link_liveness_state,
                        ims_link_liveness_invalid_fields,
                        nas_owner_lifetime_state,
                        nas_owner_lifetime_invalid_fields,
                        ims_wds_second_start_state,
                        ims_wds_second_start_invalid_fields,
                    )
                    if v30
                    else _v29_cellular_done_marker_matches_fsm(
                        fields,
                        nas_strategy,
                        action_state,
                        action_slots,
                        continuity_state,
                        continuity,
                        readiness_slots,
                        readiness_terminal,
                        legacy_one,
                        ims_link_liveness_state,
                        ims_link_liveness_invalid_fields,
                        nas_owner_lifetime_state,
                        nas_owner_lifetime_invalid_fields,
                    )
                    if v29
                    else _v26_cellular_done_marker_matches_fsm(
                        fields,
                        nas_strategy,
                        action_state,
                        action_slots,
                        continuity_state,
                        continuity,
                        readiness_slots,
                        readiness_terminal,
                        legacy_one,
                        ims_link_liveness_state,
                        ims_link_liveness_invalid_fields,
                    )
                    if v26
                    else _v25_cellular_done_marker_matches_fsm(
                        fields,
                        nas_strategy,
                        action_state,
                        action_slots,
                        continuity_state,
                        continuity,
                        readiness_slots,
                        readiness_terminal,
                        legacy_one,
                    )
                )
            ):
                raise _nas_auto_register_order_error(
                    nas_auto_register_order_projection,
                    "cellular-invalid-marker-state",
                )
            if v29:
                marker = dict(fields)
                fixed_failure = str(marker["cellular_fixed_failure"])
                failed_gate = str(marker["failed_gate"])
                if (
                    v29_syshealth_parent_state in {"before", "fork-failed"}
                    or (
                        failed_gate == "cellular-fixed"
                        and (
                            fixed_failure != "syshealth"
                            or v29_syshealth_child_state == "done"
                        )
                    )
                ):
                    raise ReduceError(ErrorCode.NAS_OWNER_LIFETIME_ORDER)
                if nas_owner_lifetime_post_release_expected is not None:
                    if (
                        nas_owner_lifetime_post_release_expected
                        != "terminal-cellular"
                    ):
                        raise ReduceError(ErrorCode.NAS_OWNER_LIFETIME_ORDER)
                    nas_owner_lifetime_post_release_expected = (
                        "marker-cellular"
                    )
                v29_syshealth_reaped = True
            cellular_invalid_marker_seen = True
            pending_cellular_invalid_fields = fields
            continue

        if body.startswith(b"imsa_pre_window phase=invalid "):
            if action_state != "before-prefix" or continuity_state != "before-entry":
                raise _nas_auto_register_order_error(
                    nas_auto_register_order_projection,
                    "pre-window-state",
                    ErrorCode.IMSA_PRE_WINDOW_ORDER,
                )
            private = io.BytesIO(b"".join((*transformed, body + b"\n")))
            try:
                _reduce_v18_stream(
                    private,
                    _V18_FINAL_OBSERVATION_EXPERIMENT,
                    "quiet-imsa-rx-60x1s",
                    _V18_HOST_REDUCTION_CONTRACT,
                )
            except PreWindowError:
                # PreWindowError already uses the v19-safe `strategy=` name
                # and carries neither `pre_strategy` nor legacy-NAS state.
                raise
            except ReduceError as error:
                if error.code in {
                    ErrorCode.IMSA_PRE_WINDOW_SHAPE,
                    ErrorCode.IMSA_PRE_WINDOW_ORDER,
                }:
                    raise
                raise _nas_auto_register_order_error(
                    nas_auto_register_order_projection,
                    "pre-window-adapter",
                    error.code,
                ) from error
            raise ReduceError(ErrorCode.IMSA_PRE_WINDOW_ORDER)

        if body.startswith(
            b"ims_wds result=connection-continuity-invalid "
            b"phase=nas-auto-register "
        ):
            match = IMS_WDS_NAS_AUTO_REGISTER_CONTINUITY_RE.fullmatch(body)
            if match is None:
                raise ReduceError(ErrorCode.NAS_AUTO_REGISTER_SHAPE)
            status = match.group(1).decode("ascii")
            flags = tuple(int(match.group(index)) for index in range(2, 8))
            cause = tuple(
                match.group(index).decode("ascii")
                for index in range(8, 13)
            )
            semantic = _final_continuity_has_semantic_failure(status, flags)
            state_reachable = (
                not (flags[2] and status in {"none", "connected"})
                and _continuity_cause_state_reachable(status, *cause)
            )
            infrastructure = flags[4] == 1 or flags[5] == 1
            if (
                action_state != "prefix"
                or action_entry_wds is not None
                or not state_reachable
                or not (semantic or infrastructure)
            ):
                raise ReduceError(ErrorCode.NAS_AUTO_REGISTER_SHAPE)
            action_entry_wds = (
                "infrastructure" if infrastructure else "semantic",
                flags,
                cause,
            )
            continue

        if body.startswith(b"nas_auto_register phase=prefix-terminal "):
            match = NAS_AUTO_REGISTER_PREFIX_RE.fullmatch(body)
            if match is None:
                raise ReduceError(ErrorCode.NAS_AUTO_REGISTER_SHAPE)
            if (
                action_state != "before-prefix"
                or match.group(1).decode("ascii") != nas_strategy
            ):
                raise _nas_auto_register_order_error(
                    nas_auto_register_order_projection,
                    "prefix-terminal-state",
                )
            action_indications = int(match.group(2))
            action_state = "prefix"
            projection["nas_auto_register_prefix_terminal"] = 1
            projection["nas_auto_register_common_prefix_requests"] = 5
            projection["nas_auto_register_common_prefix_responses"] = 5
            continue

        if body.startswith(b"nas_auto_register phase=entry "):
            match = NAS_AUTO_REGISTER_ENTRY_RE.fullmatch(body)
            if match is None:
                raise ReduceError(ErrorCode.NAS_AUTO_REGISTER_SHAPE)
            if (
                action_state != "prefix"
                or match.group(1).decode("ascii") != nas_strategy
                or int(match.group(2)) != action_indications
            ):
                raise _nas_auto_register_order_error(
                    nas_auto_register_order_projection,
                    "action-entry-state",
                )
            action_state = "active"
            if v26:
                ims_link_liveness_predecessor = "prepare"
            projection["nas_auto_register_entry"] = 1
            projection["nas_auto_register_entry_wds_drains"] = 1
            projection["nas_auto_register_entry_imsa_drains"] = 1
            continue

        if body.startswith(b"nas_auto_register phase=slot "):
            match = (
                NAS_AUTO_REGISTER_SLOT_V30_RE
                if v30
                else NAS_AUTO_REGISTER_SLOT_RE
            ).fullmatch(body)
            if match is None:
                raise ReduceError(ErrorCode.NAS_AUTO_REGISTER_SHAPE)
            strategy = match.group(1).decode("ascii")
            values = tuple(int(match.group(index)) for index in range(2, 13))
            (
                slot,
                sent_now,
                responses_now,
                reserved_now,
                observed_legacy_one,
                sent,
                responses,
                reserved,
                completed,
                drains,
                indications,
            ) = values
            next_transaction = int(match.group(13))
            observed_wds_transaction = (
                int(match.group(14)) if v30 else 8
            )
            expected_now = (
                contract["action_sent"]
                if slot == 0
                else contract["tail_sent_per_group"]
            )
            expected_responses_now = (
                contract["action_responses"]
                if slot == 0
                else contract["tail_responses_per_group"]
            )
            expected_reserved_now = (
                contract["action_reserved"]
                if slot == 0
                else contract["tail_reserved_per_group"]
            )
            expected_sent = (
                5 + contract["tail_sent_per_group"] * slot
            )
            expected_responses = (
                5 + contract["tail_responses_per_group"] * slot
            )
            expected_reserved = (
                1 + contract["tail_reserved_per_group"] * slot
            )
            expected_transaction = 7 + 4 * slot
            if (
                action_state != "active"
                or strategy != nas_strategy
                or slot != action_slots
                or sent_now != expected_now
                or responses_now != expected_responses_now
                or reserved_now != expected_reserved_now
                or sent != expected_sent
                or responses != expected_responses
                or reserved != expected_reserved
                or completed != slot + 1
                or drains != 2 * (slot + 1)
                or next_transaction != expected_transaction
                or observed_wds_transaction
                != (9 if v30 and slot >= 5 else 8)
                or indications < action_indications
                or (slot == 0 and observed_legacy_one != 0)
                or (
                    strategy == RESERVE_NAS_TAIL_STRATEGY
                    and observed_legacy_one != 0
                )
                or (legacy_one == 1 and observed_legacy_one != 1)
                or (
                    v26
                    and (
                        (slot < 4 and ims_link_liveness_state != "before")
                        or (slot == 4 and not ims_link_liveness_terminal_pending)
                        or (slot > 4 and ims_link_liveness_state != "terminal")
                    )
                )
                or (
                    v30
                    and (
                        (slot < 5 and ims_wds_second_start_state != "before")
                        or (
                            slot == 5
                            and not ims_wds_second_start_terminal_pending
                        )
                        or (
                            slot > 5
                            and ims_wds_second_start_state != "terminal"
                        )
                    )
                )
            ):
                raise _nas_auto_register_order_error(
                    nas_auto_register_order_projection,
                    "action-slot-state",
                )
            if slot == 4 and v26:
                ims_link_liveness_terminal_pending = False
            if slot == 5 and v30:
                ims_wds_second_start_terminal_pending = False
            action_slots += 1
            if v26 and slot == 3:
                ims_link_liveness_predecessor = "slot-idle"
            action_indications = indications
            legacy_one = observed_legacy_one
            projection["nas_auto_register_slot_records"] = action_slots
            projection["nas_auto_register_slots_completed"] = action_slots
            projection["nas_auto_register_drain_checkpoints"] = drains
            projection["nas_auto_register_action_requests"] = 0
            projection["nas_auto_register_action_responses"] = 0
            tail_groups = max(0, action_slots - 1)
            projection["nas_tail_transactions_reserved"] = reserved
            projection["nas_tail_groups"] = tail_groups
            projection["nas_tail_requests"] = (
                contract["tail_sent_per_group"] * tail_groups
            )
            projection["nas_tail_responses"] = (
                contract["tail_responses_per_group"] * tail_groups
            )
            projection["nas_auto_register_total_requests"] = sent
            projection["nas_auto_register_total_responses"] = responses
            projection["nas_auto_register_indications_consumed"] = indications
            projection["nas_legacy_registration_one"] = legacy_one
            continue

        if body.startswith(b"nas_auto_register phase=cutoff "):
            match = (
                NAS_AUTO_REGISTER_CUTOFF_V30_RE.fullmatch(body)
                if v30
                else NAS_AUTO_REGISTER_CUTOFF_V29_RE.fullmatch(body)
                if v29
                else NAS_AUTO_REGISTER_CUTOFF_RE.fullmatch(body)
            )
            if match is None:
                raise ReduceError(ErrorCode.NAS_AUTO_REGISTER_SHAPE)
            strategy = match.group(1).decode("ascii")
            if v29:
                sent, responses, reserved = 5, 5, 25
                indications = int(match.group(2))
                observed_owner_closed = int(match.group(3))
            else:
                sent, responses, reserved, indications = (
                    int(match.group(index)) for index in range(2, 6)
                )
                observed_owner_closed = 1
            owner_contract = (
                NAS_OWNER_LIFETIME_STRATEGIES.get(
                    str(nas_owner_lifetime_strategy)
                )
                if v29
                else None
            )
            if (
                action_state != "active"
                or action_slots != 7
                or strategy != nas_strategy
                or sent != contract["total_sent"]
                or responses != contract["total_responses"]
                or reserved != contract["total_reserved"]
                or indications < action_indications
                or (v26 and ims_link_liveness_state != "terminal")
                or (v30 and ims_wds_second_start_state != "terminal")
                or (
                    v29
                    and (
                        nas_owner_lifetime_state != "cutoff-terminal"
                        or nas_owner_lifetime_cutoff_fields is None
                        or owner_contract is None
                        or observed_owner_closed
                        != owner_contract["owner_closed_at_cutoff"]
                        or observed_owner_closed
                        != nas_owner_lifetime_cutoff_fields[
                            "owner_closed_at_cutoff"
                        ]
                    )
                )
            ):
                raise _nas_auto_register_order_error(
                    nas_auto_register_order_projection,
                    "action-cutoff-state",
                )
            action_indications = indications
            action_state = "cutoff"
            projection["nas_auto_register_cutoff"] = 1
            projection["nas_auto_register_window_status"] = 0
            projection["nas_auto_register_drain_checkpoints"] = 15
            projection["nas_auto_register_indications_consumed"] = indications
            projection["nas_auto_register_owner_closed"] = observed_owner_closed
            projection["nas_auto_register_final_transaction"] = 31
            if v29:
                nas_owner_lifetime_state = "cutoff"
            if nas_auto_register_order_projection is not None:
                voice_dial_gate_required = True
            transformed.append(
                b"legacy_nas_terminal phase=serving outcome=success attempts=7 "
                b"nas_serving_observation=0 nas_legacy_registration_one="
                + str(legacy_one).encode("ascii")
                + b"\n"
            )
            continue

        if body.startswith(b"nas_auto_register phase=invalid "):
            match = (
                NAS_AUTO_REGISTER_INVALID_V30_RE
                if v30
                else NAS_AUTO_REGISTER_INVALID_RE
            ).fullmatch(body)
            if match is None:
                raise ReduceError(ErrorCode.NAS_AUTO_REGISTER_SHAPE)
            strategy = match.group(1).decode("ascii")
            raw_values: tuple[int | str, ...] = (
                int(match.group(2)),
                match.group(3).decode("ascii"),
                match.group(4).decode("ascii"),
                match.group(5).decode("ascii"),
                *(int(match.group(index)) for index in range(6, 18)),
            )
            observed_wds_transaction = (
                int(match.group(18)) if v30 else 8
            )
            historical_reachable = _v19_action_invalid_reachable(
                strategy,
                action_state,
                action_slots,
                action_indications,
                legacy_one,
                raw_values,
            )
            v30_defensive_guard = (
                v30
                and _v30_defensive_nas_progress_guard_reachable(
                    action_state,
                    action_slots,
                    ims_wds_second_start_state,
                    raw_values,
                )
            )
            if (
                strategy != nas_strategy
                or not (historical_reachable or v30_defensive_guard)
                or (
                    v30
                    and not v30_defensive_guard
                    and not _v30_action_invalid_wds_cursor_reachable(
                        action_state,
                        action_slots,
                        ims_wds_second_start_state,
                        raw_values,
                        observed_wds_transaction,
                    )
                )
            ):
                raise _nas_auto_register_order_error(
                    nas_auto_register_order_projection,
                    "action-invalid-reachability",
                )
            failed_check = str(raw_values[3])
            action_status = int(raw_values[4])
            if failed_check in {"entry-wds-drain", "entry-wds-continuity"}:
                expected_kind = (
                    "semantic"
                    if failed_check == "entry-wds-continuity"
                    else "infrastructure"
                )
                if (
                    action_entry_wds is None
                    or action_entry_wds[0] != expected_kind
                    or action_status != (2 if expected_kind == "semantic" else 1)
                ):
                    raise _nas_auto_register_order_error(
                        nas_auto_register_order_projection,
                        "action-invalid-wds-relation",
                    )
            elif action_entry_wds is not None:
                raise _nas_auto_register_order_error(
                    nas_auto_register_order_projection,
                    "action-invalid-wds-unexpected",
                )
            names = (
                "strategy", "slot", "boundary", "reason", "failed_check",
                "action_window_status", "nas_requests_sent", "nas_responses",
                "nas_transactions_reserved", "nas_slots_completed",
                "nas_drain_checkpoints", "nas_indications_consumed",
                "nas_legacy_registration_one", "nas_next_transaction",
                "owner_closed", "ims_wds_drains", "imsa_drain_checkpoints",
                "ims_wds_next_transaction", "imsa_next_transaction",
            )
            values = (
                strategy,
                *raw_values,
                observed_wds_transaction,
                3,
            )
            _require_v19_upstream_success(
                transformed,
                nas_auto_register_order_projection=(
                    nas_auto_register_order_projection
                ),
            )
            raise V19ProjectionError(
                ErrorCode.NAS_AUTO_REGISTER_INVALID,
                _v19_failure_fields(names, values),
            )

        if body.startswith(b"voice_dial_gate "):
            if v34:
                failed_check = _v34_voice_gate_state_failed_check(
                    body,
                    voice_dial_gate_required,
                    voice_dial_gate_seen,
                    voice_dial_gate_pending,
                    action_state,
                    continuity_state,
                )
                if failed_check is not None:
                    raise _v34_nas_auto_register_continuity_order_error(
                        "voice-gate-state",
                        ErrorCode.NAS_AUTO_REGISTER_CONTINUITY_ORDER,
                        failed_check,
                    )
            elif (
                nas_auto_register_order_projection is None
                or body != V27_SUCCESS_VOICE_DIAL_GATE
                or not voice_dial_gate_required
                or voice_dial_gate_seen
                or voice_dial_gate_pending
                or action_state != "cutoff"
                or continuity_state != "before-entry"
            ):
                raise _nas_auto_register_continuity_order_error(
                    nas_auto_register_continuity_order_projection,
                    "voice-gate-state",
                )
            voice_dial_gate_required = False
            voice_dial_gate_seen = True
            voice_dial_gate_pending = True
            if v29:
                nas_owner_lifetime_voice_gate_seen = True
            transformed.append(body + b"\n")
            continue

        if body.startswith(b"nas_auto_register_continuity phase=entry "):
            match = (
                NAS_AUTO_REGISTER_CONTINUITY_ENTRY_V30_RE
                if v30
                else NAS_AUTO_REGISTER_CONTINUITY_ENTRY_RE
            ).fullmatch(body)
            if match is None:
                raise ReduceError(ErrorCode.NAS_AUTO_REGISTER_CONTINUITY_SHAPE)
            if (
                action_state != "cutoff"
                or continuity_state != "before-entry"
                or match.group(1).decode("ascii") != nas_strategy
                or (v29 and nas_owner_lifetime_state != "cutoff")
                or (
                    nas_auto_register_order_projection is not None
                    and (
                        not voice_dial_gate_seen
                        or not voice_dial_gate_pending
                    )
                )
            ):
                raise _nas_auto_register_continuity_order_error(
                    nas_auto_register_continuity_order_projection,
                    "continuity-entry-state",
                )
            voice_dial_gate_pending = False
            _require_v19_completed_action_prefix(
                transformed,
                legacy_one,
                nas_auto_register_order_projection,
            )
            continuity_state = "active"
            private_final_start = len(transformed)
            continue

        if body.startswith(b"ims_wds result=connection-continuity-invalid phase=final-observation "):
            parsed_wds = _v19_wds_projection(body)
            if (
                continuity_state != "active"
                or parsed_wds is None
                or continuity_wds is not None
                or final_invalid_seen
            ):
                raise _nas_auto_register_continuity_order_error(
                    nas_auto_register_continuity_order_projection,
                    "final-wds-state",
                )
            continuity_wds = parsed_wds
            transformed.append(body + b"\n")
            continue

        if body.startswith(b"ims_final_observation ") and continuity_state == "active":
            raw_body = body
            if v30:
                if raw_body.count(b"ims_wds_next_transaction=9") != 1:
                    raise ReduceError(ErrorCode.NAS_AUTO_REGISTER_CONTINUITY_SHAPE)
                body = raw_body.replace(
                    b"ims_wds_next_transaction=9",
                    b"ims_wds_next_transaction=8",
                    1,
                )
            phase_match = re.match(rb"ims_final_observation phase=([^ ]+) ", body)
            phase = phase_match.group(1) if phase_match is not None else b""
            if phase == b"entry":
                final_entry_seen = True
            elif phase == b"slot":
                if b" boundary=slot-start " in body:
                    final_slot_start_records += 1
                elif b" boundary=slot-post-subslots " in body:
                    final_slot_post_records += 1
            elif phase == b"terminal":
                final_terminal_seen = True
            elif phase == b"invalid":
                if final_invalid_seen:
                    raise _nas_auto_register_continuity_order_error(
                        nas_auto_register_continuity_order_projection,
                        "final-invalid-duplicate",
                    )
                try:
                    translated, _ = _translate_v17_final_record(
                        body, "quiet-imsa-rx-60x1s", True
                    )
                except ReduceError as error:
                    raise ReduceError(
                        ErrorCode.NAS_AUTO_REGISTER_CONTINUITY_SHAPE
                    ) from error
                invalid_match = IMSA_FINAL_INVALID_RE.fullmatch(
                    translated[:-1]
                )
                if invalid_match is None:
                    raise _nas_auto_register_continuity_order_error(
                        nas_auto_register_continuity_order_projection,
                        "final-invalid-translation",
                    )
                final_invalid_seen = True
                final_invalid_projection = {
                    "slot": int(invalid_match.group(2)),
                    "boundary": invalid_match.group(3).decode("ascii"),
                    "reason": invalid_match.group(4).decode("ascii"),
                    "failed_check": invalid_match.group(5).decode("ascii"),
                    "status": int(invalid_match.group(6)),
                    "slots": int(invalid_match.group(7)),
                    "drains": int(invalid_match.group(8)),
                    "registration_requests": int(invalid_match.group(9)),
                    "voice_requests": int(invalid_match.group(10)),
                    "wds_transaction": int(invalid_match.group(11)),
                    "final_age": invalid_match.group(12).decode("ascii"),
                }
            transformed.append(body + b"\n")
            continue

        if body.startswith(b"nas_auto_register_continuity phase=terminal "):
            match = (
                NAS_AUTO_REGISTER_CONTINUITY_TERMINAL_V30_RE
                if v30
                else NAS_AUTO_REGISTER_CONTINUITY_TERMINAL_RE
            ).fullmatch(body)
            if match is None:
                raise ReduceError(ErrorCode.NAS_AUTO_REGISTER_CONTINUITY_SHAPE)
            if (
                continuity_state != "active"
                or match.group(1).decode("ascii") != nas_strategy
            ):
                raise _nas_auto_register_continuity_order_error(
                    nas_auto_register_continuity_order_projection,
                    "continuity-terminal-state",
                )
            continuity = _v19_validate_continuity_terminal(
                match,
                continuity_wds,
                nas_auto_register_continuity_order_projection,
            )
            survived = continuity["result"] == "survived"
            if survived != final_terminal_seen or survived == final_invalid_seen:
                raise _nas_auto_register_continuity_order_error(
                    nas_auto_register_continuity_order_projection,
                    "continuity-terminal-final-kind",
                )
            if not survived and not final_invalid_seen:
                raise _nas_auto_register_continuity_order_error(
                    nas_auto_register_continuity_order_projection,
                    "continuity-terminal-final-invalid-required",
                )
            if (
                not survived
                and (
                    final_invalid_projection is None
                    or final_invalid_projection["status"] != 2
                    or final_invalid_projection["reason"] != "wds-continuity"
                )
            ):
                raise _nas_auto_register_continuity_order_error(
                    nas_auto_register_continuity_order_projection,
                    "continuity-terminal-final-invalid-relation",
                )
            continuity_state = "terminal"
            private_final_end = len(transformed)
            if v29:
                nas_owner_lifetime_release_pending = True
            continue

        if body.startswith(b"nas_auto_register_continuity phase=invalid "):
            match = (
                NAS_AUTO_REGISTER_CONTINUITY_INVALID_V30_RE
                if v30
                else NAS_AUTO_REGISTER_CONTINUITY_INVALID_RE
            ).fullmatch(body)
            if match is None:
                raise ReduceError(ErrorCode.NAS_AUTO_REGISTER_CONTINUITY_SHAPE)
            if (
                continuity_state != "active"
                or match.group(1).decode("ascii") != nas_strategy
                or not final_invalid_seen
            ):
                raise _nas_auto_register_continuity_order_error(
                    nas_auto_register_continuity_order_projection,
                    "continuity-invalid-state",
                )
            boundary = match.group(2).decode("ascii")
            slots, drains = int(match.group(3)), int(match.group(4))
            _v19_validate_continuity_invalid(
                match,
                continuity_wds,
                final_invalid_projection,
                nas_auto_register_continuity_order_projection,
            )
            if private_final_start is None:
                raise _nas_auto_register_continuity_order_error(
                    nas_auto_register_continuity_order_projection,
                    "continuity-invalid-private-start",
                )
            private = io.BytesIO(
                b"".join((*transformed, *_private_v18_done_suffix(legacy_one)))
            )
            try:
                _reduce_v18_stream(
                    private,
                    _V18_FINAL_OBSERVATION_EXPERIMENT,
                    "quiet-imsa-rx-60x1s",
                    _V18_HOST_REDUCTION_CONTRACT,
                    allow_v19_combined_final_wds_drain=True,
                )
            except (FinalObservationError, ContinuityError):
                pass
            except ReduceError as error:
                raise _nas_auto_register_continuity_order_error(
                    nas_auto_register_continuity_order_projection,
                    "continuity-invalid-private-core",
                    error.code,
                ) from error
            else:
                raise _nas_auto_register_continuity_order_error(
                    nas_auto_register_continuity_order_projection,
                    "continuity-invalid-private-unexpected-success",
                )
            names = (
                "strategy", "boundary", "result", "continuity_status",
                "final_slots_completed", "final_wds_drains", "status",
                "reconfiguration", "wrong_family", "recovered",
                "current_connected", "malformed", "drain", "cause_shape",
                "basic_end", "verbose_type", "verbose_end",
                "bearer_age_5s_bucket", "final_age_3s_bucket",
                "nas_next_transaction", "ims_wds_next_transaction",
                "imsa_next_transaction",
            )
            values = (
                nas_strategy, boundary, "infrastructure-invalid", 1, slots,
                drains, match.group(5).decode("ascii"),
                *(int(match.group(index)) for index in range(6, 12)),
                *(match.group(index).decode("ascii") for index in range(12, 18)),
                31, 9 if v30 else 8, 3,
            )
            continuity_invalid_error = V19ProjectionError(
                ErrorCode.NAS_AUTO_REGISTER_CONTINUITY_INVALID,
                _v19_failure_fields(names, values),
            )
            if v29:
                continuity = {
                    "result": "infrastructure-invalid",
                    "continuity_status": 1,
                }
                continuity_state = "terminal"
                private_final_end = len(transformed)
                pending_continuity_invalid_error = continuity_invalid_error
                nas_owner_lifetime_release_pending = True
                continue
            raise continuity_invalid_error

        if body.startswith(b"nas_auto_register_readiness phase=slot "):
            match = NAS_AUTO_REGISTER_READINESS_SLOT_RE.fullmatch(body)
            if match is None:
                raise ReduceError(ErrorCode.NAS_AUTO_REGISTER_READINESS_SHAPE)
            strategy = match.group(1).decode("ascii")
            slot = int(match.group(2))
            query = match.group(3).decode("ascii")
            registration_ready = int(match.group(4))
            voice_ready = int(match.group(5))
            completed = int(match.group(6))
            transaction = int(match.group(7))
            expected_query = "registration" if slot == 0 else "voice"
            if (
                continuity_state != "terminal"
                or continuity is None
                or continuity["result"] != "survived"
                or (v29 and nas_owner_lifetime_state != "released")
                or strategy != nas_strategy
                or slot != readiness_slots
                or query != expected_query
                or completed != slot + 1
                or transaction != slot + 4
                or (slot == 0 and voice_ready != 0)
                or (
                    slot == 1
                    and registration_ready != readiness_registration_ready
                )
            ):
                raise ReduceError(ErrorCode.NAS_AUTO_REGISTER_READINESS_ORDER)
            if v29:
                expected_parent = f"readiness-slot-{slot}"
                if (
                    nas_owner_lifetime_post_release_expected
                    != expected_parent
                ):
                    raise ReduceError(ErrorCode.NAS_OWNER_LIFETIME_ORDER)
                nas_owner_lifetime_post_release_expected = (
                    "readiness-slot-1" if slot == 0 else "readiness-terminal"
                )
            readiness_slots += 1
            readiness_registration_ready = registration_ready
            readiness_voice_ready = voice_ready
            continue

        if body.startswith(b"nas_auto_register_readiness phase=terminal "):
            match = NAS_AUTO_REGISTER_READINESS_TERMINAL_RE.fullmatch(body)
            if match is None:
                raise ReduceError(ErrorCode.NAS_AUTO_REGISTER_READINESS_SHAPE)
            if (
                continuity_state != "terminal"
                or continuity is None
                or continuity["result"] != "survived"
                or (v29 and nas_owner_lifetime_state != "released")
                or match.group(1).decode("ascii") != nas_strategy
                or readiness_slots != 2
                or int(match.group(2)) != readiness_registration_ready
                or int(match.group(3)) != readiness_voice_ready
                or readiness_terminal
            ):
                raise ReduceError(ErrorCode.NAS_AUTO_REGISTER_READINESS_ORDER)
            if (
                v29
                and nas_owner_lifetime_post_release_expected
                != "readiness-terminal"
            ):
                raise ReduceError(ErrorCode.NAS_OWNER_LIFETIME_ORDER)
            readiness_terminal = True
            if v29:
                nas_owner_lifetime_post_release_expected = "terminal-cellular"
            continue

        if body.startswith(b"nas_auto_register_readiness phase=invalid "):
            match = NAS_AUTO_REGISTER_READINESS_INVALID_RE.fullmatch(body)
            if match is None:
                raise ReduceError(ErrorCode.NAS_AUTO_REGISTER_READINESS_SHAPE)
            strategy = match.group(1).decode("ascii")
            values: tuple[int | str, ...] = (
                int(match.group(2)),
                match.group(3).decode("ascii"),
                match.group(4).decode("ascii"),
                match.group(5).decode("ascii"),
                *(int(match.group(index)) for index in range(6, 13)),
            )
            if (
                continuity_state != "terminal"
                or continuity is None
                or continuity["result"] != "survived"
                or (v29 and nas_owner_lifetime_state != "released")
                or strategy != nas_strategy
                or not _v19_readiness_invalid_reachable(
                    values,
                    readiness_slots,
                    readiness_registration_ready,
                    readiness_voice_ready,
                )
            ):
                raise ReduceError(ErrorCode.NAS_AUTO_REGISTER_READINESS_ORDER)
            names = (
                "strategy", "slot", "boundary", "reason", "failed_check",
                "readiness_status", "slots_completed",
                "registration_requests", "voice_requests",
                "response_successes", "registration_ready",
                "voice_ready_wwan", "imsa_next_transaction",
            )
            receipt_values = (strategy, *values[:4], 1, *values[4:])
            private = io.BytesIO(
                b"".join((*transformed, *_private_v18_done_suffix(legacy_one)))
            )
            try:
                _reduce_v18_stream(
                    private,
                    _V18_FINAL_OBSERVATION_EXPERIMENT,
                    "quiet-imsa-rx-60x1s",
                    _V18_HOST_REDUCTION_CONTRACT,
                )
            except ReduceError as error:
                raise ReduceError(
                    ErrorCode.NAS_AUTO_REGISTER_READINESS_ORDER
                ) from error
            raise V19ProjectionError(
                ErrorCode.NAS_AUTO_REGISTER_READINESS_INVALID,
                _v19_failure_fields(names, receipt_values),
            )

        if body.startswith(b"nas_auto_register"):
            if body.startswith(b"nas_auto_register_continuity "):
                raise ReduceError(ErrorCode.NAS_AUTO_REGISTER_CONTINUITY_SHAPE)
            if body.startswith(b"nas_auto_register_readiness "):
                raise ReduceError(ErrorCode.NAS_AUTO_REGISTER_READINESS_SHAPE)
            raise ReduceError(ErrorCode.NAS_AUTO_REGISTER_SHAPE)

        if body.startswith(b"qmi_cellular_done "):
            fields = _parse_fixed_int_record(
                body,
                b"qmi_cellular_done ",
                QMI_CELLULAR_DONE_V30_KEYS
                if v30
                else QMI_CELLULAR_DONE_V29_KEYS
                if v29
                else QMI_CELLULAR_DONE_V26_KEYS
                if v26
                else QMI_CELLULAR_DONE_V19_KEYS,
                canonical_decimal=True,
            )
            if fields is None:
                raise ReduceError(ErrorCode.CELLULAR_DONE_SHAPE)
            if (
                pending_cellular_fields is not None
                or cellular_done_seen
                or call_done_seen
            ):
                raise _nas_auto_register_order_error(
                    nas_auto_register_order_projection,
                    "cellular-done-duplicate",
                )
            if v29:
                if v29_syshealth_parent_state == "fork-failed":
                    raise ReduceError(ErrorCode.NAS_OWNER_LIFETIME_ORDER)
                if nas_owner_lifetime_post_release_expected is not None:
                    if nas_owner_lifetime_post_release_expected not in {
                        "terminal-cellular",
                        "marker-cellular",
                    }:
                        raise ReduceError(ErrorCode.NAS_OWNER_LIFETIME_ORDER)
                    nas_owner_lifetime_post_release_expected = None
                if (
                    v29_syshealth_parent_state == "before"
                    or (
                        fields["syshealth"] == 0
                        and (
                            v29_syshealth_parent_state != "launched"
                            or v29_syshealth_child_state != "done"
                        )
                    )
                    or (
                        fields["syshealth"] == 1
                        and v29_syshealth_child_state == "done"
                    )
                    or (
                        fields["syshealth"] == 1
                        and pending_cellular_invalid_fields is None
                    )
                ):
                    raise ReduceError(ErrorCode.NAS_OWNER_LIFETIME_ORDER)
                v29_syshealth_reaped = True
            if v26:
                expected_liveness_status = {
                    "before": 3,
                    "terminal": 0,
                    "invalid": (
                        int(dict(ims_link_liveness_invalid_fields)["liveness_status"])
                        if ims_link_liveness_invalid_fields is not None
                        else -1
                    ),
                }.get(ims_link_liveness_state, -1)
                if fields["ims_link_liveness_status"] != expected_liveness_status:
                    raise _nas_auto_register_order_error(
                        nas_auto_register_order_projection,
                        "cellular-liveness-done-status",
                    )
            if v29:
                expected_owner_status = {
                    "before": 3,
                    "released": 0,
                    "invalid": (
                        int(
                            dict(nas_owner_lifetime_invalid_fields)[
                                "owner_lifetime_status"
                            ]
                        )
                        if nas_owner_lifetime_invalid_fields is not None
                        else -1
                    ),
                }.get(nas_owner_lifetime_state, -1)
                if fields["nas_owner_lifetime_status"] != expected_owner_status:
                    raise ReduceError(ErrorCode.NAS_OWNER_LIFETIME_ORDER)
            if v30:
                expected_second_start_status = {
                    "before": 3,
                    "terminal": 0,
                    "invalid": (
                        int(
                            dict(ims_wds_second_start_invalid_fields)[
                                "second_start_status"
                            ]
                        )
                        if ims_wds_second_start_invalid_fields is not None
                        else -1
                    ),
                }.get(ims_wds_second_start_state, -1)
                if (
                    fields["ims_wds_second_start_status"]
                    != expected_second_start_status
                ):
                    raise _ims_wds_second_start_order_error(
                        ims_wds_second_start_order_projection,
                        "cellular-join",
                        "qmi-status",
                    )
            # qmi_call_done is the first public record that carries the PRE
            # status.  Hold this exact parsed record for one adjacent line so
            # a no-action producer path can name its first failed gate.
            pending_cellular_fields = fields
            continue

        if body.startswith(b"qmi_call_done "):
            call_fields = _parse_fixed_int_record(
                body,
                b"qmi_call_done ",
                QMI_CALL_DONE_V19_KEYS,
                (b"android_stack=false", b"target=diagnostic-none"),
                canonical_decimal=True,
            )
            if call_fields is None:
                raise ReduceError(ErrorCode.CALL_DONE_SHAPE)
            if pending_cellular_fields is None:
                raise _nas_auto_register_order_error(
                    nas_auto_register_order_projection,
                    "call-without-cellular",
                )
            cellular_invalid = (
                _v30_cellular_done_invalid_fields(
                    pending_cellular_invalid_fields,
                    nas_strategy,
                    action_state,
                    action_slots,
                    continuity_state,
                    continuity,
                    readiness_slots,
                    readiness_terminal,
                    legacy_one,
                    ims_link_liveness_state,
                    ims_link_liveness_invalid_fields,
                    nas_owner_lifetime_state,
                    nas_owner_lifetime_invalid_fields,
                    ims_wds_second_start_state,
                    ims_wds_second_start_invalid_fields,
                    pending_cellular_fields,
                    call_fields,
                    nas_auto_register_order_projection,
                    ims_wds_second_start_order_projection,
                )
                if v30
                else _v29_cellular_done_invalid_fields(
                    pending_cellular_invalid_fields,
                    nas_strategy,
                    action_state,
                    action_slots,
                    continuity_state,
                    continuity,
                    readiness_slots,
                    readiness_terminal,
                    legacy_one,
                    ims_link_liveness_state,
                    ims_link_liveness_invalid_fields,
                    nas_owner_lifetime_state,
                    nas_owner_lifetime_invalid_fields,
                    pending_cellular_fields,
                    call_fields,
                    nas_auto_register_order_projection,
                )
                if v29
                else _v26_cellular_done_invalid_fields(
                    pending_cellular_invalid_fields,
                    nas_strategy,
                    action_state,
                    action_slots,
                    continuity_state,
                    continuity,
                    readiness_slots,
                    readiness_terminal,
                    legacy_one,
                    ims_link_liveness_state,
                    ims_link_liveness_invalid_fields,
                    pending_cellular_fields,
                    call_fields,
                    nas_auto_register_order_projection,
                )
                if v26
                else _v25_cellular_done_invalid_fields(
                    pending_cellular_invalid_fields,
                    nas_strategy,
                    action_state,
                    action_slots,
                    continuity_state,
                    continuity,
                    readiness_slots,
                    readiness_terminal,
                    legacy_one,
                    pending_cellular_fields,
                    call_fields,
                    nas_auto_register_order_projection,
                )
            )
            if cellular_invalid is not None:
                if v30 and ims_wds_second_start_state == "invalid":
                    pending_cellular_invalid_fields = None
                    pending_cellular_fields = None
                    cellular_done_seen = True
                    call_done_seen = True
                    ims_wds_second_start_invalid_done = True
                    continue
                if v29 and nas_owner_lifetime_state == "invalid":
                    pending_cellular_invalid_fields = None
                    pending_cellular_fields = None
                    cellular_done_seen = True
                    call_done_seen = True
                    nas_owner_lifetime_invalid_done = True
                    continue
                if v26 and ims_link_liveness_state == "invalid":
                    pending_cellular_invalid_fields = None
                    pending_cellular_fields = None
                    cellular_done_seen = True
                    call_done_seen = True
                    ims_link_liveness_invalid_done = True
                    continue
                raise V19ProjectionError(
                    ErrorCode.CELLULAR_DONE_INVALID, cellular_invalid
                )
            pending_cellular_invalid_fields = None
            if continuity is None:
                raise _nas_auto_register_order_error(
                    nas_auto_register_order_projection,
                    "call-without-continuity",
                )
            old_cellular_fields = {
                key: value
                for key, value in pending_cellular_fields.items()
                if key
                not in {
                    "nas_action_status",
                    "nas_continuity_status",
                    "nas_readiness_status",
                    "ims_link_liveness_status",
                    "nas_owner_lifetime_status",
                    "ims_wds_second_start_status",
                }
            }
            transformed.append(
                _render_fixed_int_record(
                    b"qmi_cellular_done ",
                    QMI_CELLULAR_DONE_FIXED_KEYS,
                    old_cellular_fields,
                )
            )
            pending_cellular_fields = None
            cellular_done_seen = True
            result = str(continuity["result"])
            expected = {
                "survived": (0, 0, 4),
                "target-disconnected": (2, 2, 5),
                "non-target": (3, 2, 6),
            }[result]
            if (
                call_fields["nas_action_status"] != 0
                or call_fields["nas_continuity_status"] != expected[0]
                or call_fields["nas_readiness_status"] != expected[1]
                or call_fields["imsa_status"] != expected[2]
            ):
                raise ReduceError(ErrorCode.CALL_DONE_SHAPE)
            old_fields = {
                key: value
                for key, value in call_fields.items()
                if key
                not in {
                    "nas_action_status",
                    "nas_continuity_status",
                    "nas_readiness_status",
                }
            }
            old_fields["imsa_status"] = 4
            transformed.append(
                _render_fixed_int_record(
                    b"qmi_call_done ", QMI_CALL_DONE_V17_KEYS, old_fields,
                    (b"android_stack=false", b"target=diagnostic-none"),
                )
            )
            call_done_seen = True
            continue

        if body.startswith(b"EXPOSE payload event=payload_done"):
            v35_failed_wait_tail = (
                v35
                and ims_wds_second_start_state == "invalid"
                and ims_wds_second_start_invalid_failed_wait_marker_seen
                and ims_wds_second_start_invalid_wlan0_optional_stat_seen
            )
            expected_payload_done = (
                V35_INVALID_PAYLOAD_DONE
                if v35_failed_wait_tail
                else V19_PAYLOAD_DONE
            )
            if (
                body != expected_payload_done
                or payload_done_seen
                or not cellular_done_seen
                or not call_done_seen
            ):
                raise _nas_auto_register_continuity_order_error(
                    nas_auto_register_continuity_order_projection,
                    "payload-done-state",
                )
            transformed.append(PAYLOAD_DONE + b"\n")
            payload_done_seen = True
            ims_wds_second_start_invalid_payload_failure_seen = (
                v35_failed_wait_tail
            )
            if v28:
                stage0_payload_completion_state = "payload-exit"
            continue

        transformed.append(body + b"\n")

    if (
        v28
        and payload_done_seen
        and stage0_payload_completion_state != "terminal-eof"
    ):
        raise Stage0PayloadCompletionError(
            stage0_payload_completion_state, "order"
        )

    if v30 and ims_wds_second_start_state == "invalid":
        if (
            ims_wds_second_start_invalid_fields is None
            or not ims_wds_second_start_invalid_done
            or not ims_wds_second_start_invalid_voice_gate_seen
            or not ims_wds_second_start_invalid_buffered_result_seen
            or (
                v35
                and not ims_wds_second_start_invalid_failed_wait_marker_seen
            )
            or not ims_wds_second_start_invalid_wlan0_optional_stat_seen
            or (
                v35
                and not ims_wds_second_start_invalid_payload_failure_seen
            )
            or not cellular_invalid_marker_seen
            or not cellular_done_seen
            or not call_done_seen
            or not payload_done_seen
            or pending_cellular_invalid_fields is not None
            or pending_cellular_fields is not None
            or ims_wds_second_start_wds_invalid is not None
            or continuity_state != "before-entry"
            or continuity is not None
            or readiness_slots != 0
            or readiness_terminal
            or nas_owner_lifetime_state != "before"
        ):
            raise _ims_wds_second_start_order_error(
                ims_wds_second_start_order_projection,
                "terminal-eof",
                "incomplete",
            )
        invalid = dict(ims_wds_second_start_invalid_fields)
        if v36:
            raise V36ImsWdsSecondStartError(
                str(invalid["boundary"]),
                str(invalid["reason"]),
                str(invalid["failed_check"]),
                str(invalid["rejection_class"]),
            )
        raise ImsWdsSecondStartError(
            str(invalid["boundary"]),
            str(invalid["reason"]),
            str(invalid["failed_check"]),
        )

    if v29 and nas_owner_lifetime_state == "invalid":
        if (
            nas_owner_lifetime_invalid_fields is None
            or not nas_owner_lifetime_invalid_done
            or not nas_owner_lifetime_invalid_voice_gate_seen
            or not nas_owner_lifetime_invalid_buffered_result_seen
            or not nas_owner_lifetime_invalid_wlan0_absent_seen
            or not cellular_invalid_marker_seen
            or not cellular_done_seen
            or not call_done_seen
            or not payload_done_seen
            or pending_cellular_invalid_fields is not None
            or pending_cellular_fields is not None
            or nas_owner_lifetime_wds_invalid is not None
        ):
            raise ReduceError(ErrorCode.NAS_OWNER_LIFETIME_ORDER)
        invalid = dict(nas_owner_lifetime_invalid_fields)
        raise NasOwnerLifetimeError(
            str(invalid["boundary"]),
            str(invalid["reason"]),
            str(invalid["failed_check"]),
        )

    if v26 and ims_link_liveness_state == "invalid":
        if (
            ims_link_liveness_invalid_fields is None
            or not ims_link_liveness_invalid_done
            or not ims_link_liveness_invalid_voice_gate_seen
            or not ims_link_liveness_invalid_buffered_result_seen
            or not ims_link_liveness_invalid_wlan0_absent_seen
            or not cellular_invalid_marker_seen
            or not cellular_done_seen
            or not call_done_seen
            or not payload_done_seen
            or pending_cellular_invalid_fields is not None
            or pending_cellular_fields is not None
            or continuity_state != "before-entry"
            or continuity is not None
            or readiness_slots != 0
            or readiness_terminal
            or ims_link_liveness_wds_invalid is not None
        ):
            raise ReduceError(ErrorCode.IMS_LINK_LIVENESS_ORDER)
        raise V19ProjectionError(
            ErrorCode.IMS_LINK_LIVENESS_INVALID,
            ims_link_liveness_invalid_fields,
        )

    if v29 and nas_owner_lifetime_post_release_expected is not None:
        raise ReduceError(ErrorCode.NAS_OWNER_LIFETIME_ORDER)

    if (
        action_state != "cutoff"
        or continuity_state != "terminal"
        or continuity is None
        or private_final_start is None
        or private_final_end is None
        or not cellular_done_seen
        or not call_done_seen
        or (v26 and ims_link_liveness_state != "terminal")
        or (v29 and nas_owner_lifetime_state != "released")
        or (v30 and ims_wds_second_start_state != "terminal")
        or (v29 and not nas_owner_lifetime_voice_gate_seen)
        or nas_owner_lifetime_release_pending
        or nas_owner_lifetime_post_release_expected is not None
        or ims_link_liveness_terminal_pending
        or ims_wds_second_start_terminal_pending
        or (
            nas_auto_register_order_projection is not None
            and (
                voice_dial_gate_required
                or not voice_dial_gate_seen
                or voice_dial_gate_pending
            )
        )
        or (
            continuity["result"] == "survived"
            and (readiness_slots != 2 or not readiness_terminal)
        )
        or (
            continuity["result"] != "survived"
            and (readiness_slots != 0 or readiness_terminal)
        )
    ):
        raise _nas_auto_register_order_error(
            nas_auto_register_order_projection,
            "terminal-eof-state",
        )

    actual = io.BytesIO(b"".join(transformed))
    synthetic: io.BytesIO | None = None
    if continuity["result"] != "survived":
        synthetic = io.BytesIO(
            b"".join(
                (
                    *transformed[:private_final_start],
                    *_quiet_final_adapter_lines(),
                    *transformed[private_final_end:],
                )
            )
        )
    projection.update(
        {
            "nas_auto_register_continuity_entry": 1,
            "nas_auto_register_continuity_terminal": 1,
            "nas_auto_register_continuity_survived": int(
                continuity["result"] == "survived"
            ),
            "nas_auto_register_primary_disconnect": int(
                continuity["result"] == "target-disconnected"
            ),
            "nas_auto_register_non_target_semantic": int(
                continuity["result"] == "non-target"
            ),
            "nas_auto_register_continuity_boundary_code": CONTINUITY_BOUNDARY_CODES[
                str(continuity["boundary"])
            ],
            "nas_auto_register_continuity_status_code": CONTINUITY_STATUS_CODES[
                str(continuity["status"])
            ],
            "nas_auto_register_continuity_reconfiguration": int(
                continuity["reconfiguration"]
            ),
            "nas_auto_register_continuity_wrong_family": int(
                continuity["wrong_family"]
            ),
            "nas_auto_register_continuity_recovered": int(
                continuity["recovered"]
            ),
            "nas_auto_register_continuity_current_connected": int(
                continuity["current_connected"]
            ),
            "nas_auto_register_continuity_cause_shape_code": CONTINUITY_CAUSE_SHAPE_CODES[
                str(continuity["cause_shape"])
            ],
            "nas_auto_register_continuity_basic_end_code": CONTINUITY_BASIC_END_CODES[
                str(continuity["basic_end"])
            ],
            "nas_auto_register_continuity_verbose_type_code": CONTINUITY_VERBOSE_TYPE_CODES[
                str(continuity["verbose_type"])
            ],
            "nas_auto_register_continuity_verbose_end_code": CONTINUITY_VERBOSE_END_CODES[
                str(continuity["verbose_end"])
            ],
            "nas_auto_register_continuity_bearer_age_code": _closed_bucket_code(
                str(continuity["bearer_age"]), "24plus"
            ),
            "nas_auto_register_continuity_final_age_code": _closed_bucket_code(
                str(continuity["final_age"]), "16plus"
            ),
            "nas_auto_register_continuity_final_slots_completed": int(
                continuity["slots"]
            ),
            "nas_auto_register_continuity_final_wds_drains": int(
                continuity["drains"]
            ),
            "nas_auto_register_readiness_applicable": int(
                continuity["result"] == "survived"
            ),
            "nas_auto_register_readiness_slot_records": readiness_slots,
            "nas_auto_register_readiness_terminal": int(readiness_terminal),
            "nas_auto_register_readiness_status": (
                0 if readiness_terminal else 2
            ),
            "nas_auto_register_readiness_registration_requests": int(
                readiness_slots >= 1
            ),
            "nas_auto_register_readiness_voice_requests": int(
                readiness_slots >= 2
            ),
            "nas_auto_register_readiness_response_successes": readiness_slots,
            "nas_auto_register_registration_ready": readiness_registration_ready,
            "nas_auto_register_voice_ready_wwan": readiness_voice_ready,
            "nas_auto_register_readiness_final_transaction": (
                5 if readiness_terminal else 3
            ),
            "_v19_final_entry_seen": int(final_entry_seen),
            "_v19_final_slot_start_records": final_slot_start_records,
            "_v19_final_slot_post_records": final_slot_post_records,
        }
    )
    return actual, synthetic, projection, continuity


def _finish_v19_projection(
    actual: io.BytesIO,
    synthetic: io.BytesIO | None,
    projection: dict[str, int],
    continuity: dict[str, int | str],
    output_order: tuple[str, ...],
    nas_auto_register_continuity_order_projection: str | None = None,
) -> bytes:
    if synthetic is None:
        try:
            core = _reduce_v18_stream(
                actual,
                _V18_FINAL_OBSERVATION_EXPERIMENT,
                "quiet-imsa-rx-60x1s",
                _V18_HOST_REDUCTION_CONTRACT,
            )
        except ReduceError as error:
            raise _nas_auto_register_continuity_order_error(
                nas_auto_register_continuity_order_projection,
                "finish-actual-core",
                error.code,
            ) from error
    else:
        try:
            _reduce_v18_stream(
                actual,
                _V18_FINAL_OBSERVATION_EXPERIMENT,
                "quiet-imsa-rx-60x1s",
                _V18_HOST_REDUCTION_CONTRACT,
            )
        except ContinuityError:
            pass
        except ReduceError as error:
            raise _nas_auto_register_continuity_order_error(
                nas_auto_register_continuity_order_projection,
                "finish-observed-core",
                error.code,
            ) from error
        else:
            raise _nas_auto_register_continuity_order_error(
                nas_auto_register_continuity_order_projection,
                "finish-observed-unexpected-success",
            )
        try:
            core = _reduce_v18_stream(
                synthetic,
                _V18_FINAL_OBSERVATION_EXPERIMENT,
                "quiet-imsa-rx-60x1s",
                _V18_HOST_REDUCTION_CONTRACT,
            )
        except ReduceError as error:
            raise _nas_auto_register_continuity_order_error(
                nas_auto_register_continuity_order_projection,
                "finish-synthetic-core",
                error.code,
            ) from error
    values = {
        key: int(value)
        for key, value in (
            line.split("=", 1) for line in core.decode("ascii").splitlines()
        )
    }
    values.update(projection)
    if continuity["result"] != "survived":
        values.update(
            {
                "imsa_final_entry": projection["_v19_final_entry_seen"],
                "imsa_final_slot_start_records": projection[
                    "_v19_final_slot_start_records"
                ],
                "imsa_final_slot_post_records": projection[
                    "_v19_final_slot_post_records"
                ],
                "imsa_final_slots_completed": projection[
                    "nas_auto_register_continuity_final_slots_completed"
                ],
                "ims_wds_final_window_drains": projection[
                    "nas_auto_register_continuity_final_wds_drains"
                ],
                "imsa_final_registration_requests": 0,
                "imsa_final_voice_requests": 0,
                "imsa_final_ready_samples": 0,
                "imsa_final_window_status": 2,
                "imsa_final_completion_code": (
                    5
                    if continuity["result"] == "target-disconnected"
                    else 6
                ),
                "imsa_final_transaction_delta": 0,
                "imsa_final_terminal": 0,
            }
        )
    return "".join(
        f"{name}={values[name]}\n" for name in output_order
    ).encode("ascii")


def _reduce_v25_stream(
    source: BinaryIO,
    expected_experiment: str | None = None,
    expected_strategy: str | None = None,
    expected_host_contract: str | None = None,
    expected_cellular_done_invalid_projection: str | None = None,
) -> bytes:
    """Retain the sealed v25 adapter for private regression fixtures."""
    if expected_experiment != _V25_FINAL_OBSERVATION_EXPERIMENT:
        raise ReduceError(ErrorCode.EXPERIMENT_CONTRACT)
    if expected_strategy not in NAS_STRATEGIES:
        raise ReduceError(ErrorCode.FINAL_OBSERVATION_STRATEGY_CONTRACT)
    if expected_host_contract != HOST_REDUCTION_CONTRACT:
        raise ReduceError(ErrorCode.NAS_PRIMARY_PROJECTION_INVALID)
    if (
        expected_cellular_done_invalid_projection
        != V25_CELLULAR_DONE_INVALID_PROJECTION
    ):
        raise ReduceError(ErrorCode.CELLULAR_DONE_SHAPE)
    return _finish_v19_projection(
        *_prepare_v19_stream(source, expected_strategy), V25_OUTPUT_ORDER
    )


def _reduce_v26_stream(
    source: BinaryIO,
    expected_experiment: str | None = None,
    expected_nas_tail_strategy: str | None = None,
    expected_ims_link_liveness_strategy: str | None = None,
    expected_host_contract: str | None = None,
    expected_cellular_done_invalid_projection: str | None = None,
    expected_ims_link_liveness_projection: str | None = None,
) -> bytes:
    """Retain the sealed v26 code-only NAS-order adapter for regression."""
    if expected_experiment != _V26_FINAL_OBSERVATION_EXPERIMENT:
        raise ReduceError(ErrorCode.EXPERIMENT_CONTRACT)
    if expected_nas_tail_strategy != RESERVE_NAS_TAIL_STRATEGY:
        raise ReduceError(ErrorCode.FINAL_OBSERVATION_STRATEGY_CONTRACT)
    if expected_ims_link_liveness_strategy not in IMS_LINK_LIVENESS_STRATEGIES:
        raise ReduceError(ErrorCode.FINAL_OBSERVATION_STRATEGY_CONTRACT)
    if expected_host_contract != HOST_REDUCTION_CONTRACT:
        raise ReduceError(ErrorCode.NAS_PRIMARY_PROJECTION_INVALID)
    if (
        expected_cellular_done_invalid_projection
        != V26_CELLULAR_DONE_INVALID_PROJECTION
    ):
        raise ReduceError(ErrorCode.CELLULAR_DONE_SHAPE)
    if expected_ims_link_liveness_projection != IMS_LINK_LIVENESS_PROJECTION:
        raise ReduceError(ErrorCode.IMS_LINK_LIVENESS_SHAPE)
    return _finish_v19_projection(
        *_prepare_v19_stream(
            source,
            expected_nas_tail_strategy,
            expected_ims_link_liveness_strategy,
        ),
        V26_OUTPUT_ORDER,
    )


def _reduce_v27_stream(
    source: BinaryIO,
    expected_experiment: str | None = None,
    expected_nas_tail_strategy: str | None = None,
    expected_ims_link_liveness_strategy: str | None = None,
    expected_host_contract: str | None = None,
    expected_cellular_done_invalid_projection: str | None = None,
    expected_ims_link_liveness_projection: str | None = None,
    expected_nas_auto_register_order_projection: str | None = None,
) -> bytes:
    """Retain the sealed v27 adapter for private regression fixtures."""
    if expected_experiment != _V26_FINAL_OBSERVATION_EXPERIMENT:
        raise ReduceError(ErrorCode.EXPERIMENT_CONTRACT)
    if expected_nas_tail_strategy != RESERVE_NAS_TAIL_STRATEGY:
        raise ReduceError(ErrorCode.FINAL_OBSERVATION_STRATEGY_CONTRACT)
    if expected_ims_link_liveness_strategy not in IMS_LINK_LIVENESS_STRATEGIES:
        raise ReduceError(ErrorCode.FINAL_OBSERVATION_STRATEGY_CONTRACT)
    if expected_host_contract != HOST_REDUCTION_CONTRACT:
        raise ReduceError(ErrorCode.NAS_PRIMARY_PROJECTION_INVALID)
    if (
        expected_cellular_done_invalid_projection
        != V26_CELLULAR_DONE_INVALID_PROJECTION
    ):
        raise ReduceError(ErrorCode.CELLULAR_DONE_SHAPE)
    if expected_ims_link_liveness_projection != IMS_LINK_LIVENESS_PROJECTION:
        raise ReduceError(ErrorCode.IMS_LINK_LIVENESS_SHAPE)
    if (
        expected_nas_auto_register_order_projection
        != NAS_AUTO_REGISTER_ORDER_PROJECTION
    ):
        raise ReduceError(ErrorCode.NAS_PRIMARY_PROJECTION_INVALID)
    return _finish_v19_projection(
        *_prepare_v19_stream(
            source,
            expected_nas_tail_strategy,
            expected_ims_link_liveness_strategy,
            expected_nas_auto_register_order_projection,
        ),
        V27_OUTPUT_ORDER,
    )


def _reduce_v28_stream(
    source: BinaryIO,
    expected_experiment: str | None = None,
    expected_nas_tail_strategy: str | None = None,
    expected_ims_link_liveness_strategy: str | None = None,
    expected_host_contract: str | None = None,
    expected_cellular_done_invalid_projection: str | None = None,
    expected_ims_link_liveness_projection: str | None = None,
    expected_nas_auto_register_order_projection: str | None = None,
    expected_stage0_payload_completion_projection: str | None = None,
) -> bytes:
    """Reduce v28's v27 stream plus the exact PID1 completion tail."""
    if expected_experiment != _V26_FINAL_OBSERVATION_EXPERIMENT:
        raise ReduceError(ErrorCode.EXPERIMENT_CONTRACT)
    if expected_nas_tail_strategy != RESERVE_NAS_TAIL_STRATEGY:
        raise ReduceError(ErrorCode.FINAL_OBSERVATION_STRATEGY_CONTRACT)
    if expected_ims_link_liveness_strategy not in IMS_LINK_LIVENESS_STRATEGIES:
        raise ReduceError(ErrorCode.FINAL_OBSERVATION_STRATEGY_CONTRACT)
    if expected_host_contract != HOST_REDUCTION_CONTRACT:
        raise ReduceError(ErrorCode.NAS_PRIMARY_PROJECTION_INVALID)
    if (
        expected_cellular_done_invalid_projection
        != V26_CELLULAR_DONE_INVALID_PROJECTION
    ):
        raise ReduceError(ErrorCode.CELLULAR_DONE_SHAPE)
    if expected_ims_link_liveness_projection != IMS_LINK_LIVENESS_PROJECTION:
        raise ReduceError(ErrorCode.IMS_LINK_LIVENESS_SHAPE)
    if (
        expected_nas_auto_register_order_projection
        != NAS_AUTO_REGISTER_ORDER_PROJECTION
    ):
        raise ReduceError(ErrorCode.NAS_PRIMARY_PROJECTION_INVALID)
    if (
        expected_stage0_payload_completion_projection
        != STAGE0_PAYLOAD_COMPLETION_PROJECTION
    ):
        raise ReduceError(ErrorCode.NAS_PRIMARY_PROJECTION_INVALID)
    return _finish_v19_projection(
        *_prepare_v19_stream(
            source,
            expected_nas_tail_strategy,
            expected_ims_link_liveness_strategy,
            expected_nas_auto_register_order_projection,
            expected_stage0_payload_completion_projection,
        ),
        V28_OUTPUT_ORDER,
    )


def _reduce_v29_stream(
    source: BinaryIO,
    expected_experiment: str | None = None,
    expected_nas_tail_strategy: str | None = None,
    expected_ims_link_liveness_strategy: str | None = None,
    expected_nas_owner_lifetime_strategy: str | None = None,
    expected_host_contract: str | None = None,
    expected_cellular_done_invalid_projection: str | None = None,
    expected_ims_link_liveness_projection: str | None = None,
    expected_nas_auto_register_order_projection: str | None = None,
    expected_stage0_payload_completion_projection: str | None = None,
    expected_nas_owner_lifetime_projection: str | None = None,
) -> bytes:
    """Reduce v29's exact NAS-owner lifetime treatment and v28 envelope."""
    if expected_experiment != _V29_FINAL_OBSERVATION_EXPERIMENT:
        raise ReduceError(ErrorCode.EXPERIMENT_CONTRACT)
    if expected_nas_tail_strategy != RESERVE_NAS_TAIL_STRATEGY:
        raise ReduceError(ErrorCode.FINAL_OBSERVATION_STRATEGY_CONTRACT)
    if expected_ims_link_liveness_strategy != RESERVE_LATE_IMS_RS_STRATEGY:
        raise ReduceError(ErrorCode.FINAL_OBSERVATION_STRATEGY_CONTRACT)
    if expected_nas_owner_lifetime_strategy not in NAS_OWNER_LIFETIME_STRATEGIES:
        raise ReduceError(ErrorCode.FINAL_OBSERVATION_STRATEGY_CONTRACT)
    if expected_host_contract != HOST_REDUCTION_CONTRACT:
        raise ReduceError(ErrorCode.NAS_PRIMARY_PROJECTION_INVALID)
    if (
        expected_cellular_done_invalid_projection
        != V29_CELLULAR_DONE_INVALID_PROJECTION
    ):
        raise ReduceError(ErrorCode.CELLULAR_DONE_SHAPE)
    if expected_ims_link_liveness_projection != IMS_LINK_LIVENESS_PROJECTION:
        raise ReduceError(ErrorCode.IMS_LINK_LIVENESS_SHAPE)
    if (
        expected_nas_auto_register_order_projection
        != NAS_AUTO_REGISTER_ORDER_PROJECTION
    ):
        raise ReduceError(ErrorCode.NAS_PRIMARY_PROJECTION_INVALID)
    if (
        expected_stage0_payload_completion_projection
        != STAGE0_PAYLOAD_COMPLETION_PROJECTION
    ):
        raise ReduceError(ErrorCode.NAS_PRIMARY_PROJECTION_INVALID)
    if (
        expected_nas_owner_lifetime_projection
        != NAS_OWNER_LIFETIME_PROJECTION
    ):
        raise ReduceError(ErrorCode.NAS_PRIMARY_PROJECTION_INVALID)
    return _finish_v19_projection(
        *_prepare_v19_stream(
            source,
            expected_nas_tail_strategy,
            expected_ims_link_liveness_strategy,
            expected_nas_auto_register_order_projection,
            expected_stage0_payload_completion_projection,
            expected_nas_owner_lifetime_strategy,
            expected_nas_owner_lifetime_projection,
        ),
        V29_OUTPUT_ORDER,
    )


def reduce_stream(
    source: BinaryIO,
    expected_experiment: str | None = None,
    expected_nas_tail_strategy: str | None = None,
    expected_ims_link_liveness_strategy: str | None = None,
    expected_nas_owner_lifetime_strategy: str | None = None,
    expected_ims_wds_second_start_strategy: str | None = None,
    expected_host_contract: str | None = None,
    expected_cellular_done_invalid_projection: str | None = None,
    expected_ims_link_liveness_projection: str | None = None,
    expected_nas_auto_register_order_projection: str | None = None,
    expected_stage0_payload_completion_projection: str | None = None,
    expected_nas_owner_lifetime_projection: str | None = None,
    expected_ims_wds_second_start_projection: str | None = None,
) -> bytes:
    """Reduce v30's accepted second same-owner IMS-WDS Start axis."""
    if expected_experiment != FINAL_OBSERVATION_EXPERIMENT:
        raise ReduceError(ErrorCode.EXPERIMENT_CONTRACT)
    if expected_nas_tail_strategy != RESERVE_NAS_TAIL_STRATEGY:
        raise ReduceError(ErrorCode.FINAL_OBSERVATION_STRATEGY_CONTRACT)
    if expected_ims_link_liveness_strategy != RESERVE_LATE_IMS_RS_STRATEGY:
        raise ReduceError(ErrorCode.FINAL_OBSERVATION_STRATEGY_CONTRACT)
    if expected_nas_owner_lifetime_strategy != CLOSE_NAS_OWNER_AT_CUTOFF_STRATEGY:
        raise ReduceError(ErrorCode.FINAL_OBSERVATION_STRATEGY_CONTRACT)
    if (
        expected_ims_wds_second_start_strategy
        not in IMS_WDS_SECOND_START_STRATEGIES
    ):
        raise ReduceError(ErrorCode.FINAL_OBSERVATION_STRATEGY_CONTRACT)
    if expected_host_contract != HOST_REDUCTION_CONTRACT:
        raise ReduceError(ErrorCode.NAS_PRIMARY_PROJECTION_INVALID)
    if (
        expected_cellular_done_invalid_projection
        != CELLULAR_DONE_INVALID_PROJECTION
    ):
        raise ReduceError(ErrorCode.CELLULAR_DONE_SHAPE)
    if expected_ims_link_liveness_projection != IMS_LINK_LIVENESS_PROJECTION:
        raise ReduceError(ErrorCode.IMS_LINK_LIVENESS_SHAPE)
    if (
        expected_nas_auto_register_order_projection
        != NAS_AUTO_REGISTER_ORDER_PROJECTION
    ):
        raise ReduceError(ErrorCode.NAS_PRIMARY_PROJECTION_INVALID)
    if (
        expected_stage0_payload_completion_projection
        != STAGE0_PAYLOAD_COMPLETION_PROJECTION
    ):
        raise ReduceError(ErrorCode.NAS_PRIMARY_PROJECTION_INVALID)
    if (
        expected_nas_owner_lifetime_projection
        != NAS_OWNER_LIFETIME_PROJECTION
    ):
        raise ReduceError(ErrorCode.NAS_PRIMARY_PROJECTION_INVALID)
    if (
        expected_ims_wds_second_start_projection
        != IMS_WDS_SECOND_START_PROJECTION
    ):
        raise ReduceError(ErrorCode.NAS_PRIMARY_PROJECTION_INVALID)
    return _finish_v19_projection(
        *_prepare_v19_stream(
            source,
            expected_nas_tail_strategy,
            expected_ims_link_liveness_strategy,
            expected_nas_auto_register_order_projection,
            expected_stage0_payload_completion_projection,
            expected_nas_owner_lifetime_strategy,
            expected_nas_owner_lifetime_projection,
            expected_ims_wds_second_start_strategy,
            expected_ims_wds_second_start_projection,
        ),
        V30_OUTPUT_ORDER,
    )


def reduce_v31_stream(
    source: BinaryIO,
    expected_experiment: str | None = None,
    expected_nas_tail_strategy: str | None = None,
    expected_ims_link_liveness_strategy: str | None = None,
    expected_nas_owner_lifetime_strategy: str | None = None,
    expected_ims_wds_second_start_strategy: str | None = None,
    expected_host_contract: str | None = None,
    expected_cellular_done_invalid_projection: str | None = None,
    expected_ims_link_liveness_projection: str | None = None,
    expected_nas_auto_register_order_projection: str | None = None,
    expected_stage0_payload_completion_projection: str | None = None,
    expected_nas_owner_lifetime_projection: str | None = None,
    expected_ims_wds_second_start_projection: str | None = None,
    expected_ims_wds_second_start_order_projection: str | None = None,
) -> bytes:
    """Reduce v31's host-only closed second-Start order projection."""
    if expected_experiment != FINAL_OBSERVATION_EXPERIMENT:
        raise ReduceError(ErrorCode.EXPERIMENT_CONTRACT)
    if expected_nas_tail_strategy != RESERVE_NAS_TAIL_STRATEGY:
        raise ReduceError(ErrorCode.FINAL_OBSERVATION_STRATEGY_CONTRACT)
    if expected_ims_link_liveness_strategy != RESERVE_LATE_IMS_RS_STRATEGY:
        raise ReduceError(ErrorCode.FINAL_OBSERVATION_STRATEGY_CONTRACT)
    if expected_nas_owner_lifetime_strategy != CLOSE_NAS_OWNER_AT_CUTOFF_STRATEGY:
        raise ReduceError(ErrorCode.FINAL_OBSERVATION_STRATEGY_CONTRACT)
    if (
        expected_ims_wds_second_start_strategy
        not in IMS_WDS_SECOND_START_STRATEGIES
    ):
        raise ReduceError(ErrorCode.FINAL_OBSERVATION_STRATEGY_CONTRACT)
    if expected_host_contract != HOST_REDUCTION_CONTRACT:
        raise ReduceError(ErrorCode.NAS_PRIMARY_PROJECTION_INVALID)
    if (
        expected_cellular_done_invalid_projection
        != CELLULAR_DONE_INVALID_PROJECTION
    ):
        raise ReduceError(ErrorCode.CELLULAR_DONE_SHAPE)
    if expected_ims_link_liveness_projection != IMS_LINK_LIVENESS_PROJECTION:
        raise ReduceError(ErrorCode.IMS_LINK_LIVENESS_SHAPE)
    if (
        expected_nas_auto_register_order_projection
        != NAS_AUTO_REGISTER_ORDER_PROJECTION
    ):
        raise ReduceError(ErrorCode.NAS_PRIMARY_PROJECTION_INVALID)
    if (
        expected_stage0_payload_completion_projection
        != STAGE0_PAYLOAD_COMPLETION_PROJECTION
    ):
        raise ReduceError(ErrorCode.NAS_PRIMARY_PROJECTION_INVALID)
    if (
        expected_nas_owner_lifetime_projection
        != NAS_OWNER_LIFETIME_PROJECTION
    ):
        raise ReduceError(ErrorCode.NAS_PRIMARY_PROJECTION_INVALID)
    if (
        expected_ims_wds_second_start_projection
        != IMS_WDS_SECOND_START_PROJECTION
    ):
        raise ReduceError(ErrorCode.NAS_PRIMARY_PROJECTION_INVALID)
    if (
        expected_ims_wds_second_start_order_projection
        != IMS_WDS_SECOND_START_ORDER_PROJECTION
    ):
        raise ReduceError(ErrorCode.NAS_PRIMARY_PROJECTION_INVALID)
    return _finish_v19_projection(
        *_prepare_v19_stream(
            source,
            expected_nas_tail_strategy,
            expected_ims_link_liveness_strategy,
            expected_nas_auto_register_order_projection,
            expected_stage0_payload_completion_projection,
            expected_nas_owner_lifetime_strategy,
            expected_nas_owner_lifetime_projection,
            expected_ims_wds_second_start_strategy,
            expected_ims_wds_second_start_projection,
            expected_ims_wds_second_start_order_projection,
        ),
        V31_OUTPUT_ORDER,
    )


def reduce_v32_stream(
    source: BinaryIO,
    expected_experiment: str | None = None,
    expected_nas_tail_strategy: str | None = None,
    expected_ims_link_liveness_strategy: str | None = None,
    expected_nas_owner_lifetime_strategy: str | None = None,
    expected_ims_wds_second_start_strategy: str | None = None,
    expected_host_contract: str | None = None,
    expected_cellular_done_invalid_projection: str | None = None,
    expected_ims_link_liveness_projection: str | None = None,
    expected_nas_auto_register_order_projection: str | None = None,
    expected_stage0_payload_completion_projection: str | None = None,
    expected_nas_owner_lifetime_projection: str | None = None,
    expected_ims_wds_second_start_projection: str | None = None,
    expected_ims_wds_second_start_order_projection: str | None = None,
    expected_post_qmi_wlan0_optional_stat_projection: str | None = None,
) -> bytes:
    """Reduce v32's host-only optional-stat tail normalization."""
    if expected_experiment != FINAL_OBSERVATION_EXPERIMENT:
        raise ReduceError(ErrorCode.EXPERIMENT_CONTRACT)
    if expected_nas_tail_strategy != RESERVE_NAS_TAIL_STRATEGY:
        raise ReduceError(ErrorCode.FINAL_OBSERVATION_STRATEGY_CONTRACT)
    if expected_ims_link_liveness_strategy != RESERVE_LATE_IMS_RS_STRATEGY:
        raise ReduceError(ErrorCode.FINAL_OBSERVATION_STRATEGY_CONTRACT)
    if expected_nas_owner_lifetime_strategy != CLOSE_NAS_OWNER_AT_CUTOFF_STRATEGY:
        raise ReduceError(ErrorCode.FINAL_OBSERVATION_STRATEGY_CONTRACT)
    if (
        expected_ims_wds_second_start_strategy
        not in IMS_WDS_SECOND_START_STRATEGIES
    ):
        raise ReduceError(ErrorCode.FINAL_OBSERVATION_STRATEGY_CONTRACT)
    if expected_host_contract != HOST_REDUCTION_CONTRACT:
        raise ReduceError(ErrorCode.NAS_PRIMARY_PROJECTION_INVALID)
    if (
        expected_cellular_done_invalid_projection
        != CELLULAR_DONE_INVALID_PROJECTION
    ):
        raise ReduceError(ErrorCode.CELLULAR_DONE_SHAPE)
    if expected_ims_link_liveness_projection != IMS_LINK_LIVENESS_PROJECTION:
        raise ReduceError(ErrorCode.IMS_LINK_LIVENESS_SHAPE)
    if (
        expected_nas_auto_register_order_projection
        != NAS_AUTO_REGISTER_ORDER_PROJECTION
    ):
        raise ReduceError(ErrorCode.NAS_PRIMARY_PROJECTION_INVALID)
    if (
        expected_stage0_payload_completion_projection
        != STAGE0_PAYLOAD_COMPLETION_PROJECTION
    ):
        raise ReduceError(ErrorCode.NAS_PRIMARY_PROJECTION_INVALID)
    if (
        expected_nas_owner_lifetime_projection
        != NAS_OWNER_LIFETIME_PROJECTION
    ):
        raise ReduceError(ErrorCode.NAS_PRIMARY_PROJECTION_INVALID)
    if (
        expected_ims_wds_second_start_projection
        != IMS_WDS_SECOND_START_PROJECTION
    ):
        raise ReduceError(ErrorCode.NAS_PRIMARY_PROJECTION_INVALID)
    if (
        expected_ims_wds_second_start_order_projection
        != IMS_WDS_SECOND_START_ORDER_PROJECTION
    ):
        raise ReduceError(ErrorCode.NAS_PRIMARY_PROJECTION_INVALID)
    if (
        expected_post_qmi_wlan0_optional_stat_projection
        != POST_QMI_WLAN0_OPTIONAL_STAT_PROJECTION
    ):
        raise ReduceError(ErrorCode.NAS_PRIMARY_PROJECTION_INVALID)
    return _finish_v19_projection(
        *_prepare_v19_stream(
            source,
            expected_nas_tail_strategy,
            expected_ims_link_liveness_strategy,
            expected_nas_auto_register_order_projection,
            expected_stage0_payload_completion_projection,
            expected_nas_owner_lifetime_strategy,
            expected_nas_owner_lifetime_projection,
            expected_ims_wds_second_start_strategy,
            expected_ims_wds_second_start_projection,
            expected_ims_wds_second_start_order_projection,
            expected_post_qmi_wlan0_optional_stat_projection,
        ),
        V32_OUTPUT_ORDER,
    )


def reduce_v33_stream(
    source: BinaryIO,
    expected_experiment: str | None = None,
    expected_nas_tail_strategy: str | None = None,
    expected_ims_link_liveness_strategy: str | None = None,
    expected_nas_owner_lifetime_strategy: str | None = None,
    expected_ims_wds_second_start_strategy: str | None = None,
    expected_host_contract: str | None = None,
    expected_cellular_done_invalid_projection: str | None = None,
    expected_ims_link_liveness_projection: str | None = None,
    expected_nas_auto_register_order_projection: str | None = None,
    expected_stage0_payload_completion_projection: str | None = None,
    expected_nas_owner_lifetime_projection: str | None = None,
    expected_ims_wds_second_start_projection: str | None = None,
    expected_ims_wds_second_start_order_projection: str | None = None,
    expected_post_qmi_wlan0_optional_stat_projection: str | None = None,
    expected_nas_auto_register_continuity_order_projection: str | None = None,
) -> bytes:
    """Reduce v33's host-only closed continuity-order projection."""
    if expected_experiment != FINAL_OBSERVATION_EXPERIMENT:
        raise ReduceError(ErrorCode.EXPERIMENT_CONTRACT)
    if expected_nas_tail_strategy != RESERVE_NAS_TAIL_STRATEGY:
        raise ReduceError(ErrorCode.FINAL_OBSERVATION_STRATEGY_CONTRACT)
    if expected_ims_link_liveness_strategy != RESERVE_LATE_IMS_RS_STRATEGY:
        raise ReduceError(ErrorCode.FINAL_OBSERVATION_STRATEGY_CONTRACT)
    if expected_nas_owner_lifetime_strategy != CLOSE_NAS_OWNER_AT_CUTOFF_STRATEGY:
        raise ReduceError(ErrorCode.FINAL_OBSERVATION_STRATEGY_CONTRACT)
    if (
        expected_ims_wds_second_start_strategy
        not in IMS_WDS_SECOND_START_STRATEGIES
    ):
        raise ReduceError(ErrorCode.FINAL_OBSERVATION_STRATEGY_CONTRACT)
    if expected_host_contract != HOST_REDUCTION_CONTRACT:
        raise ReduceError(ErrorCode.NAS_PRIMARY_PROJECTION_INVALID)
    if (
        expected_cellular_done_invalid_projection
        != CELLULAR_DONE_INVALID_PROJECTION
    ):
        raise ReduceError(ErrorCode.CELLULAR_DONE_SHAPE)
    if expected_ims_link_liveness_projection != IMS_LINK_LIVENESS_PROJECTION:
        raise ReduceError(ErrorCode.IMS_LINK_LIVENESS_SHAPE)
    if (
        expected_nas_auto_register_order_projection
        != NAS_AUTO_REGISTER_ORDER_PROJECTION
    ):
        raise ReduceError(ErrorCode.NAS_PRIMARY_PROJECTION_INVALID)
    if (
        expected_stage0_payload_completion_projection
        != STAGE0_PAYLOAD_COMPLETION_PROJECTION
    ):
        raise ReduceError(ErrorCode.NAS_PRIMARY_PROJECTION_INVALID)
    if (
        expected_nas_owner_lifetime_projection
        != NAS_OWNER_LIFETIME_PROJECTION
    ):
        raise ReduceError(ErrorCode.NAS_PRIMARY_PROJECTION_INVALID)
    if (
        expected_ims_wds_second_start_projection
        != IMS_WDS_SECOND_START_PROJECTION
    ):
        raise ReduceError(ErrorCode.NAS_PRIMARY_PROJECTION_INVALID)
    if (
        expected_ims_wds_second_start_order_projection
        != IMS_WDS_SECOND_START_ORDER_PROJECTION
    ):
        raise ReduceError(ErrorCode.NAS_PRIMARY_PROJECTION_INVALID)
    if (
        expected_post_qmi_wlan0_optional_stat_projection
        != POST_QMI_WLAN0_OPTIONAL_STAT_PROJECTION
    ):
        raise ReduceError(ErrorCode.NAS_PRIMARY_PROJECTION_INVALID)
    if (
        expected_nas_auto_register_continuity_order_projection
        != NAS_AUTO_REGISTER_CONTINUITY_ORDER_PROJECTION
    ):
        raise ReduceError(ErrorCode.NAS_PRIMARY_PROJECTION_INVALID)
    return _finish_v19_projection(
        *_prepare_v19_stream(
            source,
            expected_nas_tail_strategy,
            expected_ims_link_liveness_strategy,
            expected_nas_auto_register_order_projection,
            expected_stage0_payload_completion_projection,
            expected_nas_owner_lifetime_strategy,
            expected_nas_owner_lifetime_projection,
            expected_ims_wds_second_start_strategy,
            expected_ims_wds_second_start_projection,
            expected_ims_wds_second_start_order_projection,
            expected_post_qmi_wlan0_optional_stat_projection,
            expected_nas_auto_register_continuity_order_projection,
        ),
        V33_OUTPUT_ORDER,
        expected_nas_auto_register_continuity_order_projection,
    )


def reduce_v34_stream(
    source: BinaryIO,
    expected_experiment: str | None = None,
    expected_nas_tail_strategy: str | None = None,
    expected_ims_link_liveness_strategy: str | None = None,
    expected_nas_owner_lifetime_strategy: str | None = None,
    expected_ims_wds_second_start_strategy: str | None = None,
    expected_host_contract: str | None = None,
    expected_cellular_done_invalid_projection: str | None = None,
    expected_ims_link_liveness_projection: str | None = None,
    expected_nas_auto_register_order_projection: str | None = None,
    expected_stage0_payload_completion_projection: str | None = None,
    expected_nas_owner_lifetime_projection: str | None = None,
    expected_ims_wds_second_start_projection: str | None = None,
    expected_ims_wds_second_start_order_projection: str | None = None,
    expected_post_qmi_wlan0_optional_stat_projection: str | None = None,
    expected_nas_auto_register_continuity_order_projection: str | None = None,
    expected_nas_auto_register_voice_gate_state_projection: str | None = None,
) -> bytes:
    """Reduce v34's host-only closed voice-gate-state projection."""
    if expected_experiment != FINAL_OBSERVATION_EXPERIMENT:
        raise ReduceError(ErrorCode.EXPERIMENT_CONTRACT)
    if expected_nas_tail_strategy != RESERVE_NAS_TAIL_STRATEGY:
        raise ReduceError(ErrorCode.FINAL_OBSERVATION_STRATEGY_CONTRACT)
    if expected_ims_link_liveness_strategy != RESERVE_LATE_IMS_RS_STRATEGY:
        raise ReduceError(ErrorCode.FINAL_OBSERVATION_STRATEGY_CONTRACT)
    if expected_nas_owner_lifetime_strategy != CLOSE_NAS_OWNER_AT_CUTOFF_STRATEGY:
        raise ReduceError(ErrorCode.FINAL_OBSERVATION_STRATEGY_CONTRACT)
    if (
        expected_ims_wds_second_start_strategy
        not in IMS_WDS_SECOND_START_STRATEGIES
    ):
        raise ReduceError(ErrorCode.FINAL_OBSERVATION_STRATEGY_CONTRACT)
    if expected_host_contract != HOST_REDUCTION_CONTRACT:
        raise ReduceError(ErrorCode.NAS_PRIMARY_PROJECTION_INVALID)
    if (
        expected_cellular_done_invalid_projection
        != CELLULAR_DONE_INVALID_PROJECTION
    ):
        raise ReduceError(ErrorCode.CELLULAR_DONE_SHAPE)
    if expected_ims_link_liveness_projection != IMS_LINK_LIVENESS_PROJECTION:
        raise ReduceError(ErrorCode.IMS_LINK_LIVENESS_SHAPE)
    if (
        expected_nas_auto_register_order_projection
        != NAS_AUTO_REGISTER_ORDER_PROJECTION
    ):
        raise ReduceError(ErrorCode.NAS_PRIMARY_PROJECTION_INVALID)
    if (
        expected_stage0_payload_completion_projection
        != STAGE0_PAYLOAD_COMPLETION_PROJECTION
    ):
        raise ReduceError(ErrorCode.NAS_PRIMARY_PROJECTION_INVALID)
    if (
        expected_nas_owner_lifetime_projection
        != NAS_OWNER_LIFETIME_PROJECTION
    ):
        raise ReduceError(ErrorCode.NAS_PRIMARY_PROJECTION_INVALID)
    if (
        expected_ims_wds_second_start_projection
        != IMS_WDS_SECOND_START_PROJECTION
    ):
        raise ReduceError(ErrorCode.NAS_PRIMARY_PROJECTION_INVALID)
    if (
        expected_ims_wds_second_start_order_projection
        != IMS_WDS_SECOND_START_ORDER_PROJECTION
    ):
        raise ReduceError(ErrorCode.NAS_PRIMARY_PROJECTION_INVALID)
    if (
        expected_post_qmi_wlan0_optional_stat_projection
        != POST_QMI_WLAN0_OPTIONAL_STAT_PROJECTION
    ):
        raise ReduceError(ErrorCode.NAS_PRIMARY_PROJECTION_INVALID)
    if (
        expected_nas_auto_register_continuity_order_projection
        != NAS_AUTO_REGISTER_CONTINUITY_ORDER_PROJECTION
    ):
        raise ReduceError(ErrorCode.NAS_PRIMARY_PROJECTION_INVALID)
    if (
        expected_nas_auto_register_voice_gate_state_projection
        != NAS_AUTO_REGISTER_VOICE_GATE_STATE_PROJECTION
    ):
        raise ReduceError(ErrorCode.NAS_PRIMARY_PROJECTION_INVALID)
    try:
        return _finish_v19_projection(
            *_prepare_v19_stream(
                source,
                expected_nas_tail_strategy,
                expected_ims_link_liveness_strategy,
                expected_nas_auto_register_order_projection,
                expected_stage0_payload_completion_projection,
                expected_nas_owner_lifetime_strategy,
                expected_nas_owner_lifetime_projection,
                expected_ims_wds_second_start_strategy,
                expected_ims_wds_second_start_projection,
                expected_ims_wds_second_start_order_projection,
                expected_post_qmi_wlan0_optional_stat_projection,
                expected_nas_auto_register_continuity_order_projection,
                expected_nas_auto_register_voice_gate_state_projection,
            ),
            V34_OUTPUT_ORDER,
            expected_nas_auto_register_continuity_order_projection,
        )
    except V34NasAutoRegisterContinuityOrderError:
        raise
    except NasAutoRegisterContinuityOrderError as error:
        raise _v34_nas_auto_register_continuity_order_error(
            error.checkpoint,
            error.subordinate_code,
        ) from error


def reduce_v35_stream(
    source: BinaryIO,
    expected_experiment: str | None = None,
    expected_nas_tail_strategy: str | None = None,
    expected_ims_link_liveness_strategy: str | None = None,
    expected_nas_owner_lifetime_strategy: str | None = None,
    expected_ims_wds_second_start_strategy: str | None = None,
    expected_host_contract: str | None = None,
    expected_cellular_done_invalid_projection: str | None = None,
    expected_ims_link_liveness_projection: str | None = None,
    expected_nas_auto_register_order_projection: str | None = None,
    expected_stage0_payload_completion_projection: str | None = None,
    expected_nas_owner_lifetime_projection: str | None = None,
    expected_ims_wds_second_start_projection: str | None = None,
    expected_ims_wds_second_start_order_projection: str | None = None,
    expected_post_qmi_wlan0_optional_stat_projection: str | None = None,
    expected_nas_auto_register_continuity_order_projection: str | None = None,
    expected_nas_auto_register_voice_gate_state_projection: str | None = None,
    expected_post_qmi_cellular_failed_wait_tail_projection: str | None = None,
) -> bytes:
    """Reduce v35's source-linked failed buffered-wait wrapper tail."""
    if expected_experiment != FINAL_OBSERVATION_EXPERIMENT:
        raise ReduceError(ErrorCode.EXPERIMENT_CONTRACT)
    if expected_nas_tail_strategy != RESERVE_NAS_TAIL_STRATEGY:
        raise ReduceError(ErrorCode.FINAL_OBSERVATION_STRATEGY_CONTRACT)
    if expected_ims_link_liveness_strategy != RESERVE_LATE_IMS_RS_STRATEGY:
        raise ReduceError(ErrorCode.FINAL_OBSERVATION_STRATEGY_CONTRACT)
    if expected_nas_owner_lifetime_strategy != CLOSE_NAS_OWNER_AT_CUTOFF_STRATEGY:
        raise ReduceError(ErrorCode.FINAL_OBSERVATION_STRATEGY_CONTRACT)
    if (
        expected_ims_wds_second_start_strategy
        not in IMS_WDS_SECOND_START_STRATEGIES
    ):
        raise ReduceError(ErrorCode.FINAL_OBSERVATION_STRATEGY_CONTRACT)
    if expected_host_contract != HOST_REDUCTION_CONTRACT:
        raise ReduceError(ErrorCode.NAS_PRIMARY_PROJECTION_INVALID)
    if (
        expected_cellular_done_invalid_projection
        != CELLULAR_DONE_INVALID_PROJECTION
    ):
        raise ReduceError(ErrorCode.CELLULAR_DONE_SHAPE)
    if expected_ims_link_liveness_projection != IMS_LINK_LIVENESS_PROJECTION:
        raise ReduceError(ErrorCode.IMS_LINK_LIVENESS_SHAPE)
    if (
        expected_nas_auto_register_order_projection
        != NAS_AUTO_REGISTER_ORDER_PROJECTION
    ):
        raise ReduceError(ErrorCode.NAS_PRIMARY_PROJECTION_INVALID)
    if (
        expected_stage0_payload_completion_projection
        != STAGE0_PAYLOAD_COMPLETION_PROJECTION
    ):
        raise ReduceError(ErrorCode.NAS_PRIMARY_PROJECTION_INVALID)
    if (
        expected_nas_owner_lifetime_projection
        != NAS_OWNER_LIFETIME_PROJECTION
    ):
        raise ReduceError(ErrorCode.NAS_PRIMARY_PROJECTION_INVALID)
    if (
        expected_ims_wds_second_start_projection
        != IMS_WDS_SECOND_START_PROJECTION
    ):
        raise ReduceError(ErrorCode.NAS_PRIMARY_PROJECTION_INVALID)
    if (
        expected_ims_wds_second_start_order_projection
        != IMS_WDS_SECOND_START_ORDER_PROJECTION
    ):
        raise ReduceError(ErrorCode.NAS_PRIMARY_PROJECTION_INVALID)
    if (
        expected_post_qmi_wlan0_optional_stat_projection
        != POST_QMI_WLAN0_OPTIONAL_STAT_PROJECTION
    ):
        raise ReduceError(ErrorCode.NAS_PRIMARY_PROJECTION_INVALID)
    if (
        expected_nas_auto_register_continuity_order_projection
        != NAS_AUTO_REGISTER_CONTINUITY_ORDER_PROJECTION
    ):
        raise ReduceError(ErrorCode.NAS_PRIMARY_PROJECTION_INVALID)
    if (
        expected_nas_auto_register_voice_gate_state_projection
        != NAS_AUTO_REGISTER_VOICE_GATE_STATE_PROJECTION
    ):
        raise ReduceError(ErrorCode.NAS_PRIMARY_PROJECTION_INVALID)
    if (
        expected_post_qmi_cellular_failed_wait_tail_projection
        != POST_QMI_CELLULAR_FAILED_WAIT_TAIL_PROJECTION
    ):
        raise ReduceError(ErrorCode.NAS_PRIMARY_PROJECTION_INVALID)
    try:
        return _finish_v19_projection(
            *_prepare_v19_stream(
                source,
                expected_nas_tail_strategy,
                expected_ims_link_liveness_strategy,
                expected_nas_auto_register_order_projection,
                expected_stage0_payload_completion_projection,
                expected_nas_owner_lifetime_strategy,
                expected_nas_owner_lifetime_projection,
                expected_ims_wds_second_start_strategy,
                expected_ims_wds_second_start_projection,
                expected_ims_wds_second_start_order_projection,
                expected_post_qmi_wlan0_optional_stat_projection,
                expected_nas_auto_register_continuity_order_projection,
                expected_nas_auto_register_voice_gate_state_projection,
                expected_post_qmi_cellular_failed_wait_tail_projection,
            ),
            V35_OUTPUT_ORDER,
            expected_nas_auto_register_continuity_order_projection,
        )
    except V34NasAutoRegisterContinuityOrderError:
        raise
    except NasAutoRegisterContinuityOrderError as error:
        raise _v34_nas_auto_register_continuity_order_error(
            error.checkpoint,
            error.subordinate_code,
        ) from error


def reduce_v36_stream(
    source: BinaryIO,
    expected_experiment: str | None = None,
    expected_nas_tail_strategy: str | None = None,
    expected_ims_link_liveness_strategy: str | None = None,
    expected_nas_owner_lifetime_strategy: str | None = None,
    expected_ims_wds_second_start_strategy: str | None = None,
    expected_host_contract: str | None = None,
    expected_cellular_done_invalid_projection: str | None = None,
    expected_ims_link_liveness_projection: str | None = None,
    expected_nas_auto_register_order_projection: str | None = None,
    expected_stage0_payload_completion_projection: str | None = None,
    expected_nas_owner_lifetime_projection: str | None = None,
    expected_ims_wds_second_start_projection: str | None = None,
    expected_ims_wds_second_start_order_projection: str | None = None,
    expected_post_qmi_wlan0_optional_stat_projection: str | None = None,
    expected_nas_auto_register_continuity_order_projection: str | None = None,
    expected_nas_auto_register_voice_gate_state_projection: str | None = None,
    expected_post_qmi_cellular_failed_wait_tail_projection: str | None = None,
    expected_ims_wds_second_start_rejection_class_projection: str | None = None,
) -> bytes:
    """Reduce v36's producer-classified second-Start rejection surface."""
    if expected_experiment != FINAL_OBSERVATION_EXPERIMENT:
        raise ReduceError(ErrorCode.EXPERIMENT_CONTRACT)
    if expected_nas_tail_strategy != RESERVE_NAS_TAIL_STRATEGY:
        raise ReduceError(ErrorCode.FINAL_OBSERVATION_STRATEGY_CONTRACT)
    if expected_ims_link_liveness_strategy != RESERVE_LATE_IMS_RS_STRATEGY:
        raise ReduceError(ErrorCode.FINAL_OBSERVATION_STRATEGY_CONTRACT)
    if expected_nas_owner_lifetime_strategy != CLOSE_NAS_OWNER_AT_CUTOFF_STRATEGY:
        raise ReduceError(ErrorCode.FINAL_OBSERVATION_STRATEGY_CONTRACT)
    if (
        expected_ims_wds_second_start_strategy
        not in IMS_WDS_SECOND_START_STRATEGIES
    ):
        raise ReduceError(ErrorCode.FINAL_OBSERVATION_STRATEGY_CONTRACT)
    if expected_host_contract != HOST_REDUCTION_CONTRACT:
        raise ReduceError(ErrorCode.NAS_PRIMARY_PROJECTION_INVALID)
    if (
        expected_cellular_done_invalid_projection
        != CELLULAR_DONE_INVALID_PROJECTION
    ):
        raise ReduceError(ErrorCode.CELLULAR_DONE_SHAPE)
    if expected_ims_link_liveness_projection != IMS_LINK_LIVENESS_PROJECTION:
        raise ReduceError(ErrorCode.IMS_LINK_LIVENESS_SHAPE)
    if (
        expected_nas_auto_register_order_projection
        != NAS_AUTO_REGISTER_ORDER_PROJECTION
    ):
        raise ReduceError(ErrorCode.NAS_PRIMARY_PROJECTION_INVALID)
    if (
        expected_stage0_payload_completion_projection
        != STAGE0_PAYLOAD_COMPLETION_PROJECTION
    ):
        raise ReduceError(ErrorCode.NAS_PRIMARY_PROJECTION_INVALID)
    if (
        expected_nas_owner_lifetime_projection
        != NAS_OWNER_LIFETIME_PROJECTION
    ):
        raise ReduceError(ErrorCode.NAS_PRIMARY_PROJECTION_INVALID)
    if (
        expected_ims_wds_second_start_projection
        != IMS_WDS_SECOND_START_PROJECTION
    ):
        raise ReduceError(ErrorCode.NAS_PRIMARY_PROJECTION_INVALID)
    if (
        expected_ims_wds_second_start_order_projection
        != IMS_WDS_SECOND_START_ORDER_PROJECTION
    ):
        raise ReduceError(ErrorCode.NAS_PRIMARY_PROJECTION_INVALID)
    if (
        expected_post_qmi_wlan0_optional_stat_projection
        != POST_QMI_WLAN0_OPTIONAL_STAT_PROJECTION
    ):
        raise ReduceError(ErrorCode.NAS_PRIMARY_PROJECTION_INVALID)
    if (
        expected_nas_auto_register_continuity_order_projection
        != NAS_AUTO_REGISTER_CONTINUITY_ORDER_PROJECTION
    ):
        raise ReduceError(ErrorCode.NAS_PRIMARY_PROJECTION_INVALID)
    if (
        expected_nas_auto_register_voice_gate_state_projection
        != NAS_AUTO_REGISTER_VOICE_GATE_STATE_PROJECTION
    ):
        raise ReduceError(ErrorCode.NAS_PRIMARY_PROJECTION_INVALID)
    if (
        expected_post_qmi_cellular_failed_wait_tail_projection
        != POST_QMI_CELLULAR_FAILED_WAIT_TAIL_PROJECTION
    ):
        raise ReduceError(ErrorCode.NAS_PRIMARY_PROJECTION_INVALID)
    if (
        expected_ims_wds_second_start_rejection_class_projection
        != IMS_WDS_SECOND_START_REJECTION_CLASS_PROJECTION
    ):
        raise ReduceError(ErrorCode.NAS_PRIMARY_PROJECTION_INVALID)
    try:
        return _finish_v19_projection(
            *_prepare_v19_stream(
                source,
                expected_nas_tail_strategy,
                expected_ims_link_liveness_strategy,
                expected_nas_auto_register_order_projection,
                expected_stage0_payload_completion_projection,
                expected_nas_owner_lifetime_strategy,
                expected_nas_owner_lifetime_projection,
                expected_ims_wds_second_start_strategy,
                expected_ims_wds_second_start_projection,
                expected_ims_wds_second_start_order_projection,
                expected_post_qmi_wlan0_optional_stat_projection,
                expected_nas_auto_register_continuity_order_projection,
                expected_nas_auto_register_voice_gate_state_projection,
                expected_post_qmi_cellular_failed_wait_tail_projection,
                expected_ims_wds_second_start_rejection_class_projection,
            ),
            V36_OUTPUT_ORDER,
            expected_nas_auto_register_continuity_order_projection,
        )
    except V34NasAutoRegisterContinuityOrderError:
        raise
    except NasAutoRegisterContinuityOrderError as error:
        raise _v34_nas_auto_register_continuity_order_error(
            error.checkpoint,
            error.subordinate_code,
        ) from error


def _prepare_v37_wms_stream(source: BinaryIO) -> BinaryIO:
    """Remove one exact WMS discriminator row after proving its boundary."""
    consumed = 0
    post_dfs_link_seen = False
    wms_seen = False
    pre_started = False
    transformed = io.BytesIO()

    while True:
        line = source.readline(MAX_LINE_BYTES + 1)
        if not line:
            break
        consumed += len(line)
        if consumed > MAX_INPUT_BYTES:
            raise ReduceError(ErrorCode.INPUT_BYTES_BOUND)
        if len(line) > MAX_LINE_BYTES:
            raise ReduceError(ErrorCode.INPUT_LINE_BOUND)
        body = _exact_record_body(line)

        if body == IMS_OWNER_POST_DFS_LINK_CONFIGURED:
            post_dfs_link_seen = True
        if line.startswith(b"bootstrap domain=wms-transport-registration"):
            if (
                line != WMS_TRANSPORT_REGISTRATION_SUCCESS + b"\n"
                or not post_dfs_link_seen
                or wms_seen
                or pre_started
            ):
                raise ReduceError(
                    ErrorCode.WMS_TRANSPORT_REGISTRATION_CONTRACT
                )
            wms_seen = True
            continue
        if body is not None and body.startswith(b"imsa_pre_window "):
            if not wms_seen:
                raise ReduceError(
                    ErrorCode.WMS_TRANSPORT_REGISTRATION_CONTRACT
                )
            pre_started = True
        transformed.write(line)

    if not wms_seen:
        raise ReduceError(ErrorCode.WMS_TRANSPORT_REGISTRATION_CONTRACT)
    transformed.seek(0)
    return transformed


def reduce_v37_stream(
    source: BinaryIO,
    expected_experiment: str | None = None,
    expected_nas_tail_strategy: str | None = None,
    expected_ims_link_liveness_strategy: str | None = None,
    expected_nas_owner_lifetime_strategy: str | None = None,
    expected_ims_wds_second_start_strategy: str | None = None,
    expected_host_contract: str | None = None,
    expected_cellular_done_invalid_projection: str | None = None,
    expected_ims_link_liveness_projection: str | None = None,
    expected_nas_auto_register_order_projection: str | None = None,
    expected_stage0_payload_completion_projection: str | None = None,
    expected_nas_owner_lifetime_projection: str | None = None,
    expected_ims_wds_second_start_projection: str | None = None,
    expected_ims_wds_second_start_order_projection: str | None = None,
    expected_post_qmi_wlan0_optional_stat_projection: str | None = None,
    expected_nas_auto_register_continuity_order_projection: str | None = None,
    expected_nas_auto_register_voice_gate_state_projection: str | None = None,
    expected_post_qmi_cellular_failed_wait_tail_projection: str | None = None,
    expected_ims_wds_second_start_rejection_class_projection: str | None = None,
    expected_wms_transport_registration_projection: str | None = None,
) -> bytes:
    """Add one WMS row while preserving v36's already-closed projection."""
    if expected_experiment != WMS_TRANSPORT_REGISTRATION_EXPERIMENT:
        raise ReduceError(ErrorCode.EXPERIMENT_CONTRACT)
    if (
        expected_ims_wds_second_start_strategy
        != "reserve-second-same-owner-ims-wds-start"
    ):
        raise ReduceError(ErrorCode.FINAL_OBSERVATION_STRATEGY_CONTRACT)
    if (
        expected_wms_transport_registration_projection
        != WMS_TRANSPORT_REGISTRATION_PROJECTION
    ):
        raise ReduceError(ErrorCode.WMS_TRANSPORT_REGISTRATION_CONTRACT)

    v36_output = reduce_v36_stream(
        _prepare_v37_wms_stream(source),
        FINAL_OBSERVATION_EXPERIMENT,
        expected_nas_tail_strategy,
        expected_ims_link_liveness_strategy,
        expected_nas_owner_lifetime_strategy,
        expected_ims_wds_second_start_strategy,
        expected_host_contract,
        expected_cellular_done_invalid_projection,
        expected_ims_link_liveness_projection,
        expected_nas_auto_register_order_projection,
        expected_stage0_payload_completion_projection,
        expected_nas_owner_lifetime_projection,
        expected_ims_wds_second_start_projection,
        expected_ims_wds_second_start_order_projection,
        expected_post_qmi_wlan0_optional_stat_projection,
        expected_nas_auto_register_continuity_order_projection,
        expected_nas_auto_register_voice_gate_state_projection,
        expected_post_qmi_cellular_failed_wait_tail_projection,
        expected_ims_wds_second_start_rejection_class_projection,
    )
    lines = v36_output.splitlines(keepends=True)
    if len(lines) != len(V36_OUTPUT_ORDER):
        raise ReduceError(ErrorCode.INTERNAL)
    for name, line in zip(V36_OUTPUT_ORDER, lines):
        if not line.startswith(name.encode("ascii") + b"=") or not line.endswith(
            b"\n"
        ):
            raise ReduceError(ErrorCode.INTERNAL)
    lines.insert(
        _V37_WMS_OUTPUT_INDEX,
        b"wms_transport_registration_success=1\n",
    )
    return b"".join(lines)


def main() -> int:
    try:
        v37 = len(sys.argv) == 20
        if len(sys.argv) not in {19, 20} or sys.argv[1] != (
            WMS_TRANSPORT_REGISTRATION_EXPERIMENT
            if v37
            else FINAL_OBSERVATION_EXPERIMENT
        ):
            raise ReduceError(ErrorCode.EXPERIMENT_CONTRACT)
        if sys.argv[2] != RESERVE_NAS_TAIL_STRATEGY:
            raise ReduceError(ErrorCode.FINAL_OBSERVATION_STRATEGY_CONTRACT)
        if sys.argv[3] != RESERVE_LATE_IMS_RS_STRATEGY:
            raise ReduceError(ErrorCode.FINAL_OBSERVATION_STRATEGY_CONTRACT)
        if sys.argv[4] != CLOSE_NAS_OWNER_AT_CUTOFF_STRATEGY:
            raise ReduceError(ErrorCode.FINAL_OBSERVATION_STRATEGY_CONTRACT)
        if sys.argv[5] not in IMS_WDS_SECOND_START_STRATEGIES:
            raise ReduceError(ErrorCode.FINAL_OBSERVATION_STRATEGY_CONTRACT)
        if sys.argv[6] != HOST_REDUCTION_CONTRACT:
            raise ReduceError(ErrorCode.NAS_PRIMARY_PROJECTION_INVALID)
        if sys.argv[7] != CELLULAR_DONE_INVALID_PROJECTION:
            raise ReduceError(ErrorCode.CELLULAR_DONE_SHAPE)
        if sys.argv[8] != IMS_LINK_LIVENESS_PROJECTION:
            raise ReduceError(ErrorCode.IMS_LINK_LIVENESS_SHAPE)
        if sys.argv[9] != NAS_AUTO_REGISTER_ORDER_PROJECTION:
            raise ReduceError(ErrorCode.NAS_PRIMARY_PROJECTION_INVALID)
        if sys.argv[10] != STAGE0_PAYLOAD_COMPLETION_PROJECTION:
            raise ReduceError(ErrorCode.NAS_PRIMARY_PROJECTION_INVALID)
        if sys.argv[11] != NAS_OWNER_LIFETIME_PROJECTION:
            raise ReduceError(ErrorCode.NAS_PRIMARY_PROJECTION_INVALID)
        if sys.argv[12] != IMS_WDS_SECOND_START_PROJECTION:
            raise ReduceError(ErrorCode.NAS_PRIMARY_PROJECTION_INVALID)
        if sys.argv[13] != IMS_WDS_SECOND_START_ORDER_PROJECTION:
            raise ReduceError(ErrorCode.NAS_PRIMARY_PROJECTION_INVALID)
        if sys.argv[14] != POST_QMI_WLAN0_OPTIONAL_STAT_PROJECTION:
            raise ReduceError(ErrorCode.NAS_PRIMARY_PROJECTION_INVALID)
        if sys.argv[15] != NAS_AUTO_REGISTER_CONTINUITY_ORDER_PROJECTION:
            raise ReduceError(ErrorCode.NAS_PRIMARY_PROJECTION_INVALID)
        if sys.argv[16] != NAS_AUTO_REGISTER_VOICE_GATE_STATE_PROJECTION:
            raise ReduceError(ErrorCode.NAS_PRIMARY_PROJECTION_INVALID)
        if sys.argv[17] != POST_QMI_CELLULAR_FAILED_WAIT_TAIL_PROJECTION:
            raise ReduceError(ErrorCode.NAS_PRIMARY_PROJECTION_INVALID)
        if sys.argv[18] != IMS_WDS_SECOND_START_REJECTION_CLASS_PROJECTION:
            raise ReduceError(ErrorCode.NAS_PRIMARY_PROJECTION_INVALID)
        if v37 and sys.argv[19] != WMS_TRANSPORT_REGISTRATION_PROJECTION:
            raise ReduceError(ErrorCode.WMS_TRANSPORT_REGISTRATION_CONTRACT)
        reducer = reduce_v37_stream if v37 else reduce_v36_stream
        reducer_args = [
            sys.stdin.buffer,
            *sys.argv[1:19],
        ]
        if v37:
            reducer_args.append(sys.argv[19])
        sys.stdout.buffer.write(
            reducer(*reducer_args)
        )
        sys.stdout.buffer.flush()
        return 0
    except ReduceError as error:
        structured = (
            error.code == ErrorCode.IMSA_PRE_WINDOW_INVALID
            and isinstance(error, PreWindowError)
        ) or (
            error.code
            in {
                ErrorCode.NAS_AUTO_REGISTER_INVALID,
                ErrorCode.NAS_AUTO_REGISTER_CONTINUITY_INVALID,
                ErrorCode.NAS_AUTO_REGISTER_READINESS_INVALID,
                ErrorCode.CELLULAR_DONE_INVALID,
                ErrorCode.IMS_LINK_LIVENESS_INVALID,
            }
            and isinstance(error, V19ProjectionError)
        ) or (
            error.code == ErrorCode.NAS_AUTO_REGISTER_ORDER
            and isinstance(error, NasAutoRegisterOrderError)
        ) or (
            error.code == ErrorCode.STAGE0_PAYLOAD_COMPLETION_INVALID
            and isinstance(error, Stage0PayloadCompletionError)
        ) or (
            error.code == ErrorCode.NAS_OWNER_LIFETIME_INVALID
            and isinstance(error, NasOwnerLifetimeError)
        ) or (
            error.code == ErrorCode.IMS_WDS_SECOND_START_INVALID
            and isinstance(error, V36ImsWdsSecondStartError)
        ) or (
            error.code == ErrorCode.IMS_WDS_SECOND_START_ORDER
            and isinstance(error, ImsWdsSecondStartOrderError)
        ) or (
            error.code == ErrorCode.NAS_AUTO_REGISTER_CONTINUITY_ORDER
            and isinstance(error, V34NasAutoRegisterContinuityOrderError)
        )
        if error.code in PUBLIC_V37_STRUCTURED_ERROR_CODES and not structured:
            error = ReduceError(ErrorCode.INTERNAL)
        elif error.code not in (
            PUBLIC_V37_CODE_ONLY_ERROR_CODES | PUBLIC_V37_STRUCTURED_ERROR_CODES
        ):
            error = ReduceError(ErrorCode.INTERNAL)
        detail = f" {error.detail}" if structured else ""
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
