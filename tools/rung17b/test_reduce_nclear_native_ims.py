#!/usr/bin/env python3

from __future__ import annotations

import ast
from io import BytesIO
from itertools import product
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

from tools.rung17b.reduce_nclear_native_ims import ContinuityError
from tools.rung17b.reduce_nclear_native_ims import (
    ENTRY_IMSA_DRAIN_FAILURE_CLASSES,
)
from tools.rung17b.reduce_nclear_native_ims import (
    ErrorCode,
    MAX_INPUT_BYTES,
    MAX_LINE_BYTES,
)
from tools.rung17b.reduce_nclear_native_ims import (
    _V26_FINAL_OBSERVATION_EXPERIMENT as V26_EXPERIMENT,
)
from tools.rung17b.reduce_nclear_native_ims import (
    _V29_FINAL_OBSERVATION_EXPERIMENT as V29_EXPERIMENT,
)
from tools.rung17b.reduce_nclear_native_ims import (
    FINAL_OBSERVATION_EXPERIMENT as V30_EXPERIMENT,
)
from tools.rung17b.reduce_nclear_native_ims import (
    _V25_FINAL_OBSERVATION_EXPERIMENT as V19_EXPERIMENT,
)
from tools.rung17b.reduce_nclear_native_ims import FINAL_OBSERVATION_FAILED_CHECKS
from tools.rung17b.reduce_nclear_native_ims import FinalObservationError
from tools.rung17b.reduce_nclear_native_ims import (
    V29_CELLULAR_DONE_INVALID_PROJECTION,
    CELLULAR_DONE_INVALID_PROJECTION as V30_CELLULAR_DONE_INVALID_PROJECTION,
    HOST_REDUCTION_CONTRACT as V19_HOST_REDUCTION_CONTRACT,
    IMS_LINK_LIVENESS_PROJECTION,
    NAS_AUTO_REGISTER_ORDER_PROJECTION,
    NAS_OWNER_LIFETIME_PROJECTION,
    IMS_WDS_SECOND_START_PROJECTION,
    IMS_WDS_SECOND_START_ORDER_PROJECTION,
    POST_QMI_WLAN0_OPTIONAL_STAT_PROJECTION,
    NAS_AUTO_REGISTER_CONTINUITY_ORDER_PROJECTION,
    NAS_AUTO_REGISTER_VOICE_GATE_STATE_PROJECTION,
    POST_QMI_CELLULAR_FAILED_WAIT_TAIL_PROJECTION,
    IMS_WDS_SECOND_START_REJECTION_CLASS_PROJECTION,
    WMS_TRANSPORT_REGISTRATION_EXPERIMENT,
    WMS_TRANSPORT_REGISTRATION_PROJECTION,
    WMS_TRANSPORT_REGISTRATION_SUCCESS,
    STAGE0_PAYLOAD_COMPLETION_PROJECTION,
    V26_CELLULAR_DONE_INVALID_PROJECTION as CELLULAR_DONE_INVALID_PROJECTION,
)
from tools.rung17b.reduce_nclear_native_ims import NAS_STRATEGIES
from tools.rung17b.reduce_nclear_native_ims import (
    POLL_NAS_TAIL_STRATEGY,
    RESERVE_NAS_TAIL_STRATEGY,
)
from tools.rung17b.reduce_nclear_native_ims import PRE_WINDOW_STRATEGIES
from tools.rung17b.reduce_nclear_native_ims import (
    PUBLIC_V19_CODE_ONLY_ERROR_CODES,
    PUBLIC_V19_STRUCTURED_ERROR_CODES,
    PUBLIC_V23_CODE_ONLY_ERROR_CODES,
    PUBLIC_V23_STRUCTURED_ERROR_CODES,
    PUBLIC_V25_CODE_ONLY_ERROR_CODES,
    PUBLIC_V25_STRUCTURED_ERROR_CODES,
    PUBLIC_V26_CODE_ONLY_ERROR_CODES,
    PUBLIC_V26_STRUCTURED_ERROR_CODES,
    PUBLIC_V27_CODE_ONLY_ERROR_CODES,
    PUBLIC_V27_STRUCTURED_ERROR_CODES,
    PUBLIC_V28_CODE_ONLY_ERROR_CODES,
    PUBLIC_V28_STRUCTURED_ERROR_CODES,
    PUBLIC_V29_CODE_ONLY_ERROR_CODES,
    PUBLIC_V29_STRUCTURED_ERROR_CODES,
    PUBLIC_V30_CODE_ONLY_ERROR_CODES,
    PUBLIC_V30_STRUCTURED_ERROR_CODES,
    PUBLIC_V31_CODE_ONLY_ERROR_CODES,
    PUBLIC_V31_STRUCTURED_ERROR_CODES,
    PUBLIC_V32_CODE_ONLY_ERROR_CODES,
    PUBLIC_V32_STRUCTURED_ERROR_CODES,
    PUBLIC_V33_CODE_ONLY_ERROR_CODES,
    PUBLIC_V33_STRUCTURED_ERROR_CODES,
    PUBLIC_V34_CODE_ONLY_ERROR_CODES,
    PUBLIC_V34_STRUCTURED_ERROR_CODES,
    PUBLIC_V35_CODE_ONLY_ERROR_CODES,
    PUBLIC_V35_STRUCTURED_ERROR_CODES,
    PUBLIC_V36_CODE_ONLY_ERROR_CODES,
    PUBLIC_V36_STRUCTURED_ERROR_CODES,
    PUBLIC_V37_CODE_ONLY_ERROR_CODES,
    PUBLIC_V37_STRUCTURED_ERROR_CODES,
)
from tools.rung17b.reduce_nclear_native_ims import (
    PRE_COMPLETION_IMPOSSIBLE_FAILED_CHECKS,
)
from tools.rung17b.reduce_nclear_native_ims import (
    PRE_NOT_ATTEMPTED_FAILED_CHECKS,
)
from tools.rung17b.reduce_nclear_native_ims import (
    PRE_NOT_ATTEMPTED_IMSA_TRANSACTION_THREE_CHECKS,
)
from tools.rung17b.reduce_nclear_native_ims import PreWindowError
from tools.rung17b.reduce_nclear_native_ims import PassiveConnectError
from tools.rung17b.reduce_nclear_native_ims import ReduceError
from tools.rung17b.reduce_nclear_native_ims import V17_OUTPUT_ORDER
from tools.rung17b.reduce_nclear_native_ims import V19_OUTPUT_ORDER
from tools.rung17b.reduce_nclear_native_ims import V19_PAYLOAD_DONE
from tools.rung17b.reduce_nclear_native_ims import V23_OUTPUT_ORDER
from tools.rung17b.reduce_nclear_native_ims import V23_PAYLOAD_DONE
from tools.rung17b.reduce_nclear_native_ims import V25_OUTPUT_ORDER
from tools.rung17b.reduce_nclear_native_ims import V25_PAYLOAD_DONE
from tools.rung17b.reduce_nclear_native_ims import V26_OUTPUT_ORDER
from tools.rung17b.reduce_nclear_native_ims import V26_PAYLOAD_DONE
from tools.rung17b.reduce_nclear_native_ims import V27_OUTPUT_ORDER
from tools.rung17b.reduce_nclear_native_ims import V28_OUTPUT_ORDER
from tools.rung17b.reduce_nclear_native_ims import V29_OUTPUT_ORDER
from tools.rung17b.reduce_nclear_native_ims import V30_OUTPUT_ORDER
from tools.rung17b.reduce_nclear_native_ims import V31_OUTPUT_ORDER
from tools.rung17b.reduce_nclear_native_ims import V32_OUTPUT_ORDER
from tools.rung17b.reduce_nclear_native_ims import V33_OUTPUT_ORDER
from tools.rung17b.reduce_nclear_native_ims import V34_OUTPUT_ORDER
from tools.rung17b.reduce_nclear_native_ims import V35_OUTPUT_ORDER
from tools.rung17b.reduce_nclear_native_ims import V36_OUTPUT_ORDER
from tools.rung17b.reduce_nclear_native_ims import V37_OUTPUT_ORDER
from tools.rung17b.reduce_nclear_native_ims import V19ProjectionError
from tools.rung17b.reduce_nclear_native_ims import NasAutoRegisterOrderError
from tools.rung17b.reduce_nclear_native_ims import Stage0PayloadCompletionError
from tools.rung17b.reduce_nclear_native_ims import NasOwnerLifetimeError
from tools.rung17b.reduce_nclear_native_ims import ImsWdsSecondStartError
from tools.rung17b.reduce_nclear_native_ims import V36ImsWdsSecondStartError
from tools.rung17b.reduce_nclear_native_ims import ImsWdsSecondStartOrderError
from tools.rung17b.reduce_nclear_native_ims import (
    V35ImsWdsSecondStartOrderError,
)
from tools.rung17b.reduce_nclear_native_ims import (
    NasAutoRegisterContinuityOrderError,
)
from tools.rung17b.reduce_nclear_native_ims import (
    V34NasAutoRegisterContinuityOrderError,
)
from tools.rung17b.reduce_nclear_native_ims import (
    V19_CELLULAR_DONE_INVALID_ACTION_STATES,
    V19_CELLULAR_DONE_INVALID_CONTINUITY_RESULTS,
    V19_CELLULAR_DONE_INVALID_CONTINUITY_STATES,
    V19_CELLULAR_DONE_INVALID_FAILED_GATES,
    V19_CELLULAR_DONE_INVALID_FIELD_NAMES,
    V19_CELLULAR_DONE_INVALID_FIXED_FAILURES,
    V22_CELLULAR_DONE_INVALID_CARDINALITY,
    V22_CELLULAR_DONE_INVALID_FIELD_COUNT,
    V22_CELLULAR_DONE_INVALID_FAILED_GATES,
    V22_CELLULAR_DONE_INVALID_FIELD_NAMES,
    V22_CELLULAR_DONE_INVALID_FIELD_ORDER,
    V22_CELLULAR_DONE_INVALID_MARKER_FAMILY,
    V22_CELLULAR_DONE_INVALID_MARKER_PREFIX,
    V23_CELLULAR_DONE_INVALID_CARDINALITY,
    V23_CELLULAR_DONE_INVALID_FIELD_COUNT,
    V23_CELLULAR_DONE_INVALID_FAILED_GATES,
    V23_CELLULAR_DONE_INVALID_FIELD_NAMES,
    V23_CELLULAR_DONE_INVALID_FIELD_ORDER,
    V23_CELLULAR_DONE_INVALID_MARKER_FAMILY,
    V23_CELLULAR_DONE_INVALID_MARKER_PREFIX,
    V25_CELLULAR_DONE_INVALID_CARDINALITY,
    V25_CELLULAR_DONE_INVALID_FIELD_COUNT,
    V25_CELLULAR_DONE_INVALID_FAILED_GATES,
    V25_CELLULAR_DONE_INVALID_FIELD_NAMES,
    V25_CELLULAR_DONE_INVALID_FIELD_ORDER,
    V25_CELLULAR_DONE_INVALID_MARKER_FAMILY,
    V25_CELLULAR_DONE_INVALID_MARKER_PREFIX,
    V25_CELLULAR_DONE_INVALID_PRE_WINDOW_ENTRY_BLOCKERS,
    V25_CELLULAR_DONE_INVALID_PROJECTION,
    V26_CELLULAR_DONE_INVALID_CARDINALITY,
    V26_CELLULAR_DONE_INVALID_FAILED_GATES,
    V26_CELLULAR_DONE_INVALID_FIELD_COUNT,
    V26_CELLULAR_DONE_INVALID_FIELD_NAMES,
    V26_CELLULAR_DONE_INVALID_FIELD_ORDER,
    V26_CELLULAR_DONE_INVALID_MARKER_FAMILY,
    V26_CELLULAR_DONE_INVALID_MARKER_PREFIX,
    V26_CELLULAR_DONE_INVALID_PRE_WINDOW_ENTRY_BLOCKERS,
    V26_CELLULAR_DONE_INVALID_PROJECTION,
    V29_CELLULAR_DONE_INVALID_CARDINALITY,
    V29_CELLULAR_DONE_INVALID_FAILED_GATES,
    V29_CELLULAR_DONE_INVALID_FIELD_COUNT,
    V29_CELLULAR_DONE_INVALID_FIELD_NAMES,
    V29_CELLULAR_DONE_INVALID_FIELD_ORDER,
    V29_CELLULAR_DONE_INVALID_MARKER_FAMILY,
    V29_CELLULAR_DONE_INVALID_MARKER_PREFIX,
    V29_CELLULAR_DONE_INVALID_PRE_WINDOW_ENTRY_BLOCKERS,
    V30_CELLULAR_DONE_INVALID_CARDINALITY,
    V30_CELLULAR_DONE_INVALID_FAILED_GATES,
    V30_CELLULAR_DONE_INVALID_FIELD_COUNT,
    V30_CELLULAR_DONE_INVALID_FIELD_NAMES,
    V30_CELLULAR_DONE_INVALID_FIELD_ORDER,
    V30_CELLULAR_DONE_INVALID_MARKER_FAMILY,
    V30_CELLULAR_DONE_INVALID_MARKER_PREFIX,
    V30_CELLULAR_DONE_INVALID_PRE_WINDOW_ENTRY_BLOCKERS,
)
from tools.rung17b.reduce_nclear_native_ims import (
    IMS_LINK_LIVENESS_INVALID_BOUNDARIES,
    IMS_LINK_LIVENESS_INVALID_FAILED_CHECKS,
    IMS_LINK_LIVENESS_INVALID_REASONS,
    IMS_LINK_LIVENESS_FIELD_NAMES,
    IMS_LINK_LIVENESS_STRATEGIES,
    IMS_LINK_LIVENESS_TERMINAL_FIELD_NAMES,
    QMI_CELLULAR_DONE_V26_KEYS,
    RESERVE_LATE_IMS_RS_STRATEGY,
    SEND_LATE_IMS_RS_STRATEGY,
    V26_IMS_LINK_LIVENESS_OUTPUT_FIELDS,
    V26_INVALID_BUFFERED_RESULT,
    V26_INVALID_VOICE_DIAL_GATE,
    V26_INVALID_WLAN0_ABSENT,
    V35_INVALID_WAIT_COMMAND_FAILED,
    V35_INVALID_PAYLOAD_DONE,
    V27_SUCCESS_VOICE_DIAL_GATE,
    V26_NAS_TAIL_STRATEGIES,
    V27_NAS_AUTO_REGISTER_ORDER_DETAIL_FIELDS,
    V27_NAS_AUTO_REGISTER_ORDER_SUBORDINATE_ALLOWLIST,
    V27_PRIVATE_ADAPTER_SUBORDINATE_CODES,
    V28_STAGE0_PAYLOAD_EXIT_PREFIX,
    V28_STAGE0_PAYLOAD_SNAPSHOT_PREFIX,
    V28_STAGE0_PAYLOAD_COMPLETION_ALLOWLIST,
    V28_STAGE0_PAYLOAD_COMPLETION_DETAIL_FIELDS,
    CLOSE_NAS_OWNER_AT_CUTOFF_STRATEGY,
    RETAIN_NAS_OWNER_THROUGH_CONTINUITY_STRATEGY,
    NAS_OWNER_LIFETIME_STRATEGIES,
    NAS_OWNER_LIFETIME_INVALID_ALLOWLIST,
    NAS_OWNER_LIFETIME_INVALID_DETAIL_FIELDS,
    NAS_OWNER_LIFETIME_INVALID_FIELD_NAMES,
    V29_NAS_OWNER_LIFETIME_OUTPUT_FIELDS,
    QMI_CELLULAR_DONE_V29_KEYS,
    QMI_CELLULAR_DONE_V30_KEYS,
    RESERVE_SECOND_SAME_OWNER_IMS_WDS_START_STRATEGY,
    SEND_SECOND_SAME_OWNER_IMS_WDS_START_ONCE_STRATEGY,
    IMS_WDS_SECOND_START_STRATEGIES,
    IMS_WDS_SECOND_START_INVALID_ALLOWLIST,
    IMS_WDS_SECOND_START_INVALID_DETAIL_FIELDS,
    IMS_WDS_SECOND_START_INVALID_FIELD_NAMES,
    IMS_WDS_SECOND_START_TERMINAL_FIELD_NAMES,
    V30_IMS_WDS_SECOND_START_OUTPUT_FIELDS,
    _V30_IMS_WDS_SECOND_START_INVALID_ROWS,
    _V36_IMS_WDS_SECOND_START_INVALID_ROWS,
    V36_IMS_WDS_SECOND_START_REJECTION_CLASSES,
    V36_IMS_WDS_SECOND_START_INVALID_ARM_DETAIL_ALLOWLIST,
    V36_IMS_WDS_SECOND_START_INVALID_DETAIL_ALLOWLIST,
    V36_IMS_WDS_SECOND_START_INVALID_DETAIL_FIELDS,
    V36_IMS_WDS_SECOND_START_INVALID_FIELD_NAMES,
    V36_IMS_WDS_SECOND_START_INVALID_RE,
    _ims_wds_second_start_order_error,
    V31_IMS_WDS_SECOND_START_ORDER_DETAIL_FIELDS,
    V31_IMS_WDS_SECOND_START_ORDER_SUBORDINATE_ALLOWLIST,
    V35_IMS_WDS_SECOND_START_ORDER_DETAIL_FIELDS,
    V35_IMS_WDS_SECOND_START_ORDER_SUBORDINATE_ALLOWLIST,
    V33_NAS_AUTO_REGISTER_CONTINUITY_ORDER_DETAIL_FIELDS,
    V33_NAS_AUTO_REGISTER_CONTINUITY_ORDER_SUBORDINATE_ALLOWLIST,
    V34_NAS_AUTO_REGISTER_CONTINUITY_ORDER_DETAIL_ALLOWLIST,
    V34_NAS_AUTO_REGISTER_CONTINUITY_ORDER_DETAIL_FIELDS,
    V34_VOICE_DIAL_GATE_RE,
    V34_VOICE_GATE_STATE_FAILED_CHECKS,
    _nas_auto_register_continuity_order_error,
    _v34_nas_auto_register_continuity_order_error,
    _v34_voice_gate_state_failed_check,
    _v35_ims_wds_second_start_order_error,
    V32_POST_QMI_WLAN0_STAT_SUCCESS_RE,
    _v32_post_qmi_wlan0_optional_stat_valid,
    _v30_defensive_nas_progress_guard_reachable,
)
from tools.rung17b.reduce_nclear_native_ims import (
    _V18_FINAL_OBSERVATION_EXPERIMENT as FINAL_OBSERVATION_EXPERIMENT,
)
from tools.rung17b.reduce_nclear_native_ims import (
    _V18_HOST_REDUCTION_CONTRACT as HOST_REDUCTION_CONTRACT,
)
from tools.rung17b.reduce_nclear_native_ims import _reduce_v18_stream as reduce_stream
from tools.rung17b.reduce_nclear_native_ims import _nas_qmi_error_class
from tools.rung17b.reduce_nclear_native_ims import _nas_qmi_error_detail
from tools.rung17b.reduce_nclear_native_ims import _translate_v17_final_record
from tools.rung17b.reduce_nclear_native_ims import _reduce_v25_stream
from tools.rung17b.reduce_nclear_native_ims import _reduce_v26_stream
from tools.rung17b.reduce_nclear_native_ims import _reduce_v27_stream
from tools.rung17b.reduce_nclear_native_ims import _reduce_v28_stream
from tools.rung17b.reduce_nclear_native_ims import _reduce_v29_stream as reduce_v29_stream
from tools.rung17b.reduce_nclear_native_ims import reduce_stream as reduce_v30_stream
from tools.rung17b.reduce_nclear_native_ims import reduce_v31_stream
from tools.rung17b.reduce_nclear_native_ims import reduce_v32_stream
from tools.rung17b.reduce_nclear_native_ims import reduce_v33_stream
from tools.rung17b.reduce_nclear_native_ims import reduce_v34_stream
from tools.rung17b.reduce_nclear_native_ims import reduce_v35_stream
from tools.rung17b.reduce_nclear_native_ims import reduce_v36_stream
from tools.rung17b.reduce_nclear_native_ims import reduce_v37_stream


REDUCER = Path(__file__).with_name("reduce_nclear_native_ims.py")
LLP_0157 = (
    Path(__file__).resolve().parents[2]
    / "llp/0157-visceral-checkpoint-ladder.plan.md"
)
V19_PAYLOAD = (
    Path(__file__).resolve().parents[2]
    / "src/phase0/nothing-builtin-init/payload"
    / "expose-rung17b-n-clear-ims-diagnostic-target.rc"
)
EXPOSE_TOOL = V19_PAYLOAD.with_name("expose-tool.c")
EXPOSE_INIT = V19_PAYLOAD.parent.parent / "expose-init.c"


def reduce_v19_stream(
    source: BytesIO,
    expected_experiment: str | None = None,
    expected_strategy: str | None = None,
    expected_host_contract: str | None = None,
    expected_cellular_done_invalid_projection: str | None = (
        V25_CELLULAR_DONE_INVALID_PROJECTION
    ),
) -> bytes:
    """Keep historical fixture names while exercising the public v25 API."""
    return _reduce_v25_stream(
        source,
        expected_experiment,
        expected_strategy,
        expected_host_contract,
        expected_cellular_done_invalid_projection,
    )

BEGIN_MODE = (
    b"qmi_cellular_begin transport=qrtr android_stack=false\n"
    b"qmi_cellular_mode ims_bootstrap_diagnostic=1 call_action=compile-time-disabled target_credit=none\n"
)
CAUSE_ABSENT = (
    b" cause_shape=none basic_end=absent verbose_type=absent "
    b"verbose_end=absent bearer_age_5s_bucket=absent"
)
CAUSE_NONCONNECTED = (
    b" cause_shape=none basic_end=absent verbose_type=absent "
    b"verbose_end=absent bearer_age_5s_bucket=6"
)
ACTIVE_OWNER_READY = (
    b"ims_wds result=connected ipv4_fd=31 ipv6_fd=32 mux=2 family=ipv6 "
    b"subscription=secondary interface=rmnet_data1\n"
)
PASSIVE_OWNER_READY = ACTIVE_OWNER_READY
SOLE_SETTINGS_DEFERRED = (
    b"ims_wds phase=settings-deferred-diagnostic owner=ims-ipv6 "
    b"next_transaction=7 status=deferred-until-post-dfs\n"
)
SOLE_OWNER_READY = (
    b"ims_wds result=owner-connected ipv4_fd=31 ipv6_fd=32 mux=2 "
    b"family=ipv6 subscription=secondary interface=rmnet_data1 "
    b"link=deferred\n"
)
SOLE_POST_DFS_SETTINGS = (
    b"ims_wds phase=settings-post-dfs-diagnostic owner=ims-ipv6 "
    b"transaction=7 status=0 qmi_error=0\n"
)
SOLE_POST_DFS_LINK = (
    b"ims_wds phase=link-configured-post-dfs-diagnostic owner=ims-ipv6 "
    b"transaction=7 status=0\n"
)


def cause_marker(marker: bytes, cause: bytes = CAUSE_ABSENT) -> bytes:
    if not marker.endswith(b"\n"):
        raise AssertionError("test marker must end with one LF")
    return marker[:-1] + cause + b"\n"


ACTIVE_THROUGH_DFS = BEGIN_MODE + b"\n".join(
    (
        b"ims_wds phase=status attempt=0 status=2",
        b"ims_wds phase=settings-immediate-diagnostic owner=ims-ipv6 transaction=8 status=0 qmi_error=0",
        ACTIVE_OWNER_READY.rstrip(b"\n"),
        b"wds_policy result=ready mux=2 family=ipv6 dormancy_bytes=18 fd=33",
        b"bootstrap domain=dfs-policy-endpoint message=0x0021 status=0 qmi_error=0 bytes=14",
        b"bootstrap domain=dfs-policy-ipv6 message=0x0021 status=0 qmi_error=0 bytes=14",
        b"bootstrap domain=dfs-policy-enable message=0x002b status=0 qmi_error=0 bytes=14",
        b"bootstrap domain=dfs-policy-indications message=0x0003 status=0 qmi_error=0 bytes=14",
        b"bootstrap domain=dfs-policy-query message=0x002a status=0 qmi_error=0 bytes=18",
    )
) + b"\n"
ACTIVE_THROUGH_POST_DFS = ACTIVE_THROUGH_DFS + (
    b"ims_wds phase=settings-post-dfs-diagnostic owner=ims-ipv6 "
    b"transaction=9 status=0 qmi_error=0\n"
)
PASSIVE_CONNECTION = (
    b"ims_wds phase=status-indication owner=ims-ipv6 status=2 "
    b"reconfiguration=0 family=ipv6-or-unspecified next_transaction=7\n"
)
SOLE_THROUGH_DFS = (
    BEGIN_MODE
    + PASSIVE_CONNECTION
    + SOLE_SETTINGS_DEFERRED
    + SOLE_OWNER_READY
    + b"wds_policy result=ready mux=2 family=ipv6 dormancy_bytes=18 fd=33\n"
    + b"bootstrap domain=dfs-policy-endpoint message=0x0021 status=0 qmi_error=0 bytes=14\n"
    + b"bootstrap domain=dfs-policy-ipv6 message=0x0021 status=0 qmi_error=0 bytes=14\n"
    + b"bootstrap domain=dfs-policy-enable message=0x002b status=0 qmi_error=0 bytes=14\n"
    + b"bootstrap domain=dfs-policy-indications message=0x0003 status=0 qmi_error=0 bytes=14\n"
    + b"bootstrap domain=dfs-policy-query message=0x002a status=0 qmi_error=0 bytes=18\n"
)
SOLE_THROUGH_POST_DFS = (
    SOLE_THROUGH_DFS + SOLE_POST_DFS_SETTINGS + SOLE_POST_DFS_LINK
)
PRE_ZERO = (
    b"imsa_pre_sockets attempt=0 status=0 qmi_error=0 "
    b"registration=0 technology=1 registration_present=1\n"
)
FINAL_EXPERIMENT = (
    "ims-owner-passive-connected-sole-post-dfs-settings-read-only"
)
PAIRED_STRATEGY = "paired-imsa-16x3s"
QUIET_STRATEGY = "quiet-wds-rx-16x3s"
QUERY_PRE_STRATEGY = "query-imsa-registration-60x1s"
QUIET_PRE_STRATEGY = "quiet-imsa-rx-60x1s"
NAS_FULL_REQUESTS = (
    ("nas-serving", "0034", "serving", True),
    ("nas-signal", "006c", "signal", True),
    ("nas-event", "0002", "event", True),
    ("nas-system-info", "0070", "system-info", True),
    ("nas-indications", "0003", "indications", True),
    ("nas-dual-standby", "0075", "dual-standby", True),
    ("nas-query-cc", "00cc", "query-cc", True),
    ("nas-query-4d", "004d", "query-4d", True),
    ("nas-query-ac", "00ac", None, False),
    ("nas-query-31", "0031", None, False),
    ("nas-query-43a", "0043", None, False),
    ("nas-query-43b", "0043", None, False),
    ("nas-query-150", "0150", "query-150", True),
    ("nas-query-7e", "007e", "query-7e", True),
    ("nas-query-7c", "007c", "query-7c", True),
)
EXPECTED_FAILED_CHECKS = (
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
QMI_CELLULAR_DONE = (
    b"qmi_cellular_done pdc_primary=0 pdc_secondary=0 pdc_qms=0 "
    b"time_sync=0 voice_global=0 voice_primary=0 voice_secondary=0 "
    b"nas_primary=0 nas_secondary=0 wds_primary=0 wds_secondary=0 "
    b"dsd_primary=0 dsd_secondary=0 uim_primary=0 uim=0 provisioning=0 "
    b"dpm=0 wda=0 ipa=0 ipa_filter=0 syshealth=0 dms=0 nas=0 wds=0 "
    b"ui_config=0 ui_proof=0"
)


def legacy_nas_terminal(
    *,
    phase: str = "serving",
    outcome: str = "success",
    attempts: int = 7,
    nas_serving_observation: int = 0,
    nas_legacy_registration_one: int = 0,
) -> bytes:
    return (
        f"legacy_nas_terminal phase={phase} outcome={outcome} "
        f"attempts={attempts} "
        f"nas_serving_observation={nas_serving_observation} "
        f"nas_legacy_registration_one={nas_legacy_registration_one}"
    ).encode("ascii")


def fixed_qmi_cellular_done(nas_legacy_registration_one: int = 0) -> bytes:
    return (
        b"qmi_cellular_done pdc_primary=0 pdc_secondary=0 pdc_qms=0 "
        b"time_sync=0 voice_global=0 voice_primary=0 voice_secondary=0 "
        b"nas_primary=0 nas_secondary=0 wds_primary=0 wds_secondary=0 "
        b"dsd_primary=0 dsd_secondary=0 uim_primary=0 uim=0 provisioning=0 "
        b"dpm=0 wda=0 ipa=0 ipa_filter=0 syshealth=0 dms=0 "
        b"nas_serving_observation=0 nas_legacy_registration_one="
        + str(nas_legacy_registration_one).encode("ascii")
        + b" wds=0 ui_config=0 ui_proof=0"
    )


def nas_result(
    domain: str,
    message: str,
    outcome: str | tuple[str, int] = "success",
) -> bytes:
    qmi_error_override: int | None = None
    if isinstance(outcome, tuple):
        outcome, qmi_error_override = outcome
    if outcome == "transport":
        if qmi_error_override is not None:
            raise AssertionError("transport result cannot carry a QMI error")
        return (
            f"bootstrap domain={domain} message=0x{message} "
            "transport_failed errno=-22"
        ).encode("ascii")
    if outcome == "success":
        status, qmi_error = 0, 0
    elif outcome == "status-1":
        status, qmi_error = 1, 42
    elif outcome == "status-minus-1":
        status, qmi_error = -1, 65535
    else:
        raise AssertionError("test NAS outcome is not closed")
    if qmi_error_override is not None:
        qmi_error = qmi_error_override
    return (
        f"bootstrap domain={domain} message=0x{message} status={status} "
        f"qmi_error={qmi_error} bytes=14"
    ).encode("ascii")


def nas_bootstrap_lines(
    *,
    primary_bind: str | tuple[str, int] = "success",
    secondary_bind: str | tuple[str, int] = "success",
    primary_failures: dict[str, str | tuple[str, int]] | None = None,
    secondary_failures: dict[str, str | tuple[str, int]] | None = None,
) -> list[bytes]:
    primary_failures = primary_failures or {}
    secondary_failures = secondary_failures or {}
    lines: list[bytes] = []
    if primary_bind == "lookup":
        lines.append(b"bootstrap domain=nas lookup_failed errno=-19")
    else:
        lines.append(b"bootstrap_nas subscription=0 full=0")
        lines.append(nas_result("nas-bind", "0045", primary_bind))
    if secondary_bind == "lookup":
        lines.append(b"bootstrap domain=nas lookup_failed errno=-19")
    else:
        lines.append(b"bootstrap_nas subscription=1 full=0")
        lines.append(nas_result("nas-bind", "0045", secondary_bind))
    if primary_bind == "success":
        lines.append(b"bootstrap_nas subscription=0 full=1")
        lines.extend(
            nas_result(domain, message, primary_failures.get(domain, "success"))
            for domain, message, _phase, _required in NAS_FULL_REQUESTS
        )
    if secondary_bind == "success":
        lines.append(b"bootstrap_nas subscription=1 full=1")
        lines.extend(
            nas_result(
                domain, message, secondary_failures.get(domain, "success")
            )
            for domain, message, _phase, _required in NAS_FULL_REQUESTS
        )
    return lines


def inject_nas_trace(
    lines: list[bytes], nas_lines: list[bytes] | None = None
) -> list[bytes]:
    nas_lines = nas_lines if nas_lines is not None else nas_bootstrap_lines()
    return [*lines[:2], *nas_lines, *lines[2:]]


def nas_projection_prefix(
    nas_lines: list[bytes], strategy: str = PAIRED_STRATEGY
) -> list[bytes]:
    settled_lines = fixed_window_prefix_before(
        strategy, b"ims_final_observation phase=entry "
    )
    return inject_nas_trace(settled_lines, nas_lines)


def fixed_window_lines(
    strategy: str,
    ready_slots: frozenset[int] = frozenset(),
    nas_legacy_registration_one: int = 0,
) -> list[bytes]:
    if strategy not in {PAIRED_STRATEGY, QUIET_STRATEGY}:
        raise AssertionError("test strategy is not closed")
    paired = strategy == PAIRED_STRATEGY
    lines = (SOLE_THROUGH_POST_DFS.rstrip(b"\n")).splitlines()
    lines.extend(
        f"imsa_pre_sockets attempt={attempt} status=0 qmi_error=0 registration=0 technology=1 registration_present=1".encode()
        for attempt in range(60)
    )
    lines.append(
        legacy_nas_terminal(
            attempts=7,
            nas_legacy_registration_one=nas_legacy_registration_one,
        )
    )
    lines.append(
        (
            "ims_final_observation phase=entry "
            f"strategy={strategy} slots=16 slot_ms=3000 subslot_ms=1000 "
            "request_deadline_ms=900 max_late_ms=100 window_ms=48000 "
            "scheduled_wds_drains=33 pre_samples=60 "
            "ims_wds_next_transaction=8 imsa_next_transaction=63 "
            "final_age_3s_bucket=absent"
        ).encode()
    )
    ready_samples = 0
    for slot in range(16):
        requests_before = slot if paired else 0
        lines.append(
            (
                "ims_final_observation phase=slot "
                f"strategy={strategy} slot={slot} boundary=slot-start "
                f"wds_drains={2 * slot + 1} "
                f"imsa_registration_requests={requests_before} "
                f"imsa_voice_requests={requests_before} "
                "ims_wds_next_transaction=8"
            ).encode()
        )
        if paired:
            ready = slot in ready_slots
            registration = 2 if ready else 0
            service = 2 if ready else 0
            lines.append(
                (
                    f"imsa_registration attempt={slot} status=0 qmi_error=0 "
                    f"registration={registration} technology=1"
                ).encode()
            )
            lines.append(
                (
                    f"imsa_voice attempt={slot} status=0 qmi_error=0 "
                    f"service={service} technology=1"
                ).encode()
            )
            ready_samples += int(ready)
        requests_after = slot + 1 if paired else 0
        lines.append(
            (
                "ims_final_observation phase=slot "
                f"strategy={strategy} slot={slot} "
                "boundary=slot-post-subslots "
                f"wds_drains={2 * slot + 2} "
                f"imsa_registration_requests={requests_after} "
                f"imsa_voice_requests={requests_after} "
                "ims_wds_next_transaction=8"
            ).encode()
        )
    completion_code = 3 if paired else 4
    request_count = 16 if paired else 0
    transaction_delta = 32 if paired else 0
    lines.append(
        (
            "ims_final_observation phase=terminal "
            f"strategy={strategy} slot=16 boundary=window-end "
            "result=complete final_window_status=0 "
            f"completion_code={completion_code} slots_completed=16 "
            f"wds_drains=33 imsa_registration_requests={request_count} "
            f"imsa_voice_requests={request_count} "
            f"ready_samples={ready_samples} ims_wds_next_transaction=8 "
            f"imsa_transaction_delta={transaction_delta} "
            "final_age_3s_bucket=absent"
        ).encode()
    )
    lines.append(fixed_qmi_cellular_done(nas_legacy_registration_one))
    lines.append(
        (
            "qmi_call_done imss_primary=0 imss_secondary=0 imss_rebind=0 "
            "imsa_init=0 dfs_watch=0 dsd_secondary_rebind=0 admin_wds=0 "
            "dsd_primary_rebind=0 dsd_ims=0 ims_control=0 ims_qos=0 "
            "ims_wds=0 ims_link_observer=0 wds_policy=0 dfs_policy=0 "
            "imsa_pre_sockets=1 dfs_socket_prepare=1 dfs_sockets=1 "
            f"prerequisites_ok=0 imsa_status={completion_code} "
            "dial_authorization=1 outgoing_call=1 incoming_call=1 "
            "android_stack=false target=attended-peer"
        ).encode()
    )
    lines.append(
        b"EXPOSE payload event=payload_done script=/expose-rc lines=80 failures=0"
    )
    return lines


def fixed_window_stream(
    strategy: str,
    ready_slots: frozenset[int] = frozenset(),
    nas_legacy_registration_one: int = 0,
) -> bytes:
    return b"\n".join(
        fixed_window_lines(
            strategy, ready_slots, nas_legacy_registration_one
        )
    ) + b"\n"


def v17_pre_lines(strategy: str) -> list[bytes]:
    if strategy not in PRE_WINDOW_STRATEGIES:
        raise AssertionError("test PRE strategy is not closed")
    query = strategy == QUERY_PRE_STRATEGY
    lines = [
        (
            "imsa_pre_window phase=entry "
            f"strategy={strategy} slots=60 slot_ms=1000 "
            "request_deadline_ms=900 max_late_ms=100 window_ms=60000 "
            "scheduled_imsa_drain_checkpoints=61 "
            "scheduled_ims_wds_drains=2 imsa_drain_checkpoints=1 "
            "ims_wds_drains=1 imsa_next_transaction=3 "
            "ims_wds_next_transaction=8"
        ).encode("ascii")
    ]
    for slot in range(60):
        k = slot + 1
        bit = int(query)
        requests = k if query else 0
        transaction = 3 + k if query else 3
        lines.append(
            (
                "imsa_pre_window phase=slot "
                f"strategy={strategy} slot={slot} boundary=slot-end "
                f"request_sent={bit} response_success={bit} "
                f"registration_present={bit} registration_zero={bit} "
                f"slots_completed={k} imsa_drain_checkpoints={k + 1} "
                "ims_wds_drains=1 "
                f"imsa_registration_requests={requests} "
                f"imsa_response_successes={requests} "
                f"imsa_registration_present={requests} "
                "imsa_registration_nonzero=0 "
                f"imsa_next_transaction={transaction} "
                "ims_wds_next_transaction=8"
            ).encode("ascii")
        )
    requests = 60 if query else 0
    transaction = 63 if query else 3
    lines.extend(
        (
            (
                "imsa_pre_window phase=terminal "
                f"strategy={strategy} slot=60 boundary=window-end "
                "result=complete pre_window_status=0 slots_completed=60 "
                "imsa_drain_checkpoints=61 ims_wds_drains=2 "
                f"imsa_registration_requests={requests} "
                f"imsa_response_successes={requests} "
                f"imsa_registration_present={requests} "
                "imsa_registration_nonzero=0 "
                f"imsa_transaction_delta={requests} "
                "ims_wds_transaction_delta=0 "
                f"imsa_next_transaction={transaction} "
                "ims_wds_next_transaction=8"
            ).encode("ascii"),
            (
                "imsa_pre_window phase=post-delay "
                f"strategy={strategy} delay_ms=8000 result=complete "
                f"imsa_next_transaction={transaction} "
                "ims_wds_next_transaction=8"
            ).encode("ascii"),
        )
    )
    return lines


def v17_final_lines(strategy: str) -> list[bytes]:
    transaction = 63 if strategy == QUERY_PRE_STRATEGY else 3
    lines = [
        (
            "ims_final_observation phase=entry "
            "strategy=quiet-wds-rx-16x3s "
            f"pre_strategy={strategy} slots=16 slot_ms=3000 "
            "subslot_ms=1000 request_deadline_ms=900 max_late_ms=100 "
            "window_ms=48000 scheduled_wds_drains=33 "
            "ims_wds_next_transaction=8 "
            f"imsa_next_transaction={transaction} "
            "final_age_3s_bucket=absent"
        ).encode("ascii")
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
                    f"pre_strategy={strategy} slot={slot} "
                    f"boundary={boundary} wds_drains={drains} "
                    "imsa_registration_requests=0 imsa_voice_requests=0 "
                    "ims_wds_next_transaction=8"
                ).encode("ascii")
            )
    lines.append(
        (
            "ims_final_observation phase=terminal "
            "strategy=quiet-wds-rx-16x3s "
            f"pre_strategy={strategy} slot=16 boundary=window-end "
            "result=complete final_window_status=0 completion_code=4 "
            "slots_completed=16 wds_drains=33 "
            "imsa_registration_requests=0 imsa_voice_requests=0 "
            "ready_samples=0 ims_wds_next_transaction=8 "
            f"imsa_next_transaction={transaction} "
            "imsa_transaction_delta=0 final_age_3s_bucket=absent"
        ).encode("ascii")
    )
    return lines


def v17_qmi_call_done() -> bytes:
    return (
        b"qmi_call_done imss_primary=0 imss_secondary=0 imss_rebind=0 "
        b"imsa_init=0 dfs_watch=0 dsd_secondary_rebind=0 admin_wds=0 "
        b"dsd_primary_rebind=0 dsd_ims=0 ims_control=0 ims_qos=0 "
        b"ims_wds=0 ims_link_observer=0 wds_policy=0 dfs_policy=0 "
        b"imsa_pre_window_status=0 dfs_socket_prepare=1 dfs_sockets=1 "
        b"prerequisites_ok=0 imsa_status=4 dial_authorization=1 "
        b"outgoing_call=1 incoming_call=1 android_stack=false "
        b"target=diagnostic-none"
    )


def v17_lines(
    strategy: str, nas_legacy_registration_one: int = 0
) -> list[bytes]:
    return [
        *SOLE_THROUGH_POST_DFS.rstrip(b"\n").splitlines(),
        *v17_pre_lines(strategy),
        *nas_bootstrap_lines(),
        legacy_nas_terminal(
            attempts=7,
            nas_legacy_registration_one=nas_legacy_registration_one,
        ),
        *v17_final_lines(strategy),
        fixed_qmi_cellular_done(nas_legacy_registration_one),
        v17_qmi_call_done(),
        b"EXPOSE payload event=payload_done script=/expose-rc lines=80 failures=0",
    ]


def v17_stream(
    strategy: str, nas_legacy_registration_one: int = 0
) -> bytes:
    return b"\n".join(v17_lines(strategy, nas_legacy_registration_one)) + b"\n"


def reduced_v17(source: bytes, strategy: str) -> dict[str, int]:
    output = reduce_stream(
        BytesIO(source),
        FINAL_OBSERVATION_EXPERIMENT,
        strategy,
        HOST_REDUCTION_CONTRACT,
    )
    return {
        key: int(value)
        for key, value in (
            line.split("=", 1) for line in output.decode("ascii").splitlines()
        )
    }


def v17_pre_invalid(
    strategy: str,
    slot: int,
    boundary: str,
    reason: str,
    failed_check: str,
    progress: tuple[int, int, int, int, int, int, int, int],
    *,
    status: int = 1,
    entry_imsa_drain_projection: tuple[str, int] | None = None,
) -> bytes:
    c, d, w, q, u, v, n, transaction = progress
    marker = (
        "imsa_pre_window phase=invalid "
        f"strategy={strategy} slot={slot} boundary={boundary} "
        f"reason={reason} failed_check={failed_check} "
        f"pre_window_status={status} slots_completed={c} "
        f"imsa_drain_checkpoints={d} ims_wds_drains={w} "
        f"imsa_registration_requests={q} imsa_response_successes={u} "
        f"imsa_registration_present={v} imsa_registration_nonzero={n} "
        f"imsa_next_transaction={transaction} ims_wds_next_transaction=8"
    )
    if entry_imsa_drain_projection is not None:
        failure_class, indications_consumed = entry_imsa_drain_projection
        marker += (
            f" entry_imsa_drain_failure_class={failure_class} "
            "entry_imsa_indications_consumed="
            f"{indications_consumed}"
        )
    return marker.encode("ascii")


def v17_final_invalid(
    pre_strategy: str,
    *,
    failed_check: str,
    ims_wds_next_transaction: int,
    reason: str = "prerequisite",
    slot: int = -1,
    boundary: str = "entry",
    status: int = 1,
    slots_completed: int = 0,
    wds_drains: int = 0,
    imsa_next_transaction: int | None = None,
    final_age_3s_bucket: str = "absent",
) -> bytes:
    transaction = (
        63 if pre_strategy == QUERY_PRE_STRATEGY else 3
    ) if imsa_next_transaction is None else imsa_next_transaction
    return (
        "ims_final_observation phase=invalid "
        "strategy=quiet-wds-rx-16x3s "
        f"pre_strategy={pre_strategy} slot={slot} boundary={boundary} "
        f"reason={reason} failed_check={failed_check} "
        f"final_window_status={status} slots_completed={slots_completed} "
        f"wds_drains={wds_drains} imsa_registration_requests=0 "
        "imsa_voice_requests=0 "
        f"imsa_next_transaction={transaction} "
        f"ims_wds_next_transaction={ims_wds_next_transaction} "
        f"final_age_3s_bucket={final_age_3s_bucket}"
    ).encode("ascii")


def pre_wds_failure_marker(
    attempt: int,
    boundary: str,
    kind: str,
    *,
    bearer_age_5s_bucket: str | None = None,
) -> bytes:
    if kind == "drain":
        state = (
            "status=connected reconfiguration=0 wrong_family=0 recovered=0 "
            "current_connected=1 malformed=0 drain=1 "
            "cause_shape=none basic_end=absent verbose_type=absent "
            "verbose_end=absent bearer_age_5s_bucket=absent "
            "final_age_3s_bucket=absent"
        )
    elif kind == "semantic":
        bearer_age = (
            "12" if attempt == 60 else "6"
        ) if bearer_age_5s_bucket is None else bearer_age_5s_bucket
        state = (
            "status=disconnected reconfiguration=0 wrong_family=0 "
            "recovered=0 current_connected=0 malformed=0 drain=0 "
            "cause_shape=none basic_end=absent verbose_type=absent "
            f"verbose_end=absent bearer_age_5s_bucket={bearer_age} "
            "final_age_3s_bucket=absent"
        )
    else:
        raise AssertionError("test WDS failure kind is not closed")
    return (
        "ims_wds result=connection-continuity-invalid phase=pre-window "
        f"attempt={attempt} boundary={boundary} {state}"
    ).encode("ascii")


def pre_connected_wds_failure_marker(
    attempt: int, boundary: str, kind: str, recovered: int
) -> bytes:
    if kind == "drain":
        reconfiguration = 0
        drain = 1
    elif kind == "semantic":
        reconfiguration = 1
        drain = 0
    else:
        raise AssertionError("test connected WDS failure kind is not closed")
    return (
        "ims_wds result=connection-continuity-invalid phase=pre-window "
        f"attempt={attempt} boundary={boundary} status=connected "
        f"reconfiguration={reconfiguration} wrong_family=0 "
        f"recovered={recovered} current_connected=1 malformed=0 "
        f"drain={drain} cause_shape=none basic_end=absent "
        "verbose_type=absent verbose_end=absent "
        "bearer_age_5s_bucket=absent final_age_3s_bucket=absent"
    ).encode("ascii")


def expected_pre_wds_failure_suffix(kind: str, attempt: int) -> bytes:
    if kind == "drain":
        return (
            b" status=connected reconfiguration=0 wrong_family=0 recovered=0 "
            b"current_connected=1 malformed=0 drain=1 cause_shape=none "
            b"basic_end=absent verbose_type=absent verbose_end=absent "
            b"bearer_age_5s_bucket=absent"
        )
    if kind == "semantic":
        bearer_age = 12 if attempt == 60 else 6
        return (
            b" status=disconnected reconfiguration=0 wrong_family=0 "
            b"recovered=0 current_connected=0 malformed=0 drain=0 "
            b"cause_shape=none basic_end=absent verbose_type=absent "
            b"verbose_end=absent bearer_age_5s_bucket="
            + str(bearer_age).encode("ascii")
        )
    raise AssertionError("test WDS failure kind is not closed")


def expected_v17_pre_suffix(
    strategy: str,
    status: int,
    legacy_attempts: int,
    *,
    actual_transaction: int | None = None,
) -> bytes:
    if status == 0:
        query = strategy == QUERY_PRE_STRATEGY
        requests = 60 if query else 0
        return (
            f" pre_strategy={strategy} imsa_pre_window_status=0 "
            "imsa_pre_post_delay=1 imsa_pre_slots_completed=60 "
            "imsa_pre_drain_checkpoints=61 ims_wds_pre_window_drains=2 "
            f"imsa_pre_registration_requests={requests} "
            f"imsa_pre_response_successes={requests} "
            f"imsa_pre_registration_present={requests} "
            "imsa_pre_registration_nonzero=0 "
            f"imsa_pre_transaction_delta={requests} "
            "ims_wds_pre_window_transaction_delta=0 "
            f"imsa_pre_final_transaction={63 if query else 3} "
            f"legacy_nas_attempts={legacy_attempts}"
        ).encode("ascii")
    if status != 3 or actual_transaction not in {0, 1, 2, 3}:
        raise AssertionError("test no-PRE suffix is outside its closed domain")
    return (
        f" pre_strategy={strategy} imsa_pre_window_status=3 "
        "imsa_pre_post_delay=0 imsa_pre_slots_completed=0 "
        "imsa_pre_drain_checkpoints=0 ims_wds_pre_window_drains=0 "
        "imsa_pre_registration_requests=0 imsa_pre_response_successes=0 "
        "imsa_pre_registration_present=0 imsa_pre_registration_nonzero=0 "
        "imsa_pre_transaction_delta=0 "
        "ims_wds_pre_window_transaction_delta=0 "
        f"imsa_pre_final_transaction={actual_transaction} "
        f"legacy_nas_attempts={legacy_attempts}"
    ).encode("ascii")


def expected_v17_final_error_detail(
    strategy: str,
    failed_check: str,
    ims_wds_next_transaction: int,
    pre_status: int,
    legacy_attempts: int,
    *,
    actual_transaction: int | None = None,
) -> bytes:
    return (
        "strategy=quiet-wds-rx-16x3s slot=-1 boundary=entry "
        f"reason=prerequisite failed_check={failed_check} "
        "final_window_status=1 slots_completed=0 wds_drains=0 "
        "imsa_registration_requests=0 imsa_voice_requests=0 "
        f"ims_wds_next_transaction={ims_wds_next_transaction} "
        "final_age_3s_bucket=absent"
    ).encode("ascii") + expected_v17_pre_suffix(
        strategy,
        pre_status,
        legacy_attempts,
        actual_transaction=actual_transaction,
    )


def fixed_window_prefix_before(strategy: str, marker: bytes) -> list[bytes]:
    lines = fixed_window_lines(strategy)
    matches = [index for index, line in enumerate(lines) if marker in line]
    if len(matches) != 1:
        raise AssertionError("test marker must identify exactly one line")
    return lines[: matches[0]]


def fixed_invalid_marker(
    strategy: str,
    slot: int,
    boundary: str,
    reason: str,
    slots_completed: int,
    wds_drains: int,
    registration_requests: int,
    voice_requests: int,
    *,
    failed_check: str = "none",
    ims_wds_next_transaction: int = 8,
    final_age_3s_bucket: str = "absent",
) -> bytes:
    status = 2 if reason == "wds-continuity" else 1
    return (
        "ims_final_observation phase=invalid "
        f"strategy={strategy} slot={slot} boundary={boundary} reason={reason} "
        f"failed_check={failed_check} "
        f"final_window_status={status} slots_completed={slots_completed} "
        f"wds_drains={wds_drains} "
        f"imsa_registration_requests={registration_requests} "
        f"imsa_voice_requests={voice_requests} "
        f"ims_wds_next_transaction={ims_wds_next_transaction} "
        f"final_age_3s_bucket={final_age_3s_bucket}"
    ).encode("ascii")


def nas_prerequisite_marker(
    strategy: str,
    failed_check: str = "bootstrap-init-nas-primary",
) -> bytes:
    return fixed_invalid_marker(
        strategy,
        -1,
        "entry",
        "prerequisite",
        0,
        0,
        0,
        0,
        failed_check=failed_check,
        ims_wds_next_transaction=8,
    )


def fixed_continuity_marker(
    slot: int,
    boundary: str,
    final_age_3s_bucket: str,
    *,
    verbose_type: str = "cm",
    verbose_end: str = "protocol-timeout",
) -> bytes:
    return (
        "ims_wds result=connection-continuity-invalid "
        f"phase=final-observation attempt={slot} boundary={boundary} "
        "status=disconnected reconfiguration=0 wrong_family=0 recovered=0 "
        "current_connected=0 malformed=0 drain=0 "
        "cause_shape=verbose basic_end=absent "
        f"verbose_type={verbose_type} verbose_end={verbose_end} "
        "bearer_age_5s_bucket=24plus "
        f"final_age_3s_bucket={final_age_3s_bucket}"
    ).encode("ascii")


def v17_final_continuity_marker(
    slot: int,
    boundary: str,
    final_age_3s_bucket: str,
    bearer_age_5s_bucket: str,
    *,
    connected: bool = False,
) -> bytes:
    if connected:
        state = (
            "status=connected reconfiguration=1 wrong_family=0 recovered=0 "
            "current_connected=1 malformed=0 drain=0 cause_shape=none "
            "basic_end=absent verbose_type=absent verbose_end=absent"
        )
    else:
        state = (
            "status=disconnected reconfiguration=0 wrong_family=0 recovered=0 "
            "current_connected=0 malformed=0 drain=0 cause_shape=none "
            "basic_end=absent verbose_type=absent verbose_end=absent"
        )
    return (
        "ims_wds result=connection-continuity-invalid "
        f"phase=final-observation attempt={slot} boundary={boundary} "
        f"{state} bearer_age_5s_bucket={bearer_age_5s_bucket} "
        f"final_age_3s_bucket={final_age_3s_bucket}"
    ).encode("ascii")


def fixed_nonsemantic_drain_continuity_marker(
    slot: int, boundary: str, status: str
) -> bytes:
    if status not in {"connected", "none"}:
        raise AssertionError("test status is not a clean observer state")
    current_connected = 1 if status == "connected" else 0
    return (
        "ims_wds result=connection-continuity-invalid "
        f"phase=final-observation attempt={slot} boundary={boundary} "
        f"status={status} reconfiguration=0 wrong_family=0 recovered=0 "
        f"current_connected={current_connected} malformed=0 drain=1 "
        "cause_shape=none basic_end=absent verbose_type=absent "
        "verbose_end=absent bearer_age_5s_bucket=absent "
        "final_age_3s_bucket=absent"
    ).encode("ascii")


def reduced_fixed(
    text: bytes, strategy: str
) -> dict[str, int]:
    return {
        key: int(value)
        for key, value in (
            line.split("=", 1)
            for line in reduce_stream(
                BytesIO(text), FINAL_EXPERIMENT, strategy
            ).decode("ascii").splitlines()
        )
    }


def reduced(text: bytes) -> dict[str, int]:
    return {
        key: int(value)
        for key, value in (
            line.split("=", 1)
            for line in reduce_stream(BytesIO(text)).decode("ascii").splitlines()
        )
    }


class LegacyNativeImsReducerExamples:
    def test_projects_only_fixed_safe_facts(self) -> None:
        source = b"\n".join(
            (
                b"untrusted imsi=15555550123",
                b"qmi_cellular_begin transport=qrtr android_stack=false",
                b"qmi_cellular_mode ims_bootstrap_diagnostic=1 call_action=compile-time-disabled target_credit=none",
                b"ims_wds phase=status attempt=0 status=2",
                b"ims_wds phase=settings-immediate-diagnostic owner=ims-ipv6 transaction=8 status=0 qmi_error=0",
                b"wds_policy phase=settings-diagnostic status=0 qmi_error=0 bytes=76",
                b"wds_policy result=ready mux=2 family=ipv6 dormancy_bytes=18 fd=33",
                b"bootstrap domain=dfs-policy-endpoint message=0x0021 status=0 qmi_error=0 bytes=14",
                b"bootstrap domain=dfs-policy-ipv6 message=0x0021 status=0 qmi_error=0 bytes=14",
                b"bootstrap domain=dfs-policy-enable message=0x002b status=0 qmi_error=0 bytes=14",
                b"bootstrap domain=dfs-policy-indications message=0x0003 status=0 qmi_error=0 bytes=14",
                b"bootstrap domain=dfs-policy-query message=0x002a status=0 qmi_error=0 bytes=18",
                b"ims_wds phase=settings-post-dfs-diagnostic owner=ims-ipv6 transaction=9 status=0 qmi_error=0",
                b"imsa_pre_sockets attempt=0 status=0 qmi_error=0 registration=1 technology=1 registration_present=1",
                b"dfs_socket_query index=0 modem_items=32 native_matches=0 result=replied",
                b"imsa_registration attempt=0 status=0 qmi_error=0 registration=2 technology=1",
                b"imsa_voice attempt=0 status=0 qmi_error=0 service=2 technology=1",
                b"imsa_ready registration=registered service=available technology=wwan",
                b"voice_dial result=compile-time-disabled diagnostic_bootstrap_only=1",
                b"qmi_cellular_done pdc_primary=0 pdc_secondary=0 pdc_qms=0 time_sync=0 voice_global=0 voice_primary=0 voice_secondary=0 nas_primary=0 nas_secondary=0 wds_primary=0 wds_secondary=0 dsd_primary=0 dsd_secondary=0 uim_primary=0 uim=0 provisioning=0 dpm=0 wda=0 ipa=0 ipa_filter=0 syshealth=0 dms=0 nas=0 wds=0 ui_config=0 ui_proof=0",
                b"qmi_call_done imss_primary=0 imss_secondary=0 imss_rebind=0 imsa_init=0 dfs_watch=0 dsd_secondary_rebind=0 admin_wds=0 dsd_primary_rebind=0 dsd_ims=0 ims_control=0 ims_qos=0 ims_wds=0 ims_link_observer=0 wds_policy=0 dfs_policy=0 imsa_pre_sockets=0 dfs_socket_prepare=0 dfs_sockets=0 prerequisites_ok=1 imsa_status=0 dial_authorization=1 outgoing_call=1 incoming_call=1 android_stack=false target=attended-peer",
                b"EXPOSE payload event=payload_done script=/expose-rc lines=80 failures=0",
            )
        )
        result = reduced(source)
        self.assertEqual(result["qmi_begin"], 1)
        self.assertEqual(result["diagnostic_mode"], 1)
        self.assertEqual(result["ims_owner_connection_status_request_success"], 1)
        self.assertEqual(result["ims_owner_connected_indication_success"], 0)
        self.assertEqual(result["ims_owner_immediate_settings_transaction"], 8)
        self.assertEqual(result["wds_policy_settings_success"], 1)
        self.assertEqual(result["dfs_policy_success_steps"], 5)
        self.assertEqual(result["ims_owner_post_dfs_settings_success"], 1)
        self.assertEqual(result["ims_owner_post_dfs_settings_transaction"], 9)
        self.assertEqual(result["imsa_pre_registration_max"], 1)
        self.assertEqual(result["imsa_registration_max"], 2)
        self.assertEqual(result["imsa_voice_samples"], 1)
        self.assertEqual(result["imsa_voice_available_wwan_samples"], 1)
        self.assertEqual(result["imsa_ready"], 1)
        self.assertEqual(result["voice_dial_records"], 0)
        self.assertEqual(result["voice_dial_disabled_records"], 1)
        self.assertEqual(result["dsd_initial_success"], 1)
        self.assertEqual(result["ims_upstream_chain_success"], 1)
        self.assertEqual(result["imsa_pre_gate_success"], 1)
        self.assertEqual(result["dfs_socket_path_success"], 1)
        self.assertEqual(result["imsa_final_status_success"], 1)
        self.assertEqual(result["diagnostic_call_path_disabled"], 1)
        self.assertEqual(result["qmi_call_done"], 1)
        self.assertEqual(result["qmi_cellular_done"], 1)
        output = reduce_stream(BytesIO(source))
        self.assertNotIn(b"15555550123", output)
        self.assertNotIn(b"imsi", output)

    def test_unknown_malformed_and_secret_shaped_lines_are_not_echoed(self) -> None:
        secret = b"2025550123"
        source = (
            b"imsa_registration attempt=0 status=0 qmi_error=0 "
            b"registration=" + secret + b" technology=1\n"
        )
        with self.assertRaises(ReduceError):
            reduce_stream(BytesIO(source))
        safe_output = reduce_stream(
            BytesIO(
                b"voice_dial target=automated-test-peer digits=9 status=0\n"
                b"raw=" + secret + b"\n"
            )
        )
        self.assertNotIn(secret, safe_output)
        result = {
            key: int(value)
            for key, value in (
                line.split("=", 1)
                for line in safe_output.decode("ascii").splitlines()
            )
        }
        self.assertEqual(result["voice_dial_records"], 1)

    def test_prefixed_and_failed_imsa_records_cannot_earn_samples(self) -> None:
        prefixed = (
            b"noise imsa_pre_sockets attempt=0 status=0 qmi_error=0 "
            b"registration=2 technology=1 registration_present=1\n"
        )
        self.assertEqual(reduced(prefixed)["imsa_pre_samples"], 0)
        prefix = b"\n".join(
            (
                b"qmi_cellular_begin transport=qrtr android_stack=false",
                b"qmi_cellular_mode ims_bootstrap_diagnostic=1 call_action=compile-time-disabled target_credit=none",
                b"ims_wds phase=status attempt=0 status=2",
                b"ims_wds phase=settings-immediate-diagnostic owner=ims-ipv6 transaction=8 status=0 qmi_error=0",
                b"wds_policy result=ready mux=2 family=ipv6 dormancy_bytes=18 fd=33",
                b"bootstrap domain=dfs-policy-endpoint message=0x0021 status=0 qmi_error=0 bytes=14",
                b"bootstrap domain=dfs-policy-ipv6 message=0x0021 status=0 qmi_error=0 bytes=14",
                b"bootstrap domain=dfs-policy-enable message=0x002b status=0 qmi_error=0 bytes=14",
                b"bootstrap domain=dfs-policy-indications message=0x0003 status=0 qmi_error=0 bytes=14",
                b"bootstrap domain=dfs-policy-query message=0x002a status=0 qmi_error=0 bytes=18",
            )
        ) + b"\n"
        failed = prefix + (
            b"imsa_pre_sockets attempt=0 status=1 qmi_error=42 "
            b"registration=4294967295 technology=4294967295 "
            b"registration_present=0\n"
        )
        result = reduced(failed)
        self.assertEqual(result["imsa_pre_samples"], 0)
        self.assertEqual(result["imsa_query_failures"], 1)

    def test_overlong_unterminated_line_fails_at_the_line_bound(self) -> None:
        with self.assertRaises(ReduceError):
            reduce_stream(BytesIO(b"x" * (64 * 1024 + 1)))

    def test_duplicate_dfs_phase_fails_closed(self) -> None:
        source = (
            b"qmi_cellular_begin transport=qrtr android_stack=false\n"
            b"qmi_cellular_mode ims_bootstrap_diagnostic=1 call_action=compile-time-disabled target_credit=none\n"
            b"ims_wds phase=status attempt=0 status=2\n"
            b"ims_wds phase=settings-immediate-diagnostic owner=ims-ipv6 transaction=8 status=0 qmi_error=0\n"
            b"wds_policy result=ready mux=2 family=ipv6 dormancy_bytes=18 fd=33\n"
            b"bootstrap domain=dfs-policy-endpoint message=0x0021 status=0 qmi_error=0 bytes=14\n"
            b"bootstrap domain=dfs-policy-endpoint message=0x0021 status=0 qmi_error=0 bytes=14\n"
        )
        with self.assertRaises(ReduceError):
            reduce_stream(BytesIO(source))

    def test_post_dfs_settings_marker_is_exact_ordered_and_unique(self) -> None:
        prefix = b"\n".join(
            (
                b"qmi_cellular_begin transport=qrtr android_stack=false",
                b"qmi_cellular_mode ims_bootstrap_diagnostic=1 call_action=compile-time-disabled target_credit=none",
                b"ims_wds phase=status attempt=0 status=2",
                b"ims_wds phase=settings-immediate-diagnostic owner=ims-ipv6 transaction=8 status=0 qmi_error=0",
                b"wds_policy result=ready mux=2 family=ipv6 dormancy_bytes=18 fd=33",
                b"bootstrap domain=dfs-policy-endpoint message=0x0021 status=0 qmi_error=0 bytes=14",
                b"bootstrap domain=dfs-policy-ipv6 message=0x0021 status=0 qmi_error=0 bytes=14",
                b"bootstrap domain=dfs-policy-enable message=0x002b status=0 qmi_error=0 bytes=14",
                b"bootstrap domain=dfs-policy-indications message=0x0003 status=0 qmi_error=0 bytes=14",
                b"bootstrap domain=dfs-policy-query message=0x002a status=0 qmi_error=0 bytes=18",
            )
        ) + b"\n"
        marker = (
            b"ims_wds phase=settings-post-dfs-diagnostic owner=ims-ipv6 "
            b"transaction=9 status=0 qmi_error=0\n"
        )
        self.assertEqual(
            reduced(prefix + marker)["ims_owner_post_dfs_settings_success"], 1
        )
        for invalid in (
            marker + marker,
            marker.replace(b"qmi_error=0", b"qmi_error=1"),
            marker.replace(b"transaction=9", b"transaction=8"),
        ):
            with self.assertRaises(ReduceError) as raised:
                reduce_stream(BytesIO(prefix + invalid))
            self.assertEqual(
                raised.exception.code,
                ErrorCode.IMS_OWNER_POST_DFS_SETTINGS_CONTRACT,
            )
        with self.assertRaises(ReduceError):
            reduce_stream(BytesIO(marker + prefix))
        replayed = prefix + b"EXPOSE payload " + marker
        self.assertEqual(
            reduced(replayed)["ims_owner_post_dfs_settings_success"], 0
        )

    def test_active_query_and_passive_indication_schedules_are_exclusive(self) -> None:
        prefix = (
            b"qmi_cellular_begin transport=qrtr android_stack=false\n"
            b"qmi_cellular_mode ims_bootstrap_diagnostic=1 call_action=compile-time-disabled target_credit=none\n"
        )
        active = (
            b"ims_wds phase=status attempt=0 status=2\n"
            b"ims_wds phase=settings-immediate-diagnostic owner=ims-ipv6 transaction=8 status=0 qmi_error=0\n"
        )
        passive = (
            b"ims_wds phase=status-indication owner=ims-ipv6 status=2 "
            b"reconfiguration=0 family=ipv6-or-unspecified next_transaction=7\n"
            b"ims_wds phase=settings-immediate-diagnostic owner=ims-ipv6 transaction=7 status=0 qmi_error=0\n"
        )
        active_result = reduced(prefix + active)
        self.assertEqual(
            active_result["ims_owner_connection_status_request_success"], 1
        )
        self.assertEqual(
            active_result["ims_owner_connected_indication_success"], 0
        )
        self.assertEqual(
            active_result["ims_owner_immediate_settings_transaction"], 8
        )
        passive_result = reduced(prefix + passive)
        self.assertEqual(
            passive_result["ims_owner_connection_status_request_success"], 0
        )
        self.assertEqual(
            passive_result["ims_owner_connected_indication_success"], 1
        )
        self.assertEqual(
            passive_result["ims_owner_immediate_settings_transaction"], 7
        )

        invalid = (
            active + passive,
            passive.replace(b"next_transaction=7", b"next_transaction=8"),
            passive.replace(b"transaction=7", b"transaction=8"),
            active.replace(b"attempt=0", b"attempt=1"),
        )
        for records in invalid:
            with self.subTest(records=records):
                with self.assertRaises(ReduceError):
                    reduce_stream(BytesIO(prefix + records))

        replayed = prefix + (
            b"EXPOSE payload ims_wds phase=status-indication owner=ims-ipv6 "
            b"status=2 reconfiguration=0 family=ipv6-or-unspecified "
            b"next_transaction=7\n"
        )
        result = reduced(replayed)
        self.assertEqual(result["ims_owner_connected_indication_success"], 0)
        self.assertEqual(result["ims_owner_immediate_settings_transaction"], 0)

    def test_expected_experiment_closes_wds_settings_schedule(self) -> None:
        active_immediate = BEGIN_MODE + (
            b"ims_wds phase=status attempt=0 status=2\n"
            b"ims_wds phase=settings-immediate-diagnostic owner=ims-ipv6 "
            b"transaction=8 status=0 qmi_error=0\n"
        ) + ACTIVE_OWNER_READY
        settings = (
            b"wds_policy phase=settings-diagnostic status=0 qmi_error=0 "
            b"bytes=76\n"
        )
        ready = (
            b"wds_policy result=ready mux=2 family=ipv6 "
            b"dormancy_bytes=18 fd=33\n"
        )
        reduce_stream(
            BytesIO(active_immediate + settings + ready),
            "all-settings-read-only",
        )
        with self.assertRaises(ReduceError) as raised:
            reduce_stream(
                BytesIO(active_immediate + ready),
                "all-settings-read-only",
            )
        self.assertEqual(raised.exception.code, ErrorCode.WDS_READY_CONTRACT)
        with self.assertRaises(ReduceError) as raised:
            reduce_stream(
                BytesIO(active_immediate + settings),
                "disabled-baseline",
            )
        self.assertEqual(raised.exception.code, ErrorCode.WDS_SETTINGS_CONTRACT)
        with self.assertRaises(ReduceError) as raised:
            reduce_stream(
                BytesIO(BEGIN_MODE + settings + active_immediate[len(BEGIN_MODE) :]),
                "all-settings-read-only",
            )
        self.assertEqual(raised.exception.code, ErrorCode.WDS_SETTINGS_CONTRACT)

    def test_sole_post_dfs_arm_closes_deferred_owner_and_link_schedule(self) -> None:
        experiment = (
            "ims-owner-passive-connected-sole-post-dfs-settings-read-only"
        )
        result = {
            key: int(value)
            for key, value in (
                line.split("=", 1)
                for line in reduce_stream(
                    BytesIO(SOLE_THROUGH_POST_DFS + PRE_ZERO), experiment
                )
                .decode("ascii")
                .splitlines()
            )
        }
        self.assertEqual(result["ims_owner_connected_indication_success"], 1)
        self.assertEqual(result["ims_owner_immediate_settings_transaction"], 0)
        self.assertEqual(result["ims_owner_post_dfs_settings_success"], 1)
        self.assertEqual(result["ims_owner_post_dfs_settings_transaction"], 7)

        missing_link = SOLE_THROUGH_DFS + SOLE_POST_DFS_SETTINGS + PRE_ZERO
        reordered_ready = (
            BEGIN_MODE
            + PASSIVE_CONNECTION
            + SOLE_SETTINGS_DEFERRED
            + b"wds_policy result=ready mux=2 family=ipv6 "
              b"dormancy_bytes=18 fd=33\n"
            + SOLE_OWNER_READY
        )
        wrong_transaction = SOLE_THROUGH_DFS + SOLE_POST_DFS_SETTINGS.replace(
            b"transaction=7", b"transaction=8"
        )
        immediate_instead = SOLE_THROUGH_DFS.replace(
            SOLE_SETTINGS_DEFERRED + SOLE_OWNER_READY,
            b"ims_wds phase=settings-immediate-diagnostic owner=ims-ipv6 "
            b"transaction=7 status=0 qmi_error=0\n"
            + PASSIVE_OWNER_READY,
        )
        for source in (
            missing_link,
            reordered_ready,
            wrong_transaction,
            immediate_instead,
            SOLE_THROUGH_POST_DFS + SOLE_POST_DFS_LINK,
        ):
            with self.subTest(source=source):
                with self.assertRaises(ReduceError):
                    reduce_stream(BytesIO(source), experiment)

        with self.assertRaises(ReduceError) as raised:
            reduce_stream(
                BytesIO(
                    BEGIN_MODE
                    + PASSIVE_CONNECTION
                    + SOLE_SETTINGS_DEFERRED
                    + SOLE_OWNER_READY
                ),
                "ims-owner-passive-connected-post-dfs-settings-read-only",
            )
        self.assertIn(
            raised.exception.code,
            {
                ErrorCode.IMS_OWNER_SETTINGS_DEFERRED_CONTRACT,
                ErrorCode.IMS_OWNER_READY_CONTRACT,
            },
        )

        post_dfs_poison = cause_marker(
            b"ims_wds result=connection-continuity-invalid "
            b"phase=settings-post-dfs attempt=-1 boundary=response-observer "
            b"status=disconnected reconfiguration=0 wrong_family=0 "
            b"recovered=0 current_connected=0 malformed=0 drain=0\n",
            CAUSE_NONCONNECTED,
        )
        with self.assertRaises(ContinuityError):
            reduce_stream(
                BytesIO(SOLE_THROUGH_DFS + post_dfs_poison), experiment
            )

        immediate_poison = post_dfs_poison.replace(
            b"phase=settings-post-dfs", b"phase=settings-immediate"
        )
        with self.assertRaises(ReduceError) as raised:
            reduce_stream(
                BytesIO(BEGIN_MODE + PASSIVE_CONNECTION + immediate_poison),
                experiment,
            )
        self.assertEqual(
            raised.exception.code, ErrorCode.IMS_WDS_CONTINUITY_ORDER
        )
    def test_partial_or_reordered_completion_records_earn_no_chain_credit(self) -> None:
        source = (
            b"qmi_call_done imss_primary=0 imss_secondary=0\n"
            b"qmi_cellular_done dsd_primary=0 dsd_secondary=0\n"
        )
        with self.assertRaises(ReduceError):
            reduce_stream(BytesIO(source))

    def test_complete_timeout_accepts_run112_absent_voice_fields(self) -> None:
        lines = [
            b"qmi_cellular_begin transport=qrtr android_stack=false",
            b"qmi_cellular_mode ims_bootstrap_diagnostic=1 call_action=compile-time-disabled target_credit=none",
            b"ims_wds phase=status attempt=0 status=2",
            b"ims_wds phase=settings-immediate-diagnostic owner=ims-ipv6 transaction=8 status=0 qmi_error=0",
            b"wds_policy result=ready mux=2 family=ipv6 dormancy_bytes=18 fd=33",
            b"bootstrap domain=dfs-policy-endpoint message=0x0021 status=0 qmi_error=0 bytes=14",
            b"bootstrap domain=dfs-policy-ipv6 message=0x0021 status=0 qmi_error=0 bytes=14",
            b"bootstrap domain=dfs-policy-enable message=0x002b status=0 qmi_error=0 bytes=14",
            b"bootstrap domain=dfs-policy-indications message=0x0003 status=0 qmi_error=0 bytes=14",
            b"bootstrap domain=dfs-policy-query message=0x002a status=0 qmi_error=0 bytes=18",
        ]
        lines.extend(
            f"imsa_pre_sockets attempt={attempt} status=0 qmi_error=0 registration=0 technology=1 registration_present=1".encode()
            for attempt in range(60)
        )
        for attempt in range(16):
            lines.append(
                f"imsa_registration attempt={attempt} status=0 qmi_error=0 registration=0 technology=1".encode()
            )
            lines.append(
                f"imsa_voice attempt={attempt} status=0 qmi_error=0 service={2**32 - 1} technology={2**32 - 1}".encode()
            )
        lines.extend(
            (
                b"imsa_ready result=timeout registration_required=2 service_required=2 technology_required=1",
                b"qmi_cellular_done pdc_primary=0 pdc_secondary=0 pdc_qms=0 time_sync=0 voice_global=0 voice_primary=0 voice_secondary=0 nas_primary=0 nas_secondary=0 wds_primary=0 wds_secondary=0 dsd_primary=0 dsd_secondary=0 uim_primary=0 uim=0 provisioning=0 dpm=0 wda=0 ipa=0 ipa_filter=0 syshealth=0 dms=0 nas=0 wds=0 ui_config=0 ui_proof=0",
                b"qmi_call_done imss_primary=0 imss_secondary=0 imss_rebind=0 imsa_init=0 dfs_watch=0 dsd_secondary_rebind=0 admin_wds=0 dsd_primary_rebind=0 dsd_ims=0 ims_control=0 ims_qos=0 ims_wds=0 ims_link_observer=0 wds_policy=0 dfs_policy=0 imsa_pre_sockets=1 dfs_socket_prepare=1 dfs_sockets=1 prerequisites_ok=0 imsa_status=1 dial_authorization=1 outgoing_call=1 incoming_call=1 android_stack=false target=attended-peer",
                b"EXPOSE payload event=payload_done script=/expose-rc lines=80 failures=0",
            )
        )
        result = reduced(b"\n".join(lines) + b"\n")
        self.assertEqual(result["imsa_pre_samples"], 60)
        self.assertEqual(result["imsa_registration_samples"], 16)
        self.assertEqual(result["imsa_voice_samples"], 16)
        self.assertEqual(result["imsa_voice_available_wwan_samples"], 0)
        self.assertEqual(result["imsa_timeout"], 1)
        self.assertEqual(result["imsa_final_status_success"], 0)
        self.assertEqual(result["dfs_socket_query_batches"], 0)

    def test_missing_technology_keeps_present_registration_credit(self) -> None:
        missing = 2**32 - 1
        source = b"\n".join(
            (
                b"qmi_cellular_begin transport=qrtr android_stack=false",
                b"qmi_cellular_mode ims_bootstrap_diagnostic=1 call_action=compile-time-disabled target_credit=none",
                b"ims_wds phase=status attempt=0 status=2",
                b"ims_wds phase=settings-immediate-diagnostic owner=ims-ipv6 transaction=8 status=0 qmi_error=0",
                b"wds_policy result=ready mux=2 family=ipv6 dormancy_bytes=18 fd=33",
                b"bootstrap domain=dfs-policy-endpoint message=0x0021 status=0 qmi_error=0 bytes=14",
                b"bootstrap domain=dfs-policy-ipv6 message=0x0021 status=0 qmi_error=0 bytes=14",
                b"bootstrap domain=dfs-policy-enable message=0x002b status=0 qmi_error=0 bytes=14",
                b"bootstrap domain=dfs-policy-indications message=0x0003 status=0 qmi_error=0 bytes=14",
                b"bootstrap domain=dfs-policy-query message=0x002a status=0 qmi_error=0 bytes=18",
                f"imsa_pre_sockets attempt=0 status=0 qmi_error=0 registration=1 technology={missing} registration_present=1".encode(),
                b"dfs_socket_query index=0 modem_items=32 native_matches=0 result=replied",
                f"imsa_registration attempt=0 status=0 qmi_error=0 registration=2 technology={missing}".encode(),
                f"imsa_voice attempt=0 status=0 qmi_error=0 service=2 technology={missing}".encode(),
                b"imsa_ready result=timeout registration_required=2 service_required=2 technology_required=1",
            )
        ) + b"\n"
        result = reduced(source)
        self.assertEqual(result["imsa_pre_samples"], 1)
        self.assertEqual(result["imsa_pre_registration_max"], 1)
        self.assertEqual(result["imsa_registration_samples"], 1)
        self.assertEqual(result["imsa_registration_max"], 2)
        self.assertEqual(result["imsa_voice_samples"], 1)
        self.assertEqual(result["imsa_voice_available_wwan_samples"], 0)

    def test_failed_imsa_tuple_is_closed_and_cannot_carry_fields(self) -> None:
        missing = 2**32 - 1
        prefix = b"\n".join(
            (
                b"qmi_cellular_begin transport=qrtr android_stack=false",
                b"qmi_cellular_mode ims_bootstrap_diagnostic=1 call_action=compile-time-disabled target_credit=none",
                b"ims_wds phase=status attempt=0 status=2",
                b"ims_wds phase=settings-immediate-diagnostic owner=ims-ipv6 transaction=8 status=0 qmi_error=0",
                b"wds_policy result=ready mux=2 family=ipv6 dormancy_bytes=18 fd=33",
                b"bootstrap domain=dfs-policy-endpoint message=0x0021 status=0 qmi_error=0 bytes=14",
                b"bootstrap domain=dfs-policy-ipv6 message=0x0021 status=0 qmi_error=0 bytes=14",
                b"bootstrap domain=dfs-policy-enable message=0x002b status=0 qmi_error=0 bytes=14",
                b"bootstrap domain=dfs-policy-indications message=0x0003 status=0 qmi_error=0 bytes=14",
                b"bootstrap domain=dfs-policy-query message=0x002a status=0 qmi_error=0 bytes=18",
            )
        ) + b"\n"
        transport_failure = prefix + (
            f"imsa_pre_sockets attempt=0 status=-1 qmi_error=65535 registration={missing} technology={missing} registration_present=0\n".encode()
        )
        self.assertEqual(reduced(transport_failure)["imsa_query_failures"], 1)
        modem_failure = prefix + (
            f"imsa_pre_sockets attempt=0 status=1 qmi_error=42 registration={missing} technology={missing} registration_present=0\n".encode()
        )
        self.assertEqual(reduced(modem_failure)["imsa_query_failures"], 1)
        with self.assertRaises(ReduceError) as raised:
            reduce_stream(
                BytesIO(
                    prefix
                    + b"imsa_pre_sockets attempt=0 status=1 qmi_error=42 registration=0 technology=1 registration_present=0\n"
                )
            )
        self.assertEqual(raised.exception.code, ErrorCode.IMSA_PRE_TUPLE)

    def test_pre_registration_presence_bit_closes_sentinel_collision(self) -> None:
        missing = 2**32 - 1
        prefix = ACTIVE_THROUGH_POST_DFS

        present_sentinel = prefix + (
            f"imsa_pre_sockets attempt=0 status=0 qmi_error=0 "
            f"registration={missing} technology=1 registration_present=1\n"
        ).encode("ascii")
        result = reduced(present_sentinel)
        self.assertEqual(result["imsa_pre_samples"], 1)
        self.assertEqual(result["imsa_pre_registration_max"], missing)

        tuple_violations = (
            (
                f"imsa_pre_sockets attempt=0 status=0 qmi_error=0 "
                "registration=0 technology=1 registration_present=0\n"
            ),
            (
                f"imsa_pre_sockets attempt=0 status=-1 qmi_error=65535 "
                f"registration={missing} technology={missing} "
                "registration_present=1\n"
            ),
            (
                f"imsa_pre_sockets attempt=0 status=1 qmi_error=42 "
                f"registration={missing} technology={missing} "
                "registration_present=1\n"
            ),
        )
        for record in tuple_violations:
            with self.subTest(tuple_violation=record):
                with self.assertRaises(ReduceError) as raised:
                    reduce_stream(BytesIO(prefix + record.encode("ascii")))
                self.assertEqual(
                    raised.exception.code, ErrorCode.IMSA_PRE_TUPLE
                )

        shape_violations = (
            (
                "imsa_pre_sockets attempt=0 status=0 qmi_error=0 "
                "registration=0 technology=1\n"
            ),
            (
                "imsa_pre_sockets attempt=0 status=0 qmi_error=0 "
                "registration_present=1 registration=0 technology=1\n"
            ),
            (
                "imsa_pre_sockets attempt=0 status=0 qmi_error=0 "
                "registration=0 technology=1 registration_present=2\n"
            ),
            (
                "imsa_pre_sockets attempt=0 status=0 qmi_error=0 "
                "registration=0 technology=1 registration_present=1 "
                "registration_present=1\n"
            ),
        )
        for record in shape_violations:
            with self.subTest(shape_violation=record):
                with self.assertRaises(ReduceError) as raised:
                    reduce_stream(BytesIO(prefix + record.encode("ascii")))
                self.assertEqual(
                    raised.exception.code, ErrorCode.IMSA_PRE_SHAPE
                )

    def test_registration_order_failures_have_closed_distinct_codes(self) -> None:
        dfs = b"\n".join(
            (
                b"qmi_cellular_begin transport=qrtr android_stack=false",
                b"qmi_cellular_mode ims_bootstrap_diagnostic=1 call_action=compile-time-disabled target_credit=none",
                b"ims_wds phase=status attempt=0 status=2",
                b"ims_wds phase=settings-immediate-diagnostic owner=ims-ipv6 transaction=8 status=0 qmi_error=0",
                b"wds_policy result=ready mux=2 family=ipv6 dormancy_bytes=18 fd=33",
                b"bootstrap domain=dfs-policy-endpoint message=0x0021 status=0 qmi_error=0 bytes=14",
                b"bootstrap domain=dfs-policy-ipv6 message=0x0021 status=0 qmi_error=0 bytes=14",
                b"bootstrap domain=dfs-policy-enable message=0x002b status=0 qmi_error=0 bytes=14",
                b"bootstrap domain=dfs-policy-indications message=0x0003 status=0 qmi_error=0 bytes=14",
                b"bootstrap domain=dfs-policy-query message=0x002a status=0 qmi_error=0 bytes=18",
            )
        ) + b"\n"
        pre = (
            b"imsa_pre_sockets attempt=0 status=0 qmi_error=0 "
            b"registration=0 technology=1 registration_present=1\n"
        )
        registration_0 = (
            b"imsa_registration attempt=0 status=0 qmi_error=0 "
            b"registration=0 technology=1\n"
        )
        voice_0 = (
            b"imsa_voice attempt=0 status=0 qmi_error=0 "
            b"service=0 technology=1\n"
        )
        timeout = (
            b"imsa_ready result=timeout registration_required=2 "
            b"service_required=2 technology_required=1\n"
        )
        registration_1 = registration_0.replace(b"attempt=0", b"attempt=1")
        cases = (
            (
                registration_0,
                ErrorCode.IMSA_REGISTRATION_BEFORE_DFS,
            ),
            (
                dfs + registration_0,
                ErrorCode.IMSA_REGISTRATION_WITHOUT_PRE,
            ),
            (
                dfs + pre + registration_0 + voice_0 + timeout + registration_1,
                ErrorCode.IMSA_REGISTRATION_AFTER_TERMINAL,
            ),
            (
                dfs + pre + registration_1,
                ErrorCode.IMSA_REGISTRATION_ATTEMPT_SEQUENCE,
            ),
            (
                dfs + pre + registration_0 + registration_1,
                ErrorCode.IMSA_REGISTRATION_PREVIOUS_VOICE,
            ),
        )
        for source, expected in cases:
            with self.subTest(expected=expected):
                with self.assertRaises(ReduceError) as raised:
                    reduce_stream(BytesIO(source))
                self.assertEqual(raised.exception.code, expected)

    def test_continuity_and_payload_failures_have_closed_distinct_codes(self) -> None:
        continuity_cases = (
            (
                ACTIVE_THROUGH_POST_DFS
                + PRE_ZERO
                + cause_marker(
                    b"ims_wds result=connection-continuity-invalid "
                    b"phase=pre-socket attempt=-1 boundary=after-pre-loop "
                    b"status=disconnected reconfiguration=0 wrong_family=0 "
                    b"recovered=0 current_connected=0 malformed=0 drain=0\n",
                    CAUSE_NONCONNECTED,
                ),
                "phase=pre-socket attempt=-1 boundary=after-pre-loop "
                "status=disconnected reconfiguration=0 wrong_family=0 "
                "recovered=0 current_connected=0 malformed=0 drain=0 "
                "cause_shape=none basic_end=absent verbose_type=absent "
                "verbose_end=absent bearer_age_5s_bucket=6 "
                "dfs_policy_success_steps=5 imsa_pre_samples=1 "
                "imsa_pre_registration_max=0 imsa_registration_samples=0 "
                "imsa_registration_max=0 imsa_voice_samples=0 "
                "imsa_voice_available_wwan_samples=0 imsa_query_failures=0 "
                "dfs_socket_query_batches=0",
            ),
            (
                ACTIVE_THROUGH_POST_DFS
                + PRE_ZERO
                + b"imsa_registration attempt=0 status=0 qmi_error=0 registration=0 technology=1\n"
                  b"imsa_voice attempt=0 status=0 qmi_error=0 service=0 technology=1\n"
                + cause_marker(
                    b"ims_wds result=connection-continuity-invalid "
                    b"phase=final attempt=0 boundary=after-voice status=connected "
                    b"reconfiguration=0 wrong_family=0 recovered=0 "
                    b"current_connected=1 malformed=1 drain=0\n"
                ),
                "phase=final attempt=0 boundary=after-voice status=connected "
                "reconfiguration=0 wrong_family=0 recovered=0 "
                "current_connected=1 malformed=1 drain=0 "
                "cause_shape=none basic_end=absent verbose_type=absent "
                "verbose_end=absent bearer_age_5s_bucket=absent "
                "dfs_policy_success_steps=5 imsa_pre_samples=1 "
                "imsa_pre_registration_max=0 imsa_registration_samples=1 "
                "imsa_registration_max=0 imsa_voice_samples=1 "
                "imsa_voice_available_wwan_samples=0 imsa_query_failures=0 "
                "dfs_socket_query_batches=0",
            ),
            (
                ACTIVE_THROUGH_DFS
                + cause_marker(
                    b"ims_wds result=connection-continuity-invalid "
                    b"phase=settings-post-dfs attempt=-1 "
                    b"boundary=response-observer status=suspended "
                    b"reconfiguration=0 wrong_family=0 recovered=0 "
                    b"current_connected=0 malformed=0 drain=0\n",
                    CAUSE_NONCONNECTED,
                ),
                "phase=settings-post-dfs attempt=-1 "
                "boundary=response-observer status=suspended "
                "reconfiguration=0 wrong_family=0 recovered=0 "
                "current_connected=0 malformed=0 drain=0 "
                "cause_shape=none basic_end=absent verbose_type=absent "
                "verbose_end=absent bearer_age_5s_bucket=6 "
                "dfs_policy_success_steps=5 imsa_pre_samples=0 "
                "imsa_pre_registration_max=0 imsa_registration_samples=0 "
                "imsa_registration_max=0 imsa_voice_samples=0 "
                "imsa_voice_available_wwan_samples=0 imsa_query_failures=0 "
                "dfs_socket_query_batches=0",
            ),
        )
        for source, detail in continuity_cases:
            with self.subTest(detail=detail):
                with self.assertRaises(ContinuityError) as raised:
                    reduce_stream(BytesIO(source))
                self.assertEqual(
                    raised.exception.code,
                    ErrorCode.IMS_WDS_CONTINUITY_INVALID,
                )
                self.assertEqual(raised.exception.detail, detail)

        generic_cases = (
            (
                b"EXPOSE payload event=payload_done script=/expose-rc "
                b"lines=80 failures=1\n",
                ErrorCode.PAYLOAD_DONE_FAILURES,
            ),
            (
                b"EXPOSE payload event=payload_done script=/expose-rc "
                b"lines=81 failures=0\n",
                ErrorCode.PAYLOAD_DONE_SHAPE,
            ),
            (
                b"EXPOSE payload event=payload_done script=/expose-rc "
                b"lines=80 failures=0\n",
                ErrorCode.PAYLOAD_DONE_ORDER,
            ),
        )
        for source, expected in generic_cases:
            with self.subTest(expected=expected):
                with self.assertRaises(ReduceError) as raised:
                    reduce_stream(BytesIO(source))
                self.assertEqual(raised.exception.code, expected)

        invalid_boundary = cause_marker(
            b"ims_wds result=connection-continuity-invalid "
            b"phase=pre-socket attempt=0 boundary=before-registration "
            b"status=suspended reconfiguration=0 wrong_family=0 "
            b"recovered=0 current_connected=0 malformed=0 drain=0\n",
            CAUSE_NONCONNECTED,
        )
        with self.assertRaises(ReduceError) as raised:
            reduce_stream(BytesIO(invalid_boundary))
        self.assertEqual(
            raised.exception.code, ErrorCode.IMS_WDS_CONTINUITY_INVALID_SHAPE
        )

    def test_continuity_failure_retains_only_closed_partial_progress(self) -> None:
        source = b"\n".join(
            (
                b"qmi_cellular_begin transport=qrtr android_stack=false",
                b"qmi_cellular_mode ims_bootstrap_diagnostic=1 call_action=compile-time-disabled target_credit=none",
                b"ims_wds phase=status attempt=0 status=2",
                b"ims_wds phase=settings-immediate-diagnostic owner=ims-ipv6 transaction=8 status=0 qmi_error=0",
                b"wds_policy result=ready mux=2 family=ipv6 dormancy_bytes=18 fd=33",
                b"bootstrap domain=dfs-policy-endpoint message=0x0021 status=0 qmi_error=0 bytes=14",
                b"bootstrap domain=dfs-policy-ipv6 message=0x0021 status=0 qmi_error=0 bytes=14",
                b"bootstrap domain=dfs-policy-enable message=0x002b status=0 qmi_error=0 bytes=14",
                b"bootstrap domain=dfs-policy-indications message=0x0003 status=0 qmi_error=0 bytes=14",
                b"bootstrap domain=dfs-policy-query message=0x002a status=0 qmi_error=0 bytes=18",
                b"ims_wds phase=settings-post-dfs-diagnostic owner=ims-ipv6 transaction=9 status=0 qmi_error=0",
                b"imsa_pre_sockets attempt=0 status=0 qmi_error=0 registration=1 technology=1 registration_present=1",
                b"dfs_socket_query index=0 modem_items=32 native_matches=0 result=replied",
                b"imsa_registration attempt=0 status=0 qmi_error=0 registration=1 technology=1",
                b"imsa_voice attempt=0 status=0 qmi_error=0 service=0 technology=1",
                cause_marker(
                    b"ims_wds result=connection-continuity-invalid phase=final attempt=1 boundary=before-registration status=disconnected reconfiguration=0 wrong_family=0 recovered=1 current_connected=1 malformed=0 drain=0\n",
                    CAUSE_NONCONNECTED,
                ).rstrip(b"\n"),
            )
        ) + b"\n"
        with self.assertRaises(ContinuityError) as raised:
            reduce_stream(BytesIO(source))
        self.assertEqual(
            raised.exception.detail,
            "phase=final attempt=1 boundary=before-registration "
            "status=disconnected reconfiguration=0 wrong_family=0 "
            "recovered=1 current_connected=1 malformed=0 drain=0 "
            "cause_shape=none basic_end=absent verbose_type=absent "
            "verbose_end=absent bearer_age_5s_bucket=6 "
            "dfs_policy_success_steps=5 imsa_pre_samples=1 "
            "imsa_pre_registration_max=1 imsa_registration_samples=1 "
            "imsa_registration_max=1 imsa_voice_samples=1 "
            "imsa_voice_available_wwan_samples=0 imsa_query_failures=0 "
            "dfs_socket_query_batches=1",
        )

    def test_disconnect_cause_and_age_matrix_is_closed_and_realizable(self) -> None:
        base = (
            b"ims_wds result=connection-continuity-invalid phase=final "
            b"attempt=0 boundary=before-registration status=disconnected "
            b"reconfiguration=0 wrong_family=0 recovered=0 "
            b"current_connected=0 malformed=0 drain=0\n"
        )
        valid_suffixes = (
            b" cause_shape=none basic_end=absent verbose_type=absent "
            b"verbose_end=absent bearer_age_5s_bucket=0",
            b" cause_shape=basic basic_end=client-end verbose_type=absent "
            b"verbose_end=absent bearer_age_5s_bucket=23",
            b" cause_shape=verbose basic_end=absent verbose_type=internal "
            b"verbose_end=data-policy bearer_age_5s_bucket=24plus",
            b" cause_shape=both basic_end=network-end verbose_type=3gpp "
            b"verbose_end=protocol bearer_age_5s_bucket=4",
        )
        for suffix in valid_suffixes:
            with self.subTest(suffix=suffix):
                with self.assertRaises(ContinuityError) as raised:
                    reduce_stream(
                        BytesIO(
                            ACTIVE_THROUGH_POST_DFS
                            + PRE_ZERO
                            + cause_marker(base, suffix)
                        )
                    )
                self.assertIn(
                    suffix.decode("ascii").strip(), raised.exception.detail
                )

        valid_verbose_pairs = {
            "internal": {
                "pdn-inactivity-timer",
                "mpit-expired",
                "network-initiated",
                "app-preempted",
                "data-policy",
                "radio-mobility",
                "resource-interface",
                "other",
            },
            "3gpp": {
                "regular-deactivation",
                "filter-tft",
                "auth-profile",
                "protocol",
                "other",
            },
            "mip": {"other"},
            "cm": {"other"},
            "ppp": {"other"},
            "ehrpd": {"other"},
            "ipv6": {"other"},
            "other": {"other"},
        }
        for verbose_type, verbose_ends in valid_verbose_pairs.items():
            for verbose_end in verbose_ends:
                with self.subTest(
                    verbose_type=verbose_type, verbose_end=verbose_end
                ):
                    suffix = (
                        " cause_shape=verbose basic_end=absent "
                        f"verbose_type={verbose_type} "
                        f"verbose_end={verbose_end} "
                        "bearer_age_5s_bucket=1"
                    ).encode("ascii")
                    with self.assertRaises(ContinuityError):
                        reduce_stream(
                            BytesIO(
                                ACTIVE_THROUGH_POST_DFS
                                + PRE_ZERO
                                + cause_marker(base, suffix)
                            )
                        )

        invalid_suffixes = (
            b" cause_shape=none basic_end=client-end verbose_type=absent "
            b"verbose_end=absent bearer_age_5s_bucket=1",
            b" cause_shape=verbose basic_end=absent verbose_type=3gpp "
            b"verbose_end=absent bearer_age_5s_bucket=1",
            b" cause_shape=none basic_end=absent verbose_type=absent "
            b"verbose_end=absent bearer_age_5s_bucket=absent",
            b" cause_shape=none basic_end=absent verbose_type=absent "
            b"verbose_end=absent bearer_age_5s_bucket=01",
            b" cause_shape=none basic_end=absent verbose_type=absent "
            b"verbose_end=absent bearer_age_5s_bucket=25",
            b" cause_shape=verbose basic_end=absent verbose_type=ipv6 "
            b"verbose_end=protocol bearer_age_5s_bucket=1",
            b" cause_shape=verbose basic_end=absent verbose_type=3gpp "
            b"verbose_end=data-policy bearer_age_5s_bucket=1",
            b" cause_shape=verbose basic_end=absent verbose_type=internal "
            b"verbose_end=filter-tft bearer_age_5s_bucket=1",
            b" cause_shape=verbose basic_end=absent verbose_type=cm "
            b"verbose_end=network-initiated bearer_age_5s_bucket=1",
        )
        for suffix in invalid_suffixes:
            with self.subTest(suffix=suffix):
                with self.assertRaises(ReduceError) as raised:
                    reduce_stream(
                        BytesIO(
                            ACTIVE_THROUGH_POST_DFS
                            + PRE_ZERO
                            + cause_marker(base, suffix)
                        )
                    )
                self.assertEqual(
                    raised.exception.code,
                    ErrorCode.IMS_WDS_CONTINUITY_INVALID_SHAPE,
                )

        recovered = base.replace(
            b"recovered=0 current_connected=0",
            b"recovered=1 current_connected=1",
        )
        with self.assertRaises(ContinuityError):
            reduce_stream(
                BytesIO(
                    ACTIVE_THROUGH_POST_DFS
                    + PRE_ZERO
                    + cause_marker(recovered, valid_suffixes[3])
                )
            )

        passive_nonconnected = cause_marker(
            b"ims_wds result=passive-connect-invalid "
            b"experiment=passive-connected phase=passive-connect "
            b"boundary=post-observation reason=not-connected wait_started=1 "
            b"status=disconnected seen=0 reconfiguration=0 wrong_family=0 "
            b"recovered=0 current_connected=0 malformed=0\n",
            b" cause_shape=both basic_end=filter-tft verbose_type=internal "
            b"verbose_end=network-initiated bearer_age_5s_bucket=absent",
        )
        with self.assertRaises(PassiveConnectError):
            reduce_stream(
                BytesIO(BEGIN_MODE + passive_nonconnected),
                "ims-owner-passive-connected-post-dfs-settings-read-only",
            )
        with self.assertRaises(ReduceError) as raised:
            reduce_stream(
                BytesIO(
                    BEGIN_MODE
                    + passive_nonconnected.replace(
                        b"verbose_type=internal",
                        b"verbose_type=cm",
                    )
                ),
                "ims-owner-passive-connected-post-dfs-settings-read-only",
            )
        self.assertEqual(
            raised.exception.code,
            ErrorCode.IMS_OWNER_PASSIVE_CONNECT_INVALID_SHAPE,
        )
        with self.assertRaises(ReduceError) as raised:
            reduce_stream(
                BytesIO(
                    BEGIN_MODE
                    + passive_nonconnected.replace(
                        b"bearer_age_5s_bucket=absent",
                        b"bearer_age_5s_bucket=0",
                    )
                ),
                "ims-owner-passive-connected-post-dfs-settings-read-only",
            )
        self.assertEqual(
            raised.exception.code,
            ErrorCode.IMS_OWNER_PASSIVE_CONNECT_INVALID_SHAPE,
        )

    def test_passive_connect_failures_are_closed_and_terminal(self) -> None:
        cases = (
            ("before-start", "owner-setup", 0, "none", 0, 0, 0, 0, 0, 0),
            ("start-response", "start-transport", 0, "none", 0, 0, 0, 0, 0, 0),
            ("start-response", "start-result", 0, "none", 0, 0, 0, 0, 0, 0),
            ("post-start-wait", "timeout", 1, "none", 0, 0, 0, 0, 0, 0),
            ("post-start-wait", "wire", 1, "none", 0, 0, 0, 0, 0, 0),
            ("post-start-wait", "transport", 1, "none", 0, 0, 0, 0, 0, 0),
            ("post-observation", "malformed", 1, "none", 0, 0, 0, 0, 0, 1),
            ("post-observation", "not-connected", 1, "disconnected", 0, 0, 0, 0, 0, 0),
            ("post-observation", "not-connected", 1, "disconnected", 0, 1, 1, 0, 0, 0),
            ("post-observation", "reconfiguration", 1, "connected", 1, 1, 0, 0, 1, 0),
            ("post-observation", "reconfiguration", 1, "connected", 1, 1, 1, 0, 1, 0),
            ("post-observation", "wrong-family", 1, "connected", 1, 0, 1, 0, 1, 0),
            ("start-response-observer", "transaction-invariant", 0, "connected", 1, 0, 0, 0, 1, 0),
        )
        for (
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
        ) in cases:
            marker = (
                "ims_wds result=passive-connect-invalid "
                "experiment=passive-connected phase=passive-connect "
                f"boundary={boundary} reason={reason} "
                f"wait_started={wait_started} status={status} seen={seen} "
                f"reconfiguration={reconfiguration} wrong_family={wrong_family} "
                f"recovered={recovered} current_connected={current_connected} "
                f"malformed={malformed}"
            ).encode("ascii") + CAUSE_ABSENT + b"\n"
            with self.subTest(reason=reason):
                with self.assertRaises(PassiveConnectError) as raised:
                    reduce_stream(
                        BytesIO(BEGIN_MODE + marker),
                        "ims-owner-passive-connected-post-dfs-settings-read-only",
                    )
                self.assertEqual(
                    raised.exception.code,
                    ErrorCode.IMS_OWNER_PASSIVE_CONNECT_INVALID,
                )
                self.assertIn(f"reason={reason}", raised.exception.detail)

        impossible_observer = cause_marker(
            b"ims_wds result=passive-connect-invalid "
            b"experiment=passive-connected phase=passive-connect "
            b"boundary=post-observation reason=observer-invariant "
            b"wait_started=1 status=none seen=0 reconfiguration=0 "
            b"wrong_family=0 recovered=0 current_connected=0 malformed=0\n"
        )
        with self.assertRaises(ReduceError) as raised:
            reduce_stream(BytesIO(BEGIN_MODE + impossible_observer))
        self.assertEqual(
            raised.exception.code,
            ErrorCode.IMS_OWNER_PASSIVE_CONNECT_INVALID_SHAPE,
        )

        globally_impossible = cause_marker(
            b"ims_wds result=passive-connect-invalid "
            b"experiment=passive-connected phase=passive-connect "
            b"boundary=start-response reason=start-result wait_started=0 "
            b"status=none seen=1 reconfiguration=0 wrong_family=0 "
            b"recovered=0 current_connected=0 malformed=0\n"
        )
        with self.assertRaises(ReduceError) as raised:
            reduce_stream(BytesIO(BEGIN_MODE + globally_impossible))
        self.assertEqual(
            raised.exception.code,
            ErrorCode.IMS_OWNER_PASSIVE_CONNECT_INVALID_SHAPE,
        )

        accumulated = (
            (
                "reconfiguration",
                "disconnected",
                1,
                1,
                0,
                0,
                0,
                0,
            ),
            (
                "wrong-family",
                "connected",
                1,
                0,
                1,
                0,
                1,
                1,
            ),
            (
                "reconfiguration",
                "disconnected",
                1,
                1,
                0,
                1,
                1,
                0,
            ),
        )
        for (
            reason,
            status,
            seen,
            reconfiguration,
            wrong_family,
            recovered,
            current_connected,
            malformed,
        ) in accumulated:
            marker = (
                "ims_wds result=passive-connect-invalid "
                "experiment=passive-connected phase=passive-connect "
                "boundary=start-response-observer "
                f"reason={reason} wait_started=0 status={status} seen={seen} "
                f"reconfiguration={reconfiguration} "
                f"wrong_family={wrong_family} recovered={recovered} "
                f"current_connected={current_connected} malformed={malformed}"
            ).encode("ascii") + CAUSE_ABSENT + b"\n"
            with self.subTest(accumulated=marker):
                with self.assertRaises(PassiveConnectError):
                    reduce_stream(
                        BytesIO(BEGIN_MODE + marker),
                        "ims-owner-passive-connected-post-dfs-settings-read-only",
                    )

        impossible_single_indication = cause_marker(
            b"ims_wds result=passive-connect-invalid "
            b"experiment=passive-connected phase=passive-connect "
            b"boundary=post-observation reason=not-connected wait_started=1 "
            b"status=disconnected seen=1 reconfiguration=0 wrong_family=0 "
            b"recovered=1 current_connected=1 malformed=0\n"
        )
        with self.assertRaises(ReduceError) as raised:
            reduce_stream(BytesIO(BEGIN_MODE + impossible_single_indication))
        self.assertEqual(
            raised.exception.code,
            ErrorCode.IMS_OWNER_PASSIVE_CONNECT_INVALID_SHAPE,
        )

        valid = cause_marker(
            b"ims_wds result=passive-connect-invalid "
            b"experiment=passive-connected phase=passive-connect "
            b"boundary=post-start-wait reason=timeout wait_started=1 "
            b"status=none seen=0 reconfiguration=0 wrong_family=0 "
            b"recovered=0 current_connected=0 malformed=0\n"
        )
        with self.assertRaises(ReduceError) as raised:
            reduce_stream(
                BytesIO(valid),
                "ims-owner-passive-connected-post-dfs-settings-read-only",
            )
        self.assertEqual(
            raised.exception.code,
            ErrorCode.IMS_OWNER_PASSIVE_CONNECT_INVALID_ORDER,
        )
        with self.assertRaises(ReduceError) as raised:
            reduce_stream(
                BytesIO(
                    BEGIN_MODE
                    + b"ims_wds phase=status attempt=0 status=2\n"
                    + valid
                ),
                "ims-owner-post-dfs-settings-read-only",
            )
        self.assertEqual(
            raised.exception.code,
            ErrorCode.IMS_OWNER_PASSIVE_CONNECT_INVALID_ORDER,
        )
        with self.assertRaises(ReduceError) as raised:
            reduce_stream(BytesIO(BEGIN_MODE + valid.rstrip(b"\n") + b" extra=1\n"))
        self.assertEqual(
            raised.exception.code,
            ErrorCode.IMS_OWNER_PASSIVE_CONNECT_INVALID_SHAPE,
        )
        cli = subprocess.run(
            [
                sys.executable,
                "-I",
                "-S",
                str(REDUCER),
                FINAL_EXPERIMENT,
                PAIRED_STRATEGY,
                HOST_REDUCTION_CONTRACT,
            ],
            input=(
                b"private-imsi=2025550123\n"
                + b"\n".join(
                    (
                        *inject_nas_trace(BEGIN_MODE.splitlines()),
                        valid.rstrip(b"\n"),
                    )
                )
                + b"\n"
            ),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        self.assertEqual(cli.returncode, 1)
        self.assertEqual(cli.stdout, b"")
        self.assertEqual(
            cli.stderr,
            b"native IMS diagnostic reduction failed "
            b"code=ims_owner_passive_connect_invalid "
            b"boundary=post-start-wait reason=timeout wait_started=1 "
            b"status=none seen=0 reconfiguration=0 wrong_family=0 "
            b"recovered=0 current_connected=0 malformed=0 "
            b"cause_shape=none basic_end=absent verbose_type=absent "
            b"verbose_end=absent bearer_age_5s_bucket=absent\n",
        )
        self.assertNotIn(b"2025550123", cli.stderr)

    def test_continuity_rejects_image133_closed_fd_artifact_and_bad_progress(self) -> None:
        image133 = cause_marker(
            b"ims_wds result=connection-continuity-invalid phase=final "
            b"attempt=0 boundary=before-registration status=none "
            b"reconfiguration=0 wrong_family=0 recovered=0 "
            b"current_connected=0 malformed=0 drain=1\n"
        )
        for source in (image133, BEGIN_MODE + image133):
            with self.subTest(source=source):
                with self.assertRaises(ReduceError) as raised:
                    reduce_stream(BytesIO(source))
                self.assertEqual(
                    raised.exception.code, ErrorCode.IMS_WDS_CONTINUITY_ORDER
                )

        incomplete = ACTIVE_THROUGH_POST_DFS + PRE_ZERO + cause_marker(
            b"ims_wds result=connection-continuity-invalid phase=final "
            b"attempt=1 boundary=before-registration status=disconnected "
            b"reconfiguration=0 wrong_family=0 recovered=0 "
            b"current_connected=0 malformed=0 drain=0\n",
            CAUSE_NONCONNECTED,
        )
        with self.assertRaises(ReduceError) as raised:
            reduce_stream(BytesIO(incomplete))
        self.assertEqual(
            raised.exception.code, ErrorCode.IMS_WDS_CONTINUITY_ORDER
        )

    def test_continuity_cannot_bypass_imsa_presence_checks(self) -> None:
        pre_without_registration = ACTIVE_THROUGH_POST_DFS + (
            b"imsa_pre_sockets attempt=0 status=0 qmi_error=0 "
            b"registration=4294967295 technology=1 registration_present=0\n"
        ) + cause_marker(
            b"ims_wds result=connection-continuity-invalid phase=pre-socket "
            b"attempt=-1 boundary=after-pre-loop status=disconnected "
            b"reconfiguration=0 wrong_family=0 recovered=0 "
            b"current_connected=0 malformed=0 drain=0\n",
            CAUSE_NONCONNECTED,
        )
        with self.assertRaises(ReduceError) as raised:
            reduce_stream(BytesIO(pre_without_registration))
        self.assertEqual(
            raised.exception.code, ErrorCode.IMSA_PRE_NO_REGISTRATION
        )

        final_without_registration = ACTIVE_THROUGH_POST_DFS + PRE_ZERO + (
            b"imsa_registration attempt=0 status=0 qmi_error=0 "
            b"registration=4294967295 technology=1\n"
            b"imsa_voice attempt=0 status=0 qmi_error=0 "
            b"service=0 technology=1\n"
        ) + cause_marker(
            b"ims_wds result=connection-continuity-invalid phase=final "
            b"attempt=0 boundary=after-voice status=disconnected "
            b"reconfiguration=0 wrong_family=0 recovered=0 "
            b"current_connected=0 malformed=0 drain=0\n",
            CAUSE_NONCONNECTED,
        )
        with self.assertRaises(ReduceError) as raised:
            reduce_stream(BytesIO(final_without_registration))
        self.assertEqual(
            raised.exception.code, ErrorCode.IMSA_REGISTRATION_NO_STATUS
        )

    def test_continuity_accounts_for_failed_imsa_records(self) -> None:
        failed_pre = ACTIVE_THROUGH_POST_DFS + (
            b"imsa_pre_sockets attempt=0 status=-1 qmi_error=65535 "
            b"registration=4294967295 technology=4294967295 "
            b"registration_present=0\n"
        ) + cause_marker(
            b"ims_wds result=connection-continuity-invalid phase=pre-socket "
            b"attempt=-1 boundary=after-pre-loop status=disconnected "
            b"reconfiguration=0 wrong_family=0 recovered=0 "
            b"current_connected=0 malformed=0 drain=0\n",
            CAUSE_NONCONNECTED,
        )
        with self.assertRaises(ContinuityError) as raised:
            reduce_stream(BytesIO(failed_pre))
        self.assertIn("imsa_pre_samples=0", raised.exception.detail)
        self.assertIn("imsa_query_failures=1", raised.exception.detail)

        failed_pair = ACTIVE_THROUGH_POST_DFS + PRE_ZERO + (
            b"imsa_registration attempt=0 status=1 qmi_error=42 "
            b"registration=4294967295 technology=4294967295\n"
            b"imsa_voice attempt=0 status=1 qmi_error=42 "
            b"service=4294967295 technology=4294967295\n"
        ) + cause_marker(
            b"ims_wds result=connection-continuity-invalid phase=final "
            b"attempt=0 boundary=after-voice status=disconnected "
            b"reconfiguration=0 wrong_family=0 recovered=0 "
            b"current_connected=0 malformed=0 drain=0\n",
            CAUSE_NONCONNECTED,
        )
        with self.assertRaises(ContinuityError) as raised:
            reduce_stream(BytesIO(failed_pair))
        self.assertIn("imsa_registration_samples=0", raised.exception.detail)
        self.assertIn("imsa_voice_samples=0", raised.exception.detail)
        self.assertIn("imsa_query_failures=2", raised.exception.detail)

    def legacy_v9_fixed_window_projects_both_exact_strategies(self) -> None:
        paired = reduced_fixed(
            fixed_window_stream(
                PAIRED_STRATEGY, frozenset({0, 5, 15})
            ),
            PAIRED_STRATEGY,
        )
        quiet = reduced_fixed(
            fixed_window_stream(
                QUIET_STRATEGY, nas_legacy_registration_one=1
            ),
            QUIET_STRATEGY,
        )
        for result in (paired, quiet):
            self.assertNotIn("imsa_ready", result)
            self.assertNotIn("imsa_timeout", result)
            self.assertNotIn("imsa_final_status_success", result)
            self.assertEqual(result["imsa_final_entry"], 1)
            self.assertEqual(result["imsa_final_slot_start_records"], 16)
            self.assertEqual(result["imsa_final_slot_post_records"], 16)
            self.assertEqual(result["imsa_final_slots_completed"], 16)
            self.assertEqual(result["ims_wds_final_window_drains"], 33)
            self.assertEqual(result["imsa_final_window_status"], 0)
            self.assertEqual(result["imsa_final_terminal"], 1)
            self.assertEqual(result["imsa_pre_samples"], 60)
            self.assertEqual(result["imsa_pre_registration_max"], 0)
            self.assertEqual(result["imsa_query_failures"], 0)
            self.assertEqual(result["dfs_socket_query_batches"], 0)
            self.assertEqual(result["voice_dial_records"], 0)
            self.assertEqual(result["voice_dial_disabled_records"], 0)
            self.assertEqual(result["legacy_nas_terminal"], 1)
            self.assertEqual(result["nas_serving_observation_success"], 1)
            self.assertEqual(result["qmi_cellular_done"], 1)
            self.assertEqual(result["qmi_call_done"], 1)
            self.assertEqual(result["payload_done"], 1)
        self.assertEqual(paired["imsa_final_paired_strategy"], 1)
        self.assertEqual(paired["imsa_final_quiet_strategy"], 0)
        self.assertEqual(paired["imsa_final_registration_requests"], 16)
        self.assertEqual(paired["imsa_final_voice_requests"], 16)
        self.assertEqual(paired["imsa_final_ready_samples"], 3)
        self.assertEqual(paired["imsa_final_completion_code"], 3)
        self.assertEqual(paired["imsa_final_transaction_delta"], 32)
        self.assertEqual(paired["imsa_registration_samples"], 16)
        self.assertEqual(paired["imsa_voice_samples"], 16)
        self.assertEqual(paired["nas_legacy_registration_one"], 0)
        self.assertEqual(quiet["imsa_final_paired_strategy"], 0)
        self.assertEqual(quiet["imsa_final_quiet_strategy"], 1)
        self.assertEqual(quiet["imsa_final_registration_requests"], 0)
        self.assertEqual(quiet["imsa_final_voice_requests"], 0)
        self.assertEqual(quiet["imsa_final_ready_samples"], 0)
        self.assertEqual(quiet["imsa_final_completion_code"], 4)
        self.assertEqual(quiet["imsa_final_transaction_delta"], 0)
        self.assertEqual(quiet["imsa_registration_samples"], 0)
        self.assertEqual(quiet["imsa_voice_samples"], 0)
        self.assertEqual(quiet["nas_legacy_registration_one"], 1)

    def legacy_v16_legacy_nas_terminal_matrix_is_exhaustive(self) -> None:
        phases = ("open", "bind", "serving")
        outcomes = (
            "success",
            "lookup-failed",
            "transport-failed",
            "response-status-1",
            "response-status-minus-1",
            "tlv-missing",
            "tlv-duplicate",
            "tlv-malformed",
            "enum-invalid",
        )

        def producer_valid(
            phase: str,
            outcome: str,
            attempts: int,
            observation: int,
            registration_one: int,
        ) -> bool:
            if outcome == "success":
                return (
                    phase == "serving"
                    and 1 <= attempts <= 7
                    and observation == 0
                    and registration_one in {0, 1}
                )
            if observation != 1 or registration_one != 0:
                return False
            if phase == "open":
                return outcome == "lookup-failed" and attempts == 0
            if phase == "bind":
                return outcome in {
                    "transport-failed",
                    "response-status-1",
                    "response-status-minus-1",
                } and attempts == 0
            return phase == "serving" and outcome in {
                "transport-failed",
                "response-status-1",
                "response-status-minus-1",
                "tlv-missing",
                "tlv-duplicate",
                "tlv-malformed",
                "enum-invalid",
            } and 1 <= attempts <= 7

        for strategy in (PAIRED_STRATEGY, QUIET_STRATEGY):
            entry_prefix = fixed_window_prefix_before(
                strategy, b"ims_final_observation phase=entry "
            )
            terminal_index = next(
                index
                for index, line in enumerate(entry_prefix)
                if line.startswith(b"legacy_nas_terminal ")
            )
            health_invalid = fixed_invalid_marker(
                strategy,
                -1,
                "entry",
                "prerequisite",
                0,
                0,
                0,
                0,
                failed_check="post-nas-health",
            )
            for phase in phases:
                for outcome in outcomes:
                    for attempts in range(8):
                        for observation in (0, 1):
                            for registration_one in (0, 1):
                                marker = legacy_nas_terminal(
                                    phase=phase,
                                    outcome=outcome,
                                    attempts=attempts,
                                    nas_serving_observation=observation,
                                    nas_legacy_registration_one=registration_one,
                                )
                                valid = producer_valid(
                                    phase,
                                    outcome,
                                    attempts,
                                    observation,
                                    registration_one,
                                )
                                with self.subTest(
                                    strategy=strategy,
                                    phase=phase,
                                    outcome=outcome,
                                    attempts=attempts,
                                    observation=observation,
                                    registration_one=registration_one,
                                ):
                                    if valid and outcome == "success":
                                        lines = fixed_window_lines(
                                            strategy,
                                            nas_legacy_registration_one=
                                                registration_one,
                                        )
                                        index = next(
                                            i
                                            for i, line in enumerate(lines)
                                            if line.startswith(
                                                b"legacy_nas_terminal "
                                            )
                                        )
                                        lines[index] = marker
                                        result = reduced_fixed(
                                            b"\n".join(lines) + b"\n",
                                            strategy,
                                        )
                                        self.assertEqual(
                                            result[
                                                "nas_legacy_registration_one"
                                            ],
                                            registration_one,
                                        )
                                        continue
                                    lines = list(entry_prefix)
                                    lines[terminal_index] = marker
                                    source = BytesIO(
                                        b"\n".join((*lines, health_invalid))
                                        + b"\n"
                                    )
                                    if valid:
                                        with self.assertRaises(
                                            FinalObservationError
                                        ) as raised:
                                            reduce_stream(
                                                source,
                                                FINAL_EXPERIMENT,
                                                strategy,
                                            )
                                        self.assertTrue(
                                            raised.exception.detail.endswith(
                                                " post_nas_failure_phase="
                                                f"{phase} "
                                                "post_nas_failure_outcome="
                                                f"{outcome} "
                                                f"post_nas_attempts={attempts}"
                                            )
                                        )
                                    else:
                                        with self.assertRaises(ReduceError):
                                            reduce_stream(
                                                source,
                                                FINAL_EXPERIMENT,
                                                strategy,
                                            )

    def legacy_v16_legacy_nas_terminal_once_position_and_health_join(self) -> None:
        for strategy in (PAIRED_STRATEGY, QUIET_STRATEGY):
            pristine = fixed_window_lines(strategy)
            terminal_index = next(
                index
                for index, line in enumerate(pristine)
                if line.startswith(b"legacy_nas_terminal ")
            )
            entry_index = next(
                index
                for index, line in enumerate(pristine)
                if line.startswith(b"ims_final_observation phase=entry ")
            )
            self.assertEqual(terminal_index + 1, entry_index)
            old_qmi = list(pristine)
            old_qmi[old_qmi.index(fixed_qmi_cellular_done())] = QMI_CELLULAR_DONE
            mutations = {
                "absent": pristine[:terminal_index] + pristine[terminal_index + 1 :],
                "duplicate": pristine[:entry_index] + [
                    pristine[terminal_index]
                ] + pristine[entry_index:],
                "after-entry": (
                    pristine[:terminal_index]
                    + pristine[terminal_index + 1 : entry_index + 1]
                    + [pristine[terminal_index]]
                    + pristine[entry_index + 1 :]
                ),
                "prefixed": pristine[:terminal_index]
                + [b"private " + pristine[terminal_index]]
                + pristine[terminal_index + 1 :],
                "noncanonical-attempt": pristine[:terminal_index]
                + [
                    pristine[terminal_index].replace(
                        b"attempts=7", b"attempts=07"
                    )
                ]
                + pristine[terminal_index + 1 :],
                "old-fixed-qmi-done": old_qmi,
            }
            for name, lines in mutations.items():
                with self.subTest(strategy=strategy, mutation=name):
                    with self.assertRaises(ReduceError):
                        reduce_stream(
                            BytesIO(b"\n".join(lines) + b"\n"),
                            FINAL_EXPERIMENT,
                            strategy,
                        )

            mismatched_done = fixed_window_stream(
                strategy, nas_legacy_registration_one=1
            ).replace(
                b"nas_legacy_registration_one=1 wds=0",
                b"nas_legacy_registration_one=0 wds=0",
                1,
            )
            with self.assertRaises(ReduceError) as mismatch:
                reduce_stream(
                    BytesIO(mismatched_done), FINAL_EXPERIMENT, strategy
                )
            self.assertEqual(
                mismatch.exception.code, ErrorCode.CELLULAR_DONE_SHAPE
            )

    def legacy_v16_legacy_nas_terminal_joins_reachable_partial_prefixes(self) -> None:
        partial_prefixes = (
            (BEGIN_MODE + PASSIVE_CONNECTION).splitlines(),
            (
                BEGIN_MODE
                + PASSIVE_CONNECTION
                + SOLE_SETTINGS_DEFERRED
            ).splitlines(),
        )
        terminals = (
            legacy_nas_terminal(),
            legacy_nas_terminal(
                phase="serving",
                outcome="tlv-malformed",
                attempts=7,
                nas_serving_observation=1,
            ),
        )
        for strategy in (PAIRED_STRATEGY, QUIET_STRATEGY):
            for partial, terminal in zip(partial_prefixes, terminals):
                prefix = inject_nas_trace(list(partial))
                invalid = fixed_invalid_marker(
                    strategy,
                    -1,
                    "entry",
                    "prerequisite",
                    0,
                    0,
                    0,
                    0,
                    failed_check="bootstrap-init-syshealth",
                    ims_wds_next_transaction=7,
                )
                with self.subTest(strategy=strategy, partial=partial[-1]):
                    with self.assertRaises(FinalObservationError) as raised:
                        reduce_stream(
                            BytesIO(
                                b"\n".join((*prefix, terminal, invalid))
                                + b"\n"
                            ),
                            FINAL_EXPERIMENT,
                            strategy,
                            HOST_REDUCTION_CONTRACT,
                        )
                    self.assertNotIn("post_nas_", raised.exception.detail)

        deferred = (
            BEGIN_MODE + PASSIVE_CONNECTION + SOLE_SETTINGS_DEFERRED
        ).splitlines()
        moved_prefix_records = (
            (
                (BEGIN_MODE + PASSIVE_CONNECTION).splitlines(),
                SOLE_SETTINGS_DEFERRED.rstrip(b"\n"),
            ),
            (deferred, SOLE_OWNER_READY.rstrip(b"\n")),
            (
                [*deferred, SOLE_OWNER_READY.rstrip(b"\n")],
                b"wds_policy result=ready mux=2 family=ipv6 "
                b"dormancy_bytes=18 fd=33",
            ),
            (
                fixed_window_prefix_before(
                    PAIRED_STRATEGY,
                    b"bootstrap domain=dfs-policy-endpoint ",
                ),
                b"bootstrap domain=dfs-policy-endpoint message=0x0021 "
                b"status=0 qmi_error=0 bytes=14",
            ),
            (
                fixed_window_prefix_before(
                    PAIRED_STRATEGY,
                    b"bootstrap domain=dfs-policy-enable ",
                ),
                b"bootstrap domain=dfs-policy-enable message=0x002b "
                b"status=0 qmi_error=0 bytes=14",
            ),
            (
                SOLE_THROUGH_DFS.splitlines(),
                SOLE_POST_DFS_SETTINGS.rstrip(b"\n"),
            ),
            (
                [
                    *SOLE_THROUGH_POST_DFS.splitlines(),
                    b"imsa_pre_sockets attempt=0 status=0 qmi_error=0 "
                    b"registration=1 technology=1 registration_present=1",
                ],
                b"dfs_socket_query index=0 modem_items=32 "
                b"native_matches=0 result=replied",
            ),
        )
        invalid = fixed_invalid_marker(
            PAIRED_STRATEGY,
            -1,
            "entry",
            "prerequisite",
            0,
            0,
            0,
            0,
            failed_check="bootstrap-init-syshealth",
            ims_wds_next_transaction=7,
        )
        for prefix, moved in moved_prefix_records:
            with self.subTest(moved=moved):
                with self.assertRaises(ReduceError) as raised:
                    reduce_stream(
                        BytesIO(
                            b"\n".join(
                                (*prefix, legacy_nas_terminal(), moved, invalid)
                            )
                            + b"\n"
                        ),
                        FINAL_EXPERIMENT,
                        PAIRED_STRATEGY,
                    )
                self.assertEqual(
                    raised.exception.code,
                    ErrorCode.LEGACY_NAS_TERMINAL_ORDER,
                )

        entry_prefix = fixed_window_prefix_before(
            PAIRED_STRATEGY, b"ims_final_observation phase=entry "
        )
        continuity = fixed_continuity_marker(-1, "entry", "absent")
        continuity_invalid = fixed_invalid_marker(
            PAIRED_STRATEGY,
            -1,
            "entry",
            "wds-continuity",
            0,
            0,
            0,
            0,
            final_age_3s_bucket="absent",
        )
        with self.assertRaises(ContinuityError):
            reduce_stream(
                BytesIO(
                    b"\n".join(
                        (*entry_prefix, continuity, continuity_invalid)
                    )
                    + b"\n"
                ),
                FINAL_EXPERIMENT,
                PAIRED_STRATEGY,
            )
        mutated = [*entry_prefix]
        terminal_index = next(
            index
            for index, line in enumerate(mutated)
            if line.startswith(b"legacy_nas_terminal ")
        )
        mutated.insert(
            terminal_index + 1,
            b"voice_dial target=private digits=1 status=0 qmi_error=0 "
            b"call_id_present=1",
        )
        with self.assertRaises(ReduceError) as raised:
            reduce_stream(
                BytesIO(
                    b"\n".join((*mutated, continuity, continuity_invalid))
                    + b"\n"
                ),
                FINAL_EXPERIMENT,
                PAIRED_STRATEGY,
            )
        self.assertEqual(
            raised.exception.code, ErrorCode.LEGACY_NAS_TERMINAL_ORDER
        )

    def legacy_v16_legacy_nas_cardinality_is_partitioned_at_data_dms(self) -> None:
        for strategy in (PAIRED_STRATEGY, QUIET_STRATEGY):
            before_dms = fixed_invalid_marker(
                strategy,
                -1,
                "entry",
                "prerequisite",
                0,
                0,
                0,
                0,
                failed_check="bootstrap-init-syshealth",
                ims_wds_next_transaction=0,
            )
            for terminal in ((), (legacy_nas_terminal(),)):
                with self.subTest(
                    strategy=strategy,
                    failed_check="bootstrap-init-syshealth",
                    terminal_count=len(terminal),
                ):
                    with self.assertRaises(FinalObservationError):
                        reduce_stream(
                            BytesIO(
                                b"\n".join(
                                    (*BEGIN_MODE.splitlines(), *terminal, before_dms)
                                )
                                + b"\n"
                            ),
                            FINAL_EXPERIMENT,
                            strategy,
                        )

            at_dms = fixed_invalid_marker(
                strategy,
                -1,
                "entry",
                "prerequisite",
                0,
                0,
                0,
                0,
                failed_check="uim-data-plane-dms",
                ims_wds_next_transaction=0,
            )
            with self.assertRaises(FinalObservationError):
                reduce_stream(
                    BytesIO(BEGIN_MODE + at_dms + b"\n"),
                    FINAL_EXPERIMENT,
                    strategy,
                )
            with self.assertRaises(ReduceError) as present_at_dms:
                reduce_stream(
                    BytesIO(
                        b"\n".join(
                            (
                                *BEGIN_MODE.splitlines(),
                                legacy_nas_terminal(),
                                at_dms,
                            )
                        )
                        + b"\n"
                    ),
                    FINAL_EXPERIMENT,
                    strategy,
                )
            self.assertEqual(
                present_at_dms.exception.code,
                ErrorCode.LEGACY_NAS_TERMINAL_CONTRACT,
            )

            after_dms = fixed_invalid_marker(
                strategy,
                -1,
                "entry",
                "prerequisite",
                0,
                0,
                0,
                0,
                failed_check="ims-owner-dfs-wds",
                ims_wds_next_transaction=7,
            )
            with self.assertRaises(ReduceError) as absent_after_dms:
                reduce_stream(
                    BytesIO(BEGIN_MODE + after_dms + b"\n"),
                    FINAL_EXPERIMENT,
                    strategy,
                )
            self.assertEqual(
                absent_after_dms.exception.code,
                ErrorCode.LEGACY_NAS_TERMINAL_CONTRACT,
            )
            with self.assertRaises(FinalObservationError):
                reduce_stream(
                    BytesIO(
                        b"\n".join(
                            (
                                *BEGIN_MODE.splitlines(),
                                legacy_nas_terminal(),
                                after_dms,
                            )
                        )
                        + b"\n"
                    ),
                    FINAL_EXPERIMENT,
                    strategy,
                )

    def legacy_v16_absent_legacy_nas_is_rejected_at_every_final_boundary(self) -> None:
        boundaries = (
            (-1, "entry", b"ims_final_observation phase=entry ", 0, 0),
            (5, "slot-start", b"slot=5 boundary=slot-start", 5, 10),
            (
                5,
                "slot-post-subslots",
                b"slot=5 boundary=slot-post-subslots",
                5,
                11,
            ),
            (
                16,
                "window-end",
                b"ims_final_observation phase=terminal ",
                16,
                32,
            ),
        )
        for strategy in (PAIRED_STRATEGY, QUIET_STRATEGY):
            paired = strategy == PAIRED_STRATEGY
            for slot, boundary, anchor, slots, drains in boundaries:
                prefix = [
                    line
                    for line in fixed_window_prefix_before(strategy, anchor)
                    if not line.startswith(b"legacy_nas_terminal ")
                ]
                requests = (
                    slot + 1
                    if paired and boundary == "slot-post-subslots"
                    else slot if paired and slot >= 0 else 0
                )
                continuity = fixed_continuity_marker(
                    slot,
                    boundary,
                    "absent" if slot == -1 else (
                        "16plus" if slot == 16 else "5"
                    ),
                )
                age = "absent" if slot == -1 else (
                    "16plus" if slot == 16 else "5"
                )
                invalid = fixed_invalid_marker(
                    strategy,
                    slot,
                    boundary,
                    "wds-continuity",
                    slots,
                    drains,
                    requests,
                    requests,
                    final_age_3s_bucket=age,
                )
                with self.subTest(strategy=strategy, boundary=boundary):
                    with self.assertRaises(ReduceError) as raised:
                        reduce_stream(
                            BytesIO(
                                b"\n".join((*prefix, continuity, invalid))
                                + b"\n"
                            ),
                            FINAL_EXPERIMENT,
                            strategy,
                        )
                    self.assertEqual(
                        raised.exception.code,
                        ErrorCode.LEGACY_NAS_TERMINAL_CONTRACT,
                    )

    def legacy_v16_post_nas_failure_suffix_is_exact_and_not_borrowed(self) -> None:
        for strategy in (PAIRED_STRATEGY, QUIET_STRATEGY):
            prefix = fixed_window_prefix_before(
                strategy, b"ims_final_observation phase=entry "
            )
            index = next(
                i
                for i, line in enumerate(prefix)
                if line.startswith(b"legacy_nas_terminal ")
            )
            prefix[index] = legacy_nas_terminal(
                phase="bind",
                outcome="transport-failed",
                attempts=0,
                nas_serving_observation=1,
            )
            earlier = fixed_invalid_marker(
                strategy,
                -1,
                "entry",
                "prerequisite",
                0,
                0,
                0,
                0,
                failed_check="post-general-wds",
            )
            with self.assertRaises(FinalObservationError) as raised:
                reduce_stream(
                    BytesIO(b"\n".join((*prefix, earlier)) + b"\n"),
                    FINAL_EXPERIMENT,
                    strategy,
                )
            self.assertNotIn("post_nas_", raised.exception.detail)

            later = fixed_invalid_marker(
                strategy,
                -1,
                "entry",
                "prerequisite",
                0,
                0,
                0,
                0,
                failed_check="entry-imsa-fd",
            )
            with self.assertRaises(ReduceError) as rejected:
                reduce_stream(
                    BytesIO(b"\n".join((*prefix, later)) + b"\n"),
                    FINAL_EXPERIMENT,
                    strategy,
                )
            self.assertEqual(
                rejected.exception.code,
                ErrorCode.LEGACY_NAS_TERMINAL_CONTRACT,
            )

            old_token = fixed_invalid_marker(
                strategy,
                -1,
                "entry",
                "prerequisite",
                0,
                0,
                0,
                0,
                failed_check="post-nas-health",
            ).replace(b"post-nas-health", b"post-nas-observation")
            with self.assertRaises(ReduceError) as rejected_old:
                reduce_stream(
                    BytesIO(b"\n".join((*prefix, old_token)) + b"\n"),
                    FINAL_EXPERIMENT,
                    strategy,
                )
            self.assertEqual(
                rejected_old.exception.code,
                ErrorCode.IMSA_FINAL_INVALID_SHAPE,
            )

    def legacy_v9_strategy_entry_slot_and_terminal_contracts_fail_closed(self) -> None:
        with self.assertRaises(ReduceError) as raised:
            reduce_stream(
                BytesIO(fixed_window_stream(PAIRED_STRATEGY)),
                FINAL_EXPERIMENT,
                QUIET_STRATEGY,
            )
        self.assertEqual(
            raised.exception.code, ErrorCode.IMSA_FINAL_ENTRY_CONTRACT
        )

        mutations = (
            (b"request_deadline_ms=900", b"request_deadline_ms=901"),
            (
                b"slot=7 boundary=slot-start wds_drains=15",
                b"slot=7 boundary=slot-start wds_drains=14",
            ),
            (
                b"slot=7 boundary=slot-post-subslots wds_drains=16",
                b"slot=7 boundary=slot-post-subslots wds_drains=15",
            ),
            (b"completion_code=3", b"completion_code=4"),
            (b"imsa_transaction_delta=32", b"imsa_transaction_delta=31"),
        )
        pristine = fixed_window_stream(PAIRED_STRATEGY)
        for old, new in mutations:
            with self.subTest(old=old, new=new):
                self.assertEqual(pristine.count(old), 1)
                with self.assertRaises(ReduceError):
                    reduce_stream(
                        BytesIO(pristine.replace(old, new, 1)),
                        FINAL_EXPERIMENT,
                        PAIRED_STRATEGY,
                    )

        quiet_lines = fixed_window_lines(QUIET_STRATEGY)
        start = next(
            index
            for index, line in enumerate(quiet_lines)
            if b"slot=0 boundary=slot-start" in line
        )
        quiet_lines.insert(
            start + 1,
            b"imsa_registration attempt=0 status=0 qmi_error=0 "
            b"registration=0 technology=1",
        )
        with self.assertRaises(ReduceError) as raised:
            reduce_stream(
                BytesIO(b"\n".join(quiet_lines) + b"\n"),
                FINAL_EXPERIMENT,
                QUIET_STRATEGY,
            )
        self.assertEqual(
            raised.exception.code, ErrorCode.IMSA_FINAL_SLOT_CONTRACT
        )

        paired_lines = fixed_window_lines(PAIRED_STRATEGY)
        paired_lines = [
            line
            for line in paired_lines
            if not line.startswith(b"imsa_voice attempt=7 ")
        ]
        with self.assertRaises(ReduceError) as raised:
            reduce_stream(
                BytesIO(b"\n".join(paired_lines) + b"\n"),
                FINAL_EXPERIMENT,
                PAIRED_STRATEGY,
            )
        self.assertEqual(
            raised.exception.code, ErrorCode.IMSA_FINAL_SLOT_CONTRACT
        )

        early_terminal = fixed_window_prefix_before(
            PAIRED_STRATEGY, b"slot=7 boundary=slot-start"
        )
        early_terminal.append(
            b"imsa_ready registration=registered service=available "
            b"technology=wwan"
        )
        with self.assertRaises(ReduceError) as raised:
            reduce_stream(
                BytesIO(b"\n".join(early_terminal) + b"\n"),
                FINAL_EXPERIMENT,
                PAIRED_STRATEGY,
            )
        self.assertEqual(
            raised.exception.code, ErrorCode.IMSA_TERMINAL_CONTRACT
        )

        unknown_phase = fixed_window_prefix_before(
            PAIRED_STRATEGY, b"ims_final_observation phase=entry "
        )
        unknown_phase.append(
            b"ims_final_observation phase=private-extension secret=2025550123"
        )
        with self.assertRaises(ReduceError) as raised:
            reduce_stream(
                BytesIO(b"\n".join(unknown_phase) + b"\n"),
                FINAL_EXPERIMENT,
                PAIRED_STRATEGY,
            )
        self.assertEqual(
            raised.exception.code, ErrorCode.IMSA_FINAL_INVALID_SHAPE
        )

        wrong_completion = fixed_window_stream(QUIET_STRATEGY).replace(
            b"prerequisites_ok=0 imsa_status=4 ",
            b"prerequisites_ok=0 imsa_status=3 ",
            1,
        )
        with self.assertRaises(ReduceError) as raised:
            reduce_stream(
                BytesIO(wrong_completion),
                FINAL_EXPERIMENT,
                QUIET_STRATEGY,
            )
        self.assertEqual(raised.exception.code, ErrorCode.CALL_DONE_SHAPE)

    def legacy_v9_accepts_only_producer_reachable_infrastructure_failures(self) -> None:
        entry_prefix = fixed_window_prefix_before(
            PAIRED_STRATEGY, b"ims_final_observation phase=entry "
        )
        slot_zero_prefix = fixed_window_prefix_before(
            PAIRED_STRATEGY, b"slot=0 boundary=slot-start"
        )
        slot_one_prefix = fixed_window_prefix_before(
            PAIRED_STRATEGY, b"slot=1 boundary=slot-start"
        )
        registration_one_prefix = fixed_window_prefix_before(
            PAIRED_STRATEGY, b"imsa_registration attempt=1 "
        )
        voice_one_prefix = fixed_window_prefix_before(
            PAIRED_STRATEGY, b"imsa_voice attempt=1 "
        )
        post_one_prefix = fixed_window_prefix_before(
            PAIRED_STRATEGY,
            b"slot=1 boundary=slot-post-subslots",
        )
        terminal_prefix = fixed_window_prefix_before(
            PAIRED_STRATEGY, b"ims_final_observation phase=terminal "
        )
        quiet_post_zero_prefix = fixed_window_prefix_before(
            QUIET_STRATEGY,
            b"slot=0 boundary=slot-post-subslots",
        )

        failed_registration = list(registration_one_prefix)
        failed_registration.append(
            b"imsa_registration attempt=1 status=1 qmi_error=42 "
            b"registration=4294967295 technology=4294967295"
        )
        timed_out_registration = list(registration_one_prefix)
        timed_out_registration.append(
            b"imsa_registration attempt=1 status=-1 qmi_error=65535 "
            b"registration=4294967295 technology=4294967295"
        )
        failed_voice = list(voice_one_prefix)
        failed_voice.append(
            b"imsa_voice attempt=1 status=1 qmi_error=42 "
            b"service=4294967295 technology=4294967295"
        )
        timed_out_voice = list(voice_one_prefix)
        timed_out_voice.append(
            b"imsa_voice attempt=1 status=-1 qmi_error=65535 "
            b"service=4294967295 technology=4294967295"
        )

        cases = (
            (
                BEGIN_MODE.splitlines(),
                fixed_invalid_marker(
                    PAIRED_STRATEGY, -1, "entry", "prerequisite", 0, 0, 0, 0,
                    failed_check="bootstrap-init-syshealth",
                    ims_wds_next_transaction=0,
                    imsa_next_transaction=3,
                ),
            ),
            (
                entry_prefix,
                fixed_invalid_marker(
                    PAIRED_STRATEGY, -1, "entry", "wds-drain", 0, 0, 0, 0
                ),
            ),
            (
                entry_prefix,
                fixed_invalid_marker(
                    PAIRED_STRATEGY, -1, "entry", "clock", 0, 1, 0, 0
                ),
            ),
            (
                slot_zero_prefix,
                fixed_invalid_marker(
                    PAIRED_STRATEGY, 0, "slot-start", "clock", 0, 1, 0, 0
                ),
            ),
            (
                slot_one_prefix,
                fixed_invalid_marker(
                    PAIRED_STRATEGY, 1, "slot-start", "deadline", 1, 2, 1, 1
                ),
            ),
            (
                slot_one_prefix,
                fixed_invalid_marker(
                    PAIRED_STRATEGY, 1, "slot-start", "deadline", 1, 3, 1, 1
                ),
            ),
            (
                slot_one_prefix,
                fixed_invalid_marker(
                    PAIRED_STRATEGY, 1, "slot-start", "wds-drain", 1, 2, 1, 1
                ),
            ),
            (
                slot_one_prefix,
                fixed_invalid_marker(
                    PAIRED_STRATEGY, 1, "slot-start", "imsa-drain", 1, 3, 1, 1
                ),
            ),
            (
                registration_one_prefix,
                fixed_invalid_marker(
                    PAIRED_STRATEGY, 1, "slot-start", "registration-query",
                    1, 3, 1, 1,
                ),
            ),
            (
                failed_registration,
                fixed_invalid_marker(
                    PAIRED_STRATEGY, 1, "slot-start", "registration-query",
                    1, 3, 2, 1,
                ),
            ),
            (
                timed_out_registration,
                fixed_invalid_marker(
                    PAIRED_STRATEGY, 1, "slot-start", "deadline",
                    1, 3, 2, 1,
                ),
            ),
            (
                voice_one_prefix,
                fixed_invalid_marker(
                    PAIRED_STRATEGY, 1, "slot-start", "voice-query",
                    1, 3, 2, 1,
                ),
            ),
            (
                failed_voice,
                fixed_invalid_marker(
                    PAIRED_STRATEGY, 1, "slot-start", "voice-query",
                    1, 3, 2, 2,
                ),
            ),
            (
                timed_out_voice,
                fixed_invalid_marker(
                    PAIRED_STRATEGY, 1, "slot-start", "deadline",
                    1, 3, 2, 2,
                ),
            ),
            (
                post_one_prefix,
                fixed_invalid_marker(
                    PAIRED_STRATEGY, 1, "slot-post-subslots", "deadline",
                    1, 3, 2, 2,
                ),
            ),
            (
                post_one_prefix,
                fixed_invalid_marker(
                    PAIRED_STRATEGY, 1, "slot-post-subslots", "deadline",
                    1, 4, 2, 2,
                ),
            ),
            (
                quiet_post_zero_prefix,
                fixed_invalid_marker(
                    QUIET_STRATEGY, 0, "slot-start", "imsa-drain",
                    0, 1, 0, 0,
                ),
            ),
            (
                terminal_prefix,
                fixed_invalid_marker(
                    PAIRED_STRATEGY, 16, "window-end", "deadline",
                    16, 32, 16, 16,
                ),
            ),
            (
                terminal_prefix,
                fixed_invalid_marker(
                    PAIRED_STRATEGY, 16, "window-end", "deadline",
                    16, 33, 16, 16,
                ),
            ),
            (
                terminal_prefix,
                fixed_invalid_marker(
                    PAIRED_STRATEGY, 16, "window-end", "transaction",
                    16, 33, 16, 16,
                ),
            ),
        )
        for prefix, marker in cases:
            with self.subTest(marker=marker):
                with self.assertRaises(FinalObservationError) as raised:
                    reduce_stream(
                        BytesIO(b"\n".join((*prefix, marker)) + b"\n"),
                        FINAL_EXPERIMENT,
                        PAIRED_STRATEGY
                        if b"strategy=paired" in marker
                        else QUIET_STRATEGY,
                    )
                self.assertEqual(
                    raised.exception.code,
                    ErrorCode.IMSA_FINAL_OBSERVATION_INVALID,
                )

        impossible = (
            (
                [],
                fixed_invalid_marker(
                    PAIRED_STRATEGY, -1, "entry", "prerequisite", 0, 0, 0, 0,
                    failed_check="bootstrap-init-syshealth",
                ),
            ),
            (
                entry_prefix,
                fixed_invalid_marker(
                    PAIRED_STRATEGY, -1, "entry", "observer", 0, 0, 0, 0
                ),
            ),
            (
                slot_zero_prefix,
                fixed_invalid_marker(
                    PAIRED_STRATEGY, 0, "slot-start", "wds-drain", 0, 1, 0, 0
                ),
            ),
            (
                voice_one_prefix,
                fixed_invalid_marker(
                    PAIRED_STRATEGY, 1, "slot-start", "registration-query",
                    1, 3, 2, 1,
                ),
            ),
            (
                failed_registration,
                fixed_invalid_marker(
                    PAIRED_STRATEGY, 1, "slot-start", "deadline",
                    1, 3, 2, 1,
                ),
            ),
            (
                failed_voice,
                fixed_invalid_marker(
                    PAIRED_STRATEGY, 1, "slot-start", "deadline",
                    1, 3, 2, 2,
                ),
            ),
            (
                terminal_prefix,
                fixed_invalid_marker(
                    PAIRED_STRATEGY, 16, "window-end", "deadline",
                    16, 31, 16, 16,
                ),
            ),
        )
        for prefix, marker in impossible:
            with self.subTest(impossible=marker):
                with self.assertRaises(ReduceError) as raised:
                    reduce_stream(
                        BytesIO(b"\n".join((*prefix, marker)) + b"\n"),
                        FINAL_EXPERIMENT,
                        PAIRED_STRATEGY,
                    )
                self.assertEqual(
                    raised.exception.code, ErrorCode.IMSA_FINAL_INVALID_ORDER
                )

    def legacy_v9_prerequisite_failed_check_set_and_prefix_matrix(self) -> None:
        self.assertEqual(FINAL_OBSERVATION_FAILED_CHECKS, EXPECTED_FAILED_CHECKS)

        entry_prefix = fixed_window_prefix_before(
            PAIRED_STRATEGY, b"ims_final_observation phase=entry "
        )
        owner_ready_prefix = fixed_window_prefix_before(
            PAIRED_STRATEGY, b"wds_policy result=ready "
        )
        wds_ready_prefix = fixed_window_prefix_before(
            PAIRED_STRATEGY, b"bootstrap domain=dfs-policy-endpoint "
        )
        dfs_partial_prefix = fixed_window_prefix_before(
            PAIRED_STRATEGY, b"bootstrap domain=dfs-policy-enable "
        )
        owner_failed_prefix = (
            BEGIN_MODE + PASSIVE_CONNECTION + SOLE_SETTINGS_DEFERRED
        ).splitlines()
        post_dfs_prefix = SOLE_THROUGH_POST_DFS.splitlines()

        def successful_pre(registrations: list[int]) -> list[bytes]:
            return [
                (
                    f"imsa_pre_sockets attempt={attempt} status=0 "
                    f"qmi_error=0 registration={registration} technology=1 "
                    "registration_present=1"
                ).encode("ascii")
                for attempt, registration in enumerate(registrations)
            ]

        early_registration = [
            *post_dfs_prefix,
            *successful_pre([1]),
        ]
        query_failure = [
            *post_dfs_prefix,
            b"imsa_pre_sockets attempt=0 status=1 qmi_error=42 "
            b"registration=4294967295 technology=4294967295 "
            b"registration_present=0",
        ] + [
            (
                f"imsa_pre_sockets attempt={attempt} status=0 qmi_error=0 "
                "registration=0 technology=1 registration_present=1"
            ).encode("ascii")
            for attempt in range(1, 60)
        ]
        missing_registration = [
            *post_dfs_prefix,
            b"imsa_pre_sockets attempt=0 status=0 qmi_error=0 "
            b"registration=4294967295 technology=1 registration_present=0",
            *[
                (
                    f"imsa_pre_sockets attempt={attempt} status=0 qmi_error=0 "
                    "registration=0 technology=1 registration_present=1"
                ).encode("ascii")
                for attempt in range(1, 60)
            ],
        ]
        nonzero_registration = [
            *post_dfs_prefix,
            (
                b"imsa_pre_sockets attempt=0 status=0 qmi_error=0 "
                b"registration=4294967295 technology=1 "
                b"registration_present=1"
            ),
            *successful_pre([0] * 60)[1:],
        ]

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
        accepted: dict[str, tuple[list[bytes], int]] = {}
        for check in EXPECTED_FAILED_CHECKS[2:34]:
            if check in owner_blockers:
                accepted[check] = (BEGIN_MODE.splitlines(), 0)
            elif check == "bootstrap-init-nas-primary":
                accepted[check] = (
                    nas_projection_prefix(
                        nas_bootstrap_lines(
                            primary_failures={"nas-serving": "status-1"}
                        )
                    ),
                    8,
                )
            elif check == "bootstrap-init-nas-secondary":
                accepted[check] = (
                    nas_projection_prefix(
                        nas_bootstrap_lines(
                            secondary_failures={"nas-serving": "status-1"}
                        )
                    ),
                    8,
                )
            elif check == "ims-owner-dfs-wds":
                accepted[check] = (BEGIN_MODE.splitlines(), 7)
            else:
                accepted[check] = (entry_prefix, 8)
        accepted.update(
            {
                "ims-owner-dfs-link-observer": (owner_ready_prefix, 7),
                "ims-owner-dfs-wds-policy": (owner_ready_prefix, 7),
                "ims-owner-dfs-ipa-filter": (wds_ready_prefix, 7),
                "ims-owner-dfs-policy": (dfs_partial_prefix, 7),
                "post-dfs-settings-link": (
                    SOLE_THROUGH_DFS.splitlines(),
                    7,
                ),
                "pre-window-registration-observed": (early_registration, 8),
                "pre-window-query-failure": (query_failure, 8),
                "pre-window-registration-missing": (missing_registration, 8),
                "pre-window-registration-nonzero": (nonzero_registration, 8),
            }
        )
        post_nas_failure_prefix = [
            (
                legacy_nas_terminal(
                    outcome="tlv-malformed",
                    attempts=7,
                    nas_serving_observation=1,
                )
                if line.startswith(b"legacy_nas_terminal ")
                else line
            )
            for line in entry_prefix
        ]
        for check in EXPECTED_FAILED_CHECKS[47:]:
            accepted[check] = (
                post_nas_failure_prefix
                if check == "post-nas-health"
                else entry_prefix,
                9 if check == "entry-ims-wds-transaction-not-8" else 8,
            )

        data_dms_index = EXPECTED_FAILED_CHECKS.index("uim-data-plane-dms")
        for check, (prefix, transaction) in tuple(accepted.items()):
            if EXPECTED_FAILED_CHECKS.index(check) <= data_dms_index:
                continue
            if not any(
                line.startswith(b"legacy_nas_terminal ") for line in prefix
            ):
                prefix = [*prefix, legacy_nas_terminal()]
            accepted[check] = (prefix, transaction)

        self.assertEqual(len(accepted), 54)
        self.assertEqual(
            set(accepted),
            set(EXPECTED_FAILED_CHECKS)
            - {
                "none",
                "internal-contract",
                "ims-owner-dfs-qos-invariant",
                "pre-window-wds-continuity",
                "pre-window-dfs-socket-prepare",
                "pre-window-dfs-socket-query",
            },
        )
        for check, (prefix, transaction) in accepted.items():
            marker = fixed_invalid_marker(
                PAIRED_STRATEGY,
                -1,
                "entry",
                "prerequisite",
                0,
                0,
                0,
                0,
                failed_check=check,
                ims_wds_next_transaction=transaction,
            )
            with self.subTest(check=check):
                with self.assertRaises(FinalObservationError) as raised:
                    reduce_stream(
                        BytesIO(b"\n".join((*prefix, marker)) + b"\n"),
                        FINAL_EXPERIMENT,
                        PAIRED_STRATEGY,
                    )
                self.assertIn(
                    f"reason=prerequisite failed_check={check}",
                    raised.exception.detail,
                )

        unreachable = {
            "internal-contract": (BEGIN_MODE.splitlines(), 0),
            "ims-owner-dfs-qos-invariant": (owner_ready_prefix, 7),
            "pre-window-wds-continuity": (entry_prefix, 8),
            "pre-window-dfs-socket-prepare": (early_registration, 8),
            "pre-window-dfs-socket-query": (early_registration, 8),
        }
        for check, (prefix, transaction) in unreachable.items():
            marker = fixed_invalid_marker(
                PAIRED_STRATEGY,
                -1,
                "entry",
                "prerequisite",
                0,
                0,
                0,
                0,
                failed_check=check,
                ims_wds_next_transaction=transaction,
            )
            with self.subTest(unreachable=check):
                with self.assertRaises(ReduceError) as raised:
                    reduce_stream(
                        BytesIO(b"\n".join((*prefix, marker)) + b"\n"),
                        FINAL_EXPERIMENT,
                        PAIRED_STRATEGY,
                    )
                self.assertEqual(
                    raised.exception.code, ErrorCode.IMSA_FINAL_INVALID_ORDER
                )

        pre_states = {
            "pre-window-registration-observed": early_registration,
            "pre-window-query-failure": query_failure,
            "pre-window-registration-missing": missing_registration,
            "pre-window-registration-nonzero": nonzero_registration,
        }
        for state, prefix in pre_states.items():
            for check in pre_states:
                marker = fixed_invalid_marker(
                    PAIRED_STRATEGY,
                    -1,
                    "entry",
                    "prerequisite",
                    0,
                    0,
                    0,
                    0,
                    failed_check=check,
                )
                with self.subTest(pre_state=state, claimed_check=check):
                    expected_error = (
                        FinalObservationError if state == check else ReduceError
                    )
                    with self.assertRaises(expected_error) as raised:
                        reduce_stream(
                            BytesIO(
                                b"\n".join(
                                    (*prefix, legacy_nas_terminal(), marker)
                                )
                                + b"\n"
                            ),
                            FINAL_EXPERIMENT,
                            PAIRED_STRATEGY,
                        )
                    expected_code = (
                        ErrorCode.IMSA_FINAL_OBSERVATION_INVALID
                        if state == check
                        else ErrorCode.IMSA_FINAL_INVALID_ORDER
                    )
                    self.assertEqual(raised.exception.code, expected_code)

        settled_common_prefixes = (
            (BEGIN_MODE.splitlines(), 0),
            (owner_ready_prefix, 7),
            (wds_ready_prefix, 7),
            (dfs_partial_prefix, 7),
            (SOLE_THROUGH_DFS.splitlines(), 7),
            (entry_prefix, 8),
        )
        for prefix, transaction in settled_common_prefixes:
            marker = fixed_invalid_marker(
                PAIRED_STRATEGY,
                -1,
                "entry",
                "prerequisite",
                0,
                0,
                0,
                0,
                failed_check="bootstrap-init-syshealth",
                ims_wds_next_transaction=transaction,
            )
            with self.subTest(settled_common=prefix[-1]):
                with self.assertRaises(FinalObservationError):
                    reduce_stream(
                        BytesIO(b"\n".join((*prefix, marker)) + b"\n"),
                        FINAL_EXPERIMENT,
                        PAIRED_STRATEGY,
                    )

        impossible_common_prefixes = (
            owner_failed_prefix,
            SOLE_THROUGH_POST_DFS.splitlines(),
            [*SOLE_THROUGH_POST_DFS.splitlines(), *successful_pre([0] * 5)],
            [
                *SOLE_THROUGH_DFS.splitlines(),
                SOLE_POST_DFS_SETTINGS.rstrip(b"\n"),
            ],
        )
        for prefix in impossible_common_prefixes:
            marker = fixed_invalid_marker(
                PAIRED_STRATEGY,
                -1,
                "entry",
                "prerequisite",
                0,
                0,
                0,
                0,
                failed_check="bootstrap-init-syshealth",
            )
            with self.subTest(interrupted_common=prefix[-1]):
                with self.assertRaises(ReduceError) as raised:
                    reduce_stream(
                        BytesIO(b"\n".join((*prefix, marker)) + b"\n"),
                        FINAL_EXPERIMENT,
                        PAIRED_STRATEGY,
                    )
                self.assertEqual(
                    raised.exception.code, ErrorCode.IMSA_FINAL_INVALID_ORDER
                )

        blocker_spoof = fixed_invalid_marker(
            PAIRED_STRATEGY,
            -1,
            "entry",
            "prerequisite",
            0,
            0,
            0,
            0,
            failed_check="uim-data-plane-dpm",
            ims_wds_next_transaction=7,
        )
        with self.assertRaises(ReduceError) as raised:
            reduce_stream(
                BytesIO(
                    b"\n".join((*owner_ready_prefix, blocker_spoof)) + b"\n"
                ),
                FINAL_EXPERIMENT,
                PAIRED_STRATEGY,
            )
        self.assertEqual(
            raised.exception.code, ErrorCode.IMSA_FINAL_INVALID_ORDER
        )

        missing_local = fixed_invalid_marker(
            PAIRED_STRATEGY,
            -1,
            "entry",
            "prerequisite",
            0,
            0,
            0,
            0,
            failed_check="entry-imsa-fd",
        )
        with self.assertRaises(ReduceError) as raised:
            reduce_stream(
                BytesIO(
                    b"\n".join((*missing_registration, missing_local)) + b"\n"
                ),
                FINAL_EXPERIMENT,
                PAIRED_STRATEGY,
            )
        self.assertEqual(
            raised.exception.code, ErrorCode.IMSA_FINAL_INVALID_ORDER
        )

    def legacy_v9_prerequisite_failed_check_spoofing_fails_closed(self) -> None:
        entry_prefix = fixed_window_prefix_before(
            PAIRED_STRATEGY, b"ims_final_observation phase=entry "
        )
        old_image137 = (
            b"ims_final_observation phase=invalid "
            b"strategy=paired-imsa-16x3s slot=-1 boundary=entry "
            b"reason=prerequisite final_window_status=1 slots_completed=0 "
            b"wds_drains=0 imsa_registration_requests=0 "
            b"imsa_voice_requests=0 ims_wds_next_transaction=8 "
            b"final_age_3s_bucket=absent"
        )
        malformed = (
            old_image137,
            fixed_invalid_marker(
                PAIRED_STRATEGY, -1, "entry", "prerequisite", 0, 0, 0, 0
            ),
            fixed_invalid_marker(
                PAIRED_STRATEGY, -1, "entry", "clock", 0, 1, 0, 0,
                failed_check="bootstrap-init-syshealth",
            ),
            fixed_invalid_marker(
                PAIRED_STRATEGY, -1, "entry", "prerequisite", 0, 0, 0, 0,
                failed_check="bootstrap-init-syshealth",
            ).replace(
                b"failed_check=bootstrap-init-syshealth",
                b"failed_check=private-secret",
            ),
            fixed_invalid_marker(
                PAIRED_STRATEGY, -1, "entry", "prerequisite", 0, 0, 0, 0,
                failed_check="bootstrap-init-syshealth",
            ).replace(
                b"failed_check=bootstrap-init-syshealth ",
                b"failed_check=bootstrap-init-syshealth duplicate=1 ",
            ),
        )
        for marker in malformed:
            with self.subTest(marker=marker):
                with self.assertRaises(ReduceError) as raised:
                    reduce_stream(
                        BytesIO(b"\n".join((*entry_prefix, marker)) + b"\n"),
                        FINAL_EXPERIMENT,
                        PAIRED_STRATEGY,
                    )
                self.assertEqual(
                    raised.exception.code, ErrorCode.IMSA_FINAL_INVALID_SHAPE
                )

        old_cli = subprocess.run(
            [
                sys.executable,
                "-I",
                "-S",
                str(REDUCER),
                FINAL_EXPERIMENT,
                PAIRED_STRATEGY,
                HOST_REDUCTION_CONTRACT,
            ],
            input=BEGIN_MODE + old_image137 + b"\n",
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        self.assertEqual(old_cli.returncode, 1)
        self.assertEqual(old_cli.stdout, b"")
        self.assertEqual(
            old_cli.stderr,
            b"native IMS diagnostic reduction failed "
            b"code=imsa_final_invalid_shape\n",
        )

        classified_marker = fixed_invalid_marker(
            PAIRED_STRATEGY,
            -1,
            "entry",
            "prerequisite",
            0,
            0,
            0,
            0,
            failed_check="bootstrap-init-syshealth",
            ims_wds_next_transaction=0,
        )
        classified_cli = subprocess.run(
            [
                sys.executable,
                "-I",
                "-S",
                str(REDUCER),
                FINAL_EXPERIMENT,
                PAIRED_STRATEGY,
                HOST_REDUCTION_CONTRACT,
            ],
            input=(
                b"\n".join(
                    (
                        *inject_nas_trace(BEGIN_MODE.splitlines()),
                        classified_marker,
                    )
                )
                + b"\n"
            ),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        self.assertEqual(classified_cli.returncode, 1)
        self.assertEqual(classified_cli.stdout, b"")
        self.assertEqual(
            classified_cli.stderr,
            b"native IMS diagnostic reduction failed "
            b"code=imsa_final_observation_invalid "
            b"strategy=paired-imsa-16x3s slot=-1 boundary=entry "
            b"reason=prerequisite failed_check=bootstrap-init-syshealth "
            b"final_window_status=1 slots_completed=0 wds_drains=0 "
            b"imsa_registration_requests=0 imsa_voice_requests=0 "
            b"ims_wds_next_transaction=0 final_age_3s_bucket=absent\n",
        )

        for check in EXPECTED_FAILED_CHECKS[1:]:
            marker = fixed_invalid_marker(
                PAIRED_STRATEGY,
                -1,
                "entry",
                "clock",
                0,
                1,
                0,
                0,
                failed_check=check,
            )
            with self.subTest(non_prerequisite_check=check):
                with self.assertRaises(ReduceError) as raised:
                    reduce_stream(
                        BytesIO(b"\n".join((*entry_prefix, marker)) + b"\n"),
                        FINAL_EXPERIMENT,
                        PAIRED_STRATEGY,
                    )
                self.assertEqual(
                    raised.exception.code, ErrorCode.IMSA_FINAL_INVALID_SHAPE
                )

        adversarial = (
            (
                BEGIN_MODE.splitlines(),
                "bootstrap-init-syshealth",
                8,
            ),
            (
                BEGIN_MODE.splitlines(),
                "post-dfs-settings-link",
                7,
            ),
            (
                SOLE_THROUGH_POST_DFS.splitlines(),
                "post-dfs-settings-link",
                8,
            ),
            (entry_prefix, "pre-window-query-failure", 8),
            (entry_prefix, "pre-window-registration-missing", 8),
            (entry_prefix, "pre-window-registration-nonzero", 8),
            (entry_prefix, "entry-imsa-fd", 9),
            (entry_prefix, "entry-ims-wds-transaction-not-8", 8),
        )
        for prefix, check, transaction in adversarial:
            marker = fixed_invalid_marker(
                PAIRED_STRATEGY,
                -1,
                "entry",
                "prerequisite",
                0,
                0,
                0,
                0,
                failed_check=check,
                ims_wds_next_transaction=transaction,
            )
            with self.subTest(prefix_spoof=check):
                with self.assertRaises(ReduceError) as raised:
                    reduce_stream(
                        BytesIO(b"\n".join((*prefix, marker)) + b"\n"),
                        FINAL_EXPERIMENT,
                        PAIRED_STRATEGY,
                    )
                self.assertEqual(
                    raised.exception.code, ErrorCode.IMSA_FINAL_INVALID_ORDER
                )

    def legacy_v9_continuity_requires_immediate_matching_invalid_receipt(self) -> None:
        cases = (
            (
                PAIRED_STRATEGY,
                fixed_window_prefix_before(
                    PAIRED_STRATEGY,
                    b"ims_final_observation phase=entry ",
                ),
                -1,
                "entry",
                "absent",
                (0, 0, 0, 0),
            ),
            (
                PAIRED_STRATEGY,
                fixed_window_prefix_before(
                    PAIRED_STRATEGY, b"slot=5 boundary=slot-start"
                ),
                5,
                "slot-start",
                "5",
                (5, 10, 5, 5),
            ),
            (
                PAIRED_STRATEGY,
                fixed_window_prefix_before(
                    PAIRED_STRATEGY,
                    b"slot=5 boundary=slot-post-subslots",
                ),
                5,
                "slot-post-subslots",
                "5",
                (5, 11, 6, 6),
            ),
            (
                QUIET_STRATEGY,
                fixed_window_prefix_before(
                    QUIET_STRATEGY,
                    b"slot=5 boundary=slot-post-subslots",
                ),
                5,
                "slot-post-subslots",
                "5",
                (5, 11, 0, 0),
            ),
            (
                PAIRED_STRATEGY,
                fixed_window_prefix_before(
                    PAIRED_STRATEGY,
                    b"ims_final_observation phase=terminal ",
                ),
                16,
                "window-end",
                "16plus",
                (16, 32, 16, 16),
            ),
        )
        for strategy, prefix, slot, boundary, age, progress in cases:
            slots, drains, registrations, voices = progress
            continuity = fixed_continuity_marker(slot, boundary, age)
            invalid = fixed_invalid_marker(
                strategy,
                slot,
                boundary,
                "wds-continuity",
                slots,
                drains,
                registrations,
                voices,
                final_age_3s_bucket=age,
            )
            with self.subTest(strategy=strategy, boundary=boundary):
                with self.assertRaises(ContinuityError) as raised:
                    reduce_stream(
                        BytesIO(
                            b"\n".join((*prefix, continuity, invalid)) + b"\n"
                        ),
                        FINAL_EXPERIMENT,
                        strategy,
                    )
                self.assertIn("phase=final-observation", raised.exception.detail)
                self.assertIn(f"strategy={strategy}", raised.exception.detail)
                self.assertIn(
                    f"slots_completed={slots}", raised.exception.detail
                )
                self.assertIn(
                    "verbose_type=cm verbose_end=protocol-timeout",
                    raised.exception.detail,
                )
                self.assertIn(
                    f"final_age_3s_bucket={age}", raised.exception.detail
                )

        prefix = fixed_window_prefix_before(
            PAIRED_STRATEGY, b"slot=5 boundary=slot-start"
        )
        continuity = fixed_continuity_marker(5, "slot-start", "5")
        invalid = fixed_invalid_marker(
            PAIRED_STRATEGY, 5, "slot-start", "wds-continuity",
            5, 10, 5, 5, final_age_3s_bucket="5",
        )
        malformed_pairs = (
            (*prefix, continuity),
            (*prefix, continuity, b"private interposed line", invalid),
            (*prefix, invalid),
            (*prefix, continuity, invalid.replace(b"wds_drains=10", b"wds_drains=9")),
            (*prefix, continuity, invalid.replace(
                b"final_age_3s_bucket=5", b"final_age_3s_bucket=4"
            )),
        )
        for lines in malformed_pairs:
            with self.subTest(lines=lines[-2:]):
                with self.assertRaises(ReduceError) as raised:
                    reduce_stream(
                        BytesIO(b"\n".join(lines) + b"\n"),
                        FINAL_EXPERIMENT,
                        PAIRED_STRATEGY,
                    )
                self.assertIn(
                    raised.exception.code,
                    {
                        ErrorCode.IMSA_FINAL_INVALID_ORDER,
                        ErrorCode.IMS_WDS_CONTINUITY_INVALID_SHAPE,
                    },
                )

        for verbose_end in (
            "protocol-timeout",
            "client-end",
            "explicit-deactivation",
        ):
            continuity = fixed_continuity_marker(
                5, "slot-start", "5", verbose_end=verbose_end
            )
            with self.subTest(verbose_end=verbose_end):
                with self.assertRaises(ContinuityError):
                    reduce_stream(
                        BytesIO(
                            b"\n".join((*prefix, continuity, invalid)) + b"\n"
                        ),
                        FINAL_EXPERIMENT,
                        PAIRED_STRATEGY,
                    )
        impossible_projection = fixed_continuity_marker(
            5,
            "slot-start",
            "5",
            verbose_type="internal",
            verbose_end="protocol-timeout",
        )
        with self.assertRaises(ReduceError) as raised:
            reduce_stream(
                BytesIO(
                    b"\n".join((*prefix, impossible_projection, invalid))
                    + b"\n"
                ),
                FINAL_EXPERIMENT,
                PAIRED_STRATEGY,
            )
        self.assertEqual(
            raised.exception.code,
            ErrorCode.IMS_WDS_CONTINUITY_INVALID_SHAPE,
        )

        passive_prefix = (
            b"ims_wds result=passive-connect-invalid "
            b"experiment=passive-connected phase=passive-connect "
            b"boundary=start-response-observer reason=not-connected "
            b"wait_started=0 status=disconnected seen=0 reconfiguration=0 "
            b"wrong_family=0 recovered=0 current_connected=0 malformed=0 "
            b"cause_shape=verbose basic_end=absent verbose_type=cm "
        )
        for verbose_end in (
            b"protocol-timeout",
            b"client-end",
            b"explicit-deactivation",
        ):
            marker = (
                passive_prefix
                + b"verbose_end="
                + verbose_end
                + b" bearer_age_5s_bucket=absent\n"
            )
            with self.subTest(passive_verbose_end=verbose_end):
                with self.assertRaises(PassiveConnectError):
                    reduce_stream(
                        BytesIO(BEGIN_MODE + marker),
                        FINAL_EXPERIMENT,
                        PAIRED_STRATEGY,
                    )
                with self.assertRaises(ReduceError) as legacy:
                    reduce_stream(
                        BytesIO(BEGIN_MODE + marker),
                        FINAL_EXPERIMENT,
                    )
                self.assertEqual(
                    legacy.exception.code,
                    ErrorCode.IMS_OWNER_PASSIVE_CONNECT_INVALID_SHAPE,
                )

    def legacy_v9_continuity_requires_semantic_failure_without_drain(self) -> None:
        boundaries = (
            (-1, "entry", b"ims_final_observation phase=entry ", 0, 0),
            (5, "slot-start", b"slot=5 boundary=slot-start", 5, 10),
            (
                5,
                "slot-post-subslots",
                b"slot=5 boundary=slot-post-subslots",
                5,
                11,
            ),
            (
                16,
                "window-end",
                b"ims_final_observation phase=terminal ",
                16,
                32,
            ),
        )
        for strategy in (PAIRED_STRATEGY, QUIET_STRATEGY):
            paired = strategy == PAIRED_STRATEGY
            for slot, boundary, next_marker, slots, drains in boundaries:
                prefix = fixed_window_prefix_before(strategy, next_marker)
                if boundary == "slot-post-subslots":
                    requests = slot + 1 if paired else 0
                else:
                    requests = slot if paired and slot >= 0 else 0
                invalid = fixed_invalid_marker(
                    strategy,
                    slot,
                    boundary,
                    "wds-continuity",
                    slots,
                    drains,
                    requests,
                    requests,
                    final_age_3s_bucket="absent",
                )
                for status in ("connected", "none"):
                    continuity = fixed_nonsemantic_drain_continuity_marker(
                        slot, boundary, status
                    )
                    with self.subTest(
                        strategy=strategy,
                        boundary=boundary,
                        status=status,
                    ):
                        with self.assertRaises(ReduceError) as raised:
                            reduce_stream(
                                BytesIO(
                                    b"\n".join(
                                        (*prefix, continuity, invalid)
                                    )
                                    + b"\n"
                                ),
                                FINAL_EXPERIMENT,
                                strategy,
                            )
                        self.assertEqual(
                            raised.exception.code,
                            ErrorCode.IMS_WDS_CONTINUITY_INVALID_SHAPE,
                        )

        paired_prefix = fixed_window_prefix_before(
            PAIRED_STRATEGY, b"slot=5 boundary=slot-start"
        )
        semantic_continuity = fixed_nonsemantic_drain_continuity_marker(
            5, "slot-start", "connected"
        ).replace(b"malformed=0", b"malformed=1", 1)
        semantic_invalid = fixed_invalid_marker(
            PAIRED_STRATEGY,
            5,
            "slot-start",
            "wds-continuity",
            5,
            10,
            5,
            5,
            final_age_3s_bucket="absent",
        )
        with self.assertRaises(ContinuityError):
            reduce_stream(
                BytesIO(
                    b"\n".join(
                        (*paired_prefix, semantic_continuity, semantic_invalid)
                    )
                    + b"\n"
                ),
                FINAL_EXPERIMENT,
                PAIRED_STRATEGY,
            )

        legacy_clean_drain = ACTIVE_THROUGH_POST_DFS + PRE_ZERO + cause_marker(
            b"ims_wds result=connection-continuity-invalid "
            b"phase=pre-socket attempt=-1 boundary=after-pre-loop "
            b"status=connected reconfiguration=0 wrong_family=0 recovered=0 "
            b"current_connected=1 malformed=0 drain=1\n"
        )
        with self.assertRaises(ContinuityError):
            reduce_stream(BytesIO(legacy_clean_drain))

    def legacy_v14_nas_primary_required_failure_projection_matrix(self) -> None:
        outcomes = (
            ("transport", "transport-failed", None, None),
            (
                ("status-1", 1),
                "response-status-1",
                "request-invalid",
                "malformed-message",
            ),
            ("status-minus-1", "response-status-minus-1", None, None),
        )

        def assert_projection(
            strategy: str,
            nas_lines: list[bytes],
            phase: str,
            outcome: str,
            qmi_error_class: str | None = None,
            qmi_error_detail: str | None = None,
        ) -> None:
            source = b"\n".join(
                (
                    *nas_projection_prefix(nas_lines, strategy),
                    nas_prerequisite_marker(strategy),
                )
            ) + b"\n"
            with self.assertRaises(FinalObservationError) as raised:
                reduce_stream(
                    BytesIO(source),
                    FINAL_EXPERIMENT,
                    strategy,
                    HOST_REDUCTION_CONTRACT,
                )
            self.assertEqual(
                raised.exception.code,
                ErrorCode.IMSA_FINAL_OBSERVATION_INVALID,
            )
            suffix = (
                f"nas_primary_failure_phase={phase} "
                f"nas_primary_failure_outcome={outcome}"
            )
            if qmi_error_class is not None:
                suffix += (
                    " nas_primary_failure_qmi_error_class="
                    f"{qmi_error_class}"
                )
            if qmi_error_detail is not None:
                suffix += (
                    " nas_primary_failure_qmi_error_detail="
                    f"{qmi_error_detail}"
                )
            self.assertTrue(raised.exception.detail.endswith(suffix))
            for forbidden in (
                " errno=",
                " qmi_error=",
                " bytes=",
                "node=",
                "port=",
            ):
                self.assertNotIn(forbidden, raised.exception.detail)

        for strategy in (PAIRED_STRATEGY, QUIET_STRATEGY):
            with self.subTest(strategy=strategy, phase="bind-open"):
                assert_projection(
                    strategy,
                    nas_bootstrap_lines(primary_bind="lookup"),
                    "bind-open",
                    "lookup-failed",
                )
            for (
                producer_outcome,
                projected_outcome,
                qmi_error_class,
                qmi_error_detail,
            ) in outcomes:
                with self.subTest(
                    strategy=strategy,
                    phase="bind",
                    outcome=producer_outcome,
                ):
                    assert_projection(
                        strategy,
                        nas_bootstrap_lines(primary_bind=producer_outcome),
                        "bind",
                        projected_outcome,
                        qmi_error_class,
                        qmi_error_detail,
                    )
            for domain, _message, phase, required in NAS_FULL_REQUESTS:
                if not required or phase is None:
                    continue
                for (
                    producer_outcome,
                    projected_outcome,
                    qmi_error_class,
                    qmi_error_detail,
                ) in outcomes:
                    with self.subTest(
                        strategy=strategy,
                        phase=phase,
                        outcome=producer_outcome,
                    ):
                        assert_projection(
                            strategy,
                            nas_bootstrap_lines(
                                primary_failures={domain: producer_outcome}
                            ),
                            phase,
                            projected_outcome,
                            qmi_error_class,
                            qmi_error_detail,
                        )

    def legacy_v14_nas_qmi_error_projection_is_exhaustive_over_nonzero_u16(
        self,
    ) -> None:
        no_effect = {26}
        unsupported_command = {25, 71, 94}
        request_invalid_details = {
            1: "malformed-message",
            17: "missing-argument",
            19: "argument-too-long",
            45: "invalid-data-format",
            48: "invalid-argument",
            70: "invalid-operation",
        }
        request_invalid = set(request_invalid_details)
        state_unavailable = {
            23,
            52,
            53,
            68,
            74,
            90,
            93,
            95,
            116,
            117,
            118,
        }
        named_classes = (
            no_effect,
            unsupported_command,
            request_invalid,
            state_unavailable,
        )
        for index, values in enumerate(named_classes):
            self.assertFalse(
                values & set().union(*named_classes[index + 1 :])
            )
        for qmi_error in range(1, 65536):
            expected = (
                "no-effect"
                if qmi_error in no_effect
                else "unsupported-command"
                if qmi_error in unsupported_command
                else "request-invalid"
                if qmi_error in request_invalid
                else "state-unavailable"
                if qmi_error in state_unavailable
                else "other"
            )
            actual = _nas_qmi_error_class(qmi_error)
            if actual != expected:
                self.fail(
                    f"QMI error {qmi_error} classified as {actual}, "
                    f"expected {expected}"
                )
            expected_detail = request_invalid_details.get(qmi_error)
            actual_detail = _nas_qmi_error_detail(qmi_error)
            if actual_detail != expected_detail:
                self.fail(
                    f"QMI error {qmi_error} detailed as {actual_detail}, "
                    f"expected {expected_detail}"
                )
            self.assertEqual(
                actual_detail is not None,
                actual == "request-invalid",
            )
        boundary_expectations = {
            1: "request-invalid",
            2: "other",
            16: "other",
            17: "request-invalid",
            18: "other",
            19: "request-invalid",
            20: "other",
            23: "state-unavailable",
            24: "other",
            25: "unsupported-command",
            26: "no-effect",
            27: "other",
            44: "other",
            45: "request-invalid",
            46: "other",
            47: "other",
            48: "request-invalid",
            49: "other",
            69: "other",
            70: "request-invalid",
            71: "unsupported-command",
            72: "other",
            89: "other",
            90: "state-unavailable",
            91: "other",
            92: "other",
            93: "state-unavailable",
            94: "unsupported-command",
            95: "state-unavailable",
            96: "other",
            115: "other",
            116: "state-unavailable",
            117: "state-unavailable",
            118: "state-unavailable",
            119: "other",
            65535: "other",
        }
        self.assertEqual(
            {
                value: _nas_qmi_error_class(value)
                for value in boundary_expectations
            },
            boundary_expectations,
        )
        for invalid in (-1, 0, 65536, True, 1.0):
            with self.subTest(invalid=invalid):
                with self.assertRaises(ValueError):
                    _nas_qmi_error_class(invalid)  # type: ignore[arg-type]
                with self.assertRaises(ValueError):
                    _nas_qmi_error_detail(invalid)  # type: ignore[arg-type]

    def legacy_v14_nas_qmi_error_projection_reaches_both_strategies(
        self,
    ) -> None:
        projections = (
            (26, "no-effect", None),
            (25, "unsupported-command", None),
            (1, "request-invalid", "malformed-message"),
            (17, "request-invalid", "missing-argument"),
            (19, "request-invalid", "argument-too-long"),
            (45, "request-invalid", "invalid-data-format"),
            (48, "request-invalid", "invalid-argument"),
            (70, "request-invalid", "invalid-operation"),
            (23, "state-unavailable", None),
            (42, "other", None),
        )
        for strategy in (PAIRED_STRATEGY, QUIET_STRATEGY):
            for qmi_error, expected_class, expected_detail in projections:
                with self.subTest(
                    strategy=strategy,
                    qmi_error=qmi_error,
                    expected_class=expected_class,
                ):
                    source = b"\n".join(
                        (
                            *nas_projection_prefix(
                                nas_bootstrap_lines(
                                    primary_failures={
                                        "nas-system-info": (
                                            "status-1",
                                            qmi_error,
                                        )
                                    }
                                ),
                                strategy,
                            ),
                            nas_prerequisite_marker(strategy),
                        )
                    ) + b"\n"
                    with self.assertRaises(FinalObservationError) as raised:
                        reduce_stream(
                            BytesIO(source),
                            FINAL_EXPERIMENT,
                            strategy,
                            HOST_REDUCTION_CONTRACT,
                        )
                    self.assertTrue(
                        raised.exception.detail.endswith(
                            "nas_primary_failure_phase=system-info "
                            "nas_primary_failure_outcome=response-status-1 "
                            "nas_primary_failure_qmi_error_class="
                            f"{expected_class}"
                            + (
                                " nas_primary_failure_qmi_error_detail="
                                f"{expected_detail}"
                                if expected_detail is not None
                                else ""
                            )
                        )
                    )

    def legacy_v14_nas_qmi_error_class_detail_suffix_grammar_is_closed(
        self,
    ) -> None:
        def projected_error(
            outcome: str,
            qmi_error_class: str | None,
            phase: str = "system-info",
            qmi_error_detail: str | None = None,
        ) -> FinalObservationError:
            return FinalObservationError(
                PAIRED_STRATEGY,
                -1,
                "entry",
                "prerequisite",
                "bootstrap-init-nas-primary",
                1,
                0,
                0,
                0,
                0,
                8,
                "absent",
                phase,
                outcome,
                qmi_error_class,
                qmi_error_detail,
            )

        for qmi_error_class in (
            "no-effect",
            "unsupported-command",
            "state-unavailable",
            "other",
        ):
            error = projected_error("response-status-1", qmi_error_class)
            self.assertTrue(
                error.detail.endswith(
                    "nas_primary_failure_outcome=response-status-1 "
                    "nas_primary_failure_qmi_error_class="
                    f"{qmi_error_class}"
                )
            )
            self.assertNotIn(
                "nas_primary_failure_qmi_error_detail=", error.detail
            )

        request_invalid_details = (
            "malformed-message",
            "missing-argument",
            "argument-too-long",
            "invalid-data-format",
            "invalid-argument",
            "invalid-operation",
        )
        for qmi_error_detail in request_invalid_details:
            with self.subTest(qmi_error_detail=qmi_error_detail):
                error = projected_error(
                    "response-status-1",
                    "request-invalid",
                    qmi_error_detail=qmi_error_detail,
                )
                self.assertTrue(
                    error.detail.endswith(
                        "nas_primary_failure_outcome=response-status-1 "
                        "nas_primary_failure_qmi_error_class=request-invalid "
                        "nas_primary_failure_qmi_error_detail="
                        f"{qmi_error_detail}"
                    )
                )
                self.assertEqual(
                    error.detail.count(
                        "nas_primary_failure_qmi_error_detail="
                    ),
                    1,
                )

        with self.assertRaises(TypeError):
            projected_error("response-status-1", "request-invalid")
        for invalid_detail in ("", "unknown", "invalid_operation"):
            with self.subTest(invalid_detail=invalid_detail):
                with self.assertRaises(TypeError):
                    projected_error(
                        "response-status-1",
                        "request-invalid",
                        qmi_error_detail=invalid_detail,
                    )

        for qmi_error_class in (
            "no-effect",
            "unsupported-command",
            "state-unavailable",
            "other",
        ):
            for qmi_error_detail in request_invalid_details:
                with self.subTest(
                    qmi_error_class=qmi_error_class,
                    qmi_error_detail=qmi_error_detail,
                ):
                    with self.assertRaises(TypeError):
                        projected_error(
                            "response-status-1",
                            qmi_error_class,
                            qmi_error_detail=qmi_error_detail,
                        )

        for outcome, phase in (
            ("lookup-failed", "bind-open"),
            ("transport-failed", "system-info"),
            ("response-status-minus-1", "system-info"),
        ):
            error = projected_error(outcome, None, phase)
            self.assertNotIn(
                "nas_primary_failure_qmi_error_class=", error.detail
            )
            for qmi_error_class in (
                "no-effect",
                "unsupported-command",
                "request-invalid",
                "state-unavailable",
                "other",
            ):
                with self.subTest(
                    outcome=outcome, qmi_error_class=qmi_error_class
                ):
                    with self.assertRaises(TypeError):
                        projected_error(outcome, qmi_error_class, phase)
            with self.assertRaises(TypeError):
                projected_error(
                    outcome,
                    None,
                    phase,
                    "malformed-message",
                )
            with self.assertRaises(TypeError):
                projected_error(
                    outcome,
                    "request-invalid",
                    phase,
                    "malformed-message",
                )

        for invalid_class in (
            None,
            "",
            "unknown",
            "not-supported",
            "unsupported_command",
        ):
            with self.subTest(invalid_class=invalid_class):
                with self.assertRaises(TypeError):
                    projected_error("response-status-1", invalid_class)

        for qmi_error_class, qmi_error_detail in (
            ("other", None),
            (None, "malformed-message"),
            ("request-invalid", "malformed-message"),
        ):
            with self.subTest(
                non_primary_class=qmi_error_class,
                non_primary_detail=qmi_error_detail,
            ):
                with self.assertRaises(TypeError):
                    FinalObservationError(
                        PAIRED_STRATEGY,
                        -1,
                        "entry",
                        "prerequisite",
                        "bootstrap-init-syshealth",
                        1,
                        0,
                        0,
                        0,
                        0,
                        0,
                        "absent",
                        None,
                        None,
                        qmi_error_class,
                        qmi_error_detail,
                    )

    def legacy_v14_nas_primary_first_required_failure_ignores_optionals(self) -> None:
        marker = nas_prerequisite_marker(PAIRED_STRATEGY)
        multiple = nas_bootstrap_lines(
            primary_failures={
                "nas-signal": "status-1",
                "nas-event": "transport",
                "nas-query-7c": "status-minus-1",
            }
        )
        with self.assertRaises(FinalObservationError) as raised:
            reduce_stream(
                BytesIO(
                    b"\n".join(
                        (*nas_projection_prefix(multiple), marker)
                    )
                    + b"\n"
                ),
                FINAL_EXPERIMENT,
                PAIRED_STRATEGY,
                HOST_REDUCTION_CONTRACT,
            )
        self.assertTrue(
            raised.exception.detail.endswith(
                "nas_primary_failure_phase=signal "
                "nas_primary_failure_outcome=response-status-1 "
                "nas_primary_failure_qmi_error_class=other"
            )
        )

        optional_domains = tuple(
            domain
            for domain, _message, _phase, required in NAS_FULL_REQUESTS
            if not required
        )
        for domain in optional_domains:
            for outcome in ("transport", "status-1", "status-minus-1"):
                optional_only = nas_bootstrap_lines(
                    primary_failures={domain: outcome}
                )
                with self.subTest(
                    domain=domain, outcome=outcome, later_required=False
                ):
                    with self.assertRaises(ReduceError) as invalid:
                        reduce_stream(
                            BytesIO(
                                b"\n".join(
                                    (
                                        *nas_projection_prefix(optional_only),
                                        marker,
                                    )
                                )
                                + b"\n"
                            ),
                            FINAL_EXPERIMENT,
                            PAIRED_STRATEGY,
                            HOST_REDUCTION_CONTRACT,
                        )
                    self.assertEqual(
                        invalid.exception.code,
                        ErrorCode.NAS_PRIMARY_PROJECTION_INVALID,
                    )

                optional_then_required = nas_bootstrap_lines(
                    primary_failures={
                        domain: outcome,
                        "nas-query-150": "transport",
                    }
                )
                with self.subTest(
                    domain=domain, outcome=outcome, later_required=True
                ):
                    with self.assertRaises(FinalObservationError) as selected:
                        reduce_stream(
                            BytesIO(
                                b"\n".join(
                                    (
                                        *nas_projection_prefix(
                                            optional_then_required
                                        ),
                                        marker,
                                    )
                                )
                                + b"\n"
                            ),
                            FINAL_EXPERIMENT,
                            PAIRED_STRATEGY,
                            HOST_REDUCTION_CONTRACT,
                        )
                    self.assertTrue(
                        selected.exception.detail.endswith(
                            "nas_primary_failure_phase=query-150 "
                            "nas_primary_failure_outcome=transport-failed"
                        )
                    )

    def legacy_v14_nas_primary_order_and_join_fail_closed(self) -> None:
        marker = nas_prerequisite_marker(PAIRED_STRATEGY)
        valid_failure = nas_bootstrap_lines(
            primary_failures={"nas-serving": "status-1"}
        )
        primary_full_start = valid_failure.index(
            b"bootstrap_nas subscription=0 full=1"
        )
        secondary_full_start = valid_failure.index(
            b"bootstrap_nas subscription=1 full=1"
        )
        serving_index = primary_full_start + 1
        query_43a_index = next(
            index
            for index, line in enumerate(valid_failure)
            if b"domain=nas-query-43a " in line
        )
        malformed_sequences = {
            "swapped-bind-begin": [
                b"bootstrap_nas subscription=1 full=0",
                *valid_failure[1:],
            ],
            "duplicate-bind-begin": [
                valid_failure[0],
                valid_failure[0],
                *valid_failure[1:],
            ],
            "missing-bind-begin": valid_failure[1:],
            "lookup-after-begin": [
                valid_failure[0],
                b"bootstrap domain=nas lookup_failed errno=-19",
                *valid_failure[2:],
            ],
            "lookup-in-full": [
                *valid_failure[:serving_index],
                b"bootstrap domain=nas lookup_failed errno=-19",
                *valid_failure[serving_index + 1 :],
            ],
            "domain-mismatch": [
                *valid_failure[:serving_index],
                nas_result("nas-signal", "0034", "status-1"),
                *valid_failure[serving_index + 1 :],
            ],
            "message-mismatch": [
                *valid_failure[:serving_index],
                nas_result("nas-serving", "006c", "status-1"),
                *valid_failure[serving_index + 1 :],
            ],
            "omitted-request": [
                *valid_failure[:serving_index],
                *valid_failure[serving_index + 1 :],
            ],
            "reordered-request": [
                *valid_failure[:serving_index],
                valid_failure[serving_index + 1],
                valid_failure[serving_index],
                *valid_failure[serving_index + 2 :],
            ],
            "duplicate-43a": [
                *valid_failure[:query_43a_index],
                valid_failure[query_43a_index],
                *valid_failure[query_43a_index:],
            ],
            "43b-replaced-by-43a": [
                *valid_failure[: query_43a_index + 1],
                valid_failure[query_43a_index],
                *valid_failure[query_43a_index + 2 :],
            ],
            "premature-final": valid_failure[:serving_index + 1],
            "missing-primary-full": [
                *valid_failure[:primary_full_start],
                *valid_failure[secondary_full_start:],
            ],
            "secondary-full-first": [
                *valid_failure[:primary_full_start],
                *valid_failure[secondary_full_start:],
                *valid_failure[primary_full_start:secondary_full_start],
            ],
            "extra-bind-in-full": [
                *valid_failure[:serving_index],
                nas_result("nas-bind", "0045"),
                *valid_failure[serving_index + 1 :],
            ],
            "extra-after-settled": [
                *valid_failure,
                b"bootstrap_nas subscription=0 full=0",
            ],
        }
        failed_bind = nas_bootstrap_lines(primary_bind="status-1")
        failed_bind_secondary_full = failed_bind.index(
            b"bootstrap_nas subscription=1 full=1"
        )
        malformed_sequences["primary-full-after-failed-bind"] = [
            *failed_bind[:failed_bind_secondary_full],
            b"bootstrap_nas subscription=0 full=1",
            *(
                nas_result(domain, message)
                for domain, message, _phase, _required in NAS_FULL_REQUESTS
            ),
            *failed_bind[failed_bind_secondary_full:],
        ]

        for name, nas_lines in malformed_sequences.items():
            with self.subTest(name=name):
                with self.assertRaises(ReduceError) as raised:
                    reduce_stream(
                        BytesIO(
                            b"\n".join(
                                (*nas_projection_prefix(nas_lines), marker)
                            )
                            + b"\n"
                        ),
                        FINAL_EXPERIMENT,
                        PAIRED_STRATEGY,
                        HOST_REDUCTION_CONTRACT,
                    )
                self.assertEqual(
                    raised.exception.code,
                    ErrorCode.NAS_PRIMARY_PROJECTION_INVALID,
                )

        join_cases = {
            "absent": [],
            "incomplete": [
                b"bootstrap_nas subscription=0 full=0",
                nas_result("nas-bind", "0045"),
            ],
            "primary-success": nas_bootstrap_lines(),
            "secondary-only": nas_bootstrap_lines(
                secondary_failures={"nas-serving": "transport"}
            ),
        }
        for name, nas_lines in join_cases.items():
            with self.subTest(join=name):
                with self.assertRaises(ReduceError) as raised:
                    reduce_stream(
                        BytesIO(
                            b"\n".join(
                                (*nas_projection_prefix(nas_lines), marker)
                            )
                            + b"\n"
                        ),
                        FINAL_EXPERIMENT,
                        PAIRED_STRATEGY,
                        HOST_REDUCTION_CONTRACT,
                    )
                self.assertEqual(
                    raised.exception.code,
                    ErrorCode.NAS_PRIMARY_PROJECTION_INVALID,
                )

        later_marker = nas_prerequisite_marker(
            PAIRED_STRATEGY, "bootstrap-init-nas-secondary"
        )
        with self.assertRaises(ReduceError) as later:
            reduce_stream(
                BytesIO(
                    b"\n".join(
                        (
                            *nas_projection_prefix(valid_failure),
                            later_marker,
                        )
                    )
                    + b"\n"
                ),
                FINAL_EXPERIMENT,
                PAIRED_STRATEGY,
                HOST_REDUCTION_CONTRACT,
            )
        self.assertEqual(
            later.exception.code, ErrorCode.NAS_PRIMARY_PROJECTION_INVALID
        )

        earlier_marker = nas_prerequisite_marker(
            PAIRED_STRATEGY, "bootstrap-init-syshealth"
        )
        with self.assertRaises(FinalObservationError) as earlier:
            reduce_stream(
                BytesIO(
                    b"\n".join(
                        (
                            *nas_projection_prefix(valid_failure),
                            earlier_marker,
                        )
                    )
                    + b"\n"
                ),
                FINAL_EXPERIMENT,
                PAIRED_STRATEGY,
                HOST_REDUCTION_CONTRACT,
            )
        self.assertNotIn("nas_primary_failure_", earlier.exception.detail)

    def legacy_v14_nas_primary_numeric_and_shape_inputs_fail_closed(self) -> None:
        invalid_bind_results = (
            b"bootstrap domain=nas-bind message=0x0045 transport_failed errno=+1",
            b"bootstrap domain=nas-bind message=0x0045 transport_failed errno=-0",
            b"bootstrap domain=nas-bind message=0x0045 transport_failed errno=01",
            b"bootstrap domain=nas-bind message=0x0045 transport_failed errno=2147483648",
            b"bootstrap domain=nas-bind message=0x0045 status=expected-failure qmi_error=0 bytes=14",
            b"bootstrap domain=nas-bind message=0x0045 status=2 qmi_error=0 bytes=14",
            b"bootstrap domain=nas-bind message=0x0045 status=0 qmi_error=1 bytes=14",
            b"bootstrap domain=nas-bind message=0x0045 status=1 qmi_error=0 bytes=14",
            b"bootstrap domain=nas-bind message=0x0045 status=1 qmi_error=01 bytes=14",
            b"bootstrap domain=nas-bind message=0x0045 status=1 qmi_error=65536 bytes=14",
            b"bootstrap domain=nas-bind message=0x0045 status=-1 qmi_error=+1 bytes=14",
            b"bootstrap domain=nas-bind message=0x0045 status=0 qmi_error=0 bytes=01",
            b"bootstrap domain=nas-bind message=0x0045 status=0 qmi_error=0 bytes=1025",
            b"bootstrap domain=nas-bind message=0x045 status=0 qmi_error=0 bytes=14",
            b"bootstrap domain=nas-bind message=0X0045 status=0 qmi_error=0 bytes=14",
            b"bootstrap domain=nas-bind message=0x0045 status=0 qmi_error=0 bytes=14 secret=2025550123",
            b"bootstrap domain=nas-private message=0x0045 status=0 qmi_error=0 bytes=14",
            b"bootstrap_nas subscription=2 full=0",
            b"bootstrap_nas subscription=0 full=00",
            b"bootstrap_nas_private subscription=0 full=0",
        )
        for invalid_result in invalid_bind_results:
            with self.subTest(invalid_result=invalid_result):
                source = (
                    BEGIN_MODE
                    + b"bootstrap_nas subscription=0 full=0\n"
                    + invalid_result
                    + b"\n"
                )
                with self.assertRaises(ReduceError) as raised:
                    reduce_stream(
                        BytesIO(source),
                        FINAL_EXPERIMENT,
                        PAIRED_STRATEGY,
                        HOST_REDUCTION_CONTRACT,
                    )
                self.assertEqual(
                    raised.exception.code,
                    ErrorCode.NAS_PRIMARY_PROJECTION_INVALID,
                )
                self.assertNotIn(
                    b"2025550123", str(raised.exception).encode("ascii")
                )

        malformed_terminator = (
            BEGIN_MODE
            + b"bootstrap_nas subscription=0 full=0\r\r\n"
        )
        with self.assertRaises(ReduceError) as terminated:
            reduce_stream(
                BytesIO(malformed_terminator),
                FINAL_EXPERIMENT,
                PAIRED_STRATEGY,
                HOST_REDUCTION_CONTRACT,
            )
        self.assertEqual(
            terminated.exception.code,
            ErrorCode.NAS_PRIMARY_PROJECTION_INVALID,
        )

    def legacy_v14_host_contract_requires_nas_on_every_terminal_path(self) -> None:
        partial = [
            b"bootstrap_nas subscription=0 full=0",
            nas_result("nas-bind", "0045"),
        ]
        primary_failure = nas_bootstrap_lines(
            primary_failures={"nas-serving": "status-1"}
        )
        secondary_failure = nas_bootstrap_lines(
            secondary_failures={"nas-serving": "status-1"}
        )

        for strategy in (PAIRED_STRATEGY, QUIET_STRATEGY):
            for name, lines in (("absent", []), ("partial", partial)):
                with self.subTest(strategy=strategy, path="eof", case=name):
                    with self.assertRaises(ReduceError) as raised:
                        reduce_stream(
                            BytesIO(b"\n".join(lines) + (b"\n" if lines else b"")),
                            FINAL_EXPERIMENT,
                            strategy,
                            HOST_REDUCTION_CONTRACT,
                        )
                    self.assertEqual(
                        raised.exception.code,
                        ErrorCode.NAS_PRIMARY_PROJECTION_INVALID,
                    )

            complete = fixed_window_lines(strategy)
            terminal_cases = {
                "absent": complete,
                "partial": inject_nas_trace(complete, partial),
                "primary-failure": inject_nas_trace(
                    complete, primary_failure
                ),
                "secondary-failure": inject_nas_trace(
                    complete, secondary_failure
                ),
            }
            for name, lines in terminal_cases.items():
                with self.subTest(
                    strategy=strategy, path="success", case=name
                ):
                    with self.assertRaises(ReduceError) as raised:
                        reduce_stream(
                            BytesIO(b"\n".join(lines) + b"\n"),
                            FINAL_EXPERIMENT,
                            strategy,
                            HOST_REDUCTION_CONTRACT,
                        )
                    self.assertEqual(
                        raised.exception.code,
                        ErrorCode.NAS_PRIMARY_PROJECTION_INVALID,
                    )

            projected = reduce_stream(
                BytesIO(
                    b"\n".join(inject_nas_trace(complete)) + b"\n"
                ),
                FINAL_EXPERIMENT,
                strategy,
                HOST_REDUCTION_CONTRACT,
            )
            self.assertEqual(
                projected,
                reduce_stream(
                    BytesIO(b"\n".join(complete) + b"\n"),
                    FINAL_EXPERIMENT,
                    strategy,
                ),
            )

            continuity_prefix = fixed_window_prefix_before(
                strategy, b"slot=5 boundary=slot-start"
            )
            continuity = fixed_continuity_marker(
                5, "slot-start", "5"
            )
            requests = 5 if strategy == PAIRED_STRATEGY else 0
            continuity_invalid = fixed_invalid_marker(
                strategy,
                5,
                "slot-start",
                "wds-continuity",
                5,
                10,
                requests,
                requests,
                final_age_3s_bucket="5",
            )
            for name, nas_lines in (("absent", []), ("partial", partial)):
                lines = (
                    continuity_prefix
                    if name == "absent"
                    else inject_nas_trace(continuity_prefix, nas_lines)
                )
                with self.subTest(
                    strategy=strategy, path="continuity", case=name
                ):
                    with self.assertRaises(ReduceError) as raised:
                        reduce_stream(
                            BytesIO(
                                b"\n".join(
                                    (*lines, continuity, continuity_invalid)
                                )
                                + b"\n"
                            ),
                            FINAL_EXPERIMENT,
                            strategy,
                            HOST_REDUCTION_CONTRACT,
                        )
                    self.assertEqual(
                        raised.exception.code,
                        ErrorCode.NAS_PRIMARY_PROJECTION_INVALID,
                    )
            with self.assertRaises(ContinuityError):
                reduce_stream(
                    BytesIO(
                        b"\n".join(
                            (
                                *inject_nas_trace(continuity_prefix),
                                continuity,
                                continuity_invalid,
                            )
                        )
                        + b"\n"
                    ),
                    FINAL_EXPERIMENT,
                    strategy,
                    HOST_REDUCTION_CONTRACT,
                )

            early_marker = fixed_invalid_marker(
                strategy,
                -1,
                "entry",
                "prerequisite",
                0,
                0,
                0,
                0,
                failed_check="bootstrap-init-syshealth",
                ims_wds_next_transaction=0,
            )
            for name, lines in (
                ("absent", BEGIN_MODE.splitlines()),
                (
                    "partial",
                    inject_nas_trace(BEGIN_MODE.splitlines(), partial),
                ),
            ):
                with self.subTest(
                    strategy=strategy, path="fixed-invalid", case=name
                ):
                    with self.assertRaises(ReduceError) as raised:
                        reduce_stream(
                            BytesIO(
                                b"\n".join((*lines, early_marker)) + b"\n"
                            ),
                            FINAL_EXPERIMENT,
                            strategy,
                            HOST_REDUCTION_CONTRACT,
                        )
                    self.assertEqual(
                        raised.exception.code,
                        ErrorCode.NAS_PRIMARY_PROJECTION_INVALID,
                    )
            with self.assertRaises(FinalObservationError):
                reduce_stream(
                    BytesIO(
                        b"\n".join(
                            (
                                *inject_nas_trace(BEGIN_MODE.splitlines()),
                                early_marker,
                            )
                        )
                        + b"\n"
                    ),
                    FINAL_EXPERIMENT,
                    strategy,
                    HOST_REDUCTION_CONTRACT,
                )

        passive = (
            b"ims_wds result=passive-connect-invalid "
            b"experiment=passive-connected phase=passive-connect "
            b"boundary=before-start reason=owner-setup wait_started=0 "
            b"status=none seen=0 reconfiguration=0 wrong_family=0 "
            b"recovered=0 current_connected=0 malformed=0 "
            b"cause_shape=none basic_end=absent verbose_type=absent "
            b"verbose_end=absent bearer_age_5s_bucket=absent"
        )
        for strategy in (PAIRED_STRATEGY, QUIET_STRATEGY):
            for name, lines in (
                ("absent", BEGIN_MODE.splitlines()),
                (
                    "partial",
                    inject_nas_trace(BEGIN_MODE.splitlines(), partial),
                ),
            ):
                with self.subTest(
                    strategy=strategy, path="passive", case=name
                ):
                    with self.assertRaises(ReduceError) as raised:
                        reduce_stream(
                            BytesIO(b"\n".join((*lines, passive)) + b"\n"),
                            FINAL_EXPERIMENT,
                            strategy,
                            HOST_REDUCTION_CONTRACT,
                        )
                    self.assertEqual(
                        raised.exception.code,
                        ErrorCode.NAS_PRIMARY_PROJECTION_INVALID,
                    )
            with self.assertRaises(PassiveConnectError):
                reduce_stream(
                    BytesIO(
                        b"\n".join(
                            (
                                *inject_nas_trace(BEGIN_MODE.splitlines()),
                                passive,
                            )
                        )
                        + b"\n"
                    ),
                    FINAL_EXPERIMENT,
                    strategy,
                    HOST_REDUCTION_CONTRACT,
                )

    def legacy_v14_nas_projection_cli_is_closed_and_private(self) -> None:
        secret = b"2025550123"
        endpoint = b"qmi_service service=3 node=4294967295 port=65535"
        nas_lines = nas_bootstrap_lines(
            primary_failures={"nas-system-info": ("status-1", 48)}
        )
        interleaved: list[bytes] = []
        for line in nas_lines:
            interleaved.extend((line, endpoint, b"private secret=" + secret))
        source = b"\n".join(
            (
                *nas_projection_prefix(interleaved),
                nas_prerequisite_marker(PAIRED_STRATEGY),
            )
        ) + b"\n"
        result = subprocess.run(
            [
                sys.executable,
                "-I",
                "-S",
                str(REDUCER),
                FINAL_EXPERIMENT,
                PAIRED_STRATEGY,
                HOST_REDUCTION_CONTRACT,
            ],
            input=source,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, b"")
        self.assertTrue(
            result.stderr.endswith(
                b"final_age_3s_bucket=absent "
                b"nas_primary_failure_phase=system-info "
                b"nas_primary_failure_outcome=response-status-1 "
                b"nas_primary_failure_qmi_error_class=request-invalid "
                b"nas_primary_failure_qmi_error_detail=invalid-argument\n"
            )
        )
        for forbidden in (
            secret,
            endpoint,
            b"errno=",
            b" qmi_error=",
            b"bytes=",
            b"node=",
            b"port=",
        ):
            self.assertNotIn(forbidden, result.stderr)

    def legacy_cli_failure_code_is_closed_and_does_not_echo_input(self) -> None:
        secret = b"2025550123"
        result = subprocess.run(
            [
                sys.executable,
                "-I",
                "-S",
                str(REDUCER),
                FINAL_EXPERIMENT,
                PAIRED_STRATEGY,
                HOST_REDUCTION_CONTRACT,
            ],
            input=(
                b"imsa_pre_sockets attempt=0 status=0 qmi_error=0 "
                b"registration=" + secret
                + b" technology=1 registration_present=1\n"
            ),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, b"")
        self.assertEqual(
            result.stderr,
            b"native IMS diagnostic reduction failed code=imsa_pre_order\n",
        )
        self.assertNotIn(secret, result.stderr)

        continuity_prefix = fixed_window_prefix_before(
            PAIRED_STRATEGY, b"slot=5 boundary=slot-start"
        )
        continuity_marker = fixed_continuity_marker(5, "slot-start", "5")
        continuity_invalid = fixed_invalid_marker(
            PAIRED_STRATEGY,
            5,
            "slot-start",
            "wds-continuity",
            5,
            10,
            5,
            5,
            final_age_3s_bucket="5",
        )
        continuity = subprocess.run(
            [
                sys.executable,
                "-I",
                "-S",
                str(REDUCER),
                FINAL_EXPERIMENT,
                PAIRED_STRATEGY,
                HOST_REDUCTION_CONTRACT,
            ],
            input=(
                b"untrusted imsi=" + secret + b"\n"
                + b"\n".join(
                    (
                        *inject_nas_trace(continuity_prefix),
                        continuity_marker,
                        continuity_invalid,
                    )
                )
                + b"\n"
            ),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        self.assertEqual(continuity.returncode, 1)
        self.assertEqual(continuity.stdout, b"")
        self.assertEqual(
            continuity.stderr,
            b"native IMS diagnostic reduction failed "
            b"code=ims_wds_continuity_invalid phase=final-observation "
            b"attempt=5 boundary=slot-start status=disconnected "
            b"reconfiguration=0 wrong_family=0 recovered=0 "
            b"current_connected=0 malformed=0 drain=0 "
            b"cause_shape=verbose basic_end=absent verbose_type=cm "
            b"verbose_end=protocol-timeout bearer_age_5s_bucket=24plus "
            b"dfs_policy_success_steps=5 imsa_pre_samples=60 "
            b"imsa_pre_registration_max=0 imsa_registration_samples=5 "
            b"imsa_registration_max=0 imsa_voice_samples=5 "
            b"imsa_voice_available_wwan_samples=0 "
            b"imsa_query_failures=0 dfs_socket_query_batches=0 "
            b"final_age_3s_bucket=5 strategy=paired-imsa-16x3s "
            b"slots_completed=5 wds_drains=10 "
            b"imsa_registration_requests=5 imsa_voice_requests=5 "
            b"final_window_status=2\n",
        )
        self.assertNotIn(secret, continuity.stderr)

        for arguments in ((), ("private-secret-experiment",)):
            with self.subTest(arguments=arguments):
                invalid_experiment = subprocess.run(
                    [sys.executable, "-I", "-S", str(REDUCER), *arguments],
                    input=b"private-secret-input\n",
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    check=False,
                )
                self.assertEqual(invalid_experiment.returncode, 1)
                self.assertEqual(invalid_experiment.stdout, b"")
                self.assertEqual(
                    invalid_experiment.stderr,
                    b"native IMS diagnostic reduction failed "
                    b"code=experiment_contract\n",
                )
                self.assertNotIn(b"private-secret", invalid_experiment.stderr)

    def legacy_v14_cli_requires_experiment_strategy_and_host_contract(self) -> None:
        self.assertEqual(
            HOST_REDUCTION_CONTRACT,
            "first-required-substep-qmi-error-class-detail-closed-v3",
        )
        failures = (
            ((FINAL_EXPERIMENT,), ErrorCode.EXPERIMENT_CONTRACT),
            (
                (FINAL_EXPERIMENT, PAIRED_STRATEGY),
                ErrorCode.EXPERIMENT_CONTRACT,
            ),
            (
                (
                    FINAL_EXPERIMENT,
                    "private-secret-strategy",
                    HOST_REDUCTION_CONTRACT,
                ),
                ErrorCode.FINAL_OBSERVATION_STRATEGY_CONTRACT,
            ),
            (
                (
                    "ims-owner-post-dfs-settings-read-only",
                    PAIRED_STRATEGY,
                    HOST_REDUCTION_CONTRACT,
                ),
                ErrorCode.EXPERIMENT_CONTRACT,
            ),
            (
                (FINAL_EXPERIMENT, PAIRED_STRATEGY, "extra-secret"),
                ErrorCode.NAS_PRIMARY_PROJECTION_INVALID,
            ),
            (
                (
                    FINAL_EXPERIMENT,
                    PAIRED_STRATEGY,
                    "first-required-substep-qmi-error-class-closed-v2",
                ),
                ErrorCode.NAS_PRIMARY_PROJECTION_INVALID,
            ),
            (
                (
                    FINAL_EXPERIMENT,
                    PAIRED_STRATEGY,
                    "first-required-substep-closed-v1",
                ),
                ErrorCode.NAS_PRIMARY_PROJECTION_INVALID,
            ),
            (
                (
                    FINAL_EXPERIMENT,
                    PAIRED_STRATEGY,
                    HOST_REDUCTION_CONTRACT,
                    "extra-secret",
                ),
                ErrorCode.EXPERIMENT_CONTRACT,
            ),
        )
        for arguments, code in failures:
            with self.subTest(arguments=arguments):
                result = subprocess.run(
                    [sys.executable, "-I", "-S", str(REDUCER), *arguments],
                    input=b"private-secret-input\n",
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    check=False,
                )
                self.assertEqual(result.returncode, 1)
                self.assertEqual(result.stdout, b"")
                self.assertEqual(
                    result.stderr,
                    (
                        "native IMS diagnostic reduction failed "
                        f"code={code.value}\n"
                    ).encode("ascii"),
                )
                self.assertNotIn(b"private-secret", result.stderr)

        quiet = subprocess.run(
            [
                sys.executable,
                "-I",
                "-S",
                str(REDUCER),
                FINAL_EXPERIMENT,
                QUIET_STRATEGY,
                HOST_REDUCTION_CONTRACT,
            ],
            input=(
                b"\n".join(
                    inject_nas_trace(fixed_window_lines(QUIET_STRATEGY))
                )
                + b"\n"
            ),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        self.assertEqual(quiet.returncode, 0)
        self.assertEqual(quiet.stderr, b"")
        self.assertEqual(
            quiet.stdout,
            reduce_stream(
                BytesIO(
                    b"\n".join(
                        inject_nas_trace(
                            fixed_window_lines(QUIET_STRATEGY)
                        )
                    )
                    + b"\n"
                ),
                FINAL_EXPERIMENT,
                QUIET_STRATEGY,
                HOST_REDUCTION_CONTRACT,
            ),
        )

    def test_marker_suffix_and_phase_reorder_fail_closed(self) -> None:
        with self.assertRaises(ReduceError):
            reduce_stream(
                BytesIO(
                    b"qmi_cellular_begin transport=qrtr android_stack=false extra=1\n"
                )
            )
        with self.assertRaises(ReduceError):
            reduce_stream(
                BytesIO(
                    b"qmi_cellular_begin transport=qrtr android_stack=false\n"
                    b"qmi_cellular_mode ims_bootstrap_diagnostic=1 call_action=compile-time-disabled target_credit=none\n"
                    b"bootstrap domain=dfs-policy-endpoint message=0x0021 status=0 qmi_error=0 bytes=14\n"
                )
            )

    def test_input_limit_fails_without_echoing_input(self) -> None:
        with self.assertRaises(ReduceError):
            reduce_stream(BytesIO(b"x" * (MAX_INPUT_BYTES + 1)))


class NativeImsReducerV17Test(unittest.TestCase):
    def assert_v17_error(
        self, source: bytes, strategy: str, code: ErrorCode
    ) -> ReduceError:
        with self.assertRaises(ReduceError) as raised:
            reduce_stream(
                BytesIO(source),
                FINAL_OBSERVATION_EXPERIMENT,
                strategy,
                HOST_REDUCTION_CONTRACT,
            )
        self.assertEqual(raised.exception.code, code)
        return raised.exception

    @staticmethod
    def base_progress(strategy: str, slots: int, wds: int = 1) -> tuple[int, ...]:
        query = strategy == QUERY_PRE_STRATEGY
        count = slots if query else 0
        return (
            slots,
            slots + 1,
            wds,
            count,
            count,
            count,
            0,
            3 + slots if query else 3,
        )

    @staticmethod
    def final_continuity_source(
        strategy: str,
        slot: int,
        boundary: str,
        bearer_age_5s_bucket: str,
        *,
        connected: bool = False,
    ) -> bytes:
        if slot == -1 and boundary == "entry":
            target = b"ims_final_observation phase=entry "
            progress = (0, 0)
            final_age = "absent"
        elif 1 <= slot < 16 and boundary == "slot-start":
            target = f"slot={slot} boundary=slot-start".encode("ascii")
            progress = (slot, 2 * slot)
            final_age = "absent" if connected else str(slot)
        elif 0 <= slot < 16 and boundary == "slot-post-subslots":
            target = f"slot={slot} boundary=slot-post-subslots".encode("ascii")
            progress = (slot, 2 * slot + 1)
            final_age = "absent" if connected else str(slot)
        elif slot == 16 and boundary == "window-end":
            target = b"ims_final_observation phase=terminal "
            progress = (16, 32)
            final_age = "absent" if connected else "16plus"
        else:
            raise AssertionError("test final continuity position is not closed")
        lines = v17_lines(strategy)
        matches = [index for index, line in enumerate(lines) if target in line]
        if len(matches) != 1:
            raise AssertionError("test final target must identify one line")
        continuity = v17_final_continuity_marker(
            slot,
            boundary,
            final_age,
            bearer_age_5s_bucket,
            connected=connected,
        )
        invalid = v17_final_invalid(
            strategy,
            failed_check="none",
            ims_wds_next_transaction=8,
            reason="wds-continuity",
            slot=slot,
            boundary=boundary,
            status=2,
            slots_completed=progress[0],
            wds_drains=progress[1],
            final_age_3s_bucket=final_age,
        )
        return b"\n".join((*lines[: matches[0]], continuity, invalid)) + b"\n"

    @staticmethod
    def pre_prefix(strategy: str, state: str, slots: int = 0) -> list[bytes]:
        lines = SOLE_THROUGH_POST_DFS.rstrip(b"\n").splitlines()
        pre = v17_pre_lines(strategy)
        if state == "before-entry":
            return lines
        if state == "active":
            return [*lines, *pre[: 1 + slots]]
        if state == "terminal":
            return [*lines, *pre[:62]]
        raise AssertionError("test PRE state is not closed")

    def test_v17_projects_both_pre_strategies_in_exact_order(self) -> None:
        expected_order = (
            "qmi_begin", "diagnostic_mode", "wds_policy_ready",
            "wds_policy_settings_success",
            "ims_owner_connection_status_request_success",
            "ims_owner_connected_indication_success",
            "ims_owner_immediate_settings_transaction",
            "dfs_policy_success_steps", "ims_owner_post_dfs_settings_success",
            "ims_owner_post_dfs_settings_transaction",
            "imsa_pre_query_strategy", "imsa_pre_quiet_strategy",
            "imsa_pre_entry", "imsa_pre_slot_records", "imsa_pre_terminal",
            "imsa_pre_window_status", "imsa_pre_post_delay",
            "imsa_pre_slots_completed", "imsa_pre_drain_checkpoints",
            "ims_wds_pre_window_drains", "imsa_pre_registration_requests",
            "imsa_pre_response_successes", "imsa_pre_registration_present",
            "imsa_pre_registration_nonzero", "imsa_pre_transaction_delta",
            "ims_wds_pre_window_transaction_delta", "imsa_pre_final_transaction",
            "imsa_final_paired_strategy", "imsa_final_quiet_strategy",
            "imsa_final_entry", "imsa_final_slot_start_records",
            "imsa_final_slot_post_records", "imsa_final_slots_completed",
            "ims_wds_final_window_drains", "imsa_final_registration_requests",
            "imsa_final_voice_requests", "imsa_final_ready_samples",
            "imsa_final_window_status", "imsa_final_completion_code",
            "imsa_final_transaction_delta", "imsa_final_terminal",
            "dfs_socket_query_batches", "voice_dial_records",
            "voice_dial_disabled_records", "dsd_initial_success",
            "ims_upstream_chain_success", "diagnostic_call_path_disabled",
            "qmi_call_done", "legacy_nas_terminal",
            "nas_serving_observation_success", "legacy_nas_attempts",
            "nas_legacy_registration_one", "qmi_cellular_done", "payload_done",
            "payload_fail_fast",
        )
        self.assertEqual(V17_OUTPUT_ORDER, expected_order)
        for strategy in PRE_WINDOW_STRATEGIES:
            with self.subTest(strategy=strategy):
                source = v17_stream(strategy, 1)
                output = reduce_stream(
                    BytesIO(source),
                    FINAL_OBSERVATION_EXPERIMENT,
                    strategy,
                    HOST_REDUCTION_CONTRACT,
                )
                keys = [line.split(b"=", 1)[0].decode("ascii") for line in output.splitlines()]
                self.assertEqual(keys, list(expected_order))
                result = reduced_v17(source, strategy)
                query = strategy == QUERY_PRE_STRATEGY
                self.assertEqual(result["imsa_pre_query_strategy"], int(query))
                self.assertEqual(result["imsa_pre_quiet_strategy"], int(not query))
                self.assertEqual(result["imsa_pre_entry"], 1)
                self.assertEqual(result["imsa_pre_slot_records"], 60)
                self.assertEqual(result["imsa_pre_terminal"], 1)
                self.assertEqual(result["imsa_pre_window_status"], 0)
                self.assertEqual(result["imsa_pre_post_delay"], 1)
                self.assertEqual(result["imsa_pre_slots_completed"], 60)
                self.assertEqual(result["imsa_pre_drain_checkpoints"], 61)
                self.assertEqual(result["ims_wds_pre_window_drains"], 2)
                self.assertEqual(result["imsa_pre_registration_requests"], 60 if query else 0)
                self.assertEqual(result["imsa_pre_response_successes"], 60 if query else 0)
                self.assertEqual(result["imsa_pre_registration_present"], 60 if query else 0)
                self.assertEqual(result["imsa_pre_registration_nonzero"], 0)
                self.assertEqual(result["imsa_pre_transaction_delta"], 60 if query else 0)
                self.assertEqual(result["ims_wds_pre_window_transaction_delta"], 0)
                self.assertEqual(result["imsa_pre_final_transaction"], 63 if query else 3)
                self.assertEqual(result["imsa_final_paired_strategy"], 0)
                self.assertEqual(result["imsa_final_quiet_strategy"], 1)
                self.assertEqual(result["imsa_final_window_status"], 0)
                self.assertEqual(result["imsa_final_completion_code"], 4)
                self.assertEqual(result["imsa_final_transaction_delta"], 0)
                self.assertEqual(result["legacy_nas_attempts"], 7)
                self.assertEqual(result["nas_legacy_registration_one"], 1)
                for retired in (
                    "imsa_pre_samples", "imsa_pre_registration_max",
                    "imsa_registration_samples", "imsa_registration_max",
                    "imsa_voice_samples", "imsa_voice_available_wwan_samples",
                    "imsa_query_failures", "imsa_pre_gate_success",
                    "dfs_socket_path_success",
                ):
                    self.assertNotIn(retired, result)
                for private in (b"imsa_pre_window phase=", b"bootstrap domain=", b"qmi_error="):
                    self.assertNotIn(private, output)

    def test_v17_clean_fsm_rejects_marker_status_order_and_cross_strategy_mutations(self) -> None:
        for strategy in PRE_WINDOW_STRATEGIES:
            clean = v17_stream(strategy)
            other = QUIET_PRE_STRATEGY if strategy == QUERY_PRE_STRATEGY else QUERY_PRE_STRATEGY
            mutations = {
                "old-pre": clean.replace(
                    v17_pre_lines(strategy)[0],
                    b"imsa_pre_sockets attempt=0 status=0 qmi_error=0 registration=0 technology=1 registration_present=1",
                    1,
                ),
                "wrong-entry-strategy": clean.replace(
                    f"strategy={strategy} slots=60".encode(),
                    f"strategy={other} slots=60".encode(), 1,
                ),
                "missing-entry": clean.replace(v17_pre_lines(strategy)[0] + b"\n", b"", 1),
                "duplicate-entry": clean.replace(
                    v17_pre_lines(strategy)[0] + b"\n",
                    v17_pre_lines(strategy)[0] + b"\n" + v17_pre_lines(strategy)[0] + b"\n",
                    1,
                ),
                "slot-number": clean.replace(b"slot=17 boundary=slot-end", b"slot=18 boundary=slot-end", 1),
                "slot-checkpoint": clean.replace(b"slots_completed=18 imsa_drain_checkpoints=19", b"slots_completed=18 imsa_drain_checkpoints=20", 1),
                "slot-wds": clean.replace(b"slot=17 boundary=slot-end", b"slot=17 boundary=slot-end", 1).replace(b"imsa_drain_checkpoints=19 ims_wds_drains=1", b"imsa_drain_checkpoints=19 ims_wds_drains=2", 1),
                "missing-slot": clean.replace(v17_pre_lines(strategy)[18] + b"\n", b"", 1),
                "terminal-before-slot": clean.replace(
                    v17_pre_lines(strategy)[60] + b"\n" + v17_pre_lines(strategy)[61] + b"\n",
                    v17_pre_lines(strategy)[61] + b"\n" + v17_pre_lines(strategy)[60] + b"\n",
                    1,
                ),
                "missing-terminal": clean.replace(v17_pre_lines(strategy)[61] + b"\n", b"", 1),
                "missing-post-delay": clean.replace(v17_pre_lines(strategy)[62] + b"\n", b"", 1),
                "wrong-final-pre-strategy": clean.replace(
                    b"strategy=quiet-wds-rx-16x3s pre_strategy=" + strategy.encode(),
                    b"strategy=quiet-wds-rx-16x3s pre_strategy=" + other.encode(), 1,
                ),
                "old-final-marker": clean.replace(b" pre_strategy=" + strategy.encode(), b"", 1),
                "old-pre-samples-field": clean.replace(
                    b"scheduled_wds_drains=33 ims_wds_next_transaction=8",
                    b"scheduled_wds_drains=33 pre_samples=60 ims_wds_next_transaction=8",
                    1,
                ),
                "paired-final": clean.replace(b"strategy=quiet-wds-rx-16x3s", b"strategy=paired-imsa-16x3s", 1),
                "old-qmi-done": clean.replace(fixed_qmi_cellular_done(), QMI_CELLULAR_DONE, 1),
                "old-qmi-call": clean.replace(v17_qmi_call_done(), fixed_window_lines(QUIET_STRATEGY)[-2], 1),
            }
            for name, source in mutations.items():
                with self.subTest(strategy=strategy, mutation=name):
                    with self.assertRaises(ReduceError):
                        reduced_v17(source, strategy)

    def test_v17_pre_invalid_reachability_matrix_is_closed_for_both_strategies(self) -> None:
        for strategy in PRE_WINDOW_STRATEGIES:
            query = strategy == QUERY_PRE_STRATEGY
            n = 7
            base = self.base_progress(strategy, n)
            sent = (n, n + 1, 1, n + 1, n, n, 0, n + 4)
            missing = (n, n + 1, 1, n + 1, n + 1, n, 0, n + 4)
            valid = (n, n + 1, 1, n + 1, n + 1, n + 1, 0, n + 4)
            nonzero = (*valid[:6], 1, valid[7])
            cases: list[tuple[str, int, int, str, str, str, tuple[int, ...], int, str | None]] = [
                ("before-entry", 0, -1, "entry", "internal-contract", "internal-contract", (0, 0, 0, 0, 0, 0, 0, 3), 1, None),
                ("before-entry", 0, -1, "entry", "imsa-drain", "entry-imsa-drain", (0, 0, 0, 0, 0, 0, 0, 3), 1, None),
                ("before-entry", 0, -1, "entry", "wds-drain", "entry-wds-drain", (0, 1, 0, 0, 0, 0, 0, 3), 1, "drain"),
                ("before-entry", 0, -1, "entry", "wds-continuity", "entry-wds-continuity", (0, 1, 0, 0, 0, 0, 0, 3), 2, "semantic"),
                ("before-entry", 0, -1, "entry", "clock", "origin-clock", self.base_progress(strategy, 0), 1, None),
                ("active", n, n, "slot-start", "clock", "slot-start-clock", base, 1, None),
                ("active", n, n, "slot-start", "deadline", "slot-start-deadline", base, 1, None),
                ("active", n, n, "request-window", "imsa-drain", "request-window-rx", sent if query else base, 1, None),
                ("active", n, n, "request-window", "deadline", "request-window-deadline", valid if query else base, 1, None),
                ("active", n, n, "slot-end", "imsa-drain", "slot-end-rx", valid if query else base, 1, None),
                ("active", n, n, "slot-end", "deadline", "slot-end-deadline", valid if query else base, 1, None),
                ("active", n, n, "request-window", "unexpected-response", "unexpected-response", sent if query else base, 1, None),
                ("active", n, n, "slot-end", "unexpected-response", "unexpected-response", valid if query else base, 1, None),
                ("active", n, n, "slot-start", "transaction", "transaction", base, 1, None),
            ]
            if query:
                cases.extend(
                    (
                        ("active", n, n, "slot-start", "registration-transport", "registration-send", base, 1, None),
                        ("active", n, n, "request-window", "registration-response", "registration-response", sent, 1, None),
                        ("active", n, n, "request-window", "registration-missing", "registration-missing", missing, 1, None),
                        ("active", n, n, "request-window", "registration-nonzero", "registration-nonzero", nonzero, 1, None),
                        ("active", n, n, "request-window", "transaction", "transaction", sent, 1, None),
                        ("active", n, n, "request-window", "imsa-drain", "request-window-rx", valid, 1, None),
                        ("active", n, n, "request-window", "deadline", "request-window-deadline", sent, 1, None),
                    )
                )
            full = self.base_progress(strategy, 60)
            cases.extend(
                (
                    ("active", 60, 60, "window-end", "transaction", "transaction", full, 1, None),
                    ("active", 60, 60, "window-end", "clock", "cutoff-clock", full, 1, None),
                    ("active", 60, 60, "window-end", "wds-drain", "cutoff-wds-drain", full, 1, "drain"),
                    ("active", 60, 60, "window-end", "wds-continuity", "cutoff-wds-continuity", full, 2, "semantic"),
                    ("terminal", 60, 60, "post-delay", "clock", "post-delay-clock", self.base_progress(strategy, 60, 2), 1, None),
                    ("terminal", 60, 60, "post-delay", "deadline", "post-delay-deadline", self.base_progress(strategy, 60, 2), 1, None),
                )
            )
            for state, completed, slot, boundary, reason, check, progress, status, wds_kind in cases:
                with self.subTest(strategy=strategy, check=check, boundary=boundary, progress=progress):
                    lines = self.pre_prefix(strategy, state, completed)
                    if wds_kind is not None:
                        lines.append(pre_wds_failure_marker(slot, boundary, wds_kind))
                    marker = v17_pre_invalid(
                        strategy,
                        slot,
                        boundary,
                        reason,
                        check,
                        progress,
                        status=status,
                        entry_imsa_drain_projection=(
                            ("receive-stopped", 0)
                            if check == "entry-imsa-drain"
                            else None
                        ),
                    )
                    lines.append(marker)
                    source = b"private subscriber=2025550123\n" + b"\n".join(lines) + b"\n"
                    error = self.assert_v17_error(
                        source, strategy, ErrorCode.IMSA_PRE_WINDOW_INVALID
                    )
                    self.assertIsInstance(error, PreWindowError)
                    self.assertIn(
                        f"failed_check={check}".encode(), error.detail.encode()
                    )
                    if wds_kind is not None:
                        self.assertTrue(
                            error.detail.encode().endswith(
                                expected_pre_wds_failure_suffix(wds_kind, slot)
                            )
                        )
                    else:
                        self.assertNotIn(b" status=", error.detail.encode())
                    if check == "entry-imsa-drain":
                        self.assertTrue(
                            error.detail.endswith(
                                "entry_imsa_drain_failure_class="
                                "receive-stopped "
                                "entry_imsa_indications_consumed=0"
                            )
                        )
                    else:
                        suffixed = marker + (
                            b" entry_imsa_drain_failure_class="
                            b"receive-stopped "
                            b"entry_imsa_indications_consumed=0"
                        )
                        suffixed_source = (
                            b"\n".join((*lines[:-1], suffixed)) + b"\n"
                        )
                        suffixed_error = self.assert_v17_error(
                            suffixed_source,
                            strategy,
                            ErrorCode.IMSA_PRE_WINDOW_SHAPE,
                        )
                        self.assertNotIsInstance(
                            suffixed_error, PreWindowError
                        )
                    self.assertNotIn(
                        b"final_age_3s_bucket", error.detail.encode()
                    )
                    self.assertNotIn(b"2025550123", error.detail.encode())

    def test_v18_entry_imsa_drain_projection_is_exhaustive_for_both_strategies(
        self,
    ) -> None:
        self.assertEqual(
            ENTRY_IMSA_DRAIN_FAILURE_CLASSES,
            (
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
            ),
        )
        progress = (0, 0, 0, 0, 0, 0, 0, 3)
        for strategy in PRE_WINDOW_STRATEGIES:
            prefix = b"\n".join(
                self.pre_prefix(strategy, "before-entry")
            ) + b"\n"
            for failure_class in ENTRY_IMSA_DRAIN_FAILURE_CLASSES:
                for indications_consumed in range(65):
                    marker = v17_pre_invalid(
                        strategy,
                        -1,
                        "entry",
                        "imsa-drain",
                        "entry-imsa-drain",
                        progress,
                        entry_imsa_drain_projection=(
                            failure_class,
                            indications_consumed,
                        ),
                    )
                    source = prefix + marker + b"\n"
                    reachable = (
                        failure_class == "indication-cap"
                    ) == (indications_consumed == 64)
                    with self.subTest(
                        strategy=strategy,
                        failure_class=failure_class,
                        indications_consumed=indications_consumed,
                    ):
                        if not reachable:
                            error = self.assert_v17_error(
                                source,
                                strategy,
                                ErrorCode.IMSA_PRE_WINDOW_SHAPE,
                            )
                            self.assertNotIsInstance(error, PreWindowError)
                            continue
                        error = self.assert_v17_error(
                            source,
                            strategy,
                            ErrorCode.IMSA_PRE_WINDOW_INVALID,
                        )
                        self.assertIsInstance(error, PreWindowError)
                        self.assertTrue(
                            error.detail.endswith(
                                "entry_imsa_drain_failure_class="
                                f"{failure_class} "
                                "entry_imsa_indications_consumed="
                                f"{indications_consumed}"
                            )
                        )
                        self.assertEqual(
                            error.detail.count(
                                "entry_imsa_drain_failure_class="
                            ),
                            1,
                        )
                        self.assertEqual(
                            error.detail.count(
                                "entry_imsa_indications_consumed="
                            ),
                            1,
                        )

    def test_v18_entry_imsa_drain_suffix_grammar_fails_closed_for_both_arms(
        self,
    ) -> None:
        progress = (0, 0, 0, 0, 0, 0, 0, 3)
        for strategy in PRE_WINDOW_STRATEGIES:
            prefix = b"\n".join(
                self.pre_prefix(strategy, "before-entry")
            ) + b"\n"
            bare = v17_pre_invalid(
                strategy,
                -1,
                "entry",
                "imsa-drain",
                "entry-imsa-drain",
                progress,
            )
            canonical = v17_pre_invalid(
                strategy,
                -1,
                "entry",
                "imsa-drain",
                "entry-imsa-drain",
                progress,
                entry_imsa_drain_projection=("receive-stopped", 0),
            )
            suffix = canonical[len(bare) :]
            mutations = {
                "old-bare-v17": bare,
                "class-only": bare
                + b" entry_imsa_drain_failure_class=receive-stopped",
                "count-only": bare
                + b" entry_imsa_indications_consumed=0",
                "reordered": bare
                + b" entry_imsa_indications_consumed=0 "
                b"entry_imsa_drain_failure_class=receive-stopped",
                "interposed-extra": bare
                + b" entry_imsa_drain_failure_class=receive-stopped "
                b"private=2025550123 entry_imsa_indications_consumed=0",
                "trailing-extra": canonical + b" private=2025550123",
                "duplicate": canonical + suffix,
                "unknown-class": canonical.replace(
                    b"receive-stopped", b"private-class", 1
                ),
                "prevalidated-invalid-argument": canonical.replace(
                    b"receive-stopped", b"invalid-argument", 1
                ),
                "uppercase-class": canonical.replace(
                    b"receive-stopped", b"Receive-stopped", 1
                ),
                "underscore-class": canonical.replace(
                    b"receive-stopped", b"receive_stopped", 1
                ),
                "empty-count": canonical.replace(
                    b"entry_imsa_indications_consumed=0",
                    b"entry_imsa_indications_consumed=",
                    1,
                ),
                "negative-count": canonical.replace(
                    b"entry_imsa_indications_consumed=0",
                    b"entry_imsa_indications_consumed=-1",
                    1,
                ),
                "leading-zero-count": canonical.replace(
                    b"entry_imsa_indications_consumed=0",
                    b"entry_imsa_indications_consumed=00",
                    1,
                ),
                "leading-zero-positive-count": canonical.replace(
                    b"entry_imsa_indications_consumed=0",
                    b"entry_imsa_indications_consumed=01",
                    1,
                ),
                "leading-zero-cap-count": canonical.replace(
                    b"entry_imsa_indications_consumed=0",
                    b"entry_imsa_indications_consumed=064",
                    1,
                ),
                "over-count": canonical.replace(
                    b"entry_imsa_indications_consumed=0",
                    b"entry_imsa_indications_consumed=65",
                    1,
                ),
                "cr-before-class": bare
                + b"\r entry_imsa_drain_failure_class=receive-stopped "
                b"entry_imsa_indications_consumed=0",
                "cr-in-class": canonical.replace(
                    b"receive-stopped", b"receive-\rstopped", 1
                ),
                "cr-before-count": canonical.replace(
                    b" entry_imsa_indications_consumed=0",
                    b"\r entry_imsa_indications_consumed=0",
                    1,
                ),
                "cr-in-count": canonical.replace(
                    b"entry_imsa_indications_consumed=0",
                    b"entry_imsa_indications_consumed=\r0",
                    1,
                ),
            }
            for name, marker in mutations.items():
                with self.subTest(strategy=strategy, mutation=name):
                    error = self.assert_v17_error(
                        prefix + marker + b"\n",
                        strategy,
                        ErrorCode.IMSA_PRE_WINDOW_SHAPE,
                    )
                    self.assertNotIsInstance(error, PreWindowError)
                    self.assertNotIn(
                        b"2025550123", str(error).encode("ascii")
                    )

            with self.subTest(strategy=strategy, mutation="doubled-cr"):
                error = self.assert_v17_error(
                    prefix + canonical + b"\r\r\n",
                    strategy,
                    ErrorCode.IMSA_PRE_WINDOW_SHAPE,
                )
                self.assertNotIsInstance(error, PreWindowError)

            with self.subTest(strategy=strategy, ending="exact-crlf"):
                error = self.assert_v17_error(
                    prefix + canonical + b"\r\n",
                    strategy,
                    ErrorCode.IMSA_PRE_WINDOW_INVALID,
                )
                self.assertIsInstance(error, PreWindowError)
                self.assertTrue(
                    error.detail.endswith(
                        "entry_imsa_drain_failure_class=receive-stopped "
                        "entry_imsa_indications_consumed=0"
                    )
                )

    def test_v17_origin_clock_failure_is_before_pre_entry(self) -> None:
        for strategy in PRE_WINDOW_STRATEGIES:
            marker = v17_pre_invalid(
                strategy,
                -1,
                "entry",
                "clock",
                "origin-clock",
                self.base_progress(strategy, 0),
            )
            producer_shaped = (
                b"\n".join((*self.pre_prefix(strategy, "before-entry"), marker))
                + b"\n"
            )
            with self.subTest(strategy=strategy, position="before-entry"):
                error = self.assert_v17_error(
                    producer_shaped,
                    strategy,
                    ErrorCode.IMSA_PRE_WINDOW_INVALID,
                )
                self.assertIsInstance(error, PreWindowError)
                self.assertIn(b"failed_check=origin-clock", error.detail.encode())
            after_entry = (
                b"\n".join((*self.pre_prefix(strategy, "active", 0), marker))
                + b"\n"
            )
            with self.subTest(strategy=strategy, position="after-entry"):
                error = self.assert_v17_error(
                    after_entry,
                    strategy,
                    ErrorCode.IMSA_PRE_WINDOW_ORDER,
                )
                self.assertNotIsInstance(error, PreWindowError)

    def test_v17_pre_continuity_bearer_age_schedule_bounds_are_exact(self) -> None:
        for strategy in PRE_WINDOW_STRATEGIES:
            entry_progress = (0, 1, 0, 0, 0, 0, 0, 3)
            cutoff_progress = self.base_progress(strategy, 60)
            cases = (
                (
                    "before-entry",
                    0,
                    -1,
                    "entry",
                    "entry-wds-continuity",
                    entry_progress,
                    ("0", "24plus"),
                    None,
                ),
                (
                    "active",
                    60,
                    60,
                    "window-end",
                    "cutoff-wds-continuity",
                    cutoff_progress,
                    ("12", "24plus"),
                    "11",
                ),
            )
            for (
                state,
                completed,
                slot,
                boundary,
                failed_check,
                progress,
                valid_ages,
                too_young,
            ) in cases:
                invalid = v17_pre_invalid(
                    strategy,
                    slot,
                    boundary,
                    "wds-continuity",
                    failed_check,
                    progress,
                    status=2,
                )
                prefix = self.pre_prefix(strategy, state, completed)
                for age in valid_ages:
                    continuity = pre_wds_failure_marker(
                        slot,
                        boundary,
                        "semantic",
                        bearer_age_5s_bucket=age,
                    )
                    with self.subTest(
                        strategy=strategy,
                        boundary=boundary,
                        bearer_age=age,
                    ):
                        error = self.assert_v17_error(
                            b"\n".join((*prefix, continuity, invalid)) + b"\n",
                            strategy,
                            ErrorCode.IMSA_PRE_WINDOW_INVALID,
                        )
                        self.assertIsInstance(error, PreWindowError)
                        self.assertIn(
                            f"bearer_age_5s_bucket={age}", error.detail
                        )
                if too_young is not None:
                    continuity = pre_wds_failure_marker(
                        slot,
                        boundary,
                        "semantic",
                        bearer_age_5s_bucket=too_young,
                    )
                    with self.subTest(
                        strategy=strategy,
                        boundary=boundary,
                        bearer_age=too_young,
                    ):
                        error = self.assert_v17_error(
                            b"\n".join((*prefix, continuity, invalid)) + b"\n",
                            strategy,
                            ErrorCode.IMS_WDS_CONTINUITY_INVALID_SHAPE,
                        )
                        self.assertNotIsInstance(error, PreWindowError)

    def test_v17_pre_connected_recovery_state_is_unreachable(self) -> None:
        for strategy in PRE_WINDOW_STRATEGIES:
            entry_progress = (0, 1, 0, 0, 0, 0, 0, 3)
            cutoff_progress = self.base_progress(strategy, 60)
            positions = (
                (
                    "before-entry",
                    0,
                    -1,
                    "entry",
                    entry_progress,
                    "entry-wds",
                ),
                (
                    "active",
                    60,
                    60,
                    "window-end",
                    cutoff_progress,
                    "cutoff-wds",
                ),
            )
            for (
                state,
                completed,
                slot,
                boundary,
                progress,
                check_prefix,
            ) in positions:
                prefix = self.pre_prefix(strategy, state, completed)
                for kind, reason, check_suffix, status in (
                    ("drain", "wds-drain", "drain", 1),
                    ("semantic", "wds-continuity", "continuity", 2),
                ):
                    invalid = v17_pre_invalid(
                        strategy,
                        slot,
                        boundary,
                        reason,
                        f"{check_prefix}-{check_suffix}",
                        progress,
                        status=status,
                    )
                    reachable = pre_connected_wds_failure_marker(
                        slot, boundary, kind, 0
                    )
                    with self.subTest(
                        strategy=strategy,
                        boundary=boundary,
                        kind=kind,
                        recovered=0,
                    ):
                        error = self.assert_v17_error(
                            b"\n".join((*prefix, reachable, invalid)) + b"\n",
                            strategy,
                            ErrorCode.IMSA_PRE_WINDOW_INVALID,
                        )
                        self.assertIsInstance(error, PreWindowError)

                    impossible = pre_connected_wds_failure_marker(
                        slot, boundary, kind, 1
                    )
                    with self.subTest(
                        strategy=strategy,
                        boundary=boundary,
                        kind=kind,
                        recovered=1,
                    ):
                        error = self.assert_v17_error(
                            b"\n".join((*prefix, impossible, invalid)) + b"\n",
                            strategy,
                            ErrorCode.IMS_WDS_CONTINUITY_INVALID_SHAPE,
                        )
                        self.assertNotIsInstance(error, PreWindowError)

    def test_v17_pre_invalid_adjacency_progress_and_privacy_mutations_fail_closed(self) -> None:
        strategy = QUERY_PRE_STRATEGY
        progress = self.base_progress(strategy, 60)
        marker = v17_pre_invalid(
            strategy, 60, "window-end", "wds-continuity",
            "cutoff-wds-continuity", progress, status=2,
        )
        prefix = self.pre_prefix(strategy, "active", 60)
        continuity = pre_wds_failure_marker(60, "window-end", "semantic")
        valid = b"\n".join((*prefix, continuity, marker)) + b"\n"
        self.assert_v17_error(valid, strategy, ErrorCode.IMSA_PRE_WINDOW_INVALID)
        mutations = (
            b"\n".join((*prefix, marker)) + b"\n",
            b"\n".join((*prefix, continuity, b"untrusted interposed", marker)) + b"\n",
            b"\n".join((*prefix, continuity.replace(b"attempt=60", b"attempt=-1"), marker)) + b"\n",
            b"\n".join((*prefix, continuity.replace(b"bearer_age_5s_bucket=12", b"bearer_age_5s_bucket=absent"), marker)) + b"\n",
            b"\n".join((*prefix, pre_wds_failure_marker(60, "window-end", "drain"), marker)) + b"\n",
            valid.replace(b"slots_completed=60", b"slots_completed=59", 1),
            valid.replace(b"pre_window_status=2", b"pre_window_status=1", 1),
            valid.replace(b"failed_check=cutoff-wds-continuity", b"failed_check=cutoff-wds-drain", 1),
            b"\n".join(
                (
                    SOLE_POST_DFS_LINK.rstrip(b"\n"),
                    v17_pre_invalid(
                        strategy, -1, "entry", "imsa-drain",
                        "entry-imsa-drain", (0, 0, 0, 0, 0, 0, 0, 3),
                        entry_imsa_drain_projection=("receive-stopped", 0),
                    ),
                )
            ) + b"\n",
        )
        for index, source in enumerate(mutations):
            with self.subTest(index=index):
                error = self.assert_v17_error(
                    source, strategy, ErrorCode.IMSA_PRE_WINDOW_ORDER
                    if index not in {2, 3}
                    else ErrorCode.IMS_WDS_CONTINUITY_INVALID_SHAPE,
                )
                self.assertNotIsInstance(error, PreWindowError)

    def test_v17_pre_invalid_transaction_reachability_is_exact(self) -> None:
        for strategy in PRE_WINDOW_STRATEGIES:
            for transaction in range(4):
                marker = v17_pre_invalid(
                    strategy,
                    -1,
                    "entry",
                    "internal-contract",
                    "internal-contract",
                    (0, 0, 0, 0, 0, 0, 0, transaction),
                )
                with self.subTest(
                    strategy=strategy,
                    check="internal-contract",
                    transaction=transaction,
                ):
                    error = self.assert_v17_error(
                        b"\n".join((*self.pre_prefix(strategy, "before-entry"), marker))
                        + b"\n",
                        strategy,
                        ErrorCode.IMSA_PRE_WINDOW_INVALID,
                    )
                    self.assertIsInstance(error, PreWindowError)
                    self.assertIn(
                        f"imsa_next_transaction={transaction}".encode("ascii"),
                        error.detail.encode("ascii"),
                    )

            entry_drain = v17_pre_invalid(
                strategy,
                -1,
                "entry",
                "imsa-drain",
                "entry-imsa-drain",
                (0, 0, 0, 0, 0, 0, 0, 3),
            )
            slot_start = v17_pre_invalid(
                strategy,
                0,
                "slot-start",
                "clock",
                "slot-start-clock",
                self.base_progress(strategy, 0),
            )
            full_transaction = v17_pre_invalid(
                strategy,
                60,
                "window-end",
                "transaction",
                "transaction",
                self.base_progress(strategy, 60),
            )
            invalid = (
                b"\n".join(
                    (
                        *self.pre_prefix(strategy, "before-entry"),
                        entry_drain.replace(
                            b"imsa_next_transaction=3",
                            b"imsa_next_transaction=2",
                        ),
                    )
                )
                + b"\n",
                b"\n".join(
                    (
                        *self.pre_prefix(strategy, "active", 0),
                        slot_start.replace(
                            b"imsa_next_transaction=3",
                            b"imsa_next_transaction=2",
                        ),
                    )
                )
                + b"\n",
                b"\n".join(
                    (
                        *self.pre_prefix(strategy, "before-entry"),
                        v17_pre_invalid(
                            strategy,
                            -1,
                            "entry",
                            "internal-contract",
                            "internal-contract",
                            (0, 0, 0, 0, 0, 0, 0, 4),
                        ),
                    )
                )
                + b"\n",
                b"\n".join(
                    (
                        *self.pre_prefix(strategy, "active", 60),
                        full_transaction.replace(
                            b"ims_wds_drains=1", b"ims_wds_drains=2"
                        ),
                    )
                )
                + b"\n",
                b"\n".join(
                    (
                        *self.pre_prefix(strategy, "before-entry"),
                        v17_pre_invalid(
                            strategy,
                            -1,
                            "entry",
                            "internal-contract",
                            "internal-contract",
                            (0, 0, 0, 0, 0, 0, 0, 3),
                        ).replace(
                            b"imsa_next_transaction=3",
                            b"imsa_next_transaction=03",
                        ),
                    )
                )
                + b"\n",
            )
            for index, source in enumerate(invalid):
                with self.subTest(strategy=strategy, invalid=index):
                    self.assert_v17_error(
                        source,
                        strategy,
                        ErrorCode.IMSA_PRE_WINDOW_SHAPE
                        if index == 4
                        else ErrorCode.IMSA_PRE_WINDOW_ORDER,
                    )

    def test_v17_upstream_no_pre_and_downstream_pre_join_are_strict(self) -> None:
        for strategy in PRE_WINDOW_STRATEGIES:
            transaction = 63 if strategy == QUERY_PRE_STRATEGY else 3
            upstream = [
                *BEGIN_MODE.rstrip(b"\n").splitlines(),
                *nas_bootstrap_lines(),
                v17_final_invalid(
                    strategy,
                    failed_check="bootstrap-init-syshealth",
                    ims_wds_next_transaction=0,
                    imsa_next_transaction=3,
                ),
            ]
            with self.subTest(strategy=strategy, arm="upstream"):
                error = self.assert_v17_error(
                    b"\n".join(upstream) + b"\n",
                    strategy,
                    ErrorCode.IMSA_FINAL_OBSERVATION_INVALID,
                )
                self.assertIsInstance(error, FinalObservationError)
                self.assertEqual(
                    error.detail.encode(),
                    expected_v17_final_error_detail(
                        strategy,
                        "bootstrap-init-syshealth",
                        0,
                        3,
                        0,
                        actual_transaction=3,
                    ),
                )
            for actual_transaction in range(4):
                bounded_upstream = [
                    *BEGIN_MODE.rstrip(b"\n").splitlines(),
                    *nas_bootstrap_lines(),
                    v17_final_invalid(
                        strategy,
                        failed_check="bootstrap-init-syshealth",
                        ims_wds_next_transaction=0,
                        imsa_next_transaction=actual_transaction,
                    ),
                ]
                with self.subTest(
                    strategy=strategy,
                    arm="upstream-transaction",
                    transaction=actual_transaction,
                ):
                    error = self.assert_v17_error(
                        b"\n".join(bounded_upstream) + b"\n",
                        strategy,
                        ErrorCode.IMSA_FINAL_OBSERVATION_INVALID,
                    )
                    self.assertEqual(
                        error.detail.encode(),
                        expected_v17_final_error_detail(
                            strategy,
                            "bootstrap-init-syshealth",
                            0,
                            3,
                            0,
                            actual_transaction=actual_transaction,
                        ),
                    )
            for invalid_transaction in (b"4", b"03"):
                invalid_upstream = b"\n".join(upstream) + b"\n"
                invalid_upstream = invalid_upstream.replace(
                    b"imsa_next_transaction=3",
                    b"imsa_next_transaction=" + invalid_transaction,
                    1,
                )
                with self.subTest(
                    strategy=strategy,
                    arm="upstream-transaction-invalid",
                    transaction=invalid_transaction,
                ):
                    self.assert_v17_error(
                        invalid_upstream,
                        strategy,
                        ErrorCode.IMSA_FINAL_INVALID_ORDER
                        if invalid_transaction == b"4"
                        else ErrorCode.IMSA_FINAL_INVALID_SHAPE,
                    )
            upstream_with_terminal = [
                *BEGIN_MODE.rstrip(b"\n").splitlines(),
                *nas_bootstrap_lines(),
                legacy_nas_terminal(attempts=7),
                v17_final_invalid(
                    strategy,
                    failed_check="bootstrap-init-syshealth",
                    ims_wds_next_transaction=0,
                    imsa_next_transaction=3,
                ),
            ]
            with self.subTest(strategy=strategy, arm="upstream-terminal"):
                error = self.assert_v17_error(
                    b"\n".join(upstream_with_terminal) + b"\n",
                    strategy,
                    ErrorCode.IMSA_FINAL_OBSERVATION_INVALID,
                )
                self.assertIsInstance(error, FinalObservationError)
                self.assertEqual(
                    error.detail.encode(),
                    expected_v17_final_error_detail(
                        strategy,
                        "bootstrap-init-syshealth",
                        0,
                        3,
                        7,
                        actual_transaction=3,
                    ),
                )
            dms_with_terminal = [
                *BEGIN_MODE.rstrip(b"\n").splitlines(),
                *nas_bootstrap_lines(),
                legacy_nas_terminal(attempts=7),
                v17_final_invalid(
                    strategy,
                    failed_check="uim-data-plane-dms",
                    ims_wds_next_transaction=0,
                    imsa_next_transaction=3,
                ),
            ]
            with self.subTest(strategy=strategy, arm="dms-forbids-terminal"):
                self.assert_v17_error(
                    b"\n".join(dms_with_terminal) + b"\n",
                    strategy,
                    ErrorCode.LEGACY_NAS_TERMINAL_CONTRACT,
                )
            qos_first_failure_is_impossible = [
                *BEGIN_MODE.rstrip(b"\n").splitlines(),
                *nas_bootstrap_lines(),
                legacy_nas_terminal(attempts=7),
                v17_final_invalid(
                    strategy,
                    failed_check="ims-owner-dfs-qos-invariant",
                    ims_wds_next_transaction=0,
                    imsa_next_transaction=3,
                ),
            ]
            with self.subTest(strategy=strategy, arm="qos-first-failure"):
                self.assert_v17_error(
                    b"\n".join(qos_first_failure_is_impossible) + b"\n",
                    strategy,
                    ErrorCode.IMSA_FINAL_INVALID_ORDER,
                )
            later_without_pre = [
                *BEGIN_MODE.rstrip(b"\n").splitlines(),
                *nas_bootstrap_lines(),
                legacy_nas_terminal(attempts=7),
                v17_final_invalid(
                    strategy,
                    failed_check="post-general-wds",
                    ims_wds_next_transaction=8,
                    imsa_next_transaction=3,
                ),
            ]
            with self.subTest(strategy=strategy, arm="later-requires-pre"):
                self.assert_v17_error(
                    b"\n".join(later_without_pre) + b"\n",
                    strategy,
                    ErrorCode.IMSA_FINAL_INVALID_ORDER,
                )
            for failed_check, ims_wds_transaction in (
                ("bootstrap-init-syshealth", 8),
                ("pre-window-incomplete", 8),
            ):
                impossible_complete_prefix = [
                    *SOLE_THROUGH_POST_DFS.rstrip(b"\n").splitlines(),
                    *nas_bootstrap_lines(),
                    legacy_nas_terminal(attempts=7),
                    v17_final_invalid(
                        strategy,
                        failed_check=failed_check,
                        ims_wds_next_transaction=ims_wds_transaction,
                        imsa_next_transaction=3,
                    ),
                ]
                with self.subTest(
                    strategy=strategy,
                    arm="complete-common-prefix-forbids-no-pre",
                    failed_check=failed_check,
                ):
                    self.assert_v17_error(
                        b"\n".join(impossible_complete_prefix) + b"\n",
                        strategy,
                        ErrorCode.IMSA_FINAL_INVALID_ORDER,
                    )
            downstream = [
                *SOLE_THROUGH_POST_DFS.rstrip(b"\n").splitlines(),
                *v17_pre_lines(strategy),
                *nas_bootstrap_lines(),
                legacy_nas_terminal(attempts=7),
                v17_final_invalid(
                    strategy,
                    failed_check="post-general-wds",
                    ims_wds_next_transaction=8,
                ),
            ]
            with self.subTest(strategy=strategy, arm="downstream"):
                error = self.assert_v17_error(
                    b"\n".join(downstream) + b"\n",
                    strategy,
                    ErrorCode.IMSA_FINAL_OBSERVATION_INVALID,
                )
                self.assertIsInstance(error, FinalObservationError)
                self.assertEqual(
                    error.detail.encode(),
                    expected_v17_final_error_detail(
                        strategy, "post-general-wds", 8, 0, 7
                    ),
                )
            incomplete = [
                *SOLE_THROUGH_POST_DFS.rstrip(b"\n").splitlines(),
                v17_pre_lines(strategy)[0],
                *nas_bootstrap_lines(),
                v17_final_invalid(
                    strategy,
                    failed_check="post-general-wds",
                    ims_wds_next_transaction=8,
                ),
            ]
            with self.subTest(strategy=strategy, arm="missing-pre-terminal"):
                self.assert_v17_error(
                    b"\n".join(incomplete) + b"\n",
                    strategy,
                    ErrorCode.IMSA_PRE_WINDOW_ORDER,
                )
            self.assertEqual(transaction, PRE_WINDOW_STRATEGIES[strategy]["final_transaction"])

    def test_v17_status3_imsa_transaction_partition_is_exhaustive(self) -> None:
        expected_order = tuple(
            check
            for check in EXPECTED_FAILED_CHECKS[2:40]
            if check != "ims-owner-dfs-qos-invariant"
        )
        self.assertEqual(len(expected_order), 37)
        self.assertEqual(
            PRE_NOT_ATTEMPTED_FAILED_CHECKS, frozenset(expected_order)
        )
        imsa_index = expected_order.index("bootstrap-init-imsa")
        expected_requires_three = frozenset(expected_order[imsa_index + 1 :])
        self.assertEqual(
            PRE_NOT_ATTEMPTED_IMSA_TRANSACTION_THREE_CHECKS,
            expected_requires_three,
        )

        for strategy in PRE_WINDOW_STRATEGIES:
            for failed_check in expected_order:
                for transaction in range(4):
                    marker = v17_final_invalid(
                        strategy,
                        failed_check=failed_check,
                        ims_wds_next_transaction=0,
                        imsa_next_transaction=transaction,
                    )
                    allowed = (
                        failed_check not in expected_requires_three
                        or transaction == 3
                    )
                    with self.subTest(
                        strategy=strategy,
                        failed_check=failed_check,
                        transaction=transaction,
                    ):
                        if allowed:
                            translated, mapped = _translate_v17_final_record(
                                marker, strategy, False
                            )
                            self.assertTrue(
                                translated.startswith(
                                    b"ims_final_observation phase=invalid "
                                    b"strategy=quiet-wds-rx-16x3s "
                                )
                            )
                            self.assertIsNone(mapped)
                        else:
                            with self.assertRaises(ReduceError) as raised:
                                _translate_v17_final_record(
                                    marker, strategy, False
                                )
                            self.assertEqual(
                                raised.exception.code,
                                ErrorCode.IMSA_FINAL_INVALID_ORDER,
                            )

    def test_v17_final_failed_check_vocabulary_and_transaction_join_are_exact(self) -> None:
        retired = (
            "pre-window-registration-observed",
            "pre-window-query-failure",
            "pre-window-registration-missing",
            "pre-window-registration-nonzero",
            "pre-window-wds-continuity",
            "entry-imsa-transaction-not-63",
        )
        self.assertIn("pre-window-incomplete", FINAL_OBSERVATION_FAILED_CHECKS)
        self.assertIn(
            "entry-imsa-transaction-mismatch",
            FINAL_OBSERVATION_FAILED_CHECKS,
        )
        for token in retired:
            self.assertNotIn(token, FINAL_OBSERVATION_FAILED_CHECKS)

        expected_pre_impossible = frozenset(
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
        self.assertEqual(
            PRE_COMPLETION_IMPOSSIBLE_FAILED_CHECKS,
            expected_pre_impossible,
        )

        for strategy in PRE_WINDOW_STRATEGIES:
            expected = PRE_WINDOW_STRATEGIES[strategy]["final_transaction"]
            mismatch = 62 if expected == 63 else 4
            lines = v17_lines(strategy)
            entry_index = next(
                index
                for index, line in enumerate(lines)
                if line.startswith(b"ims_final_observation phase=entry ")
            )
            complete_prefix = lines[:entry_index]

            for failed_check in (
                "bootstrap-init-syshealth",
                "post-general-wds",
            ):
                marker = v17_final_invalid(
                    strategy,
                    failed_check=failed_check,
                    ims_wds_next_transaction=8,
                    imsa_next_transaction=expected,
                )
                with self.subTest(
                    strategy=strategy,
                    failed_check=failed_check,
                    transaction=expected,
                ):
                    error = self.assert_v17_error(
                        b"\n".join((*complete_prefix, marker)) + b"\n",
                        strategy,
                        ErrorCode.IMSA_FINAL_OBSERVATION_INVALID,
                    )
                    self.assertIsInstance(error, FinalObservationError)
                    self.assertIn(
                        f"failed_check={failed_check}".encode("ascii"),
                        error.detail.encode("ascii"),
                    )
                    self.assertNotIn(
                        b"entry-imsa-transaction-not-63",
                        error.detail.encode("ascii"),
                    )

            for failed_check in sorted(expected_pre_impossible):
                marker = v17_final_invalid(
                    strategy,
                    failed_check=failed_check,
                    ims_wds_next_transaction=8,
                    imsa_next_transaction=expected,
                )
                with self.subTest(
                    strategy=strategy,
                    failed_check=failed_check,
                    invariant="completed-pre-requires-prerequisite",
                ):
                    self.assert_v17_error(
                        b"\n".join((*complete_prefix, marker)) + b"\n",
                        strategy,
                        ErrorCode.IMSA_FINAL_INVALID_ORDER,
                    )

            exact_transaction = v17_final_invalid(
                strategy,
                failed_check="entry-imsa-transaction-mismatch",
                ims_wds_next_transaction=8,
                imsa_next_transaction=expected,
            )
            later_with_mismatch = v17_final_invalid(
                strategy,
                failed_check="entry-ims-wds-transaction-not-8",
                ims_wds_next_transaction=7,
                imsa_next_transaction=mismatch,
            )
            earlier_with_mismatch = v17_final_invalid(
                strategy,
                failed_check="post-general-wds",
                ims_wds_next_transaction=8,
                imsa_next_transaction=mismatch,
            )
            no_pre_incomplete = [
                *BEGIN_MODE.rstrip(b"\n").splitlines(),
                *nas_bootstrap_lines(),
                legacy_nas_terminal(attempts=7),
                v17_final_invalid(
                    strategy,
                    failed_check="pre-window-incomplete",
                    ims_wds_next_transaction=8,
                    imsa_next_transaction=3,
                ),
            ]
            for name, source in (
                (
                    "exact-is-not-mismatch",
                    b"\n".join((*complete_prefix, exact_transaction)) + b"\n",
                ),
                (
                    "later-check-requires-exact",
                    b"\n".join((*complete_prefix, later_with_mismatch)) + b"\n",
                ),
                (
                    "earlier-check-still-requires-exact",
                    b"\n".join((*complete_prefix, earlier_with_mismatch))
                    + b"\n",
                ),
                ("incomplete-without-pre", b"\n".join(no_pre_incomplete) + b"\n"),
            ):
                with self.subTest(strategy=strategy, invalid=name):
                    self.assert_v17_error(
                        source, strategy, ErrorCode.IMSA_FINAL_INVALID_ORDER
                    )

            canonical = v17_final_invalid(
                strategy,
                failed_check="post-general-wds",
                ims_wds_next_transaction=8,
            )
            for token in retired:
                old = canonical.replace(
                    b"failed_check=post-general-wds",
                    f"failed_check={token}".encode("ascii"),
                    1,
                )
                with self.subTest(strategy=strategy, retired=token):
                    self.assert_v17_error(
                        b"\n".join((*complete_prefix, old)) + b"\n",
                        strategy,
                        ErrorCode.IMSA_FINAL_INVALID_SHAPE,
                    )

    def test_v17_final_continuity_reuses_quiet_window_and_appends_pre_join(self) -> None:
        continuity = (
            b"ims_wds result=connection-continuity-invalid "
            b"phase=final-observation attempt=-1 boundary=entry "
            b"status=disconnected reconfiguration=0 wrong_family=0 "
            b"recovered=0 current_connected=0 malformed=0 drain=0 "
            b"cause_shape=none basic_end=absent verbose_type=absent "
            b"verbose_end=absent bearer_age_5s_bucket=13 "
            b"final_age_3s_bucket=absent"
        )
        for strategy in PRE_WINDOW_STRATEGIES:
            lines = v17_lines(strategy)
            entry_index = next(
                index
                for index, line in enumerate(lines)
                if line.startswith(b"ims_final_observation phase=entry ")
            )
            invalid = v17_final_invalid(
                strategy,
                failed_check="none",
                ims_wds_next_transaction=8,
                reason="wds-continuity",
                status=2,
            )
            source = b"\n".join((*lines[:entry_index], continuity, invalid)) + b"\n"
            with self.subTest(strategy=strategy, arm="valid"):
                error = self.assert_v17_error(
                    source, strategy, ErrorCode.IMS_WDS_CONTINUITY_INVALID
                )
                self.assertIsInstance(error, ContinuityError)
                self.assertTrue(
                    error.detail.encode().endswith(
                        expected_v17_pre_suffix(strategy, 0, 7)
                    )
                )
                self.assertIn(
                    b"strategy=quiet-wds-rx-16x3s", error.detail.encode()
                )
                self.assertIn(
                    b"imsa_registration_requests=0 imsa_voice_requests=0",
                    error.detail.encode(),
                )
                self.assertNotIn(b"imsa_pre_samples=", error.detail.encode())
                self.assertNotIn(
                    b"imsa_pre_registration_max=", error.detail.encode()
                )
            with self.subTest(strategy=strategy, arm="adjacency"):
                self.assert_v17_error(
                    b"\n".join(
                        (*lines[:entry_index], continuity, b"interposed", invalid)
                    ) + b"\n",
                    strategy,
                    ErrorCode.IMSA_FINAL_INVALID_ORDER,
                )
            wrong_pre = invalid.replace(
                f"pre_strategy={strategy}".encode(),
                f"pre_strategy={QUIET_PRE_STRATEGY if strategy == QUERY_PRE_STRATEGY else QUERY_PRE_STRATEGY}".encode(),
                1,
            )
            with self.subTest(strategy=strategy, arm="cross-strategy"):
                self.assert_v17_error(
                    b"\n".join((*lines[:entry_index], continuity, wrong_pre)) + b"\n",
                    strategy,
                    ErrorCode.FINAL_OBSERVATION_STRATEGY_CONTRACT,
                )

    def test_v17_final_continuity_bearer_age_schedule_bounds_are_exact(self) -> None:
        positions = [(-1, "entry", 13)]
        positions.extend(
            (slot, "slot-start", (68 + 3 * slot) // 5)
            for slot in range(1, 16)
        )
        positions.extend(
            (slot, "slot-post-subslots", (70 + 3 * slot) // 5)
            for slot in range(16)
        )
        positions.append((16, "window-end", 23))
        self.assertEqual(len(positions), 33)

        for strategy in PRE_WINDOW_STRATEGIES:
            for slot, boundary, minimum in positions:
                for age in (str(minimum), "24plus"):
                    with self.subTest(
                        strategy=strategy,
                        slot=slot,
                        boundary=boundary,
                        bearer_age=age,
                        state="nonconnected-valid",
                    ):
                        error = self.assert_v17_error(
                            self.final_continuity_source(
                                strategy, slot, boundary, age
                            ),
                            strategy,
                            ErrorCode.IMS_WDS_CONTINUITY_INVALID,
                        )
                        self.assertIsInstance(error, ContinuityError)
                        self.assertIn(
                            f"bearer_age_5s_bucket={age}", error.detail
                        )

                too_young = str(minimum - 1)
                with self.subTest(
                    strategy=strategy,
                    slot=slot,
                    boundary=boundary,
                    bearer_age=too_young,
                    state="nonconnected-too-young",
                ):
                    error = self.assert_v17_error(
                        self.final_continuity_source(
                            strategy, slot, boundary, too_young
                        ),
                        strategy,
                        ErrorCode.IMS_WDS_CONTINUITY_INVALID_SHAPE,
                    )
                    self.assertNotIsInstance(error, ContinuityError)

                with self.subTest(
                    strategy=strategy,
                    slot=slot,
                    boundary=boundary,
                    bearer_age="absent",
                    state="connected-valid",
                ):
                    error = self.assert_v17_error(
                        self.final_continuity_source(
                            strategy,
                            slot,
                            boundary,
                            "absent",
                            connected=True,
                        ),
                        strategy,
                        ErrorCode.IMS_WDS_CONTINUITY_INVALID,
                    )
                    self.assertIsInstance(error, ContinuityError)

                with self.subTest(
                    strategy=strategy,
                    slot=slot,
                    boundary=boundary,
                    bearer_age="24plus",
                    state="connected-invalid",
                ):
                    error = self.assert_v17_error(
                        self.final_continuity_source(
                            strategy,
                            slot,
                            boundary,
                            "24plus",
                            connected=True,
                        ),
                        strategy,
                        ErrorCode.IMS_WDS_CONTINUITY_INVALID_SHAPE,
                    )
                    self.assertNotIsInstance(error, ContinuityError)

    def test_v17_legacy_attempts_final_join_and_old_shapes_fail_closed(self) -> None:
        for strategy in PRE_WINDOW_STRATEGIES:
            for attempts in (1, 7):
                source = v17_stream(strategy).replace(b"attempts=7 ", f"attempts={attempts} ".encode(), 1)
                with self.subTest(strategy=strategy, attempts=attempts):
                    self.assertEqual(reduced_v17(source, strategy)["legacy_nas_attempts"], attempts)
            for replacement in (b"attempts=0 ", b"attempts=8 ", b"attempts=07 "):
                with self.subTest(strategy=strategy, replacement=replacement):
                    self.assert_v17_error(
                        v17_stream(strategy).replace(b"attempts=7 ", replacement, 1),
                        strategy,
                        ErrorCode.LEGACY_NAS_TERMINAL_SHAPE,
                    )
            lines = v17_lines(strategy)
            legacy_index = next(i for i, line in enumerate(lines) if line.startswith(b"legacy_nas_terminal "))
            final_index = next(i for i, line in enumerate(lines) if line.startswith(b"ims_final_observation phase=entry "))
            mutated = [*lines]
            mutated.insert(legacy_index + 1, v17_pre_lines(strategy)[-1])
            self.assert_v17_error(
                b"\n".join(mutated) + b"\n",
                strategy,
                ErrorCode.IMSA_PRE_WINDOW_ORDER,
            )
            missing = [line for i, line in enumerate(lines) if i != legacy_index]
            self.assert_v17_error(
                b"\n".join(missing) + b"\n",
                strategy,
                ErrorCode.LEGACY_NAS_TERMINAL_CONTRACT,
            )
            reordered = [*lines]
            marker = reordered.pop(legacy_index)
            reordered.insert(final_index + 1, marker)
            self.assert_v17_error(
                b"\n".join(reordered) + b"\n",
                strategy,
                ErrorCode.LEGACY_NAS_TERMINAL_ORDER,
            )

    def test_v17_public_and_cli_contract_reject_v16_and_wrong_argv(self) -> None:
        with self.assertRaisesRegex(ReduceError, "experiment_contract"):
            reduce_stream(BytesIO(v17_stream(QUERY_PRE_STRATEGY)))
        with self.assertRaisesRegex(ReduceError, "experiment_contract"):
            reduce_stream(
                BytesIO(fixed_window_stream(QUIET_STRATEGY)),
                FINAL_EXPERIMENT,
                QUIET_STRATEGY,
                HOST_REDUCTION_CONTRACT,
            )
        failures = (
            (),
            (FINAL_OBSERVATION_EXPERIMENT,),
            (FINAL_OBSERVATION_EXPERIMENT, QUERY_PRE_STRATEGY),
            (FINAL_EXPERIMENT, QUERY_PRE_STRATEGY, HOST_REDUCTION_CONTRACT),
            (FINAL_OBSERVATION_EXPERIMENT, QUIET_STRATEGY, HOST_REDUCTION_CONTRACT),
            (FINAL_OBSERVATION_EXPERIMENT, "private-strategy", HOST_REDUCTION_CONTRACT),
            (FINAL_OBSERVATION_EXPERIMENT, QUERY_PRE_STRATEGY, "old-contract"),
            (FINAL_OBSERVATION_EXPERIMENT, QUERY_PRE_STRATEGY, HOST_REDUCTION_CONTRACT, "extra"),
        )
        for arguments in failures:
            with self.subTest(arguments=arguments):
                result = subprocess.run(
                    [sys.executable, "-I", "-S", str(REDUCER), *arguments],
                    input=b"private subscriber=2025550123\n",
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    check=False,
                )
                self.assertEqual(result.returncode, 1)
                self.assertEqual(result.stdout, b"")
                self.assertNotIn(b"2025550123", result.stderr)
        for strategy in PRE_WINDOW_STRATEGIES:
            rejected_v18 = subprocess.run(
                [
                    sys.executable, "-I", "-S", str(REDUCER),
                    FINAL_OBSERVATION_EXPERIMENT, strategy,
                    HOST_REDUCTION_CONTRACT,
                ],
                input=v17_stream(strategy),
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                check=False,
            )
            self.assertEqual(rejected_v18.returncode, 1)
            self.assertEqual(rejected_v18.stdout, b"")
            self.assertEqual(
                rejected_v18.stderr,
                b"native IMS diagnostic reduction failed "
                b"code=experiment_contract\n",
            )

    def test_v17_recognized_records_require_exact_line_endings(self) -> None:
        for strategy in PRE_WINDOW_STRATEGIES:
            pre_marker = v17_pre_invalid(
                strategy,
                -1,
                "entry",
                "internal-contract",
                "internal-contract",
                (0, 0, 0, 0, 0, 0, 0, 3),
            )
            pre_prefix = (
                b"\n".join(self.pre_prefix(strategy, "before-entry")) + b"\n"
            )
            final_marker = v17_final_invalid(
                strategy,
                failed_check="bootstrap-init-syshealth",
                ims_wds_next_transaction=0,
                imsa_next_transaction=3,
            )
            final_prefix = b"\n".join(
                (*BEGIN_MODE.rstrip(b"\n").splitlines(), *nas_bootstrap_lines())
            ) + b"\n"

            for ending in (b"\n", b"\r\n"):
                with self.subTest(
                    strategy=strategy, record="pre", ending=ending
                ):
                    error = self.assert_v17_error(
                        pre_prefix + pre_marker + ending,
                        strategy,
                        ErrorCode.IMSA_PRE_WINDOW_INVALID,
                    )
                    self.assertIsInstance(error, PreWindowError)
                with self.subTest(
                    strategy=strategy, record="final", ending=ending
                ):
                    error = self.assert_v17_error(
                        final_prefix + final_marker + ending,
                        strategy,
                        ErrorCode.IMSA_FINAL_OBSERVATION_INVALID,
                    )
                    self.assertIsInstance(error, FinalObservationError)

            for ending in (b"", b"\r\r\n"):
                with self.subTest(
                    strategy=strategy, malformed="pre", ending=ending
                ):
                    self.assert_v17_error(
                        pre_prefix + pre_marker + ending,
                        strategy,
                        ErrorCode.IMSA_PRE_WINDOW_SHAPE,
                    )
                with self.subTest(
                    strategy=strategy, malformed="final", ending=ending
                ):
                    self.assert_v17_error(
                        final_prefix + final_marker + ending,
                        strategy,
                        ErrorCode.IMSA_FINAL_INVALID_SHAPE,
                    )

    def test_v17_cli_pre_failure_receipt_is_exact_and_private(self) -> None:
        strategy = QUIET_PRE_STRATEGY
        marker = v17_pre_invalid(
            strategy,
            0,
            "slot-start",
            "clock",
            "slot-start-clock",
            self.base_progress(strategy, 0),
        )
        source = (
            b"private subscriber=2025550123 qmi_error=secret\n"
            + b"\n".join((*self.pre_prefix(strategy, "active", 0), marker))
            + b"\n"
        )
        result = subprocess.run(
            [
                sys.executable, "-I", "-S", str(REDUCER),
                FINAL_OBSERVATION_EXPERIMENT, strategy,
                HOST_REDUCTION_CONTRACT,
            ],
            input=source,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, b"")
        self.assertEqual(
            result.stderr,
            b"native IMS diagnostic reduction failed "
            b"code=experiment_contract\n",
        )
        self.assertNotIn(b"2025550123", result.stderr)
        self.assertNotIn(b"secret", result.stderr)

    def test_v18_cli_entry_imsa_drain_receipt_reemits_closed_suffix_for_both_arms(
        self,
    ) -> None:
        cases = (
            (QUERY_PRE_STRATEGY, "receive-transport", 7),
            (QUIET_PRE_STRATEGY, "indication-cap", 64),
        )
        for strategy, failure_class, indications_consumed in cases:
            marker = v17_pre_invalid(
                strategy,
                -1,
                "entry",
                "imsa-drain",
                "entry-imsa-drain",
                (0, 0, 0, 0, 0, 0, 0, 3),
                entry_imsa_drain_projection=(
                    failure_class,
                    indications_consumed,
                ),
            )
            source = (
                b"private subscriber=2025550123 qmi_error=secret\n"
                + b"\n".join(
                    (*self.pre_prefix(strategy, "before-entry"), marker)
                )
                + b"\n"
            )
            result = subprocess.run(
                [
                    sys.executable,
                    "-I",
                    "-S",
                    str(REDUCER),
                    FINAL_OBSERVATION_EXPERIMENT,
                    strategy,
                    HOST_REDUCTION_CONTRACT,
                ],
                input=source,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                check=False,
            )
            with self.subTest(strategy=strategy):
                self.assertEqual(result.returncode, 1)
                self.assertEqual(result.stdout, b"")
                self.assertEqual(
                    result.stderr,
                    b"native IMS diagnostic reduction failed "
                    b"code=experiment_contract\n",
                )
                self.assertNotIn(b"2025550123", result.stderr)
                self.assertNotIn(b"secret", result.stderr)

    def test_v17_input_bounds_fail_without_echoing_input(self) -> None:
        self.assert_v17_error(
            b"x" * (MAX_INPUT_BYTES + 1),
            QUERY_PRE_STRATEGY,
            ErrorCode.INPUT_LINE_BOUND,
        )


def v19_action_lines(
    strategy: str,
    *,
    legacy_one_from_slot: int | None = None,
    indication_counts: tuple[int, ...] = (0, 0, 0, 0, 0, 0, 0, 0, 0),
) -> list[bytes]:
    contract = NAS_STRATEGIES[strategy]
    if len(indication_counts) != 9:
        raise AssertionError("v19 indication checkpoints must be prefix, entry, 7 slots")
    prefix_indications, entry_indications, *slot_indications = indication_counts
    lines = [
        (
            "nas_auto_register phase=prefix-terminal "
            f"strategy={strategy} result=complete common_prefix_requests=5 "
            "common_prefix_responses=5 nas_legacy_registration_one=0 "
            "nas_requests_sent=5 nas_responses=5 "
            "nas_transactions_reserved=0 nas_indications_consumed="
            f"{prefix_indications} nas_next_transaction=6 "
            "ims_wds_next_transaction=8 imsa_next_transaction=3"
        ).encode("ascii"),
        (
            "nas_auto_register phase=entry "
            f"strategy={strategy} slots=7 slot_ms=9000 "
            "request_window_ms=900 rx_cutoff_ms=1000 tail_cutoff_ms=63000 "
            "horizon_ms=111000 nas_receive_cap=64 ims_wds_drains=1 "
            "imsa_drain_checkpoints=1 nas_requests_sent=5 nas_responses=5 "
            "nas_transactions_reserved=0 nas_indications_consumed="
            f"{entry_indications} nas_next_transaction=6 "
            "ims_wds_next_transaction=8 imsa_next_transaction=3"
        ).encode("ascii"),
    ]
    for slot in range(7):
        request_count = (
            contract["action_sent"]
            if slot == 0
            else contract["tail_sent_per_group"]
        )
        response_count = (
            contract["action_responses"]
            if slot == 0
            else contract["tail_responses_per_group"]
        )
        reserved_now = (
            contract["action_reserved"]
            if slot == 0
            else contract["tail_reserved_per_group"]
        )
        total_sent = 5 + contract["tail_sent_per_group"] * slot
        total_responses = 5 + contract["tail_responses_per_group"] * slot
        total_reserved = 1 + contract["tail_reserved_per_group"] * slot
        legacy_one = int(
            legacy_one_from_slot is not None and slot >= legacy_one_from_slot
        )
        lines.append(
            (
                "nas_auto_register phase=slot "
                f"strategy={strategy} slot={slot} boundary=slot-end "
                f"request_sent={request_count} "
                f"response_successes={response_count} "
                f"transaction_reserved={reserved_now} "
                f"nas_legacy_registration_one={legacy_one} "
                f"nas_requests_sent={total_sent} "
                f"nas_responses={total_responses} "
                "nas_transactions_reserved="
                f"{total_reserved} nas_slots_completed={slot + 1} "
                f"nas_drain_checkpoints={2 * (slot + 1)} "
                f"nas_indications_consumed={slot_indications[slot]} "
                f"nas_next_transaction={7 + 4 * slot} "
                "ims_wds_next_transaction=8 imsa_next_transaction=3"
            ).encode("ascii")
        )
    final_legacy_one = int(legacy_one_from_slot is not None)
    lines.append(
        (
            "nas_auto_register phase=cutoff "
            f"strategy={strategy} slot=7 boundary=window-end result=complete "
            "action_window_status=0 nas_requests_sent="
            f"{contract['total_sent']} nas_responses={contract['total_responses']} "
            f"nas_transactions_reserved={contract['total_reserved']} "
            "nas_slots_completed=7 nas_drain_checkpoints=15 "
            f"nas_indications_consumed={slot_indications[-1]} "
            "nas_next_transaction=31 owner_closed=1 "
            "ims_wds_next_transaction=8 imsa_next_transaction=3"
        ).encode("ascii")
    )
    # The final bit is returned separately by v19_stream through the requested
    # slot threshold; retaining the local name catches malformed test inputs.
    if final_legacy_one not in {0, 1}:
        raise AssertionError("v19 legacy state must be closed")
    return lines


def v19_semantic_final_lines(
    strategy: str,
    result: str,
    boundary: str,
    slot: int,
) -> list[bytes]:
    final = v17_final_lines(QUIET_PRE_STRATEGY)
    if boundary == "final-entry":
        prefix: list[bytes] = []
        attempt, old_boundary, slots, drains = -1, "entry", 0, 0
        bearer_age, final_age = "13", "absent"
    elif boundary == "slot-start":
        prefix = final[: 1 + 2 * slot]
        attempt, old_boundary, slots, drains = slot, boundary, slot, 2 * slot
        bearer_age = str((68 + 3 * slot) // 5)
        final_age = str(slot)
    elif boundary == "slot-post-subslots":
        prefix = final[: 2 + 2 * slot]
        attempt, old_boundary, slots, drains = slot, boundary, slot, 2 * slot + 1
        bearer_age = str((70 + 3 * slot) // 5)
        final_age = str(slot)
    elif boundary == "final-cutoff":
        prefix = final[:-1]
        attempt, old_boundary, slots, drains = 16, "window-end", 16, 32
        bearer_age, final_age = "23", "16plus"
    else:
        raise AssertionError("v19 semantic boundary is not closed")
    connected = result == "non-target"
    if result not in {"target-disconnected", "non-target"}:
        raise AssertionError("v19 semantic result is not closed")
    wds = v17_final_continuity_marker(
        attempt,
        old_boundary,
        "absent" if connected else final_age,
        "absent" if connected else bearer_age,
        connected=connected,
    )
    invalid = v17_final_invalid(
        QUIET_PRE_STRATEGY,
        failed_check="none",
        ims_wds_next_transaction=8,
        reason="wds-continuity",
        slot=attempt,
        boundary=old_boundary,
        status=2,
        slots_completed=slots,
        wds_drains=drains,
        final_age_3s_bucket="absent" if connected else final_age,
    )
    if connected:
        status_fields = (
            "status=connected reconfiguration=1 wrong_family=0 recovered=0 "
            "current_connected=1 malformed=0 drain=0 cause_shape=none "
            "basic_end=absent verbose_type=absent verbose_end=absent "
            "bearer_age_5s_bucket=absent final_age_3s_bucket=absent"
        )
    else:
        status_fields = (
            "status=disconnected reconfiguration=0 wrong_family=0 recovered=0 "
            "current_connected=0 malformed=0 drain=0 cause_shape=none "
            "basic_end=absent verbose_type=absent verbose_end=absent "
            f"bearer_age_5s_bucket={bearer_age} "
            f"final_age_3s_bucket={final_age}"
        )
    terminal = (
        "nas_auto_register_continuity phase=terminal "
        f"strategy={strategy} boundary={boundary} result={result} "
        f"continuity_status={2 if result == 'target-disconnected' else 3} "
        f"final_slots_completed={slots} final_wds_drains={drains} "
        f"{status_fields} nas_next_transaction=31 "
        "ims_wds_next_transaction=8 imsa_next_transaction=3"
    ).encode("ascii")
    return [*prefix, wds, invalid, terminal]


def v19_stream(
    strategy: str,
    *,
    result: str = "survived",
    boundary: str = "final-cutoff",
    slot: int = 16,
    registration_ready: int = 1,
    voice_ready: int = 1,
    legacy_one_from_slot: int | None = None,
    indication_counts: tuple[int, ...] = (0, 0, 0, 0, 0, 0, 0, 0, 0),
) -> bytes:
    legacy_one = int(legacy_one_from_slot is not None)
    lines: list[bytes] = []
    semantic_inserted = False
    for line in v17_lines(QUIET_PRE_STRATEGY, legacy_one):
        if line.startswith(b"legacy_nas_terminal "):
            lines.extend(
                v19_action_lines(
                    strategy,
                    legacy_one_from_slot=legacy_one_from_slot,
                    indication_counts=indication_counts,
                )
            )
            lines.append(
                (
                    "nas_auto_register_continuity phase=entry "
                    f"strategy={strategy} boundary=final-entry result=begin "
                    "nas_next_transaction=31 ims_wds_next_transaction=8 "
                    "imsa_next_transaction=3"
                ).encode("ascii")
            )
            continue
        if line.startswith(b"ims_final_observation "):
            if result != "survived":
                if not semantic_inserted:
                    lines.extend(
                        v19_semantic_final_lines(
                            strategy, result, boundary, slot
                        )
                    )
                    semantic_inserted = True
                continue
            lines.append(line)
            if line.startswith(b"ims_final_observation phase=terminal "):
                lines.extend(
                    (
                        (
                            "nas_auto_register_continuity phase=terminal "
                            f"strategy={strategy} boundary=final-cutoff "
                            "result=survived continuity_status=0 "
                            "final_slots_completed=16 "
                            "final_wds_drains=33 status=connected "
                            "reconfiguration=0 wrong_family=0 recovered=0 "
                            "current_connected=1 malformed=0 drain=0 "
                            "cause_shape=none basic_end=absent "
                            "verbose_type=absent verbose_end=absent "
                            "bearer_age_5s_bucket=absent "
                            "final_age_3s_bucket=absent nas_next_transaction=31 "
                            "ims_wds_next_transaction=8 imsa_next_transaction=3"
                        ).encode("ascii"),
                        (
                            "nas_auto_register_readiness phase=slot "
                            f"strategy={strategy} slot=0 boundary=slot-end "
                            "query=registration response_success=1 "
                            f"registration_ready={registration_ready} "
                            "voice_ready_wwan=0 slots_completed=1 "
                            "imsa_next_transaction=4"
                        ).encode("ascii"),
                        (
                            "nas_auto_register_readiness phase=slot "
                            f"strategy={strategy} slot=1 boundary=slot-end "
                            "query=voice response_success=1 "
                            f"registration_ready={registration_ready} "
                            f"voice_ready_wwan={voice_ready} slots_completed=2 "
                            "imsa_next_transaction=5"
                        ).encode("ascii"),
                        (
                            "nas_auto_register_readiness phase=terminal "
                            f"strategy={strategy} result=complete "
                            "readiness_status=0 slots_completed=2 "
                            "registration_requests=1 voice_requests=1 "
                            "response_successes=2 "
                            f"registration_ready={registration_ready} "
                            f"voice_ready_wwan={voice_ready} "
                            "imsa_next_transaction=5"
                        ).encode("ascii"),
                    )
                )
            continue
        if line.startswith(b"qmi_cellular_done "):
            continuity_status = {
                "survived": 0,
                "target-disconnected": 2,
                "non-target": 3,
            }[result]
            readiness_status = 0 if result == "survived" else 2
            lines.append(
                line.replace(
                    b"dms=0 ",
                    (
                        "dms=0 nas_action_status=0 "
                        f"nas_continuity_status={continuity_status} "
                        f"nas_readiness_status={readiness_status} "
                    ).encode("ascii"),
                    1,
                )
            )
            continue
        if line.startswith(b"qmi_call_done "):
            continuity_status = {
                "survived": 0,
                "target-disconnected": 2,
                "non-target": 3,
            }[result]
            readiness_status = 0 if result == "survived" else 2
            imsa_status = {
                "survived": 4,
                "target-disconnected": 5,
                "non-target": 6,
            }[result]
            line = line.replace(
                b"imsa_pre_window_status=0 ",
                (
                    "imsa_pre_window_status=0 nas_action_status=0 "
                    f"nas_continuity_status={continuity_status} "
                    f"nas_readiness_status={readiness_status} "
                ).encode("ascii"),
                1,
            ).replace(b"imsa_status=4 ", f"imsa_status={imsa_status} ".encode(), 1)
            lines.append(line)
            continue
        if line.startswith(b"EXPOSE payload event=payload_done "):
            lines.append(V19_PAYLOAD_DONE)
            continue
        lines.append(line)
    nas_lines = [
        line
        for line in lines
        if line.startswith((b"bootstrap_nas", b"bootstrap domain=nas"))
    ]
    non_nas_lines = [
        line
        for line in lines
        if not line.startswith((b"bootstrap_nas", b"bootstrap domain=nas"))
    ]
    return b"\n".join(inject_nas_trace(non_nas_lines, nas_lines)) + b"\n"


def v26_ims_link_liveness_terminal(
    strategy: str, *, action_origin_offset_ms: int = 40000
) -> bytes:
    contract = IMS_LINK_LIVENESS_STRATEGIES[strategy]
    return (
        "ims_link_liveness phase=terminal "
        f"strategy={strategy} slot=4 boundary=slot-idle result=complete "
        "liveness_status=0 nas_requests_sent=5 nas_responses=5 "
        "nas_transactions_reserved=17 nas_slots_completed=4 "
        "nas_drain_checkpoints=10 nas_next_transaction=23 "
        "ims_wds_next_transaction=8 imsa_next_transaction=3 "
        "first_connected_age_ms=110000 "
        f"action_origin_offset_ms={action_origin_offset_ms} "
        "action_deadline_ms=100 deadline_met=1 interface_ready=1 "
        "source_ready=1 socket_ready=1 packet_ready=1 "
        f"entry_wds_drains=1 packet_reserved={contract['reserve']} "
        f"packet_sent={contract['send']} "
        f"send_successes={contract['send_successes']}"
    ).encode("ascii")


def v26_stream(
    ims_link_liveness_strategy: str,
    *,
    result: str = "survived",
    boundary: str = "final-cutoff",
    slot: int = 16,
    action_origin_offset_ms: int = 40000,
) -> bytes:
    source = v19_stream(
        RESERVE_NAS_TAIL_STRATEGY,
        result=result,
        boundary=boundary,
        slot=slot,
    )
    slot4 = next(
        line
        for line in source.splitlines()
        if line.startswith(
            b"nas_auto_register phase=slot "
            b"strategy=reserve-nas-tail-24 slot=4 "
        )
    )
    source = source.replace(
        slot4 + b"\n",
        v26_ims_link_liveness_terminal(
            ims_link_liveness_strategy,
            action_origin_offset_ms=action_origin_offset_ms,
        )
        + b"\n"
        + slot4
        + b"\n",
        1,
    )
    return source.replace(
        b"nas_action_status=0 nas_continuity_status=",
        b"nas_action_status=0 ims_link_liveness_status=0 "
        b"nas_continuity_status=",
        1,
    )


V27_SUCCESS_GENERAL_DATA = (
    b"rung17b_general_data result=connected general_owner_fd=47 "
    b"ims_bearer=separate"
)
V27_SUCCESS_BUFFERED_RESULT = (
    b"EXPOSE payload event=payload_qmi_cellular_buffered_result status=0 "
    b"signal=0 timed_out=0 group_quiescent=yes replay=exact "
    b"retired_at_start=yes"
)
V27_SUCCESS_WLAN0_ABSENT = (
    b"EXPOSE payload event=payload_stat_optional_missing "
    b"label=wlan0_absent_after_qmi path=/sys/class/net/wlan0"
)


def v32_post_qmi_wlan0_stat_success(
    *,
    mode: str = "40755",
    is_dir: int = 1,
    is_reg: int = 0,
    is_block: int = 0,
    size: str = "0",
) -> bytes:
    """Render the fixed-label/path source stat-success ACM record."""
    return (
        "EXPOSE payload event=payload_stat "
        f"label=wlan0_absent_after_qmi mode={mode} dir={is_dir} "
        f"reg={is_reg} blk={is_block} size={size} "
        "path=/sys/class/net/wlan0"
    ).encode("ascii")


V32_POST_QMI_WLAN0_STAT_SUCCESS = v32_post_qmi_wlan0_stat_success()


def v27_stream(
    ims_link_liveness_strategy: str,
    *,
    result: str = "survived",
    boundary: str = "final-cutoff",
    slot: int = 16,
    action_origin_offset_ms: int = 40000,
) -> bytes:
    """Add the four source-emitted success wrapper families omitted by v26."""
    source = v26_stream(
        ims_link_liveness_strategy,
        result=result,
        boundary=boundary,
        slot=slot,
        action_origin_offset_ms=action_origin_offset_ms,
    )
    source = source.replace(
        b"nas_auto_register phase=prefix-terminal ",
        V27_SUCCESS_GENERAL_DATA
        + b"\n"
        + b"nas_auto_register phase=prefix-terminal ",
        1,
    )
    source = source.replace(
        b"nas_auto_register_continuity phase=entry ",
        V27_SUCCESS_VOICE_DIAL_GATE
        + b"\n"
        + b"nas_auto_register_continuity phase=entry ",
        1,
    )
    return source.replace(
        b"EXPOSE payload event=payload_done ",
        V27_SUCCESS_BUFFERED_RESULT
        + b"\n"
        + V27_SUCCESS_WLAN0_ABSENT
        + b"\n"
        + b"EXPOSE payload event=payload_done ",
        1,
    )


def v28_pid1_completion_tail(
    *,
    pid: int = 317,
    elapsed: int = 175,
    by_name: int = 72,
    metadata_entries: int = 18,
    tmp_entries: int = 4,
    metadata: int = 1,
    first_tick: int = 1,
) -> bytes:
    """Render the exact source-derived PID1 tail; callers may mutate fields."""
    records = [
        (
            "EXPOSE stage0 event=stage0_payload_exit "
            f"pid={pid} timed_out=0 status=0 elapsed={elapsed}"
        ).encode("ascii"),
        (
            "EXPOSE stage0 event=stage0_control_payload_snapshot "
            f"by_name={by_name} metadata_entries={metadata_entries} "
            f"tmp_entries={tmp_entries}"
        ).encode("ascii"),
        (
            "EXPOSE stage0 event=stage0_control_done "
            f"seconds=420 metadata={metadata}"
        ).encode("ascii"),
        *(
            f"EXPOSE stage0 tick={tick} command=status|reboot|panic".encode(
                "ascii"
            )
            for tick in range(first_tick, 11)
        ),
    ]
    return b"\n".join(records) + b"\n"


def with_v28_pid1_completion(source: bytes, **tail: int) -> bytes:
    """Append the adjacent parent tail to one complete v27 payload stream."""
    if not source.endswith(V19_PAYLOAD_DONE + b"\n"):
        raise ValueError("v28 fixture source must end at the exact payload_done")
    return source + v28_pid1_completion_tail(**tail)


def v28_stream(
    ims_link_liveness_strategy: str,
    *,
    result: str = "survived",
    boundary: str = "final-cutoff",
    slot: int = 16,
    action_origin_offset_ms: int = 40000,
    first_tick: int = 1,
) -> bytes:
    """Render one source-accurate v28 success transcript through PID1 EOF."""
    return with_v28_pid1_completion(
        v27_stream(
            ims_link_liveness_strategy,
            result=result,
            boundary=boundary,
            slot=slot,
            action_origin_offset_ms=action_origin_offset_ms,
        ),
        first_tick=first_tick,
    )


def v29_nas_owner_lifetime_cutoff_terminal(strategy: str) -> bytes:
    contract = NAS_OWNER_LIFETIME_STRATEGIES[strategy]
    return (
        "nas_owner_lifetime phase=cutoff-terminal "
        f"strategy={strategy} slot=7 boundary=cutoff-action result=complete "
        "cutoff_status=0 nas_requests_sent=5 nas_responses=5 "
        "nas_transactions_reserved=25 nas_slots_completed=7 "
        "nas_drain_checkpoints=15 nas_next_transaction=31 "
        "ims_wds_next_transaction=8 imsa_next_transaction=3 "
        "action_origin_age_ms=63000 action_deadline_ms=100 deadline_met=1 "
        "entry_wds_drains=1 "
        f"owner_closed_at_cutoff={contract['owner_closed_at_cutoff']} "
        f"owner_retained_at_cutoff={contract['owner_retained_at_cutoff']}"
    ).encode("ascii")


def v29_nas_owner_lifetime_continuity_release(strategy: str) -> bytes:
    contract = NAS_OWNER_LIFETIME_STRATEGIES[strategy]
    return (
        "nas_owner_lifetime phase=continuity-release "
        f"strategy={strategy} boundary=continuity-release result=complete "
        "owner_lifetime_status=0 "
        "owner_released_after_continuity="
        f"{contract['owner_released_after_continuity']} "
        "total_close_calls=1"
    ).encode("ascii")


V29_SYSHEALTH_LAUNCHED = b"syshealth result=launched pid=4242"
V29_SYSHEALTH_PUBLISHED = (
    b"syshealth result=published service=60 version=1 instance=0 "
    b"node=7 port=60"
)
V29_SYSHEALTH_REPLY_FAILED = (
    b"syshealth message=0x0021 request_bytes=7 "
    b"result=reply-failed errno=5"
)
V29_SYSHEALTH_ACKNOWLEDGED_1 = (
    b"syshealth message=0x0021 request_bytes=7 result=acknowledged "
    b"node=9 port=61 handled=1"
)
V29_SYSHEALTH_ACKNOWLEDGED_2 = (
    b"syshealth message=0x0022 request_bytes=256 result=acknowledged "
    b"node=10 port=62 handled=2"
)
V29_SYSHEALTH_DONE_0 = b"syshealth result=done handled=0 idle=0"
V29_SYSHEALTH_DONE_2 = b"syshealth result=done handled=2 idle=1"
V29_SYSHEALTH_RECEIVE_FAILED_0 = (
    b"syshealth result=receive-failed errno=5 handled=0"
)
V29_SYSHEALTH_RECEIVE_FAILED_2 = (
    b"syshealth result=receive-failed errno=5 handled=2"
)


def with_v29_clean_syshealth(source: bytes) -> bytes:
    """Add one exact successful source syshealth lifecycle to a fixture."""
    if b"syshealth " in source:
        raise ValueError("v29 fixture already contains syshealth records")
    first = source.splitlines()[0]
    qmi = next(
        line
        for line in source.splitlines()
        if line.startswith(b"qmi_cellular_done ")
    )
    terminal_anchor = next(
        (
            line
            for line in source.splitlines()
            if line.startswith(b"nas_auto_register_cellular_done ")
        ),
        qmi,
    )
    source = source.replace(
        first + b"\n",
        first
        + b"\n"
        + V29_SYSHEALTH_LAUNCHED
        + b"\n"
        + V29_SYSHEALTH_PUBLISHED
        + b"\n",
        1,
    )
    return source.replace(
        terminal_anchor + b"\n",
        V29_SYSHEALTH_DONE_0 + b"\n" + terminal_anchor + b"\n",
        1,
    )


def v29_relocate_syshealth_child_records(
    source: bytes,
    insertions: tuple[tuple[bytes, tuple[bytes, ...]], ...],
    *,
    existing: tuple[bytes, ...] = (
        V29_SYSHEALTH_PUBLISHED,
        V29_SYSHEALTH_DONE_0,
    ),
) -> bytes:
    """Relocate a fixture's child records across exact parent anchors."""
    for record in existing:
        if source.count(record + b"\n") != 1:
            raise ValueError("expected exactly one existing syshealth record")
        source = source.replace(record + b"\n", b"", 1)
    for anchor, records in insertions:
        if source.count(anchor + b"\n") != 1:
            raise ValueError("expected exactly one parent insertion anchor")
        source = source.replace(
            anchor + b"\n",
            anchor + b"\n" + b"\n".join(records) + b"\n",
            1,
        )
    return source


def v29_stream(
    nas_owner_lifetime_strategy: str,
    *,
    result: str = "survived",
    boundary: str = "final-cutoff",
    slot: int = 16,
    first_tick: int = 1,
) -> bytes:
    """Render one source-accurate v29 success stream through PID1 EOF."""
    source = v28_stream(
        RESERVE_LATE_IMS_RS_STRATEGY,
        result=result,
        boundary=boundary,
        slot=slot,
        first_tick=first_tick,
    )
    cutoff = next(
        line
        for line in source.splitlines()
        if line.startswith(b"nas_auto_register phase=cutoff ")
    )
    contract = NAS_OWNER_LIFETIME_STRATEGIES[nas_owner_lifetime_strategy]
    v29_cutoff = cutoff.replace(
        b"owner_closed=1",
        f"owner_closed={contract['owner_closed_at_cutoff']}".encode("ascii"),
        1,
    )
    source = source.replace(
        cutoff + b"\n",
        v29_nas_owner_lifetime_cutoff_terminal(
            nas_owner_lifetime_strategy
        )
        + b"\n"
        + v29_cutoff
        + b"\n",
        1,
    )
    continuity = next(
        line
        for line in source.splitlines()
        if line.startswith(b"nas_auto_register_continuity phase=terminal ")
    )
    source = source.replace(
        continuity + b"\n",
        continuity
        + b"\n"
        + v29_nas_owner_lifetime_continuity_release(
            nas_owner_lifetime_strategy
        )
        + b"\n",
        1,
    )
    source = source.replace(
        b"ims_link_liveness_status=0 nas_continuity_status=",
        b"ims_link_liveness_status=0 nas_owner_lifetime_status=0 "
        b"nas_continuity_status=",
        1,
    )
    return with_v29_clean_syshealth(source)


def v30_ims_wds_second_start_terminal(strategy: str) -> bytes:
    contract = IMS_WDS_SECOND_START_STRATEGIES[strategy]
    return (
        "ims_wds_second_start phase=terminal "
        f"strategy={strategy} slot=5 boundary=action-terminal "
        "result=complete second_start_status=0 nas_requests_sent=5 "
        "nas_responses=5 nas_transactions_reserved=21 "
        "nas_slots_completed=5 nas_drain_checkpoints=12 "
        "nas_next_transaction=27 ims_wds_next_transaction=9 "
        "imsa_next_transaction=3 action_origin_offset_ms=46000 "
        "send_deadline_ms=100 response_window_ms=900 "
        "action_deadline_ms=1000 deadline_met=1 wds_drains=2 "
        f"transactions_reserved={contract['reserve']} "
        f"requests_sent={contract['send']} "
        f"response_successes={contract['response_successes']} "
        f"accepted={contract['accepted']}"
    ).encode("ascii")


def v30_nas_action_invalid_marker(
    *, ims_wds_next_transaction: int, **fields: object
) -> bytes:
    """Render the historical NAS failure grammar with v30's exact cursor."""
    marker = v19_action_invalid_marker(
        RESERVE_NAS_TAIL_STRATEGY, **fields
    )
    return marker.replace(
        b"ims_wds_next_transaction=8",
        f"ims_wds_next_transaction={ims_wds_next_transaction}".encode(
            "ascii"
        ),
        1,
    )


def v30_nas_action_invalid_stream(
    strategy: str, marker: bytes, *, phase: str
) -> bytes:
    """Cut one v30 stream at a source-reachable generic NAS failure site."""
    lines = v30_stream(strategy).splitlines()
    terminal = v30_ims_wds_second_start_terminal(strategy)
    terminal_index = lines.index(terminal)
    slot5_index = next(
        index
        for index, line in enumerate(lines)
        if line.startswith(b"nas_auto_register phase=slot ")
        and b" slot=5 " in line
    )
    slot6_index = next(
        index
        for index, line in enumerate(lines)
        if line.startswith(b"nas_auto_register phase=slot ")
        and b" slot=6 " in line
    )
    end = {
        "pre-action": terminal_index,
        "post-action-slot5": terminal_index + 1,
        "slot6": slot5_index + 1,
        "window-end": slot6_index + 1,
    }[phase]
    return b"\n".join((*lines[:end], marker)) + b"\n"


def _v30_advance_wds_cursor_after_action(source: bytes) -> bytes:
    """Advance only the source records emitted after the tx8 action."""
    lines = source.splitlines()
    advanced: list[bytes] = []
    for line in lines:
        post_action = (
            (
                line.startswith(b"nas_auto_register phase=slot ")
                and (b" slot=5 " in line or b" slot=6 " in line)
            )
            or line.startswith(b"nas_owner_lifetime phase=cutoff-terminal ")
            or line.startswith(b"nas_owner_lifetime phase=invalid ")
            or line.startswith(b"nas_auto_register phase=cutoff ")
            or line.startswith(b"nas_auto_register_continuity ")
            or line.startswith(b"ims_final_observation ")
        )
        if post_action:
            if line.count(b"ims_wds_next_transaction=8") != 1:
                raise ValueError("v30 fixture expected one old WDS cursor")
            line = line.replace(
                b"ims_wds_next_transaction=8",
                b"ims_wds_next_transaction=9",
                1,
            )
        advanced.append(line)
    return b"\n".join(advanced) + b"\n"


def with_v30_second_start_status(source: bytes, status: int) -> bytes:
    """Insert the v30 status immediately after the owner status joins."""
    lines: list[bytes] = []
    for line in source.splitlines():
        if line.startswith(
            (b"nas_auto_register_cellular_done ", b"qmi_cellular_done ")
        ):
            for owner_status in range(4):
                old = (
                    f"nas_owner_lifetime_status={owner_status} "
                ).encode("ascii")
                if old in line:
                    line = line.replace(
                        old,
                        old
                        + f"ims_wds_second_start_status={status} ".encode(
                            "ascii"
                        ),
                        1,
                    )
                    break
            else:
                raise ValueError("v30 fixture marker/done lacks owner status")
        lines.append(line)
    return b"\n".join(lines) + b"\n"


def with_v30_successful_second_start(source: bytes, strategy: str) -> bytes:
    """Lift one source-valid v29 close-arm stream through v30's action."""
    slot5 = next(
        line
        for line in source.splitlines()
        if line.startswith(b"nas_auto_register phase=slot ")
        and b" slot=5 " in line
    )
    source = source.replace(
        slot5 + b"\n",
        v30_ims_wds_second_start_terminal(strategy)
        + b"\n"
        + slot5
        + b"\n",
        1,
    )
    source = _v30_advance_wds_cursor_after_action(source)
    return with_v30_second_start_status(source, 0)


def v30_stream(
    ims_wds_second_start_strategy: str,
    *,
    result: str = "survived",
    boundary: str = "final-cutoff",
    slot: int = 16,
    first_tick: int = 1,
) -> bytes:
    """Render one source-accurate v30 success stream through PID1 EOF."""
    return with_v30_successful_second_start(
        v29_stream(
            CLOSE_NAS_OWNER_AT_CUTOFF_STRATEGY,
            result=result,
            boundary=boundary,
            slot=slot,
            first_tick=first_tick,
        ),
        ims_wds_second_start_strategy,
    )


def reduced_v26(source: bytes, strategy: str) -> dict[str, int]:
    output = _reduce_v26_stream(
        BytesIO(source),
        V26_EXPERIMENT,
        RESERVE_NAS_TAIL_STRATEGY,
        strategy,
        V19_HOST_REDUCTION_CONTRACT,
        CELLULAR_DONE_INVALID_PROJECTION,
        IMS_LINK_LIVENESS_PROJECTION,
    )
    return {
        key: int(value)
        for key, value in (
            line.split("=", 1) for line in output.decode("ascii").splitlines()
        )
    }


def reduced_v27(source: bytes, strategy: str) -> dict[str, int]:
    output = _reduce_v27_stream(
        BytesIO(source),
        V26_EXPERIMENT,
        RESERVE_NAS_TAIL_STRATEGY,
        strategy,
        V19_HOST_REDUCTION_CONTRACT,
        CELLULAR_DONE_INVALID_PROJECTION,
        IMS_LINK_LIVENESS_PROJECTION,
        NAS_AUTO_REGISTER_ORDER_PROJECTION,
    )
    return {
        key: int(value)
        for key, value in (
            line.split("=", 1) for line in output.decode("ascii").splitlines()
        )
    }


def reduced_v28(source: bytes, strategy: str) -> dict[str, int]:
    output = _reduce_v28_stream(
        BytesIO(source),
        V26_EXPERIMENT,
        RESERVE_NAS_TAIL_STRATEGY,
        strategy,
        V19_HOST_REDUCTION_CONTRACT,
        CELLULAR_DONE_INVALID_PROJECTION,
        IMS_LINK_LIVENESS_PROJECTION,
        NAS_AUTO_REGISTER_ORDER_PROJECTION,
        STAGE0_PAYLOAD_COMPLETION_PROJECTION,
    )
    return {
        key: int(value)
        for key, value in (
            line.split("=", 1) for line in output.decode("ascii").splitlines()
        )
    }


def reduced_v29(source: bytes, strategy: str) -> dict[str, int]:
    output = reduce_v29_stream(
        BytesIO(source),
        V29_EXPERIMENT,
        RESERVE_NAS_TAIL_STRATEGY,
        RESERVE_LATE_IMS_RS_STRATEGY,
        strategy,
        V19_HOST_REDUCTION_CONTRACT,
        V29_CELLULAR_DONE_INVALID_PROJECTION,
        IMS_LINK_LIVENESS_PROJECTION,
        NAS_AUTO_REGISTER_ORDER_PROJECTION,
        STAGE0_PAYLOAD_COMPLETION_PROJECTION,
        NAS_OWNER_LIFETIME_PROJECTION,
    )
    return {
        key: int(value)
        for key, value in (
            line.split("=", 1) for line in output.decode("ascii").splitlines()
        )
    }


def reduced_v30(source: bytes, strategy: str) -> dict[str, int]:
    output = reduce_v30_stream(
        BytesIO(source),
        V30_EXPERIMENT,
        RESERVE_NAS_TAIL_STRATEGY,
        RESERVE_LATE_IMS_RS_STRATEGY,
        CLOSE_NAS_OWNER_AT_CUTOFF_STRATEGY,
        strategy,
        V19_HOST_REDUCTION_CONTRACT,
        V30_CELLULAR_DONE_INVALID_PROJECTION,
        IMS_LINK_LIVENESS_PROJECTION,
        NAS_AUTO_REGISTER_ORDER_PROJECTION,
        STAGE0_PAYLOAD_COMPLETION_PROJECTION,
        NAS_OWNER_LIFETIME_PROJECTION,
        IMS_WDS_SECOND_START_PROJECTION,
    )
    return {
        key: int(value)
        for key, value in (
            line.split("=", 1) for line in output.decode("ascii").splitlines()
        )
    }


def reduced_v31(source: bytes, strategy: str) -> dict[str, int]:
    output = reduce_v31_stream(
        BytesIO(source),
        V30_EXPERIMENT,
        RESERVE_NAS_TAIL_STRATEGY,
        RESERVE_LATE_IMS_RS_STRATEGY,
        CLOSE_NAS_OWNER_AT_CUTOFF_STRATEGY,
        strategy,
        V19_HOST_REDUCTION_CONTRACT,
        V30_CELLULAR_DONE_INVALID_PROJECTION,
        IMS_LINK_LIVENESS_PROJECTION,
        NAS_AUTO_REGISTER_ORDER_PROJECTION,
        STAGE0_PAYLOAD_COMPLETION_PROJECTION,
        NAS_OWNER_LIFETIME_PROJECTION,
        IMS_WDS_SECOND_START_PROJECTION,
        IMS_WDS_SECOND_START_ORDER_PROJECTION,
    )
    return {
        key: int(value)
        for key, value in (
            line.split("=", 1) for line in output.decode("ascii").splitlines()
        )
    }


def reduced_v32(source: bytes, strategy: str) -> dict[str, int]:
    output = reduce_v32_stream(
        BytesIO(source),
        V30_EXPERIMENT,
        RESERVE_NAS_TAIL_STRATEGY,
        RESERVE_LATE_IMS_RS_STRATEGY,
        CLOSE_NAS_OWNER_AT_CUTOFF_STRATEGY,
        strategy,
        V19_HOST_REDUCTION_CONTRACT,
        V30_CELLULAR_DONE_INVALID_PROJECTION,
        IMS_LINK_LIVENESS_PROJECTION,
        NAS_AUTO_REGISTER_ORDER_PROJECTION,
        STAGE0_PAYLOAD_COMPLETION_PROJECTION,
        NAS_OWNER_LIFETIME_PROJECTION,
        IMS_WDS_SECOND_START_PROJECTION,
        IMS_WDS_SECOND_START_ORDER_PROJECTION,
        POST_QMI_WLAN0_OPTIONAL_STAT_PROJECTION,
    )
    return {
        key: int(value)
        for key, value in (
            line.split("=", 1) for line in output.decode("ascii").splitlines()
        )
    }


def reduced_v33(source: bytes, strategy: str) -> dict[str, int]:
    output = reduce_v33_stream(
        BytesIO(source),
        V30_EXPERIMENT,
        RESERVE_NAS_TAIL_STRATEGY,
        RESERVE_LATE_IMS_RS_STRATEGY,
        CLOSE_NAS_OWNER_AT_CUTOFF_STRATEGY,
        strategy,
        V19_HOST_REDUCTION_CONTRACT,
        V30_CELLULAR_DONE_INVALID_PROJECTION,
        IMS_LINK_LIVENESS_PROJECTION,
        NAS_AUTO_REGISTER_ORDER_PROJECTION,
        STAGE0_PAYLOAD_COMPLETION_PROJECTION,
        NAS_OWNER_LIFETIME_PROJECTION,
        IMS_WDS_SECOND_START_PROJECTION,
        IMS_WDS_SECOND_START_ORDER_PROJECTION,
        POST_QMI_WLAN0_OPTIONAL_STAT_PROJECTION,
        NAS_AUTO_REGISTER_CONTINUITY_ORDER_PROJECTION,
    )
    return {
        key: int(value)
        for key, value in (
            line.split("=", 1) for line in output.decode("ascii").splitlines()
        )
    }


def reduced_v34(source: bytes, strategy: str) -> dict[str, int]:
    output = reduce_v34_stream(
        BytesIO(source),
        V30_EXPERIMENT,
        RESERVE_NAS_TAIL_STRATEGY,
        RESERVE_LATE_IMS_RS_STRATEGY,
        CLOSE_NAS_OWNER_AT_CUTOFF_STRATEGY,
        strategy,
        V19_HOST_REDUCTION_CONTRACT,
        V30_CELLULAR_DONE_INVALID_PROJECTION,
        IMS_LINK_LIVENESS_PROJECTION,
        NAS_AUTO_REGISTER_ORDER_PROJECTION,
        STAGE0_PAYLOAD_COMPLETION_PROJECTION,
        NAS_OWNER_LIFETIME_PROJECTION,
        IMS_WDS_SECOND_START_PROJECTION,
        IMS_WDS_SECOND_START_ORDER_PROJECTION,
        POST_QMI_WLAN0_OPTIONAL_STAT_PROJECTION,
        NAS_AUTO_REGISTER_CONTINUITY_ORDER_PROJECTION,
        NAS_AUTO_REGISTER_VOICE_GATE_STATE_PROJECTION,
    )
    return {
        key: int(value)
        for key, value in (
            line.split("=", 1) for line in output.decode("ascii").splitlines()
        )
    }


def reduced_v35(source: bytes, strategy: str) -> dict[str, int]:
    output = reduce_v35_stream(
        BytesIO(source),
        V30_EXPERIMENT,
        RESERVE_NAS_TAIL_STRATEGY,
        RESERVE_LATE_IMS_RS_STRATEGY,
        CLOSE_NAS_OWNER_AT_CUTOFF_STRATEGY,
        strategy,
        V19_HOST_REDUCTION_CONTRACT,
        V30_CELLULAR_DONE_INVALID_PROJECTION,
        IMS_LINK_LIVENESS_PROJECTION,
        NAS_AUTO_REGISTER_ORDER_PROJECTION,
        STAGE0_PAYLOAD_COMPLETION_PROJECTION,
        NAS_OWNER_LIFETIME_PROJECTION,
        IMS_WDS_SECOND_START_PROJECTION,
        IMS_WDS_SECOND_START_ORDER_PROJECTION,
        POST_QMI_WLAN0_OPTIONAL_STAT_PROJECTION,
        NAS_AUTO_REGISTER_CONTINUITY_ORDER_PROJECTION,
        NAS_AUTO_REGISTER_VOICE_GATE_STATE_PROJECTION,
        POST_QMI_CELLULAR_FAILED_WAIT_TAIL_PROJECTION,
    )
    return {
        key: int(value)
        for key, value in (
            line.split("=", 1) for line in output.decode("ascii").splitlines()
        )
    }


def reduced_v36(source: bytes, strategy: str) -> dict[str, int]:
    output = reduce_v36_stream(
        BytesIO(source),
        V30_EXPERIMENT,
        RESERVE_NAS_TAIL_STRATEGY,
        RESERVE_LATE_IMS_RS_STRATEGY,
        CLOSE_NAS_OWNER_AT_CUTOFF_STRATEGY,
        strategy,
        V19_HOST_REDUCTION_CONTRACT,
        V30_CELLULAR_DONE_INVALID_PROJECTION,
        IMS_LINK_LIVENESS_PROJECTION,
        NAS_AUTO_REGISTER_ORDER_PROJECTION,
        STAGE0_PAYLOAD_COMPLETION_PROJECTION,
        NAS_OWNER_LIFETIME_PROJECTION,
        IMS_WDS_SECOND_START_PROJECTION,
        IMS_WDS_SECOND_START_ORDER_PROJECTION,
        POST_QMI_WLAN0_OPTIONAL_STAT_PROJECTION,
        NAS_AUTO_REGISTER_CONTINUITY_ORDER_PROJECTION,
        NAS_AUTO_REGISTER_VOICE_GATE_STATE_PROJECTION,
        POST_QMI_CELLULAR_FAILED_WAIT_TAIL_PROJECTION,
        IMS_WDS_SECOND_START_REJECTION_CLASS_PROJECTION,
    )
    return {
        key: int(value)
        for key, value in (
            line.split("=", 1) for line in output.decode("ascii").splitlines()
        )
    }


def v37_stream(source: bytes | None = None) -> bytes:
    source = source or v30_stream(
        RESERVE_SECOND_SAME_OWNER_IMS_WDS_START_STRATEGY
    )
    if source.count(SOLE_POST_DFS_LINK) != 1:
        raise AssertionError("test stream must contain one post-DFS link row")
    return source.replace(
        SOLE_POST_DFS_LINK,
        SOLE_POST_DFS_LINK + WMS_TRANSPORT_REGISTRATION_SUCCESS + b"\n",
        1,
    )


def reduced_v37(source: bytes) -> dict[str, int]:
    output = reduce_v37_stream(
        BytesIO(source),
        WMS_TRANSPORT_REGISTRATION_EXPERIMENT,
        RESERVE_NAS_TAIL_STRATEGY,
        RESERVE_LATE_IMS_RS_STRATEGY,
        CLOSE_NAS_OWNER_AT_CUTOFF_STRATEGY,
        RESERVE_SECOND_SAME_OWNER_IMS_WDS_START_STRATEGY,
        V19_HOST_REDUCTION_CONTRACT,
        V30_CELLULAR_DONE_INVALID_PROJECTION,
        IMS_LINK_LIVENESS_PROJECTION,
        NAS_AUTO_REGISTER_ORDER_PROJECTION,
        STAGE0_PAYLOAD_COMPLETION_PROJECTION,
        NAS_OWNER_LIFETIME_PROJECTION,
        IMS_WDS_SECOND_START_PROJECTION,
        IMS_WDS_SECOND_START_ORDER_PROJECTION,
        POST_QMI_WLAN0_OPTIONAL_STAT_PROJECTION,
        NAS_AUTO_REGISTER_CONTINUITY_ORDER_PROJECTION,
        NAS_AUTO_REGISTER_VOICE_GATE_STATE_PROJECTION,
        POST_QMI_CELLULAR_FAILED_WAIT_TAIL_PROJECTION,
        IMS_WDS_SECOND_START_REJECTION_CLASS_PROJECTION,
        WMS_TRANSPORT_REGISTRATION_PROJECTION,
    )
    return {
        key: int(value)
        for key, value in (
            line.split("=", 1) for line in output.decode("ascii").splitlines()
        )
    }


V30_SECOND_START_INVALID_CASES = (
    *(
        (
            "action-entry", "internal-contract", "action-entry", 1,
            (8, 0, 0, 0, 0, 0), strategy,
        )
        for strategy in IMS_WDS_SECOND_START_STRATEGIES
    ),
    *(
        (
            "action-entry", "clock-invalid", "action-origin", 1,
            (8, 0, 0, 0, 0, 0), strategy,
        )
        for strategy in IMS_WDS_SECOND_START_STRATEGIES
    ),
    *(
        (
            "action-entry", "deadline-missed", "send-deadline", 1,
            progress, strategy,
        )
        for strategy in IMS_WDS_SECOND_START_STRATEGIES
        for progress in ((8, 0, 0, 0, 0, 0), (8, 1, 0, 0, 0, 0))
    ),
    *(
        (
            "action-entry", "wds-drain-invalid", "entry-wds-drain", 1,
            (8, 0, 0, 0, 0, 0), strategy,
        )
        for strategy in IMS_WDS_SECOND_START_STRATEGIES
    ),
    *(
        (
            "action-entry", "wds-continuity-loss",
            "entry-wds-continuity", 2, (8, 1, 0, 0, 0, 0), strategy,
        )
        for strategy in IMS_WDS_SECOND_START_STRATEGIES
    ),
    (
        "action-entry", "internal-contract", "start-reserve", 1,
        (8, 1, 0, 0, 0, 0),
        RESERVE_SECOND_SAME_OWNER_IMS_WDS_START_STRATEGY,
    ),
    *(
        (*case, RESERVE_SECOND_SAME_OWNER_IMS_WDS_START_STRATEGY)
        for case in (
            ("action-window", "wds-pump-invalid", "action-window-rx", 1, (9, 1, 1, 0, 0, 0)),
            ("action-window", "wds-continuity-loss", "action-window-continuity", 2, (9, 1, 1, 0, 0, 0)),
            ("action-terminal", "wds-drain-invalid", "exit-wds-drain", 1, (9, 1, 1, 0, 0, 0)),
            ("action-terminal", "wds-continuity-loss", "exit-wds-continuity", 2, (9, 2, 1, 0, 0, 0)),
            ("action-terminal", "deadline-missed", "action-deadline", 1, (9, 2, 1, 0, 0, 0)),
        )
    ),
    (
        "action-entry", "internal-contract", "start-request", 1,
        (8, 1, 0, 0, 0, 0),
        SEND_SECOND_SAME_OWNER_IMS_WDS_START_ONCE_STRATEGY,
    ),
    (
        "action-entry", "start-send-failed", "start-send", 1,
        (9, 1, 0, 0, 0, 0),
        SEND_SECOND_SAME_OWNER_IMS_WDS_START_ONCE_STRATEGY,
    ),
    *(
        (
            "action-window", reason, check, status, progress,
            SEND_SECOND_SAME_OWNER_IMS_WDS_START_ONCE_STRATEGY,
        )
        for reason, check, status in (
            ("wds-pump-invalid", "action-window-rx", 1),
            ("wds-continuity-loss", "action-window-continuity", 2),
        )
        for progress in ((9, 1, 0, 1, 0, 0), (9, 1, 0, 1, 1, 1))
    ),
    *(
        (
            "action-window", reason, check, 1, (9, 1, 0, 1, 0, 0),
            SEND_SECOND_SAME_OWNER_IMS_WDS_START_ONCE_STRATEGY,
        )
        for reason, check in (
            ("deadline-missed", "start-response-deadline"),
            ("start-response-invalid", "start-response"),
            ("start-rejected", "start-result"),
            ("start-response-invalid", "start-handle"),
        )
    ),
    *(
        (*case, SEND_SECOND_SAME_OWNER_IMS_WDS_START_ONCE_STRATEGY)
        for case in (
            ("action-terminal", "wds-drain-invalid", "exit-wds-drain", 1, (9, 1, 0, 1, 1, 1)),
            ("action-terminal", "wds-continuity-loss", "exit-wds-continuity", 2, (9, 2, 0, 1, 1, 1)),
            ("action-terminal", "deadline-missed", "action-deadline", 1, (9, 2, 0, 1, 1, 1)),
        )
    ),
)


def v30_second_start_invalid_rows(strategy: str):
    return tuple(case[:-1] for case in V30_SECOND_START_INVALID_CASES if case[-1] == strategy)


def v30_ims_wds_second_start_invalid(
    strategy: str,
    row: tuple[str, str, str, int, tuple[int, int, int, int, int, int]],
) -> bytes:
    boundary, reason, failed_check, status, progress = row
    tx, drains, reserved, sent, successes, accepted = progress
    return (
        "ims_wds_second_start phase=invalid "
        f"strategy={strategy} slot=5 boundary={boundary} reason={reason} "
        f"failed_check={failed_check} second_start_status={status} "
        "nas_requests_sent=5 nas_responses=5 nas_transactions_reserved=21 "
        "nas_slots_completed=5 nas_drain_checkpoints=12 "
        f"nas_next_transaction=27 ims_wds_next_transaction={tx} "
        "imsa_next_transaction=3 action_origin_offset_ms=46000 "
        "send_deadline_ms=100 response_window_ms=900 "
        "action_deadline_ms=1000 deadline_met=0 "
        f"wds_drains={drains} transactions_reserved={reserved} "
        f"requests_sent={sent} response_successes={successes} "
        f"accepted={accepted}"
    ).encode("ascii")


def v30_ims_wds_second_start_wds_invalid(
    boundary: str, *, semantic: bool
) -> bytes:
    return v26_ims_link_liveness_wds_invalid(semantic=semantic).replace(
        b"phase=nas-auto-register-liveness attempt=4 boundary=slot-idle",
        (
            "phase=ims-wds-second-start attempt=5 "
            f"boundary={boundary}"
        ).encode("ascii"),
        1,
    )


def v30_cellular_done_invalid_marker(status: int) -> bytes:
    return (
        V30_CELLULAR_DONE_INVALID_MARKER_PREFIX
        + (
            "strategy=reserve-nas-tail-24 failed_gate=ims-wds-second-start "
            "pre_window_entry_blocker=none "
            "action_state=ims-wds-second-start "
            "action_slots_completed=5 continuity_state=before-entry "
            "continuity_result=absent readiness_slots_completed=0 "
            "dms_success=1 imsa_pre_window_status=0 "
            "post_general_wds_success=1 "
            f"nas_action_status={status} ims_link_liveness_status=0 "
            "nas_owner_lifetime_status=3 "
            f"ims_wds_second_start_status={status} "
            "nas_continuity_status=4 nas_readiness_status=2 "
            "nas_serving_observation=0 nas_legacy_registration_one=0 "
            "expected_nas_legacy_registration_one=0 "
            "cellular_fixed_failure=none"
        ).encode("ascii")
    )


def v30_invalid_stream(
    strategy: str,
    row: tuple[str, str, str, int, tuple[int, int, int, int, int, int]],
    *,
    first_tick: int = 1,
) -> bytes:
    boundary, _reason, failed_check, status, _progress = row
    success = v30_stream(strategy, first_tick=first_tick)
    lines = success.splitlines()
    terminal = v30_ims_wds_second_start_terminal(strategy)
    terminal_index = lines.index(terminal)
    prefix = list(lines[:terminal_index])
    if failed_check in {
        "entry-wds-drain",
        "entry-wds-continuity",
        "action-window-continuity",
        "exit-wds-drain",
        "exit-wds-continuity",
    }:
        prefix.append(
            v30_ims_wds_second_start_wds_invalid(
                boundary,
                semantic=failed_check
                in {
                    "entry-wds-continuity",
                    "action-window-continuity",
                    "exit-wds-continuity",
                },
            )
        )
    qmi = next(
        line for line in lines if line.startswith(b"qmi_cellular_done ")
    )
    qmi = (
        qmi.replace(b"nas_action_status=0", f"nas_action_status={status}".encode(), 1)
        .replace(b"nas_owner_lifetime_status=0", b"nas_owner_lifetime_status=3", 1)
        .replace(b"ims_wds_second_start_status=0", f"ims_wds_second_start_status={status}".encode(), 1)
        .replace(b"nas_continuity_status=0", b"nas_continuity_status=4", 1)
        .replace(b"nas_readiness_status=0", b"nas_readiness_status=2", 1)
    )
    call = next(line for line in lines if line.startswith(b"qmi_call_done "))
    call = (
        call.replace(b"nas_action_status=0", f"nas_action_status={status}".encode(), 1)
        .replace(b"nas_continuity_status=0", b"nas_continuity_status=4", 1)
        .replace(b"nas_readiness_status=0", b"nas_readiness_status=2", 1)
        .replace(b"imsa_status=4", b"imsa_status=2", 1)
    )
    records = (
        *prefix,
        v30_ims_wds_second_start_invalid(strategy, row),
        V29_SYSHEALTH_DONE_0,
        V26_INVALID_VOICE_DIAL_GATE,
        v30_cellular_done_invalid_marker(status),
        qmi,
        call,
        V26_INVALID_BUFFERED_RESULT,
        V26_INVALID_WLAN0_ABSENT,
        V19_PAYLOAD_DONE,
    )
    return b"\n".join(records) + b"\n" + v28_pid1_completion_tail(
        first_tick=first_tick
    )


def v35_invalid_stream(
    strategy: str,
    row: tuple[str, str, str, int, tuple[int, int, int, int, int, int]],
    *,
    optional_stat: bytes = V26_INVALID_WLAN0_ABSENT,
    first_tick: int = 1,
) -> bytes:
    """Render the exact source-linked status-1 wrapper failure closure."""
    source = v30_invalid_stream(strategy, row, first_tick=first_tick)
    source = source.replace(
        V26_INVALID_BUFFERED_RESULT + b"\n",
        V26_INVALID_BUFFERED_RESULT
        + b"\n"
        + V35_INVALID_WAIT_COMMAND_FAILED
        + b"\n",
        1,
    )
    source = source.replace(V26_INVALID_WLAN0_ABSENT, optional_stat, 1)
    source = source.replace(V19_PAYLOAD_DONE, V35_INVALID_PAYLOAD_DONE, 1)
    source = source.replace(
        b"timed_out=0 status=0 elapsed=",
        b"timed_out=0 status=1 elapsed=",
        1,
    )
    return source


def v36_invalid_stream(
    strategy: str,
    row: tuple[str, str, str, int, tuple[int, int, int, int, int, int]],
    rejection_class: str,
    *,
    optional_stat: bytes = V26_INVALID_WLAN0_ABSENT,
    first_tick: int = 1,
) -> bytes:
    """Render one exact v36 universally classified invalid row."""
    source = v35_invalid_stream(
        strategy,
        row,
        optional_stat=optional_stat,
        first_tick=first_tick,
    )
    failed_check = row[2].encode("ascii")
    needle = b"failed_check=" + failed_check + b" second_start_status="
    replacement = (
        b"failed_check="
        + failed_check
        + b" rejection_class="
        + rejection_class.encode("ascii")
        + b" second_start_status="
    )
    if source.count(needle) != 1:
        raise AssertionError("v36 invalid fixture field insertion changed")
    return source.replace(needle, replacement, 1)


V29_OWNER_INVALID_CASES = (
    (
        "cutoff-action", "internal-contract", "terminal-progress", 1,
        (0, 0, 0, 0, 0, 0), tuple(NAS_OWNER_LIFETIME_STRATEGIES),
    ),
    (
        "cutoff-action", "clock-invalid", "action-origin", 1,
        (0, 0, 0, 0, 0, 0), tuple(NAS_OWNER_LIFETIME_STRATEGIES),
    ),
    (
        "cutoff-action", "deadline-missed", "action-deadline", 1,
        (0, 0, 0, 0, 0, 0), tuple(NAS_OWNER_LIFETIME_STRATEGIES),
    ),
    (
        "cutoff-action", "wds-drain-invalid", "entry-wds-drain", 1,
        (0, 0, 0, 0, 0, 0), tuple(NAS_OWNER_LIFETIME_STRATEGIES),
    ),
    (
        "cutoff-action", "wds-continuity-loss", "entry-wds-continuity", 2,
        (0, 1, 0, 0, 0, 0), tuple(NAS_OWNER_LIFETIME_STRATEGIES),
    ),
    (
        "cutoff-action", "deadline-missed", "action-deadline", 1,
        (0, 1, 0, 0, 0, 0), tuple(NAS_OWNER_LIFETIME_STRATEGIES),
    ),
    (
        "cutoff-action", "internal-contract", "owner-action", 1,
        (0, 1, 0, 0, 0, 0),
        (RETAIN_NAS_OWNER_THROUGH_CONTINUITY_STRATEGY,),
    ),
    (
        "cutoff-action", "owner-close-failed", "owner-action", 1,
        (0, 1, 0, 0, 0, 1), (CLOSE_NAS_OWNER_AT_CUTOFF_STRATEGY,),
    ),
    (
        "cutoff-action", "deadline-missed", "action-deadline", 1,
        (0, 1, 1, 0, 0, 1), (CLOSE_NAS_OWNER_AT_CUTOFF_STRATEGY,),
    ),
    (
        "cutoff-action", "deadline-missed", "action-deadline", 1,
        (0, 1, 0, 1, 0, 0),
        (RETAIN_NAS_OWNER_THROUGH_CONTINUITY_STRATEGY,),
    ),
    (
        "continuity-release", "internal-contract", "continuity-release", 1,
        (1, 1, 1, 0, 0, 1), (CLOSE_NAS_OWNER_AT_CUTOFF_STRATEGY,),
    ),
    (
        "continuity-release", "internal-contract", "continuity-release", 1,
        (1, 1, 0, 1, 0, 0),
        (RETAIN_NAS_OWNER_THROUGH_CONTINUITY_STRATEGY,),
    ),
    (
        "continuity-release", "owner-close-failed", "continuity-release", 1,
        (1, 1, 0, 1, 0, 1),
        (RETAIN_NAS_OWNER_THROUGH_CONTINUITY_STRATEGY,),
    ),
)


def v29_owner_invalid_rows(strategy: str):
    return tuple(
        case[:-1] for case in V29_OWNER_INVALID_CASES if strategy in case[-1]
    )


def v29_nas_owner_lifetime_invalid(
    strategy: str,
    boundary: str,
    reason: str,
    failed_check: str,
    status: int,
    progress: tuple[int, int, int, int, int, int],
) -> bytes:
    slot = 7 if boundary == "cutoff-action" else -1
    return (
        "nas_owner_lifetime phase=invalid "
        f"strategy={strategy} slot={slot} boundary={boundary} "
        f"reason={reason} failed_check={failed_check} "
        f"owner_lifetime_status={status} nas_requests_sent=5 "
        "nas_responses=5 nas_transactions_reserved=25 "
        "nas_slots_completed=7 nas_drain_checkpoints=15 "
        "nas_next_transaction=31 ims_wds_next_transaction=8 "
        "imsa_next_transaction=3 action_origin_age_ms=63000 "
        "action_deadline_ms=100 "
        f"deadline_met={progress[0]} entry_wds_drains={progress[1]} "
        f"owner_closed_at_cutoff={progress[2]} "
        f"owner_retained_at_cutoff={progress[3]} "
        f"owner_released_after_continuity={progress[4]} "
        f"total_close_calls={progress[5]}"
    ).encode("ascii")


def v29_nas_owner_lifetime_wds_invalid(*, semantic: bool) -> bytes:
    return v26_ims_link_liveness_wds_invalid(semantic=semantic).replace(
        b"phase=nas-auto-register-liveness attempt=4 boundary=slot-idle",
        b"phase=nas-owner-lifetime attempt=7 boundary=cutoff-action",
        1,
    )


def v29_cellular_done_invalid_marker(
    strategy: str,
    status: int,
    *,
    boundary: str,
    result: str = "survived",
) -> bytes:
    if boundary == "cutoff-action":
        action_state = "owner-cutoff"
        continuity_state = "before-entry"
        continuity_result = "absent"
        nas_action_status = status
        continuity_status = 4
    else:
        action_state = "owner-release"
        continuity_state = "terminal"
        continuity_result = result
        nas_action_status = 0
        continuity_status = {
            "survived": 0,
            "infrastructure-invalid": 1,
            "target-disconnected": 2,
            "non-target": 3,
        }[result]
    return (
        V29_CELLULAR_DONE_INVALID_MARKER_PREFIX
        + (
            "strategy=reserve-nas-tail-24 failed_gate=nas-owner-lifetime "
            "pre_window_entry_blocker=none "
            f"action_state={action_state} action_slots_completed=7 "
            f"continuity_state={continuity_state} "
            f"continuity_result={continuity_result} "
            "readiness_slots_completed=0 dms_success=1 "
            "imsa_pre_window_status=0 post_general_wds_success=1 "
            f"nas_action_status={nas_action_status} "
            "ims_link_liveness_status=0 "
            f"nas_owner_lifetime_status={status} "
            f"nas_continuity_status={continuity_status} "
            "nas_readiness_status=2 nas_serving_observation=0 "
            "nas_legacy_registration_one=0 "
            "expected_nas_legacy_registration_one=0 "
            "cellular_fixed_failure=none"
        ).encode("ascii")
    )


def v29_invalid_stream(
    strategy: str,
    row: tuple[str, str, str, int, tuple[int, int, int, int, int, int]],
    *,
    result: str = "survived",
    result_boundary: str = "final-cutoff",
    result_slot: int = 16,
    first_tick: int = 1,
) -> bytes:
    boundary, reason, failed_check, status, progress = row
    invalid = v29_nas_owner_lifetime_invalid(
        strategy, boundary, reason, failed_check, status, progress
    )
    fixture_result = "survived" if result == "infrastructure-invalid" else result
    clean = with_v29_clean_syshealth(
        v28_stream(
            RESERVE_LATE_IMS_RS_STRATEGY,
            result=fixture_result,
            boundary=result_boundary,
            slot=result_slot,
            first_tick=first_tick,
        )
    )
    lines = clean.splitlines()
    qmi = next(line for line in lines if line.startswith(b"qmi_cellular_done "))
    call = next(line for line in lines if line.startswith(b"qmi_call_done "))
    if boundary == "cutoff-action":
        cutoff_index = next(
            index
            for index, line in enumerate(lines)
            if line.startswith(b"nas_auto_register phase=cutoff ")
        )
        prefix = lines[:cutoff_index]
        if failed_check in {"entry-wds-drain", "entry-wds-continuity"}:
            prefix.append(
                v29_nas_owner_lifetime_wds_invalid(
                    semantic=failed_check == "entry-wds-continuity"
                )
            )
        qmi = qmi.replace(
            b"nas_action_status=0 ims_link_liveness_status=0 "
            b"nas_continuity_status=0 nas_readiness_status=0",
            (
                f"nas_action_status={status} ims_link_liveness_status=0 "
                f"nas_owner_lifetime_status={status} "
                "nas_continuity_status=4 nas_readiness_status=2"
            ).encode("ascii"),
            1,
        )
        call = call.replace(
            b"nas_action_status=0 nas_continuity_status=0 "
            b"nas_readiness_status=0",
            (
                f"nas_action_status={status} nas_continuity_status=4 "
                "nas_readiness_status=2"
            ).encode("ascii"),
            1,
        ).replace(b"prerequisites_ok=1", b"prerequisites_ok=0", 1).replace(
            b"imsa_status=4", b"imsa_status=2", 1
        )
        records = (
            *prefix,
            invalid,
            V26_INVALID_VOICE_DIAL_GATE,
            V29_SYSHEALTH_DONE_0,
            v29_cellular_done_invalid_marker(
                strategy, status, boundary=boundary
            ),
            qmi,
            call,
            V26_INVALID_BUFFERED_RESULT,
            V26_INVALID_WLAN0_ABSENT,
            V19_PAYLOAD_DONE,
        )
    else:
        source = v29_stream(
            strategy,
            result=fixture_result,
            boundary=result_boundary,
            slot=result_slot,
            first_tick=first_tick,
        )
        if result == "infrastructure-invalid":
            source_lines = source.splitlines()
            entry_index = next(
                index
                for index, line in enumerate(source_lines)
                if line.startswith(
                    b"nas_auto_register_continuity phase=entry "
                )
            )
            source_lines = [
                *source_lines[: entry_index + 1],
                *v19_infrastructure_final_lines(
                    RESERVE_NAS_TAIL_STRATEGY,
                    result_boundary,
                    result_slot,
                ),
                invalid,
            ]
        else:
            release = v29_nas_owner_lifetime_continuity_release(strategy)
            source = source.replace(release, invalid, 1)
            source_lines = [
                line
                for line in source.splitlines()
                if not line.startswith(b"nas_auto_register_readiness ")
            ]
        qmi = next(
            line for line in source.splitlines()
            if line.startswith(b"qmi_cellular_done ")
        ).replace(
            b"nas_owner_lifetime_status=0 ",
            f"nas_owner_lifetime_status={status} ".encode("ascii"),
            1,
        ).replace(
            b"nas_continuity_status=0 nas_readiness_status=0"
            if result in {"survived", "infrastructure-invalid"}
            else (
                f"nas_continuity_status={2 if result == 'target-disconnected' else 3} "
                "nas_readiness_status=2"
            ).encode("ascii"),
            (
                f"nas_continuity_status={1 if result == 'infrastructure-invalid' else 0} "
                "nas_readiness_status=2"
            ).encode("ascii")
            if result in {"survived", "infrastructure-invalid"}
            else (
                f"nas_continuity_status={2 if result == 'target-disconnected' else 3} "
                "nas_readiness_status=2"
            ).encode("ascii"),
            1,
        )
        call = next(
            line for line in source.splitlines()
            if line.startswith(b"qmi_call_done ")
        )
        if result in {"survived", "infrastructure-invalid"}:
            call = call.replace(
                b"nas_continuity_status=0 nas_readiness_status=0",
                (
                    f"nas_continuity_status={1 if result == 'infrastructure-invalid' else 0} "
                    "nas_readiness_status=2"
                ).encode("ascii"),
                1,
            )
        if result == "infrastructure-invalid":
            call = call.replace(b"imsa_status=4", b"imsa_status=2", 1)
        # Rebuild from the release-invalid point through the exact failure
        # wrapper so the old success wrapper cannot survive the mutation.
        invalid_index = source_lines.index(invalid)
        records = (
            *source_lines[: invalid_index + 1],
            V29_SYSHEALTH_DONE_0,
            v29_cellular_done_invalid_marker(
                strategy, status, boundary=boundary, result=result
            ),
            qmi,
            call,
            V26_INVALID_BUFFERED_RESULT,
            V26_INVALID_WLAN0_ABSENT,
            V19_PAYLOAD_DONE,
        )
    return b"\n".join(records) + b"\n" + v28_pid1_completion_tail(
        first_tick=first_tick
    )


def v29_liveness_invalid_stream(
    owner_strategy: str,
    failed_check: str = "source-ready",
    **kwargs: object,
) -> bytes:
    del owner_strategy  # The selected owner is intentionally not attempted.
    source = v26_invalid_stream(
        RESERVE_LATE_IMS_RS_STRATEGY, failed_check, **kwargs
    )
    source = source.replace(
        b"ims_link_liveness_status=1 nas_continuity_status=",
        b"ims_link_liveness_status=1 nas_owner_lifetime_status=3 "
        b"nas_continuity_status=",
    ).replace(
        b"ims_link_liveness_status=2 nas_continuity_status=",
        b"ims_link_liveness_status=2 nas_owner_lifetime_status=3 "
        b"nas_continuity_status=",
    )
    return with_v29_clean_syshealth(with_v28_pid1_completion(source))


def v29_cellular_fixed_stream(
    strategy: str,
    *,
    result: str = "survived",
    boundary: str = "final-cutoff",
    slot: int = 16,
) -> bytes:
    source = v29_stream(
        strategy, result=result, boundary=boundary, slot=slot
    )
    source = source.replace(
        V29_SYSHEALTH_DONE_0,
        V29_SYSHEALTH_RECEIVE_FAILED_0,
        1,
    )
    continuity_status = {
        "survived": 0,
        "target-disconnected": 2,
        "non-target": 3,
    }[result]
    readiness_status = 0 if result == "survived" else 2
    marker = (
        V29_CELLULAR_DONE_INVALID_MARKER_PREFIX
        + b"strategy=reserve-nas-tail-24 failed_gate=cellular-fixed "
        b"pre_window_entry_blocker=none action_state=owner-release "
        b"action_slots_completed=7 continuity_state=terminal "
        + f"continuity_result={result} ".encode("ascii")
        + (
            f"readiness_slots_completed="
            f"{2 if result == 'survived' else 0} "
        ).encode("ascii")
        +
        b"dms_success=1 imsa_pre_window_status=0 "
        b"post_general_wds_success=1 nas_action_status=0 "
        b"ims_link_liveness_status=0 nas_owner_lifetime_status=0 "
        + f"nas_continuity_status={continuity_status} ".encode("ascii")
        + f"nas_readiness_status={readiness_status} ".encode("ascii")
        +
        b"nas_serving_observation=0 nas_legacy_registration_one=0 "
        b"expected_nas_legacy_registration_one=0 "
        b"cellular_fixed_failure=syshealth"
    )
    qmi = next(
        line
        for line in source.splitlines()
        if line.startswith(b"qmi_cellular_done ")
    )
    source = source.replace(
        V27_SUCCESS_BUFFERED_RESULT,
        V26_INVALID_BUFFERED_RESULT,
        1,
    )
    return source.replace(
        qmi + b"\n",
        marker + b"\n" + qmi.replace(b"syshealth=0", b"syshealth=1", 1)
        + b"\n",
        1,
    )


def v29_continuity_invalid_release_success_stream(
    strategy: str,
    *,
    boundary: str = "final-entry",
    slot: int = 0,
) -> bytes:
    source = v29_stream(strategy).splitlines()
    entry = next(
        index
        for index, line in enumerate(source)
        if line.startswith(b"nas_auto_register_continuity phase=entry ")
    )
    qmi = next(
        line for line in source if line.startswith(b"qmi_cellular_done ")
    ).replace(
        b"nas_continuity_status=0 nas_readiness_status=0",
        b"nas_continuity_status=1 nas_readiness_status=2",
        1,
    )
    call = next(
        line for line in source if line.startswith(b"qmi_call_done ")
    ).replace(
        b"nas_continuity_status=0 nas_readiness_status=0",
        b"nas_continuity_status=1 nas_readiness_status=2",
        1,
    ).replace(b"imsa_status=4", b"imsa_status=2", 1)
    records = (
        *source[: entry + 1],
        *v19_infrastructure_final_lines(
            RESERVE_NAS_TAIL_STRATEGY, boundary, slot
        ),
        v29_nas_owner_lifetime_continuity_release(strategy),
        V29_SYSHEALTH_DONE_0,
        qmi,
        call,
        V26_INVALID_BUFFERED_RESULT,
        V26_INVALID_WLAN0_ABSENT,
        V19_PAYLOAD_DONE,
    )
    return b"\n".join(records) + b"\n" + v28_pid1_completion_tail()


def v29_readiness_invalid_stream(
    strategy: str, marker: bytes, *, completed_slots: int
) -> bytes:
    """Render a v29 success prefix through release, then readiness failure."""
    lines = v29_stream(strategy).splitlines()
    release = next(
        index
        for index, line in enumerate(lines)
        if line.startswith(b"nas_owner_lifetime phase=continuity-release ")
    )
    readiness = [
        line
        for line in lines
        if line.startswith(b"nas_auto_register_readiness phase=slot ")
    ]
    return b"\n".join(
        (*lines[: release + 1], *readiness[:completed_slots], marker)
    ) + b"\n"


def v26_ims_link_liveness_invalid(
    strategy: str,
    failed_check: str,
    *,
    action_origin_offset_ms: int = 40000,
    boundary: str | None = None,
    stage: str = "default",
) -> bytes:
    reason = {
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
    }[failed_check]
    prepare = (boundary == "prepare") if boundary is not None else failed_check in {
        "internal-contract", "action-origin", "interface-ready",
        "source-ready", "socket-ready", "packet-ready",
    }
    progress = (
        (5, 5, 0, 0, 0, 6, 8, 3)
        if prepare else (5, 5, 17, 4, 10, 23, 8, 3)
    )
    if failed_check == "action-origin":
        action_origin_offset_ms = 0
        ready = (0, 0, 0, 0, 0, 0, 0, 0, 0)
    elif failed_check == "internal-contract" and prepare:
        ready = (0, 0, 0, 0, 0, 0, 0, 0, 0)
    elif failed_check == "interface-ready":
        ready = (0, 0, 0, 0, 0, 0, 0, 0, 0)
    elif failed_check == "source-ready":
        ready = (0, 1, 0, 0, 0, 0, 0, 0, 0)
    elif failed_check == "socket-ready":
        ready = (0, 1, 1, 0, 0, 0, 0, 0, 0)
    elif failed_check == "packet-ready":
        ready = (0, 1, 1, 1, 0, 0, 0, 0, 0)
    elif failed_check in {
        "interface-revalidate", "source-revalidate",
        "entry-wds-drain", "entry-wds-continuity",
    }:
        ready = (0, 1, 1, 1, 1, 0, 0, 0, 0)
    elif failed_check == "action-deadline":
        if stage == "post-action":
            contract = IMS_LINK_LIVENESS_STRATEGIES[strategy]
            ready = (
                0, 1, 1, 1, 1, 1, contract["reserve"], contract["send"],
                contract["send_successes"],
            )
        elif stage == "post-drain":
            ready = (0, 1, 1, 1, 1, 1, 0, 0, 0)
        else:
            ready = (0, 1, 1, 1, 1, 0, 0, 0, 0)
    elif failed_check in {"packet-reserve", "packet-send"}:
        ready = (0, 1, 1, 1, 1, 1, 0, 0, 0)
    elif failed_check == "terminal-progress":
        contract = IMS_LINK_LIVENESS_STRATEGIES[strategy]
        ready = {
            "default": (0, 1, 1, 1, 1, 0, 0, 0, 0),
            "post-drain": (0, 1, 1, 1, 1, 1, 0, 0, 0),
            "closed": (
                1, 1, 1, 1, 1, 1, contract["reserve"], contract["send"],
                contract["send_successes"],
            ),
        }[stage]
    else:
        contract = IMS_LINK_LIVENESS_STRATEGIES[strategy]
        ready = (
            1, 1, 1, 1, 1, 1, contract["reserve"], contract["send"],
            contract["send_successes"],
        )
    status = 2 if failed_check == "entry-wds-continuity" else 1
    return (
        "ims_link_liveness phase=invalid "
        f"strategy={strategy} slot={-1 if prepare else 4} "
        f"boundary={'prepare' if prepare else 'slot-idle'} "
        f"reason={reason} failed_check={failed_check} "
        f"liveness_status={status} nas_requests_sent={progress[0]} "
        f"nas_responses={progress[1]} nas_transactions_reserved={progress[2]} "
        f"nas_slots_completed={progress[3]} nas_drain_checkpoints={progress[4]} "
        f"nas_next_transaction={progress[5]} "
        f"ims_wds_next_transaction={progress[6]} "
        f"imsa_next_transaction={progress[7]} "
        "first_connected_age_ms=110000 "
        f"action_origin_offset_ms={action_origin_offset_ms} "
        "action_deadline_ms=100 "
        f"deadline_met={ready[0]} interface_ready={ready[1]} "
        f"source_ready={ready[2]} socket_ready={ready[3]} "
        f"packet_ready={ready[4]} entry_wds_drains={ready[5]} "
        f"packet_reserved={ready[6]} packet_sent={ready[7]} "
        f"send_successes={ready[8]}"
    ).encode("ascii")


def v26_ims_link_liveness_wds_invalid(*, semantic: bool) -> bytes:
    if semantic:
        state = (
            "status=disconnected reconfiguration=0 wrong_family=0 "
            "recovered=0 current_connected=0 malformed=0 drain=0 "
            "cause_shape=both basic_end=other verbose_type=cm "
            "verbose_end=other bearer_age_5s_bucket=22"
        )
    else:
        state = (
            "status=connected reconfiguration=0 wrong_family=0 "
            "recovered=0 current_connected=1 malformed=0 drain=1 "
            "cause_shape=none basic_end=absent verbose_type=absent "
            "verbose_end=absent bearer_age_5s_bucket=absent"
        )
    return (
        "ims_wds result=connection-continuity-invalid "
        "phase=nas-auto-register-liveness attempt=4 boundary=slot-idle "
        f"{state} final_age_3s_bucket=absent"
    ).encode("ascii")


def v26_cellular_done_invalid_marker(
    liveness_status: int, *, boundary: str
) -> bytes:
    action_state, slots = {
        "prepare": ("liveness-prepare", 0),
        "slot-idle": ("liveness-slot4", 4),
    }[boundary]
    return (
        V26_CELLULAR_DONE_INVALID_MARKER_PREFIX
        + (
            "strategy=reserve-nas-tail-24 failed_gate=ims-link-liveness "
            f"pre_window_entry_blocker=none action_state={action_state} "
            f"action_slots_completed={slots} continuity_state=before-entry "
            "continuity_result=absent readiness_slots_completed=0 "
            "dms_success=1 imsa_pre_window_status=0 "
            "post_general_wds_success=1 "
            f"nas_action_status={liveness_status} "
            f"ims_link_liveness_status={liveness_status} "
            "nas_continuity_status=4 nas_readiness_status=2 "
            "nas_serving_observation=0 nas_legacy_registration_one=0 "
            "expected_nas_legacy_registration_one=0 "
            "cellular_fixed_failure=none"
        ).encode("ascii")
    )


def v26_invalid_stream(
    strategy: str,
    failed_check: str,
    *,
    boundary: str | None = None,
    stage: str = "default",
    action_origin_offset_ms: int = 40000,
) -> bytes:
    clean = v19_stream(RESERVE_NAS_TAIL_STRATEGY).splitlines()
    invalid = v26_ims_link_liveness_invalid(
        strategy, failed_check,
        boundary=boundary,
        stage=stage,
        action_origin_offset_ms=action_origin_offset_ms,
    )
    invalid_fields = {
        piece.split(b"=", 1)[0]: piece.split(b"=", 1)[1]
        for piece in invalid.split(b" ")
        if b"=" in piece
    }
    boundary = invalid_fields[b"boundary"].decode("ascii")
    status = int(invalid_fields[b"liveness_status"])
    slot4 = next(
        index for index, line in enumerate(clean)
        if line.startswith(
            b"nas_auto_register phase=slot "
            b"strategy=reserve-nas-tail-24 slot=4 "
        )
    )
    entry = next(
        index for index, line in enumerate(clean)
        if line.startswith(b"nas_auto_register phase=entry ")
    )
    prefix = clean[: entry + 1] if boundary == "prepare" else clean[:slot4]
    cellular = next(
        line for line in clean if line.startswith(b"qmi_cellular_done ")
    )
    cellular = cellular.replace(
        b"nas_action_status=0 nas_continuity_status=0 nas_readiness_status=0",
        (
            f"nas_action_status={status} ims_link_liveness_status={status} "
            "nas_continuity_status=4 nas_readiness_status=2"
        ).encode("ascii"),
        1,
    )
    call = next(line for line in clean if line.startswith(b"qmi_call_done "))
    call = call.replace(
        b"nas_action_status=0 nas_continuity_status=0 nas_readiness_status=0",
        (
            f"nas_action_status={status} nas_continuity_status=4 "
            "nas_readiness_status=2"
        ).encode("ascii"),
        1,
    ).replace(b"imsa_status=4", b"imsa_status=2", 1)
    wds = (
        (v26_ims_link_liveness_wds_invalid(
            semantic=failed_check == "entry-wds-continuity"
        ),)
        if failed_check in {"entry-wds-drain", "entry-wds-continuity"}
        else ()
    )
    return b"\n".join(
        (
            *prefix,
            *wds,
            invalid,
            V26_INVALID_VOICE_DIAL_GATE,
            v26_cellular_done_invalid_marker(status, boundary=boundary),
            cellular,
            call,
            V26_INVALID_BUFFERED_RESULT,
            V26_INVALID_WLAN0_ABSENT,
            V26_PAYLOAD_DONE,
        )
    ) + b"\n"


def v26_pre_failure_stream(*, dms: int, pre_status: int, wds: int) -> bytes:
    source = v19_no_action_stream(
        RESERVE_NAS_TAIL_STRATEGY,
        dms=dms,
        pre_status=pre_status,
        wds=wds,
    )
    return source.replace(
        b"nas_action_status=3 nas_continuity_status=4",
        b"nas_action_status=3 ims_link_liveness_status=3 "
        b"nas_continuity_status=4",
        2,
    )


def v26_cellular_fixed_stream(strategy: str) -> bytes:
    source = v22_terminal_cellular_fixed_stream(
        RESERVE_NAS_TAIL_STRATEGY,
        result="survived",
        boundary="final-cutoff",
        slot=16,
    )
    slot4 = next(
        line for line in source.splitlines()
        if line.startswith(
            b"nas_auto_register phase=slot "
            b"strategy=reserve-nas-tail-24 slot=4 "
        )
    )
    source = source.replace(
        slot4 + b"\n",
        v26_ims_link_liveness_terminal(strategy) + b"\n" + slot4 + b"\n",
        1,
    )
    return source.replace(
        b"nas_action_status=0 nas_continuity_status=",
        b"nas_action_status=0 ims_link_liveness_status=0 "
        b"nas_continuity_status=",
        2,
    )


def reduced_v19(source: bytes, strategy: str) -> dict[str, int]:
    output = reduce_v19_stream(
        BytesIO(source), V19_EXPERIMENT, strategy, V19_HOST_REDUCTION_CONTRACT
    )
    return {
        key: int(value)
        for key, value in (
            line.split("=", 1) for line in output.decode("ascii").splitlines()
        )
    }


def v19_replace_done_fields(
    source: bytes,
    *,
    cellular: dict[str, int] | None = None,
    call: dict[str, int] | None = None,
) -> bytes:
    """Replace named integers without weakening the ordered record grammar."""
    replacements = {
        b"qmi_cellular_done ": cellular or {},
        b"qmi_call_done ": call or {},
    }
    seen = {prefix: 0 for prefix in replacements}
    lines: list[bytes] = []
    for line in source.splitlines():
        for prefix, fields in replacements.items():
            if not line.startswith(prefix):
                continue
            seen[prefix] += 1
            pieces = line.split(b" ")
            available = {
                piece.split(b"=", 1)[0].decode("ascii")
                for piece in pieces[1:]
                if b"=" in piece
            }
            if not set(fields).issubset(available):
                raise AssertionError("requested done field is absent")
            pieces = [
                (
                    f"{key}={fields[key]}".encode("ascii")
                    if key in fields
                    else piece
                )
                for piece in pieces
                for key in [
                    piece.split(b"=", 1)[0].decode("ascii")
                    if b"=" in piece
                    else ""
                ]
            ]
            line = b" ".join(pieces)
            break
        lines.append(line)
    for prefix, fields in replacements.items():
        if fields and seen[prefix] != 1:
            raise AssertionError("test stream must contain one done record")
    return b"\n".join(lines) + b"\n"


def v19_replace_done_raw_decimal(
    source: bytes, prefix: bytes, key: str, raw: bytes
) -> bytes:
    """Replace one done integer with an intentionally unparsed spelling."""
    seen = 0
    expected = key.encode("ascii") + b"="
    lines: list[bytes] = []
    for line in source.splitlines():
        if line.startswith(prefix):
            pieces = line.split(b" ")
            matches = [
                index
                for index, piece in enumerate(pieces)
                if piece.startswith(expected)
            ]
            if len(matches) != 1:
                raise AssertionError("requested done field is not unique")
            pieces[matches[0]] = expected + raw
            line = b" ".join(pieces)
            seen += 1
        lines.append(line)
    if seen != 1:
        raise AssertionError("test stream must contain one done record")
    return b"\n".join(lines) + b"\n"


def v22_cellular_done_invalid_marker(
    strategy: str,
    failed_gate: str,
    *,
    result: str = "absent",
    legacy_one: int = 0,
    pre_window_entry_blocker: str | None = None,
) -> bytes:
    if failed_gate in {"dms", "pre-window", "post-general-wds"}:
        dms_success, pre_status, wds_success = {
            "dms": (0, 3, 0),
            "pre-window": (1, 3, 0),
            "post-general-wds": (1, 0, 0),
        }[failed_gate]
        values = (
            "before-prefix", 0, "before-entry", "absent", 0,
            dms_success, pre_status, wds_success, 3, 4, 2, 1, 0, 0,
            "none",
        )
    elif failed_gate == "cellular-fixed":
        continuity_status, readiness_status = {
            "survived": (0, 0),
            "target-disconnected": (2, 2),
            "non-target": (3, 2),
        }[result]
        values = (
            "cutoff", 7, "terminal", result,
            2 if result == "survived" else 0,
            1, 0, 1, 0, continuity_status, readiness_status, 0,
            legacy_one, legacy_one, "syshealth",
        )
    else:
        raise AssertionError("test gate is not closed")
    if pre_window_entry_blocker is None:
        pre_window_entry_blocker = {
            "dms": "not-reached",
            "pre-window": "ims-wds-prefix",
            "post-general-wds": "none",
            "cellular-fixed": "none",
        }[failed_gate]
    return (
        V25_CELLULAR_DONE_INVALID_MARKER_PREFIX
        + (
            f"strategy={strategy} failed_gate={failed_gate} "
            f"pre_window_entry_blocker={pre_window_entry_blocker} "
            "action_state={} action_slots_completed={} "
            "continuity_state={} continuity_result={} "
            "readiness_slots_completed={} dms_success={} "
            "imsa_pre_window_status={} post_general_wds_success={} "
            "nas_action_status={} nas_continuity_status={} "
            "nas_readiness_status={} nas_serving_observation={} "
            "nas_legacy_registration_one={} "
            "expected_nas_legacy_registration_one={} "
            "cellular_fixed_failure={}"
        ).format(*values).encode("ascii")
    )


def v23_cellular_done_invalid_marker(
    strategy: str,
    failed_gate: str,
    *,
    result: str = "absent",
    legacy_one: int = 0,
) -> bytes:
    """Build the sealed 17-field v23/v24 marker for rejection tests."""
    marker = v22_cellular_done_invalid_marker(
        strategy,
        failed_gate,
        result=result,
        legacy_one=legacy_one,
    )
    token = next(
        piece
        for piece in marker.split(b" ")
        if piece.startswith(b"pre_window_entry_blocker=")
    )
    return marker.replace(token + b" ", b"", 1)


def v22_insert_cellular_done_marker(source: bytes, marker: bytes) -> bytes:
    cellular = next(
        line
        for line in source.splitlines()
        if line.startswith(b"qmi_cellular_done ")
    )
    return source.replace(cellular + b"\n", marker + b"\n" + cellular + b"\n", 1)


def v22_replace_marker_field(source: bytes, name: str, value: str) -> bytes:
    prefix = name.encode("ascii") + b"="
    lines: list[bytes] = []
    replaced = 0
    for line in source.splitlines():
        if line.startswith(V22_CELLULAR_DONE_INVALID_MARKER_PREFIX):
            pieces = line.split(b" ")
            matches = [
                index
                for index, piece in enumerate(pieces)
                if piece.startswith(prefix)
            ]
            if len(matches) != 1:
                raise AssertionError("marker test field is not unique")
            pieces[matches[0]] = prefix + value.encode("ascii")
            line = b" ".join(pieces)
            replaced += 1
        lines.append(line)
    if replaced != 1:
        raise AssertionError("test stream must contain one producer marker")
    return b"\n".join(lines) + b"\n"


def replace_single_record_field(
    source: bytes, record_prefix: bytes, name: str, value: str
) -> bytes:
    prefix = name.encode("ascii") + b"="
    lines: list[bytes] = []
    replaced = 0
    for line in source.splitlines():
        if line.startswith(record_prefix):
            pieces = line.split(b" ")
            matches = [
                index for index, piece in enumerate(pieces)
                if piece.startswith(prefix)
            ]
            if len(matches) != 1:
                raise AssertionError("record test field is not unique")
            pieces[matches[0]] = prefix + value.encode("ascii")
            line = b" ".join(pieces)
            replaced += 1
        lines.append(line)
    if replaced != 1:
        raise AssertionError("test stream must contain one selected record")
    return b"\n".join(lines) + b"\n"


def v22_terminal_cellular_fixed_stream(
    strategy: str,
    *,
    result: str,
    boundary: str,
    slot: int,
    legacy_one_from_slot: int | None = None,
) -> bytes:
    legacy_one = int(legacy_one_from_slot is not None)
    source = v19_replace_done_fields(
        v19_stream(
            strategy,
            result=result,
            boundary=boundary,
            slot=slot,
            legacy_one_from_slot=legacy_one_from_slot,
        ),
        cellular={"syshealth": 1},
    )
    return v22_insert_cellular_done_marker(
        source,
        v22_cellular_done_invalid_marker(
            strategy,
            "cellular-fixed",
            result=result,
            legacy_one=legacy_one,
        ),
    )


def v19_no_action_stream(
    strategy: str,
    *,
    dms: int = 0,
    pre_status: int = 0,
    wds: int = 0,
) -> bytes:
    """Build an exact public no-action done pair from producer defaults."""
    clean = v19_stream(strategy).splitlines()
    done = [
        line
        for line in clean
        if line.startswith(b"qmi_cellular_done ")
        or line.startswith(b"qmi_call_done ")
        or line.startswith(b"EXPOSE payload event=payload_done ")
    ]
    if pre_status == 3:
        lines = [*BEGIN_MODE.rstrip(b"\n").splitlines(), *nas_bootstrap_lines(), *done]
    else:
        lines = [
            line
            for line in clean
            if not line.startswith(b"nas_auto_register")
            and not line.startswith(b"ims_final_observation ")
        ]
    source = b"\n".join(lines) + b"\n"
    failed_chain = {
        "dsd_secondary_rebind": 1,
        "admin_wds": 1,
        "dsd_primary_rebind": 1,
        "dsd_ims": 1,
        "ims_control": 1,
        "ims_qos": 1,
        "ims_wds": 1,
        "ims_link_observer": 1,
        "wds_policy": 1,
        "dfs_policy": 1,
    } if pre_status == 3 else {}
    source = v19_replace_done_fields(
        source,
        cellular={
            "dms": dms,
            "ipa_filter": int(pre_status == 3),
            "nas_action_status": 3,
            "nas_continuity_status": 4,
            "nas_readiness_status": 2,
            "nas_serving_observation": 1,
            "nas_legacy_registration_one": 0,
            "wds": wds,
        },
        call={
            **failed_chain,
            "imsa_pre_window_status": pre_status,
            "nas_action_status": 3,
            "nas_continuity_status": 4,
            "nas_readiness_status": 2,
            "imsa_status": 2,
        },
    )
    failed_gate = (
        "dms"
        if dms != 0
        else ("pre-window" if pre_status == 3 else "post-general-wds")
    )
    return v22_insert_cellular_done_marker(
        source, v22_cellular_done_invalid_marker(strategy, failed_gate)
    )


def v19_action_invalid_marker(
    strategy: str,
    *,
    slot: int,
    boundary: str,
    reason: str,
    failed_check: str,
    status: int = 1,
    sent: int = 0,
    responses: int = 0,
    reserved: int = 0,
    completed: int = 0,
    drains: int = 0,
    indications: int = 0,
    legacy_one: int = 0,
    transaction: int = 1,
    owner_closed: int = 1,
    wds_drains: int = 0,
    imsa_drains: int = 0,
) -> bytes:
    return (
        "nas_auto_register phase=invalid "
        f"strategy={strategy} slot={slot} boundary={boundary} "
        f"reason={reason} failed_check={failed_check} "
        f"action_window_status={status} nas_requests_sent={sent} "
        f"nas_responses={responses} nas_transactions_reserved={reserved} "
        f"nas_slots_completed={completed} nas_drain_checkpoints={drains} "
        f"nas_indications_consumed={indications} "
        f"nas_legacy_registration_one={legacy_one} "
        f"nas_next_transaction={transaction} owner_closed={owner_closed} "
        f"ims_wds_drains={wds_drains} "
        f"imsa_drain_checkpoints={imsa_drains} "
        "ims_wds_next_transaction=8 imsa_next_transaction=3"
    ).encode("ascii")


def v19_action_invalid_stream(
    strategy: str,
    marker: bytes,
    *,
    action_records: int = 0,
    entry_wds: bytes | None = None,
    indication_counts: tuple[int, ...] = (0, 0, 0, 0, 0, 0, 0, 0, 0),
) -> bytes:
    clean = v19_stream(strategy).splitlines()
    first_action = next(
        index
        for index, line in enumerate(clean)
        if line.startswith(b"nas_auto_register phase=prefix-terminal ")
    )
    lines = [
        *clean[:first_action],
        *v19_action_lines(
            strategy, indication_counts=indication_counts
        )[:action_records],
    ]
    if entry_wds is not None:
        lines.append(entry_wds)
    lines.append(marker)
    return b"\n".join(lines) + b"\n"


def v19_infrastructure_final_lines(
    strategy: str, boundary: str, slot: int
) -> list[bytes]:
    final = v17_final_lines(QUIET_PRE_STRATEGY)
    if boundary == "final-entry":
        prefix: list[bytes] = []
        attempt, old_boundary, slots, drains = -1, "entry", 0, 0
        raw_drains, reason = 0, "wds-drain"
    elif boundary == "slot-start":
        prefix = final[: 1 + 2 * slot]
        attempt, old_boundary, slots, drains = slot, boundary, slot, 2 * slot
        raw_drains = 1 if slot == 0 else drains
        reason = "imsa-drain" if slot == 0 else "wds-drain"
    elif boundary == "slot-post-subslots":
        prefix = final[: 2 + 2 * slot]
        attempt, old_boundary, slots, drains = slot, boundary, slot, 2 * slot + 1
        raw_drains, reason = drains, "wds-drain"
    elif boundary == "final-cutoff":
        prefix = final[:-1]
        attempt, old_boundary, slots, drains = 16, "window-end", 16, 32
        raw_drains, reason = drains, "wds-drain"
    else:
        raise AssertionError("v19 infrastructure boundary is not closed")
    invalid = v17_final_invalid(
        QUIET_PRE_STRATEGY,
        failed_check="none",
        ims_wds_next_transaction=8,
        reason=reason,
        slot=attempt,
        boundary=old_boundary,
        status=1,
        slots_completed=slots,
        wds_drains=raw_drains,
        final_age_3s_bucket="absent",
    )
    terminal = (
        "nas_auto_register_continuity phase=invalid "
        f"strategy={strategy} boundary={boundary} "
        "result=infrastructure-invalid continuity_status=1 "
        f"final_slots_completed={slots} final_wds_drains={drains} "
        "status=connected reconfiguration=0 wrong_family=0 recovered=0 "
        f"current_connected=1 malformed=0 drain={int(reason == 'wds-drain')} "
        "cause_shape=none basic_end=absent verbose_type=absent "
        "verbose_end=absent "
        "bearer_age_5s_bucket=absent final_age_3s_bucket=absent "
        "nas_next_transaction=31 ims_wds_next_transaction=8 "
        "imsa_next_transaction=3"
    ).encode("ascii")
    return [*prefix, invalid, terminal]


def v19_continuity_invalid_stream(
    strategy: str, boundary: str, slot: int
) -> bytes:
    clean = v19_stream(strategy).splitlines()
    entry = next(
        index
        for index, line in enumerate(clean)
        if line.startswith(b"nas_auto_register_continuity phase=entry ")
    )
    return b"\n".join(
        (
            *clean[: entry + 1],
            *v19_infrastructure_final_lines(strategy, boundary, slot),
        )
    ) + b"\n"


def v19_combined_wds_drain_invalid_stream(
    strategy: str,
    boundary: str,
    slot: int,
    *,
    infrastructure: str = "drain",
) -> bytes:
    """One semantic WDS transition followed by a dominant drain failure."""
    if infrastructure not in {"drain", "malformed"}:
        raise AssertionError("combined WDS infrastructure class is not closed")
    clean = v19_stream(strategy).splitlines()
    entry = next(
        index
        for index, line in enumerate(clean)
        if line.startswith(b"nas_auto_register_continuity phase=entry ")
    )
    final = v19_semantic_final_lines(
        strategy, "target-disconnected", boundary, slot
    )
    wds_index = next(
        index
        for index, line in enumerate(final)
        if line.startswith(
            b"ims_wds result=connection-continuity-invalid "
        )
    )
    invalid_index = wds_index + 1
    terminal_index = wds_index + 2
    wds_infrastructure = {
        "drain": b"malformed=0 drain=1",
        "malformed": b"malformed=1 drain=0",
    }[infrastructure]
    terminal_infrastructure = {
        "drain": b"malformed=0 drain=1",
        "malformed": b"malformed=1 drain=1",
    }[infrastructure]
    final[wds_index] = final[wds_index].replace(
        b"malformed=0 drain=0", wds_infrastructure, 1
    )
    final[invalid_index] = final[invalid_index].replace(
        b"reason=wds-continuity", b"reason=wds-drain", 1
    ).replace(b"final_window_status=2", b"final_window_status=1", 1)
    final[terminal_index] = final[terminal_index].replace(
        b"phase=terminal", b"phase=invalid", 1
    ).replace(
        b"result=target-disconnected continuity_status=2",
        b"result=infrastructure-invalid continuity_status=1",
        1,
    ).replace(
        b"malformed=0 drain=0", terminal_infrastructure, 1
    )
    return b"\n".join((*clean[: entry + 1], *final)) + b"\n"


def v19_readiness_invalid_stream(
    strategy: str, marker: bytes, *, completed_slots: int
) -> bytes:
    clean = v19_stream(strategy).splitlines()
    terminal = next(
        index
        for index, line in enumerate(clean)
        if line.startswith(b"nas_auto_register_continuity phase=terminal ")
    )
    readiness = [
        line
        for line in clean
        if line.startswith(b"nas_auto_register_readiness phase=slot ")
    ]
    return b"\n".join(
        (*clean[: terminal + 1], *readiness[:completed_slots], marker)
    ) + b"\n"


def v19_readiness_invalid_marker(
    strategy: str,
    *,
    slot: int,
    boundary: str,
    reason: str,
    failed_check: str,
    completed: int,
    registration_requests: int,
    voice_requests: int,
    responses: int,
    registration_ready: int,
    voice_ready: int,
    transaction: int,
) -> bytes:
    return (
        "nas_auto_register_readiness phase=invalid "
        f"strategy={strategy} slot={slot} boundary={boundary} "
        f"reason={reason} failed_check={failed_check} readiness_status=1 "
        f"slots_completed={completed} "
        f"registration_requests={registration_requests} "
        f"voice_requests={voice_requests} response_successes={responses} "
        f"registration_ready={registration_ready} "
        f"voice_ready_wwan={voice_ready} imsa_next_transaction={transaction}"
    ).encode("ascii")


class NativeImsReducerV19Test(unittest.TestCase):
    def assert_v19_error(
        self, source: bytes, strategy: str, code: ErrorCode
    ) -> ReduceError:
        with self.assertRaises(ReduceError) as raised:
            reduce_v19_stream(
                BytesIO(source),
                V19_EXPERIMENT,
                strategy,
                V19_HOST_REDUCTION_CONTRACT,
            )
        self.assertEqual(raised.exception.code, code)
        return raised.exception

    def assert_v26_error(
        self, source: bytes, strategy: str, code: ErrorCode
    ) -> ReduceError:
        with self.assertRaises(ReduceError) as raised:
            _reduce_v26_stream(
                BytesIO(source),
                V26_EXPERIMENT,
                RESERVE_NAS_TAIL_STRATEGY,
                strategy,
                V19_HOST_REDUCTION_CONTRACT,
                CELLULAR_DONE_INVALID_PROJECTION,
                IMS_LINK_LIVENESS_PROJECTION,
            )
        self.assertEqual(raised.exception.code, code)
        return raised.exception

    def assert_v27_error(
        self, source: bytes, strategy: str, code: ErrorCode
    ) -> ReduceError:
        with self.assertRaises(ReduceError) as raised:
            _reduce_v27_stream(
                BytesIO(source),
                V26_EXPERIMENT,
                RESERVE_NAS_TAIL_STRATEGY,
                strategy,
                V19_HOST_REDUCTION_CONTRACT,
                CELLULAR_DONE_INVALID_PROJECTION,
                IMS_LINK_LIVENESS_PROJECTION,
                NAS_AUTO_REGISTER_ORDER_PROJECTION,
            )
        self.assertEqual(raised.exception.code, code)
        return raised.exception

    def assert_v28_error(
        self, source: bytes, strategy: str, code: ErrorCode
    ) -> ReduceError:
        with self.assertRaises(ReduceError) as raised:
            _reduce_v28_stream(
                BytesIO(source),
                V26_EXPERIMENT,
                RESERVE_NAS_TAIL_STRATEGY,
                strategy,
                V19_HOST_REDUCTION_CONTRACT,
                CELLULAR_DONE_INVALID_PROJECTION,
                IMS_LINK_LIVENESS_PROJECTION,
                NAS_AUTO_REGISTER_ORDER_PROJECTION,
                STAGE0_PAYLOAD_COMPLETION_PROJECTION,
            )
        self.assertEqual(raised.exception.code, code)
        return raised.exception

    def assert_v28_completion_error(
        self,
        source: bytes,
        strategy: str,
        checkpoint: str,
        reason: str,
    ) -> Stage0PayloadCompletionError:
        error = self.assert_v28_error(
            source, strategy, ErrorCode.STAGE0_PAYLOAD_COMPLETION_INVALID
        )
        self.assertIsInstance(error, Stage0PayloadCompletionError)
        self.assertEqual(
            error.detail, f"checkpoint={checkpoint} reason={reason}"
        )
        self.assertNotIn("pid", error.detail)
        self.assertNotIn("elapsed", error.detail)
        self.assertNotIn("entries", error.detail)
        self.assertNotIn("tick=", error.detail)
        return error

    def assert_v29_error(
        self, source: bytes, strategy: str, code: ErrorCode
    ) -> ReduceError:
        with self.assertRaises(ReduceError) as raised:
            reduce_v29_stream(
                BytesIO(source),
                V29_EXPERIMENT,
                RESERVE_NAS_TAIL_STRATEGY,
                RESERVE_LATE_IMS_RS_STRATEGY,
                strategy,
                V19_HOST_REDUCTION_CONTRACT,
                V29_CELLULAR_DONE_INVALID_PROJECTION,
                IMS_LINK_LIVENESS_PROJECTION,
                NAS_AUTO_REGISTER_ORDER_PROJECTION,
                STAGE0_PAYLOAD_COMPLETION_PROJECTION,
                NAS_OWNER_LIFETIME_PROJECTION,
            )
        self.assertEqual(raised.exception.code, code)
        return raised.exception

    def assert_v29_owner_invalid(
        self,
        source: bytes,
        strategy: str,
        boundary: str,
        reason: str,
        failed_check: str,
    ) -> NasOwnerLifetimeError:
        error = self.assert_v29_error(
            source, strategy, ErrorCode.NAS_OWNER_LIFETIME_INVALID
        )
        self.assertIsInstance(error, NasOwnerLifetimeError)
        self.assertEqual(
            error.detail,
            f"boundary={boundary} reason={reason} "
            f"failed_check={failed_check}",
        )
        self.assertEqual(
            tuple(
                token.split("=", 1)[0]
                for token in error.detail.split()
            ),
            NAS_OWNER_LIFETIME_INVALID_DETAIL_FIELDS,
        )
        for private in (
            "status=", "slot=", "requests", "responses", "reserved",
            "drains", "transaction", "age_ms=", "deadline_ms=", "closed",
            "retained", "released", "close_calls", "fd", "errno",
        ):
            self.assertNotIn(private, error.detail)
        return error

    def assert_v30_error(
        self, source: bytes, strategy: str, code: ErrorCode
    ) -> ReduceError:
        with self.assertRaises(ReduceError) as raised:
            reduce_v30_stream(
                BytesIO(source),
                V30_EXPERIMENT,
                RESERVE_NAS_TAIL_STRATEGY,
                RESERVE_LATE_IMS_RS_STRATEGY,
                CLOSE_NAS_OWNER_AT_CUTOFF_STRATEGY,
                strategy,
                V19_HOST_REDUCTION_CONTRACT,
                V30_CELLULAR_DONE_INVALID_PROJECTION,
                IMS_LINK_LIVENESS_PROJECTION,
                NAS_AUTO_REGISTER_ORDER_PROJECTION,
                STAGE0_PAYLOAD_COMPLETION_PROJECTION,
                NAS_OWNER_LIFETIME_PROJECTION,
                IMS_WDS_SECOND_START_PROJECTION,
            )
        self.assertEqual(raised.exception.code, code)
        return raised.exception

    def assert_v31_error(
        self, source: bytes, strategy: str, code: ErrorCode
    ) -> ReduceError:
        with self.assertRaises(ReduceError) as raised:
            reduce_v31_stream(
                BytesIO(source),
                V30_EXPERIMENT,
                RESERVE_NAS_TAIL_STRATEGY,
                RESERVE_LATE_IMS_RS_STRATEGY,
                CLOSE_NAS_OWNER_AT_CUTOFF_STRATEGY,
                strategy,
                V19_HOST_REDUCTION_CONTRACT,
                V30_CELLULAR_DONE_INVALID_PROJECTION,
                IMS_LINK_LIVENESS_PROJECTION,
                NAS_AUTO_REGISTER_ORDER_PROJECTION,
                STAGE0_PAYLOAD_COMPLETION_PROJECTION,
                NAS_OWNER_LIFETIME_PROJECTION,
                IMS_WDS_SECOND_START_PROJECTION,
                IMS_WDS_SECOND_START_ORDER_PROJECTION,
            )
        self.assertEqual(raised.exception.code, code)
        return raised.exception

    def assert_v31_second_start_order(
        self,
        source: bytes,
        strategy: str,
        checkpoint: str,
        subordinate_code: str,
    ) -> ImsWdsSecondStartOrderError:
        error = self.assert_v31_error(
            source, strategy, ErrorCode.IMS_WDS_SECOND_START_ORDER
        )
        self.assertIsInstance(error, ImsWdsSecondStartOrderError)
        self.assertEqual(
            error.detail,
            f"checkpoint={checkpoint} subordinate_code={subordinate_code}",
        )
        self.assertEqual(
            tuple(token.split("=", 1)[0] for token in error.detail.split()),
            V31_IMS_WDS_SECOND_START_ORDER_DETAIL_FIELDS,
        )
        for private in (
            "status=", "slot=", "requests", "responses", "reserved",
            "drains", "transaction", "offset", "accepted",
            "errno", "packet", "handle", "raw", "timestamp", "pid",
        ):
            self.assertNotIn(private, error.detail)
        return error

    def assert_v32_error(
        self, source: bytes, strategy: str, code: ErrorCode
    ) -> ReduceError:
        with self.assertRaises(ReduceError) as raised:
            reduce_v32_stream(
                BytesIO(source),
                V30_EXPERIMENT,
                RESERVE_NAS_TAIL_STRATEGY,
                RESERVE_LATE_IMS_RS_STRATEGY,
                CLOSE_NAS_OWNER_AT_CUTOFF_STRATEGY,
                strategy,
                V19_HOST_REDUCTION_CONTRACT,
                V30_CELLULAR_DONE_INVALID_PROJECTION,
                IMS_LINK_LIVENESS_PROJECTION,
                NAS_AUTO_REGISTER_ORDER_PROJECTION,
                STAGE0_PAYLOAD_COMPLETION_PROJECTION,
                NAS_OWNER_LIFETIME_PROJECTION,
                IMS_WDS_SECOND_START_PROJECTION,
                IMS_WDS_SECOND_START_ORDER_PROJECTION,
                POST_QMI_WLAN0_OPTIONAL_STAT_PROJECTION,
            )
        self.assertEqual(raised.exception.code, code)
        return raised.exception

    def assert_v32_second_start_invalid(
        self,
        source: bytes,
        strategy: str,
        boundary: str,
        reason: str,
        failed_check: str,
    ) -> ImsWdsSecondStartError:
        error = self.assert_v32_error(
            source, strategy, ErrorCode.IMS_WDS_SECOND_START_INVALID
        )
        self.assertIsInstance(error, ImsWdsSecondStartError)
        self.assertEqual(
            error.detail,
            f"boundary={boundary} reason={reason} "
            f"failed_check={failed_check}",
        )
        self.assertEqual(
            tuple(token.split("=", 1)[0] for token in error.detail.split()),
            IMS_WDS_SECOND_START_INVALID_DETAIL_FIELDS,
        )
        for private in (
            "wlan0", "payload_stat", "mode", "dir=", "reg=", "blk=",
            "size=", "path=", "status=", "handle=", "raw", "errno",
        ):
            self.assertNotIn(private, error.detail)
        return error

    def assert_v32_second_start_order(
        self,
        source: bytes,
        strategy: str,
        checkpoint: str,
        subordinate_code: str,
    ) -> ImsWdsSecondStartOrderError:
        error = self.assert_v32_error(
            source, strategy, ErrorCode.IMS_WDS_SECOND_START_ORDER
        )
        self.assertIsInstance(error, ImsWdsSecondStartOrderError)
        self.assertEqual(
            error.detail,
            f"checkpoint={checkpoint} subordinate_code={subordinate_code}",
        )
        return error

    def assert_v33_error(
        self, source: bytes, strategy: str, code: ErrorCode
    ) -> ReduceError:
        with self.assertRaises(ReduceError) as raised:
            reduce_v33_stream(
                BytesIO(source),
                V30_EXPERIMENT,
                RESERVE_NAS_TAIL_STRATEGY,
                RESERVE_LATE_IMS_RS_STRATEGY,
                CLOSE_NAS_OWNER_AT_CUTOFF_STRATEGY,
                strategy,
                V19_HOST_REDUCTION_CONTRACT,
                V30_CELLULAR_DONE_INVALID_PROJECTION,
                IMS_LINK_LIVENESS_PROJECTION,
                NAS_AUTO_REGISTER_ORDER_PROJECTION,
                STAGE0_PAYLOAD_COMPLETION_PROJECTION,
                NAS_OWNER_LIFETIME_PROJECTION,
                IMS_WDS_SECOND_START_PROJECTION,
                IMS_WDS_SECOND_START_ORDER_PROJECTION,
                POST_QMI_WLAN0_OPTIONAL_STAT_PROJECTION,
                NAS_AUTO_REGISTER_CONTINUITY_ORDER_PROJECTION,
            )
        self.assertEqual(raised.exception.code, code)
        return raised.exception

    def assert_v33_continuity_order(
        self,
        source: bytes,
        strategy: str,
        checkpoint: str,
        subordinate_code: ErrorCode = (
            ErrorCode.NAS_AUTO_REGISTER_CONTINUITY_ORDER
        ),
    ) -> NasAutoRegisterContinuityOrderError:
        error = self.assert_v33_error(
            source,
            strategy,
            ErrorCode.NAS_AUTO_REGISTER_CONTINUITY_ORDER,
        )
        self.assertIsInstance(error, NasAutoRegisterContinuityOrderError)
        self.assertEqual(
            error.detail,
            f"checkpoint={checkpoint} "
            f"subordinate_code={subordinate_code.value}",
        )
        self.assertEqual(
            tuple(token.split("=", 1)[0] for token in error.detail.split()),
            V33_NAS_AUTO_REGISTER_CONTINUITY_ORDER_DETAIL_FIELDS,
        )
        for private in (
            "status=", "slot=", "boundary=", "result=", "requests",
            "responses", "drains", "transaction", "wlan0", "payload_stat",
            "mode=", "size=", "path=", "raw", "errno", "timestamp",
            "handle", "packet", "pid=",
        ):
            self.assertNotIn(private, error.detail)
        return error

    def assert_v34_error(
        self, source: bytes, strategy: str, code: ErrorCode
    ) -> ReduceError:
        with self.assertRaises(ReduceError) as raised:
            reduce_v34_stream(
                BytesIO(source),
                V30_EXPERIMENT,
                RESERVE_NAS_TAIL_STRATEGY,
                RESERVE_LATE_IMS_RS_STRATEGY,
                CLOSE_NAS_OWNER_AT_CUTOFF_STRATEGY,
                strategy,
                V19_HOST_REDUCTION_CONTRACT,
                V30_CELLULAR_DONE_INVALID_PROJECTION,
                IMS_LINK_LIVENESS_PROJECTION,
                NAS_AUTO_REGISTER_ORDER_PROJECTION,
                STAGE0_PAYLOAD_COMPLETION_PROJECTION,
                NAS_OWNER_LIFETIME_PROJECTION,
                IMS_WDS_SECOND_START_PROJECTION,
                IMS_WDS_SECOND_START_ORDER_PROJECTION,
                POST_QMI_WLAN0_OPTIONAL_STAT_PROJECTION,
                NAS_AUTO_REGISTER_CONTINUITY_ORDER_PROJECTION,
                NAS_AUTO_REGISTER_VOICE_GATE_STATE_PROJECTION,
            )
        self.assertEqual(raised.exception.code, code)
        return raised.exception

    def assert_v34_continuity_order(
        self,
        source: bytes,
        strategy: str,
        checkpoint: str,
        failed_check: str,
        subordinate_code: ErrorCode = (
            ErrorCode.NAS_AUTO_REGISTER_CONTINUITY_ORDER
        ),
    ) -> V34NasAutoRegisterContinuityOrderError:
        error = self.assert_v34_error(
            source,
            strategy,
            ErrorCode.NAS_AUTO_REGISTER_CONTINUITY_ORDER,
        )
        self.assertIsInstance(error, V34NasAutoRegisterContinuityOrderError)
        self.assertEqual(
            error.detail,
            f"checkpoint={checkpoint} "
            f"subordinate_code={subordinate_code.value} "
            f"failed_check={failed_check}",
        )
        self.assertEqual(
            tuple(token.split("=", 1)[0] for token in error.detail.split()),
            V34_NAS_AUTO_REGISTER_CONTINUITY_ORDER_DETAIL_FIELDS,
        )
        for private in (
            "prerequisites_ok", "status=", "slot=", "boundary=", "result=",
            "requests", "responses", "drains", "transaction", "wlan0",
            "payload_stat", "mode=", "size=", "path=", "raw", "errno",
            "timestamp", "handle", "packet", "pid=",
        ):
            self.assertNotIn(private, error.detail)
        return error

    def assert_v35_error(
        self, source: bytes, strategy: str, code: ErrorCode
    ) -> ReduceError:
        with self.assertRaises(ReduceError) as raised:
            reduce_v35_stream(
                BytesIO(source),
                V30_EXPERIMENT,
                RESERVE_NAS_TAIL_STRATEGY,
                RESERVE_LATE_IMS_RS_STRATEGY,
                CLOSE_NAS_OWNER_AT_CUTOFF_STRATEGY,
                strategy,
                V19_HOST_REDUCTION_CONTRACT,
                V30_CELLULAR_DONE_INVALID_PROJECTION,
                IMS_LINK_LIVENESS_PROJECTION,
                NAS_AUTO_REGISTER_ORDER_PROJECTION,
                STAGE0_PAYLOAD_COMPLETION_PROJECTION,
                NAS_OWNER_LIFETIME_PROJECTION,
                IMS_WDS_SECOND_START_PROJECTION,
                IMS_WDS_SECOND_START_ORDER_PROJECTION,
                POST_QMI_WLAN0_OPTIONAL_STAT_PROJECTION,
                NAS_AUTO_REGISTER_CONTINUITY_ORDER_PROJECTION,
                NAS_AUTO_REGISTER_VOICE_GATE_STATE_PROJECTION,
                POST_QMI_CELLULAR_FAILED_WAIT_TAIL_PROJECTION,
            )
        self.assertEqual(raised.exception.code, code)
        return raised.exception

    def assert_v35_second_start_invalid(
        self,
        source: bytes,
        strategy: str,
        boundary: str,
        reason: str,
        failed_check: str,
    ) -> ImsWdsSecondStartError:
        error = self.assert_v35_error(
            source, strategy, ErrorCode.IMS_WDS_SECOND_START_INVALID
        )
        self.assertIsInstance(error, ImsWdsSecondStartError)
        self.assertEqual(
            error.detail,
            f"boundary={boundary} reason={reason} "
            f"failed_check={failed_check}",
        )
        for private in (
            "line=79", "wait-qmi", "failures=1", "status=1", "wlan0",
            "payload_stat", "mode=", "size=", "path=", "pid=", "elapsed=",
            "raw", "errno", "timestamp", "handle=", "packet=",
        ):
            self.assertNotIn(private, error.detail)
        return error

    def assert_v35_second_start_order(
        self,
        source: bytes,
        strategy: str,
        checkpoint: str,
        subordinate_code: str,
    ) -> ImsWdsSecondStartOrderError:
        error = self.assert_v35_error(
            source, strategy, ErrorCode.IMS_WDS_SECOND_START_ORDER
        )
        self.assertIsInstance(error, ImsWdsSecondStartOrderError)
        self.assertEqual(
            error.detail,
            f"checkpoint={checkpoint} subordinate_code={subordinate_code}",
        )
        self.assertEqual(
            tuple(token.split("=", 1)[0] for token in error.detail.split()),
            V35_IMS_WDS_SECOND_START_ORDER_DETAIL_FIELDS,
        )
        return error

    def assert_v36_error(
        self, source: bytes, strategy: str, code: ErrorCode
    ) -> ReduceError:
        with self.assertRaises(ReduceError) as raised:
            reduce_v36_stream(
                BytesIO(source),
                V30_EXPERIMENT,
                RESERVE_NAS_TAIL_STRATEGY,
                RESERVE_LATE_IMS_RS_STRATEGY,
                CLOSE_NAS_OWNER_AT_CUTOFF_STRATEGY,
                strategy,
                V19_HOST_REDUCTION_CONTRACT,
                V30_CELLULAR_DONE_INVALID_PROJECTION,
                IMS_LINK_LIVENESS_PROJECTION,
                NAS_AUTO_REGISTER_ORDER_PROJECTION,
                STAGE0_PAYLOAD_COMPLETION_PROJECTION,
                NAS_OWNER_LIFETIME_PROJECTION,
                IMS_WDS_SECOND_START_PROJECTION,
                IMS_WDS_SECOND_START_ORDER_PROJECTION,
                POST_QMI_WLAN0_OPTIONAL_STAT_PROJECTION,
                NAS_AUTO_REGISTER_CONTINUITY_ORDER_PROJECTION,
                NAS_AUTO_REGISTER_VOICE_GATE_STATE_PROJECTION,
                POST_QMI_CELLULAR_FAILED_WAIT_TAIL_PROJECTION,
                IMS_WDS_SECOND_START_REJECTION_CLASS_PROJECTION,
            )
        self.assertEqual(raised.exception.code, code)
        return raised.exception

    def assert_v36_second_start_invalid(
        self,
        source: bytes,
        strategy: str,
        boundary: str,
        reason: str,
        failed_check: str,
        rejection_class: str,
    ) -> V36ImsWdsSecondStartError:
        error = self.assert_v36_error(
            source, strategy, ErrorCode.IMS_WDS_SECOND_START_INVALID
        )
        self.assertIsInstance(error, V36ImsWdsSecondStartError)
        self.assertEqual(
            error.detail,
            f"boundary={boundary} reason={reason} "
            f"failed_check={failed_check} rejection_class={rejection_class}",
        )
        self.assertEqual(
            tuple(token.split("=", 1)[0] for token in error.detail.split()),
            V36_IMS_WDS_SECOND_START_INVALID_DETAIL_FIELDS,
        )
        for private in (
            "result=", "error=", "handle=", "packet=", "line=79",
            "wait-qmi", "failures=1", "status=1", "wlan0",
            "payload_stat", "mode=", "size=", "path=", "pid=",
            "elapsed=", "raw", "errno", "timestamp",
        ):
            self.assertNotIn(private, error.detail)
        return error

    def assert_v30_second_start_invalid(
        self,
        source: bytes,
        strategy: str,
        boundary: str,
        reason: str,
        failed_check: str,
    ) -> ImsWdsSecondStartError:
        error = self.assert_v30_error(
            source, strategy, ErrorCode.IMS_WDS_SECOND_START_INVALID
        )
        self.assertIsInstance(error, ImsWdsSecondStartError)
        self.assertEqual(
            error.detail,
            f"boundary={boundary} reason={reason} "
            f"failed_check={failed_check}",
        )
        self.assertEqual(
            tuple(token.split("=", 1)[0] for token in error.detail.split()),
            IMS_WDS_SECOND_START_INVALID_DETAIL_FIELDS,
        )
        for private in (
            "status=", "slot=", "requests", "responses", "reserved",
            "drains", "transaction", "offset",
            "accepted", "qmi", "errno", "packet",
        ):
            self.assertNotIn(private, error.detail)
        return error

    def assert_v26_liveness_invalid(
        self, source: bytes, strategy: str
    ) -> dict[str, str]:
        error = self.assert_v26_error(
            source, strategy, ErrorCode.IMS_LINK_LIVENESS_INVALID
        )
        self.assertIsInstance(error, V19ProjectionError)
        tokens = error.detail.split()
        self.assertEqual(
            tuple(token.split("=", 1)[0] for token in tokens),
            IMS_LINK_LIVENESS_FIELD_NAMES,
        )
        fields = dict(token.split("=", 1) for token in tokens)
        self.assertEqual(fields["strategy"], strategy)
        for private in (
            "errno", "address", "packet_bytes", "source=", "ifindex",
            "qmi_error",
        ):
            self.assertNotIn(private, error.detail)
        return fields

    def assert_v19_cellular_invalid(
        self,
        source: bytes,
        strategy: str,
        failed_gate: str,
    ) -> dict[str, str]:
        error = self.assert_v19_error(
            source, strategy, ErrorCode.CELLULAR_DONE_INVALID
        )
        self.assertIsInstance(error, V19ProjectionError)
        tokens = error.detail.split()
        self.assertEqual(
            tuple(token.split("=", 1)[0] for token in tokens),
            V25_CELLULAR_DONE_INVALID_FIELD_NAMES,
        )
        fields = dict(token.split("=", 1) for token in tokens)
        self.assertEqual(fields["strategy"], strategy)
        self.assertEqual(fields["failed_gate"], failed_gate)
        self.assertIn(
            fields["action_state"], V19_CELLULAR_DONE_INVALID_ACTION_STATES
        )
        self.assertIn(
            fields["continuity_state"],
            V19_CELLULAR_DONE_INVALID_CONTINUITY_STATES,
        )
        self.assertIn(
            fields["continuity_result"],
            V19_CELLULAR_DONE_INVALID_CONTINUITY_RESULTS,
        )
        self.assertIn(
            fields["cellular_fixed_failure"],
            V19_CELLULAR_DONE_INVALID_FIXED_FAILURES,
        )
        self.assertIn(
            fields["pre_window_entry_blocker"],
            V25_CELLULAR_DONE_INVALID_PRE_WINDOW_ENTRY_BLOCKERS,
        )
        self.assertNotIn("qmi_error", error.detail)
        self.assertNotIn("errno", error.detail)
        return fields

    def test_v19_payload_done_matches_recipe_and_normalizes_exactly_once(self) -> None:
        self.assertEqual(
            V19_HOST_REDUCTION_CONTRACT,
            "first-required-substep-qmi-error-class-detail-closed-v8",
        )
        self.assertEqual(len(V19_PAYLOAD.read_bytes().splitlines()), 81)
        self.assertEqual(
            V19_PAYLOAD_DONE,
            b"EXPOSE payload event=payload_done script=/expose-rc "
            b"lines=81 failures=0",
        )
        private_payload_done = (
            b"EXPOSE payload event=payload_done script=/expose-rc "
            b"lines=80 failures=0"
        )
        for strategy in NAS_STRATEGIES:
            for result, boundary, slot in (
                ("survived", "final-cutoff", 16),
                ("target-disconnected", "final-entry", 0),
                ("non-target", "final-cutoff", 16),
            ):
                with self.subTest(
                    strategy=strategy,
                    result=result,
                    boundary=boundary,
                    slot=slot,
                ):
                    source = v19_stream(
                        strategy,
                        result=result,
                        boundary=boundary,
                        slot=slot,
                    )
                    self.assertEqual(source.count(V19_PAYLOAD_DONE), 1)
                    self.assertNotIn(private_payload_done, source)
                    self.assertEqual(
                        len(
                            reduce_v19_stream(
                                BytesIO(source),
                                V19_EXPERIMENT,
                                strategy,
                                V19_HOST_REDUCTION_CONTRACT,
                            ).splitlines()
                        ),
                        len(V19_OUTPUT_ORDER),
                    )

            clean = v19_stream(strategy)
            for malformed in (
                private_payload_done,
                V19_PAYLOAD_DONE.replace(b"lines=81", b"lines=82"),
                V19_PAYLOAD_DONE.replace(b"failures=0", b"failures=1"),
            ):
                with self.subTest(strategy=strategy, malformed=malformed):
                    self.assert_v19_error(
                        clean.replace(V19_PAYLOAD_DONE, malformed, 1),
                        strategy,
                        ErrorCode.NAS_AUTO_REGISTER_CONTINUITY_ORDER,
                    )

            duplicate = clean.replace(
                V19_PAYLOAD_DONE + b"\n",
                (V19_PAYLOAD_DONE + b"\n") * 2,
                1,
            )
            self.assert_v19_error(
                duplicate,
                strategy,
                ErrorCode.NAS_AUTO_REGISTER_CONTINUITY_ORDER,
            )

            reordered = clean.splitlines()
            payload_done = reordered.pop()
            call_done = next(
                index
                for index, line in enumerate(reordered)
                if line.startswith(b"qmi_call_done ")
            )
            reordered.insert(call_done, payload_done)
            self.assert_v19_error(
                b"\n".join(reordered) + b"\n",
                strategy,
                ErrorCode.NAS_AUTO_REGISTER_ORDER,
            )

    def test_both_arms_project_exact_closed_v8_order_and_wire_cardinality(self) -> None:
        for strategy, contract in NAS_STRATEGIES.items():
            for registration_ready, voice_ready in ((0, 0), (1, 1)):
                with self.subTest(
                    strategy=strategy,
                    registration_ready=registration_ready,
                    voice_ready=voice_ready,
                ):
                    source = v19_stream(
                        strategy,
                        registration_ready=registration_ready,
                        voice_ready=voice_ready,
                        legacy_one_from_slot=(
                            3 if strategy == POLL_NAS_TAIL_STRATEGY else None
                        ),
                        indication_counts=(2, 2, 3, 4, 5, 6, 7, 8, 9),
                    )
                    output = reduce_v19_stream(
                        BytesIO(source), V19_EXPERIMENT, strategy,
                        V19_HOST_REDUCTION_CONTRACT,
                    )
                    self.assertEqual(
                        [line.split(b"=", 1)[0].decode("ascii") for line in output.splitlines()],
                        list(V19_OUTPUT_ORDER),
                    )
                    self.assertEqual(V23_OUTPUT_ORDER, V19_OUTPUT_ORDER)
                    self.assertEqual(V25_OUTPUT_ORDER, V23_OUTPUT_ORDER)
                    self.assertEqual(len(V23_OUTPUT_ORDER), 105)
                    values = reduced_v19(source, strategy)
                    self.assertEqual(values["nas_tail_poll24_strategy"], contract["poll"])
                    self.assertEqual(values["nas_tail_reserve24_strategy"], contract["reserve"])
                    self.assertEqual(values["nas_auto_register_action_requests"], 0)
                    self.assertEqual(values["nas_auto_register_action_responses"], 0)
                    self.assertEqual(values["nas_tail_transactions_reserved"], contract["total_reserved"])
                    self.assertEqual(values["nas_auto_register_total_requests"], contract["total_sent"])
                    self.assertEqual(values["nas_auto_register_total_responses"], contract["total_responses"])
                    self.assertEqual(values["nas_tail_groups"], 6)
                    self.assertEqual(values["nas_tail_requests"], 6 * contract["tail_sent_per_group"])
                    self.assertEqual(values["nas_tail_responses"], 6 * contract["tail_responses_per_group"])
                    self.assertEqual(values["nas_auto_register_drain_checkpoints"], 15)
                    self.assertEqual(values["nas_auto_register_final_transaction"], 31)
                    self.assertEqual(values["nas_auto_register_continuity_survived"], 1)
                    self.assertEqual(values["nas_auto_register_readiness_slot_records"], 2)
                    self.assertEqual(values["nas_auto_register_registration_ready"], registration_ready)
                    self.assertEqual(values["nas_auto_register_voice_ready_wwan"], voice_ready)
                    for private in (
                        b"nas_auto_register phase=",
                        b"legacy_nas_terminal",
                        b"qmi_error=",
                        b"pre_strategy=",
                    ):
                        self.assertNotIn(private, output)

    def test_v23_exports_and_six_renamed_projection_positions_are_exact(self) -> None:
        self.assertEqual(
            V19_EXPERIMENT,
            "ims-owner-quiet-pre-nas-omit-register-tail-query-63s-quiet-final-read-only",
        )
        self.assertEqual(
            tuple(NAS_STRATEGIES),
            (POLL_NAS_TAIL_STRATEGY, RESERVE_NAS_TAIL_STRATEGY),
        )
        self.assertEqual(V23_OUTPUT_ORDER, V19_OUTPUT_ORDER)
        self.assertEqual(V23_PAYLOAD_DONE, V19_PAYLOAD_DONE)
        self.assertEqual(V25_OUTPUT_ORDER, V23_OUTPUT_ORDER)
        self.assertEqual(V25_PAYLOAD_DONE, V23_PAYLOAD_DONE)
        self.assertEqual(
            PUBLIC_V23_CODE_ONLY_ERROR_CODES,
            PUBLIC_V19_CODE_ONLY_ERROR_CODES,
        )
        self.assertEqual(
            PUBLIC_V23_STRUCTURED_ERROR_CODES,
            PUBLIC_V19_STRUCTURED_ERROR_CODES,
        )
        self.assertEqual(
            PUBLIC_V25_CODE_ONLY_ERROR_CODES,
            PUBLIC_V23_CODE_ONLY_ERROR_CODES,
        )
        self.assertEqual(
            PUBLIC_V25_STRUCTURED_ERROR_CODES,
            PUBLIC_V23_STRUCTURED_ERROR_CODES,
        )
        renamed = (
            "nas_tail_poll24_strategy",
            "nas_tail_reserve24_strategy",
            "nas_tail_transactions_reserved",
            "nas_tail_groups",
            "nas_tail_requests",
            "nas_tail_responses",
        )
        retired = (
            "nas_auto_register_send_strategy",
            "nas_auto_register_omit_strategy",
            "nas_auto_register_reserved_transactions",
            "nas_auto_register_common_tail_groups",
            "nas_auto_register_common_tail_requests",
            "nas_auto_register_common_tail_responses",
        )
        self.assertEqual(len(V23_OUTPUT_ORDER), 105)
        self.assertEqual(len(V25_OUTPUT_ORDER), 105)
        for new, old in zip(renamed, retired, strict=True):
            self.assertIn(new, V23_OUTPUT_ORDER)
            self.assertNotIn(old, V23_OUTPUT_ORDER)

    def test_v23_every_slot_progress_count_and_decimal_mutation_fails_closed(self) -> None:
        fields = (
            "slot",
            "request_sent",
            "response_successes",
            "transaction_reserved",
            "nas_legacy_registration_one",
            "nas_requests_sent",
            "nas_responses",
            "nas_transactions_reserved",
            "nas_slots_completed",
            "nas_drain_checkpoints",
            "nas_indications_consumed",
            "nas_next_transaction",
        )

        def mutate_slot(
            source: bytes,
            strategy: str,
            slot: int,
            field: str,
            replacement: bytes,
        ) -> bytes:
            prefix = (
                f"nas_auto_register phase=slot strategy={strategy} "
                f"slot={slot} "
            ).encode("ascii")
            lines = source.splitlines()
            indexes = [
                index for index, line in enumerate(lines)
                if line.startswith(prefix)
            ]
            self.assertEqual(len(indexes), 1)
            index = indexes[0]
            pieces = lines[index].split(b" ")
            key = field.encode("ascii") + b"="
            matches = [
                piece_index for piece_index, piece in enumerate(pieces)
                if piece.startswith(key)
            ]
            self.assertEqual(len(matches), 1)
            pieces[matches[0]] = key + replacement
            lines[index] = b" ".join(pieces)
            return b"\n".join(lines) + b"\n"

        grammar_alternatives = {
            "slot": lambda value: b"1" if value == 0 else b"0",
            "request_sent": lambda value: b"1" if value == 0 else b"0",
            "response_successes": lambda value: b"1" if value == 0 else b"0",
            "transaction_reserved": lambda value: b"1" if value == 0 else b"0",
            "nas_legacy_registration_one": lambda value: b"1" if value == 0 else b"0",
            "nas_requests_sent": lambda value: b"6" if value == 5 else b"5",
            "nas_responses": lambda value: b"6" if value == 5 else b"5",
            "nas_transactions_reserved": lambda value: b"2" if value == 1 else b"1",
            "nas_slots_completed": lambda value: b"2" if value == 1 else b"1",
            "nas_drain_checkpoints": lambda value: b"4" if value == 2 else b"2",
            "nas_indications_consumed": lambda value: b"1" if value == 0 else b"0",
            "nas_next_transaction": lambda value: b"11" if value == 7 else b"7",
        }
        for strategy in NAS_STRATEGIES:
            clean = v19_stream(strategy)
            for slot in range(7):
                line = next(
                    line for line in clean.splitlines()
                    if line.startswith(
                        (
                            f"nas_auto_register phase=slot strategy={strategy} "
                            f"slot={slot} "
                        ).encode("ascii")
                    )
                )
                tokens = dict(
                    token.split(b"=", 1)
                    for token in line.split(b" ")
                    if b"=" in token
                )
                for field in fields:
                    value = int(tokens[field.encode("ascii")])
                    with self.subTest(
                        strategy=strategy, slot=slot, field=field,
                        mutation="in-domain",
                    ):
                        self.assert_v19_error(
                            mutate_slot(
                                clean,
                                strategy,
                                slot,
                                field,
                                grammar_alternatives[field](value),
                            ),
                            strategy,
                            ErrorCode.NAS_AUTO_REGISTER_ORDER,
                        )
                    with self.subTest(
                        strategy=strategy, slot=slot, field=field,
                        mutation="noncanonical-decimal",
                    ):
                        self.assert_v19_error(
                            mutate_slot(
                                clean,
                                strategy,
                                slot,
                                field,
                                b"0" + str(value).encode("ascii"),
                            ),
                            strategy,
                            ErrorCode.NAS_AUTO_REGISTER_SHAPE,
                        )

    def test_v23_old_and_mixed_public_streams_are_rejected(self) -> None:
        old_experiment = (
            "ims-owner-quiet-pre-nas-auto-register-once-63s-tail-quiet-final-read-only"
        )
        for strategy in NAS_STRATEGIES:
            clean = v19_stream(strategy)
            with self.assertRaises(ReduceError) as old_contract:
                reduce_v19_stream(
                    BytesIO(clean), V19_EXPERIMENT, strategy,
                    "first-required-substep-qmi-error-class-detail-closed-v7",
                )
            self.assertEqual(
                old_contract.exception.code,
                ErrorCode.NAS_PRIMARY_PROJECTION_INVALID,
            )
            with self.assertRaises(ReduceError) as old_recipe:
                reduce_v19_stream(
                    BytesIO(clean), old_experiment, strategy,
                    V19_HOST_REDUCTION_CONTRACT,
                )
            self.assertEqual(
                old_recipe.exception.code, ErrorCode.EXPERIMENT_CONTRACT
            )
            other = next(value for value in NAS_STRATEGIES if value != strategy)
            one_line_mixed = clean.replace(
                f"strategy={strategy}".encode("ascii"),
                f"strategy={other}".encode("ascii"),
                1,
            )
            self.assert_v19_error(
                one_line_mixed, strategy, ErrorCode.NAS_AUTO_REGISTER_ORDER
            )
            for old_strategy in (
                "send-nas-auto-register-once",
                "omit-nas-auto-register",
            ):
                v22_schema = clean.replace(
                    f"strategy={strategy}".encode("ascii"),
                    f"strategy={old_strategy}".encode("ascii"),
                )
                self.assert_v19_error(
                    v22_schema, strategy, ErrorCode.NAS_AUTO_REGISTER_SHAPE
                )

    def test_v23_tail_failure_reachability_is_exact_at_every_group_and_ordinal(self) -> None:
        for strategy, contract in NAS_STRATEGIES.items():
            for slot in range(1, 7):
                prior_groups = slot - 1
                base_sent = 5 + contract["tail_sent_per_group"] * prior_groups
                base_responses = (
                    5
                    + contract["tail_responses_per_group"] * prior_groups
                )
                base_reserved = (
                    1
                    + contract["tail_reserved_per_group"] * prior_groups
                )
                for ordinal in range(4):
                    if strategy == POLL_NAS_TAIL_STRATEGY:
                        checks = (
                            v19_action_invalid_marker(
                                strategy,
                                slot=slot,
                                boundary="request-window",
                                reason="transport",
                                failed_check="request-send",
                                sent=base_sent + ordinal,
                                responses=base_responses + ordinal,
                                reserved=base_reserved,
                                completed=slot,
                                drains=2 * slot,
                                transaction=base_sent + base_reserved + ordinal + 1,
                                wds_drains=1,
                                imsa_drains=1,
                            ),
                            v19_action_invalid_marker(
                                strategy,
                                slot=slot,
                                boundary="request-window",
                                reason="response-shape",
                                failed_check="request-response",
                                sent=base_sent + ordinal + 1,
                                responses=base_responses + ordinal,
                                reserved=base_reserved,
                                completed=slot,
                                drains=2 * slot,
                                transaction=base_sent + base_reserved + ordinal + 2,
                                wds_drains=1,
                                imsa_drains=1,
                            ),
                        )
                    else:
                        checks = (
                            v19_action_invalid_marker(
                                strategy,
                                slot=slot,
                                boundary="request-window",
                                reason="transaction",
                                failed_check="treatment-reserve",
                                sent=base_sent,
                                responses=base_responses,
                                reserved=base_reserved + ordinal,
                                completed=slot,
                                drains=2 * slot,
                                transaction=base_sent + base_reserved + ordinal + 1,
                                wds_drains=1,
                                imsa_drains=1,
                            ),
                        )
                    for marker in checks:
                        with self.subTest(
                            strategy=strategy,
                            slot=slot,
                            ordinal=ordinal,
                            check=marker.split(b"failed_check=", 1)[1].split(b" ", 1)[0],
                        ):
                            error = self.assert_v19_error(
                                v19_action_invalid_stream(
                                    strategy,
                                    marker,
                                    action_records=2 + slot,
                                ),
                                strategy,
                                ErrorCode.NAS_AUTO_REGISTER_INVALID,
                            )
                            self.assertIsInstance(error, V19ProjectionError)

                if strategy == RESERVE_NAS_TAIL_STRATEGY:
                    full_reserved = base_reserved + 4
                    for boundary, failed_check, drains in (
                        ("request-window", "request-window-rx", 2 * slot),
                        ("rx-cutoff", "rx-cutoff-rx", 2 * slot + 1),
                    ):
                        with self.subTest(
                            strategy=strategy,
                            slot=slot,
                            reserved_response_boundary=boundary,
                        ):
                            marker = v19_action_invalid_marker(
                                strategy,
                                slot=slot,
                                boundary=boundary,
                                reason="unexpected-response",
                                failed_check=failed_check,
                                sent=5,
                                responses=5,
                                reserved=full_reserved,
                                completed=slot,
                                drains=drains,
                                transaction=7 + 4 * slot,
                                wds_drains=1,
                                imsa_drains=1,
                            )
                            error = self.assert_v19_error(
                                v19_action_invalid_stream(
                                    strategy,
                                    marker,
                                    action_records=2 + slot,
                                ),
                                strategy,
                                ErrorCode.NAS_AUTO_REGISTER_INVALID,
                            )
                            self.assertIsInstance(error, V19ProjectionError)

    def test_v23_cutoff_counts_and_poll_latch_domain_are_exact(self) -> None:
        for strategy in NAS_STRATEGIES:
            clean = v19_stream(strategy)
            cutoff = next(
                line for line in clean.splitlines()
                if line.startswith(
                    b"nas_auto_register phase=cutoff "
                    + f"strategy={strategy} ".encode("ascii")
                )
            )
            contract = NAS_STRATEGIES[strategy]
            for field, old, new in (
                ("nas_requests_sent", contract["total_sent"], 5 if contract["total_sent"] != 5 else 29),
                ("nas_responses", contract["total_responses"], 5 if contract["total_responses"] != 5 else 29),
                ("nas_transactions_reserved", contract["total_reserved"], 1 if contract["total_reserved"] != 1 else 25),
            ):
                damaged = cutoff.replace(
                    f"{field}={old}".encode("ascii"),
                    f"{field}={new}".encode("ascii"),
                    1,
                )
                with self.subTest(strategy=strategy, cutoff_field=field):
                    self.assert_v19_error(
                        clean.replace(cutoff, damaged, 1),
                        strategy,
                        ErrorCode.NAS_AUTO_REGISTER_ORDER,
                    )
            for threshold in range(1, 7):
                if strategy == POLL_NAS_TAIL_STRATEGY:
                    values = reduced_v19(
                        v19_stream(strategy, legacy_one_from_slot=threshold),
                        strategy,
                    )
                    self.assertEqual(values["nas_legacy_registration_one"], 1)
                else:
                    malformed = v19_stream(
                        strategy, legacy_one_from_slot=threshold
                    )
                    self.assert_v19_error(
                        malformed,
                        strategy,
                        ErrorCode.NAS_AUTO_REGISTER_ORDER,
                    )

    def test_v23_all_seven_slot_receive_and_deadline_endpoints_are_reachable(self) -> None:
        for strategy, contract in NAS_STRATEGIES.items():
            for slot in range(7):
                sent = 5 + contract["tail_sent_per_group"] * slot
                responses = 5 + contract["tail_responses_per_group"] * slot
                reserved = 1 + contract["tail_reserved_per_group"] * slot
                transaction = 7 + 4 * slot
                cases = (
                    (
                        "request-window", "wire-invalid",
                        "request-window-rx", 2 * slot, slot,
                    ),
                    (
                        "rx-cutoff", "unexpected-packet-type",
                        "rx-cutoff-rx", 2 * slot + 1, slot,
                    ),
                    (
                        "slot-end", "deadline",
                        "slot-end-deadline", 2 * slot + 2, slot,
                    ),
                    (
                        "slot-end", "transaction",
                        "transaction", 2 * slot + 2, slot + 1,
                    ),
                )
                for boundary, reason, failed_check, drains, completed in cases:
                    marker = v19_action_invalid_marker(
                        strategy,
                        slot=slot,
                        boundary=boundary,
                        reason=reason,
                        failed_check=failed_check,
                        sent=sent,
                        responses=responses,
                        reserved=reserved,
                        completed=completed,
                        drains=drains,
                        transaction=transaction,
                        wds_drains=1,
                        imsa_drains=1,
                    )
                    with self.subTest(
                        strategy=strategy,
                        slot=slot,
                        failed_check=failed_check,
                    ):
                        error = self.assert_v19_error(
                            v19_action_invalid_stream(
                                strategy,
                                marker,
                                action_records=2 + slot,
                            ),
                            strategy,
                            ErrorCode.NAS_AUTO_REGISTER_INVALID,
                        )
                        self.assertIsInstance(error, V19ProjectionError)

    def test_all_33_continuity_boundaries_are_reachable_and_classified_for_both_arms(self) -> None:
        schedule = [
            ("final-entry", 0),
            *(("slot-start", slot) for slot in range(1, 16)),
            *(("slot-post-subslots", slot) for slot in range(16)),
            ("final-cutoff", 16),
        ]
        self.assertEqual(len(schedule), 33)
        for strategy in NAS_STRATEGIES:
            for result in ("target-disconnected", "non-target"):
                for boundary, slot in schedule:
                    with self.subTest(
                        strategy=strategy, result=result, boundary=boundary, slot=slot
                    ):
                        values = reduced_v19(
                            v19_stream(
                                strategy, result=result, boundary=boundary, slot=slot
                            ),
                            strategy,
                        )
                        self.assertEqual(values["nas_auto_register_continuity_survived"], 0)
                        self.assertEqual(
                            values["nas_auto_register_primary_disconnect"],
                            int(result == "target-disconnected"),
                        )
                        self.assertEqual(
                            values["nas_auto_register_non_target_semantic"],
                            int(result == "non-target"),
                        )
                        self.assertEqual(values["nas_auto_register_readiness_applicable"], 0)
                        self.assertEqual(values["nas_auto_register_readiness_slot_records"], 0)

    def test_all_34_infrastructure_boundaries_emit_only_normalized_v19_receipts(self) -> None:
        schedule = [
            ("final-entry", 0),
            *(("slot-start", slot) for slot in range(16)),
            *(("slot-post-subslots", slot) for slot in range(16)),
            ("final-cutoff", 16),
        ]
        self.assertEqual(len(schedule), 34)
        expected_names = (
            "strategy", "boundary", "result", "continuity_status",
            "final_slots_completed", "final_wds_drains", "status",
            "reconfiguration", "wrong_family", "recovered",
            "current_connected", "malformed", "drain", "cause_shape",
            "basic_end", "verbose_type", "verbose_end",
            "bearer_age_5s_bucket", "final_age_3s_bucket",
            "nas_next_transaction", "ims_wds_next_transaction",
            "imsa_next_transaction",
        )
        for strategy in NAS_STRATEGIES:
            for boundary, slot in schedule:
                with self.subTest(strategy=strategy, boundary=boundary, slot=slot):
                    error = self.assert_v19_error(
                        v19_continuity_invalid_stream(strategy, boundary, slot),
                        strategy,
                        ErrorCode.NAS_AUTO_REGISTER_CONTINUITY_INVALID,
                    )
                    self.assertIsInstance(error, V19ProjectionError)
                    self.assertEqual(
                        tuple(token.split("=", 1)[0] for token in error.detail.split()),
                        expected_names,
                    )
                    self.assertNotIn("pre_strategy=", error.detail)
                    self.assertNotIn("legacy_nas_attempts=", error.detail)

    def test_all_33_combined_semantic_and_wds_infrastructure_boundaries_are_structured(self) -> None:
        schedule = [
            ("final-entry", 0, 0, 0),
            *(("slot-start", slot, slot, 2 * slot) for slot in range(1, 16)),
            *(("slot-post-subslots", slot, slot, 2 * slot + 1)
              for slot in range(16)),
            ("final-cutoff", 16, 16, 32),
        ]
        self.assertEqual(len(schedule), 33)
        expected_names = (
            "strategy", "boundary", "result", "continuity_status",
            "final_slots_completed", "final_wds_drains", "status",
            "reconfiguration", "wrong_family", "recovered",
            "current_connected", "malformed", "drain", "cause_shape",
            "basic_end", "verbose_type", "verbose_end",
            "bearer_age_5s_bucket", "final_age_3s_bucket",
            "nas_next_transaction", "ims_wds_next_transaction",
            "imsa_next_transaction",
        )
        for strategy in NAS_STRATEGIES:
            for infrastructure in ("drain", "malformed"):
                for boundary, slot, completed, drains in schedule:
                    with self.subTest(
                        strategy=strategy,
                        infrastructure=infrastructure,
                        boundary=boundary,
                        slot=slot,
                    ):
                        error = self.assert_v19_error(
                            v19_combined_wds_drain_invalid_stream(
                                strategy,
                                boundary,
                                slot,
                                infrastructure=infrastructure,
                            ),
                            strategy,
                            ErrorCode.NAS_AUTO_REGISTER_CONTINUITY_INVALID,
                        )
                        self.assertIsInstance(error, V19ProjectionError)
                        fields = dict(
                            token.split("=", 1)
                            for token in error.detail.split()
                        )
                        self.assertEqual(tuple(fields), expected_names)
                        self.assertEqual(fields["result"], "infrastructure-invalid")
                        self.assertEqual(fields["continuity_status"], "1")
                        self.assertEqual(fields["status"], "disconnected")
                        self.assertEqual(
                            fields["malformed"],
                            str(int(infrastructure == "malformed")),
                        )
                        self.assertEqual(fields["drain"], "1")
                        self.assertEqual(
                            fields["final_slots_completed"], str(completed)
                        )
                        self.assertEqual(fields["final_wds_drains"], str(drains))

        for strategy in NAS_STRATEGIES:
            canonical = v19_combined_wds_drain_invalid_stream(
                strategy, "slot-start", 1
            )
            self.assert_v19_error(
                canonical.replace(
                    b"malformed=0 drain=1",
                    b"malformed=0 drain=0",
                    1,
                ),
                strategy,
                ErrorCode.NAS_AUTO_REGISTER_CONTINUITY_SHAPE,
            )
            malformed = v19_combined_wds_drain_invalid_stream(
                strategy, "slot-start", 1, infrastructure="malformed"
            )
            self.assert_v19_error(
                malformed.replace(
                    b"malformed=1 drain=0",
                    b"malformed=0 drain=0",
                    1,
                ),
                strategy,
                ErrorCode.NAS_AUTO_REGISTER_CONTINUITY_SHAPE,
            )
            wds, invalid = next(
                (lines[index], lines[index + 1])
                for lines in (canonical.splitlines(),)
                for index, line in enumerate(lines[:-1])
                if line.startswith(
                    b"ims_wds result=connection-continuity-invalid "
                )
            )
            self.assert_v19_error(
                canonical.replace(wds + b"\n" + invalid, invalid + b"\n" + wds, 1),
                strategy,
                ErrorCode.NAS_AUTO_REGISTER_CONTINUITY_ORDER,
            )

    def test_action_invalid_source_reachability_and_latched_progress_are_exact(self) -> None:
        expected_names = (
            "strategy", "slot", "boundary", "reason", "failed_check",
            "action_window_status", "nas_requests_sent", "nas_responses",
            "nas_transactions_reserved", "nas_slots_completed",
            "nas_drain_checkpoints", "nas_indications_consumed",
            "nas_legacy_registration_one", "nas_next_transaction",
            "owner_closed", "ims_wds_drains", "imsa_drain_checkpoints",
            "ims_wds_next_transaction", "imsa_next_transaction",
        )
        entry_wds = (
            b"ims_wds result=connection-continuity-invalid "
            b"phase=nas-auto-register attempt=-1 boundary=entry "
            b"status=disconnected reconfiguration=0 wrong_family=0 "
            b"recovered=0 current_connected=0 malformed=0 drain=0 "
            b"cause_shape=none basic_end=absent verbose_type=absent "
            b"verbose_end=absent bearer_age_5s_bucket=13 "
            b"final_age_3s_bucket=absent"
        )
        for strategy, contract in NAS_STRATEGIES.items():
            accepted = (
                (
                    0,
                    None,
                    v19_action_invalid_marker(
                        strategy, slot=-1, boundary="prefix-open",
                        reason="lookup", failed_check="prefix-open",
                        owner_closed=0,
                    ),
                ),
                (
                    0,
                    None,
                    v19_action_invalid_marker(
                        strategy, slot=-1,
                        boundary="prefix-serving-response",
                        reason="serving-state",
                        failed_check="prefix-serving-response", sent=2,
                        responses=1, transaction=3,
                    ),
                ),
                (
                    0,
                    None,
                    v19_action_invalid_marker(
                        strategy, slot=-1,
                        boundary="prefix-serving-response",
                        reason="serving-state",
                        failed_check="prefix-serving-response", sent=2,
                        responses=2, transaction=3,
                    ),
                ),
                (
                    1,
                    entry_wds,
                    v19_action_invalid_marker(
                        strategy, slot=-1, boundary="entry-wds-drain",
                        reason="wds-continuity",
                        failed_check="entry-wds-continuity", status=2,
                        sent=5, responses=5, transaction=6,
                        imsa_drains=1,
                    ),
                ),
                (
                    2,
                    None,
                    v19_action_invalid_marker(
                        strategy, slot=0, boundary="slot-start",
                        reason="deadline", failed_check="slot-start-deadline",
                        sent=5, responses=5, transaction=6,
                        wds_drains=1, imsa_drains=1,
                    ),
                ),
            )
            for action_records, wds, marker in accepted:
                with self.subTest(
                    strategy=strategy,
                    marker=marker.split(b" failed_check=", 1)[0],
                ):
                    error = self.assert_v19_error(
                        v19_action_invalid_stream(
                            strategy, marker, action_records=action_records,
                            entry_wds=wds,
                        ),
                        strategy,
                        ErrorCode.NAS_AUTO_REGISTER_INVALID,
                    )
                    self.assertIsInstance(error, V19ProjectionError)
                    self.assertEqual(
                        tuple(token.split("=", 1)[0] for token in error.detail.split()),
                        expected_names,
                    )

            treatment = v19_action_invalid_marker(
                strategy, slot=0, boundary="request-window",
                reason="transaction", failed_check="treatment-reserve",
                sent=5, responses=5, transaction=6,
                wds_drains=1, imsa_drains=1,
            )
            self.assertIsInstance(
                self.assert_v19_error(
                    v19_action_invalid_stream(
                        strategy, treatment, action_records=2
                    ),
                    strategy,
                    ErrorCode.NAS_AUTO_REGISTER_INVALID,
                ),
                V19ProjectionError,
            )

            slot_one_base = 5
            if strategy == POLL_NAS_TAIL_STRATEGY:
                common_response = v19_action_invalid_marker(
                    strategy, slot=1, boundary="request-window",
                    reason="serving-state", failed_check="request-response",
                    sent=slot_one_base + 1, responses=slot_one_base,
                    reserved=1, completed=1,
                    drains=2, transaction=8, wds_drains=1, imsa_drains=1,
                )
            else:
                common_response = v19_action_invalid_marker(
                    strategy, slot=1, boundary="request-window",
                    reason="unexpected-response",
                    failed_check="request-window-rx",
                    sent=5, responses=5, reserved=5, completed=1,
                    drains=2, transaction=11, wds_drains=1, imsa_drains=1,
                )
            self.assertIsInstance(
                self.assert_v19_error(
                    v19_action_invalid_stream(
                        strategy, common_response, action_records=3
                    ),
                    strategy,
                    ErrorCode.NAS_AUTO_REGISTER_INVALID,
                ),
                V19ProjectionError,
            )

            slot_two_base = 5 + contract["tail_sent_per_group"]
            slot_two_reserved = 1 + contract["tail_reserved_per_group"]
            impossible_latch = v19_action_invalid_marker(
                strategy, slot=2, boundary="request-window",
                reason="transport", failed_check="request-send",
                sent=slot_two_base, responses=slot_two_base,
                reserved=slot_two_reserved, completed=2,
                drains=4, legacy_one=1, transaction=11,
                wds_drains=1, imsa_drains=1,
            )
            self.assert_v19_error(
                v19_action_invalid_stream(
                    strategy, impossible_latch, action_records=4
                ),
                strategy,
                ErrorCode.NAS_AUTO_REGISTER_ORDER,
            )

            exact_owner_close = v19_action_invalid_marker(
                strategy, slot=7, boundary="owner-close",
                reason="transaction", failed_check="owner-close",
                sent=contract["total_sent"],
                responses=contract["total_responses"],
                reserved=contract["total_reserved"], completed=7,
                drains=15, transaction=31, wds_drains=1, imsa_drains=1,
            )
            self.assert_v19_error(
                v19_action_invalid_stream(
                    strategy, exact_owner_close, action_records=9
                ),
                strategy,
                ErrorCode.NAS_AUTO_REGISTER_ORDER,
            )
            failed_owner_predicate = v19_action_invalid_marker(
                strategy, slot=7, boundary="owner-close",
                reason="transaction", failed_check="owner-close",
                sent=contract["total_sent"] - 1,
                responses=contract["total_responses"] - 1,
                reserved=contract["total_reserved"], completed=7,
                drains=15, transaction=31, wds_drains=1, imsa_drains=1,
            )
            self.assertIsInstance(
                self.assert_v19_error(
                    v19_action_invalid_stream(
                        strategy, failed_owner_predicate, action_records=9
                    ),
                    strategy,
                    ErrorCode.NAS_AUTO_REGISTER_INVALID,
                ),
                V19ProjectionError,
            )

    def test_readiness_invalid_joins_prior_slots_and_rejects_unused_combinations(self) -> None:
        expected_names = (
            "strategy", "slot", "boundary", "reason", "failed_check",
            "readiness_status", "slots_completed", "registration_requests",
            "voice_requests", "response_successes", "registration_ready",
            "voice_ready_wwan", "imsa_next_transaction",
        )
        for strategy in NAS_STRATEGIES:
            cases = (
                (0, dict(
                    slot=0, boundary="registration-request",
                    reason="transport", failed_check="request-send",
                    completed=0, registration_requests=0, voice_requests=0,
                    responses=0, registration_ready=0, voice_ready=0,
                    transaction=3,
                )),
                (0, dict(
                    slot=0, boundary="registration-request",
                    reason="peer-mismatch", failed_check="request-window-rx",
                    completed=0, registration_requests=1, voice_requests=0,
                    responses=0, registration_ready=0, voice_ready=0,
                    transaction=4,
                )),
                (0, dict(
                    slot=0, boundary="registration-slot-end",
                    reason="wire-invalid", failed_check="slot-end-rx",
                    completed=0, registration_requests=1, voice_requests=0,
                    responses=1, registration_ready=1, voice_ready=0,
                    transaction=4,
                )),
                (1, dict(
                    slot=1, boundary="voice-request",
                    reason="response-shape", failed_check="request-response",
                    completed=1, registration_requests=1, voice_requests=1,
                    responses=1, registration_ready=1, voice_ready=0,
                    transaction=5,
                )),
                (2, dict(
                    slot=2, boundary="terminal", reason="transaction",
                    failed_check="terminal-transaction", completed=1,
                    registration_requests=1, voice_requests=1, responses=2,
                    registration_ready=1, voice_ready=1, transaction=5,
                )),
            )
            for credited, fields in cases:
                with self.subTest(strategy=strategy, fields=fields):
                    error = self.assert_v19_error(
                        v19_readiness_invalid_stream(
                            strategy,
                            v19_readiness_invalid_marker(strategy, **fields),
                            completed_slots=credited,
                        ),
                        strategy,
                        ErrorCode.NAS_AUTO_REGISTER_READINESS_INVALID,
                    )
                    self.assertIsInstance(error, V19ProjectionError)
                    self.assertEqual(
                        tuple(token.split("=", 1)[0] for token in error.detail.split()),
                        expected_names,
                    )

            no_prior_slot = v19_readiness_invalid_marker(
                strategy, slot=1, boundary="voice-request",
                reason="response-shape", failed_check="request-response",
                completed=1, registration_requests=1, voice_requests=1,
                responses=1, registration_ready=1, voice_ready=0,
                transaction=5,
            )
            self.assert_v19_error(
                v19_readiness_invalid_stream(
                    strategy, no_prior_slot, completed_slots=0
                ),
                strategy,
                ErrorCode.NAS_AUTO_REGISTER_READINESS_ORDER,
            )
            self_contradictory_terminal = v19_readiness_invalid_marker(
                strategy, slot=2, boundary="terminal", reason="transaction",
                failed_check="terminal-transaction", completed=2,
                registration_requests=1, voice_requests=1, responses=2,
                registration_ready=1, voice_ready=1, transaction=5,
            )
            self.assert_v19_error(
                v19_readiness_invalid_stream(
                    strategy, self_contradictory_terminal, completed_slots=2
                ),
                strategy,
                ErrorCode.NAS_AUTO_REGISTER_READINESS_ORDER,
            )

    def test_action_invalid_indication_credit_matches_each_receive_boundary(self) -> None:
        counts = (2, 2, 3, 3, 3, 3, 3, 3, 3)
        semantic_entry_wds = (
            b"ims_wds result=connection-continuity-invalid "
            b"phase=nas-auto-register attempt=-1 boundary=entry "
            b"status=disconnected reconfiguration=0 wrong_family=0 "
            b"recovered=0 current_connected=0 malformed=0 drain=0 "
            b"cause_shape=none basic_end=absent verbose_type=absent "
            b"verbose_end=absent bearer_age_5s_bucket=13 "
            b"final_age_3s_bucket=absent"
        )
        infrastructure_entry_wds = (
            b"ims_wds result=connection-continuity-invalid "
            b"phase=nas-auto-register attempt=-1 boundary=entry "
            b"status=connected reconfiguration=0 wrong_family=0 "
            b"recovered=0 current_connected=1 malformed=0 drain=1 "
            b"cause_shape=none basic_end=absent verbose_type=absent "
            b"verbose_end=absent bearer_age_5s_bucket=absent "
            b"final_age_3s_bucket=absent"
        )

        def assert_case(
            strategy: str,
            fields: dict[str, object],
            records: int,
            admitted: bool,
            *,
            checkpoint_counts: tuple[int, ...] = counts,
            entry_wds: bytes | None = None,
        ) -> None:
            marker = v19_action_invalid_marker(strategy, **fields)
            error = self.assert_v19_error(
                v19_action_invalid_stream(
                    strategy,
                    marker,
                    action_records=records,
                    indication_counts=checkpoint_counts,
                    entry_wds=entry_wds,
                ),
                strategy,
                (
                    ErrorCode.NAS_AUTO_REGISTER_INVALID
                    if admitted
                    else ErrorCode.NAS_AUTO_REGISTER_ORDER
                ),
            )
            if admitted:
                self.assertIsInstance(error, V19ProjectionError)
            else:
                self.assertNotIsInstance(error, V19ProjectionError)

        for strategy, contract in NAS_STRATEGIES.items():
            # No NAS receive exists before bind send or its deadline clock.
            initial_no_receive = (
                dict(
                    slot=-1, boundary="prefix-open",
                    reason="internal-contract", failed_check="internal-contract",
                    owner_closed=0,
                ),
                dict(
                    slot=-1, boundary="prefix-open", reason="transaction",
                    failed_check="internal-contract",
                ),
                dict(
                    slot=-1, boundary="prefix-open", reason="lookup",
                    failed_check="prefix-open", owner_closed=0,
                ),
                dict(
                    slot=-1, boundary="prefix-bind-response", reason="clock",
                    failed_check="prefix-bind-response",
                ),
                dict(
                    slot=-1, boundary="prefix-bind-response",
                    reason="transport", failed_check="prefix-bind-send",
                ),
            )
            for fields in initial_no_receive:
                assert_case(
                    strategy,
                    {**fields, "indications": 0},
                    0,
                    True,
                    checkpoint_counts=(0,) * 9,
                )
                assert_case(
                    strategy,
                    {**fields, "indications": 1},
                    0,
                    False,
                    checkpoint_counts=(0,) * 9,
                )

            # A response pump may consume indications before failing, and
            # every later prefix send/clock follows at least one such pump.
            bind_send = dict(
                slot=-1, boundary="prefix-bind-response", reason="transport",
                failed_check="prefix-bind-send", sent=0, responses=0,
                transaction=1, indications=1,
            )
            assert_case(
                strategy, bind_send, 0, False,
                checkpoint_counts=(0,) * 9,
            )
            bind_response = dict(
                slot=-1, boundary="prefix-bind-response",
                reason="response-shape", failed_check="prefix-bind-response",
                sent=1, responses=0, transaction=2, indications=1,
            )
            assert_case(
                strategy, bind_response, 0, True,
                checkpoint_counts=(0,) * 9,
            )
            for name, prior in (
                ("serving", 1),
                ("system", 2),
                ("signal", 3),
                ("rf-band", 4),
            ):
                prefix_boundary = f"prefix-{name}-response"
                for reason, check, sent, responses, transaction in (
                    ("transport", f"prefix-{name}-send", prior, prior,
                     prior + 1),
                    ("clock", f"prefix-{name}-response", prior, prior,
                     prior + 1),
                    ("response-shape", f"prefix-{name}-response", prior + 1,
                     prior, prior + 2),
                ):
                    assert_case(
                        strategy,
                        dict(
                            slot=-1, boundary=prefix_boundary, reason=reason,
                            failed_check=check, sent=sent, responses=responses,
                            transaction=transaction, indications=1,
                        ),
                        0,
                        True,
                        checkpoint_counts=(0,) * 9,
                    )
            assert_case(
                strategy,
                dict(
                    slot=-1, boundary="prefix-rf-band-response",
                    reason="transaction", failed_check="transaction",
                    sent=5, responses=5, transaction=6, indications=1,
                ),
                0,
                True,
                checkpoint_counts=(0,) * 9,
            )
            serving_send = dict(
                slot=-1, boundary="prefix-serving-response",
                reason="transport", failed_check="prefix-serving-send",
                sent=1, responses=1, transaction=2, indications=1,
            )
            assert_case(
                strategy, serving_send, 0, True,
                checkpoint_counts=(0,) * 9,
            )

            entry = dict(
                slot=-1, boundary="entry-imsa-drain", reason="imsa-drain",
                failed_check="entry-imsa-drain", sent=5, responses=5,
                transaction=6, owner_closed=1,
            )
            assert_case(strategy, {**entry, "indications": 2}, 1, True)
            assert_case(strategy, {**entry, "indications": 3}, 1, False)
            for fields, wds in (
                (
                    dict(
                        slot=-1, boundary="entry-wds-drain",
                        reason="wds-continuity",
                        failed_check="entry-wds-continuity", status=2,
                        sent=5, responses=5, transaction=6,
                        imsa_drains=1,
                    ),
                    semantic_entry_wds,
                ),
                (
                    dict(
                        slot=-1, boundary="entry-wds-drain",
                        reason="wds-drain", failed_check="entry-wds-drain",
                        sent=5, responses=5, transaction=6,
                        imsa_drains=1,
                    ),
                    infrastructure_entry_wds,
                ),
                (
                    dict(
                        slot=-1, boundary="origin", reason="clock",
                        failed_check="origin-clock", sent=5, responses=5,
                        transaction=6, wds_drains=1, imsa_drains=1,
                    ),
                    None,
                ),
            ):
                assert_case(
                    strategy,
                    {**fields, "indications": 2},
                    1,
                    True,
                    entry_wds=wds,
                )
                assert_case(
                    strategy,
                    {**fields, "indications": 3},
                    1,
                    False,
                    entry_wds=wds,
                )

            treatment = dict(
                slot=0, boundary="request-window", sent=5, responses=5,
                transaction=6, wds_drains=1, imsa_drains=1,
                reason="transaction", failed_check="treatment-reserve",
            )
            assert_case(strategy, {**treatment, "indications": 2}, 2, True)
            assert_case(strategy, {**treatment, "indications": 3}, 2, False)
            slot_zero_transaction = dict(
                slot=0, boundary="slot-start", reason="transaction",
                failed_check="transaction", sent=5, responses=5,
                transaction=6, wds_drains=1, imsa_drains=1,
            )
            assert_case(
                strategy,
                {**slot_zero_transaction, "indications": 2},
                2,
                True,
            )
            assert_case(
                strategy,
                {**slot_zero_transaction, "indications": 3},
                2,
                False,
            )
            base_sent = 5
            base = dict(
                slot=1, sent=base_sent, responses=base_sent,
                reserved=1, completed=1, drains=2,
                transaction=7, wds_drains=1, imsa_drains=1,
            )
            pre_receive_cases = [
                dict(
                    boundary="slot-start", reason="clock",
                    failed_check="slot-start-clock",
                ),
                dict(
                    boundary="slot-start", reason="deadline",
                    failed_check="slot-start-deadline",
                ),
            ]
            if strategy == POLL_NAS_TAIL_STRATEGY:
                pre_receive_cases.append(
                    dict(
                        boundary="request-window", reason="transaction",
                        failed_check="transaction",
                    )
                )
            pre_receive_cases.append(
                dict(
                    boundary="request-window",
                    reason=(
                        "transport"
                        if strategy == POLL_NAS_TAIL_STRATEGY
                        else "transaction"
                    ),
                    failed_check=(
                        "request-send"
                        if strategy == POLL_NAS_TAIL_STRATEGY
                        else "treatment-reserve"
                    ),
                )
            )
            for pre_receive in pre_receive_cases:
                fields = {**base, **pre_receive}
                assert_case(strategy, {**fields, "indications": 3}, 3, True)
                assert_case(strategy, {**fields, "indications": 4}, 3, False)

            # Once ordinal zero has completed, its response pump may account
            # for new indications before ordinal one's pre-send failures.
            after_first = {
                **base,
                "boundary": "request-window",
                "sent": (
                    base_sent + 1
                    if strategy == POLL_NAS_TAIL_STRATEGY
                    else base_sent
                ),
                "responses": (
                    base_sent + 1
                    if strategy == POLL_NAS_TAIL_STRATEGY
                    else base_sent
                ),
                "reserved": (
                    1 if strategy == POLL_NAS_TAIL_STRATEGY else 2
                ),
                "transaction": 8,
                "indications": (
                    4 if strategy == POLL_NAS_TAIL_STRATEGY else 3
                ),
            }
            later_checks = (
                (("transaction", "transaction"), ("request-send", "transport"))
                if strategy == POLL_NAS_TAIL_STRATEGY
                else (("treatment-reserve", "transaction"),)
            )
            for failed_check, reason in later_checks:
                assert_case(
                    strategy,
                    {
                        **after_first,
                        "failed_check": failed_check,
                        "reason": reason,
                    },
                    3,
                    True,
                )

            if strategy == POLL_NAS_TAIL_STRATEGY:
                response_failure = {
                    **base,
                    "boundary": "request-window",
                    "reason": "response-shape",
                    "failed_check": "request-response",
                    "sent": base_sent + 1,
                    "transaction": 8,
                    "indications": 4,
                }
            else:
                response_failure = {
                    **base,
                    "boundary": "request-window",
                    "reason": "unexpected-response",
                    "failed_check": "request-window-rx",
                    "reserved": 5,
                    "transaction": 11,
                    "indications": 4,
                }
            assert_case(strategy, response_failure, 3, True)
            assert_case(
                strategy,
                {
                    **response_failure,
                    "reason": "indication-cap",
                    "indications": 63,
                },
                3,
                False,
            )
            assert_case(
                strategy,
                {
                    **response_failure,
                    "reason": "indication-cap",
                    "indications": 64,
                },
                3,
                True,
            )

            full_sent = base_sent + contract["tail_sent_per_group"]
            full_responses = base_sent + contract["tail_responses_per_group"]
            full_reserved = 1 + contract["tail_reserved_per_group"]
            after_responses = dict(
                slot=1, sent=full_sent, responses=full_responses,
                reserved=full_reserved, completed=1,
                transaction=11, wds_drains=1, imsa_drains=1, indications=4,
            )
            for boundary, reason, check, drains, completed in (
                ("request-window", "wire-invalid", "request-window-rx", 2, 1),
                ("rx-cutoff", "wire-invalid", "rx-cutoff-rx", 3, 1),
                ("slot-end", "deadline", "slot-end-deadline", 4, 1),
                ("slot-end", "transaction", "transaction", 4, 2),
            ):
                assert_case(
                    strategy,
                    {
                        **after_responses,
                        "boundary": boundary,
                        "reason": reason,
                        "failed_check": check,
                        "drains": drains,
                        "completed": completed,
                    },
                    3,
                    True,
                )
            for boundary, check, drains in (
                ("request-window", "request-window-deadline", 2),
                ("rx-cutoff", "rx-cutoff-deadline", 3),
            ):
                assert_case(
                    strategy,
                    {
                        **after_responses,
                        "boundary": boundary,
                        "reason": "deadline",
                        "failed_check": check,
                        "drains": drains,
                    },
                    3,
                    False,
                )

            cutoff = dict(
                slot=7, boundary="window-end", reason="wire-invalid",
                failed_check="window-end-rx", sent=contract["total_sent"],
                responses=contract["total_responses"],
                reserved=contract["total_reserved"], completed=7, drains=14,
                indications=4, transaction=31, wds_drains=1, imsa_drains=1,
            )
            assert_case(strategy, cutoff, 9, True)
            assert_case(
                strategy, {**cutoff, "indications": 2}, 9, False
            )
            for check, reason in (
                ("window-end-clock", "clock"),
                ("window-end-deadline", "deadline"),
            ):
                assert_case(
                    strategy,
                    {**cutoff, "failed_check": check, "reason": reason},
                    9,
                    False,
                )
            owner = {
                **cutoff,
                "boundary": "owner-close",
                "reason": "transaction",
                "failed_check": "owner-close",
                "sent": contract["total_sent"] - 1,
                "responses": contract["total_responses"] - 1,
                "drains": 15,
            }
            assert_case(strategy, owner, 9, True)

    def test_schedule_cursor_reservation_order_and_latched_state_fail_closed(self) -> None:
        mutations = (
            (b"slot_ms=9000", b"slot_ms=9001"),
            (b"request_window_ms=900", b"request_window_ms=899"),
            (b"rx_cutoff_ms=1000", b"rx_cutoff_ms=1001"),
            (b"tail_cutoff_ms=63000", b"tail_cutoff_ms=62999"),
            (b"horizon_ms=111000", b"horizon_ms=110999"),
            (b"nas_drain_checkpoints=8", b"nas_drain_checkpoints=9"),
            (b"nas_next_transaction=19", b"nas_next_transaction=20"),
            (b"nas_slots_completed=7 nas_drain_checkpoints=15", b"nas_slots_completed=6 nas_drain_checkpoints=15"),
            (b"owner_closed=1", b"owner_closed=0"),
        )
        for strategy in NAS_STRATEGIES:
            contract = NAS_STRATEGIES[strategy]
            clean = v19_stream(
                strategy,
                legacy_one_from_slot=(
                    2 if strategy == POLL_NAS_TAIL_STRATEGY else None
                ),
            )
            self.assert_v19_error(
                clean.replace(
                    (
                        "nas_auto_register phase=slot "
                        f"strategy={strategy} slot=2 boundary=slot-end"
                    ).encode("ascii"),
                    (
                        "nas_auto_register phase=slot "
                        f"strategy={strategy} slot=3 boundary=slot-end"
                    ).encode("ascii"),
                    1,
                ),
                strategy,
                ErrorCode.NAS_AUTO_REGISTER_ORDER,
            )
            for old, new in mutations:
                with self.subTest(strategy=strategy, old=old):
                    self.assert_v19_error(
                        clean.replace(old, new, 1),
                        strategy,
                        ErrorCode.NAS_AUTO_REGISTER_SHAPE
                        if old in {
                            b"slot_ms=9000", b"request_window_ms=900",
                            b"rx_cutoff_ms=1000", b"tail_cutoff_ms=63000",
                            b"horizon_ms=111000", b"owner_closed=1",
                        }
                        else (
                            ErrorCode.NAS_AUTO_REGISTER_ORDER
                            if old.startswith(b"nas_auto_register phase=slot")
                            else ErrorCode.NAS_AUTO_REGISTER_SHAPE
                        ),
                    )
            strategy_bytes = strategy.encode("ascii")
            axis_mutations = (
                (
                    b"nas_auto_register phase=slot strategy="
                    + strategy_bytes
                    + b" slot=0 boundary=slot-end request_sent=0",
                    b"nas_auto_register phase=slot strategy="
                    + strategy_bytes
                    + b" slot=0 boundary=slot-end request_sent=1",
                ),
                (
                    b"slot=0 boundary=slot-end request_sent=0 "
                    b"response_successes=0 transaction_reserved=1",
                    b"slot=0 boundary=slot-end request_sent=0 "
                    b"response_successes=1 transaction_reserved=1",
                ),
                (
                    b"slot=0 boundary=slot-end request_sent=0 "
                    b"response_successes=0 transaction_reserved=1",
                    b"slot=0 boundary=slot-end request_sent=0 "
                    b"response_successes=0 transaction_reserved=0",
                ),
            )
            for old, new in axis_mutations:
                with self.subTest(strategy=strategy, axis=old):
                    self.assert_v19_error(
                        clean.replace(old, new, 1), strategy,
                        ErrorCode.NAS_AUTO_REGISTER_ORDER,
                    )
            canonical_latch = int(strategy == POLL_NAS_TAIL_STRATEGY)
            old_tail = (
                f"slot=3 boundary=slot-end "
                f"request_sent={contract['tail_sent_per_group']} "
                f"response_successes={contract['tail_responses_per_group']} "
                f"transaction_reserved={contract['tail_reserved_per_group']} "
                f"nas_legacy_registration_one={canonical_latch}"
            ).encode("ascii")
            self.assert_v19_error(
                clean.replace(
                    old_tail,
                    old_tail.replace(
                        f"nas_legacy_registration_one={canonical_latch}".encode(),
                        f"nas_legacy_registration_one={1 - canonical_latch}".encode(),
                    ),
                    1,
                ),
                strategy,
                ErrorCode.NAS_AUTO_REGISTER_ORDER,
            )

    def test_continuity_result_is_derived_and_readiness_is_post_survival_only(self) -> None:
        for strategy in NAS_STRATEGIES:
            target = v19_stream(strategy, result="target-disconnected", boundary="final-entry", slot=0)
            self.assert_v19_error(
                target.replace(b"result=target-disconnected", b"result=non-target", 1),
                strategy,
                ErrorCode.NAS_AUTO_REGISTER_CONTINUITY_SHAPE,
            )
            survival = v19_stream(strategy)
            readiness = next(
                line for line in survival.splitlines()
                if line.startswith(b"nas_auto_register_readiness phase=slot ")
            )
            self.assert_v19_error(
                target.replace(
                    b"qmi_cellular_done ", readiness + b"\nqmi_cellular_done ", 1
                ),
                strategy,
                ErrorCode.NAS_AUTO_REGISTER_READINESS_ORDER,
            )
            self.assert_v19_error(
                survival.replace(
                    b"slot=1 boundary=slot-end query=voice",
                    b"slot=1 boundary=slot-end query=registration",
                    1,
                ),
                strategy,
                ErrorCode.NAS_AUTO_REGISTER_READINESS_ORDER,
            )
            self.assert_v19_error(
                survival.replace(
                    b"slot=1 boundary=slot-end query=voice response_success=1 registration_ready=1",
                    b"slot=1 boundary=slot-end query=voice response_success=1 registration_ready=0",
                    1,
                ),
                strategy,
                ErrorCode.NAS_AUTO_REGISTER_READINESS_ORDER,
            )

    def test_done_status_joins_mixed_schema_and_exact_line_endings(self) -> None:
        for strategy in NAS_STRATEGIES:
            clean = v19_stream(strategy)
            for old, new in (
                (b"nas_action_status=0", b"nas_action_status=1"),
                (
                    b"nas_continuity_status=0",
                    b"nas_continuity_status=2",
                ),
                (
                    b"nas_readiness_status=0",
                    b"nas_readiness_status=2",
                ),
            ):
                with self.subTest(strategy=strategy, join=old):
                    self.assert_v19_error(
                        clean.replace(old, new, 1),
                        strategy,
                        ErrorCode.CALL_DONE_SHAPE,
                    )
            mixed = clean.replace(
                v19_action_lines(strategy)[0] + b"\n",
                b"legacy_nas_terminal phase=serving outcome=success attempts=7 "
                b"nas_serving_observation=0 nas_legacy_registration_one=0\n",
                1,
            )
            self.assert_v19_error(mixed, strategy, ErrorCode.NAS_AUTO_REGISTER_ORDER)
            crlf = clean.replace(b"\n", b"\r\n")
            self.assertEqual(
                reduced_v19(crlf, strategy)["nas_auto_register_cutoff"], 1
            )
            self.assert_v19_error(
                clean.rstrip(b"\n"), strategy, ErrorCode.INPUT_LINE_BOUND
            )
            self.assert_v19_error(
                clean.replace(b"\n", b"\r\r\n", 1),
                strategy,
                ErrorCode.INPUT_LINE_BOUND,
            )

    def test_all_terminal_outcomes_and_latches_keep_exact_105_success_fields(self) -> None:
        outcomes = (
            ("survived", "final-cutoff", 16),
            ("target-disconnected", "final-entry", 0),
            ("non-target", "slot-post-subslots", 7),
        )
        for strategy in NAS_STRATEGIES:
            for result, boundary, slot in outcomes:
                allowed_latches = (
                    (0, 1)
                    if strategy == POLL_NAS_TAIL_STRATEGY
                    else (0,)
                )
                for legacy_one in allowed_latches:
                    with self.subTest(
                        strategy=strategy,
                        result=result,
                        legacy_one=legacy_one,
                    ):
                        source = v19_stream(
                            strategy,
                            result=result,
                            boundary=boundary,
                            slot=slot,
                            legacy_one_from_slot=(1 if legacy_one else None),
                        )
                        output = reduce_v19_stream(
                            BytesIO(source),
                            V19_EXPERIMENT,
                            strategy,
                            V19_HOST_REDUCTION_CONTRACT,
                        )
                        self.assertEqual(len(output.splitlines()), 105)
                        self.assertEqual(
                            tuple(
                                line.split(b"=", 1)[0].decode("ascii")
                                for line in output.splitlines()
                            ),
                            V19_OUTPUT_ORDER,
                        )
                        values = reduced_v19(source, strategy)
                        self.assertEqual(
                            values["nas_auto_register_continuity_survived"],
                            int(result == "survived"),
                        )
                        self.assertEqual(
                            values["nas_auto_register_primary_disconnect"],
                            int(result == "target-disconnected"),
                        )
                        self.assertEqual(
                            values["nas_auto_register_non_target_semantic"],
                            int(result == "non-target"),
                        )
                        self.assertEqual(
                            values["nas_legacy_registration_one"],
                            legacy_one,
                        )

    def test_real_no_action_done_tuples_name_the_first_closed_gate(self) -> None:
        cases = (
            (
                "dms",
                {"dms": 1, "pre_status": 3, "wds": 1},
                {
                    "pre_window_entry_blocker": "not-reached",
                    "dms_success": "0",
                    "imsa_pre_window_status": "3",
                },
            ),
            (
                "pre-window",
                {"dms": 0, "pre_status": 3, "wds": 1},
                {
                    "pre_window_entry_blocker": "ims-wds-prefix",
                    "dms_success": "1",
                    "imsa_pre_window_status": "3",
                },
            ),
            (
                "post-general-wds",
                {"dms": 0, "pre_status": 0, "wds": 1},
                {
                    "pre_window_entry_blocker": "none",
                    "dms_success": "1",
                    "post_general_wds_success": "0",
                },
            ),
        )
        for strategy in NAS_STRATEGIES:
            for gate, arguments, expected in cases:
                with self.subTest(strategy=strategy, gate=gate):
                    source = v19_no_action_stream(strategy, **arguments)
                    if arguments["pre_status"] == 3:
                        self.assertNotIn(b"imsa_pre_window phase=", source)
                    fields = self.assert_v19_cellular_invalid(
                        source, strategy, gate
                    )
                    self.assertEqual(fields["action_state"], "before-prefix")
                    self.assertEqual(fields["action_slots_completed"], "0")
                    self.assertEqual(
                        fields["continuity_state"], "before-entry"
                    )
                    self.assertEqual(fields["continuity_result"], "absent")
                    self.assertEqual(fields["readiness_slots_completed"], "0")
                    self.assertEqual(fields["nas_action_status"], "3")
                    self.assertEqual(fields["nas_continuity_status"], "4")
                    self.assertEqual(fields["nas_readiness_status"], "2")
                    self.assertEqual(fields["nas_serving_observation"], "1")
                    self.assertEqual(fields["nas_legacy_registration_one"], "0")
                    self.assertEqual(
                        fields["expected_nas_legacy_registration_one"], "0"
                    )
                    self.assertEqual(fields["cellular_fixed_failure"], "none")
                    for name, value in expected.items():
                        self.assertEqual(fields[name], value)

    def test_only_four_reachable_gates_and_two_fixed_tokens_are_public(self) -> None:
        self.assertEqual(
            V19_CELLULAR_DONE_INVALID_FAILED_GATES,
            frozenset(
                {"dms", "pre-window", "post-general-wds", "cellular-fixed"}
            ),
        )
        self.assertEqual(
            V19_CELLULAR_DONE_INVALID_ACTION_STATES,
            frozenset({"before-prefix", "cutoff"}),
        )
        self.assertEqual(
            V19_CELLULAR_DONE_INVALID_CONTINUITY_STATES,
            frozenset({"before-entry", "terminal"}),
        )
        self.assertEqual(
            V19_CELLULAR_DONE_INVALID_FIXED_FAILURES,
            ("none", "syshealth"),
        )
        for strategy in NAS_STRATEGIES:
            for result, boundary, slot in (
                ("survived", "final-cutoff", 16),
                ("target-disconnected", "final-entry", 0),
                ("non-target", "slot-start", 4),
            ):
                with self.subTest(strategy=strategy, result=result):
                    fields = self.assert_v19_cellular_invalid(
                        v22_terminal_cellular_fixed_stream(
                            strategy,
                            result=result,
                            boundary=boundary,
                            slot=slot,
                        ),
                        strategy,
                        "cellular-fixed",
                    )
                    self.assertEqual(
                        fields["cellular_fixed_failure"], "syshealth"
                    )
                    self.assertEqual(fields["action_state"], "cutoff")
                    self.assertEqual(fields["continuity_state"], "terminal")
                    self.assertEqual(fields["continuity_result"], result)

            for key in (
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
                "ui_config",
                "ui_proof",
            ):
                with self.subTest(strategy=strategy, impossible_fixed=key):
                    self.assert_v19_error(
                        v19_replace_done_fields(
                            v19_stream(strategy), cellular={key: 1}
                        ),
                        strategy,
                        (
                            ErrorCode.CELLULAR_DONE_SHAPE
                            if key in {"ui_config", "ui_proof"}
                            else ErrorCode.NAS_AUTO_REGISTER_ORDER
                        ),
                    )

    def test_impossible_done_joins_and_call_tail_are_code_only(self) -> None:
        for strategy in NAS_STRATEGIES:
            clean = v19_stream(strategy)
            for key, value in (
                ("nas_action_status", 1),
                ("nas_continuity_status", 2),
                ("nas_readiness_status", 2),
            ):
                with self.subTest(strategy=strategy, mirror=key):
                    self.assert_v19_error(
                        v19_replace_done_fields(
                            clean, cellular={key: value}
                        ),
                        strategy,
                        ErrorCode.CALL_DONE_SHAPE,
                    )
                    self.assert_v19_error(
                        v19_replace_done_fields(
                            clean,
                            cellular={key: value},
                            call={key: value},
                        ),
                        strategy,
                        ErrorCode.NAS_AUTO_REGISTER_ORDER,
                    )
            for key, value in (
                ("nas_serving_observation", 1),
                ("nas_legacy_registration_one", 1),
                ("dms", 1),
                ("wds", 1),
            ):
                with self.subTest(strategy=strategy, terminal=key):
                    self.assert_v19_error(
                        v19_replace_done_fields(
                            clean, cellular={key: value}
                        ),
                        strategy,
                        ErrorCode.NAS_AUTO_REGISTER_ORDER,
                    )
            for key, value in (
                ("dfs_socket_prepare", 0),
                ("dfs_sockets", 0),
                ("prerequisites_ok", 1),
                ("dial_authorization", 0),
                ("outgoing_call", 0),
                ("incoming_call", 0),
            ):
                with self.subTest(strategy=strategy, call_tail=key):
                    self.assert_v19_error(
                        v19_replace_done_fields(
                            clean, call={key: value}
                        ),
                        strategy,
                        ErrorCode.CALL_DONE_SHAPE,
                    )
    def test_v25_marker_exports_adjacency_and_cardinality_are_exact(self) -> None:
        self.assertEqual(
            V22_CELLULAR_DONE_INVALID_MARKER_PREFIX,
            b"nas_auto_register_cellular_done phase=invalid ",
        )
        self.assertEqual(
            V22_CELLULAR_DONE_INVALID_MARKER_FAMILY,
            "nas-auto-register-cellular-done-invalid-v1",
        )
        self.assertEqual(
            V22_CELLULAR_DONE_INVALID_FIELD_ORDER,
            "cellular-done-invalid-17-field-order-v1",
        )
        self.assertEqual(V22_CELLULAR_DONE_INVALID_FIELD_COUNT, 17)
        self.assertEqual(
            V22_CELLULAR_DONE_INVALID_FIELD_NAMES,
            V19_CELLULAR_DONE_INVALID_FIELD_NAMES,
        )
        self.assertEqual(
            V22_CELLULAR_DONE_INVALID_FAILED_GATES,
            V19_CELLULAR_DONE_INVALID_FAILED_GATES,
        )
        self.assertEqual(
            V22_CELLULAR_DONE_INVALID_FIELD_COUNT,
            len(V19_CELLULAR_DONE_INVALID_FIELD_NAMES),
        )
        self.assertEqual(
            V22_CELLULAR_DONE_INVALID_CARDINALITY,
            "exactly-one-on-projected-failure-otherwise-zero",
        )
        self.assertEqual(
            (
                V23_CELLULAR_DONE_INVALID_MARKER_PREFIX,
                V23_CELLULAR_DONE_INVALID_MARKER_FAMILY,
                V23_CELLULAR_DONE_INVALID_FIELD_NAMES,
                V23_CELLULAR_DONE_INVALID_FAILED_GATES,
                V23_CELLULAR_DONE_INVALID_FIELD_ORDER,
                V23_CELLULAR_DONE_INVALID_FIELD_COUNT,
                V23_CELLULAR_DONE_INVALID_CARDINALITY,
            ),
            (
                V22_CELLULAR_DONE_INVALID_MARKER_PREFIX,
                V22_CELLULAR_DONE_INVALID_MARKER_FAMILY,
                V22_CELLULAR_DONE_INVALID_FIELD_NAMES,
                V22_CELLULAR_DONE_INVALID_FAILED_GATES,
                V22_CELLULAR_DONE_INVALID_FIELD_ORDER,
                V22_CELLULAR_DONE_INVALID_FIELD_COUNT,
                V22_CELLULAR_DONE_INVALID_CARDINALITY,
            ),
        )
        self.assertEqual(
            V25_CELLULAR_DONE_INVALID_MARKER_PREFIX,
            V23_CELLULAR_DONE_INVALID_MARKER_PREFIX,
        )
        self.assertEqual(
            V25_CELLULAR_DONE_INVALID_MARKER_FAMILY,
            V23_CELLULAR_DONE_INVALID_MARKER_FAMILY,
        )
        self.assertEqual(
            V25_CELLULAR_DONE_INVALID_FIELD_NAMES,
            (
                *V23_CELLULAR_DONE_INVALID_FIELD_NAMES[:2],
                "pre_window_entry_blocker",
                *V23_CELLULAR_DONE_INVALID_FIELD_NAMES[2:],
            ),
        )
        self.assertEqual(
            V25_CELLULAR_DONE_INVALID_FAILED_GATES,
            V23_CELLULAR_DONE_INVALID_FAILED_GATES,
        )
        self.assertEqual(
            V25_CELLULAR_DONE_INVALID_PRE_WINDOW_ENTRY_BLOCKERS,
            (
                "not-reached",
                "ims-wds-prefix",
                "dfs-policy-prefix",
                "post-dfs-settings",
                "none",
            ),
        )
        self.assertEqual(
            V25_CELLULAR_DONE_INVALID_FIELD_ORDER,
            "cellular-done-invalid-18-field-order-v2",
        )
        self.assertEqual(V25_CELLULAR_DONE_INVALID_FIELD_COUNT, 18)
        self.assertEqual(
            V25_CELLULAR_DONE_INVALID_FIELD_COUNT,
            len(V25_CELLULAR_DONE_INVALID_FIELD_NAMES),
        )
        self.assertEqual(
            V25_CELLULAR_DONE_INVALID_CARDINALITY,
            V23_CELLULAR_DONE_INVALID_CARDINALITY,
        )
        self.assertEqual(
            V25_CELLULAR_DONE_INVALID_PROJECTION,
            "producer-marker-joined-closed-first-gate-"
            "pre-entry-blocker-no-raw-v2",
        )
        for strategy in NAS_STRATEGIES:
            source = v19_no_action_stream(
                strategy, dms=1, pre_status=3, wds=1
            )
            lines = source.splitlines()
            marker_index = next(
                index
                for index, line in enumerate(lines)
                if line.startswith(V22_CELLULAR_DONE_INVALID_MARKER_PREFIX)
            )
            self.assertTrue(lines[marker_index + 1].startswith(
                b"qmi_cellular_done "
            ))
            self.assertTrue(lines[marker_index + 2].startswith(
                b"qmi_call_done "
            ))
            late_syshealth = self.assert_v19_cellular_invalid(
                v19_replace_done_fields(
                    source, cellular={"syshealth": 1}
                ),
                strategy,
                "dms",
            )
            self.assertEqual(
                late_syshealth["cellular_fixed_failure"], "none"
            )
            marker = lines[marker_index]
            cellular = lines[marker_index + 1]
            call = lines[marker_index + 2]
            without_marker = b"\n".join(
                (*lines[:marker_index], *lines[marker_index + 1 :])
            ) + b"\n"
            duplicate = source.replace(
                marker + b"\n", marker + b"\n" + marker + b"\n", 1
            )
            interposed = source.replace(
                marker + b"\n" + cellular + b"\n",
                marker + b"\nqmi_cellular_mode hidden=1\n" + cellular + b"\n",
                1,
            )
            marker_after_cellular = source.replace(
                marker + b"\n" + cellular + b"\n" + call + b"\n",
                cellular + b"\n" + marker + b"\n" + call + b"\n",
                1,
            )
            for name, damaged in (
                ("missing", without_marker),
                ("duplicate", duplicate),
                ("interposed", interposed),
                ("after-cellular", marker_after_cellular),
            ):
                with self.subTest(strategy=strategy, damage=name):
                    self.assert_v19_error(
                        damaged, strategy, ErrorCode.NAS_AUTO_REGISTER_ORDER
                    )
            clean = v19_stream(strategy)
            self.assertNotIn(V22_CELLULAR_DONE_INVALID_MARKER_PREFIX, clean)
            self.assertEqual(len(reduced_v19(clean, strategy)), 105)
            terminal_missing = v19_replace_done_fields(
                clean, cellular={"syshealth": 1}
            )
            self.assert_v19_error(
                terminal_missing,
                strategy,
                ErrorCode.NAS_AUTO_REGISTER_ORDER,
            )

    def test_v25_marker_all_18_fields_and_grammar_are_exact(self) -> None:
        alternatives = {
            "strategy": RESERVE_NAS_TAIL_STRATEGY,
            "failed_gate": "pre-window",
            "pre_window_entry_blocker": "none",
            "action_state": "cutoff",
            "action_slots_completed": "7",
            "continuity_state": "terminal",
            "continuity_result": "survived",
            "readiness_slots_completed": "2",
            "dms_success": "1",
            "imsa_pre_window_status": "0",
            "post_general_wds_success": "1",
            "nas_action_status": "0",
            "nas_continuity_status": "0",
            "nas_readiness_status": "0",
            "nas_serving_observation": "0",
            "nas_legacy_registration_one": "1",
            "expected_nas_legacy_registration_one": "1",
            "cellular_fixed_failure": "syshealth",
        }
        for strategy in NAS_STRATEGIES:
            alternatives["strategy"] = next(
                other for other in NAS_STRATEGIES if other != strategy
            )
            source = v19_no_action_stream(
                strategy, dms=1, pre_status=3, wds=1
            )
            for field in V25_CELLULAR_DONE_INVALID_FIELD_NAMES:
                with self.subTest(strategy=strategy, field=field):
                    self.assert_v19_error(
                        v22_replace_marker_field(
                            source, field, alternatives[field]
                        ),
                        strategy,
                        ErrorCode.NAS_AUTO_REGISTER_ORDER,
                    )
            marker = next(
                line
                for line in source.splitlines()
                if line.startswith(V22_CELLULAR_DONE_INVALID_MARKER_PREFIX)
            )
            malformed_markers = (
                marker.replace(
                    b"action_slots_completed=0",
                    b"action_slots_completed=00",
                    1,
                ),
                marker.replace(b" failed_gate=dms", b"", 1),
                marker + b" failed_gate=dms",
                marker.replace(
                    b"failed_gate=dms pre_window_entry_blocker=not-reached",
                    b"pre_window_entry_blocker=not-reached failed_gate=dms",
                    1,
                ),
            )
            for index, malformed in enumerate(malformed_markers):
                with self.subTest(strategy=strategy, malformed=index):
                    self.assert_v19_error(
                        source.replace(marker, malformed, 1),
                        strategy,
                        ErrorCode.NAS_AUTO_REGISTER_SHAPE,
                    )

    def test_v25_blocker_gate_relation_is_exhaustive_for_both_arms(self) -> None:
        blockers = V25_CELLULAR_DONE_INVALID_PRE_WINDOW_ENTRY_BLOCKERS
        allowed = {
            "dms": {"not-reached"},
            "pre-window": {
                "ims-wds-prefix", "dfs-policy-prefix", "post-dfs-settings",
            },
            "post-general-wds": {"none"},
            "cellular-fixed": {"none"},
        }
        for strategy in NAS_STRATEGIES:
            sources = {
                "dms": v19_no_action_stream(
                    strategy, dms=1, pre_status=3, wds=1
                ),
                "pre-window": v19_no_action_stream(
                    strategy, dms=0, pre_status=3, wds=1
                ),
                "post-general-wds": v19_no_action_stream(
                    strategy, dms=0, pre_status=0, wds=1
                ),
                "cellular-fixed": v22_terminal_cellular_fixed_stream(
                    strategy,
                    result="survived",
                    boundary="final-cutoff",
                    slot=16,
                ),
            }
            for gate, source in sources.items():
                for blocker in blockers:
                    candidate = v22_replace_marker_field(
                        source, "pre_window_entry_blocker", blocker
                    )
                    with self.subTest(
                        strategy=strategy, gate=gate, blocker=blocker
                    ):
                        if blocker in allowed[gate]:
                            fields = self.assert_v19_cellular_invalid(
                                candidate, strategy, gate
                            )
                            self.assertEqual(
                                fields["pre_window_entry_blocker"], blocker
                            )
                        else:
                            self.assert_v19_error(
                                candidate,
                                strategy,
                                ErrorCode.NAS_AUTO_REGISTER_ORDER,
                            )

    def test_v25_blocker_domain_order_and_old_marker_fail_closed(self) -> None:
        for strategy in NAS_STRATEGIES:
            source = v19_no_action_stream(
                strategy, dms=0, pre_status=3, wds=1
            )
            marker = next(
                line
                for line in source.splitlines()
                if line.startswith(V25_CELLULAR_DONE_INVALID_MARKER_PREFIX)
            )
            for value in (
                "", "0", "private", "IMS-WDS-PREFIX", "ims_wds_prefix",
                "post-dfs-settings-extra",
            ):
                with self.subTest(strategy=strategy, value=value):
                    self.assert_v19_error(
                        v22_replace_marker_field(
                            source, "pre_window_entry_blocker", value
                        ),
                        strategy,
                        ErrorCode.NAS_AUTO_REGISTER_SHAPE,
                    )
            token = b" pre_window_entry_blocker=ims-wds-prefix"
            malformed = (
                marker.replace(token, b"", 1),
                marker.replace(token, token + token, 1),
                marker.replace(
                    b"failed_gate=pre-window" + token,
                    token[1:] + b" failed_gate=pre-window",
                    1,
                ),
                marker + b" pre_window_entry_blocker=ims-wds-prefix",
            )
            for index, damaged_marker in enumerate(malformed):
                with self.subTest(strategy=strategy, ordering=index):
                    self.assert_v19_error(
                        source.replace(marker, damaged_marker, 1),
                        strategy,
                        ErrorCode.NAS_AUTO_REGISTER_SHAPE,
                    )
            old_marker = v23_cellular_done_invalid_marker(
                strategy, "pre-window"
            )
            self.assert_v19_error(
                source.replace(marker, old_marker, 1),
                strategy,
                ErrorCode.NAS_AUTO_REGISTER_SHAPE,
            )
            self.assert_v19_error(
                source.replace(
                    marker + b"\n",
                    old_marker + b"\n" + marker + b"\n",
                    1,
                ),
                strategy,
                ErrorCode.NAS_AUTO_REGISTER_SHAPE,
            )

    def test_v25_separate_projection_argument_rejects_v24_contracts(self) -> None:
        for strategy in NAS_STRATEGIES:
            source = v19_stream(strategy)
            for projection in (None, "producer-marker-joined-closed-v1"):
                with self.subTest(strategy=strategy, projection=projection):
                    with self.assertRaises(ReduceError) as raised:
                        _reduce_v25_stream(
                            BytesIO(source),
                            V19_EXPERIMENT,
                            strategy,
                            V19_HOST_REDUCTION_CONTRACT,
                            projection,
                        )
                    self.assertEqual(
                        raised.exception.code, ErrorCode.CELLULAR_DONE_SHAPE
                    )
            old_cli = subprocess.run(
                [
                    sys.executable, "-I", "-S", str(REDUCER),
                    V19_EXPERIMENT, strategy, V19_HOST_REDUCTION_CONTRACT,
                ],
                input=source,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                check=False,
            )
            self.assertEqual(old_cli.returncode, 1)
            self.assertEqual(old_cli.stdout, b"")
            self.assertEqual(
                old_cli.stderr,
                b"native IMS diagnostic reduction failed "
                b"code=experiment_contract\n",
            )
            wrong_cli = subprocess.run(
                [
                    sys.executable, "-I", "-S", str(REDUCER),
                    V19_EXPERIMENT, strategy, V19_HOST_REDUCTION_CONTRACT,
                    "producer-marker-joined-closed-v1",
                ],
                input=source,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                check=False,
            )
            self.assertEqual(wrong_cli.returncode, 1)
            self.assertEqual(wrong_cli.stdout, b"")
            self.assertEqual(
                wrong_cli.stderr,
                b"native IMS diagnostic reduction failed "
                b"code=experiment_contract\n",
            )

    def test_v23_terminal_marker_covers_strategy_expected_latches_and_all_outcomes(self) -> None:
        outcomes = (
            ("survived", "final-cutoff", 16),
            ("target-disconnected", "final-entry", 0),
            ("non-target", "slot-start", 4),
        )
        for strategy in NAS_STRATEGIES:
            for result, boundary, slot in outcomes:
                allowed_latches = (
                    (0, 1)
                    if strategy == POLL_NAS_TAIL_STRATEGY
                    else (0,)
                )
                for legacy_one in allowed_latches:
                    with self.subTest(
                        strategy=strategy,
                        result=result,
                        legacy_one=legacy_one,
                    ):
                        source = v22_terminal_cellular_fixed_stream(
                            strategy,
                            result=result,
                            boundary=boundary,
                            slot=slot,
                            legacy_one_from_slot=(1 if legacy_one else None),
                        )
                        fields = self.assert_v19_cellular_invalid(
                            source, strategy, "cellular-fixed"
                        )
                        self.assertEqual(fields["continuity_result"], result)
                        self.assertEqual(
                            fields["nas_legacy_registration_one"],
                            str(legacy_one),
                        )
                        self.assertEqual(
                            fields["expected_nas_legacy_registration_one"],
                            str(legacy_one),
                        )
        reserve_latch = v22_terminal_cellular_fixed_stream(
            RESERVE_NAS_TAIL_STRATEGY,
            result="survived",
            boundary="final-cutoff",
            slot=16,
            legacy_one_from_slot=1,
        )
        self.assert_v19_error(
            reserve_latch,
            RESERVE_NAS_TAIL_STRATEGY,
            ErrorCode.NAS_AUTO_REGISTER_ORDER,
        )

    def test_v22_marker_is_absent_from_earlier_structured_failures(self) -> None:
        pre_marker = v17_pre_invalid(
            QUIET_PRE_STRATEGY,
            -1,
            "entry",
            "internal-contract",
            "internal-contract",
            (0, 0, 0, 0, 0, 0, 0, 3),
        )
        for strategy in NAS_STRATEGIES:
            action_marker = v19_action_invalid_marker(
                strategy,
                slot=-1,
                boundary="prefix-open",
                reason="lookup",
                failed_check="prefix-open",
                transaction=1,
                owner_closed=0,
            )
            readiness_marker = v19_readiness_invalid_marker(
                strategy,
                slot=0,
                boundary="registration-request",
                reason="transport",
                failed_check="request-send",
                completed=0,
                registration_requests=0,
                voice_requests=0,
                responses=0,
                registration_ready=0,
                voice_ready=0,
                transaction=3,
            )
            cases = (
                (
                    SOLE_THROUGH_POST_DFS + pre_marker + b"\n",
                    pre_marker,
                ),
                (
                    v19_action_invalid_stream(strategy, action_marker),
                    action_marker,
                ),
                (
                    v19_continuity_invalid_stream(
                        strategy, "final-entry", 0
                    ),
                    next(
                        line
                        for line in v19_continuity_invalid_stream(
                            strategy, "final-entry", 0
                        ).splitlines()
                        if line.startswith(
                            b"nas_auto_register_continuity phase=invalid "
                        )
                    ),
                ),
                (
                    v19_readiness_invalid_stream(
                        strategy, readiness_marker, completed_slots=0
                    ),
                    readiness_marker,
                ),
            )
            forged = v22_cellular_done_invalid_marker(
                strategy, "pre-window"
            )
            for source, terminal in cases:
                self.assertNotIn(
                    V22_CELLULAR_DONE_INVALID_MARKER_PREFIX, source
                )
                self.assert_v19_error(
                    source.replace(
                        terminal,
                        forged + b"\n" + terminal,
                        1,
                    ),
                    strategy,
                    ErrorCode.NAS_AUTO_REGISTER_ORDER,
                )

    def test_every_done_numeric_domain_rejects_out_of_range_values(self) -> None:
        cellular_signed = (
            "pdc_primary", "pdc_secondary", "pdc_qms", "time_sync",
            "voice_global", "voice_primary", "voice_secondary",
            "nas_primary", "nas_secondary", "wds_primary", "wds_secondary",
            "dsd_primary", "dsd_secondary", "uim_primary", "uim",
            "provisioning", "dpm", "wda", "ipa", "ipa_filter", "dms",
            "wds",
        )
        call_signed = (
            "imss_primary", "imss_secondary", "imsa_init", "dfs_watch",
            "dsd_ims", "dfs_policy",
        )
        call_boolean = (
            "imss_rebind", "dsd_secondary_rebind", "admin_wds",
            "dsd_primary_rebind", "ims_control", "ims_qos", "ims_wds",
            "ims_link_observer", "wds_policy",
        )
        for strategy in NAS_STRATEGIES:
            source = v19_no_action_stream(
                strategy, dms=0, pre_status=0, wds=1
            )
            for key in cellular_signed:
                for value in (-2, 2):
                    with self.subTest(
                        strategy=strategy, cellular=key, value=value
                    ):
                        self.assert_v19_error(
                            v19_replace_done_fields(
                                source, cellular={key: value}
                            ),
                            strategy,
                            ErrorCode.CELLULAR_DONE_SHAPE,
                        )
            for key, values in (
                ("syshealth", (-1, 2)),
                ("ui_config", (-1, 1)),
                ("ui_proof", (-1, 1)),
            ):
                for value in values:
                    self.assert_v19_error(
                        v19_replace_done_fields(
                            source, cellular={key: value}
                        ),
                        strategy,
                        ErrorCode.CELLULAR_DONE_SHAPE,
                    )
            for keys, values in (
                (call_signed, (-2, 2)),
                (call_boolean, (-1, 2)),
            ):
                for key in keys:
                    for value in values:
                        with self.subTest(
                            strategy=strategy, call=key, value=value
                        ):
                            self.assert_v19_error(
                                v19_replace_done_fields(
                                    source, call={key: value}
                                ),
                                strategy,
                                ErrorCode.CALL_DONE_SHAPE,
                            )

    def test_public_done_decimals_are_canonical_for_both_records(self) -> None:
        for strategy in NAS_STRATEGIES:
            source = v19_no_action_stream(
                strategy, dms=1, pre_status=3, wds=1
            )
            for prefix, key, code in (
                (b"qmi_cellular_done ", "pdc_primary", ErrorCode.CELLULAR_DONE_SHAPE),
                (b"qmi_call_done ", "imss_primary", ErrorCode.CALL_DONE_SHAPE),
            ):
                for raw in (b"00", b"01", b"-0", b"+1"):
                    with self.subTest(
                        strategy=strategy,
                        record=prefix,
                        raw=raw,
                    ):
                        self.assert_v19_error(
                            v19_replace_done_raw_decimal(
                                source, prefix, key, raw
                            ),
                            strategy,
                            code,
                        )

    def test_v22_marker_done_pair_direct_joins_are_exact(self) -> None:
        for strategy in NAS_STRATEGIES:
            dms = v19_no_action_stream(
                strategy, dms=1, pre_status=3, wds=1
            )
            direct_mismatches = (
                ({"dms": 0}, {}),
                ({}, {"imsa_pre_window_status": 0}),
                ({"wds": 0}, {}),
                ({"nas_serving_observation": 0}, {}),
                ({"nas_legacy_registration_one": 1}, {}),
                ({}, {"imsa_status": 0}),
            )
            for cellular, call in direct_mismatches:
                with self.subTest(
                    strategy=strategy, cellular=cellular, call=call
                ):
                    self.assert_v19_error(
                        v19_replace_done_fields(
                            dms, cellular=cellular, call=call
                        ),
                        strategy,
                        ErrorCode.NAS_AUTO_REGISTER_ORDER,
                    )
            for key, alternate in (
                ("nas_action_status", 0),
                ("nas_continuity_status", 0),
                ("nas_readiness_status", 0),
            ):
                self.assert_v19_error(
                    v19_replace_done_fields(
                        dms,
                        cellular={key: alternate},
                        call={key: alternate},
                    ),
                    strategy,
                    ErrorCode.NAS_AUTO_REGISTER_ORDER,
                )
            terminal = v22_terminal_cellular_fixed_stream(
                strategy,
                result="survived",
                boundary="final-cutoff",
                slot=16,
            )
            self.assert_v19_error(
                v19_replace_done_fields(
                    terminal, cellular={"syshealth": 0}
                ),
                strategy,
                ErrorCode.NAS_AUTO_REGISTER_ORDER,
            )

    def test_missing_continuity_and_done_record_failures_do_not_collapse(self) -> None:
        for strategy in NAS_STRATEGIES:
            clean = v19_stream(strategy)
            missing = b"\n".join(
                line
                for line in clean.splitlines()
                if not line.startswith(b"nas_auto_register_continuity ")
                and not line.startswith(b"nas_auto_register_readiness ")
                and not line.startswith(b"ims_final_observation ")
            ) + b"\n"
            missing = v19_replace_done_fields(
                missing,
                cellular={
                    "nas_continuity_status": 4,
                    "nas_readiness_status": 2,
                },
                call={
                    "nas_continuity_status": 4,
                    "nas_readiness_status": 2,
                    "imsa_status": 2,
                },
            )
            self.assert_v19_error(
                missing, strategy, ErrorCode.NAS_AUTO_REGISTER_ORDER
            )

            cellular = next(
                line
                for line in clean.splitlines()
                if line.startswith(b"qmi_cellular_done ")
            )
            call = next(
                line
                for line in clean.splitlines()
                if line.startswith(b"qmi_call_done ")
            )
            malformed = clean.replace(b" pdc_primary=0", b"", 1)
            error = self.assert_v19_error(
                malformed, strategy, ErrorCode.CELLULAR_DONE_SHAPE
            )
            self.assertNotIsInstance(error, V19ProjectionError)
            duplicate = clean.replace(
                cellular + b"\n", cellular + b"\n" + cellular + b"\n", 1
            )
            self.assert_v19_error(
                duplicate, strategy, ErrorCode.NAS_AUTO_REGISTER_ORDER
            )
            reversed_pair = clean.replace(
                cellular + b"\n" + call + b"\n",
                call + b"\n" + cellular + b"\n",
                1,
            )
            self.assert_v19_error(
                reversed_pair, strategy, ErrorCode.NAS_AUTO_REGISTER_ORDER
            )
            interposed = clean.replace(
                cellular + b"\n",
                cellular + b"\nqmi_cellular_mode hidden=1\n",
                1,
            )
            self.assert_v19_error(
                interposed, strategy, ErrorCode.NAS_AUTO_REGISTER_ORDER
            )
            no_prefix = b"\n".join(
                (
                    *(
                        line
                        for line in v19_no_action_stream(
                            strategy, dms=0, pre_status=3, wds=1
                        ).splitlines()
                        if line.startswith(b"qmi_cellular_done ")
                        or line.startswith(b"qmi_call_done ")
                    ),
                )
            ) + b"\n"
            self.assert_v19_error(
                no_prefix, strategy, ErrorCode.NAS_AUTO_REGISTER_ORDER
            )

            cli_error = subprocess.run(
                [
                    sys.executable,
                    "-I",
                    "-S",
                    str(REDUCER),
                    V19_EXPERIMENT,
                    strategy,
                    V19_HOST_REDUCTION_CONTRACT,
                    CELLULAR_DONE_INVALID_PROJECTION,
                ],
                input=v19_no_action_stream(
                    strategy, dms=0, pre_status=0, wds=1
                ),
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                check=False,
            )
            self.assertEqual(cli_error.returncode, 1)
            self.assertEqual(cli_error.stdout, b"")
            self.assertEqual(
                cli_error.stderr,
                b"native IMS diagnostic reduction failed "
                b"code=experiment_contract\n",
            )
            self.assertNotIn(cellular, cli_error.stderr)

            parse_error = subprocess.run(
                [
                    sys.executable,
                    "-I",
                    "-S",
                    str(REDUCER),
                    V19_EXPERIMENT,
                    strategy,
                    V19_HOST_REDUCTION_CONTRACT,
                    CELLULAR_DONE_INVALID_PROJECTION,
                ],
                input=malformed,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                check=False,
            )
            self.assertEqual(
                parse_error.stderr,
                b"native IMS diagnostic reduction failed "
                b"code=experiment_contract\n",
            )

    def test_closed_v5_and_v6_public_contracts_are_rejected_before_parsing(self) -> None:
        for strategy in NAS_STRATEGIES:
            for version in ("v5", "v6"):
                with self.subTest(strategy=strategy, version=version):
                    with self.assertRaises(ReduceError) as raised:
                        reduce_v19_stream(
                            BytesIO(v19_stream(strategy)),
                            V19_EXPERIMENT,
                            strategy,
                            "first-required-substep-qmi-error-class-detail-closed-"
                            + version,
                        )
                    self.assertEqual(
                        raised.exception.code,
                        ErrorCode.NAS_PRIMARY_PROJECTION_INVALID,
                    )

    def test_public_failure_partition_pre_receipt_and_private_adapter_seal(self) -> None:
        self.assertEqual(
            {code.value for code in PUBLIC_V19_CODE_ONLY_ERROR_CODES},
            {
                "input_bytes_bound", "input_line_bound",
                "experiment_contract", "final_observation_strategy_contract",
                "nas_primary_projection_invalid", "nas_auto_register_shape",
                "nas_auto_register_order", "nas_auto_register_continuity_shape",
                "nas_auto_register_continuity_order",
                "nas_auto_register_readiness_shape",
                "nas_auto_register_readiness_order", "imsa_pre_window_shape",
                "imsa_pre_window_order", "cellular_done_shape",
                "call_done_shape", "io", "internal",
            },
        )
        self.assertEqual(
            {code.value for code in PUBLIC_V19_STRUCTURED_ERROR_CODES},
            {
                "imsa_pre_window_invalid", "nas_auto_register_invalid",
                "nas_auto_register_continuity_invalid",
                "nas_auto_register_readiness_invalid",
                "cellular_done_invalid",
            },
        )
        self.assertTrue(
            PUBLIC_V19_CODE_ONLY_ERROR_CODES.isdisjoint(
                PUBLIC_V19_STRUCTURED_ERROR_CODES
            )
        )

        marker = v17_pre_invalid(
            QUIET_PRE_STRATEGY,
            -1,
            "entry",
            "internal-contract",
            "internal-contract",
            (0, 0, 0, 0, 0, 0, 0, 3),
        )
        source = SOLE_THROUGH_POST_DFS + marker + b"\n"
        expected_pre_names = (
            "strategy", "slot", "boundary", "reason", "failed_check",
            "pre_window_status", "slots_completed", "imsa_drain_checkpoints",
            "ims_wds_drains", "imsa_registration_requests",
            "imsa_response_successes", "imsa_registration_present",
            "imsa_registration_nonzero", "imsa_next_transaction",
            "ims_wds_next_transaction",
        )
        for strategy in NAS_STRATEGIES:
            error = self.assert_v19_error(
                source, strategy, ErrorCode.IMSA_PRE_WINDOW_INVALID
            )
            self.assertIsInstance(error, PreWindowError)
            self.assertEqual(
                tuple(token.split("=", 1)[0] for token in error.detail.split()),
                expected_pre_names,
            )
            self.assertNotIn("pre_strategy=", error.detail)
            self.assertNotIn("legacy_nas_attempts=", error.detail)

            malformed = source.replace(
                b"pre_window_status=1", b"pre_window_status=9", 1
            )
            malformed_result = subprocess.run(
                [
                    sys.executable, "-I", "-S", str(REDUCER),
                    V19_EXPERIMENT, strategy, V19_HOST_REDUCTION_CONTRACT,
                    CELLULAR_DONE_INVALID_PROJECTION,
                ],
                input=malformed,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                check=False,
            )
            self.assertEqual(malformed_result.returncode, 1)
            self.assertEqual(malformed_result.stdout, b"")
            self.assertEqual(
                malformed_result.stderr,
                b"native IMS diagnostic reduction failed "
                b"code=experiment_contract\n",
            )

            historical = (
                b"ims_wds result=passive-connect-invalid "
                b"experiment=passive-connected phase=passive-connect "
                b"boundary=before-start reason=owner-setup wait_started=0 "
                b"status=none seen=0 reconfiguration=0 wrong_family=0 "
                b"recovered=0 current_connected=0 malformed=0 "
                b"cause_shape=none basic_end=absent verbose_type=absent "
                b"verbose_end=absent bearer_age_5s_bucket=absent\n"
            )
            sealed = v19_stream(strategy).replace(
                b"qmi_cellular_mode ", historical + b"qmi_cellular_mode ", 1
            )
            sealed_error = self.assert_v19_error(
                sealed, strategy, ErrorCode.NAS_AUTO_REGISTER_ORDER
            )
            self.assertNotIsInstance(sealed_error, PassiveConnectError)

    def test_public_and_cli_reject_v18_and_emit_no_private_input(self) -> None:
        for strategy in NAS_STRATEGIES:
            source = v19_stream(strategy)
            success = subprocess.run(
                [
                    sys.executable, "-I", "-S", str(REDUCER), V19_EXPERIMENT,
                    strategy, V19_HOST_REDUCTION_CONTRACT,
                    CELLULAR_DONE_INVALID_PROJECTION,
                ],
                input=source,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                check=False,
            )
            self.assertEqual(success.returncode, 1)
            self.assertEqual(success.stdout, b"")
            self.assertEqual(
                success.stderr,
                b"native IMS diagnostic reduction failed "
                b"code=experiment_contract\n",
            )
        private = b"private subscriber=2025550123 qmi_error=secret\n"
        old = subprocess.run(
            [
                sys.executable, "-I", "-S", str(REDUCER),
                FINAL_OBSERVATION_EXPERIMENT, QUIET_PRE_STRATEGY,
                HOST_REDUCTION_CONTRACT,
            ],
            input=private + v17_stream(QUIET_PRE_STRATEGY),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        self.assertEqual(old.returncode, 1)
        self.assertEqual(old.stdout, b"")
        self.assertEqual(
            old.stderr,
            b"native IMS diagnostic reduction failed code=experiment_contract\n",
        )
        self.assertNotIn(b"2025550123", old.stderr)
        self.assertNotIn(b"secret", old.stderr)

    def test_v26_contract_constants_orders_and_public_partition(self) -> None:
        self.assertEqual(
            V26_EXPERIMENT,
            "ims-owner-quiet-pre-nas-reserve-tail-late-ims-rs-110s-quiet-final-read-only",
        )
        self.assertEqual(V26_NAS_TAIL_STRATEGIES, (RESERVE_NAS_TAIL_STRATEGY,))
        self.assertEqual(
            tuple(IMS_LINK_LIVENESS_STRATEGIES),
            (RESERVE_LATE_IMS_RS_STRATEGY, SEND_LATE_IMS_RS_STRATEGY),
        )
        self.assertEqual(
            CELLULAR_DONE_INVALID_PROJECTION,
            "producer-marker-joined-closed-first-gate-pre-entry-blocker-"
            "ims-link-liveness-no-raw-v3",
        )
        self.assertEqual(
            IMS_LINK_LIVENESS_PROJECTION,
            "producer-c0-plus110-slot4-single-rs-no-raw-closed-v1",
        )
        self.assertEqual(
            V19_HOST_REDUCTION_CONTRACT,
            "first-required-substep-qmi-error-class-detail-closed-v8",
        )
        self.assertEqual(len(V25_OUTPUT_ORDER), 105)
        self.assertEqual(len(V26_OUTPUT_ORDER), 114)
        insertion = V26_OUTPUT_ORDER.index("nas_legacy_registration_one") + 1
        self.assertEqual(
            V26_OUTPUT_ORDER[insertion : insertion + 9],
            V26_IMS_LINK_LIVENESS_OUTPUT_FIELDS,
        )
        self.assertEqual(
            tuple(
                name for name in V26_OUTPUT_ORDER
                if name not in V26_IMS_LINK_LIVENESS_OUTPUT_FIELDS
            ),
            V25_OUTPUT_ORDER,
        )
        self.assertEqual(len(set(V26_OUTPUT_ORDER)), 114)
        self.assertEqual(
            QMI_CELLULAR_DONE_V26_KEYS.index("ims_link_liveness_status"),
            QMI_CELLULAR_DONE_V26_KEYS.index("nas_action_status") + 1,
        )
        self.assertEqual(V26_CELLULAR_DONE_INVALID_FIELD_COUNT, 19)
        self.assertEqual(
            V26_CELLULAR_DONE_INVALID_FIELD_NAMES.index(
                "ims_link_liveness_status"
            ),
            V26_CELLULAR_DONE_INVALID_FIELD_NAMES.index("nas_action_status") + 1,
        )
        self.assertEqual(
            V26_CELLULAR_DONE_INVALID_FIELD_ORDER,
            "cellular-done-invalid-19-field-order-v3",
        )
        self.assertIn("ims-link-liveness", V26_CELLULAR_DONE_INVALID_FAILED_GATES)
        self.assertEqual(
            V26_CELLULAR_DONE_INVALID_CARDINALITY,
            "exactly-one-on-projected-failure-otherwise-zero",
        )
        self.assertEqual(
            IMS_LINK_LIVENESS_INVALID_BOUNDARIES, ("prepare", "slot-idle")
        )
        self.assertEqual(len(IMS_LINK_LIVENESS_INVALID_REASONS), 11)
        self.assertEqual(len(IMS_LINK_LIVENESS_INVALID_FAILED_CHECKS), 15)
        self.assertEqual(len(IMS_LINK_LIVENESS_FIELD_NAMES), 26)
        self.assertEqual(len(IMS_LINK_LIVENESS_TERMINAL_FIELD_NAMES), 25)
        self.assertEqual(
            {code.value for code in PUBLIC_V26_CODE_ONLY_ERROR_CODES},
            {
                *(code.value for code in PUBLIC_V25_CODE_ONLY_ERROR_CODES),
                "ims_link_liveness_shape",
                "ims_link_liveness_order",
            },
        )
        self.assertEqual(
            {code.value for code in PUBLIC_V26_STRUCTURED_ERROR_CODES},
            {
                *(code.value for code in PUBLIC_V25_STRUCTURED_ERROR_CODES),
                "ims_link_liveness_invalid",
            },
        )
        self.assertTrue(
            PUBLIC_V26_CODE_ONLY_ERROR_CODES.isdisjoint(
                PUBLIC_V26_STRUCTURED_ERROR_CODES
            )
        )
        reducer_text = REDUCER.read_text()
        self.assertIn(
            "@ref LLP 0157#v26-c0-plus110-late-ims-router-solicitation-discriminator",
            reducer_text,
        )
        heading = next(
            line for line in LLP_0157.read_text().splitlines()
            if line == "##### v26 C0 plus110 late IMS Router Solicitation discriminator"
        )
        self.assertEqual(
            "-".join(heading.lstrip("#").strip().lower().split()),
            "v26-c0-plus110-late-ims-router-solicitation-discriminator",
        )

    def test_v26_both_arms_all_results_preserve_105_and_project_nine(self) -> None:
        outcomes = (
            ("survived", "final-cutoff", 16),
            ("target-disconnected", "slot-start", 3),
            ("non-target", "slot-post-subslots", 2),
        )
        for strategy, arm in IMS_LINK_LIVENESS_STRATEGIES.items():
            for result, boundary, slot in outcomes:
                with self.subTest(strategy=strategy, result=result):
                    source = v26_stream(
                        strategy, result=result, boundary=boundary, slot=slot
                    )
                    output = _reduce_v26_stream(
                        BytesIO(source), V26_EXPERIMENT,
                        RESERVE_NAS_TAIL_STRATEGY, strategy,
                        V19_HOST_REDUCTION_CONTRACT,
                        CELLULAR_DONE_INVALID_PROJECTION,
                        IMS_LINK_LIVENESS_PROJECTION,
                    )
                    self.assertEqual(
                        tuple(
                            line.split(b"=", 1)[0].decode("ascii")
                            for line in output.splitlines()
                        ),
                        V26_OUTPUT_ORDER,
                    )
                    values = reduced_v26(source, strategy)
                    old = reduced_v19(
                        v19_stream(
                            RESERVE_NAS_TAIL_STRATEGY,
                            result=result,
                            boundary=boundary,
                            slot=slot,
                        ),
                        RESERVE_NAS_TAIL_STRATEGY,
                    )
                    self.assertEqual(
                        {name: values[name] for name in V25_OUTPUT_ORDER}, old
                    )
                    self.assertEqual(
                        tuple(values[name] for name in V26_IMS_LINK_LIVENESS_OUTPUT_FIELDS),
                        (
                            arm["reserve"], arm["send"], 1, 4, 1, 1,
                            arm["reserve"], arm["send"], arm["send_successes"],
                        ),
                    )
                    self.assertEqual(values["nas_tail_poll24_strategy"], 0)
                    self.assertEqual(values["nas_tail_reserve24_strategy"], 1)
                    self.assertEqual(values["nas_auto_register_total_requests"], 5)
                    self.assertEqual(values["nas_auto_register_total_responses"], 5)
                    self.assertEqual(values["nas_tail_transactions_reserved"], 25)
                    self.assertEqual(values["nas_tail_requests"], 0)
                    self.assertEqual(values["nas_tail_responses"], 0)
                    self.assertNotIn(b"110000", output)
                    self.assertNotIn(b"40000", output)
            for offset in (37000, 44900):
                reduced_v26(
                    v26_stream(strategy, action_origin_offset_ms=offset), strategy
                )

    def test_v26_terminal_every_field_and_position_fail_closed(self) -> None:
        prefix = b"ims_link_liveness phase=terminal "
        for strategy in IMS_LINK_LIVENESS_STRATEGIES:
            source = v26_stream(strategy)
            record = next(
                line for line in source.splitlines() if line.startswith(prefix)
            )
            fields = {
                piece.split(b"=", 1)[0].decode("ascii"):
                    piece.split(b"=", 1)[1].decode("ascii")
                for piece in record.split(b" ")
                if b"=" in piece and not piece.startswith(b"phase=")
            }
            replacements = {
                "strategy": (
                    SEND_LATE_IMS_RS_STRATEGY
                    if strategy == RESERVE_LATE_IMS_RS_STRATEGY
                    else RESERVE_LATE_IMS_RS_STRATEGY
                ),
                "slot": "3", "boundary": "prepare", "result": "invalid",
                "liveness_status": "1", "nas_requests_sent": "6",
                "nas_responses": "4", "nas_transactions_reserved": "18",
                "nas_slots_completed": "3", "nas_drain_checkpoints": "9",
                "nas_next_transaction": "22", "ims_wds_next_transaction": "9",
                "imsa_next_transaction": "4", "first_connected_age_ms": "109999",
                "action_origin_offset_ms": "36999", "action_deadline_ms": "99",
                "deadline_met": "0", "interface_ready": "0",
                "source_ready": "0", "socket_ready": "0", "packet_ready": "0",
                "entry_wds_drains": "0",
                "packet_reserved": "0" if fields["packet_reserved"] == "1" else "1",
                "packet_sent": "0" if fields["packet_sent"] == "1" else "1",
                "send_successes": "0" if fields["send_successes"] == "1" else "1",
            }
            self.assertEqual(tuple(fields), IMS_LINK_LIVENESS_TERMINAL_FIELD_NAMES)
            for name, alternate in replacements.items():
                with self.subTest(strategy=strategy, field=name):
                    damaged = replace_single_record_field(
                        source, prefix, name, alternate
                    )
                    error = self.assert_v26_error(
                        damaged, strategy,
                        ErrorCode.IMS_LINK_LIVENESS_SHAPE
                        if name in {"boundary", "result"}
                        else ErrorCode.IMS_LINK_LIVENESS_ORDER,
                    )
                    self.assertNotIsInstance(error, V19ProjectionError)
            for raw in ("04500", "+40000", "-1", "44901"):
                damaged = replace_single_record_field(
                    source, prefix, "action_origin_offset_ms", raw
                )
                self.assert_v26_error(
                    damaged, strategy,
                    ErrorCode.IMS_LINK_LIVENESS_SHAPE
                    if raw.startswith(("0", "+", "-"))
                    else ErrorCode.IMS_LINK_LIVENESS_ORDER,
                )
            missing = b"\n".join(
                line for line in source.splitlines() if not line.startswith(prefix)
            ) + b"\n"
            self.assert_v26_error(
                missing, strategy, ErrorCode.NAS_AUTO_REGISTER_ORDER
            )
            duplicate = source.replace(record + b"\n", (record + b"\n") * 2, 1)
            self.assert_v26_error(
                duplicate, strategy, ErrorCode.IMS_LINK_LIVENESS_ORDER
            )
            slot4 = next(
                line for line in source.splitlines()
                if line.startswith(
                    b"nas_auto_register phase=slot strategy=reserve-nas-tail-24 slot=4 "
                )
            )
            moved = source.replace(record + b"\n", b"", 1).replace(
                slot4 + b"\n", slot4 + b"\n" + record + b"\n", 1
            )
            self.assert_v26_error(
                moved, strategy, ErrorCode.NAS_AUTO_REGISTER_ORDER
            )

    def test_v26_every_source_reachable_invalid_row_both_arms(self) -> None:
        prepare = (
            ("internal-contract", {}),
            ("action-origin", {}),
            ("interface-ready", {}),
            ("source-ready", {}),
            ("socket-ready", {}),
            ("packet-ready", {}),
        )
        common_p = (
            ("action-deadline", {}),
            ("action-deadline", {"stage": "post-drain"}),
            ("action-deadline", {"stage": "post-action"}),
            ("interface-revalidate", {}),
            ("source-revalidate", {}),
            ("entry-wds-drain", {}),
            ("entry-wds-continuity", {}),
            ("socket-close", {}),
            ("terminal-progress", {"boundary": "slot-idle"}),
            ("terminal-progress", {"boundary": "slot-idle", "stage": "post-drain"}),
            ("terminal-progress", {"boundary": "slot-idle", "stage": "closed"}),
        )
        for strategy in IMS_LINK_LIVENESS_STRATEGIES:
            arm_check = (
                "packet-reserve"
                if strategy == RESERVE_LATE_IMS_RS_STRATEGY
                else "packet-send"
            )
            for failed_check, kwargs in (*prepare, *common_p, (arm_check, {})):
                with self.subTest(
                    strategy=strategy, failed_check=failed_check, kwargs=kwargs
                ):
                    fields = self.assert_v26_liveness_invalid(
                        v26_invalid_stream(strategy, failed_check, **kwargs),
                        strategy,
                    )
                    boundary = fields["boundary"]
                    self.assertEqual(
                        fields["slot"], "-1" if boundary == "prepare" else "4"
                    )
                    self.assertEqual(
                        fields["liveness_status"],
                        "2" if failed_check == "entry-wds-continuity" else "1",
                    )
                    self.assertEqual(fields["first_connected_age_ms"], "110000")
                    self.assertEqual(fields["action_deadline_ms"], "100")
                    if failed_check == "action-origin":
                        for offset in (1, 37000):
                            self.assert_v26_error(
                                replace_single_record_field(
                                    v26_invalid_stream(
                                        strategy, failed_check, **kwargs
                                    ),
                                    b"ims_link_liveness phase=invalid ",
                                    "action_origin_offset_ms",
                                    str(offset),
                                ),
                                strategy,
                                ErrorCode.IMS_LINK_LIVENESS_ORDER,
                            )
                    else:
                        for offset in (37000, 44900):
                            self.assert_v26_liveness_invalid(
                                v26_invalid_stream(
                                    strategy, failed_check,
                                    action_origin_offset_ms=offset,
                                    **kwargs,
                                ),
                                strategy,
                            )
                        for offset in (36999, 44901):
                            self.assert_v26_error(
                                v26_invalid_stream(
                                    strategy, failed_check,
                                    action_origin_offset_ms=offset,
                                    **kwargs,
                                ),
                                strategy,
                                ErrorCode.IMS_LINK_LIVENESS_ORDER,
                            )

    def test_v26_invalid_tuple_wds_marker_and_teardown_mismatches_close(self) -> None:
        prefix = b"ims_link_liveness phase=invalid "
        for strategy in IMS_LINK_LIVENESS_STRATEGIES:
            post = v26_invalid_stream(
                strategy, "action-deadline", stage="post-action"
            )
            for name, value in (
                ("entry_wds_drains", "2"),
                ("packet_reserved", "2"),
                ("packet_sent", "2"),
                ("send_successes", "2"),
                ("slot", "-1"),
                ("boundary", "prepare"),
                ("nas_transactions_reserved", "16"),
            ):
                self.assert_v26_error(
                    replace_single_record_field(post, prefix, name, value),
                    strategy,
                    ErrorCode.IMS_LINK_LIVENESS_SHAPE
                    if name in {"packet_reserved", "packet_sent"}
                    else ErrorCode.IMS_LINK_LIVENESS_ORDER,
                )
            internal = v26_invalid_stream(strategy, "internal-contract")
            for name, value in (
                ("action_origin_offset_ms", "0"),
                ("interface_ready", "1"),
                ("slot", "4"),
            ):
                self.assert_v26_error(
                    replace_single_record_field(internal, prefix, name, value),
                    strategy,
                    ErrorCode.IMS_LINK_LIVENESS_ORDER,
                )
            wrong_arm = (
                "packet-send"
                if strategy == RESERVE_LATE_IMS_RS_STRATEGY
                else "packet-reserve"
            )
            self.assert_v26_error(
                v26_invalid_stream(strategy, wrong_arm),
                strategy,
                ErrorCode.IMS_LINK_LIVENESS_ORDER,
            )
            for check in ("entry-wds-drain", "entry-wds-continuity"):
                source = v26_invalid_stream(strategy, check)
                wds = next(
                    line for line in source.splitlines()
                    if line.startswith(
                        b"ims_wds result=connection-continuity-invalid "
                        b"phase=nas-auto-register-liveness "
                    )
                )
                missing = source.replace(wds + b"\n", b"", 1)
                self.assert_v26_error(
                    missing, strategy, ErrorCode.IMS_LINK_LIVENESS_ORDER
                )
                opposite = v26_ims_link_liveness_wds_invalid(
                    semantic=check == "entry-wds-drain"
                )
                self.assert_v26_error(
                    source.replace(wds, opposite, 1),
                    strategy,
                    ErrorCode.IMS_LINK_LIVENESS_ORDER,
                )
                reordered = source.replace(wds + b"\n", b"", 1).replace(
                    V26_PAYLOAD_DONE + b"\n",
                    V26_PAYLOAD_DONE + b"\n" + wds + b"\n",
                    1,
                )
                self.assert_v26_error(
                    reordered, strategy, ErrorCode.IMS_LINK_LIVENESS_ORDER
                )
            source = v26_invalid_stream(strategy, "source-ready")
            marker = next(
                line for line in source.splitlines()
                if line.startswith(V26_CELLULAR_DONE_INVALID_MARKER_PREFIX)
            )
            for name, value in (
                ("failed_gate", "pre-window"),
                ("pre_window_entry_blocker", "ims-wds-prefix"),
                ("action_state", "liveness-slot4"),
                ("action_slots_completed", "4"),
                ("ims_link_liveness_status", "2"),
                ("nas_action_status", "2"),
            ):
                self.assert_v26_error(
                    v22_replace_marker_field(source, name, value),
                    strategy,
                    ErrorCode.NAS_AUTO_REGISTER_ORDER,
                )
            old_marker = marker.replace(b" ims_link_liveness_status=1", b"", 1)
            self.assert_v26_error(
                source.replace(marker, old_marker, 1),
                strategy,
                ErrorCode.NAS_AUTO_REGISTER_SHAPE,
            )
            cellular = next(
                line for line in source.splitlines()
                if line.startswith(b"qmi_cellular_done ")
            )
            self.assert_v26_error(
                replace_single_record_field(
                    source, b"qmi_cellular_done ",
                    "ims_link_liveness_status", "2",
                ),
                strategy,
                ErrorCode.NAS_AUTO_REGISTER_ORDER,
            )
            missing_marker = source.replace(marker + b"\n", b"", 1)
            self.assert_v26_error(
                missing_marker, strategy, ErrorCode.IMS_LINK_LIVENESS_ORDER
            )
            duplicate_marker = source.replace(
                marker + b"\n", (marker + b"\n") * 2, 1
            )
            self.assert_v26_error(
                duplicate_marker, strategy, ErrorCode.NAS_AUTO_REGISTER_ORDER
            )
            self.assert_v26_error(
                b"\n".join(source.splitlines()[:-1]) + b"\n",
                strategy,
                ErrorCode.IMS_LINK_LIVENESS_ORDER,
            )
            extra = source + b"private raw=secret\n"
            error = self.assert_v26_error(
                extra, strategy, ErrorCode.NAS_AUTO_REGISTER_ORDER
            )
            self.assertNotIn("secret", str(error))
            self.assertNotIn(cellular, str(error).encode())

    def test_v26_invalid_every_detail_field_and_decimal_mutation_rejects(self) -> None:
        prefix = b"ims_link_liveness phase=invalid "
        numeric = {
            "slot", "liveness_status", "nas_requests_sent", "nas_responses",
            "nas_transactions_reserved", "nas_slots_completed",
            "nas_drain_checkpoints", "nas_next_transaction",
            "ims_wds_next_transaction", "imsa_next_transaction",
            "first_connected_age_ms", "action_origin_offset_ms",
            "action_deadline_ms", "deadline_met", "interface_ready",
            "source_ready", "socket_ready", "packet_ready",
            "entry_wds_drains", "packet_reserved", "packet_sent",
            "send_successes",
        }
        for strategy in IMS_LINK_LIVENESS_STRATEGIES:
            source = v26_invalid_stream(strategy, "action-deadline")
            record = next(
                line for line in source.splitlines() if line.startswith(prefix)
            )
            fields = {
                piece.split(b"=", 1)[0].decode("ascii"):
                    piece.split(b"=", 1)[1].decode("ascii")
                for piece in record.split(b" ")
                if b"=" in piece and not piece.startswith(b"phase=")
            }
            self.assertEqual(tuple(fields), IMS_LINK_LIVENESS_FIELD_NAMES)
            alternates = {
                "strategy": (
                    SEND_LATE_IMS_RS_STRATEGY
                    if strategy == RESERVE_LATE_IMS_RS_STRATEGY
                    else RESERVE_LATE_IMS_RS_STRATEGY
                ),
                "slot": "-1", "boundary": "prepare",
                "reason": "internal-contract", "failed_check": "action-origin",
                "liveness_status": "2", "nas_requests_sent": "4",
                "nas_responses": "4", "nas_transactions_reserved": "16",
                "nas_slots_completed": "3", "nas_drain_checkpoints": "9",
                "nas_next_transaction": "22", "ims_wds_next_transaction": "7",
                "imsa_next_transaction": "2", "first_connected_age_ms": "109999",
                "action_origin_offset_ms": "36999", "action_deadline_ms": "99",
                "deadline_met": "1", "interface_ready": "0",
                "source_ready": "0", "socket_ready": "0", "packet_ready": "0",
                "entry_wds_drains": "2", "packet_reserved": "1",
                "packet_sent": "1", "send_successes": "1",
            }
            for name, value in alternates.items():
                if fields[name] == value:
                    value = "0" if value != "0" else "1"
                with self.subTest(strategy=strategy, detail=name):
                    self.assert_v26_error(
                        replace_single_record_field(source, prefix, name, value),
                        strategy,
                        ErrorCode.IMS_LINK_LIVENESS_ORDER,
                    )
            for name in numeric:
                value = fields[name]
                malformed = (
                    "-01" if value == "-1" else "00" if value == "0"
                    else "0" + value
                )
                with self.subTest(strategy=strategy, canonical=name):
                    self.assert_v26_error(
                        replace_single_record_field(
                            source, prefix, name, malformed
                        ),
                        strategy,
                        ErrorCode.IMS_LINK_LIVENESS_SHAPE,
                    )

    def test_v26_pre_liveness_status_three_and_old_schema_streams(self) -> None:
        cases = (
            (1, 3, 1, "dms"),
            (0, 3, 1, "pre-window"),
            (0, 0, 1, "post-general-wds"),
        )
        for dms, pre_status, wds, gate in cases:
            source = v26_pre_failure_stream(
                dms=dms, pre_status=pre_status, wds=wds
            )
            error = self.assert_v26_error(
                source,
                RESERVE_LATE_IMS_RS_STRATEGY,
                ErrorCode.CELLULAR_DONE_INVALID,
            )
            self.assertIsInstance(error, V19ProjectionError)
            fields = dict(
                token.split("=", 1) for token in error.detail.split()
            )
            self.assertEqual(tuple(fields), V26_CELLULAR_DONE_INVALID_FIELD_NAMES)
            self.assertEqual(fields["failed_gate"], gate)
            self.assertEqual(fields["ims_link_liveness_status"], "3")
        for strategy in IMS_LINK_LIVENESS_STRATEGIES:
            fixed = self.assert_v26_error(
                v26_cellular_fixed_stream(strategy),
                strategy,
                ErrorCode.CELLULAR_DONE_INVALID,
            )
            self.assertIsInstance(fixed, V19ProjectionError)
            fixed_fields = dict(
                token.split("=", 1) for token in fixed.detail.split()
            )
            self.assertEqual(tuple(fixed_fields), V26_CELLULAR_DONE_INVALID_FIELD_NAMES)
            self.assertEqual(fixed_fields["failed_gate"], "cellular-fixed")
            self.assertEqual(fixed_fields["ims_link_liveness_status"], "0")
            self.assert_v26_error(
                v19_stream(RESERVE_NAS_TAIL_STRATEGY),
                strategy,
                ErrorCode.NAS_AUTO_REGISTER_ORDER,
            )
            poll = v26_stream(strategy).replace(
                b"strategy=reserve-nas-tail-24",
                b"strategy=poll-nas-tail-24",
            )
            self.assert_v26_error(
                poll, strategy, ErrorCode.NAS_AUTO_REGISTER_ORDER
            )
            for args, code in (
                ((V19_EXPERIMENT, RESERVE_NAS_TAIL_STRATEGY, strategy,
                  V19_HOST_REDUCTION_CONTRACT,
                  CELLULAR_DONE_INVALID_PROJECTION,
                  IMS_LINK_LIVENESS_PROJECTION), ErrorCode.EXPERIMENT_CONTRACT),
                ((V26_EXPERIMENT, POLL_NAS_TAIL_STRATEGY, strategy,
                  V19_HOST_REDUCTION_CONTRACT,
                  CELLULAR_DONE_INVALID_PROJECTION,
                  IMS_LINK_LIVENESS_PROJECTION),
                 ErrorCode.FINAL_OBSERVATION_STRATEGY_CONTRACT),
                ((V26_EXPERIMENT, RESERVE_NAS_TAIL_STRATEGY, "old-arm",
                  V19_HOST_REDUCTION_CONTRACT,
                  CELLULAR_DONE_INVALID_PROJECTION,
                  IMS_LINK_LIVENESS_PROJECTION),
                 ErrorCode.FINAL_OBSERVATION_STRATEGY_CONTRACT),
                ((V26_EXPERIMENT, RESERVE_NAS_TAIL_STRATEGY, strategy,
                  "closed-v7", CELLULAR_DONE_INVALID_PROJECTION,
                  IMS_LINK_LIVENESS_PROJECTION),
                 ErrorCode.NAS_PRIMARY_PROJECTION_INVALID),
                ((V26_EXPERIMENT, RESERVE_NAS_TAIL_STRATEGY, strategy,
                  V19_HOST_REDUCTION_CONTRACT,
                  V25_CELLULAR_DONE_INVALID_PROJECTION,
                  IMS_LINK_LIVENESS_PROJECTION), ErrorCode.CELLULAR_DONE_SHAPE),
                ((V26_EXPERIMENT, RESERVE_NAS_TAIL_STRATEGY, strategy,
                  V19_HOST_REDUCTION_CONTRACT,
                  CELLULAR_DONE_INVALID_PROJECTION,
                  "old-liveness"), ErrorCode.IMS_LINK_LIVENESS_SHAPE),
            ):
                with self.subTest(strategy=strategy, args=args):
                    with self.assertRaises(ReduceError) as raised:
                        _reduce_v26_stream(BytesIO(b"private raw=secret\n"), *args)
                    self.assertEqual(raised.exception.code, code)

    def test_v27_internal_success_structured_failure_and_contract_reject(self) -> None:
        for strategy in IMS_LINK_LIVENESS_STRATEGIES:
            args = (
                V26_EXPERIMENT,
                RESERVE_NAS_TAIL_STRATEGY,
                strategy,
                V19_HOST_REDUCTION_CONTRACT,
                CELLULAR_DONE_INVALID_PROJECTION,
                IMS_LINK_LIVENESS_PROJECTION,
                NAS_AUTO_REGISTER_ORDER_PROJECTION,
            )
            success = _reduce_v27_stream(
                BytesIO(v27_stream(strategy)), *args
            )
            self.assertEqual(len(success.splitlines()), 114)
            with self.assertRaises(V19ProjectionError) as failure:
                _reduce_v27_stream(
                    BytesIO(v26_invalid_stream(
                        strategy, "action-deadline", stage="post-action"
                    )),
                    *args,
                )
            self.assertEqual(
                failure.exception.code, ErrorCode.IMS_LINK_LIVENESS_INVALID
            )
            with self.assertRaises(ReduceError) as wrong:
                _reduce_v27_stream(
                    BytesIO(b"private raw=secret\n"),
                    *args[:-1],
                    "old-order-projection",
                )
            self.assertEqual(
                wrong.exception.code, ErrorCode.NAS_PRIMARY_PROJECTION_INVALID
            )

    def test_v27_closed_order_table_all_sites_and_pairs(self) -> None:
        allowlist = dict(V27_NAS_AUTO_REGISTER_ORDER_SUBORDINATE_ALLOWLIST)
        self.assertEqual(len(allowlist), 37)
        self.assertEqual(sum(len(codes) for codes in allowlist.values()), 221)
        self.assertEqual(
            V27_NAS_AUTO_REGISTER_ORDER_DETAIL_FIELDS,
            ("checkpoint", "subordinate_code"),
        )
        self.assertEqual(len(V27_PRIVATE_ADAPTER_SUBORDINATE_CODES), 63)
        tree = ast.parse(REDUCER.read_text())
        functions = {
            node.name: node
            for node in tree.body
            if isinstance(node, ast.FunctionDef)
        }
        reachable_functions: set[str] = set()
        pending = ["_reduce_v18_stream"]
        reachable_codes: set[ErrorCode] = set()
        structured_class_codes = {
            "ContinuityError": ErrorCode.IMS_WDS_CONTINUITY_INVALID,
            "FinalObservationError": ErrorCode.IMSA_FINAL_OBSERVATION_INVALID,
            "PassiveConnectError": ErrorCode.IMS_OWNER_PASSIVE_CONNECT_INVALID,
            "PreWindowError": ErrorCode.IMSA_PRE_WINDOW_INVALID,
        }
        while pending:
            name = pending.pop()
            if name in reachable_functions:
                continue
            reachable_functions.add(name)
            for node in ast.walk(functions[name]):
                if (
                    isinstance(node, ast.Attribute)
                    and isinstance(node.value, ast.Name)
                    and node.value.id == "ErrorCode"
                ):
                    reachable_codes.add(ErrorCode[node.attr])
                if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
                    if node.func.id in functions:
                        pending.append(node.func.id)
                    if node.func.id in structured_class_codes:
                        reachable_codes.add(structured_class_codes[node.func.id])
        self.assertEqual(
            set(V27_PRIVATE_ADAPTER_SUBORDINATE_CODES), reachable_codes
        )
        self.assertEqual(
            allowlist["upstream-success-adapter"],
            V27_PRIVATE_ADAPTER_SUBORDINATE_CODES,
        )
        self.assertEqual(
            allowlist["completed-action-prefix-adapter"],
            V27_PRIVATE_ADAPTER_SUBORDINATE_CODES,
        )
        self.assertEqual(
            allowlist["pre-window-adapter"],
            tuple(
                code
                for code in V27_PRIVATE_ADAPTER_SUBORDINATE_CODES
                if code
                not in {
                    ErrorCode.IMSA_PRE_WINDOW_ORDER,
                    ErrorCode.IMSA_PRE_WINDOW_SHAPE,
                }
            ),
        )
        reducer_text = REDUCER.read_text()
        self.assertIn(
            "@ref LLP 0157#v27-closed-nas-order-checkpoint-projection",
            reducer_text,
        )
        heading = next(
            line for line in LLP_0157.read_text().splitlines()
            if line == "##### v27 closed NAS-order checkpoint projection"
        )
        self.assertEqual(
            "-".join(heading.lstrip("#").strip().lower().split()),
            "v27-closed-nas-order-checkpoint-projection",
        )
        self.assertEqual(
            reducer_text.count("raise _nas_auto_register_order_error("), 37
        )
        self.assertNotIn(
            "raise ReduceError(ErrorCode.NAS_AUTO_REGISTER_ORDER)",
            reducer_text,
        )
        tagged_sites: dict[str, ErrorCode | None] = {}
        for node in ast.walk(tree):
            if not (
                isinstance(node, ast.Raise)
                and isinstance(node.exc, ast.Call)
                and isinstance(node.exc.func, ast.Name)
                and node.exc.func.id == "_nas_auto_register_order_error"
            ):
                continue
            self.assertGreaterEqual(len(node.exc.args), 2)
            self.assertIsInstance(node.exc.args[0], ast.Name)
            self.assertEqual(
                node.exc.args[0].id, "nas_auto_register_order_projection"
            )
            self.assertIsInstance(node.exc.args[1], ast.Constant)
            checkpoint = node.exc.args[1].value
            self.assertIsInstance(checkpoint, str)
            self.assertNotIn(checkpoint, tagged_sites)
            subordinate: ErrorCode | None = ErrorCode.NAS_AUTO_REGISTER_ORDER
            if len(node.exc.args) == 3:
                raw_subordinate = node.exc.args[2]
                if (
                    isinstance(raw_subordinate, ast.Attribute)
                    and isinstance(raw_subordinate.value, ast.Name)
                    and raw_subordinate.value.id == "ErrorCode"
                ):
                    subordinate = ErrorCode[raw_subordinate.attr]
                else:
                    self.assertIsInstance(raw_subordinate, ast.Attribute)
                    self.assertEqual(raw_subordinate.attr, "code")
                    subordinate = None
            tagged_sites[checkpoint] = subordinate
        self.assertEqual(set(tagged_sites), set(allowlist))
        for checkpoint, subordinate in tagged_sites.items():
            if subordinate is None:
                self.assertGreater(len(allowlist[checkpoint]), 1)
            else:
                self.assertEqual(allowlist[checkpoint], (subordinate,))
        for checkpoint, codes in allowlist.items():
            with self.subTest(checkpoint=checkpoint, mutation="tag-count"):
                self.assertEqual(reducer_text.count(f'"{checkpoint}"'), 2)
            for code in codes:
                with self.subTest(checkpoint=checkpoint, subordinate=code.value):
                    error = NasAutoRegisterOrderError(checkpoint, code)
                    self.assertEqual(
                        error.detail,
                        f"checkpoint={checkpoint} subordinate_code={code.value}",
                    )
                    self.assertEqual(error.code, ErrorCode.NAS_AUTO_REGISTER_ORDER)
                    self.assertNotIn("raw", error.detail)
            rejected = next(code for code in ErrorCode if code not in codes)
            with self.subTest(checkpoint=checkpoint, rejected=rejected.value):
                with self.assertRaises(TypeError):
                    NasAutoRegisterOrderError(checkpoint, rejected)
        with self.assertRaises(TypeError):
            NasAutoRegisterOrderError(
                "unknown-checkpoint", ErrorCode.NAS_AUTO_REGISTER_ORDER
            )

    def test_v27_success_source_wrapper_both_arms_all_outcomes_exact_114(self) -> None:
        outcomes = (
            ("survived", "final-cutoff", 16),
            ("target-disconnected", "slot-start", 3),
            ("non-target", "slot-post-subslots", 2),
        )
        wrapper = (
            V27_SUCCESS_GENERAL_DATA,
            V27_SUCCESS_VOICE_DIAL_GATE,
            V27_SUCCESS_BUFFERED_RESULT,
            V27_SUCCESS_WLAN0_ABSENT,
        )
        for strategy in IMS_LINK_LIVENESS_STRATEGIES:
            for result, boundary, slot in outcomes:
                with self.subTest(strategy=strategy, result=result):
                    source = v27_stream(
                        strategy,
                        result=result,
                        boundary=boundary,
                        slot=slot,
                    )
                    self.assertTrue(source.endswith(b"\n"))
                    for record in wrapper:
                        self.assertEqual(source.count(record + b"\n"), 1)
                    lines = source.splitlines()
                    self.assertLess(
                        lines.index(V27_SUCCESS_GENERAL_DATA),
                        next(
                            index for index, line in enumerate(lines)
                            if line.startswith(
                                b"nas_auto_register phase=prefix-terminal "
                            )
                        ),
                    )
                    gate_index = lines.index(V27_SUCCESS_VOICE_DIAL_GATE)
                    self.assertTrue(
                        lines[gate_index - 1].startswith(
                            b"nas_auto_register phase=cutoff "
                        )
                    )
                    self.assertTrue(
                        lines[gate_index + 1].startswith(
                            b"nas_auto_register_continuity phase=entry "
                        )
                    )
                    self.assertIn(
                        b" prerequisites_ok=0 ",
                        next(
                            line for line in lines
                            if line.startswith(b"qmi_call_done ")
                        ),
                    )
                    buffered_index = lines.index(V27_SUCCESS_BUFFERED_RESULT)
                    self.assertEqual(
                        lines[buffered_index + 1], V27_SUCCESS_WLAN0_ABSENT
                    )
                    projected = _reduce_v27_stream(
                        BytesIO(source),
                        V26_EXPERIMENT,
                        RESERVE_NAS_TAIL_STRATEGY,
                        strategy,
                        V19_HOST_REDUCTION_CONTRACT,
                        CELLULAR_DONE_INVALID_PROJECTION,
                        IMS_LINK_LIVENESS_PROJECTION,
                        NAS_AUTO_REGISTER_ORDER_PROJECTION,
                    )
                    self.assertEqual(len(projected.splitlines()), 114)
                    self.assertEqual(
                        tuple(
                            line.split(b"=", 1)[0].decode("ascii")
                            for line in projected.splitlines()
                        ),
                        V27_OUTPUT_ORDER,
                    )
                    self.assertEqual(
                        projected,
                        _reduce_v26_stream(
                            BytesIO(v26_stream(
                                strategy,
                                result=result,
                                boundary=boundary,
                                slot=slot,
                            )),
                            V26_EXPERIMENT,
                            RESERVE_NAS_TAIL_STRATEGY,
                            strategy,
                            V19_HOST_REDUCTION_CONTRACT,
                            CELLULAR_DONE_INVALID_PROJECTION,
                            IMS_LINK_LIVENESS_PROJECTION,
                        ),
                    )
                    for record in wrapper:
                        self.assertNotIn(record, projected)

    def test_v27_structured_order_and_v26_code_only_regression(self) -> None:
        for strategy in IMS_LINK_LIVENESS_STRATEGIES:
            old_shape = v19_stream(RESERVE_NAS_TAIL_STRATEGY)
            v26_error = self.assert_v26_error(
                old_shape, strategy, ErrorCode.NAS_AUTO_REGISTER_ORDER
            )
            self.assertIs(type(v26_error), ReduceError)
            self.assertFalse(hasattr(v26_error, "detail"))
            v27_error = self.assert_v27_error(
                old_shape, strategy, ErrorCode.NAS_AUTO_REGISTER_ORDER
            )
            self.assertIsInstance(v27_error, NasAutoRegisterOrderError)
            self.assertEqual(
                v27_error.detail,
                "checkpoint=action-slot-state "
                "subordinate_code=nas_auto_register_order",
            )
            poll = v26_stream(strategy).replace(
                b"strategy=reserve-nas-tail-24",
                b"strategy=poll-nas-tail-24",
            )
            poll_error = self.assert_v27_error(
                poll, strategy, ErrorCode.NAS_AUTO_REGISTER_ORDER
            )
            self.assertEqual(
                poll_error.detail,
                "checkpoint=prefix-terminal-state "
                "subordinate_code=nas_auto_register_order",
            )
            self.assertNotIn("raw", v27_error.detail)
        self.assertNotIn(
            ErrorCode.NAS_AUTO_REGISTER_ORDER,
            PUBLIC_V27_CODE_ONLY_ERROR_CODES,
        )
        self.assertIn(
            ErrorCode.NAS_AUTO_REGISTER_ORDER,
            PUBLIC_V27_STRUCTURED_ERROR_CODES,
        )
        self.assertEqual(V27_OUTPUT_ORDER, V26_OUTPUT_ORDER)

    def test_v27_private_adapter_discards_caught_detail(self) -> None:
        import tools.rung17b.reduce_nclear_native_ims as reducer_module

        class DetailedPrivateError(ReduceError):
            def __init__(self) -> None:
                self.detail = "private=secret raw=123"
                super().__init__(ErrorCode.IMSA_FINAL_SLOT_CONTRACT)

        original = reducer_module._reduce_v18_stream

        def fail_private(*args: object, **kwargs: object) -> bytes:
            raise DetailedPrivateError()

        reducer_module._reduce_v18_stream = fail_private
        try:
            for helper, checkpoint, args in (
                (
                    reducer_module._require_v19_upstream_success,
                    "upstream-success-adapter",
                    ([],),
                ),
                (
                    reducer_module._require_v19_completed_action_prefix,
                    "completed-action-prefix-adapter",
                    ([], 0),
                ),
            ):
                with self.subTest(checkpoint=checkpoint):
                    with self.assertRaises(NasAutoRegisterOrderError) as raised:
                        helper(
                            *args,
                            nas_auto_register_order_projection=(
                                NAS_AUTO_REGISTER_ORDER_PROJECTION
                            ),
                        )
                    self.assertEqual(
                        raised.exception.detail,
                        f"checkpoint={checkpoint} "
                        "subordinate_code=imsa_final_slot_contract",
                    )
                    self.assertNotIn("secret", raised.exception.detail)
                    self.assertNotIn("123", raised.exception.detail)
        finally:
            reducer_module._reduce_v18_stream = original

    def test_v28_contract_constants_closed_pairs_and_anchor(self) -> None:
        expected = (
            ("payload-exit", ("shape", "order", "relation")),
            ("payload-snapshot", ("shape", "order", "relation")),
            ("control-done", ("shape", "order", "relation")),
            ("tail-ticks", ("shape", "order", "relation")),
            ("terminal-eof", ("order",)),
        )
        self.assertEqual(V28_STAGE0_PAYLOAD_COMPLETION_ALLOWLIST, expected)
        self.assertEqual(sum(len(reasons) for _, reasons in expected), 13)
        self.assertEqual(
            V28_STAGE0_PAYLOAD_COMPLETION_DETAIL_FIELDS,
            ("checkpoint", "reason"),
        )
        self.assertEqual(V28_OUTPUT_ORDER, V27_OUTPUT_ORDER)
        self.assertEqual(len(V28_OUTPUT_ORDER), 114)
        self.assertEqual(
            PUBLIC_V28_CODE_ONLY_ERROR_CODES,
            PUBLIC_V27_CODE_ONLY_ERROR_CODES,
        )
        self.assertEqual(
            PUBLIC_V28_STRUCTURED_ERROR_CODES,
            frozenset(
                {
                    *PUBLIC_V27_STRUCTURED_ERROR_CODES,
                    ErrorCode.STAGE0_PAYLOAD_COMPLETION_INVALID,
                }
            ),
        )
        for checkpoint, reasons in expected:
            for reason in reasons:
                with self.subTest(checkpoint=checkpoint, reason=reason):
                    error = Stage0PayloadCompletionError(checkpoint, reason)
                    self.assertEqual(
                        error.detail,
                        f"checkpoint={checkpoint} reason={reason}",
                    )
                    self.assertEqual(
                        error.code,
                        ErrorCode.STAGE0_PAYLOAD_COMPLETION_INVALID,
                    )
            with self.assertRaises(TypeError):
                Stage0PayloadCompletionError(checkpoint, "raw-value")
        with self.assertRaises(TypeError):
            Stage0PayloadCompletionError("private-checkpoint", "order")
        reducer_text = REDUCER.read_text()
        self.assertIn(
            "@ref LLP 0157#v28-closed-pid1-payload-completion-tail-projection",
            reducer_text,
        )
        heading = next(
            line for line in LLP_0157.read_text().splitlines()
            if line
            == "##### v28 closed PID1 payload-completion tail projection"
        )
        self.assertEqual(
            "-".join(heading.lstrip("#").strip().lower().split()),
            "v28-closed-pid1-payload-completion-tail-projection",
        )

    def test_v28_success_both_arms_outcomes_and_trigger_domains_exact_114(
        self,
    ) -> None:
        outcomes = (
            ("survived", "final-cutoff", 16),
            ("target-disconnected", "slot-start", 3),
            ("non-target", "slot-post-subslots", 2),
        )
        for strategy in IMS_LINK_LIVENESS_STRATEGIES:
            for result, boundary, slot in outcomes:
                expected = _reduce_v27_stream(
                    BytesIO(v27_stream(
                        strategy, result=result, boundary=boundary, slot=slot
                    )),
                    V26_EXPERIMENT,
                    RESERVE_NAS_TAIL_STRATEGY,
                    strategy,
                    V19_HOST_REDUCTION_CONTRACT,
                    CELLULAR_DONE_INVALID_PROJECTION,
                    IMS_LINK_LIVENESS_PROJECTION,
                    NAS_AUTO_REGISTER_ORDER_PROJECTION,
                )
                for first_tick in (1, 2, 3):
                    with self.subTest(
                        strategy=strategy,
                        result=result,
                        first_tick=first_tick,
                    ):
                        source = v28_stream(
                            strategy,
                            result=result,
                            boundary=boundary,
                            slot=slot,
                            first_tick=first_tick,
                        )
                        projected = _reduce_v28_stream(
                            BytesIO(source),
                            V26_EXPERIMENT,
                            RESERVE_NAS_TAIL_STRATEGY,
                            strategy,
                            V19_HOST_REDUCTION_CONTRACT,
                            CELLULAR_DONE_INVALID_PROJECTION,
                            IMS_LINK_LIVENESS_PROJECTION,
                            NAS_AUTO_REGISTER_ORDER_PROJECTION,
                            STAGE0_PAYLOAD_COMPLETION_PROJECTION,
                        )
                        self.assertEqual(projected, expected)
                        self.assertEqual(len(projected.splitlines()), 114)
                        self.assertEqual(
                            tuple(
                                line.split(b"=", 1)[0].decode("ascii")
                                for line in projected.splitlines()
                            ),
                            V28_OUTPUT_ORDER,
                        )
                        for private_name in (
                            b"pid",
                            b"elapsed",
                            b"by_name",
                            b"metadata_entries",
                            b"tmp_entries",
                            b"stage0 tick",
                        ):
                            self.assertNotIn(private_name, projected)

        for strategy in IMS_LINK_LIVENESS_STRATEGIES:
            for trigger_tick in (0, 1, 2):
                by_name = 1 if trigger_tick < 2 else -1
                metadata = trigger_tick % 2
                metadata_entries = 18 if metadata else -1
                common_parent = (
                    (
                        "EXPOSE stage0 event=stage0_control_dispatch "
                        f"tick={trigger_tick} by_name={by_name} usb_ready=1\n"
                        "EXPOSE stage0 event=stage0_control_begin "
                        f"trigger_tick={trigger_tick} seconds=420 "
                        f"metadata={metadata}\n"
                        "EXPOSE stage0 event=stage0_payload_begin "
                        "tool=/expose-tool rc=/expose-rc timeout=420 "
                        f"metadata={metadata} acm_fd=7\n"
                    ).encode("ascii")
                )
                prompt = (
                    f"EXPOSE stage0 tick={trigger_tick} "
                    "command=status|reboot|panic\n"
                ).encode("ascii")
                for prompt_visible in (False, True):
                    with self.subTest(
                        strategy=strategy,
                        trigger_tick=trigger_tick,
                        prompt_visible=prompt_visible,
                    ):
                        child = with_v28_pid1_completion(
                            v27_stream(strategy),
                            metadata=metadata,
                            metadata_entries=metadata_entries,
                            first_tick=trigger_tick + 1,
                        )
                        projected = _reduce_v28_stream(
                            BytesIO(
                                (prompt if prompt_visible else b"")
                                + common_parent
                                + child
                            ),
                            V26_EXPERIMENT,
                            RESERVE_NAS_TAIL_STRATEGY,
                            strategy,
                            V19_HOST_REDUCTION_CONTRACT,
                            CELLULAR_DONE_INVALID_PROJECTION,
                            IMS_LINK_LIVENESS_PROJECTION,
                            NAS_AUTO_REGISTER_ORDER_PROJECTION,
                            STAGE0_PAYLOAD_COMPLETION_PROJECTION,
                        )
                        self.assertEqual(len(projected.splitlines()), 114)

    def test_v28_tail_valid_closed_domain_extremes_and_invalid_outcomes(
        self,
    ) -> None:
        valid_tails = (
            {
                "pid": 1,
                "elapsed": 0,
                "by_name": -1,
                "metadata_entries": -1,
                "tmp_entries": -1,
                "metadata": 0,
                "first_tick": 3,
            },
            {
                "pid": 2147483647,
                "elapsed": 420,
                "by_name": 2147483647,
                "metadata_entries": 2147483647,
                "tmp_entries": 2147483647,
                "metadata": 1,
                "first_tick": 1,
            },
            {
                "metadata_entries": -1,
                "metadata": 1,
                "first_tick": 2,
            },
        )
        for strategy in IMS_LINK_LIVENESS_STRATEGIES:
            for values in valid_tails:
                with self.subTest(strategy=strategy, values=values):
                    projected = _reduce_v28_stream(
                        BytesIO(with_v28_pid1_completion(
                            v27_stream(strategy), **values
                        )),
                        V26_EXPERIMENT,
                        RESERVE_NAS_TAIL_STRATEGY,
                        strategy,
                        V19_HOST_REDUCTION_CONTRACT,
                        CELLULAR_DONE_INVALID_PROJECTION,
                        IMS_LINK_LIVENESS_PROJECTION,
                        NAS_AUTO_REGISTER_ORDER_PROJECTION,
                        STAGE0_PAYLOAD_COMPLETION_PROJECTION,
                    )
                    self.assertEqual(len(projected.splitlines()), 114)

            for failed_check, kwargs in (
                ("source-ready", {}),
                ("action-deadline", {"stage": "post-action"}),
                ("entry-wds-continuity", {}),
            ):
                with self.subTest(
                    strategy=strategy, invalid=failed_check
                ):
                    source = with_v28_pid1_completion(
                        v26_invalid_stream(strategy, failed_check, **kwargs),
                        first_tick=2,
                    )
                    error = self.assert_v28_error(
                        source, strategy, ErrorCode.IMS_LINK_LIVENESS_INVALID
                    )
                    self.assertIsInstance(error, V19ProjectionError)
                    damaged = source.replace(
                        b"timed_out=0 status=0",
                        b"timed_out=1 status=0",
                        1,
                    )
                    self.assert_v28_completion_error(
                        damaged, strategy, "payload-exit", "relation"
                    )

    def test_v28_tail_shape_order_relation_and_every_adjacency(self) -> None:
        for strategy in IMS_LINK_LIVENESS_STRATEGIES:
            source = v28_stream(strategy)
            payload = source.index(V19_PAYLOAD_DONE + b"\n")
            prefix = source[: payload + len(V19_PAYLOAD_DONE) + 1]
            tail = source[len(prefix):].splitlines()
            self.assertGreaterEqual(len(tail), 13)

            for early in tail[:3]:
                with self.subTest(
                    strategy=strategy, mutation="pre-payload-tail", early=early
                ):
                    self.assert_v28_completion_error(
                        early + b"\n" + source,
                        strategy,
                        "payload-exit",
                        "order",
                    )

            shape_mutations = (
                (0, b"pid=317", b"pid=0317", "payload-exit"),
                (1, b"by_name=72", b"by_name=072", "payload-snapshot"),
                (2, b"seconds=420", b"seconds=0420", "control-done"),
                (3, b"tick=1", b"tick=01", "tail-ticks"),
            )
            for index, old, new, checkpoint in shape_mutations:
                damaged = [*tail]
                damaged[index] = damaged[index].replace(old, new, 1)
                with self.subTest(
                    strategy=strategy, checkpoint=checkpoint, reason="shape"
                ):
                    self.assert_v28_completion_error(
                        prefix + b"\n".join(damaged) + b"\n",
                        strategy,
                        checkpoint,
                        "shape",
                    )

            order_missing = (
                (0, "payload-exit"),
                (1, "payload-snapshot"),
                (2, "control-done"),
            )
            for index, checkpoint in order_missing:
                damaged = [*tail]
                del damaged[index]
                with self.subTest(
                    strategy=strategy,
                    checkpoint=checkpoint,
                    mutation="missing",
                ):
                    self.assert_v28_completion_error(
                        prefix + b"\n".join(damaged) + b"\n",
                        strategy,
                        checkpoint,
                        "order",
                    )

            for index, checkpoint in (
                (0, "payload-exit"),
                (1, "payload-snapshot"),
                (2, "control-done"),
                (3, "tail-ticks"),
            ):
                for label, inserted in (
                    ("unknown", b"private raw=secret"),
                    ("blank", b""),
                ):
                    damaged = [*tail]
                    damaged.insert(index, inserted)
                    with self.subTest(
                        strategy=strategy,
                        checkpoint=checkpoint,
                        mutation=label,
                    ):
                        self.assert_v28_completion_error(
                            prefix + b"\n".join(damaged) + b"\n",
                            strategy,
                            checkpoint,
                            "order",
                        )

            for index, checkpoint, reason in (
                (0, "payload-snapshot", "order"),
                (1, "control-done", "order"),
                (2, "tail-ticks", "order"),
                (3, "tail-ticks", "relation"),
            ):
                damaged = [*tail]
                damaged.insert(index + 1, damaged[index])
                with self.subTest(
                    strategy=strategy,
                    checkpoint=checkpoint,
                    mutation="duplicate",
                ):
                    self.assert_v28_completion_error(
                        prefix + b"\n".join(damaged) + b"\n",
                        strategy,
                        checkpoint,
                        reason,
                    )

            for index, checkpoint, reason in (
                (0, "payload-exit", "order"),
                (1, "payload-snapshot", "order"),
                (2, "control-done", "order"),
                (3, "tail-ticks", "relation"),
            ):
                damaged = [*tail]
                damaged[index], damaged[index + 1] = (
                    damaged[index + 1], damaged[index]
                )
                with self.subTest(
                    strategy=strategy,
                    checkpoint=checkpoint,
                    mutation="reordered",
                ):
                    self.assert_v28_completion_error(
                        prefix + b"\n".join(damaged) + b"\n",
                        strategy,
                        checkpoint,
                        reason,
                    )

            no_ticks = prefix + b"\n".join(tail[:3]) + b"\n"
            self.assert_v28_completion_error(
                no_ticks, strategy, "tail-ticks", "order"
            )
            missing_final = prefix + b"\n".join(tail[:-1]) + b"\n"
            self.assert_v28_completion_error(
                missing_final, strategy, "tail-ticks", "order"
            )
            malformed_final = prefix + b"\n".join(tail)
            self.assert_v28_completion_error(
                malformed_final, strategy, "tail-ticks", "shape"
            )
            for extra in (
                b"private raw=secret\n",
                tail[-1] + b"\n",
                b"\n",
            ):
                with self.subTest(strategy=strategy, extra=extra):
                    self.assert_v28_completion_error(
                        source + extra, strategy, "terminal-eof", "order"
                    )

    def test_v28_tail_all_source_field_relations_close(self) -> None:
        replacements = (
            (b"pid=317", b"pid=0", "payload-exit"),
            (b"pid=317", b"pid=2147483648", "payload-exit"),
            (b"timed_out=0", b"timed_out=1", "payload-exit"),
            (b"status=0", b"status=1", "payload-exit"),
            (b"elapsed=175", b"elapsed=-1", "payload-exit"),
            (b"elapsed=175", b"elapsed=421", "payload-exit"),
            (b"by_name=72", b"by_name=-2", "payload-snapshot"),
            (b"by_name=72", b"by_name=2147483648", "payload-snapshot"),
            (b"metadata_entries=18", b"metadata_entries=-2", "payload-snapshot"),
            (b"metadata_entries=18", b"metadata_entries=2147483648", "payload-snapshot"),
            (b"tmp_entries=4", b"tmp_entries=-2", "payload-snapshot"),
            (b"tmp_entries=4", b"tmp_entries=2147483648", "payload-snapshot"),
            (b"seconds=420", b"seconds=419", "control-done"),
            (b"seconds=420", b"seconds=421", "control-done"),
            (b"metadata=1", b"metadata=-1", "control-done"),
            (b"metadata=1", b"metadata=2", "control-done"),
        )
        for strategy in IMS_LINK_LIVENESS_STRATEGIES:
            source = v28_stream(strategy)
            payload_end = (
                source.index(V19_PAYLOAD_DONE + b"\n")
                + len(V19_PAYLOAD_DONE)
                + 1
            )
            source_prefix = source[:payload_end]
            source_tail = source[payload_end:]
            for old, new, checkpoint in replacements:
                with self.subTest(
                    strategy=strategy, checkpoint=checkpoint, mutation=new
                ):
                    self.assert_v28_completion_error(
                        source_prefix + source_tail.replace(old, new, 1),
                        strategy,
                        checkpoint,
                        "relation",
                    )
            metadata_zero = with_v28_pid1_completion(
                v27_stream(strategy), metadata=0, metadata_entries=18
            )
            self.assert_v28_completion_error(
                metadata_zero, strategy, "control-done", "relation"
            )
            for first_tick in (-1, 0, 4):
                with self.subTest(strategy=strategy, first_tick=first_tick):
                    self.assert_v28_completion_error(
                        with_v28_pid1_completion(
                            v27_stream(strategy), first_tick=first_tick
                        ),
                        strategy,
                        "tail-ticks",
                        "relation",
                    )
            self.assert_v28_completion_error(
                source_prefix + source_tail.replace(
                    b"tick=1", b"tick=11", 1
                ),
                strategy,
                "tail-ticks",
                "relation",
            )
            skipped_tick = source.replace(
                b"EXPOSE stage0 tick=2 command=status|reboot|panic\n",
                b"",
                1,
            )
            self.assert_v28_completion_error(
                skipped_tick, strategy, "tail-ticks", "relation"
            )

    def test_v28_cli_projection_cross_version_and_structured_failure(self) -> None:
        for strategy in IMS_LINK_LIVENESS_STRATEGIES:
            argv = [
                sys.executable,
                "-B",
                "-I",
                "-S",
                str(REDUCER),
                V26_EXPERIMENT,
                RESERVE_NAS_TAIL_STRATEGY,
                strategy,
                V19_HOST_REDUCTION_CONTRACT,
                CELLULAR_DONE_INVALID_PROJECTION,
                IMS_LINK_LIVENESS_PROJECTION,
                NAS_AUTO_REGISTER_ORDER_PROJECTION,
                STAGE0_PAYLOAD_COMPLETION_PROJECTION,
            ]
            rejected = subprocess.run(
                argv,
                input=v28_stream(strategy),
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                check=False,
            )
            self.assertEqual(rejected.returncode, 1)
            self.assertEqual(rejected.stdout, b"")
            self.assertEqual(
                rejected.stderr,
                b"native IMS diagnostic reduction failed "
                b"code=experiment_contract\n",
            )
            for private in (b"317", b"pid", b"elapsed"):
                self.assertNotIn(private, rejected.stderr)

            old_arity = subprocess.run(
                argv[:-1],
                input=v27_stream(strategy),
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                check=False,
            )
            self.assertEqual(old_arity.returncode, 1)
            self.assertEqual(old_arity.stdout, b"")
            self.assertEqual(
                old_arity.stderr,
                b"native IMS diagnostic reduction failed "
                b"code=experiment_contract\n",
            )
            old_output = _reduce_v27_stream(
                BytesIO(v27_stream(strategy)),
                V26_EXPERIMENT,
                RESERVE_NAS_TAIL_STRATEGY,
                strategy,
                V19_HOST_REDUCTION_CONTRACT,
                CELLULAR_DONE_INVALID_PROJECTION,
                IMS_LINK_LIVENESS_PROJECTION,
                NAS_AUTO_REGISTER_ORDER_PROJECTION,
            )
            self.assertEqual(len(old_output.splitlines()), 114)
            old_rejects_new = self.assert_v27_error(
                v28_stream(strategy),
                strategy,
                ErrorCode.NAS_AUTO_REGISTER_ORDER,
            )
            self.assertIsInstance(old_rejects_new, NasAutoRegisterOrderError)
            self.assertEqual(
                old_rejects_new.detail,
                "checkpoint=post-payload "
                "subordinate_code=payload_done_duplicate",
            )
            self.assert_v28_completion_error(
                v27_stream(strategy), strategy, "payload-exit", "order"
            )

    def test_v26_invalid_held_chain_every_gap_closes(self) -> None:
        """No ignored line may splice the source-local failure receipt."""
        cases = (
            ("source-ready", {}),
            ("action-deadline", {"stage": "post-drain"}),
            ("entry-wds-drain", {}),
            ("entry-wds-continuity", {}),
        )
        closed_codes = {
            ErrorCode.IMS_LINK_LIVENESS_ORDER,
            ErrorCode.NAS_AUTO_REGISTER_ORDER,
            ErrorCode.NAS_AUTO_REGISTER_CONTINUITY_ORDER,
        }

        def assert_closed(source: bytes, strategy: str) -> None:
            with self.assertRaises(ReduceError) as raised:
                _reduce_v26_stream(
                    BytesIO(source), V26_EXPERIMENT,
                    RESERVE_NAS_TAIL_STRATEGY, strategy,
                    V19_HOST_REDUCTION_CONTRACT,
                    CELLULAR_DONE_INVALID_PROJECTION,
                    IMS_LINK_LIVENESS_PROJECTION,
                )
            self.assertNotIsInstance(raised.exception, V19ProjectionError)
            self.assertIn(raised.exception.code, closed_codes)
            self.assertNotIn("secret", str(raised.exception))

        for strategy in IMS_LINK_LIVENESS_STRATEGIES:
            for failed_check, kwargs in cases:
                source = v26_invalid_stream(strategy, failed_check, **kwargs)
                lines = source.splitlines()
                invalid = next(
                    line for line in lines
                    if line.startswith(b"ims_link_liveness phase=invalid ")
                )
                boundary = next(
                    token.split(b"=", 1)[1]
                    for token in invalid.split(b" ")
                    if token.startswith(b"boundary=")
                )
                precursor = next(
                    line for line in lines
                    if line.startswith(
                        b"nas_auto_register phase=entry "
                        if boundary == b"prepare"
                        else b"nas_auto_register phase=slot "
                             b"strategy=reserve-nas-tail-24 slot=3 "
                    )
                )
                chain = [precursor]
                if failed_check in {
                    "entry-wds-drain", "entry-wds-continuity"
                }:
                    chain.append(next(
                        line for line in lines
                        if line.startswith(
                            b"ims_wds result=connection-continuity-invalid "
                            b"phase=nas-auto-register-liveness "
                        )
                    ))
                chain.extend(
                    (
                        invalid,
                        V26_INVALID_VOICE_DIAL_GATE,
                        next(
                            line for line in lines
                            if line.startswith(
                                V26_CELLULAR_DONE_INVALID_MARKER_PREFIX
                            )
                        ),
                        next(
                            line for line in lines
                            if line.startswith(b"qmi_cellular_done ")
                        ),
                        next(
                            line for line in lines
                            if line.startswith(b"qmi_call_done ")
                        ),
                        V26_INVALID_BUFFERED_RESULT,
                        V26_INVALID_WLAN0_ABSENT,
                        V26_PAYLOAD_DONE,
                    )
                )
                for index, record in enumerate(chain):
                    with self.subTest(
                        strategy=strategy, failed_check=failed_check,
                        mutation="missing", gap=index,
                    ):
                        assert_closed(
                            source.replace(record + b"\n", b"", 1), strategy
                        )
                unrelated = v26_ims_link_liveness_terminal(strategy)
                for index, left in enumerate(chain):
                    for mutation, inserted in (
                        ("unknown", b"private raw=secret"),
                        ("unrelated", unrelated),
                        ("blank", b""),
                        ("duplicate", left),
                    ):
                        with self.subTest(
                            strategy=strategy, failed_check=failed_check,
                            mutation=mutation, gap=index,
                        ):
                            damaged = source.replace(
                                left + b"\n",
                                left + b"\n" + inserted + b"\n",
                                1,
                            )
                            assert_closed(damaged, strategy)
                for index, (left, right) in enumerate(zip(chain, chain[1:])):
                    with self.subTest(
                        strategy=strategy, failed_check=failed_check,
                        mutation="reordered", gap=index,
                    ):
                        assert_closed(
                            source.replace(
                                left + b"\n" + right + b"\n",
                                right + b"\n" + left + b"\n",
                                1,
                            ),
                            strategy,
                        )

            wrapper_source = v26_invalid_stream(strategy, "source-ready")
            for old, new in (
                (b"status=1", b"status=0"),
                (b"signal=0", b"signal=1"),
                (b"timed_out=0", b"timed_out=1"),
                (b"group_quiescent=yes", b"group_quiescent=no"),
                (b"replay=exact", b"replay=failed"),
                (b"retired_at_start=yes", b"retired_at_start=no"),
            ):
                with self.subTest(strategy=strategy, wrapper_field=old):
                    assert_closed(
                        wrapper_source.replace(
                            V26_INVALID_BUFFERED_RESULT,
                            V26_INVALID_BUFFERED_RESULT.replace(old, new, 1),
                            1,
                        ),
                        strategy,
                    )
            for replacement in (
                V26_INVALID_WLAN0_ABSENT.replace(
                    b"wlan0_absent_after_qmi", b"wlan0_present_after_qmi", 1
                ),
                V26_INVALID_WLAN0_ABSENT.replace(
                    b"/sys/class/net/wlan0", b"/sys/class/net/rmnet_data1", 1
                ),
                b"EXPOSE payload event=payload_stat "
                b"label=wlan0_absent_after_qmi mode=40755 dir=1 reg=0 blk=0 "
                b"size=0 path=/sys/class/net/wlan0",
            ):
                with self.subTest(strategy=strategy, wlan0=replacement):
                    assert_closed(
                        wrapper_source.replace(
                            V26_INVALID_WLAN0_ABSENT, replacement, 1
                        ),
                        strategy,
                    )

    def test_v29_contract_constants_marker_and_output_order(self) -> None:
        self.assertEqual(
            V29_EXPERIMENT,
            "ims-owner-quiet-pre-nas-reserve-tail-reserve-late-ims-rs-"
            "110s-nas-owner-lifetime-quiet-final-read-only",
        )
        self.assertEqual(
            NAS_OWNER_LIFETIME_PROJECTION,
            "producer-a0-plus63000-clean-wds-close-vs-retain-through-"
            "continuity-no-raw-closed-v1",
        )
        self.assertEqual(
            tuple(NAS_OWNER_LIFETIME_STRATEGIES),
            (
                CLOSE_NAS_OWNER_AT_CUTOFF_STRATEGY,
                RETAIN_NAS_OWNER_THROUGH_CONTINUITY_STRATEGY,
            ),
        )
        self.assertEqual(len(V28_OUTPUT_ORDER), 114)
        self.assertEqual(len(V29_OUTPUT_ORDER), 123)
        self.assertEqual(len(set(V29_OUTPUT_ORDER)), 123)
        self.assertEqual(
            tuple(
                name
                for name in V29_OUTPUT_ORDER
                if name not in V29_NAS_OWNER_LIFETIME_OUTPUT_FIELDS
            ),
            V28_OUTPUT_ORDER,
        )
        insert = V29_OUTPUT_ORDER.index(
            "nas_owner_lifetime_close_at_cutoff_strategy"
        )
        self.assertEqual(
            V29_OUTPUT_ORDER[insert : insert + 9],
            V29_NAS_OWNER_LIFETIME_OUTPUT_FIELDS,
        )
        self.assertEqual(
            V29_OUTPUT_ORDER[insert - 1],
            "ims_link_liveness_send_successes",
        )
        self.assertEqual(V29_OUTPUT_ORDER[insert + 9], "imsa_final_paired_strategy")
        self.assertEqual(V29_CELLULAR_DONE_INVALID_FIELD_COUNT, 20)
        self.assertEqual(
            V29_CELLULAR_DONE_INVALID_FIELD_ORDER,
            "cellular-done-invalid-20-field-order-v4",
        )
        self.assertEqual(
            V29_CELLULAR_DONE_INVALID_FIELD_NAMES,
            (
                "strategy", "failed_gate", "pre_window_entry_blocker",
                "action_state", "action_slots_completed",
                "continuity_state", "continuity_result",
                "readiness_slots_completed", "dms_success",
                "imsa_pre_window_status", "post_general_wds_success",
                "nas_action_status", "ims_link_liveness_status",
                "nas_owner_lifetime_status", "nas_continuity_status",
                "nas_readiness_status", "nas_serving_observation",
                "nas_legacy_registration_one",
                "expected_nas_legacy_registration_one",
                "cellular_fixed_failure",
            ),
        )
        owner_index = QMI_CELLULAR_DONE_V29_KEYS.index(
            "nas_owner_lifetime_status"
        )
        self.assertEqual(
            QMI_CELLULAR_DONE_V29_KEYS[owner_index - 1 : owner_index + 2],
            (
                "ims_link_liveness_status",
                "nas_owner_lifetime_status",
                "nas_continuity_status",
            ),
        )
        self.assertEqual(
            NAS_OWNER_LIFETIME_INVALID_DETAIL_FIELDS,
            ("boundary", "reason", "failed_check"),
        )
        self.assertIn(
            ErrorCode.NAS_OWNER_LIFETIME_INVALID,
            PUBLIC_V29_STRUCTURED_ERROR_CODES,
        )
        self.assertNotIn(
            ErrorCode.NAS_OWNER_LIFETIME_INVALID,
            PUBLIC_V28_STRUCTURED_ERROR_CODES,
        )
        self.assertIn(
            ErrorCode.NAS_OWNER_LIFETIME_ORDER,
            PUBLIC_V29_CODE_ONLY_ERROR_CODES,
        )
        llp = LLP_0157.read_text(encoding="utf-8")
        self.assertIn(
            "##### v29 A0 plus63000 NAS owner lifetime discriminator",
            llp,
        )

    def test_v29_success_both_arms_all_outcomes_exact_123(self) -> None:
        outcomes = (
            ("survived", "final-cutoff", 16),
            ("target-disconnected", "final-entry", 0),
            ("non-target", "slot-start", 2),
        )
        owner_expected = {
            CLOSE_NAS_OWNER_AT_CUTOFF_STRATEGY: (1, 0, 1, 1, 1, 1, 0, 0, 1),
            RETAIN_NAS_OWNER_THROUGH_CONTINUITY_STRATEGY: (0, 1, 1, 1, 1, 0, 1, 1, 1),
        }
        for strategy, expected_owner in owner_expected.items():
            for result, boundary, slot in outcomes:
                with self.subTest(
                    strategy=strategy, result=result, boundary=boundary
                ):
                    source = v29_stream(
                        strategy,
                        result=result,
                        boundary=boundary,
                        slot=slot,
                    )
                    reduced = reduced_v29(
                        source,
                        strategy,
                    )
                    self.assertEqual(tuple(reduced), V29_OUTPUT_ORDER)
                    self.assertEqual(
                        tuple(
                            reduced[name]
                            for name in V29_NAS_OWNER_LIFETIME_OUTPUT_FIELDS
                        ),
                        expected_owner,
                    )
                    self.assertEqual(
                        (
                            reduced["nas_tail_reserve24_strategy"],
                            reduced["nas_auto_register_common_prefix_requests"],
                            reduced["nas_auto_register_common_prefix_responses"],
                            reduced["nas_tail_transactions_reserved"],
                            reduced["nas_tail_requests"],
                            reduced["nas_tail_responses"],
                            reduced["nas_auto_register_total_requests"],
                            reduced["nas_auto_register_total_responses"],
                            reduced["nas_auto_register_final_transaction"],
                            reduced["voice_dial_records"],
                            reduced["diagnostic_call_path_disabled"],
                        ),
                        (1, 5, 5, 25, 0, 0, 5, 5, 31, 0, 1),
                    )
                    self.assertEqual(
                        reduced["nas_auto_register_owner_closed"],
                        expected_owner[5],
                    )
                    old = reduced_v28(
                        v28_stream(
                            RESERVE_LATE_IMS_RS_STRATEGY,
                            result=result,
                            boundary=boundary,
                            slot=slot,
                        ),
                        RESERVE_LATE_IMS_RS_STRATEGY,
                    )
                    for name in V28_OUTPUT_ORDER:
                        if name == "nas_auto_register_owner_closed":
                            continue
                        self.assertEqual(reduced[name], old[name], name)
                    lines = source.splitlines()
                    cutoff_index = next(
                        index
                        for index, line in enumerate(lines)
                        if line.startswith(b"nas_auto_register phase=cutoff ")
                    )
                    self.assertEqual(
                        lines[cutoff_index + 1], V27_SUCCESS_VOICE_DIAL_GATE
                    )
                    self.assertTrue(
                        lines[cutoff_index + 2].startswith(
                            b"nas_auto_register_continuity phase=entry "
                        )
                    )
                    qmi_call = next(
                        line
                        for line in lines
                        if line.startswith(b"qmi_call_done ")
                    )
                    self.assertIn(b" prerequisites_ok=0 ", qmi_call)

        for strategy in NAS_OWNER_LIFETIME_STRATEGIES:
            source = v29_stream(strategy)
            cutoff = next(
                line
                for line in source.splitlines()
                if line.startswith(b"nas_auto_register phase=cutoff ")
            )
            entry = next(
                line
                for line in source.splitlines()
                if line.startswith(b"nas_auto_register_continuity phase=entry ")
            )

            def assert_gate_closed(damaged: bytes) -> None:
                error = self.assert_v29_error(
                    damaged,
                    strategy,
                    ErrorCode.NAS_AUTO_REGISTER_CONTINUITY_ORDER,
                )
                self.assertNotIsInstance(error, V19ProjectionError)

            mutations = (
                source.replace(
                    V27_SUCCESS_VOICE_DIAL_GATE,
                    b"voice_dial_gate prerequisites_ok=1",
                    1,
                ),
                source.replace(V27_SUCCESS_VOICE_DIAL_GATE + b"\n", b"", 1),
                source.replace(
                    V27_SUCCESS_VOICE_DIAL_GATE + b"\n",
                    (V27_SUCCESS_VOICE_DIAL_GATE + b"\n") * 2,
                    1,
                ),
                source.replace(
                    cutoff + b"\n",
                    cutoff + b"\nprivate raw=secret\n",
                    1,
                ),
                source.replace(
                    V27_SUCCESS_VOICE_DIAL_GATE + b"\n",
                    V27_SUCCESS_VOICE_DIAL_GATE
                    + b"\nprivate raw=secret\n",
                    1,
                ),
                source.replace(
                    cutoff
                    + b"\n"
                    + V27_SUCCESS_VOICE_DIAL_GATE
                    + b"\n"
                    + entry
                    + b"\n",
                    cutoff
                    + b"\n"
                    + entry
                    + b"\n"
                    + V27_SUCCESS_VOICE_DIAL_GATE
                    + b"\n",
                    1,
                ),
            )
            for index, damaged in enumerate(mutations):
                with self.subTest(strategy=strategy, gate_mutation=index):
                    self.assertNotEqual(damaged, source)
                    assert_gate_closed(damaged)

    def test_v29_owner_invalid_exact_source_rows_and_projection(self) -> None:
        self.assertEqual(
            sum(
                len(v29_owner_invalid_rows(strategy))
                for strategy in NAS_OWNER_LIFETIME_STRATEGIES
            ),
            19,
        )
        expected_public = {
            strategy: {
                (boundary, reason, failed_check)
                for boundary, reason, failed_check, _status, _progress
                in v29_owner_invalid_rows(strategy)
            }
            for strategy in NAS_OWNER_LIFETIME_STRATEGIES
        }
        self.assertEqual(
            {key: len(value) for key, value in expected_public.items()},
            {
                CLOSE_NAS_OWNER_AT_CUTOFF_STRATEGY: 7,
                RETAIN_NAS_OWNER_THROUGH_CONTINUITY_STRATEGY: 8,
            },
        )
        allowlist = {
            boundary: set(pairs)
            for boundary, pairs in NAS_OWNER_LIFETIME_INVALID_ALLOWLIST
        }
        self.assertEqual(
            expected_public[CLOSE_NAS_OWNER_AT_CUTOFF_STRATEGY],
            {
                (boundary, reason, failed_check)
                for boundary, pairs in allowlist.items()
                for reason, failed_check in pairs
                if not (
                    (
                        boundary == "continuity-release"
                        and reason == "owner-close-failed"
                    )
                    or (
                        boundary == "cutoff-action"
                        and reason == "internal-contract"
                        and failed_check == "owner-action"
                    )
                )
            },
        )
        self.assertEqual(
            expected_public[RETAIN_NAS_OWNER_THROUGH_CONTINUITY_STRATEGY],
            {
                (boundary, reason, failed_check)
                for boundary, pairs in allowlist.items()
                for reason, failed_check in pairs
                if not (
                    boundary == "cutoff-action"
                    and reason == "owner-close-failed"
                )
            },
        )
        for strategy in NAS_OWNER_LIFETIME_STRATEGIES:
            for row in v29_owner_invalid_rows(strategy):
                boundary, reason, failed_check, status, progress = row
                for result in (
                    ("survived", "final-cutoff", 16),
                    ("target-disconnected", "slot-start", 3),
                    ("non-target", "slot-post-subslots", 2),
                ) if boundary == "continuity-release" else (
                    ("survived", "final-cutoff", 16),
                ):
                    with self.subTest(
                        strategy=strategy,
                        boundary=boundary,
                        reason=reason,
                        failed_check=failed_check,
                        progress=progress,
                        result=result[0],
                    ):
                        error = self.assert_v29_owner_invalid(
                            v29_invalid_stream(
                                strategy,
                                row,
                                result=result[0],
                                result_boundary=result[1],
                                result_slot=result[2],
                            ),
                            strategy,
                            boundary,
                            reason,
                            failed_check,
                        )
                        self.assertNotIn(str(status), error.detail)

    def test_v29_success_records_are_adjacent_arm_exact_and_closed(self) -> None:
        other_strategy = {
            CLOSE_NAS_OWNER_AT_CUTOFF_STRATEGY:
                RETAIN_NAS_OWNER_THROUGH_CONTINUITY_STRATEGY,
            RETAIN_NAS_OWNER_THROUGH_CONTINUITY_STRATEGY:
                CLOSE_NAS_OWNER_AT_CUTOFF_STRATEGY,
        }
        for strategy in NAS_OWNER_LIFETIME_STRATEGIES:
            source = v29_stream(strategy)
            lines = source.splitlines()
            cutoff = v29_nas_owner_lifetime_cutoff_terminal(strategy)
            release = v29_nas_owner_lifetime_continuity_release(strategy)
            cutoff_index = lines.index(cutoff)
            release_index = lines.index(release)
            self.assertTrue(
                lines[cutoff_index + 1].startswith(
                    b"nas_auto_register phase=cutoff "
                )
            )
            self.assertTrue(
                lines[release_index - 1].startswith(
                    b"nas_auto_register_continuity phase=terminal "
                )
            )
            self.assertTrue(
                lines[release_index + 1].startswith(
                    b"nas_auto_register_readiness phase=slot "
                )
            )

            def assert_owner_closed(damaged: bytes) -> None:
                with self.assertRaises(ReduceError) as raised:
                    reduced_v29(damaged, strategy)
                self.assertIn(
                    raised.exception.code,
                    {
                        ErrorCode.NAS_OWNER_LIFETIME_SHAPE,
                        ErrorCode.NAS_OWNER_LIFETIME_ORDER,
                    },
                )
                self.assertNotIsInstance(
                    raised.exception, NasOwnerLifetimeError
                )

            cutoff_mutations = (
                cutoff.replace(b"cutoff_status=0", b"cutoff_status=1", 1),
                cutoff.replace(b"slot=7", b"slot=6", 1),
                cutoff.replace(
                    b"action_origin_age_ms=63000",
                    b"action_origin_age_ms=62999",
                    1,
                ),
                cutoff.replace(b"action_deadline_ms=100", b"action_deadline_ms=101", 1),
                cutoff.replace(b"deadline_met=1", b"deadline_met=0", 1),
                cutoff.replace(b"entry_wds_drains=1", b"entry_wds_drains=0", 1),
                cutoff.replace(
                    strategy.encode(), other_strategy[strategy].encode(), 1
                ),
                cutoff.replace(
                    b"owner_closed_at_cutoff="
                    + str(
                        NAS_OWNER_LIFETIME_STRATEGIES[strategy][
                            "owner_closed_at_cutoff"
                        ]
                    ).encode(),
                    b"owner_closed_at_cutoff="
                    + str(
                        1
                        - NAS_OWNER_LIFETIME_STRATEGIES[strategy][
                            "owner_closed_at_cutoff"
                        ]
                    ).encode(),
                    1,
                ),
            )
            release_mutations = (
                release.replace(
                    b"owner_lifetime_status=0",
                    b"owner_lifetime_status=1",
                    1,
                ),
                release.replace(
                    strategy.encode(), other_strategy[strategy].encode(), 1
                ),
                release.replace(
                    b"owner_released_after_continuity="
                    + str(
                        NAS_OWNER_LIFETIME_STRATEGIES[strategy][
                            "owner_released_after_continuity"
                        ]
                    ).encode(),
                    b"owner_released_after_continuity="
                    + str(
                        1
                        - NAS_OWNER_LIFETIME_STRATEGIES[strategy][
                            "owner_released_after_continuity"
                        ]
                    ).encode(),
                    1,
                ),
                release.replace(b"total_close_calls=1", b"total_close_calls=0", 1),
            )
            for record, mutations in (
                (cutoff, cutoff_mutations),
                (release, release_mutations),
            ):
                for index, mutation in enumerate(mutations):
                    with self.subTest(
                        strategy=strategy, record=record[:30], mutation=index
                    ):
                        self.assertNotEqual(mutation, record)
                        assert_owner_closed(
                            source.replace(record, mutation, 1)
                        )
                for label, damaged in (
                    ("missing", source.replace(record + b"\n", b"", 1)),
                    (
                        "duplicate",
                        source.replace(
                            record + b"\n", (record + b"\n") * 2, 1
                        ),
                    ),
                    (
                        "extra",
                        source.replace(
                            record + b"\n",
                            record + b"\nprivate raw=secret\n",
                            1,
                        ),
                    ),
                ):
                    with self.subTest(
                        strategy=strategy, record=record[:30], mutation=label
                    ):
                        assert_owner_closed(damaged)

    def test_v29_syshealth_child_interleaves_across_release_and_readiness(self) -> None:
        for strategy in NAS_OWNER_LIFETIME_STRATEGIES:
            source = v29_stream(strategy)
            release = v29_nas_owner_lifetime_continuity_release(strategy)
            readiness = [
                line
                for line in source.splitlines()
                if line.startswith(b"nas_auto_register_readiness phase=slot ")
            ]
            terminal = next(
                line
                for line in source.splitlines()
                if line.startswith(
                    b"nas_auto_register_readiness phase=terminal "
                )
            )
            interleaved = v29_relocate_syshealth_child_records(
                source,
                (
                    (
                        release,
                        (
                            V29_SYSHEALTH_PUBLISHED,
                            V29_SYSHEALTH_REPLY_FAILED,
                        ),
                    ),
                    (readiness[0], (V29_SYSHEALTH_ACKNOWLEDGED_1,)),
                    (readiness[1], (V29_SYSHEALTH_ACKNOWLEDGED_2,)),
                    (terminal, (V29_SYSHEALTH_DONE_2,)),
                ),
            )
            self.assertEqual(reduced_v29(interleaved, strategy), reduced_v29(source, strategy))

            acknowledgements = tuple(
                (
                    f"syshealth message=0x{handled:04x} request_bytes=7 "
                    "result=acknowledged node=9 port=61 "
                    f"handled={handled}"
                ).encode("ascii")
                for handled in range(1, 9)
            )
            handled_eight = v29_relocate_syshealth_child_records(
                source,
                (
                    (
                        release,
                        (
                            V29_SYSHEALTH_PUBLISHED,
                            *acknowledgements,
                            b"syshealth result=done handled=8 idle=0",
                        ),
                    ),
                ),
            )
            self.assertEqual(
                reduced_v29(handled_eight, strategy), reduced_v29(source, strategy)
            )
            with self.assertRaises(ReduceError) as raised:
                reduced_v29(
                    handled_eight.replace(
                        b"syshealth result=done handled=8 idle=0",
                        b"syshealth result=done handled=8 idle=1",
                        1,
                    ),
                    strategy,
                )
            self.assertEqual(
                raised.exception.code, ErrorCode.NAS_OWNER_LIFETIME_ORDER
            )

            # The child may win the first scheduling race and print setup
            # before the parent prints the successful fork result.
            child_first = source.replace(
                V29_SYSHEALTH_LAUNCHED
                + b"\n"
                + V29_SYSHEALTH_PUBLISHED
                + b"\n",
                V29_SYSHEALTH_PUBLISHED
                + b"\n"
                + V29_SYSHEALTH_LAUNCHED
                + b"\n",
                1,
            )
            self.assertEqual(reduced_v29(child_first, strategy), reduced_v29(source, strategy))

            for result, boundary, slot in (
                ("target-disconnected", "slot-start", 3),
                ("non-target", "slot-post-subslots", 2),
            ):
                with self.subTest(strategy=strategy, result=result):
                    closed = v29_stream(
                        strategy, result=result, boundary=boundary, slot=slot
                    )
                    release = v29_nas_owner_lifetime_continuity_release(
                        strategy
                    )
                    late = v29_relocate_syshealth_child_records(
                        closed,
                        (
                            (
                                release,
                                (
                                    V29_SYSHEALTH_PUBLISHED,
                                    *(V29_SYSHEALTH_REPLY_FAILED,) * 12,
                                    V29_SYSHEALTH_ACKNOWLEDGED_1,
                                    V29_SYSHEALTH_DONE_0.replace(
                                        b"handled=0", b"handled=1", 1
                                    ),
                                ),
                            ),
                        ),
                    )
                    self.assertEqual(
                        reduced_v29(late, strategy),
                        reduced_v29(closed, strategy),
                    )

            receive_failed = v29_cellular_fixed_stream(
                strategy,
                result="target-disconnected",
                boundary="slot-start",
                slot=3,
            )
            release = v29_nas_owner_lifetime_continuity_release(strategy)
            receive_failed = v29_relocate_syshealth_child_records(
                receive_failed,
                (
                    (
                        release,
                        (
                            V29_SYSHEALTH_PUBLISHED,
                            V29_SYSHEALTH_ACKNOWLEDGED_1,
                            V29_SYSHEALTH_ACKNOWLEDGED_2,
                            V29_SYSHEALTH_RECEIVE_FAILED_2,
                        ),
                    ),
                ),
                existing=(
                    V29_SYSHEALTH_PUBLISHED,
                    V29_SYSHEALTH_RECEIVE_FAILED_0,
                ),
            )
            receive_error = self.assert_v29_error(
                receive_failed, strategy, ErrorCode.CELLULAR_DONE_INVALID
            )
            self.assertIsInstance(receive_error, V19ProjectionError)
            for mutation in (
                V29_SYSHEALTH_RECEIVE_FAILED_2.replace(
                    b"handled=2", b"handled=1", 1
                ),
                V29_SYSHEALTH_RECEIVE_FAILED_2.replace(
                    b"handled=2", b"handled=8", 1
                ),
                V29_SYSHEALTH_RECEIVE_FAILED_2.replace(
                    b"errno=5", b"errno=0", 1
                ),
                V29_SYSHEALTH_RECEIVE_FAILED_2.replace(
                    b"errno=5", b"errno=4096", 1
                ),
            ):
                with self.subTest(
                    strategy=strategy, receive_failure=mutation
                ):
                    error = self.assert_v29_error(
                        receive_failed.replace(
                            V29_SYSHEALTH_RECEIVE_FAILED_2, mutation, 1
                        ),
                        strategy,
                        ErrorCode.NAS_OWNER_LIFETIME_ORDER,
                    )
                    self.assertNotIsInstance(error, V19ProjectionError)

            for setup_failure in (
                b"syshealth result=socket-failed errno=5",
                b"syshealth result=getname-failed errno=5",
                b"syshealth result=publish-failed errno=5",
            ):
                fixed = v29_cellular_fixed_stream(
                    strategy,
                    result="target-disconnected",
                    boundary="slot-start",
                    slot=3,
                )
                release = v29_nas_owner_lifetime_continuity_release(strategy)
                late_failure = v29_relocate_syshealth_child_records(
                    fixed,
                    ((release, (setup_failure,)),),
                    existing=(
                        V29_SYSHEALTH_PUBLISHED,
                        V29_SYSHEALTH_RECEIVE_FAILED_0,
                    ),
                )
                error = self.assert_v29_error(
                    late_failure, strategy, ErrorCode.CELLULAR_DONE_INVALID
                )
                self.assertIsInstance(error, V19ProjectionError)
                self.assertNotIn("errno", error.detail)
                for malformed_errno in (b"errno=0", b"errno=4096"):
                    with self.subTest(
                        strategy=strategy,
                        setup_failure=setup_failure,
                        malformed_errno=malformed_errno,
                    ):
                        malformed = late_failure.replace(
                            b"errno=5", malformed_errno, 1
                        )
                        error = self.assert_v29_error(
                            malformed,
                            strategy,
                            ErrorCode.NAS_OWNER_LIFETIME_ORDER,
                        )
                        self.assertNotIsInstance(
                            error, NasOwnerLifetimeError
                        )

    def test_v29_syshealth_fsm_domains_sequence_reap_and_parent_start(self) -> None:
        strategy = RETAIN_NAS_OWNER_THROUGH_CONTINUITY_STRATEGY
        source = v29_stream(strategy)
        release = v29_nas_owner_lifetime_continuity_release(strategy)
        readiness0 = next(
            line
            for line in source.splitlines()
            if line.startswith(
                b"nas_auto_register_readiness phase=slot "
                b"strategy=reserve-nas-tail-24 slot=0 "
            )
        )
        complex_source = v29_relocate_syshealth_child_records(
            source,
            (
                (
                    release,
                    (
                        V29_SYSHEALTH_PUBLISHED,
                        V29_SYSHEALTH_REPLY_FAILED,
                        V29_SYSHEALTH_ACKNOWLEDGED_1,
                        V29_SYSHEALTH_ACKNOWLEDGED_2,
                        V29_SYSHEALTH_DONE_2,
                    ),
                ),
            ),
        )
        self.assertEqual(reduced_v29(complex_source, strategy), reduced_v29(source, strategy))

        def assert_owner_order(damaged: bytes) -> None:
            error = self.assert_v29_error(
                damaged, strategy, ErrorCode.NAS_OWNER_LIFETIME_ORDER
            )
            self.assertNotIsInstance(error, NasOwnerLifetimeError)

        for launched in (
            b"syshealth result=launched pid=0",
            b"syshealth result=launched pid=1",
            b"syshealth result=launched pid=01",
            b"syshealth result=launched pid=2147483648",
        ):
            with self.subTest(launched=launched):
                assert_owner_order(source.replace(V29_SYSHEALTH_LAUNCHED, launched, 1))
        assert_owner_order(
            source.replace(V29_SYSHEALTH_LAUNCHED + b"\n", b"", 1)
        )
        assert_owner_order(
            source.replace(
                V29_SYSHEALTH_LAUNCHED + b"\n",
                (V29_SYSHEALTH_LAUNCHED + b"\n") * 2,
                1,
            )
        )
        self.assertEqual(
            reduced_v29(
                source.replace(
                    V29_SYSHEALTH_LAUNCHED,
                    b"syshealth result=launched pid=2147483647",
                    1,
                ),
                strategy,
            ),
            reduced_v29(source, strategy),
        )

        mutations = (
            V29_SYSHEALTH_PUBLISHED.replace(b"node=7", b"node=4294967296", 1),
            V29_SYSHEALTH_PUBLISHED.replace(b"port=60", b"port=060", 1),
            V29_SYSHEALTH_REPLY_FAILED.replace(b"request_bytes=7", b"request_bytes=6", 1),
            V29_SYSHEALTH_REPLY_FAILED.replace(b"request_bytes=7", b"request_bytes=257", 1),
            V29_SYSHEALTH_REPLY_FAILED.replace(b"0x0021", b"0x00AF", 1),
            V29_SYSHEALTH_REPLY_FAILED.replace(b"errno=5", b"errno=0", 1),
            V29_SYSHEALTH_REPLY_FAILED.replace(b"errno=5", b"errno=4096", 1),
            V29_SYSHEALTH_ACKNOWLEDGED_1.replace(b"handled=1", b"handled=2", 1),
            V29_SYSHEALTH_ACKNOWLEDGED_2.replace(b"handled=2", b"handled=1", 1),
            V29_SYSHEALTH_ACKNOWLEDGED_2.replace(b"port=62", b"port=4294967296", 1),
            V29_SYSHEALTH_DONE_2.replace(b"handled=2", b"handled=1", 1),
            V29_SYSHEALTH_DONE_2.replace(b"idle=1", b"idle=4", 1),
        )
        originals = (
            V29_SYSHEALTH_PUBLISHED,
            V29_SYSHEALTH_PUBLISHED,
            V29_SYSHEALTH_REPLY_FAILED,
            V29_SYSHEALTH_REPLY_FAILED,
            V29_SYSHEALTH_REPLY_FAILED,
            V29_SYSHEALTH_REPLY_FAILED,
            V29_SYSHEALTH_REPLY_FAILED,
            V29_SYSHEALTH_ACKNOWLEDGED_1,
            V29_SYSHEALTH_ACKNOWLEDGED_2,
            V29_SYSHEALTH_ACKNOWLEDGED_2,
            V29_SYSHEALTH_DONE_2,
            V29_SYSHEALTH_DONE_2,
        )
        for original, mutation in zip(originals, mutations):
            with self.subTest(syshealth_mutation=mutation):
                self.assertNotEqual(original, mutation)
                assert_owner_order(
                    complex_source.replace(original, mutation, 1)
                )

        assert_owner_order(
            complex_source.replace(
                V29_SYSHEALTH_ACKNOWLEDGED_1
                + b"\n"
                + V29_SYSHEALTH_ACKNOWLEDGED_2,
                V29_SYSHEALTH_ACKNOWLEDGED_2
                + b"\n"
                + V29_SYSHEALTH_ACKNOWLEDGED_1,
                1,
            )
        )
        assert_owner_order(
            complex_source.replace(
                V29_SYSHEALTH_PUBLISHED + b"\n",
                (V29_SYSHEALTH_PUBLISHED + b"\n") * 2,
                1,
            )
        )
        assert_owner_order(
            complex_source.replace(
                V29_SYSHEALTH_DONE_2 + b"\n",
                (V29_SYSHEALTH_DONE_2 + b"\n") * 2,
                1,
            )
        )
        for extra in (b"private raw=secret", b""):
            assert_owner_order(
                source.replace(
                    release + b"\n",
                    release + b"\n" + extra + b"\n",
                    1,
                )
            )
        assert_owner_order(
            b"\n".join(source.splitlines()[: source.splitlines().index(release) + 1])
            + b"\n"
        )

        # Once stop/reap has emitted the optional marker, even an otherwise
        # valid child setup record is too late and cannot break marker->qmi.
        fixed = v29_cellular_fixed_stream(
            strategy,
            result="target-disconnected",
            boundary="slot-start",
            slot=3,
        )
        fixed = fixed.replace(V29_SYSHEALTH_PUBLISHED + b"\n", b"", 1).replace(
            V29_SYSHEALTH_RECEIVE_FAILED_0 + b"\n", b"", 1
        )
        fixed_error = self.assert_v29_error(
            fixed, strategy, ErrorCode.CELLULAR_DONE_INVALID
        )
        self.assertIsInstance(fixed_error, V19ProjectionError)
        marker = next(
            line
            for line in fixed.splitlines()
            if line.startswith(V29_CELLULAR_DONE_INVALID_MARKER_PREFIX)
        )
        assert_owner_order(
            fixed.replace(
                marker + b"\n",
                marker + b"\n" + V29_SYSHEALTH_PUBLISHED + b"\n",
                1,
            )
        )

        qmi = next(
            line
            for line in source.splitlines()
            if line.startswith(b"qmi_cellular_done ")
        )
        direct_syshealth_failure = source.replace(
            V29_SYSHEALTH_DONE_0,
            V29_SYSHEALTH_RECEIVE_FAILED_0,
            1,
        ).replace(
            qmi, qmi.replace(b"syshealth=0", b"syshealth=1", 1), 1
        )
        assert_owner_order(direct_syshealth_failure)
        assert_owner_order(
            source.replace(V29_SYSHEALTH_DONE_0 + b"\n", b"", 1)
        )

        # Fork failure is the mutually exclusive parent-start alternative;
        # it has no child, stop, or marker and closes code-only at qmi.
        fork_failed = source.replace(
            V29_SYSHEALTH_LAUNCHED
            + b"\n"
            + V29_SYSHEALTH_PUBLISHED
            + b"\n",
            b"syshealth result=fork-failed errno=5\n",
            1,
        ).replace(V29_SYSHEALTH_DONE_0 + b"\n", b"", 1).replace(
            b"syshealth=0", b"syshealth=1", 1
        )
        assert_owner_order(fork_failed)
        cutoff_invalid_row = next(
            row
            for row in v29_owner_invalid_rows(strategy)
            if row[:3]
            == (
                "cutoff-action",
                "internal-contract",
                "owner-action",
            )
        )
        fork_owner_invalid = v29_invalid_stream(
            strategy, cutoff_invalid_row
        ).replace(
            V29_SYSHEALTH_LAUNCHED
            + b"\n"
            + V29_SYSHEALTH_PUBLISHED
            + b"\n",
            b"syshealth result=fork-failed errno=5\n",
            1,
        ).replace(V29_SYSHEALTH_DONE_0 + b"\n", b"", 1)
        assert_owner_order(fork_owner_invalid)
        fork_continuity_invalid = (
            v29_continuity_invalid_release_success_stream(strategy).replace(
                V29_SYSHEALTH_LAUNCHED
                + b"\n"
                + V29_SYSHEALTH_PUBLISHED
                + b"\n",
                b"syshealth result=fork-failed errno=5\n",
                1,
            )
            .replace(V29_SYSHEALTH_DONE_0 + b"\n", b"", 1)
            .replace(b"syshealth=0", b"syshealth=1", 1)
        )
        self.assertEqual(
            [
                line
                for line in fork_continuity_invalid.splitlines()
                if line.startswith(b"syshealth ")
            ],
            [b"syshealth result=fork-failed errno=5"],
        )
        self.assertIn(b" syshealth=1 ", fork_continuity_invalid)
        continuity_error = self.assert_v29_error(
            fork_continuity_invalid,
            strategy,
            ErrorCode.NAS_AUTO_REGISTER_CONTINUITY_INVALID,
        )
        self.assertIsInstance(continuity_error, V19ProjectionError)
        self.assertIn(
            "result=infrastructure-invalid", continuity_error.detail
        )
        for malformed in (
            b"syshealth result=fork-failed errno=0",
            b"syshealth result=fork-failed errno=4096",
        ):
            assert_owner_order(
                fork_failed.replace(
                    b"syshealth result=fork-failed errno=5", malformed, 1
                )
            )

        # The first parent readiness record remains mandatory even when a
        # valid child record is present after release.
        child_delayed = source.replace(
            release + b"\n",
            release + b"\n" + V29_SYSHEALTH_REPLY_FAILED + b"\n",
            1,
        )
        self.assertEqual(
            reduced_v29(child_delayed, strategy), reduced_v29(source, strategy)
        )
        assert_owner_order(
            child_delayed.replace(readiness0 + b"\n", b"", 1)
        )

    def test_v29_owner_invalid_rows_reject_mutation_and_wrong_arm(self) -> None:
        other_strategy = {
            CLOSE_NAS_OWNER_AT_CUTOFF_STRATEGY:
                RETAIN_NAS_OWNER_THROUGH_CONTINUITY_STRATEGY,
            RETAIN_NAS_OWNER_THROUGH_CONTINUITY_STRATEGY:
                CLOSE_NAS_OWNER_AT_CUTOFF_STRATEGY,
        }
        for strategy in NAS_OWNER_LIFETIME_STRATEGIES:
            for row in v29_owner_invalid_rows(strategy):
                boundary, reason, failed_check, _status, progress = row
                source = v29_invalid_stream(strategy, row)
                invalid = v29_nas_owner_lifetime_invalid(strategy, *row)
                replacements = (
                    (b"slot=7" if boundary == "cutoff-action" else b"slot=-1", b"slot=6"),
                    (f"reason={reason}".encode(), b"reason=raw-secret"),
                    (f"failed_check={failed_check}".encode(), b"failed_check=raw-secret"),
                    (b"owner_lifetime_status=1" if row[3] == 1 else b"owner_lifetime_status=2", b"owner_lifetime_status=3"),
                    (b"nas_requests_sent=5", b"nas_requests_sent=6"),
                    (b"nas_responses=5", b"nas_responses=4"),
                    (b"nas_transactions_reserved=25", b"nas_transactions_reserved=24"),
                    (b"nas_slots_completed=7", b"nas_slots_completed=6"),
                    (b"nas_drain_checkpoints=15", b"nas_drain_checkpoints=14"),
                    (b"nas_next_transaction=31", b"nas_next_transaction=30"),
                    (b"ims_wds_next_transaction=8", b"ims_wds_next_transaction=7"),
                    (b"imsa_next_transaction=3", b"imsa_next_transaction=2"),
                    (b"action_origin_age_ms=63000", b"action_origin_age_ms=62999"),
                    (b"action_deadline_ms=100", b"action_deadline_ms=101"),
                    (
                        f"total_close_calls={progress[5]}".encode(),
                        f"total_close_calls={1 - progress[5]}".encode(),
                    ),
                )
                for old, new in replacements:
                    with self.subTest(
                        strategy=strategy,
                        boundary=boundary,
                        reason=reason,
                        failed_check=failed_check,
                        mutation=(old, new),
                    ):
                        damaged_line = invalid.replace(old, new, 1)
                        self.assertNotEqual(damaged_line, invalid)
                        error = self.assert_v29_error(
                            source.replace(invalid, damaged_line, 1),
                            strategy,
                            ErrorCode.NAS_OWNER_LIFETIME_ORDER
                            if old.startswith(b"total_close_calls=")
                            else ErrorCode.NAS_OWNER_LIFETIME_SHAPE,
                        )
                        self.assertNotIsInstance(error, NasOwnerLifetimeError)
                progress_names = (
                    "deadline_met",
                    "entry_wds_drains",
                    "owner_closed_at_cutoff",
                    "owner_retained_at_cutoff",
                    "owner_released_after_continuity",
                    "total_close_calls",
                )
                source_rows = set(v29_owner_invalid_rows(strategy))
                for progress_index, field_name in enumerate(progress_names):
                    alternate = list(progress)
                    alternate[progress_index] = 1 - alternate[progress_index]
                    alternate_row = (
                        boundary,
                        reason,
                        failed_check,
                        row[3],
                        tuple(alternate),
                    )
                    if alternate_row in source_rows:
                        continue
                    old = f"{field_name}={progress[progress_index]}".encode()
                    new = f"{field_name}={alternate[progress_index]}".encode()
                    with self.subTest(
                        strategy=strategy,
                        boundary=boundary,
                        reason=reason,
                        failed_check=failed_check,
                        progress_field=field_name,
                    ):
                        damaged_line = invalid.replace(old, new, 1)
                        error = self.assert_v29_error(
                            source.replace(invalid, damaged_line, 1),
                            strategy,
                            ErrorCode.NAS_OWNER_LIFETIME_ORDER,
                        )
                        self.assertNotIsInstance(error, NasOwnerLifetimeError)
                known_reason = (
                    "clock-invalid"
                    if reason != "clock-invalid"
                    else "internal-contract"
                )
                known_check = (
                    "action-origin"
                    if failed_check != "action-origin"
                    else "terminal-progress"
                )
                for old, new in (
                    (
                        f"reason={reason}".encode(),
                        f"reason={known_reason}".encode(),
                    ),
                    (
                        f"failed_check={failed_check}".encode(),
                        f"failed_check={known_check}".encode(),
                    ),
                ):
                    with self.subTest(
                        strategy=strategy, row=row, closed_relation=(old, new)
                    ):
                        error = self.assert_v29_error(
                            source.replace(
                                invalid, invalid.replace(old, new, 1), 1
                            ),
                            strategy,
                            ErrorCode.NAS_OWNER_LIFETIME_ORDER,
                        )
                        self.assertNotIsInstance(error, NasOwnerLifetimeError)
                with self.subTest(strategy=strategy, row=row, mutation="wrong-arm"):
                    error = self.assert_v29_error(
                        source,
                        other_strategy[strategy],
                        ErrorCode.NAS_OWNER_LIFETIME_ORDER,
                    )
                    self.assertNotIsInstance(error, NasOwnerLifetimeError)

    def test_v29_owner_invalid_wds_predecessor_and_full_chain_are_closed(self) -> None:
        rows = (
            next(
                row
                for row in v29_owner_invalid_rows(
                    CLOSE_NAS_OWNER_AT_CUTOFF_STRATEGY
                )
                if row[2] == "entry-wds-drain"
            ),
            next(
                row
                for row in v29_owner_invalid_rows(
                    RETAIN_NAS_OWNER_THROUGH_CONTINUITY_STRATEGY
                )
                if row[2] == "entry-wds-continuity"
            ),
            next(
                row
                for row in v29_owner_invalid_rows(
                    RETAIN_NAS_OWNER_THROUGH_CONTINUITY_STRATEGY
                )
                if row[:3]
                == (
                    "continuity-release",
                    "owner-close-failed",
                    "continuity-release",
                )
            ),
        )
        for strategy, row in (
            (CLOSE_NAS_OWNER_AT_CUTOFF_STRATEGY, rows[0]),
            (RETAIN_NAS_OWNER_THROUGH_CONTINUITY_STRATEGY, rows[1]),
            (RETAIN_NAS_OWNER_THROUGH_CONTINUITY_STRATEGY, rows[2]),
        ):
            release = row[0] == "continuity-release"
            source = v29_invalid_stream(
                strategy,
                row,
                result="infrastructure-invalid" if release else "survived",
                result_boundary="final-entry" if release else "final-cutoff",
                result_slot=0 if release else 16,
                first_tick=3,
            )
            self.assert_v29_owner_invalid(source, strategy, *row[:3])
            invalid = v29_nas_owner_lifetime_invalid(strategy, *row)
            lines = source.splitlines()
            start = lines.index(invalid)
            chain = lines[start:]
            if release:
                chain.insert(start - start, lines[start - 1])
            elif row[2].startswith("entry-wds-"):
                wds = lines[start - 1]
                self.assertTrue(
                    wds.startswith(
                        b"ims_wds result=connection-continuity-invalid "
                        b"phase=nas-owner-lifetime attempt=7 "
                        b"boundary=cutoff-action "
                    )
                )
                chain.insert(0, wds)

            def assert_closed(damaged: bytes) -> None:
                with self.assertRaises(ReduceError) as raised:
                    reduced_v29(damaged, strategy)
                self.assertNotIsInstance(
                    raised.exception, NasOwnerLifetimeError
                )

            for index, record in enumerate(chain):
                with self.subTest(strategy=strategy, row=row, missing=index):
                    assert_closed(source.replace(record + b"\n", b"", 1))
            for index, record in enumerate(chain[:-1]):
                for label, extra in (
                    ("unknown", b"private raw=secret"),
                    ("blank", b""),
                    ("duplicate", record),
                ):
                    with self.subTest(
                        strategy=strategy, row=row, gap=index, mutation=label
                    ):
                        assert_closed(
                            source.replace(
                                record + b"\n",
                                record + b"\n" + extra + b"\n",
                                1,
                            )
                        )
            for index, (left, right) in enumerate(zip(chain, chain[1:])):
                if left.startswith(b"syshealth ") or right.startswith(
                    b"syshealth "
                ):
                    # The validated child record can cross adjacent parent
                    # records because it shares stdout without a write barrier.
                    continue
                with self.subTest(
                    strategy=strategy, row=row, reorder=index
                ):
                    assert_closed(
                        source.replace(
                            left + b"\n" + right + b"\n",
                            right + b"\n" + left + b"\n",
                            1,
                        )
                    )

            if row[2].startswith("entry-wds-"):
                wds = lines[start - 1]
                for damaged_wds in (
                    wds.replace(b"attempt=7", b"attempt=6", 1),
                    wds.replace(
                        b"phase=nas-owner-lifetime",
                        b"phase=nas-auto-register-liveness",
                        1,
                    ),
                ):
                    with self.subTest(
                        strategy=strategy, row=row, wds=damaged_wds
                    ):
                        assert_closed(source.replace(wds, damaged_wds, 1))

    def test_v29_continuity_invalid_release_precedence_is_exact(self) -> None:
        for strategy in NAS_OWNER_LIFETIME_STRATEGIES:
            source = v29_continuity_invalid_release_success_stream(strategy)
            error = self.assert_v29_error(
                source,
                strategy,
                ErrorCode.NAS_AUTO_REGISTER_CONTINUITY_INVALID,
            )
            self.assertIsInstance(error, V19ProjectionError)
            self.assertIn("result=infrastructure-invalid", error.detail)
            release = v29_nas_owner_lifetime_continuity_release(strategy)
            continuity = next(
                line
                for line in source.splitlines()
                if line.startswith(
                    b"nas_auto_register_continuity phase=invalid "
                )
            )
            self.assertIn(continuity + b"\n" + release + b"\n", source)
            for inserted in (
                V26_INVALID_VOICE_DIAL_GATE,
                b"voice_dial_gate prerequisites_ok=1",
                b"private raw=secret",
                b"",
            ):
                with self.subTest(strategy=strategy, inserted=inserted):
                    self.assert_v29_error(
                        source.replace(
                            continuity + b"\n",
                            continuity + b"\n" + inserted + b"\n",
                            1,
                        ),
                        strategy,
                        ErrorCode.NAS_OWNER_LIFETIME_ORDER,
                    )

        strategy = RETAIN_NAS_OWNER_THROUGH_CONTINUITY_STRATEGY
        row = next(
            row
            for row in v29_owner_invalid_rows(strategy)
            if row[:3]
            == (
                "continuity-release",
                "owner-close-failed",
                "continuity-release",
            )
        )
        failed = v29_invalid_stream(
            strategy,
            row,
            result="infrastructure-invalid",
            result_boundary="final-entry",
            result_slot=0,
        )
        self.assert_v29_owner_invalid(failed, strategy, *row[:3])
        lines = failed.splitlines()
        self.assertEqual(lines.count(V27_SUCCESS_VOICE_DIAL_GATE), 1)
        continuity_index = next(
            index
            for index, line in enumerate(lines)
            if line.startswith(b"nas_auto_register_continuity phase=invalid ")
        )
        self.assertEqual(
            lines[continuity_index + 1],
            v29_nas_owner_lifetime_invalid(strategy, *row),
        )
        self.assertFalse(
            any(
                line.startswith(b"nas_owner_lifetime phase=continuity-release ")
                for line in lines
            )
        )
        for label, damaged in (
            (
                "missing-prior-gate",
                failed.replace(
                    V27_SUCCESS_VOICE_DIAL_GATE + b"\n", b"", 1
                ),
            ),
            (
                "wrong-prior-gate",
                failed.replace(
                    V27_SUCCESS_VOICE_DIAL_GATE,
                    b"voice_dial_gate prerequisites_ok=1",
                    1,
                ),
            ),
            (
                "duplicate-prior-gate",
                failed.replace(
                    V27_SUCCESS_VOICE_DIAL_GATE + b"\n",
                    (V27_SUCCESS_VOICE_DIAL_GATE + b"\n") * 2,
                    1,
                ),
            ),
        ):
            with self.subTest(precedence=label):
                error = self.assert_v29_error(
                    damaged,
                    strategy,
                    ErrorCode.NAS_AUTO_REGISTER_CONTINUITY_ORDER,
                )
                self.assertNotIsInstance(error, NasOwnerLifetimeError)

    def test_v29_owner_invalid_marker_done_join_rejects_old20_mismatch(self) -> None:
        selected = {
            CLOSE_NAS_OWNER_AT_CUTOFF_STRATEGY: next(
                row
                for row in v29_owner_invalid_rows(
                    CLOSE_NAS_OWNER_AT_CUTOFF_STRATEGY
                )
                if row[:3]
                == (
                    "cutoff-action",
                    "owner-close-failed",
                    "owner-action",
                )
            ),
            RETAIN_NAS_OWNER_THROUGH_CONTINUITY_STRATEGY: next(
                row
                for row in v29_owner_invalid_rows(
                    RETAIN_NAS_OWNER_THROUGH_CONTINUITY_STRATEGY
                )
                if row[:3]
                == (
                    "continuity-release",
                    "owner-close-failed",
                    "continuity-release",
                )
            ),
        }
        for strategy, row in selected.items():
            source = v29_invalid_stream(strategy, row)
            self.assert_v29_owner_invalid(source, strategy, *row[:3])
            marker = next(
                line
                for line in source.splitlines()
                if line.startswith(V29_CELLULAR_DONE_INVALID_MARKER_PREFIX)
            )
            qmi = next(
                line
                for line in source.splitlines()
                if line.startswith(b"qmi_cellular_done ")
            )
            status = row[3]
            mutations = (
                marker.replace(
                    f"nas_owner_lifetime_status={status} ".encode(),
                    b"",
                    1,
                ),
                marker.replace(
                    f"nas_owner_lifetime_status={status}".encode(),
                    b"nas_owner_lifetime_status=3",
                    1,
                ),
                marker.replace(
                    b"action_state=owner-release"
                    if row[0] == "continuity-release"
                    else b"action_state=owner-cutoff",
                    b"action_state=cutoff",
                    1,
                ),
                qmi.replace(
                    f"nas_owner_lifetime_status={status} ".encode(),
                    b"",
                    1,
                ),
                qmi.replace(
                    f"nas_owner_lifetime_status={status}".encode(),
                    b"nas_owner_lifetime_status=3",
                    1,
                ),
            )
            for index, mutation in enumerate(mutations):
                original = marker if mutation.startswith(
                    V29_CELLULAR_DONE_INVALID_MARKER_PREFIX
                ) else qmi
                with self.subTest(strategy=strategy, mutation=index):
                    self.assertNotEqual(mutation, original)
                    with self.assertRaises(ReduceError) as raised:
                        reduced_v29(source.replace(original, mutation, 1), strategy)
                    self.assertNotIsInstance(
                        raised.exception, NasOwnerLifetimeError
                    )
                    self.assertIn(
                        raised.exception.code,
                        {
                            ErrorCode.NAS_AUTO_REGISTER_SHAPE,
                            ErrorCode.NAS_AUTO_REGISTER_ORDER,
                            ErrorCode.CELLULAR_DONE_SHAPE,
                            ErrorCode.NAS_OWNER_LIFETIME_ORDER,
                        },
                    )

    def test_v29_owner_invalid_precedes_late_syshealth_cofailure(self) -> None:
        selected = {
            CLOSE_NAS_OWNER_AT_CUTOFF_STRATEGY: next(
                row
                for row in v29_owner_invalid_rows(
                    CLOSE_NAS_OWNER_AT_CUTOFF_STRATEGY
                )
                if row[:3]
                == (
                    "cutoff-action",
                    "owner-close-failed",
                    "owner-action",
                )
            ),
            RETAIN_NAS_OWNER_THROUGH_CONTINUITY_STRATEGY: next(
                row
                for row in v29_owner_invalid_rows(
                    RETAIN_NAS_OWNER_THROUGH_CONTINUITY_STRATEGY
                )
                if row[:3]
                == (
                    "continuity-release",
                    "owner-close-failed",
                    "continuity-release",
                )
            ),
        }
        for strategy, row in selected.items():
            source = v29_invalid_stream(strategy, row)
            marker = next(
                line
                for line in source.splitlines()
                if line.startswith(V29_CELLULAR_DONE_INVALID_MARKER_PREFIX)
            )
            qmi = next(
                line
                for line in source.splitlines()
                if line.startswith(b"qmi_cellular_done ")
            )
            self.assertIn(b"cellular_fixed_failure=none", marker)
            variants = (
                source.replace(V29_SYSHEALTH_DONE_0 + b"\n", b"", 1).replace(
                    qmi, qmi.replace(b"syshealth=0", b"syshealth=1", 1), 1
                ),
                source.replace(
                    V29_SYSHEALTH_PUBLISHED + b"\n", b"", 1
                ).replace(
                    V29_SYSHEALTH_DONE_0 + b"\n",
                    b"syshealth result=socket-failed errno=5\n",
                    1,
                ).replace(
                    qmi, qmi.replace(b"syshealth=0", b"syshealth=1", 1), 1
                ),
                source.replace(
                    V29_SYSHEALTH_DONE_0,
                    V29_SYSHEALTH_RECEIVE_FAILED_0,
                    1,
                ).replace(
                    qmi, qmi.replace(b"syshealth=0", b"syshealth=1", 1), 1
                ),
            )
            for index, cofailure in enumerate(variants):
                with self.subTest(strategy=strategy, cofailure=index):
                    error = self.assert_v29_owner_invalid(
                        cofailure, strategy, *row[:3]
                    )
                    self.assertNotIn("syshealth", error.detail)
                    self.assertNotIn("errno", error.detail)

    def test_v29_old_failure_lanes_and_late_cellular_fixed_join(self) -> None:
        for strategy in NAS_OWNER_LIFETIME_STRATEGIES:
            for check in ("source-ready", "entry-wds-continuity"):
                source = v29_liveness_invalid_stream(strategy, check)
                error = self.assert_v29_error(
                    source, strategy, ErrorCode.IMS_LINK_LIVENESS_INVALID
                )
                self.assertIsInstance(error, V19ProjectionError)
                self.assertEqual(
                    tuple(
                        token.split("=", 1)[0]
                        for token in error.detail.split()
                    ),
                    IMS_LINK_LIVENESS_FIELD_NAMES,
                )
                marker = next(
                    line
                    for line in source.splitlines()
                    if line.startswith(V29_CELLULAR_DONE_INVALID_MARKER_PREFIX)
                )
                self.assertIn(b"nas_owner_lifetime_status=3", marker)
                self.assertNotIn(b"owner-release", marker)

            for result, boundary, slot in (
                ("survived", "final-cutoff", 16),
                ("target-disconnected", "slot-start", 3),
                ("non-target", "slot-post-subslots", 2),
            ):
                fixed = v29_cellular_fixed_stream(
                    strategy,
                    result=result,
                    boundary=boundary,
                    slot=slot,
                )
                fixed_error = self.assert_v29_error(
                    fixed, strategy, ErrorCode.CELLULAR_DONE_INVALID
                )
                self.assertIsInstance(fixed_error, V19ProjectionError)
                fields = dict(
                    token.split("=", 1)
                    for token in fixed_error.detail.split()
                )
                self.assertEqual(
                    tuple(fields), V29_CELLULAR_DONE_INVALID_FIELD_NAMES
                )
                self.assertEqual(fields["failed_gate"], "cellular-fixed")
                self.assertEqual(fields["action_state"], "owner-release")
                self.assertEqual(fields["continuity_result"], result)
                self.assertEqual(fields["nas_owner_lifetime_status"], "0")
                self.assertIn(V26_INVALID_BUFFERED_RESULT, fixed.splitlines())
                self.assertNotIn(
                    V27_SUCCESS_BUFFERED_RESULT, fixed.splitlines()
                )

    def test_v29_readiness_invalid_remains_downstream_after_exact_release(self) -> None:
        cases = (
            (
                0,
                dict(
                    slot=0,
                    boundary="registration-request",
                    reason="transport",
                    failed_check="request-send",
                    completed=0,
                    registration_requests=0,
                    voice_requests=0,
                    responses=0,
                    registration_ready=0,
                    voice_ready=0,
                    transaction=3,
                ),
            ),
            (
                1,
                dict(
                    slot=1,
                    boundary="voice-request",
                    reason="response-shape",
                    failed_check="request-response",
                    completed=1,
                    registration_requests=1,
                    voice_requests=1,
                    responses=1,
                    registration_ready=1,
                    voice_ready=0,
                    transaction=5,
                ),
            ),
        )
        for strategy in NAS_OWNER_LIFETIME_STRATEGIES:
            for completed_slots, fields in cases:
                with self.subTest(
                    strategy=strategy,
                    completed_slots=completed_slots,
                    failed_check=fields["failed_check"],
                ):
                    source = v29_readiness_invalid_stream(
                        strategy,
                        v19_readiness_invalid_marker(
                            RESERVE_NAS_TAIL_STRATEGY, **fields
                        ),
                        completed_slots=completed_slots,
                    )
                    release = v29_nas_owner_lifetime_continuity_release(
                        strategy
                    )
                    anchor = (
                        next(
                            line
                            for line in source.splitlines()
                            if line.startswith(
                                b"nas_auto_register_readiness phase=slot "
                            )
                        )
                        if completed_slots
                        else release
                    )
                    source = source.replace(
                        anchor + b"\n",
                        anchor
                        + b"\n"
                        + V29_SYSHEALTH_REPLY_FAILED
                        + b"\n",
                        1,
                    )
                    error = self.assert_v29_error(
                        source,
                        strategy,
                        ErrorCode.NAS_AUTO_REGISTER_READINESS_INVALID,
                    )
                    self.assertIsInstance(error, V19ProjectionError)
                    self.assertIn(
                        f"failed_check={fields['failed_check']}",
                        error.detail,
                    )
                    self.assertEqual(source.count(release + b"\n"), 1)

    def test_v29_cross_version_cli_and_structured_stderr(self) -> None:
        for strategy in NAS_OWNER_LIFETIME_STRATEGIES:
            self.assert_v29_error(
                v28_stream(RESERVE_LATE_IMS_RS_STRATEGY),
                strategy,
                ErrorCode.NAS_OWNER_LIFETIME_ORDER,
            )
            old_error = self.assert_v28_error(
                v29_stream(strategy),
                RESERVE_LATE_IMS_RS_STRATEGY,
                ErrorCode.NAS_OWNER_LIFETIME_ORDER,
            )
            self.assertNotIsInstance(old_error, NasOwnerLifetimeError)
            self.assertEqual(
                tuple(reduced_v29(v29_stream(strategy), strategy)),
                V29_OUTPUT_ORDER,
            )

        strategy = RETAIN_NAS_OWNER_THROUGH_CONTINUITY_STRATEGY
        row = next(
            row
            for row in v29_owner_invalid_rows(strategy)
            if row[:3]
            == (
                "continuity-release",
                "owner-close-failed",
                "continuity-release",
            )
        )
        with self.assertRaises(NasOwnerLifetimeError) as raised:
            reduced_v29(v29_invalid_stream(strategy, row), strategy)
        detail = raised.exception.detail.encode("ascii")
        self.assertEqual(
            detail,
            b"boundary=continuity-release reason=owner-close-failed "
            b"failed_check=continuity-release",
        )
        for private in (
            b"63000", b"100", b"requests", b"responses", b"fd",
            b"errno", b"close_calls", b"status=",
        ):
            self.assertNotIn(private, detail)

    def test_v30_contract_constants_marker_output_and_closed_sets(self) -> None:
        self.assertEqual(
            V30_EXPERIMENT,
            "ims-owner-quiet-pre-nas-reserve-tail-reserve-late-ims-rs-110s-"
            "close-nas-owner-at-cutoff-second-same-owner-ims-wds-start-"
            "quiet-final-read-only",
        )
        self.assertEqual(
            tuple(IMS_WDS_SECOND_START_STRATEGIES),
            (
                "reserve-second-same-owner-ims-wds-start",
                "send-second-same-owner-ims-wds-start-once",
            ),
        )
        self.assertEqual(
            IMS_WDS_SECOND_START_PROJECTION,
            "same-owner-tx8-reserve-vs-accepted-start-a0-plus46000-"
            "two-drains-no-raw-closed-v1",
        )
        self.assertEqual(len(V30_OUTPUT_ORDER), 132)
        self.assertEqual(len(set(V30_OUTPUT_ORDER)), 132)
        self.assertEqual(
            tuple(name for name in V30_OUTPUT_ORDER if name not in V30_IMS_WDS_SECOND_START_OUTPUT_FIELDS),
            V29_OUTPUT_ORDER,
        )
        insert = V30_OUTPUT_ORDER.index(
            "ims_wds_second_start_reserve_strategy"
        )
        self.assertEqual(
            V30_OUTPUT_ORDER[insert : insert + 9],
            V30_IMS_WDS_SECOND_START_OUTPUT_FIELDS,
        )
        self.assertEqual(
            V30_OUTPUT_ORDER[insert - 1],
            "nas_owner_lifetime_total_close_calls",
        )
        self.assertEqual(
            V30_OUTPUT_ORDER[insert + 9], "imsa_final_paired_strategy"
        )
        self.assertEqual(V30_CELLULAR_DONE_INVALID_FIELD_COUNT, 21)
        self.assertEqual(
            V30_CELLULAR_DONE_INVALID_FIELD_ORDER,
            "cellular-done-invalid-21-field-order-v5",
        )
        self.assertEqual(
            len(V30_CELLULAR_DONE_INVALID_FIELD_NAMES), 21
        )
        self.assertEqual(
            V30_CELLULAR_DONE_INVALID_MARKER_FAMILY,
            "nas-auto-register-cellular-done-invalid-v1",
        )
        self.assertEqual(
            V30_CELLULAR_DONE_INVALID_CARDINALITY,
            "exactly-one-on-projected-failure-otherwise-zero",
        )
        self.assertEqual(
            V30_CELLULAR_DONE_INVALID_PRE_WINDOW_ENTRY_BLOCKERS,
            V29_CELLULAR_DONE_INVALID_PRE_WINDOW_ENTRY_BLOCKERS,
        )
        self.assertIn(
            "ims-wds-second-start", V30_CELLULAR_DONE_INVALID_FAILED_GATES
        )
        owner_index = QMI_CELLULAR_DONE_V30_KEYS.index(
            "nas_owner_lifetime_status"
        )
        self.assertEqual(
            QMI_CELLULAR_DONE_V30_KEYS[owner_index : owner_index + 3],
            (
                "nas_owner_lifetime_status",
                "ims_wds_second_start_status",
                "nas_continuity_status",
            ),
        )
        self.assertEqual(
            IMS_WDS_SECOND_START_INVALID_DETAIL_FIELDS,
            ("boundary", "reason", "failed_check"),
        )
        self.assertIn(
            ErrorCode.IMS_WDS_SECOND_START_INVALID,
            PUBLIC_V30_STRUCTURED_ERROR_CODES,
        )
        self.assertIn(
            ErrorCode.IMS_WDS_SECOND_START_ORDER,
            PUBLIC_V30_CODE_ONLY_ERROR_CODES,
        )
        self.assertIn(
            ErrorCode.IMS_WDS_SECOND_START_SHAPE,
            PUBLIC_V30_CODE_ONLY_ERROR_CODES,
        )
        self.assertNotIn(
            ErrorCode.IMS_WDS_SECOND_START_INVALID,
            PUBLIC_V29_STRUCTURED_ERROR_CODES,
        )

    def test_v31_closed_order_table_all_sites_and_pairs(self) -> None:
        expected = (
            ("action-await", ("unexpected-parent-record",)),
            ("action-terminal", ("producer-state", "strategy-tuple")),
            (
                "action-invalid",
                ("producer-state", "row-tuple", "predecessor-relation"),
            ),
            (
                "wds-predecessor",
                (
                    "producer-state",
                    "continuity-relation",
                    "invalid-adjacency",
                ),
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
        self.assertEqual(
            V31_IMS_WDS_SECOND_START_ORDER_SUBORDINATE_ALLOWLIST,
            expected,
        )
        expected_pairs = {
            (checkpoint, subordinate)
            for checkpoint, subordinates in expected
            for subordinate in subordinates
        }
        self.assertEqual(len(expected), 8)
        self.assertEqual(len(expected_pairs), 20)
        self.assertEqual(
            V31_IMS_WDS_SECOND_START_ORDER_DETAIL_FIELDS,
            ("checkpoint", "subordinate_code"),
        )
        self.assertEqual(
            IMS_WDS_SECOND_START_ORDER_PROJECTION,
            "closed-checkpoint-subordinate-error-code-no-raw-v1",
        )
        self.assertEqual(V31_OUTPUT_ORDER, V30_OUTPUT_ORDER)
        self.assertEqual(len(V31_OUTPUT_ORDER), 132)
        self.assertIn(
            ErrorCode.IMS_WDS_SECOND_START_ORDER,
            PUBLIC_V30_CODE_ONLY_ERROR_CODES,
        )
        self.assertNotIn(
            ErrorCode.IMS_WDS_SECOND_START_ORDER,
            PUBLIC_V30_STRUCTURED_ERROR_CODES,
        )
        self.assertNotIn(
            ErrorCode.IMS_WDS_SECOND_START_ORDER,
            PUBLIC_V31_CODE_ONLY_ERROR_CODES,
        )
        self.assertIn(
            ErrorCode.IMS_WDS_SECOND_START_ORDER,
            PUBLIC_V31_STRUCTURED_ERROR_CODES,
        )

        reducer_text = REDUCER.read_text()
        anchor = (
            "v31-closed-ims-wds-second-start-order-checkpoint-projection"
        )
        self.assertEqual(
            reducer_text.count(f"@ref LLP 0157#{anchor}"), 1
        )
        heading = next(
            line
            for line in LLP_0157.read_text().splitlines()
            if line
            == "##### v31 closed IMS-WDS second-Start order checkpoint "
            "projection"
        )
        self.assertEqual(
            "-".join(heading.lstrip("#").strip().lower().split()),
            anchor.lower(),
        )
        tree = ast.parse(reducer_text)
        tagged_pairs: list[tuple[str, str]] = []
        for node in ast.walk(tree):
            if not (
                isinstance(node, ast.Raise)
                and isinstance(node.exc, ast.Call)
                and isinstance(node.exc.func, ast.Name)
                and node.exc.func.id
                == "_ims_wds_second_start_order_error"
            ):
                continue
            self.assertEqual(len(node.exc.args), 3)
            self.assertIsInstance(node.exc.args[0], ast.Name)
            self.assertIn(
                node.exc.args[0].id,
                {
                    "order_projection",
                    "ims_wds_second_start_order_projection",
                },
            )
            self.assertIsInstance(node.exc.args[1], ast.Constant)
            self.assertIsInstance(node.exc.args[2], ast.Constant)
            tagged_pairs.append(
                (node.exc.args[1].value, node.exc.args[2].value)
            )
        self.assertEqual(len(tagged_pairs), 20)
        self.assertEqual(set(tagged_pairs), expected_pairs)
        self.assertEqual(len(set(tagged_pairs)), len(tagged_pairs))
        self.assertNotIn(
            "raise ReduceError(ErrorCode.IMS_WDS_SECOND_START_ORDER)",
            reducer_text,
        )

        for checkpoint, subordinate in sorted(expected_pairs):
            with self.subTest(
                checkpoint=checkpoint, subordinate=subordinate
            ):
                error = ImsWdsSecondStartOrderError(
                    checkpoint, subordinate
                )
                self.assertEqual(
                    error.detail,
                    f"checkpoint={checkpoint} "
                    f"subordinate_code={subordinate}",
                )
                self.assertEqual(
                    error.code, ErrorCode.IMS_WDS_SECOND_START_ORDER
                )
                old = _ims_wds_second_start_order_error(
                    None, checkpoint, subordinate
                )
                self.assertIs(type(old), ReduceError)
                self.assertFalse(hasattr(old, "detail"))
                new = _ims_wds_second_start_order_error(
                    IMS_WDS_SECOND_START_ORDER_PROJECTION,
                    checkpoint,
                    subordinate,
                )
                self.assertIsInstance(new, ImsWdsSecondStartOrderError)
        with self.assertRaises(TypeError):
            ImsWdsSecondStartOrderError("action-await", "raw-value")
        with self.assertRaises(TypeError):
            ImsWdsSecondStartOrderError(
                "private-checkpoint", "unexpected-parent-record"
            )
        internal = _ims_wds_second_start_order_error(
            "wrong-projection",
            "action-await",
            "unexpected-parent-record",
        )
        self.assertEqual(internal.code, ErrorCode.INTERNAL)

    def test_v31_success_is_exact_v30_output_for_both_arms_and_outcomes(
        self,
    ) -> None:
        for strategy in IMS_WDS_SECOND_START_STRATEGIES:
            for result, boundary, slot in (
                ("survived", "final-cutoff", 16),
                ("target-disconnected", "slot-start", 3),
                ("non-target", "slot-post-subslots", 2),
            ):
                with self.subTest(strategy=strategy, result=result):
                    source = v30_stream(
                        strategy,
                        result=result,
                        boundary=boundary,
                        slot=slot,
                    )
                    self.assertEqual(
                        reduced_v31(source, strategy),
                        reduced_v30(source, strategy),
                    )

    def test_v31_all_order_sites_are_runtime_projected_and_v30_is_bare(
        self,
    ) -> None:
        import tools.rung17b.reduce_nclear_native_ims as reducer_module

        strategy = SEND_SECOND_SAME_OWNER_IMS_WDS_START_ONCE_STRATEGY
        reserve_strategy = RESERVE_SECOND_SAME_OWNER_IMS_WDS_START_STRATEGY
        source = v30_stream(strategy)
        terminal = v30_ims_wds_second_start_terminal(strategy)
        slot5 = next(
            line
            for line in source.splitlines()
            if line.startswith(b"nas_auto_register phase=slot ")
            and b" slot=5 " in line
        )
        invalid_row = next(
            row
            for row in v30_second_start_invalid_rows(strategy)
            if row[:3]
            == ("action-window", "start-rejected", "start-result")
        )
        invalid = v30_invalid_stream(strategy, invalid_row)
        invalid_record = v30_ims_wds_second_start_invalid(
            strategy, invalid_row
        )
        marker = v30_cellular_done_invalid_marker(1)
        invalid_qmi = next(
            line
            for line in invalid.splitlines()
            if line.startswith(b"qmi_cellular_done ")
        )
        invalid_call = next(
            line
            for line in invalid.splitlines()
            if line.startswith(b"qmi_call_done ")
        )
        predecessor_row = next(
            row
            for row in v30_second_start_invalid_rows(strategy)
            if row[:3]
            == (
                "action-entry",
                "wds-continuity-loss",
                "entry-wds-continuity",
            )
        )
        predecessor_stream = v30_invalid_stream(
            strategy, predecessor_row
        )
        predecessor = v30_ims_wds_second_start_wds_invalid(
            "action-entry", semantic=True
        )
        truncated_invalid = (
            b"\n".join(
                invalid.splitlines()[
                    : invalid.splitlines().index(invalid_record) + 1
                ]
            )
            + b"\n"
        )
        runtime_cases = (
            (
                "action-await",
                "unexpected-parent-record",
                source.replace(terminal + b"\n", b"", 1),
            ),
            (
                "action-terminal",
                "producer-state",
                source.replace(
                    slot5 + b"\n",
                    slot5 + b"\n" + terminal + b"\n",
                    1,
                ),
            ),
            (
                "action-terminal",
                "strategy-tuple",
                source.replace(
                    terminal,
                    terminal.replace(
                        strategy.encode("ascii"),
                        reserve_strategy.encode("ascii"),
                        1,
                    ),
                    1,
                ),
            ),
            (
                "action-invalid",
                "producer-state",
                source.replace(
                    slot5 + b"\n",
                    slot5 + b"\n" + invalid_record + b"\n",
                    1,
                ),
            ),
            (
                "action-invalid",
                "row-tuple",
                invalid.replace(
                    invalid_record,
                    invalid_record.replace(
                        b"requests_sent=1", b"requests_sent=0", 1
                    ),
                    1,
                ),
            ),
            (
                "action-invalid",
                "predecessor-relation",
                predecessor_stream.replace(predecessor + b"\n", b"", 1),
            ),
            (
                "wds-predecessor",
                "producer-state",
                source.replace(
                    slot5 + b"\n",
                    slot5 + b"\n" + predecessor + b"\n",
                    1,
                ),
            ),
            (
                "wds-predecessor",
                "continuity-relation",
                predecessor_stream.replace(
                    predecessor,
                    predecessor.replace(
                        b"status=disconnected", b"status=connected", 1
                    ),
                    1,
                ),
            ),
            (
                "wds-predecessor",
                "invalid-adjacency",
                predecessor_stream.replace(
                    predecessor + b"\n",
                    (predecessor + b"\n") * 2,
                    1,
                ),
            ),
            (
                "post-terminal-slot",
                "next-parent-record",
                source.replace(
                    terminal + b"\n", (terminal + b"\n") * 2, 1
                ),
            ),
            (
                "invalid-tail",
                "voice-gate",
                invalid.replace(
                    V26_INVALID_VOICE_DIAL_GATE,
                    b"voice_dial_gate prerequisites_ok=1",
                    1,
                ),
            ),
            (
                "invalid-tail",
                "marker-order",
                invalid.replace(marker + b"\n", b"", 1),
            ),
            (
                "invalid-tail",
                "buffered-result",
                invalid.replace(
                    V26_INVALID_BUFFERED_RESULT,
                    V27_SUCCESS_BUFFERED_RESULT,
                    1,
                ),
            ),
            (
                "invalid-tail",
                "wlan0-absence",
                invalid.replace(V26_INVALID_WLAN0_ABSENT + b"\n", b"", 1),
            ),
            (
                "invalid-tail",
                "payload-done",
                invalid.replace(
                    V19_PAYLOAD_DONE, V27_SUCCESS_GENERAL_DATA, 1
                ),
            ),
            (
                "cellular-join",
                "done-relation",
                invalid.replace(
                    invalid_call,
                    invalid_call.replace(
                        b"prerequisites_ok=0", b"prerequisites_ok=1", 1
                    ),
                    1,
                ),
            ),
            (
                "cellular-join",
                "qmi-status",
                invalid.replace(
                    invalid_qmi,
                    invalid_qmi.replace(
                        b"ims_wds_second_start_status=1",
                        b"ims_wds_second_start_status=0",
                        1,
                    ),
                    1,
                ),
            ),
            ("terminal-eof", "incomplete", truncated_invalid),
        )
        self.assertEqual(len(runtime_cases), 18)
        for checkpoint, subordinate, damaged in runtime_cases:
            with self.subTest(
                checkpoint=checkpoint, subordinate=subordinate
            ):
                self.assertNotEqual(damaged, source)
                self.assert_v31_second_start_order(
                    damaged, strategy, checkpoint, subordinate
                )
                old = self.assert_v30_error(
                    damaged,
                    strategy,
                    ErrorCode.IMS_WDS_SECOND_START_ORDER,
                )
                self.assertIs(type(old), ReduceError)
                self.assertFalse(hasattr(old, "detail"))

        # The marker-state and nonaxis-status checks intentionally duplicate
        # earlier full-stream guards at the final cellular/call join.  Exercise
        # those defensive throw sites with fields parsed from exact producer
        # records; no source transcript can bypass the earlier equivalent
        # guard merely to reach them.
        success_qmi = next(
            line
            for line in source.splitlines()
            if line.startswith(b"qmi_cellular_done ")
        )
        success_call = next(
            line
            for line in source.splitlines()
            if line.startswith(b"qmi_call_done ")
        )
        cellular = reducer_module._parse_fixed_int_record(
            success_qmi,
            b"qmi_cellular_done ",
            reducer_module.QMI_CELLULAR_DONE_V30_KEYS,
            canonical_decimal=True,
        )
        call = reducer_module._parse_fixed_int_record(
            success_call,
            b"qmi_call_done ",
            reducer_module.QMI_CALL_DONE_V19_KEYS,
            (b"android_stack=false", b"target=diagnostic-none"),
            canonical_decimal=True,
        )
        self.assertIsNotNone(cellular)
        self.assertIsNotNone(call)
        assert cellular is not None and call is not None
        wrong_cellular = dict(cellular)
        wrong_cellular["ims_wds_second_start_status"] = 3
        nonaxis_args = (
            None,
            RESERVE_NAS_TAIL_STRATEGY,
            "cutoff",
            7,
            "terminal",
            {"result": "survived", "continuity_status": 0},
            2,
            True,
            0,
            "terminal",
            None,
            "released",
            None,
            "terminal",
            None,
            wrong_cellular,
            call,
            NAS_AUTO_REGISTER_ORDER_PROJECTION,
        )
        for projection, expected_type in (
            (None, ReduceError),
            (
                IMS_WDS_SECOND_START_ORDER_PROJECTION,
                ImsWdsSecondStartOrderError,
            ),
        ):
            with self.subTest(
                checkpoint="cellular-join",
                subordinate="nonaxis-status",
                projection=projection,
            ):
                with self.assertRaises(ReduceError) as raised:
                    reducer_module._v30_cellular_done_invalid_fields(
                        *nonaxis_args, projection
                    )
                self.assertIs(type(raised.exception), expected_type)
                if projection is not None:
                    self.assertEqual(
                        raised.exception.detail,
                        "checkpoint=cellular-join "
                        "subordinate_code=nonaxis-status",
                    )

        invalid_fields = (
            reducer_module._parse_v30_ims_wds_second_start_invalid(
                invalid_record, strategy
            )
        )
        marker_fields = reducer_module._parse_v30_cellular_done_invalid_marker(
            marker
        )
        invalid_cellular = reducer_module._parse_fixed_int_record(
            invalid_qmi,
            b"qmi_cellular_done ",
            reducer_module.QMI_CELLULAR_DONE_V30_KEYS,
            canonical_decimal=True,
        )
        invalid_call_fields = reducer_module._parse_fixed_int_record(
            invalid_call,
            b"qmi_call_done ",
            reducer_module.QMI_CALL_DONE_V19_KEYS,
            (b"android_stack=false", b"target=diagnostic-none"),
            canonical_decimal=True,
        )
        self.assertIsNotNone(invalid_cellular)
        self.assertIsNotNone(invalid_call_fields)
        assert invalid_cellular is not None and invalid_call_fields is not None
        marker_args = (
            marker_fields,
            RESERVE_NAS_TAIL_STRATEGY,
            "active",
            4,
            "before-entry",
            None,
            0,
            False,
            0,
            "terminal",
            None,
            "before",
            None,
            "invalid",
            invalid_fields,
            invalid_cellular,
            invalid_call_fields,
            NAS_AUTO_REGISTER_ORDER_PROJECTION,
        )
        for projection, expected_type in (
            (None, ReduceError),
            (
                IMS_WDS_SECOND_START_ORDER_PROJECTION,
                ImsWdsSecondStartOrderError,
            ),
        ):
            with self.subTest(
                checkpoint="cellular-join",
                subordinate="marker-state",
                projection=projection,
            ):
                with self.assertRaises(ReduceError) as raised:
                    reducer_module._v30_cellular_done_invalid_fields(
                        *marker_args, projection
                    )
                self.assertIs(type(raised.exception), expected_type)
                if projection is not None:
                    self.assertEqual(
                        raised.exception.detail,
                        "checkpoint=cellular-join "
                        "subordinate_code=marker-state",
                    )

    def test_v30_success_both_arms_all_outcomes_exact_132(self) -> None:
        expected = {
            RESERVE_SECOND_SAME_OWNER_IMS_WDS_START_STRATEGY:
                (1, 0, 1, 1, 2, 1, 0, 0, 0),
            SEND_SECOND_SAME_OWNER_IMS_WDS_START_ONCE_STRATEGY:
                (0, 1, 1, 1, 2, 0, 1, 1, 1),
        }
        outcomes = (
            ("survived", "final-cutoff", 16),
            ("target-disconnected", "slot-start", 3),
            ("non-target", "slot-post-subslots", 2),
        )
        for strategy, expected_tuple in expected.items():
            for result, boundary, slot in outcomes:
                with self.subTest(strategy=strategy, result=result):
                    source = v30_stream(
                        strategy, result=result, boundary=boundary, slot=slot
                    )
                    reduced = reduced_v30(source, strategy)
                    self.assertEqual(tuple(reduced), V30_OUTPUT_ORDER)
                    self.assertEqual(
                        tuple(
                            reduced[name]
                            for name in V30_IMS_WDS_SECOND_START_OUTPUT_FIELDS
                        ),
                        expected_tuple,
                    )
                    old = reduced_v29(
                        v29_stream(
                            CLOSE_NAS_OWNER_AT_CUTOFF_STRATEGY,
                            result=result,
                            boundary=boundary,
                            slot=slot,
                        ),
                        CLOSE_NAS_OWNER_AT_CUTOFF_STRATEGY,
                    )
                    self.assertEqual(
                        tuple(reduced[name] for name in V29_OUTPUT_ORDER),
                        tuple(old[name] for name in V29_OUTPUT_ORDER),
                    )
                    self.assertEqual(
                        source.count(
                            v30_ims_wds_second_start_terminal(strategy) + b"\n"
                        ),
                        1,
                    )

    def test_v30_success_preserves_downstream_failure_precedence(self) -> None:
        owner_rows = v29_owner_invalid_rows(
            CLOSE_NAS_OWNER_AT_CUTOFF_STRATEGY
        )
        selected_owner_rows = (
            next(row for row in owner_rows if row[0] == "cutoff-action"),
            next(
                row
                for row in owner_rows
                if row[0] == "continuity-release"
            ),
        )
        readiness_fields = dict(
            slot=1,
            boundary="voice-request",
            reason="response-shape",
            failed_check="request-response",
            completed=1,
            registration_requests=1,
            voice_requests=1,
            responses=1,
            registration_ready=1,
            voice_ready=0,
            transaction=5,
        )
        for strategy in IMS_WDS_SECOND_START_STRATEGIES:
            for row in selected_owner_rows:
                with self.subTest(
                    strategy=strategy,
                    downstream="owner-invalid",
                    boundary=row[0],
                ):
                    source = with_v30_successful_second_start(
                        v29_invalid_stream(
                            CLOSE_NAS_OWNER_AT_CUTOFF_STRATEGY, row
                        ),
                        strategy,
                    )
                    error = self.assert_v30_error(
                        source,
                        strategy,
                        ErrorCode.NAS_OWNER_LIFETIME_INVALID,
                    )
                    self.assertIsInstance(error, NasOwnerLifetimeError)
                    self.assertEqual(
                        error.detail,
                        f"boundary={row[0]} reason={row[1]} "
                        f"failed_check={row[2]}",
                    )

            with self.subTest(strategy=strategy, downstream="continuity"):
                source = with_v30_successful_second_start(
                    v29_continuity_invalid_release_success_stream(
                        CLOSE_NAS_OWNER_AT_CUTOFF_STRATEGY
                    ),
                    strategy,
                )
                error = self.assert_v30_error(
                    source,
                    strategy,
                    ErrorCode.NAS_AUTO_REGISTER_CONTINUITY_INVALID,
                )
                self.assertIsInstance(error, V19ProjectionError)
                self.assertIn(
                    "result=infrastructure-invalid", error.detail
                )
                self.assertIn(
                    "ims_wds_next_transaction=9", error.detail
                )

            with self.subTest(strategy=strategy, downstream="readiness"):
                source = with_v30_successful_second_start(
                    v29_readiness_invalid_stream(
                        CLOSE_NAS_OWNER_AT_CUTOFF_STRATEGY,
                        v19_readiness_invalid_marker(
                            RESERVE_NAS_TAIL_STRATEGY, **readiness_fields
                        ),
                        completed_slots=1,
                    ),
                    strategy,
                )
                error = self.assert_v30_error(
                    source,
                    strategy,
                    ErrorCode.NAS_AUTO_REGISTER_READINESS_INVALID,
                )
                self.assertIsInstance(error, V19ProjectionError)
                self.assertIn("failed_check=request-response", error.detail)

            for result, boundary, slot in (
                ("survived", "final-cutoff", 16),
                ("target-disconnected", "slot-start", 3),
                ("non-target", "slot-post-subslots", 2),
            ):
                with self.subTest(
                    strategy=strategy,
                    downstream="cellular-fixed",
                    result=result,
                ):
                    source = with_v30_successful_second_start(
                        v29_cellular_fixed_stream(
                            CLOSE_NAS_OWNER_AT_CUTOFF_STRATEGY,
                            result=result,
                            boundary=boundary,
                            slot=slot,
                        ),
                        strategy,
                    )
                    error = self.assert_v30_error(
                        source, strategy, ErrorCode.CELLULAR_DONE_INVALID
                    )
                    self.assertIsInstance(error, V19ProjectionError)
                    self.assertIn("failed_gate=cellular-fixed", error.detail)
                    self.assertIn(
                        "ims_wds_second_start_status=0", error.detail
                    )
                    self.assertIn(
                        V26_INVALID_BUFFERED_RESULT, source.splitlines()
                    )

    def test_v30_upstream_failure_keeps_second_start_not_attempted(self) -> None:
        for strategy in IMS_WDS_SECOND_START_STRATEGIES:
            source = with_v30_second_start_status(
                v29_liveness_invalid_stream(
                    CLOSE_NAS_OWNER_AT_CUTOFF_STRATEGY,
                    failed_check="source-ready",
                ),
                3,
            )
            with self.subTest(strategy=strategy, status=3):
                error = self.assert_v30_error(
                    source,
                    strategy,
                    ErrorCode.IMS_LINK_LIVENESS_INVALID,
                )
                self.assertIsInstance(error, V19ProjectionError)
                self.assertIn("failed_check=source-ready", error.detail)
            for wrong_status in (0, 1, 2):
                damaged = source.replace(
                    b"ims_wds_second_start_status=3",
                    f"ims_wds_second_start_status={wrong_status}".encode(
                        "ascii"
                    ),
                    1,
                )
                with self.subTest(
                    strategy=strategy, wrong_status=wrong_status
                ):
                    self.assert_v30_error(
                        damaged,
                        strategy,
                        ErrorCode.NAS_AUTO_REGISTER_ORDER,
                    )

    def test_v30_syshealth_interleaves_preserve_second_start_obligations(self) -> None:
        done_one = b"syshealth result=done handled=1 idle=1"
        for strategy in IMS_WDS_SECOND_START_STRATEGIES:
            source = v30_stream(strategy)
            terminal = v30_ims_wds_second_start_terminal(strategy)
            slot5 = next(
                line
                for line in source.splitlines()
                if line.startswith(b"nas_auto_register phase=slot ")
                and b" slot=5 " in line
            )
            slot6 = next(
                line
                for line in source.splitlines()
                if line.startswith(b"nas_auto_register phase=slot ")
                and b" slot=6 " in line
            )
            interleaved = v29_relocate_syshealth_child_records(
                source,
                (
                    (
                        terminal,
                        (
                            V29_SYSHEALTH_PUBLISHED,
                            V29_SYSHEALTH_REPLY_FAILED,
                        ),
                    ),
                    (slot5, (V29_SYSHEALTH_ACKNOWLEDGED_1,)),
                    (slot6, (done_one,)),
                ),
            )
            with self.subTest(strategy=strategy, path="success"):
                self.assertEqual(
                    reduced_v30(interleaved, strategy),
                    reduced_v30(source, strategy),
                )
            with self.subTest(strategy=strategy, path="after-terminal"):
                damaged = interleaved.replace(
                    done_one + b"\n",
                    done_one
                    + b"\n"
                    + V29_SYSHEALTH_REPLY_FAILED
                    + b"\n",
                    1,
                )
                self.assert_v30_error(
                    damaged,
                    strategy,
                    ErrorCode.NAS_OWNER_LIFETIME_ORDER,
                )

            row = next(
                row
                for row in v30_second_start_invalid_rows(strategy)
                if row[:3]
                == ("action-entry", "deadline-missed", "send-deadline")
                and row[4][1] == 1
            )
            invalid = v30_invalid_stream(strategy, row)
            invalid_record = v30_ims_wds_second_start_invalid(strategy, row)
            invalid_interleaved = v29_relocate_syshealth_child_records(
                invalid,
                (
                    (
                        invalid_record,
                        (
                            V29_SYSHEALTH_PUBLISHED,
                            V29_SYSHEALTH_REPLY_FAILED,
                            V29_SYSHEALTH_ACKNOWLEDGED_1,
                            done_one,
                        ),
                    ),
                ),
            )
            with self.subTest(strategy=strategy, path="invalid"):
                self.assert_v30_second_start_invalid(
                    invalid_interleaved,
                    strategy,
                    row[0],
                    row[1],
                    row[2],
                )

    def test_v30_mixed_wds_cursor_boundary_and_terminal_are_exact(self) -> None:
        other = {
            RESERVE_SECOND_SAME_OWNER_IMS_WDS_START_STRATEGY:
                SEND_SECOND_SAME_OWNER_IMS_WDS_START_ONCE_STRATEGY,
            SEND_SECOND_SAME_OWNER_IMS_WDS_START_ONCE_STRATEGY:
                RESERVE_SECOND_SAME_OWNER_IMS_WDS_START_STRATEGY,
        }
        for strategy in IMS_WDS_SECOND_START_STRATEGIES:
            source = v30_stream(strategy)
            lines = source.splitlines()
            slots = {
                int(line.split(b" slot=", 1)[1].split(b" ", 1)[0]): line
                for line in lines
                if line.startswith(b"nas_auto_register phase=slot ")
            }
            for slot in range(7):
                self.assertIn(
                    f"ims_wds_next_transaction={9 if slot >= 5 else 8}".encode(),
                    slots[slot],
                )
            terminal = v30_ims_wds_second_start_terminal(strategy)
            terminal_index = lines.index(terminal)
            self.assertIn(b" slot=4 ", lines[terminal_index - 1])
            self.assertIn(b" slot=5 ", lines[terminal_index + 1])

            def closed(damaged: bytes, code: ErrorCode) -> None:
                error = self.assert_v30_error(damaged, strategy, code)
                self.assertNotIsInstance(error, ImsWdsSecondStartError)

            for damaged, code in (
                (source.replace(terminal + b"\n", b"", 1), ErrorCode.IMS_WDS_SECOND_START_ORDER),
                (source.replace(
                    terminal + b"\n", (terminal + b"\n") * 2, 1
                ), ErrorCode.IMS_WDS_SECOND_START_ORDER),
                (source.replace(
                    terminal,
                    terminal.replace(
                        strategy.encode("ascii"),
                        other[strategy].encode("ascii"),
                        1,
                    ),
                    1,
                ), ErrorCode.IMS_WDS_SECOND_START_ORDER),
                (source.replace(
                    terminal,
                    terminal.replace(b"action_origin_offset_ms=46000", b"action_origin_offset_ms=46001", 1),
                    1,
                ), ErrorCode.IMS_WDS_SECOND_START_SHAPE),
                (source.replace(
                    slots[4],
                    slots[4].replace(b"ims_wds_next_transaction=8", b"ims_wds_next_transaction=9", 1),
                    1,
                ), ErrorCode.NAS_AUTO_REGISTER_ORDER),
                (source.replace(
                    slots[5],
                    slots[5].replace(b"ims_wds_next_transaction=9", b"ims_wds_next_transaction=8", 1),
                    1,
                ), ErrorCode.NAS_AUTO_REGISTER_ORDER),
            ):
                with self.subTest(strategy=strategy, damaged=damaged[:32]):
                    closed(damaged, code)

    def test_v30_generic_nas_invalid_cursor_is_phase_closed(self) -> None:
        cases = (
            (
                "pre-action",
                dict(
                    slot=5,
                    boundary="rx-cutoff",
                    reason="wire-invalid",
                    failed_check="rx-cutoff-rx",
                    sent=5,
                    responses=5,
                    reserved=21,
                    completed=5,
                    drains=11,
                    transaction=27,
                    wds_drains=1,
                    imsa_drains=1,
                    ims_wds_next_transaction=8,
                ),
            ),
            (
                "post-action-slot5",
                dict(
                    slot=5,
                    boundary="slot-end",
                    reason="deadline",
                    failed_check="slot-end-deadline",
                    sent=5,
                    responses=5,
                    reserved=21,
                    completed=5,
                    drains=12,
                    transaction=27,
                    wds_drains=1,
                    imsa_drains=1,
                    ims_wds_next_transaction=9,
                ),
            ),
            (
                "post-action-slot5",
                dict(
                    slot=5,
                    boundary="slot-end",
                    reason="transaction",
                    failed_check="transaction",
                    sent=5,
                    responses=5,
                    reserved=21,
                    completed=6,
                    drains=12,
                    transaction=27,
                    wds_drains=1,
                    imsa_drains=1,
                    ims_wds_next_transaction=9,
                ),
            ),
            (
                "slot6",
                dict(
                    slot=6,
                    boundary="slot-start",
                    reason="clock",
                    failed_check="slot-start-clock",
                    sent=5,
                    responses=5,
                    reserved=21,
                    completed=6,
                    drains=12,
                    transaction=27,
                    wds_drains=1,
                    imsa_drains=1,
                    ims_wds_next_transaction=9,
                ),
            ),
            (
                "slot6",
                dict(
                    slot=6,
                    boundary="request-window",
                    reason="transaction",
                    failed_check="treatment-reserve",
                    sent=5,
                    responses=5,
                    reserved=22,
                    completed=6,
                    drains=12,
                    transaction=28,
                    wds_drains=1,
                    imsa_drains=1,
                    ims_wds_next_transaction=9,
                ),
            ),
            (
                "slot6",
                dict(
                    slot=6,
                    boundary="rx-cutoff",
                    reason="unexpected-response",
                    failed_check="rx-cutoff-rx",
                    sent=5,
                    responses=5,
                    reserved=25,
                    completed=6,
                    drains=13,
                    transaction=31,
                    wds_drains=1,
                    imsa_drains=1,
                    ims_wds_next_transaction=9,
                ),
            ),
            (
                "window-end",
                dict(
                    slot=7,
                    boundary="window-end",
                    reason="wire-invalid",
                    failed_check="window-end-rx",
                    sent=5,
                    responses=5,
                    reserved=25,
                    completed=7,
                    drains=14,
                    transaction=31,
                    wds_drains=1,
                    imsa_drains=1,
                    ims_wds_next_transaction=9,
                ),
            ),
            (
                "pre-action",
                dict(
                    slot=5,
                    boundary="rx-cutoff",
                    reason="transaction",
                    failed_check="transaction",
                    sent=5,
                    responses=5,
                    reserved=21,
                    completed=5,
                    drains=12,
                    transaction=27,
                    wds_drains=1,
                    imsa_drains=1,
                    ims_wds_next_transaction=8,
                ),
            ),
            (
                "window-end",
                dict(
                    slot=7,
                    boundary="window-end",
                    reason="transaction",
                    failed_check="transaction",
                    sent=5,
                    responses=5,
                    reserved=25,
                    completed=7,
                    drains=15,
                    transaction=31,
                    wds_drains=1,
                    imsa_drains=1,
                    ims_wds_next_transaction=9,
                ),
            ),
        )
        all_boundaries = (
            "prefix-open",
            "prefix-bind-response",
            "prefix-serving-response",
            "prefix-system-response",
            "prefix-signal-response",
            "prefix-rf-band-response",
            "entry-imsa-drain",
            "entry-wds-drain",
            "origin",
            "slot-start",
            "request-window",
            "rx-cutoff",
            "slot-end",
            "window-end",
            "owner-close",
        )
        reachable_callsites = set()
        for state in ("before-prefix", "prefix", "active", "cutoff"):
            for credited_slots in range(8):
                for second_state in ("before", "terminal", "invalid"):
                    for slot in range(-1, 8):
                        for boundary in all_boundaries:
                            values: tuple[int | str, ...] = (
                                slot,
                                boundary,
                                "transaction",
                                "transaction",
                                1,
                                5,
                                5,
                                21,
                                5,
                                12,
                                0,
                                0,
                                27,
                                1,
                                1,
                                1,
                            )
                            if _v30_defensive_nas_progress_guard_reachable(
                                state,
                                credited_slots,
                                second_state,
                                values,
                            ):
                                reachable_callsites.add(
                                    (
                                        state,
                                        credited_slots,
                                        second_state,
                                        slot,
                                        boundary,
                                    )
                                )
        self.assertEqual(
            reachable_callsites,
            {
                ("active", 5, "before", 5, "rx-cutoff"),
                ("active", 7, "terminal", 7, "window-end"),
            },
        )
        reducer_tree = ast.parse(REDUCER.read_text(encoding="utf-8"))
        cursor_bypass_guards = [
            node.test
            for node in ast.walk(reducer_tree)
            if isinstance(node, ast.If)
            and "_v30_action_invalid_wds_cursor_reachable"
            in ast.unparse(node.test)
        ]
        self.assertEqual(len(cursor_bypass_guards), 1)
        expected_cursor_bypass = ast.parse(
            "if strategy != nas_strategy "
            "or not (historical_reachable or v30_defensive_guard) "
            "or (v30 and not v30_defensive_guard and not "
            "_v30_action_invalid_wds_cursor_reachable("
            "action_state, action_slots, ims_wds_second_start_state, "
            "raw_values, observed_wds_transaction)): pass"
        ).body[0].test
        self.assertEqual(
            ast.dump(cursor_bypass_guards[0], include_attributes=False),
            ast.dump(expected_cursor_bypass, include_attributes=False),
        )
        for strategy in IMS_WDS_SECOND_START_STRATEGIES:
            rendered: list[tuple[str, bytes, dict[str, object]]] = []
            for phase, fields in cases:
                marker = v30_nas_action_invalid_marker(**fields)
                source = v30_nas_action_invalid_stream(
                    strategy, marker, phase=phase
                )
                with self.subTest(
                    strategy=strategy,
                    phase=phase,
                    failed_check=fields["failed_check"],
                ):
                    error = self.assert_v30_error(
                        source,
                        strategy,
                        ErrorCode.NAS_AUTO_REGISTER_INVALID,
                    )
                    self.assertIsInstance(error, V19ProjectionError)
                    self.assertIn(
                        "ims_wds_next_transaction="
                        f"{fields['ims_wds_next_transaction']}",
                        error.detail,
                    )
                rendered.append((phase, marker, fields))

                wrong_cursor = marker.replace(
                    (
                        "ims_wds_next_transaction="
                        f"{fields['ims_wds_next_transaction']}"
                    ).encode("ascii"),
                    (
                        "ims_wds_next_transaction="
                        f"{9 if fields['ims_wds_next_transaction'] == 8 else 8}"
                    ).encode("ascii"),
                    1,
                )
                wrong_cursor_source = v30_nas_action_invalid_stream(
                    strategy, wrong_cursor, phase=phase
                )
                defensive_guard = (
                    fields["reason"] == "transaction"
                    and fields["failed_check"] == "transaction"
                    and fields["boundary"] in {"rx-cutoff", "window-end"}
                )
                self.assert_v30_error(
                    wrong_cursor_source,
                    strategy,
                    (
                        ErrorCode.NAS_AUTO_REGISTER_INVALID
                        if defensive_guard
                        else ErrorCode.NAS_AUTO_REGISTER_ORDER
                    ),
                )

            pre_fields = dict(rendered[0][2])
            pre_fields["ims_wds_next_transaction"] = 9
            self.assert_v30_error(
                v30_nas_action_invalid_stream(
                    strategy,
                    v30_nas_action_invalid_marker(**pre_fields),
                    phase="post-action-slot5",
                ),
                strategy,
                ErrorCode.NAS_AUTO_REGISTER_ORDER,
            )

            defensive_cases = cases[-2:]
            detail_names = {
                "sent": "nas_requests_sent",
                "responses": "nas_responses",
                "reserved": "nas_transactions_reserved",
                "completed": "nas_slots_completed",
                "drains": "nas_drain_checkpoints",
                "indications": "nas_indications_consumed",
                "legacy_one": "nas_legacy_registration_one",
                "transaction": "nas_next_transaction",
                "wds_drains": "ims_wds_drains",
                "imsa_drains": "imsa_drain_checkpoints",
                "ims_wds_next_transaction": "ims_wds_next_transaction",
            }
            for phase, fields in defensive_cases:
                nominal = v30_nas_action_invalid_marker(**fields)
                with self.subTest(
                    strategy=strategy,
                    phase=phase,
                    defensive_nominal_owner_image=True,
                ):
                    error = self.assert_v30_error(
                        v30_nas_action_invalid_stream(
                            strategy, nominal, phase=phase
                        ),
                        strategy,
                        ErrorCode.NAS_AUTO_REGISTER_INVALID,
                    )
                    self.assertIsInstance(error, V19ProjectionError)
                    self.assertIn("owner_closed=1", error.detail)

                # The reporter overwrites only owner_closed.  Every other
                # bounded one-coordinate pre-close mismatch therefore remains
                # visible in the structured private detail instead of being
                # normalized to the nominal progress tuple.
                bounded_domains = {
                    "sent": range(30),
                    "responses": range(30),
                    "reserved": range(26),
                    "completed": range(8),
                    "drains": range(16),
                    "indications": range(65),
                    "legacy_one": range(2),
                    "transaction": range(1, 32),
                    "wds_drains": range(2),
                    "imsa_drains": range(2),
                    "ims_wds_next_transaction": (8, 9),
                }
                for field, domain in bounded_domains.items():
                    for value in domain:
                        if value == fields.get(field, 0):
                            continue
                        actual = dict(fields)
                        actual[field] = value
                        with self.subTest(
                            strategy=strategy,
                            phase=phase,
                            defensive_actual_field=field,
                            value=value,
                        ):
                            error = self.assert_v30_error(
                                v30_nas_action_invalid_stream(
                                    strategy,
                                    v30_nas_action_invalid_marker(**actual),
                                    phase=phase,
                                ),
                                strategy,
                                ErrorCode.NAS_AUTO_REGISTER_INVALID,
                            )
                            self.assertIsInstance(error, V19ProjectionError)
                            self.assertIn(
                                f"{detail_names[field]}={value}",
                                error.detail,
                            )

                # An emitted owner_closed=0 has no preimage: the common
                # reporter closes the owner before formatting either guard.
                self.assert_v30_error(
                    v30_nas_action_invalid_stream(
                        strategy,
                        nominal.replace(
                            b"owner_closed=1", b"owner_closed=0", 1
                        ),
                        phase=phase,
                    ),
                    strategy,
                    ErrorCode.NAS_AUTO_REGISTER_ORDER,
                )

                classification_domains = {
                    "slot": range(-1, 8),
                    "boundary": all_boundaries,
                    "reason": (
                        "internal-contract",
                        "lookup",
                        "transport",
                        "response-status",
                        "response-shape",
                        "serving-state",
                        "imsa-drain",
                        "wds-drain",
                        "wds-continuity",
                        "clock",
                        "deadline",
                        "unexpected-response",
                        "unexpected-packet-type",
                        "peer-mismatch",
                        "packet-oversize",
                        "wire-invalid",
                        "indication-cap",
                        "transaction",
                        "owner-close",
                    ),
                    "failed_check": (
                        "internal-contract",
                        "prefix-open",
                        "prefix-bind-send",
                        "prefix-bind-response",
                        "prefix-serving-send",
                        "prefix-serving-response",
                        "prefix-system-send",
                        "prefix-system-response",
                        "prefix-signal-send",
                        "prefix-signal-response",
                        "prefix-rf-band-send",
                        "prefix-rf-band-response",
                        "entry-imsa-drain",
                        "entry-wds-drain",
                        "entry-wds-continuity",
                        "origin-clock",
                        "slot-start-clock",
                        "slot-start-deadline",
                        "treatment-reserve",
                        "request-send",
                        "request-response",
                        "request-window-rx",
                        "request-window-deadline",
                        "rx-cutoff-rx",
                        "rx-cutoff-deadline",
                        "slot-end-deadline",
                        "transaction",
                        "window-end-clock",
                        "window-end-deadline",
                        "window-end-rx",
                        "owner-close",
                    ),
                    "status": (1, 2),
                }
                for field, domain in classification_domains.items():
                    for value in domain:
                        if value == fields.get(field, 1):
                            continue
                        damaged = dict(fields)
                        damaged[field] = value
                        with self.subTest(
                            strategy=strategy,
                            phase=phase,
                            defensive_classification=field,
                            value=value,
                        ):
                            self.assert_v30_error(
                                v30_nas_action_invalid_stream(
                                    strategy,
                                    v30_nas_action_invalid_marker(**damaged),
                                    phase=phase,
                                ),
                                strategy,
                                ErrorCode.NAS_AUTO_REGISTER_ORDER,
                            )

                for wrong_phase in {
                    "pre-action",
                    "post-action-slot5",
                    "slot6",
                    "window-end",
                } - {phase}:
                    with self.subTest(
                        strategy=strategy,
                        phase=phase,
                        defensive_wrong_state=wrong_phase,
                    ):
                        self.assert_v30_error(
                            v30_nas_action_invalid_stream(
                                strategy, nominal, phase=wrong_phase
                            ),
                            strategy,
                            ErrorCode.NAS_AUTO_REGISTER_ORDER,
                        )

                self.assert_v30_error(
                    v30_nas_action_invalid_stream(
                        strategy,
                        nominal.replace(
                            b"strategy=reserve-nas-tail-24",
                            b"strategy=poll-nas-tail-24",
                            1,
                        ),
                        phase=phase,
                    ),
                    strategy,
                    ErrorCode.NAS_AUTO_REGISTER_ORDER,
                )
                # The existential projection does not widen the inherited
                # schedule-derived privacy bounds.  In particular the
                # producer's invariant-corruption probes 31->32, 9->10, and
                # 3->4 remain code-only SHAPE rather than entering detail.
                out_of_domain = (
                    nominal.replace(
                        b"nas_requests_sent=5",
                        b"nas_requests_sent=30",
                        1,
                    ),
                    nominal.replace(
                        b"nas_responses=5", b"nas_responses=30", 1
                    ),
                    nominal.replace(
                        f"nas_transactions_reserved={fields['reserved']}".encode(
                            "ascii"
                        ),
                        b"nas_transactions_reserved=26",
                        1,
                    ),
                    nominal.replace(
                        f"nas_slots_completed={fields['completed']}".encode(
                            "ascii"
                        ),
                        b"nas_slots_completed=8",
                        1,
                    ),
                    nominal.replace(
                        f"nas_drain_checkpoints={fields['drains']}".encode(
                            "ascii"
                        ),
                        b"nas_drain_checkpoints=16",
                        1,
                    ),
                    nominal.replace(
                        b"nas_indications_consumed=0",
                        b"nas_indications_consumed=65",
                        1,
                    ),
                    nominal.replace(
                        b"nas_legacy_registration_one=0",
                        b"nas_legacy_registration_one=2",
                        1,
                    ),
                    nominal.replace(
                        f"nas_next_transaction={fields['transaction']}".encode(
                            "ascii"
                        ),
                        b"nas_next_transaction=32",
                        1,
                    ),
                    nominal.replace(
                        b"ims_wds_drains=1", b"ims_wds_drains=2", 1
                    ),
                    nominal.replace(
                        b"imsa_drain_checkpoints=1",
                        b"imsa_drain_checkpoints=2",
                        1,
                    ),
                    nominal.replace(
                        f"ims_wds_next_transaction={fields['ims_wds_next_transaction']}".encode(
                            "ascii"
                        ),
                        b"ims_wds_next_transaction=10",
                        1,
                    ),
                    nominal.replace(
                        b"imsa_next_transaction=3",
                        b"imsa_next_transaction=4",
                        1,
                    ),
                )
                for damaged in out_of_domain:
                    with self.subTest(
                        strategy=strategy,
                        phase=phase,
                        defensive_out_of_domain=damaged,
                    ):
                        self.assert_v30_error(
                            v30_nas_action_invalid_stream(
                                strategy, damaged, phase=phase
                            ),
                            strategy,
                            ErrorCode.NAS_AUTO_REGISTER_SHAPE,
                        )
            post_fields = dict(rendered[1][2])
            post_fields["ims_wds_next_transaction"] = 8
            self.assert_v30_error(
                v30_nas_action_invalid_stream(
                    strategy,
                    v30_nas_action_invalid_marker(**post_fields),
                    phase="pre-action",
                ),
                strategy,
                ErrorCode.NAS_AUTO_REGISTER_ORDER,
            )

    def test_v30_invalid_exact_31_rows_and_closed_public_projection(self) -> None:
        self.assertEqual(len(V30_SECOND_START_INVALID_CASES), 31)
        self.assertEqual(
            {
                (strategy, *row)
                for strategy in IMS_WDS_SECOND_START_STRATEGIES
                for row in v30_second_start_invalid_rows(strategy)
            },
            _V30_IMS_WDS_SECOND_START_INVALID_ROWS,
        )
        self.assertEqual(
            {
                strategy: len(v30_second_start_invalid_rows(strategy))
                for strategy in IMS_WDS_SECOND_START_STRATEGIES
            },
            {
                RESERVE_SECOND_SAME_OWNER_IMS_WDS_START_STRATEGY: 12,
                SEND_SECOND_SAME_OWNER_IMS_WDS_START_ONCE_STRATEGY: 19,
            },
        )
        expected_public = {
            strategy: {
                row[:3] for row in v30_second_start_invalid_rows(strategy)
            }
            for strategy in IMS_WDS_SECOND_START_STRATEGIES
        }
        self.assertEqual(
            {strategy: len(rows) for strategy, rows in expected_public.items()},
            {
                RESERVE_SECOND_SAME_OWNER_IMS_WDS_START_STRATEGY: 11,
                SEND_SECOND_SAME_OWNER_IMS_WDS_START_ONCE_STRATEGY: 16,
            },
        )
        allowlist = {
            (boundary, reason, check)
            for boundary, pairs in IMS_WDS_SECOND_START_INVALID_ALLOWLIST
            for reason, check in pairs
        }
        self.assertEqual(
            set().union(*expected_public.values()), allowlist
        )
        for strategy in IMS_WDS_SECOND_START_STRATEGIES:
            for row in v30_second_start_invalid_rows(strategy):
                with self.subTest(strategy=strategy, row=row):
                    self.assert_v30_second_start_invalid(
                        v30_invalid_stream(strategy, row),
                        strategy,
                        row[0],
                        row[1],
                        row[2],
                    )

    def test_v30_invalid_rows_predecessors_arm_and_progress_are_closed(self) -> None:
        other = {
            RESERVE_SECOND_SAME_OWNER_IMS_WDS_START_STRATEGY:
                SEND_SECOND_SAME_OWNER_IMS_WDS_START_ONCE_STRATEGY,
            SEND_SECOND_SAME_OWNER_IMS_WDS_START_ONCE_STRATEGY:
                RESERVE_SECOND_SAME_OWNER_IMS_WDS_START_STRATEGY,
        }
        for strategy in IMS_WDS_SECOND_START_STRATEGIES:
            for row in v30_second_start_invalid_rows(strategy):
                source = v30_invalid_stream(strategy, row)
                record = v30_ims_wds_second_start_invalid(strategy, row)
                with self.subTest(strategy=strategy, row=row):
                    wrong_arm = record.replace(
                        strategy.encode("ascii"), other[strategy].encode("ascii"), 1
                    )
                    self.assert_v30_error(
                        source.replace(record, wrong_arm, 1),
                        strategy,
                        ErrorCode.IMS_WDS_SECOND_START_ORDER,
                    )
                    wrong_progress = record.replace(
                        b"nas_drain_checkpoints=12",
                        b"nas_drain_checkpoints=13",
                        1,
                    )
                    self.assert_v30_error(
                        source.replace(record, wrong_progress, 1),
                        strategy,
                        ErrorCode.IMS_WDS_SECOND_START_SHAPE,
                    )
                    wds = next(
                        (
                            line
                            for line in source.splitlines()
                            if line.startswith(
                                b"ims_wds result=connection-continuity-invalid "
                                b"phase=ims-wds-second-start "
                            )
                        ),
                        None,
                    )
                    if wds is not None:
                        self.assert_v30_error(
                            source.replace(wds + b"\n", b"", 1),
                            strategy,
                            ErrorCode.IMS_WDS_SECOND_START_ORDER,
                        )
                        self.assert_v30_error(
                            source.replace(
                                wds + b"\n", (wds + b"\n") * 2, 1
                            ),
                            strategy,
                            ErrorCode.IMS_WDS_SECOND_START_ORDER,
                        )
                        semantic = row[2] in {
                            "entry-wds-continuity",
                            "action-window-continuity",
                            "exit-wds-continuity",
                        }
                        opposite = v30_ims_wds_second_start_wds_invalid(
                            row[0], semantic=not semantic
                        )
                        self.assert_v30_error(
                            source.replace(wds, opposite, 1),
                            strategy,
                            ErrorCode.IMS_WDS_SECOND_START_ORDER,
                        )
                        other_boundary = next(
                            boundary
                            for boundary in (
                                "action-entry",
                                "action-window",
                                "action-terminal",
                            )
                            if boundary != row[0]
                        )
                        wrong_boundary = (
                            v30_ims_wds_second_start_wds_invalid(
                                other_boundary, semantic=semantic
                            )
                        )
                        self.assert_v30_error(
                            source.replace(wds, wrong_boundary, 1),
                            strategy,
                            ErrorCode.IMS_WDS_SECOND_START_ORDER,
                        )

    def test_v30_clean_entry_and_exit_drain_failures_have_exact_predecessor(
        self,
    ) -> None:
        # recvfrom transport, peer, and wire failures are private branches that
        # converge on the same clean-observation/drain=1 predecessor.  Pin the
        # source formatter's one closed projection at both synchronous sites;
        # none of the private failure labels may enter structured detail.
        sites = (
            ("action-entry", "entry-wds-drain"),
            ("action-terminal", "exit-wds-drain"),
        )
        for strategy in IMS_WDS_SECOND_START_STRATEGIES:
            rows = v30_second_start_invalid_rows(strategy)
            for boundary, failed_check in sites:
                row = next(
                    row
                    for row in rows
                    if row[0] == boundary and row[2] == failed_check
                )
                source = v30_invalid_stream(strategy, row)
                predecessor = v30_ims_wds_second_start_wds_invalid(
                    boundary, semantic=False
                )
                self.assertIn(predecessor + b"\n", source)
                self.assertIn(b"status=connected ", predecessor)
                self.assertIn(
                    b"current_connected=1 malformed=0 drain=1 ",
                    predecessor,
                )
                self.assertIn(
                    b"cause_shape=none basic_end=absent ", predecessor
                )
                for private_failure in ("transport", "peer", "wire"):
                    with self.subTest(
                        strategy=strategy,
                        boundary=boundary,
                        private_failure=private_failure,
                    ):
                        error = self.assert_v30_second_start_invalid(
                            source,
                            strategy,
                            boundary,
                            "wds-drain-invalid",
                            failed_check,
                        )
                        self.assertNotIn(private_failure, error.detail)

    def test_v30_invalid_status_progress_and_cursor_neighborhood_is_exact(self) -> None:
        domains = (
            (8, 9),
            (0, 1, 2),
            (0, 1),
            (0, 1),
            (0, 1),
            (0, 1),
        )
        for strategy in IMS_WDS_SECOND_START_STRATEGIES:
            exact = set(v30_second_start_invalid_rows(strategy))
            for row in exact:
                source = v30_invalid_stream(strategy, row)
                record = v30_ims_wds_second_start_invalid(strategy, row)
                candidates = {
                    (*row[:3], status, row[4])
                    for status in (1, 2)
                    if status != row[3]
                }
                for index, domain in enumerate(domains):
                    for value in domain:
                        if value == row[4][index]:
                            continue
                        progress = list(row[4])
                        progress[index] = value
                        candidates.add((*row[:4], tuple(progress)))
                for candidate in candidates:
                    candidate_record = v30_ims_wds_second_start_invalid(
                        strategy, candidate
                    )
                    damaged = source.replace(
                        record, candidate_record, 1
                    )
                    with self.subTest(
                        strategy=strategy,
                        row=row,
                        candidate=candidate,
                        admitted=candidate in exact,
                    ):
                        if candidate in exact:
                            self.assert_v30_second_start_invalid(
                                damaged,
                                strategy,
                                candidate[0],
                                candidate[1],
                                candidate[2],
                            )
                        else:
                            self.assert_v30_error(
                                damaged,
                                strategy,
                                ErrorCode.IMS_WDS_SECOND_START_ORDER,
                            )

    def test_v30_invalid_chain_marker_done_wrapper_and_pid1_are_exact(self) -> None:
        row = next(
            row
            for row in v30_second_start_invalid_rows(
                SEND_SECOND_SAME_OWNER_IMS_WDS_START_ONCE_STRATEGY
            )
            if row[:3]
            == ("action-window", "start-rejected", "start-result")
        )
        strategy = SEND_SECOND_SAME_OWNER_IMS_WDS_START_ONCE_STRATEGY
        source = v30_invalid_stream(strategy, row)
        marker = v30_cellular_done_invalid_marker(1)
        qmi = next(
            line for line in source.splitlines() if line.startswith(b"qmi_cellular_done ")
        )
        call = next(
            line for line in source.splitlines() if line.startswith(b"qmi_call_done ")
        )
        for label, damaged, code in (
            ("gate-one", source.replace(V26_INVALID_VOICE_DIAL_GATE, b"voice_dial_gate prerequisites_ok=1", 1), ErrorCode.IMS_WDS_SECOND_START_ORDER),
            ("gate-missing", source.replace(V26_INVALID_VOICE_DIAL_GATE + b"\n", b"", 1), ErrorCode.IMS_WDS_SECOND_START_ORDER),
            ("marker-old20", source.replace(b"ims_wds_second_start_status=1 ", b"", 1), ErrorCode.NAS_AUTO_REGISTER_SHAPE),
            ("marker-duplicate", source.replace(marker + b"\n", (marker + b"\n") * 2, 1), ErrorCode.NAS_AUTO_REGISTER_ORDER),
            ("qmi-old", source.replace(b"ims_wds_second_start_status=1 ", b"", 2), ErrorCode.NAS_AUTO_REGISTER_SHAPE),
            ("qmi-status", source.replace(qmi, qmi.replace(b"ims_wds_second_start_status=1", b"ims_wds_second_start_status=0", 1), 1), ErrorCode.IMS_WDS_SECOND_START_ORDER),
            ("call-order", source.replace(qmi + b"\n" + call + b"\n", call + b"\n" + qmi + b"\n", 1), ErrorCode.NAS_AUTO_REGISTER_ORDER),
            ("buffered-status0", source.replace(V26_INVALID_BUFFERED_RESULT, V27_SUCCESS_BUFFERED_RESULT, 1), ErrorCode.IMS_WDS_SECOND_START_ORDER),
            ("wlan-missing", source.replace(V26_INVALID_WLAN0_ABSENT + b"\n", b"", 1), ErrorCode.IMS_WDS_SECOND_START_ORDER),
            ("payload-duplicate", source.replace(V19_PAYLOAD_DONE + b"\n", (V19_PAYLOAD_DONE + b"\n") * 2, 1), ErrorCode.STAGE0_PAYLOAD_COMPLETION_INVALID),
            ("tail-missing", source.rsplit(b"EXPOSE stage0 tick=10 command=status|reboot|panic\n", 1)[0], ErrorCode.STAGE0_PAYLOAD_COMPLETION_INVALID),
        ):
            with self.subTest(label=label):
                self.assertNotEqual(damaged, source)
                error = self.assert_v30_error(damaged, strategy, code)
                self.assertNotIsInstance(error, ImsWdsSecondStartError)

    def test_v32_optional_stat_contract_source_and_privacy_surface(self) -> None:
        self.assertEqual(
            POST_QMI_WLAN0_OPTIONAL_STAT_PROJECTION,
            "fixed-label-path-optional-missing-marker-or-stat-success-"
            "values-validated-dropped-no-raw-v1",
        )
        self.assertEqual(V32_OUTPUT_ORDER, V31_OUTPUT_ORDER)
        self.assertEqual(len(V32_OUTPUT_ORDER), 132)
        self.assertEqual(
            PUBLIC_V32_CODE_ONLY_ERROR_CODES,
            PUBLIC_V31_CODE_ONLY_ERROR_CODES,
        )
        self.assertEqual(
            PUBLIC_V32_STRUCTURED_ERROR_CODES,
            PUBLIC_V31_STRUCTURED_ERROR_CODES,
        )
        self.assertTrue(
            _v32_post_qmi_wlan0_optional_stat_valid(
                V26_INVALID_WLAN0_ABSENT
            )
        )
        self.assertTrue(
            _v32_post_qmi_wlan0_optional_stat_valid(
                V32_POST_QMI_WLAN0_STAT_SUCCESS
            )
        )
        self.assertIsNotNone(
            V32_POST_QMI_WLAN0_STAT_SUCCESS_RE.fullmatch(
                V32_POST_QMI_WLAN0_STAT_SUCCESS
            )
        )

        source = EXPOSE_TOOL.read_text(encoding="utf-8")
        self.assertIn(
            'payload_acm_markerf("event=payload_stat_optional_missing '
            'label=%s path=%s",',
            source,
        )
        self.assertIn(
            'payload_acm_markerf("event=payload_stat label=%s mode=%o '
            'dir=%d reg=%d blk=%d size=%lld path=%s",',
            source,
        )
        self.assertIn("st.st_mode & 0177777", source)
        self.assertIn("(long long)st.st_size", source)
        self.assertIn(
            "optional:stat-optional wlan0_absent_after_qmi "
            "/sys/class/net/wlan0",
            V19_PAYLOAD.read_text(encoding="utf-8"),
        )
        reducer_text = REDUCER.read_text(encoding="utf-8")
        anchor = "v32-post-qmi-wlan0-optional-stat-tail-normalization"
        self.assertEqual(reducer_text.count(f"@ref LLP 0157#{anchor}"), 1)
        self.assertIn(
            "##### v32 post-QMI wlan0 optional-stat tail normalization",
            LLP_0157.read_text(encoding="utf-8"),
        )

    def test_v32_optional_stat_exact_domains_and_relations(self) -> None:
        valid = (
            V26_INVALID_WLAN0_ABSENT,
            v32_post_qmi_wlan0_stat_success(
                mode="0", is_dir=0, size=str(-(1 << 63))
            ),
            v32_post_qmi_wlan0_stat_success(
                mode="177777", is_dir=0, size=str((1 << 63) - 1)
            ),
            v32_post_qmi_wlan0_stat_success(mode="40755", is_dir=1),
            v32_post_qmi_wlan0_stat_success(
                mode="100644", is_dir=0, is_reg=1
            ),
            v32_post_qmi_wlan0_stat_success(
                mode="60600", is_dir=0, is_block=1
            ),
            v32_post_qmi_wlan0_stat_success(mode="20600", is_dir=0),
            v32_post_qmi_wlan0_stat_success(mode="140777", is_dir=0),
        )
        for record in valid:
            with self.subTest(valid=record):
                self.assertTrue(
                    _v32_post_qmi_wlan0_optional_stat_valid(record)
                )

        canonical = V32_POST_QMI_WLAN0_STAT_SUCCESS
        invalid = (
            canonical.replace(b"mode=40755", b"mode=040755", 1),
            canonical.replace(b"mode=40755", b"mode=00", 1),
            canonical.replace(b"mode=40755", b"mode=8", 1),
            canonical.replace(b"mode=40755", b"mode=-1", 1),
            canonical.replace(b"mode=40755", b"mode=+1", 1),
            canonical.replace(b"mode=40755", b"mode=200000", 1),
            canonical.replace(b"dir=1", b"dir=0", 1),
            canonical.replace(b"dir=1", b"dir=2", 1),
            canonical.replace(b"reg=0", b"reg=1", 1),
            canonical.replace(b"blk=0", b"blk=1", 1),
            canonical.replace(b"size=0", b"size=00", 1),
            canonical.replace(b"size=0", b"size=-0", 1),
            canonical.replace(b"size=0", b"size=+1", 1),
            canonical.replace(
                b"size=0", b"size=" + str(1 << 63).encode(), 1
            ),
            canonical.replace(
                b"size=0", b"size=" + str(-(1 << 63) - 1).encode(), 1
            ),
            canonical.replace(
                b"wlan0_absent_after_qmi", b"wlan0_present_after_qmi", 1
            ),
            canonical.replace(b"/sys/class/net/wlan0", b"/sys/class/net/wlan1", 1),
            canonical + b" extra=1",
            b"EXPOSE payload event=payload_stat_failed "
            b"label=wlan0_absent_after_qmi errno=2 "
            b"path=/sys/class/net/wlan0",
            V26_INVALID_WLAN0_ABSENT + b" extra=1",
        )
        self.assertEqual(len(set(invalid)), len(invalid))
        for record in invalid:
            with self.subTest(invalid=record):
                self.assertFalse(
                    _v32_post_qmi_wlan0_optional_stat_valid(record)
                )

    def test_v32_both_optional_stat_branches_surface_all_held_invalid_rows(
        self,
    ) -> None:
        row_count = 0
        for strategy in IMS_WDS_SECOND_START_STRATEGIES:
            for row in v30_second_start_invalid_rows(strategy):
                row_count += 1
                source = v30_invalid_stream(strategy, row)
                boundary, reason, failed_check = row[:3]
                for branch, record in (
                    ("optional-marker", V26_INVALID_WLAN0_ABSENT),
                    ("stat-success", V32_POST_QMI_WLAN0_STAT_SUCCESS),
                ):
                    with self.subTest(
                        strategy=strategy,
                        row=row,
                        branch=branch,
                    ):
                        candidate = source.replace(
                            V26_INVALID_WLAN0_ABSENT, record, 1
                        )
                        self.assert_v32_second_start_invalid(
                            candidate,
                            strategy,
                            boundary,
                            reason,
                            failed_check,
                        )
                present = source.replace(
                    V26_INVALID_WLAN0_ABSENT,
                    V32_POST_QMI_WLAN0_STAT_SUCCESS,
                    1,
                )
                old = self.assert_v30_error(
                    present, strategy, ErrorCode.IMS_WDS_SECOND_START_ORDER
                )
                self.assertIs(type(old), ReduceError)
                self.assertFalse(hasattr(old, "detail"))
                self.assert_v31_second_start_order(
                    present,
                    strategy,
                    "invalid-tail",
                    "wlan0-absence",
                )
        self.assertEqual(row_count, 31)

    def test_v32_optional_stat_mutations_fail_closed_at_same_checkpoint(
        self,
    ) -> None:
        strategy = SEND_SECOND_SAME_OWNER_IMS_WDS_START_ONCE_STRATEGY
        row = next(
            row
            for row in v30_second_start_invalid_rows(strategy)
            if row[:3]
            == ("action-window", "start-rejected", "start-result")
        )
        source = v30_invalid_stream(strategy, row)
        canonical = V32_POST_QMI_WLAN0_STAT_SUCCESS
        mutations = (
            canonical.replace(b"mode=40755", b"mode=100755", 1),
            canonical.replace(b"dir=1", b"dir=0", 1),
            canonical.replace(b"size=0", b"size=9223372036854775808", 1),
            canonical.replace(b"label=", b"unexpected=", 1),
            canonical.replace(b" path=", b" extra=0 path=", 1),
            b"EXPOSE payload event=payload_stat_failed "
            b"label=wlan0_absent_after_qmi errno=2 "
            b"path=/sys/class/net/wlan0",
            b"EXPOSE payload event=payload_command_failed line=80 optional=1 "
            b"text=stat-optional wlan0_absent_after_qmi /sys/class/net/wlan0",
            b"",
        )
        for record in mutations:
            with self.subTest(record=record):
                damaged = source.replace(
                    V26_INVALID_WLAN0_ABSENT, record, 1
                )
                self.assert_v32_second_start_order(
                    damaged,
                    strategy,
                    "invalid-tail",
                    "wlan0-absence",
                )

        for record in (
            V26_INVALID_WLAN0_ABSENT,
            V32_POST_QMI_WLAN0_STAT_SUCCESS,
        ):
            with self.subTest(duplicate=record):
                duplicate = source.replace(
                    V26_INVALID_WLAN0_ABSENT,
                    record + b"\n" + record,
                    1,
                )
                self.assert_v32_second_start_order(
                    duplicate,
                    strategy,
                    "invalid-tail",
                    "payload-done",
                )

    def test_v32_success_output_and_prior_adapters_are_unchanged(self) -> None:
        for strategy in IMS_WDS_SECOND_START_STRATEGIES:
            for result, boundary, slot in (
                ("survived", "final-cutoff", 16),
                ("target-disconnected", "slot-start", 3),
                ("non-target", "slot-post-subslots", 2),
            ):
                with self.subTest(strategy=strategy, result=result):
                    source = v30_stream(
                        strategy,
                        result=result,
                        boundary=boundary,
                        slot=slot,
                    )
                    self.assertEqual(
                        reduced_v32(source, strategy),
                        reduced_v31(source, strategy),
                    )
                    self.assertEqual(
                        reduced_v31(source, strategy),
                        reduced_v30(source, strategy),
                    )

    def test_v32_cli_projection_arity_cross_version_and_no_raw(self) -> None:
        strategy = SEND_SECOND_SAME_OWNER_IMS_WDS_START_ONCE_STRATEGY
        argv = [
            sys.executable, "-B", "-I", "-S", str(REDUCER),
            V30_EXPERIMENT, RESERVE_NAS_TAIL_STRATEGY,
            RESERVE_LATE_IMS_RS_STRATEGY,
            CLOSE_NAS_OWNER_AT_CUTOFF_STRATEGY, strategy,
            V19_HOST_REDUCTION_CONTRACT,
            V30_CELLULAR_DONE_INVALID_PROJECTION,
            IMS_LINK_LIVENESS_PROJECTION,
            NAS_AUTO_REGISTER_ORDER_PROJECTION,
            STAGE0_PAYLOAD_COMPLETION_PROJECTION,
            NAS_OWNER_LIFETIME_PROJECTION,
            IMS_WDS_SECOND_START_PROJECTION,
            IMS_WDS_SECOND_START_ORDER_PROJECTION,
            POST_QMI_WLAN0_OPTIONAL_STAT_PROJECTION,
            NAS_AUTO_REGISTER_CONTINUITY_ORDER_PROJECTION,
            NAS_AUTO_REGISTER_VOICE_GATE_STATE_PROJECTION,
            POST_QMI_CELLULAR_FAILED_WAIT_TAIL_PROJECTION,
            IMS_WDS_SECOND_START_REJECTION_CLASS_PROJECTION,
        ]
        success = subprocess.run(
            argv, input=v30_stream(strategy), stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, check=False,
        )
        self.assertEqual(success.returncode, 0, success.stderr)
        self.assertEqual(success.stderr, b"")
        self.assertEqual(len(success.stdout.splitlines()), 132)

        missing = subprocess.run(
            argv[:-1], input=v30_stream(strategy), stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, check=False,
        )
        self.assertEqual(missing.returncode, 1)
        self.assertEqual(
            missing.stderr,
            b"native IMS diagnostic reduction failed code=experiment_contract\n",
        )
        for replacement in (
            "wrong-post-qmi-wlan0-optional-stat-projection",
            POST_QMI_WLAN0_OPTIONAL_STAT_PROJECTION,
        ):
            with self.subTest(replacement=replacement):
                wrong = subprocess.run(
                    [*argv[:-1], replacement],
                    input=v30_stream(strategy),
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    check=False,
                )
                self.assertEqual(wrong.returncode, 1)
                self.assertEqual(
                    wrong.stderr,
                    b"native IMS diagnostic reduction failed "
                    b"code=nas_primary_projection_invalid\n",
                )

        row = next(
            row
            for row in v30_second_start_invalid_rows(strategy)
            if row[:3]
            == ("action-window", "start-rejected", "start-result")
        )
        present = v36_invalid_stream(
            strategy,
            row,
            "canonical-no-effect",
            optional_stat=V32_POST_QMI_WLAN0_STAT_SUCCESS,
        )
        failed = subprocess.run(
            argv, input=present, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, check=False,
        )
        self.assertEqual(failed.returncode, 1)
        self.assertEqual(failed.stdout, b"")
        self.assertEqual(
            failed.stderr,
            b"native IMS diagnostic reduction failed "
            b"code=ims_wds_second_start_invalid boundary=action-window "
            b"reason=start-rejected failed_check=start-result "
            b"rejection_class=canonical-no-effect\n",
        )
        for private in (
            b"wlan0", b"payload_stat", b"mode", b"dir=", b"reg=",
            b"blk=", b"size=", b"path=", b"40755",
        ):
            self.assertNotIn(private, failed.stderr)

    def test_v31_cross_version_cli_projection_and_structured_stderr(self) -> None:
        for strategy in IMS_WDS_SECOND_START_STRATEGIES:
            self.assert_v30_error(
                v29_stream(CLOSE_NAS_OWNER_AT_CUTOFF_STRATEGY),
                strategy,
                ErrorCode.IMS_WDS_SECOND_START_ORDER,
            )
            with self.assertRaises(ReduceError):
                reduced_v29(
                    v30_stream(strategy), CLOSE_NAS_OWNER_AT_CUTOFF_STRATEGY
                )
            argv = [
                sys.executable, "-B", "-I", "-S", str(REDUCER),
                V30_EXPERIMENT, RESERVE_NAS_TAIL_STRATEGY,
                RESERVE_LATE_IMS_RS_STRATEGY,
                CLOSE_NAS_OWNER_AT_CUTOFF_STRATEGY, strategy,
                V19_HOST_REDUCTION_CONTRACT,
                V30_CELLULAR_DONE_INVALID_PROJECTION,
                IMS_LINK_LIVENESS_PROJECTION,
                NAS_AUTO_REGISTER_ORDER_PROJECTION,
                STAGE0_PAYLOAD_COMPLETION_PROJECTION,
                NAS_OWNER_LIFETIME_PROJECTION,
                IMS_WDS_SECOND_START_PROJECTION,
                IMS_WDS_SECOND_START_ORDER_PROJECTION,
                POST_QMI_WLAN0_OPTIONAL_STAT_PROJECTION,
                NAS_AUTO_REGISTER_CONTINUITY_ORDER_PROJECTION,
                NAS_AUTO_REGISTER_VOICE_GATE_STATE_PROJECTION,
                POST_QMI_CELLULAR_FAILED_WAIT_TAIL_PROJECTION,
                IMS_WDS_SECOND_START_REJECTION_CLASS_PROJECTION,
            ]
            success = subprocess.run(
                argv, input=v30_stream(strategy), stdout=subprocess.PIPE,
                stderr=subprocess.PIPE, check=False,
            )
            self.assertEqual(success.returncode, 0)
            self.assertEqual(success.stderr, b"")
            self.assertEqual(
                tuple(
                    line.split(b"=", 1)[0].decode("ascii")
                    for line in success.stdout.splitlines()
                ),
                V31_OUTPUT_ORDER,
            )
            missing = subprocess.run(
                argv[:-1], input=v30_stream(strategy), stdout=subprocess.PIPE,
                stderr=subprocess.PIPE, check=False,
            )
            self.assertEqual(missing.returncode, 1)
            self.assertEqual(
                missing.stderr,
                b"native IMS diagnostic reduction failed code=experiment_contract\n",
            )
            wrong = subprocess.run(
                [*argv[:-1], "wrong-second-start-order-projection"],
                input=v30_stream(strategy), stdout=subprocess.PIPE,
                stderr=subprocess.PIPE, check=False,
            )
            self.assertEqual(wrong.returncode, 1)
            self.assertEqual(
                wrong.stderr,
                b"native IMS diagnostic reduction failed "
                b"code=nas_primary_projection_invalid\n",
            )

        strategy = SEND_SECOND_SAME_OWNER_IMS_WDS_START_ONCE_STRATEGY
        row = next(
            row for row in v30_second_start_invalid_rows(strategy)
            if row[:3] == ("action-window", "start-rejected", "start-result")
        )
        argv = [
            sys.executable, "-B", "-I", "-S", str(REDUCER),
            V30_EXPERIMENT, RESERVE_NAS_TAIL_STRATEGY,
            RESERVE_LATE_IMS_RS_STRATEGY,
            CLOSE_NAS_OWNER_AT_CUTOFF_STRATEGY, strategy,
            V19_HOST_REDUCTION_CONTRACT,
            V30_CELLULAR_DONE_INVALID_PROJECTION,
            IMS_LINK_LIVENESS_PROJECTION,
            NAS_AUTO_REGISTER_ORDER_PROJECTION,
            STAGE0_PAYLOAD_COMPLETION_PROJECTION,
            NAS_OWNER_LIFETIME_PROJECTION,
            IMS_WDS_SECOND_START_PROJECTION,
            IMS_WDS_SECOND_START_ORDER_PROJECTION,
            POST_QMI_WLAN0_OPTIONAL_STAT_PROJECTION,
            NAS_AUTO_REGISTER_CONTINUITY_ORDER_PROJECTION,
            NAS_AUTO_REGISTER_VOICE_GATE_STATE_PROJECTION,
            POST_QMI_CELLULAR_FAILED_WAIT_TAIL_PROJECTION,
            IMS_WDS_SECOND_START_REJECTION_CLASS_PROJECTION,
        ]
        failed = subprocess.run(
            argv,
            input=v36_invalid_stream(
                strategy, row, "canonical-no-effect"
            ),
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False,
        )
        self.assertEqual(failed.returncode, 1)
        self.assertEqual(failed.stdout, b"")
        self.assertEqual(
            failed.stderr,
            b"native IMS diagnostic reduction failed "
            b"code=ims_wds_second_start_invalid boundary=action-window "
            b"reason=start-rejected failed_check=start-result "
            b"rejection_class=canonical-no-effect\n",
        )
        for private in (
            b"46000", b"100", b"900", b"1000", b"handle", b"qmi",
            b"status=", b"accepted", b"transaction", b"packet", b"errno",
        ):
            self.assertNotIn(private, failed.stderr)

        terminal = v30_ims_wds_second_start_terminal(strategy)
        order_source = v30_stream(strategy).replace(
            terminal + b"\n", b"", 1
        )
        order_failed = subprocess.run(
            argv,
            input=order_source,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        self.assertEqual(order_failed.returncode, 1)
        self.assertEqual(order_failed.stdout, b"")
        self.assertEqual(
            order_failed.stderr,
            b"native IMS diagnostic reduction failed "
            b"code=ims_wds_second_start_order "
            b"checkpoint=action-await "
            b"subordinate_code=unexpected-parent-record\n",
        )
        for private in (
            b"46000", b"100", b"900", b"1000", b"handle", b"raw=",
            b"status=", b"accepted=", b"transaction=", b"packet=",
            b"errno=", b"pid=", b"timestamp=",
        ):
            self.assertNotIn(private, order_failed.stderr)

    def test_v33_closed_continuity_order_map_ast_public_and_ref(self) -> None:
        direct = (
            "continuity-terminal-position",
            "continuity-terminal-wds-required",
            "continuity-invalid-position-or-final-record",
            "continuity-invalid-final-relation",
            "voice-gate-to-continuity-entry",
            "cutoff-to-voice-gate",
            "final-wds-to-final-invalid",
            "voice-gate-state",
            "continuity-entry-state",
            "final-wds-state",
            "final-invalid-duplicate",
            "final-invalid-translation",
            "continuity-terminal-state",
            "continuity-terminal-final-kind",
            "continuity-terminal-final-invalid-required",
            "continuity-terminal-final-invalid-relation",
            "continuity-invalid-state",
            "continuity-invalid-private-start",
            "continuity-invalid-private-unexpected-success",
            "payload-done-state",
            "finish-observed-unexpected-success",
        )
        private_domain = tuple(
            code
            for code in V27_PRIVATE_ADAPTER_SUBORDINATE_CODES
            if code
            not in {
                ErrorCode.IMSA_FINAL_OBSERVATION_INVALID,
                ErrorCode.IMS_WDS_CONTINUITY_INVALID,
            }
        )
        observed_domain = tuple(
            code
            for code in V27_PRIVATE_ADAPTER_SUBORDINATE_CODES
            if code != ErrorCode.IMS_WDS_CONTINUITY_INVALID
        )
        expected_domains = {
            checkpoint: (ErrorCode.NAS_AUTO_REGISTER_CONTINUITY_ORDER,)
            for checkpoint in direct
        }
        expected_domains.update(
            {
                "continuity-invalid-private-core": private_domain,
                "finish-actual-core": V27_PRIVATE_ADAPTER_SUBORDINATE_CODES,
                "finish-observed-core": observed_domain,
                "finish-synthetic-core": V27_PRIVATE_ADAPTER_SUBORDINATE_CODES,
            }
        )
        expected_order = (
            "continuity-terminal-position",
            "continuity-terminal-wds-required",
            "continuity-invalid-position-or-final-record",
            "continuity-invalid-final-relation",
            "voice-gate-to-continuity-entry",
            "cutoff-to-voice-gate",
            "final-wds-to-final-invalid",
            "voice-gate-state",
            "continuity-entry-state",
            "final-wds-state",
            "final-invalid-duplicate",
            "final-invalid-translation",
            "continuity-terminal-state",
            "continuity-terminal-final-kind",
            "continuity-terminal-final-invalid-required",
            "continuity-terminal-final-invalid-relation",
            "continuity-invalid-state",
            "continuity-invalid-private-start",
            "continuity-invalid-private-core",
            "continuity-invalid-private-unexpected-success",
            "payload-done-state",
            "finish-actual-core",
            "finish-observed-core",
            "finish-observed-unexpected-success",
            "finish-synthetic-core",
        )
        expected = tuple(
            (checkpoint, expected_domains[checkpoint])
            for checkpoint in expected_order
        )
        self.assertEqual(len(V27_PRIVATE_ADAPTER_SUBORDINATE_CODES), 63)
        self.assertEqual(len(private_domain), 61)
        self.assertEqual(len(observed_domain), 62)
        self.assertEqual(
            V33_NAS_AUTO_REGISTER_CONTINUITY_ORDER_SUBORDINATE_ALLOWLIST,
            expected,
        )
        pairs = {
            (checkpoint, code)
            for checkpoint, codes in expected
            for code in codes
        }
        self.assertEqual(len(expected), 25)
        self.assertEqual(len(pairs), 270)
        self.assertEqual(len(direct), 21)
        excluded = {
            (
                "continuity-invalid-private-core",
                ErrorCode.IMSA_FINAL_OBSERVATION_INVALID,
            ),
            (
                "continuity-invalid-private-core",
                ErrorCode.IMS_WDS_CONTINUITY_INVALID,
            ),
            (
                "finish-observed-core",
                ErrorCode.IMS_WDS_CONTINUITY_INVALID,
            ),
        }
        self.assertTrue(excluded.isdisjoint(pairs))
        caught_checkpoints = {
            "continuity-invalid-private-core",
            "finish-actual-core",
            "finish-observed-core",
            "finish-synthetic-core",
        }
        full_cartesian = {
            (checkpoint, code)
            for checkpoint in caught_checkpoints
            for code in V27_PRIVATE_ADAPTER_SUBORDINATE_CODES
        }
        self.assertEqual(full_cartesian - pairs, excluded)
        self.assertEqual(
            V33_NAS_AUTO_REGISTER_CONTINUITY_ORDER_DETAIL_FIELDS,
            ("checkpoint", "subordinate_code"),
        )
        self.assertEqual(
            NAS_AUTO_REGISTER_CONTINUITY_ORDER_PROJECTION,
            "closed-checkpoint-subordinate-error-code-no-raw-v1",
        )
        self.assertEqual(V33_OUTPUT_ORDER, V32_OUTPUT_ORDER)
        self.assertEqual(len(V33_OUTPUT_ORDER), 132)
        self.assertIn(
            ErrorCode.NAS_AUTO_REGISTER_CONTINUITY_ORDER,
            PUBLIC_V32_CODE_ONLY_ERROR_CODES,
        )
        self.assertNotIn(
            ErrorCode.NAS_AUTO_REGISTER_CONTINUITY_ORDER,
            PUBLIC_V33_CODE_ONLY_ERROR_CODES,
        )
        self.assertIn(
            ErrorCode.NAS_AUTO_REGISTER_CONTINUITY_ORDER,
            PUBLIC_V33_STRUCTURED_ERROR_CODES,
        )
        self.assertEqual(
            PUBLIC_V33_STRUCTURED_ERROR_CODES
            - PUBLIC_V32_STRUCTURED_ERROR_CODES,
            {ErrorCode.NAS_AUTO_REGISTER_CONTINUITY_ORDER},
        )

        reducer_text = REDUCER.read_text(encoding="utf-8")
        anchor = (
            "v33-closed-nas-auto-register-continuity-order-"
            "checkpoint-projection"
        )
        self.assertEqual(reducer_text.count(f"@ref LLP 0157#{anchor}"), 1)
        self.assertIn(
            "##### v33 closed NAS auto-register continuity-order "
            "checkpoint projection",
            LLP_0157.read_text(encoding="utf-8"),
        )
        tree = ast.parse(reducer_text)
        helper_rows: list[tuple[int, str, ast.Call]] = []
        for node in ast.walk(tree):
            if not (
                isinstance(node, ast.Raise)
                and isinstance(node.exc, ast.Call)
                and isinstance(node.exc.func, ast.Name)
                and node.exc.func.id
                == "_nas_auto_register_continuity_order_error"
            ):
                continue
            self.assertIn(len(node.exc.args), {2, 3})
            self.assertIsInstance(node.exc.args[0], ast.Name)
            self.assertEqual(
                node.exc.args[0].id,
                "nas_auto_register_continuity_order_projection",
            )
            self.assertIsInstance(node.exc.args[1], ast.Constant)
            checkpoint = node.exc.args[1].value
            helper_rows.append((node.lineno, checkpoint, node.exc))
        helper_rows.sort()
        helper_raises = {
            checkpoint: call for _, checkpoint, call in helper_rows
        }
        self.assertEqual(len(helper_raises), len(helper_rows))
        self.assertEqual(
            tuple(checkpoint for _, checkpoint, _ in helper_rows),
            expected_order,
        )
        self.assertEqual(len(helper_raises), 25)
        for checkpoint, call in helper_raises.items():
            if checkpoint in caught_checkpoints:
                self.assertEqual(len(call.args), 3)
                self.assertEqual(ast.unparse(call.args[2]), "error.code")
            else:
                self.assertEqual(len(call.args), 2)
        for node in ast.walk(tree):
            if isinstance(node, ast.Raise) and node.exc is not None:
                self.assertNotEqual(
                    ast.unparse(node.exc),
                    "ReduceError(ErrorCode.NAS_AUTO_REGISTER_CONTINUITY_ORDER)",
                )

        for checkpoint, subordinate_code in sorted(
            pairs, key=lambda pair: (pair[0], pair[1].value)
        ):
            with self.subTest(
                checkpoint=checkpoint,
                subordinate_code=subordinate_code.value,
            ):
                error = NasAutoRegisterContinuityOrderError(
                    checkpoint, subordinate_code
                )
                self.assertEqual(
                    error.detail,
                    f"checkpoint={checkpoint} "
                    f"subordinate_code={subordinate_code.value}",
                )
                self.assertEqual(
                    error.code,
                    ErrorCode.NAS_AUTO_REGISTER_CONTINUITY_ORDER,
                )
                old = _nas_auto_register_continuity_order_error(
                    None, checkpoint, subordinate_code
                )
                self.assertIs(type(old), ReduceError)
                self.assertFalse(hasattr(old, "detail"))
                new = _nas_auto_register_continuity_order_error(
                    NAS_AUTO_REGISTER_CONTINUITY_ORDER_PROJECTION,
                    checkpoint,
                    subordinate_code,
                )
                self.assertIsInstance(
                    new, NasAutoRegisterContinuityOrderError
                )
        for checkpoint, code in excluded:
            with self.subTest(excluded=(checkpoint, code.value)):
                with self.assertRaises(TypeError):
                    NasAutoRegisterContinuityOrderError(checkpoint, code)
        with self.assertRaises(TypeError):
            NasAutoRegisterContinuityOrderError(
                "private-checkpoint", ErrorCode.MODE_CONTRACT
            )
        with self.assertRaises(TypeError):
            NasAutoRegisterContinuityOrderError(
                "continuity-terminal-position", ErrorCode.MODE_CONTRACT
            )
        internal = _nas_auto_register_continuity_order_error(
            "wrong-projection",
            "continuity-terminal-position",
        )
        self.assertEqual(internal.code, ErrorCode.INTERNAL)

    def test_v33_direct_checkpoint_runtime_and_v32_bare(self) -> None:
        import tools.rung17b.reduce_nclear_native_ims as reducer_module

        strategy = SEND_SECOND_SAME_OWNER_IMS_WDS_START_ONCE_STRATEGY
        base = v30_stream(strategy)
        base_lines = base.splitlines()
        gate = V27_SUCCESS_VOICE_DIAL_GATE
        entry = next(
            line
            for line in base_lines
            if line.startswith(b"nas_auto_register_continuity phase=entry ")
        )
        final_terminal = next(
            line
            for line in base_lines
            if line.startswith(b"ims_final_observation phase=terminal ")
        )
        continuity_terminal = next(
            line
            for line in base_lines
            if line.startswith(
                b"nas_auto_register_continuity phase=terminal "
            )
        )
        early_anchor = base_lines[1]

        semantic = v30_stream(
            strategy,
            result="target-disconnected",
            boundary="slot-start",
            slot=3,
        )
        semantic_lines = semantic.splitlines()
        semantic_wds = next(
            line
            for line in semantic_lines
            if line.startswith(
                b"ims_wds result=connection-continuity-invalid "
                b"phase=final-observation "
            )
        )
        semantic_invalid = next(
            line
            for line in semantic_lines
            if line.startswith(b"ims_final_observation phase=invalid ")
        )
        semantic_terminal = next(
            line
            for line in semantic_lines
            if line.startswith(
                b"nas_auto_register_continuity phase=terminal "
            )
        )

        infrastructure = with_v30_successful_second_start(
            v29_continuity_invalid_release_success_stream(
                CLOSE_NAS_OWNER_AT_CUTOFF_STRATEGY
            ),
            strategy,
        )
        infrastructure_lines = infrastructure.splitlines()
        infrastructure_invalid = next(
            line
            for line in infrastructure_lines
            if line.startswith(b"ims_final_observation phase=invalid ")
        )
        infrastructure_terminal = next(
            line
            for line in infrastructure_lines
            if line.startswith(b"nas_auto_register_continuity phase=invalid ")
        )
        cases = (
            (
                "continuity-terminal-position",
                semantic.replace(
                    semantic_terminal,
                    semantic_terminal.replace(
                        b"final_wds_drains=6", b"final_wds_drains=7", 1
                    ),
                    1,
                ),
            ),
            (
                "continuity-terminal-wds-required",
                semantic.replace(semantic_wds + b"\n", b"", 1),
            ),
            (
                "continuity-invalid-position-or-final-record",
                infrastructure.replace(
                    infrastructure_terminal,
                    infrastructure_terminal.replace(
                        b"boundary=final-entry",
                        b"boundary=slot-post-subslots",
                        1,
                    ),
                    1,
                ),
            ),
            (
                "continuity-invalid-final-relation",
                infrastructure.replace(
                    infrastructure_invalid,
                    infrastructure_invalid.replace(
                        b"slots_completed=0", b"slots_completed=1", 1
                    ),
                    1,
                ),
            ),
            (
                "voice-gate-to-continuity-entry",
                base.replace(gate + b"\n", (gate + b"\n") * 2, 1),
            ),
            (
                "cutoff-to-voice-gate",
                base.replace(gate + b"\n", b"", 1),
            ),
            (
                "final-wds-to-final-invalid",
                semantic.replace(
                    semantic_wds + b"\n", (semantic_wds + b"\n") * 2, 1
                ),
            ),
            (
                "voice-gate-state",
                base.replace(
                    early_anchor + b"\n",
                    early_anchor + b"\n" + gate + b"\n",
                    1,
                ),
            ),
            (
                "continuity-entry-state",
                base.replace(entry + b"\n", (entry + b"\n") * 2, 1),
            ),
            (
                "final-wds-state",
                infrastructure.replace(
                    infrastructure_invalid + b"\n",
                    infrastructure_invalid + b"\n" + semantic_wds + b"\n",
                    1,
                ),
            ),
            (
                "final-invalid-duplicate",
                semantic.replace(
                    semantic_invalid + b"\n",
                    (semantic_invalid + b"\n") * 2,
                    1,
                ),
            ),
            (
                "continuity-terminal-state",
                base.replace(
                    continuity_terminal,
                    continuity_terminal.replace(
                        b"strategy=reserve-nas-tail-24",
                        b"strategy=poll-nas-tail-24",
                        1,
                    ),
                    1,
                ),
            ),
            (
                "continuity-terminal-final-kind",
                base.replace(final_terminal + b"\n", b"", 1),
            ),
            (
                "continuity-terminal-final-invalid-relation",
                semantic.replace(
                    semantic_invalid,
                    semantic_invalid.replace(
                        b"reason=wds-continuity", b"reason=wds-drain", 1
                    ),
                    1,
                ),
            ),
            (
                "continuity-invalid-state",
                infrastructure.replace(
                    infrastructure_terminal,
                    infrastructure_terminal.replace(
                        b"strategy=reserve-nas-tail-24",
                        b"strategy=poll-nas-tail-24",
                        1,
                    ),
                    1,
                ),
            ),
            (
                "payload-done-state",
                base.replace(
                    early_anchor + b"\n",
                    early_anchor + b"\n" + V19_PAYLOAD_DONE + b"\n",
                    1,
                ),
            ),
        )
        self.assertEqual(len(cases), 16)
        for checkpoint, damaged in cases:
            with self.subTest(checkpoint=checkpoint):
                self.assert_v33_continuity_order(
                    damaged, strategy, checkpoint
                )
                old = self.assert_v32_error(
                    damaged,
                    strategy,
                    ErrorCode.NAS_AUTO_REGISTER_CONTINUITY_ORDER,
                )
                self.assertIs(type(old), ReduceError)
                self.assertFalse(hasattr(old, "detail"))

        original_translate = reducer_module._translate_v17_final_record

        def unmatched_invalid(
            body: bytes, *args: object, **kwargs: object
        ) -> tuple[bytes, None] | object:
            if body.startswith(b"ims_final_observation phase=invalid "):
                return b"not-a-final-invalid\n", None
            return original_translate(body, *args, **kwargs)

        for reducer, expected_type in (
            (self.assert_v33_continuity_order, NasAutoRegisterContinuityOrderError),
            (None, ReduceError),
        ):
            with self.subTest(
                checkpoint="final-invalid-translation",
                adapter="v33" if reducer is not None else "v32",
            ):
                with patch.object(
                    reducer_module,
                    "_translate_v17_final_record",
                    side_effect=unmatched_invalid,
                ):
                    if reducer is not None:
                        error = reducer(
                            infrastructure,
                            strategy,
                            "final-invalid-translation",
                        )
                    else:
                        error = self.assert_v32_error(
                            infrastructure,
                            strategy,
                            ErrorCode.NAS_AUTO_REGISTER_CONTINUITY_ORDER,
                        )
                self.assertIs(type(error), expected_type)

        original_core = reducer_module._reduce_v18_stream

        def unexpected_private_success(
            *args: object, **kwargs: object
        ) -> bytes:
            if kwargs.get("allow_v19_combined_final_wds_drain"):
                return b""
            return original_core(*args, **kwargs)

        for projection, expected_type in (
            (
                NAS_AUTO_REGISTER_CONTINUITY_ORDER_PROJECTION,
                NasAutoRegisterContinuityOrderError,
            ),
            (None, ReduceError),
        ):
            with self.subTest(
                checkpoint="continuity-invalid-private-unexpected-success",
                projection=projection,
            ):
                with patch.object(
                    reducer_module,
                    "_reduce_v18_stream",
                    side_effect=unexpected_private_success,
                ):
                    if projection is not None:
                        error = self.assert_v33_continuity_order(
                            infrastructure,
                            strategy,
                            "continuity-invalid-private-unexpected-success",
                        )
                    else:
                        error = self.assert_v32_error(
                            infrastructure,
                            strategy,
                            ErrorCode.NAS_AUTO_REGISTER_CONTINUITY_ORDER,
                        )
                self.assertIs(type(error), expected_type)

        prepare_args = (
            RESERVE_NAS_TAIL_STRATEGY,
            RESERVE_LATE_IMS_RS_STRATEGY,
            NAS_AUTO_REGISTER_ORDER_PROJECTION,
            STAGE0_PAYLOAD_COMPLETION_PROJECTION,
            CLOSE_NAS_OWNER_AT_CUTOFF_STRATEGY,
            NAS_OWNER_LIFETIME_PROJECTION,
            strategy,
            IMS_WDS_SECOND_START_PROJECTION,
            IMS_WDS_SECOND_START_ORDER_PROJECTION,
            POST_QMI_WLAN0_OPTIONAL_STAT_PROJECTION,
            NAS_AUTO_REGISTER_CONTINUITY_ORDER_PROJECTION,
        )
        prepared = reducer_module._prepare_v19_stream(
            BytesIO(semantic), *prepare_args
        )

        def clone_prepared() -> tuple[object, ...]:
            actual, synthetic, projection, continuity = prepared
            return (
                BytesIO(actual.getvalue()),
                BytesIO(synthetic.getvalue()) if synthetic is not None else None,
                dict(projection),
                dict(continuity),
            )

        for projection, expected_type in (
            (
                NAS_AUTO_REGISTER_CONTINUITY_ORDER_PROJECTION,
                NasAutoRegisterContinuityOrderError,
            ),
            (None, ReduceError),
        ):
            with self.subTest(
                checkpoint="finish-observed-unexpected-success",
                projection=projection,
            ):
                with patch.object(
                    reducer_module, "_reduce_v18_stream", return_value=b""
                ):
                    with self.assertRaises(ReduceError) as raised:
                        reducer_module._finish_v19_projection(
                            *clone_prepared(), V33_OUTPUT_ORDER, projection
                        )
                self.assertIs(type(raised.exception), expected_type)
                if projection is not None:
                    self.assertEqual(
                        raised.exception.detail,
                        "checkpoint=finish-observed-unexpected-success "
                        "subordinate_code=nas_auto_register_continuity_order",
                    )

        # These two retained defensive sites are invariant-unreachable in the
        # source FSM.  Prove the first predicate has no Boolean witness; the
        # second follows the unconditional entry assignment, then exercise
        # both closed pairs through the same public constructor/helper gate.
        witnesses = []
        for survived in (False, True):
            for final_terminal_seen in (False, True):
                for final_invalid_seen in (False, True):
                    prior_guard = (
                        survived != final_terminal_seen
                        or survived == final_invalid_seen
                    )
                    if (
                        not prior_guard
                        and not survived
                        and not final_invalid_seen
                    ):
                        witnesses.append(
                            (
                                survived,
                                final_terminal_seen,
                                final_invalid_seen,
                            )
                        )
        self.assertEqual(witnesses, [])
        prepare_text = REDUCER.read_text(encoding="utf-8")
        entry_assignment = (
            '            continuity_state = "active"\n'
            "            private_final_start = len(transformed)\n"
        )
        self.assertEqual(prepare_text.count('continuity_state = "active"'), 1)
        self.assertEqual(
            prepare_text.count("private_final_start = len(transformed)"), 1
        )
        self.assertEqual(prepare_text.count(entry_assignment), 1)
        self.assertLess(
            prepare_text.index(entry_assignment),
            prepare_text.rindex('"continuity-invalid-state"'),
        )
        self.assertLess(
            prepare_text.rindex('"continuity-invalid-state"'),
            prepare_text.rindex('"continuity-invalid-private-start"'),
        )
        self.assertEqual(
            prepare_text.count(
                '                continuity_state != "active"\n'
                '                or match.group(1).decode("ascii") '
                '!= nas_strategy\n'
                "                or not final_invalid_seen\n"
            ),
            1,
        )
        for checkpoint in (
            "continuity-terminal-final-invalid-required",
            "continuity-invalid-private-start",
        ):
            with self.subTest(invariant_unreachable=checkpoint):
                projected = _nas_auto_register_continuity_order_error(
                    NAS_AUTO_REGISTER_CONTINUITY_ORDER_PROJECTION,
                    checkpoint,
                )
                self.assertIsInstance(
                    projected, NasAutoRegisterContinuityOrderError
                )
                old = _nas_auto_register_continuity_order_error(
                    None, checkpoint
                )
                self.assertIs(type(old), ReduceError)

    def test_v33_mapped_caught_domains_runtime_and_exclusions(self) -> None:
        import tools.rung17b.reduce_nclear_native_ims as reducer_module

        strategy = SEND_SECOND_SAME_OWNER_IMS_WDS_START_ONCE_STRATEGY
        domains = dict(
            V33_NAS_AUTO_REGISTER_CONTINUITY_ORDER_SUBORDINATE_ALLOWLIST
        )
        infrastructure = with_v30_successful_second_start(
            v29_continuity_invalid_release_success_stream(
                CLOSE_NAS_OWNER_AT_CUTOFF_STRATEGY
            ),
            strategy,
        )
        original_core = reducer_module._reduce_v18_stream

        for code in domains["continuity-invalid-private-core"]:
            def private_failure(
                *args: object,
                _code: ErrorCode = code,
                **kwargs: object,
            ) -> bytes:
                if kwargs.get("allow_v19_combined_final_wds_drain"):
                    raise ReduceError(_code)
                return original_core(*args, **kwargs)

            with self.subTest(
                checkpoint="continuity-invalid-private-core",
                code=code.value,
            ):
                with patch.object(
                    reducer_module,
                    "_reduce_v18_stream",
                    side_effect=private_failure,
                ):
                    self.assert_v33_continuity_order(
                        infrastructure,
                        strategy,
                        "continuity-invalid-private-core",
                        code,
                    )
                with patch.object(
                    reducer_module,
                    "_reduce_v18_stream",
                    side_effect=private_failure,
                ):
                    old = self.assert_v32_error(
                        infrastructure,
                        strategy,
                        ErrorCode.NAS_AUTO_REGISTER_CONTINUITY_ORDER,
                    )
                self.assertIs(type(old), ReduceError)
                self.assertFalse(hasattr(old, "detail"))

        prepare_args = (
            RESERVE_NAS_TAIL_STRATEGY,
            RESERVE_LATE_IMS_RS_STRATEGY,
            NAS_AUTO_REGISTER_ORDER_PROJECTION,
            STAGE0_PAYLOAD_COMPLETION_PROJECTION,
            CLOSE_NAS_OWNER_AT_CUTOFF_STRATEGY,
            NAS_OWNER_LIFETIME_PROJECTION,
            strategy,
            IMS_WDS_SECOND_START_PROJECTION,
            IMS_WDS_SECOND_START_ORDER_PROJECTION,
            POST_QMI_WLAN0_OPTIONAL_STAT_PROJECTION,
            NAS_AUTO_REGISTER_CONTINUITY_ORDER_PROJECTION,
        )
        survived = reducer_module._prepare_v19_stream(
            BytesIO(v30_stream(strategy)), *prepare_args
        )
        semantic = reducer_module._prepare_v19_stream(
            BytesIO(
                v30_stream(
                    strategy,
                    result="target-disconnected",
                    boundary="slot-start",
                    slot=3,
                )
            ),
            *prepare_args,
        )

        def clone_prepared(prepared: tuple[object, ...]) -> tuple[object, ...]:
            actual, synthetic, projection, continuity = prepared
            return (
                BytesIO(actual.getvalue()),
                BytesIO(synthetic.getvalue()) if synthetic is not None else None,
                dict(projection),
                dict(continuity),
            )

        for checkpoint, prepared in (
            ("finish-actual-core", survived),
            ("finish-observed-core", semantic),
        ):
            for code in domains[checkpoint]:
                with self.subTest(checkpoint=checkpoint, code=code.value):
                    with patch.object(
                        reducer_module,
                        "_reduce_v18_stream",
                        side_effect=ReduceError(code),
                    ):
                        with self.assertRaises(ReduceError) as raised:
                            reducer_module._finish_v19_projection(
                                *clone_prepared(prepared),
                                V33_OUTPUT_ORDER,
                                NAS_AUTO_REGISTER_CONTINUITY_ORDER_PROJECTION,
                            )
                    self.assertIsInstance(
                        raised.exception,
                        NasAutoRegisterContinuityOrderError,
                    )
                    self.assertEqual(
                        raised.exception.detail,
                        f"checkpoint={checkpoint} "
                        f"subordinate_code={code.value}",
                    )
                    with patch.object(
                        reducer_module,
                        "_reduce_v18_stream",
                        side_effect=ReduceError(code),
                    ):
                        with self.assertRaises(ReduceError) as old_raised:
                            reducer_module._finish_v19_projection(
                                *clone_prepared(prepared),
                                V32_OUTPUT_ORDER,
                                None,
                            )
                    self.assertIs(type(old_raised.exception), ReduceError)
                    self.assertFalse(hasattr(old_raised.exception, "detail"))

        for code in domains["finish-synthetic-core"]:
            for projection, expected_type in (
                (
                    NAS_AUTO_REGISTER_CONTINUITY_ORDER_PROJECTION,
                    NasAutoRegisterContinuityOrderError,
                ),
                (None, ReduceError),
            ):
                calls = 0

                def synthetic_failure(
                    *args: object,
                    _code: ErrorCode = code,
                    **kwargs: object,
                ) -> bytes:
                    nonlocal calls
                    calls += 1
                    if calls == 1:
                        return original_core(*args, **kwargs)
                    raise ReduceError(_code)

                with self.subTest(
                    checkpoint="finish-synthetic-core",
                    code=code.value,
                    projection=projection,
                ):
                    with patch.object(
                        reducer_module,
                        "_reduce_v18_stream",
                        side_effect=synthetic_failure,
                    ):
                        with self.assertRaises(ReduceError) as raised:
                            reducer_module._finish_v19_projection(
                                *clone_prepared(semantic),
                                V33_OUTPUT_ORDER,
                                projection,
                            )
                    self.assertEqual(calls, 2)
                    self.assertIs(type(raised.exception), expected_type)
                    if projection is not None:
                        self.assertEqual(
                            raised.exception.detail,
                            "checkpoint=finish-synthetic-core "
                            f"subordinate_code={code.value}",
                        )
                    else:
                        self.assertFalse(
                            hasattr(raised.exception, "detail")
                        )

        # Source-class exceptions excluded by the non-Cartesian caught domains
        # retain their existing structured precedence rather than being
        # relabelled as continuity order.
        def closed_continuity_error() -> ContinuityError:
            return ContinuityError(
                "final-observation",
                -1,
                "entry",
                "connected",
                0,
                0,
                0,
                1,
                0,
                1,
                "none",
                "absent",
                "absent",
                "absent",
                "absent",
                (0, 0, 0, 0, 0, 0, 0, 0, 0),
            )

        def closed_final_error() -> FinalObservationError:
            return FinalObservationError(
                QUIET_STRATEGY,
                -1,
                "entry",
                "clock",
                "internal-contract",
                1,
                0,
                0,
                0,
                0,
                8,
                "absent",
            )

        for label, factory, expected_code in (
            (
                "continuity",
                closed_continuity_error,
                ErrorCode.IMS_WDS_CONTINUITY_INVALID,
            ),
            (
                "final-observation",
                closed_final_error,
                ErrorCode.IMSA_FINAL_OBSERVATION_INVALID,
            ),
        ):
            def excluded_private_failure(
                *args: object,
                **kwargs: object,
            ) -> bytes:
                if kwargs.get("allow_v19_combined_final_wds_drain"):
                    raise factory()
                return original_core(*args, **kwargs)

            with self.subTest(private_excluded=label):
                with patch.object(
                    reducer_module,
                    "_reduce_v18_stream",
                    side_effect=excluded_private_failure,
                ):
                    excluded_error = self.assert_v33_error(
                        infrastructure,
                        strategy,
                        ErrorCode.NAS_AUTO_REGISTER_CONTINUITY_INVALID,
                    )
                self.assertIsInstance(excluded_error, V19ProjectionError)
                self.assertNotIsInstance(
                    excluded_error, NasAutoRegisterContinuityOrderError
                )
                self.assertNotIn(expected_code.value, excluded_error.detail)

        error = self.assert_v33_error(
            infrastructure,
            strategy,
            ErrorCode.NAS_AUTO_REGISTER_CONTINUITY_INVALID,
        )
        self.assertIsInstance(error, V19ProjectionError)
        self.assertNotIsInstance(error, NasAutoRegisterContinuityOrderError)

        for projection in (
            NAS_AUTO_REGISTER_CONTINUITY_ORDER_PROJECTION,
            None,
        ):
            calls = 0

            def observed_continuity_then_synthetic(
                *args: object, **kwargs: object
            ) -> bytes:
                nonlocal calls
                calls += 1
                if calls == 1:
                    raise closed_continuity_error()
                return original_core(*args, **kwargs)

            with self.subTest(finish_observed_excluded=projection):
                with patch.object(
                    reducer_module,
                    "_reduce_v18_stream",
                    side_effect=observed_continuity_then_synthetic,
                ):
                    output = reducer_module._finish_v19_projection(
                        *clone_prepared(semantic),
                        V33_OUTPUT_ORDER,
                        projection,
                    )
                self.assertEqual(calls, 2)
                self.assertEqual(len(output.splitlines()), 132)
        self.assertEqual(
            reduced_v33(
                v30_stream(
                    strategy,
                    result="target-disconnected",
                    boundary="slot-start",
                    slot=3,
                ),
                strategy,
            ),
            reduced_v32(
                v30_stream(
                    strategy,
                    result="target-disconnected",
                    boundary="slot-start",
                    slot=3,
                ),
                strategy,
            ),
        )

    def test_v33_success_output_and_prior_adapters_are_unchanged(self) -> None:
        for strategy in IMS_WDS_SECOND_START_STRATEGIES:
            for result, boundary, slot in (
                ("survived", "final-cutoff", 16),
                ("target-disconnected", "slot-start", 3),
                ("non-target", "slot-post-subslots", 2),
            ):
                with self.subTest(strategy=strategy, result=result):
                    source = v30_stream(
                        strategy,
                        result=result,
                        boundary=boundary,
                        slot=slot,
                    )
                    self.assertEqual(
                        reduced_v33(source, strategy),
                        reduced_v32(source, strategy),
                    )
                    self.assertEqual(
                        tuple(reduced_v33(source, strategy)),
                        V33_OUTPUT_ORDER,
                    )
                    self.assertEqual(len(reduced_v33(source, strategy)), 132)

    def test_v34_closed_voice_gate_map_public_and_ref(self) -> None:
        outer_pairs = tuple(
            (checkpoint, subordinate_code)
            for checkpoint, subordinate_codes
            in V33_NAS_AUTO_REGISTER_CONTINUITY_ORDER_SUBORDINATE_ALLOWLIST
            for subordinate_code in subordinate_codes
        )
        expected = tuple(
            (checkpoint, subordinate_code, failed_check)
            for checkpoint, subordinate_code in outer_pairs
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
        self.assertEqual(len(outer_pairs), 270)
        self.assertEqual(len(set(outer_pairs)), 270)
        self.assertEqual(
            V34_VOICE_GATE_STATE_FAILED_CHECKS,
            (
                "gate-record-exact",
                "gate-required",
                "gate-not-seen",
                "gate-not-pending",
                "action-cutoff",
                "continuity-before-entry",
            ),
        )
        self.assertEqual(
            V34_NAS_AUTO_REGISTER_CONTINUITY_ORDER_DETAIL_ALLOWLIST,
            expected,
        )
        self.assertEqual(len(expected), 275)
        self.assertEqual(len(set(expected)), 275)
        self.assertEqual(
            sum(row[2] == "not-applicable" for row in expected),
            269,
        )
        self.assertEqual(
            tuple(
                failed_check
                for checkpoint, subordinate_code, failed_check in expected
                if checkpoint == "voice-gate-state"
                and subordinate_code
                == ErrorCode.NAS_AUTO_REGISTER_CONTINUITY_ORDER
            ),
            V34_VOICE_GATE_STATE_FAILED_CHECKS,
        )
        self.assertEqual(
            V34_NAS_AUTO_REGISTER_CONTINUITY_ORDER_DETAIL_FIELDS,
            ("checkpoint", "subordinate_code", "failed_check"),
        )
        self.assertEqual(
            NAS_AUTO_REGISTER_VOICE_GATE_STATE_PROJECTION,
            "closed-checkpoint-subordinate-error-code-source-ordered-"
            "first-failed-check-no-raw-v1",
        )
        self.assertEqual(V34_OUTPUT_ORDER, V33_OUTPUT_ORDER)
        self.assertEqual(len(V34_OUTPUT_ORDER), 132)
        self.assertEqual(
            PUBLIC_V34_CODE_ONLY_ERROR_CODES,
            PUBLIC_V33_CODE_ONLY_ERROR_CODES,
        )
        self.assertEqual(
            PUBLIC_V34_STRUCTURED_ERROR_CODES,
            PUBLIC_V33_STRUCTURED_ERROR_CODES,
        )

        reducer_text = REDUCER.read_text(encoding="utf-8")
        anchor = (
            "v34-closed-voice-gate-state-source-ordered-"
            "first-failed-check-projection"
        )
        self.assertEqual(reducer_text.count(f"@ref LLP 0157#{anchor}"), 1)
        self.assertIn(
            "##### v34 closed voice-gate-state source-ordered "
            "first-failed-check projection",
            LLP_0157.read_text(encoding="utf-8"),
        )
        self.assertEqual(
            reducer_text.count(
                "V34_NAS_AUTO_REGISTER_CONTINUITY_ORDER_DETAIL_ALLOWLIST"
            ),
            2,
        )
        self.assertEqual(
            reducer_text.count("def reduce_v34_stream("),
            1,
        )

        for checkpoint, subordinate_code, failed_check in expected:
            error = _v34_nas_auto_register_continuity_order_error(
                checkpoint,
                subordinate_code,
                failed_check,
            )
            self.assertIsInstance(
                error, V34NasAutoRegisterContinuityOrderError
            )
            self.assertEqual(
                error.detail,
                f"checkpoint={checkpoint} "
                f"subordinate_code={subordinate_code.value} "
                f"failed_check={failed_check}",
            )
        for rejected in (
            ("unknown", ErrorCode.NAS_AUTO_REGISTER_CONTINUITY_ORDER,
             "not-applicable"),
            ("voice-gate-state", ErrorCode.MODE_CONTRACT,
             "gate-record-exact"),
            ("voice-gate-state",
             ErrorCode.NAS_AUTO_REGISTER_CONTINUITY_ORDER,
             "not-applicable"),
            ("continuity-terminal-position",
             ErrorCode.NAS_AUTO_REGISTER_CONTINUITY_ORDER,
             "gate-required"),
        ):
            with self.subTest(rejected=rejected), self.assertRaises(TypeError):
                _v34_nas_auto_register_continuity_order_error(*rejected)

    def test_v34_voice_gate_helper_domain_and_source_order(self) -> None:
        gate0 = V27_SUCCESS_VOICE_DIAL_GATE
        gate1 = b"voice_dial_gate prerequisites_ok=1"
        self.assertEqual(V34_VOICE_DIAL_GATE_RE.fullmatch(gate0).group(1), b"0")
        self.assertEqual(V34_VOICE_DIAL_GATE_RE.fullmatch(gate1).group(1), b"1")

        rows = 0
        for body, required, seen, pending, action, continuity in product(
            (gate0, gate1),
            (False, True),
            (False, True),
            (False, True),
            ("active", "cutoff"),
            ("active", "before-entry"),
        ):
            checks = (
                ("gate-record-exact", body == gate0),
                ("gate-required", required),
                ("gate-not-seen", not seen),
                ("gate-not-pending", not pending),
                ("action-cutoff", action == "cutoff"),
                ("continuity-before-entry", continuity == "before-entry"),
            )
            expected = next(
                (name for name, passed in checks if not passed), None
            )
            with self.subTest(
                body=body,
                required=required,
                seen=seen,
                pending=pending,
                action=action,
                continuity=continuity,
            ):
                self.assertEqual(
                    _v34_voice_gate_state_failed_check(
                        body,
                        required,
                        seen,
                        pending,
                        action,
                        continuity,
                    ),
                    expected,
                )
            rows += 1
        self.assertEqual(rows, 64)

        malformed = (
            b"voice_dial_gate prerequisites_ok=2",
            b"voice_dial_gate prerequisites_ok=00",
            b"voice_dial_gate prerequisites_ok=+0",
            b"voice_dial_gate prerequisites_ok=-0",
            b"voice_dial_gate prerequisites_ok=",
            b"voice_dial_gate prerequisites_ok=0 extra=1",
            b"voice_dial_gate prerequisites_ok=0 ",
            b"voice_dial_gate prerequisite_ok=0",
        )
        self.assertEqual(len(malformed), len(set(malformed)))
        for body in malformed:
            with self.subTest(body=body):
                self.assertIsNone(V34_VOICE_DIAL_GATE_RE.fullmatch(body))
                with self.assertRaises(ReduceError) as raised:
                    _v34_voice_gate_state_failed_check(
                        body,
                        True,
                        False,
                        False,
                        "cutoff",
                        "before-entry",
                    )
                self.assertEqual(
                    raised.exception.code,
                    ErrorCode.NAS_AUTO_REGISTER_CONTINUITY_SHAPE,
                )

    def test_v34_voice_gate_runtime_and_cross_version_fallback(self) -> None:
        gate0 = V27_SUCCESS_VOICE_DIAL_GATE
        gate1 = b"voice_dial_gate prerequisites_ok=1"
        for strategy in IMS_WDS_SECOND_START_STRATEGIES:
            base = v30_stream(strategy)
            early_anchor = base.splitlines()[1]
            cases = (
                (
                    "gate-record-exact",
                    base.replace(gate0, gate1, 1),
                ),
                (
                    "gate-required",
                    base.replace(
                        early_anchor + b"\n",
                        early_anchor + b"\n" + gate0 + b"\n",
                        1,
                    ),
                ),
            )
            for failed_check, damaged in cases:
                with self.subTest(
                    strategy=strategy,
                    failed_check=failed_check,
                ):
                    self.assert_v34_continuity_order(
                        damaged,
                        strategy,
                        "voice-gate-state",
                        failed_check,
                    )
                    v33 = self.assert_v33_continuity_order(
                        damaged,
                        strategy,
                        "voice-gate-state",
                    )
                    self.assertNotIn("failed_check", v33.detail)
                    v32 = self.assert_v32_error(
                        damaged,
                        strategy,
                        ErrorCode.NAS_AUTO_REGISTER_CONTINUITY_ORDER,
                    )
                    self.assertIs(type(v32), ReduceError)
                    self.assertFalse(hasattr(v32, "detail"))

            malformed = base.replace(
                gate0,
                b"voice_dial_gate prerequisites_ok=00",
                1,
            )
            v34 = self.assert_v34_error(
                malformed,
                strategy,
                ErrorCode.NAS_AUTO_REGISTER_CONTINUITY_SHAPE,
            )
            self.assertIs(type(v34), ReduceError)
            self.assertFalse(hasattr(v34, "detail"))
            self.assert_v33_continuity_order(
                malformed,
                strategy,
                "voice-gate-state",
            )
            v32 = self.assert_v32_error(
                malformed,
                strategy,
                ErrorCode.NAS_AUTO_REGISTER_CONTINUITY_ORDER,
            )
            self.assertIs(type(v32), ReduceError)

    def test_v34_all_non_voice_pairs_normalize_to_not_applicable(self) -> None:
        import tools.rung17b.reduce_nclear_native_ims as reducer_module

        strategy = RESERVE_SECOND_SAME_OWNER_IMS_WDS_START_STRATEGY
        source = v30_stream(strategy)
        rows = 0
        for checkpoint, subordinate_codes in (
            V33_NAS_AUTO_REGISTER_CONTINUITY_ORDER_SUBORDINATE_ALLOWLIST
        ):
            for subordinate_code in subordinate_codes:
                if (
                    checkpoint == "voice-gate-state"
                    and subordinate_code
                    == ErrorCode.NAS_AUTO_REGISTER_CONTINUITY_ORDER
                ):
                    continue
                with self.subTest(
                    checkpoint=checkpoint,
                    subordinate_code=subordinate_code,
                ):
                    with patch.object(
                        reducer_module,
                        "_prepare_v19_stream",
                        side_effect=NasAutoRegisterContinuityOrderError(
                            checkpoint,
                            subordinate_code,
                        ),
                    ):
                        self.assert_v34_continuity_order(
                            source,
                            strategy,
                            checkpoint,
                            "not-applicable",
                            subordinate_code,
                        )
                rows += 1
        self.assertEqual(rows, 269)

    def test_v34_success_output_and_v33_adapter_are_unchanged(self) -> None:
        for strategy in IMS_WDS_SECOND_START_STRATEGIES:
            for result, boundary, slot in (
                ("survived", "final-cutoff", 16),
                ("target-disconnected", "slot-start", 3),
                ("non-target", "slot-post-subslots", 2),
            ):
                with self.subTest(strategy=strategy, result=result):
                    source = v30_stream(
                        strategy,
                        result=result,
                        boundary=boundary,
                        slot=slot,
                    )
                    self.assertEqual(
                        reduced_v34(source, strategy),
                        reduced_v33(source, strategy),
                    )
                    self.assertEqual(
                        tuple(reduced_v34(source, strategy)),
                        V34_OUTPUT_ORDER,
                    )
                    self.assertEqual(len(reduced_v34(source, strategy)), 132)

    def test_v34_cli_argc17_projection_and_private_stderr(self) -> None:
        strategy = SEND_SECOND_SAME_OWNER_IMS_WDS_START_ONCE_STRATEGY
        program_args = [
            V30_EXPERIMENT,
            RESERVE_NAS_TAIL_STRATEGY,
            RESERVE_LATE_IMS_RS_STRATEGY,
            CLOSE_NAS_OWNER_AT_CUTOFF_STRATEGY,
            strategy,
            V19_HOST_REDUCTION_CONTRACT,
            V30_CELLULAR_DONE_INVALID_PROJECTION,
            IMS_LINK_LIVENESS_PROJECTION,
            NAS_AUTO_REGISTER_ORDER_PROJECTION,
            STAGE0_PAYLOAD_COMPLETION_PROJECTION,
            NAS_OWNER_LIFETIME_PROJECTION,
            IMS_WDS_SECOND_START_PROJECTION,
            IMS_WDS_SECOND_START_ORDER_PROJECTION,
            POST_QMI_WLAN0_OPTIONAL_STAT_PROJECTION,
            NAS_AUTO_REGISTER_CONTINUITY_ORDER_PROJECTION,
            NAS_AUTO_REGISTER_VOICE_GATE_STATE_PROJECTION,
            POST_QMI_CELLULAR_FAILED_WAIT_TAIL_PROJECTION,
            IMS_WDS_SECOND_START_REJECTION_CLASS_PROJECTION,
        ]
        argv = [
            sys.executable,
            "-B",
            "-I",
            "-S",
            str(REDUCER),
            *program_args,
        ]
        success = subprocess.run(
            argv,
            input=v30_stream(strategy),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        self.assertEqual(success.returncode, 0, success.stderr)
        self.assertEqual(success.stderr, b"")
        self.assertEqual(len(success.stdout.splitlines()), 132)

        for label, arguments in (
            ("v33-argc16", program_args[:-1]),
            ("extra", [*program_args, "extra-projection"]),
        ):
            with self.subTest(label=label):
                failed = subprocess.run(
                    [sys.executable, "-B", "-I", "-S", str(REDUCER), *arguments],
                    input=v30_stream(strategy),
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    check=False,
                )
                self.assertEqual(failed.returncode, 1)
                self.assertEqual(
                    failed.stderr,
                    b"native IMS diagnostic reduction failed "
                    b"code=experiment_contract\n",
                )

        wrong_final = [*program_args[:-1], "wrong-voice-gate-projection"]
        swapped = [*program_args]
        swapped[-2], swapped[-1] = swapped[-1], swapped[-2]
        self.assertEqual(
            IMS_WDS_SECOND_START_ORDER_PROJECTION,
            NAS_AUTO_REGISTER_CONTINUITY_ORDER_PROJECTION,
        )
        for label, arguments in (
            ("wrong-final", wrong_final),
            ("unequal-v32-neighbor-swap", swapped),
        ):
            with self.subTest(label=label):
                failed = subprocess.run(
                    [sys.executable, "-B", "-I", "-S", str(REDUCER), *arguments],
                    input=v30_stream(strategy),
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    check=False,
                )
                self.assertEqual(failed.returncode, 1)
                self.assertEqual(
                    failed.stderr,
                    b"native IMS diagnostic reduction failed "
                    b"code=nas_primary_projection_invalid\n",
                )

        gate = V27_SUCCESS_VOICE_DIAL_GATE
        private = (
            b"private subscriber=2025550123 handle=9981 errno=77\n"
            + v30_stream(strategy).replace(gate + b"\n", b"", 1)
        )
        projected = subprocess.run(
            argv,
            input=private,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        self.assertEqual(projected.returncode, 1)
        self.assertEqual(projected.stdout, b"")
        self.assertEqual(
            projected.stderr,
            b"native IMS diagnostic reduction failed "
            b"code=nas_auto_register_continuity_order "
            b"checkpoint=cutoff-to-voice-gate "
            b"subordinate_code=nas_auto_register_continuity_order "
            b"failed_check=not-applicable\n",
        )
        for private_value in (
            b"2025550123",
            b"9981",
            b"77",
            b"subscriber",
            b"handle",
            b"errno",
            b"raw",
            b"timestamp",
            b"status=",
        ):
            self.assertNotIn(private_value, projected.stderr)

    def test_v35_failed_wait_tail_contract_map_source_and_ref(self) -> None:
        v31_pairs = tuple(
            (checkpoint, subordinate_code)
            for checkpoint, subordinate_codes
            in V31_IMS_WDS_SECOND_START_ORDER_SUBORDINATE_ALLOWLIST
            for subordinate_code in subordinate_codes
        )
        v35_pairs = tuple(
            (checkpoint, subordinate_code)
            for checkpoint, subordinate_codes
            in V35_IMS_WDS_SECOND_START_ORDER_SUBORDINATE_ALLOWLIST
            for subordinate_code in subordinate_codes
        )
        self.assertEqual(len(v31_pairs), 20)
        self.assertEqual(len(v35_pairs), 21)
        self.assertEqual(
            set(v35_pairs) - set(v31_pairs),
            {("invalid-tail", "failed-wait-marker")},
        )
        self.assertEqual(set(v31_pairs) - set(v35_pairs), set())
        self.assertEqual(
            dict(V35_IMS_WDS_SECOND_START_ORDER_SUBORDINATE_ALLOWLIST)[
                "invalid-tail"
            ],
            (
                "voice-gate",
                "marker-order",
                "buffered-result",
                "failed-wait-marker",
                "wlan0-absence",
                "payload-done",
            ),
        )
        self.assertEqual(
            V35_IMS_WDS_SECOND_START_ORDER_DETAIL_FIELDS,
            V31_IMS_WDS_SECOND_START_ORDER_DETAIL_FIELDS,
        )
        self.assertEqual(
            POST_QMI_CELLULAR_FAILED_WAIT_TAIL_PROJECTION,
            "fixed-status1-buffered-wait-command-failed-line79-payload-"
            "done-failures1-stage0-exit-status1-values-validated-dropped-"
            "no-raw-v1",
        )
        self.assertEqual(V35_OUTPUT_ORDER, V34_OUTPUT_ORDER)
        self.assertEqual(len(V35_OUTPUT_ORDER), 132)
        self.assertEqual(
            PUBLIC_V35_CODE_ONLY_ERROR_CODES,
            PUBLIC_V34_CODE_ONLY_ERROR_CODES,
        )
        self.assertEqual(
            PUBLIC_V35_STRUCTURED_ERROR_CODES,
            PUBLIC_V34_STRUCTURED_ERROR_CODES,
        )

        for checkpoint, subordinate_code in v35_pairs:
            error = _v35_ims_wds_second_start_order_error(
                POST_QMI_CELLULAR_FAILED_WAIT_TAIL_PROJECTION,
                checkpoint,
                subordinate_code,
            )
            self.assertIsInstance(error, V35ImsWdsSecondStartOrderError)
            self.assertEqual(
                error.detail,
                f"checkpoint={checkpoint} subordinate_code={subordinate_code}",
            )
        for rejected in (
            ("invalid-tail", "unknown"),
            ("unknown", "failed-wait-marker"),
            ("action-await", "failed-wait-marker"),
        ):
            with self.subTest(rejected=rejected), self.assertRaises(TypeError):
                _v35_ims_wds_second_start_order_error(
                    POST_QMI_CELLULAR_FAILED_WAIT_TAIL_PROJECTION,
                    *rejected,
                )
        internal = _v35_ims_wds_second_start_order_error(
            "wrong-projection",
            "invalid-tail",
            "failed-wait-marker",
        )
        self.assertEqual(internal.code, ErrorCode.INTERNAL)

        payload_lines = V19_PAYLOAD.read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(payload_lines), 81)
        self.assertEqual(
            payload_lines[78],
            "optional:wait-qmi-cellular-buffered ims_diagnostic "
            "/tmp/expose-control/qmi-cellular.txt",
        )
        self.assertEqual(
            payload_lines[79],
            "optional:stat-optional wlan0_absent_after_qmi "
            "/sys/class/net/wlan0",
        )
        self.assertEqual(
            payload_lines[80],
            "optional:log done rung17b n-clear ims bootstrap diagnostic "
            "no-dial",
        )
        tool_source = EXPOSE_TOOL.read_text(encoding="utf-8")
        for exact in (
            "result = child_rc == 0 && group_rc == 0 && replay_rc == 0 ? 0 : -1;",
            'payload_acm_markerf("event=payload_qmi_cellular_buffered_result '
            'status=%d signal=%d timed_out=%d group_quiescent=%s replay=%s '
            'retired_at_start=yes",',
            'payload_acm_markerf("event=payload_command_failed line=%d '
            'optional=%d text=%.160s",',
            'payload_acm_markerf("event=payload_done script=%s lines=%d '
            'failures=%d",',
            "return failures == 0 && !payload_acm_required_write_failed ? 0 : 1;",
        ):
            self.assertIn(exact, tool_source)
        init_source = EXPOSE_INIT.read_text(encoding="utf-8")
        self.assertIn(
            '"event=stage0_payload_exit pid=%d timed_out=%d status=%d '
            'elapsed=%d",',
            init_source,
        )
        reducer_text = REDUCER.read_text(encoding="utf-8")
        anchor = "v35-post-qmi-failed-buffered-wait-wrapper-tail-normalization"
        self.assertEqual(reducer_text.count(f"@ref LLP 0157#{anchor}"), 1)
        self.assertIn(
            "##### v35 post-QMI failed buffered-wait wrapper tail "
            "normalization",
            LLP_0157.read_text(encoding="utf-8"),
        )
        self.assertIn("if len(sys.argv) not in {19, 20}", reducer_text)
        self.assertIn("sys.argv[17]", reducer_text)
        self.assertEqual(reducer_text.count("def reduce_v35_stream("), 1)

    def test_v35_all_invalid_rows_and_stat_branches_surface_held_error(
        self,
    ) -> None:
        rows = 0
        branches = 0
        for strategy in IMS_WDS_SECOND_START_STRATEGIES:
            for row in v30_second_start_invalid_rows(strategy):
                rows += 1
                boundary, reason, failed_check = row[:3]
                for optional_stat in (
                    V26_INVALID_WLAN0_ABSENT,
                    V32_POST_QMI_WLAN0_STAT_SUCCESS,
                ):
                    with self.subTest(
                        strategy=strategy,
                        row=row,
                        optional_stat=optional_stat,
                    ):
                        source = v35_invalid_stream(
                            strategy,
                            row,
                            optional_stat=optional_stat,
                        )
                        self.assert_v35_second_start_invalid(
                            source,
                            strategy,
                            boundary,
                            reason,
                            failed_check,
                        )
                    branches += 1

                old = self.assert_v34_error(
                    v35_invalid_stream(strategy, row),
                    strategy,
                    ErrorCode.IMS_WDS_SECOND_START_ORDER,
                )
                self.assertIsInstance(old, ImsWdsSecondStartOrderError)
                self.assertEqual(
                    old.detail,
                    "checkpoint=invalid-tail subordinate_code=wlan0-absence",
                )
        self.assertEqual(rows, 31)
        self.assertEqual(branches, 62)

    def test_v35_failed_wait_marker_and_stat_union_fail_closed(self) -> None:
        strategy = SEND_SECOND_SAME_OWNER_IMS_WDS_START_ONCE_STRATEGY
        row = next(
            row
            for row in v30_second_start_invalid_rows(strategy)
            if row[:3]
            == ("action-window", "start-rejected", "start-result")
        )
        source = v35_invalid_stream(strategy, row)
        marker_mutations = (
            source.replace(V35_INVALID_WAIT_COMMAND_FAILED + b"\n", b"", 1),
            source.replace(b"line=79", b"line=78", 1),
            source.replace(b"optional=1", b"optional=0", 1),
            source.replace(b"wait-qmi-cellular-buffered", b"wait-qmi-cellular", 1),
            source.replace(b"ims_diagnostic", b"other", 1),
            source.replace(b"/tmp/expose-control/qmi-cellular.txt", b"/tmp/other", 1),
            source.replace(
                V35_INVALID_WAIT_COMMAND_FAILED,
                V35_INVALID_WAIT_COMMAND_FAILED + b" extra=1",
                1,
            ),
            source.replace(
                V35_INVALID_WAIT_COMMAND_FAILED
                + b"\n"
                + V26_INVALID_WLAN0_ABSENT,
                V26_INVALID_WLAN0_ABSENT
                + b"\n"
                + V35_INVALID_WAIT_COMMAND_FAILED,
                1,
            ),
        )
        for damaged in marker_mutations:
            with self.subTest(marker=damaged):
                self.assert_v35_second_start_order(
                    damaged,
                    strategy,
                    "invalid-tail",
                    "failed-wait-marker",
                )

        duplicate = source.replace(
            V35_INVALID_WAIT_COMMAND_FAILED + b"\n",
            (V35_INVALID_WAIT_COMMAND_FAILED + b"\n") * 2,
            1,
        )
        self.assert_v35_second_start_order(
            duplicate,
            strategy,
            "invalid-tail",
            "wlan0-absence",
        )
        invalid_stats = (
            V32_POST_QMI_WLAN0_STAT_SUCCESS.replace(
                b"mode=40755", b"mode=100755", 1
            ),
            V32_POST_QMI_WLAN0_STAT_SUCCESS.replace(b"dir=1", b"dir=0", 1),
            b"EXPOSE payload event=payload_stat_failed "
            b"label=wlan0_absent_after_qmi errno=2 "
            b"path=/sys/class/net/wlan0",
            V26_INVALID_WLAN0_ABSENT + b" extra=1",
        )
        for stat in invalid_stats:
            with self.subTest(stat=stat):
                damaged = source.replace(V26_INVALID_WLAN0_ABSENT, stat, 1)
                self.assert_v35_second_start_order(
                    damaged,
                    strategy,
                    "invalid-tail",
                    "wlan0-absence",
                )

    def test_v35_payload_and_stage0_status_are_one_linked_relation(self) -> None:
        strategy = SEND_SECOND_SAME_OWNER_IMS_WDS_START_ONCE_STRATEGY
        row = next(
            row
            for row in v30_second_start_invalid_rows(strategy)
            if row[:3]
            == ("action-window", "start-rejected", "start-result")
        )
        source = v35_invalid_stream(strategy, row)
        for label, payload_done in (
            ("success-shape", V19_PAYLOAD_DONE),
            (
                "failures-two",
                V35_INVALID_PAYLOAD_DONE.replace(b"failures=1", b"failures=2"),
            ),
            (
                "wrong-lines",
                V35_INVALID_PAYLOAD_DONE.replace(b"lines=81", b"lines=80"),
            ),
            ("extra", V35_INVALID_PAYLOAD_DONE + b" extra=1"),
        ):
            with self.subTest(payload=label):
                damaged = source.replace(
                    V35_INVALID_PAYLOAD_DONE, payload_done, 1
                )
                error = self.assert_v35_error(
                    damaged,
                    strategy,
                    ErrorCode.NAS_AUTO_REGISTER_CONTINUITY_ORDER,
                )
                self.assertIsInstance(
                    error, V34NasAutoRegisterContinuityOrderError
                )
                self.assertEqual(
                    error.detail,
                    "checkpoint=payload-done-state "
                    "subordinate_code=nas_auto_register_continuity_order "
                    "failed_check=not-applicable",
                )

        exit_anchor = b"timed_out=0 status=1 elapsed="
        exit_mutations = (
            source.replace(exit_anchor, b"timed_out=0 status=0 elapsed=", 1),
            source.replace(exit_anchor, b"timed_out=0 status=2 elapsed=", 1),
            source.replace(exit_anchor, b"timed_out=1 status=1 elapsed=", 1),
            source.replace(
                b"event=stage0_payload_exit pid=317",
                b"event=stage0_payload_exit pid=0",
                1,
            ),
            source.replace(b"elapsed=175", b"elapsed=421", 1),
            source.replace(b"status=1 elapsed=", b"status=01 elapsed=", 1),
        )
        for damaged in exit_mutations:
            with self.subTest(exit=damaged):
                error = self.assert_v35_error(
                    damaged,
                    strategy,
                    ErrorCode.STAGE0_PAYLOAD_COMPLETION_INVALID,
                )
                self.assertIsInstance(error, Stage0PayloadCompletionError)
                self.assertEqual(error.checkpoint, "payload-exit")
                self.assertIn(error.reason, {"shape", "relation"})

        old_fixture = v30_invalid_stream(strategy, row)
        self.assert_v35_second_start_order(
            old_fixture,
            strategy,
            "invalid-tail",
            "failed-wait-marker",
        )
        marker_only = old_fixture.replace(
            V26_INVALID_BUFFERED_RESULT + b"\n",
            V26_INVALID_BUFFERED_RESULT
            + b"\n"
            + V35_INVALID_WAIT_COMMAND_FAILED
            + b"\n",
            1,
        )
        error = self.assert_v35_error(
            marker_only,
            strategy,
            ErrorCode.NAS_AUTO_REGISTER_CONTINUITY_ORDER,
        )
        self.assertEqual(
            error.detail,
            "checkpoint=payload-done-state "
            "subordinate_code=nas_auto_register_continuity_order "
            "failed_check=not-applicable",
        )

    def test_v35_link_adjacency_and_unchanged_pid1_suffix_close(self) -> None:
        strategy = SEND_SECOND_SAME_OWNER_IMS_WDS_START_ONCE_STRATEGY
        row = next(
            row
            for row in v30_second_start_invalid_rows(strategy)
            if row[:3]
            == ("action-window", "start-rejected", "start-result")
        )
        source = v35_invalid_stream(strategy, row)
        stat = V26_INVALID_WLAN0_ABSENT
        payload_exit = next(
            line
            for line in source.splitlines()
            if line.startswith(V28_STAGE0_PAYLOAD_EXIT_PREFIX)
        )
        snapshot = next(
            line
            for line in source.splitlines()
            if line.startswith(V28_STAGE0_PAYLOAD_SNAPSHOT_PREFIX)
        )
        tick10 = b"EXPOSE stage0 tick=10 command=status|reboot|panic"

        pre_payload_mutations = (
            (
                "missing-stat",
                source.replace(stat + b"\n", b"", 1),
                "wlan0-absence",
            ),
            (
                "duplicate-stat",
                source.replace(stat + b"\n", (stat + b"\n") * 2, 1),
                "payload-done",
            ),
            (
                "reordered-stat",
                source.replace(
                    stat + b"\n" + V35_INVALID_PAYLOAD_DONE,
                    V35_INVALID_PAYLOAD_DONE + b"\n" + stat,
                    1,
                ),
                "wlan0-absence",
            ),
        )
        for label, damaged, subordinate_code in pre_payload_mutations:
            with self.subTest(pre_payload=label):
                self.assert_v35_second_start_order(
                    damaged,
                    strategy,
                    "invalid-tail",
                    subordinate_code,
                )

        missing_payload_done = source.replace(
            V35_INVALID_PAYLOAD_DONE + b"\n", b"", 1
        )
        missing_error = self.assert_v35_error(
            missing_payload_done,
            strategy,
            ErrorCode.STAGE0_PAYLOAD_COMPLETION_INVALID,
        )
        self.assertIsInstance(missing_error, Stage0PayloadCompletionError)
        self.assertEqual(missing_error.checkpoint, "payload-exit")

        post_payload_mutations = (
            source.replace(
                V35_INVALID_PAYLOAD_DONE + b"\n",
                (V35_INVALID_PAYLOAD_DONE + b"\n") * 2,
                1,
            ),
            source.replace(payload_exit + b"\n", b"", 1),
            source.replace(
                payload_exit + b"\n",
                (payload_exit + b"\n") * 2,
                1,
            ),
            source.replace(
                payload_exit + b"\n" + snapshot,
                snapshot + b"\n" + payload_exit,
                1,
            ),
            source.replace(tick10 + b"\n", b"", 1),
            source.replace(tick10 + b"\n", (tick10 + b"\n") * 2, 1),
        )
        for damaged in post_payload_mutations:
            with self.subTest(post_payload=damaged):
                error = self.assert_v35_error(
                    damaged,
                    strategy,
                    ErrorCode.STAGE0_PAYLOAD_COMPLETION_INVALID,
                )
                self.assertIsInstance(error, Stage0PayloadCompletionError)

    def test_v35_success_scope_and_prior_adapters_are_unchanged(self) -> None:
        for strategy in IMS_WDS_SECOND_START_STRATEGIES:
            for result, boundary, slot in (
                ("survived", "final-cutoff", 16),
                ("target-disconnected", "slot-start", 3),
                ("non-target", "slot-post-subslots", 2),
            ):
                with self.subTest(strategy=strategy, result=result):
                    source = v30_stream(
                        strategy,
                        result=result,
                        boundary=boundary,
                        slot=slot,
                    )
                    self.assertEqual(
                        reduced_v35(source, strategy),
                        reduced_v34(source, strategy),
                    )
                    self.assertEqual(
                        tuple(reduced_v35(source, strategy)), V35_OUTPUT_ORDER
                    )
                    self.assertEqual(len(reduced_v35(source, strategy)), 132)

            success = v30_stream(strategy)
            injected = success.replace(
                V27_SUCCESS_BUFFERED_RESULT + b"\n",
                V27_SUCCESS_BUFFERED_RESULT
                + b"\n"
                + V35_INVALID_WAIT_COMMAND_FAILED
                + b"\n",
                1,
            )
            with self.subTest(strategy=strategy, scope="success-marker"):
                self.assertEqual(
                    reduced_v35(injected, strategy),
                    reduced_v34(injected, strategy),
                )

            linked_failure_tail = injected.replace(
                V19_PAYLOAD_DONE, V35_INVALID_PAYLOAD_DONE, 1
            ).replace(
                b"timed_out=0 status=0 elapsed=",
                b"timed_out=0 status=1 elapsed=",
                1,
            )
            with self.subTest(strategy=strategy, scope="success-linked-tail"):
                error = self.assert_v35_error(
                    linked_failure_tail,
                    strategy,
                    ErrorCode.NAS_AUTO_REGISTER_CONTINUITY_ORDER,
                )
                self.assertEqual(
                    error.detail,
                    "checkpoint=payload-done-state "
                    "subordinate_code=nas_auto_register_continuity_order "
                    "failed_check=not-applicable",
                )

            liveness = with_v30_second_start_status(
                v29_liveness_invalid_stream(
                    CLOSE_NAS_OWNER_AT_CUTOFF_STRATEGY,
                    failed_check="source-ready",
                ),
                3,
            )
            owner_row = v29_owner_invalid_rows(
                CLOSE_NAS_OWNER_AT_CUTOFF_STRATEGY
            )[0]
            owner = with_v30_successful_second_start(
                v29_invalid_stream(
                    CLOSE_NAS_OWNER_AT_CUTOFF_STRATEGY, owner_row
                ),
                strategy,
            )
            for lane, source, expected, marker_error in (
                (
                    "liveness-invalid",
                    liveness,
                    ErrorCode.IMS_LINK_LIVENESS_INVALID,
                    ErrorCode.IMS_LINK_LIVENESS_ORDER,
                ),
                (
                    "owner-invalid",
                    owner,
                    ErrorCode.NAS_OWNER_LIFETIME_INVALID,
                    ErrorCode.NAS_OWNER_LIFETIME_ORDER,
                ),
            ):
                with self.subTest(strategy=strategy, scope=lane):
                    self.assert_v35_error(source, strategy, expected)
                    damaged = source.replace(
                        V26_INVALID_BUFFERED_RESULT + b"\n",
                        V26_INVALID_BUFFERED_RESULT
                        + b"\n"
                        + V35_INVALID_WAIT_COMMAND_FAILED
                        + b"\n",
                        1,
                    )
                    self.assert_v35_error(
                        damaged, strategy, marker_error
                    )

    def test_v35_cli_argc18_projection_and_private_stderr(self) -> None:
        strategy = SEND_SECOND_SAME_OWNER_IMS_WDS_START_ONCE_STRATEGY
        program_args = [
            V30_EXPERIMENT,
            RESERVE_NAS_TAIL_STRATEGY,
            RESERVE_LATE_IMS_RS_STRATEGY,
            CLOSE_NAS_OWNER_AT_CUTOFF_STRATEGY,
            strategy,
            V19_HOST_REDUCTION_CONTRACT,
            V30_CELLULAR_DONE_INVALID_PROJECTION,
            IMS_LINK_LIVENESS_PROJECTION,
            NAS_AUTO_REGISTER_ORDER_PROJECTION,
            STAGE0_PAYLOAD_COMPLETION_PROJECTION,
            NAS_OWNER_LIFETIME_PROJECTION,
            IMS_WDS_SECOND_START_PROJECTION,
            IMS_WDS_SECOND_START_ORDER_PROJECTION,
            POST_QMI_WLAN0_OPTIONAL_STAT_PROJECTION,
            NAS_AUTO_REGISTER_CONTINUITY_ORDER_PROJECTION,
            NAS_AUTO_REGISTER_VOICE_GATE_STATE_PROJECTION,
            POST_QMI_CELLULAR_FAILED_WAIT_TAIL_PROJECTION,
            IMS_WDS_SECOND_START_REJECTION_CLASS_PROJECTION,
        ]
        argv = [sys.executable, "-B", "-I", "-S", str(REDUCER), *program_args]
        success = subprocess.run(
            argv,
            input=v30_stream(strategy),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        self.assertEqual(success.returncode, 0, success.stderr)
        self.assertEqual(success.stderr, b"")
        self.assertEqual(len(success.stdout.splitlines()), 132)

        for label, arguments in (
            ("v34-argc17", program_args[:-1]),
            ("extra", [*program_args, "extra-projection"]),
        ):
            with self.subTest(label=label):
                failed = subprocess.run(
                    [sys.executable, "-B", "-I", "-S", str(REDUCER), *arguments],
                    input=v30_stream(strategy),
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    check=False,
                )
                self.assertEqual(failed.returncode, 1)
                self.assertEqual(
                    failed.stderr,
                    b"native IMS diagnostic reduction failed "
                    b"code=experiment_contract\n",
                )

        wrong = [*program_args[:-1], "wrong-failed-wait-tail-projection"]
        swapped = [*program_args]
        swapped[-2], swapped[-1] = swapped[-1], swapped[-2]
        for label, arguments in (("wrong", wrong), ("swapped", swapped)):
            with self.subTest(label=label):
                failed = subprocess.run(
                    [sys.executable, "-B", "-I", "-S", str(REDUCER), *arguments],
                    input=v30_stream(strategy),
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    check=False,
                )
                self.assertEqual(failed.returncode, 1)
                self.assertEqual(
                    failed.stderr,
                    b"native IMS diagnostic reduction failed "
                    b"code=nas_primary_projection_invalid\n",
                )

        row = next(
            row
            for row in v30_second_start_invalid_rows(strategy)
            if row[:3]
            == ("action-window", "start-rejected", "start-result")
        )
        invalid = subprocess.run(
            argv,
            input=v36_invalid_stream(
                strategy,
                row,
                "canonical-no-effect",
                optional_stat=v32_post_qmi_wlan0_stat_success(
                    mode="100644", is_dir=0, is_reg=1, size="4096"
                ),
            ),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        self.assertEqual(invalid.returncode, 1)
        self.assertEqual(invalid.stdout, b"")
        self.assertEqual(
            invalid.stderr,
            b"native IMS diagnostic reduction failed "
            b"code=ims_wds_second_start_invalid boundary=action-window "
            b"reason=start-rejected failed_check=start-result "
            b"rejection_class=canonical-no-effect\n",
        )
        for private in (
            b"line=79", b"wait-qmi", b"failures=1", b"status=1",
            b"wlan0", b"payload_stat", b"100644", b"4096", b"path=",
            b"pid=", b"elapsed=", b"raw", b"handle", b"packet",
        ):
            self.assertNotIn(private, invalid.stderr)

        missing_marker = v36_invalid_stream(
            strategy, row, "canonical-no-effect"
        ).replace(
            V35_INVALID_WAIT_COMMAND_FAILED + b"\n", b"", 1
        )
        order = subprocess.run(
            argv,
            input=missing_marker,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        self.assertEqual(order.returncode, 1)
        self.assertEqual(
            order.stderr,
            b"native IMS diagnostic reduction failed "
            b"code=ims_wds_second_start_order checkpoint=invalid-tail "
            b"subordinate_code=failed-wait-marker\n",
        )
        for private in (
            b"wlan0", b"payload_stat", b"mode=", b"size=", b"path=",
            b"raw", b"errno", b"timestamp", b"pid=", b"elapsed=",
        ):
            self.assertNotIn(private, order.stderr)

    def test_v36_rejection_class_contract_maps_and_ref_are_exact(self) -> None:
        self.assertEqual(
            IMS_WDS_SECOND_START_REJECTION_CLASS_PROJECTION,
            "result1-error26-no-effect-result1-other-nonzero-error-"
            "noncanonical-rejected-pair-values-validated-dropped-no-raw-v1",
        )
        self.assertEqual(
            V36_IMS_WDS_SECOND_START_REJECTION_CLASSES,
            (
                "not-applicable",
                "canonical-no-effect",
                "canonical-other-error",
                "noncanonical-rejected-pair",
            ),
        )
        self.assertEqual(
            V36_IMS_WDS_SECOND_START_INVALID_FIELD_NAMES,
            (
                *IMS_WDS_SECOND_START_INVALID_FIELD_NAMES[:5],
                "rejection_class",
                *IMS_WDS_SECOND_START_INVALID_FIELD_NAMES[5:],
            ),
        )
        self.assertEqual(len(V36_IMS_WDS_SECOND_START_INVALID_FIELD_NAMES), 25)
        self.assertEqual(len(_V36_IMS_WDS_SECOND_START_INVALID_ROWS), 33)
        self.assertEqual(
            [
                (strategy, len(rows))
                for strategy, rows
                in V36_IMS_WDS_SECOND_START_INVALID_ARM_DETAIL_ALLOWLIST
            ],
            [
                (RESERVE_SECOND_SAME_OWNER_IMS_WDS_START_STRATEGY, 11),
                (SEND_SECOND_SAME_OWNER_IMS_WDS_START_ONCE_STRATEGY, 18),
            ],
        )
        self.assertEqual(
            sum(
                1
                for row in _V36_IMS_WDS_SECOND_START_INVALID_ROWS
                if row[0] == RESERVE_SECOND_SAME_OWNER_IMS_WDS_START_STRATEGY
            ),
            12,
        )
        self.assertEqual(
            sum(
                1
                for row in _V36_IMS_WDS_SECOND_START_INVALID_ROWS
                if row[0] == SEND_SECOND_SAME_OWNER_IMS_WDS_START_ONCE_STRATEGY
            ),
            21,
        )
        self.assertEqual(
            len(V36_IMS_WDS_SECOND_START_INVALID_DETAIL_ALLOWLIST), 19
        )
        self.assertEqual(
            V36_IMS_WDS_SECOND_START_INVALID_DETAIL_FIELDS,
            ("boundary", "reason", "failed_check", "rejection_class"),
        )
        self.assertEqual(V36_OUTPUT_ORDER, V35_OUTPUT_ORDER)
        self.assertEqual(len(V36_OUTPUT_ORDER), 132)
        self.assertEqual(
            PUBLIC_V36_CODE_ONLY_ERROR_CODES, PUBLIC_V35_CODE_ONLY_ERROR_CODES
        )
        self.assertEqual(
            PUBLIC_V36_STRUCTURED_ERROR_CODES,
            PUBLIC_V35_STRUCTURED_ERROR_CODES,
        )
        reducer_text = REDUCER.read_text()
        anchor = (
            "v36-privacy-closed-ims-wds-second-start-rejection-class-"
            "projection"
        )
        self.assertEqual(reducer_text.count(f"@ref LLP 0157#{anchor}"), 1)
        self.assertEqual(reducer_text.count("def reduce_v36_stream("), 1)
        self.assertIn("if len(sys.argv) not in {19, 20}", reducer_text)

    def test_v36_all_33_raw_rows_surface_only_the_closed_class(self) -> None:
        target = ("action-window", "start-rejected", "start-result")
        target_classes = (
            "canonical-no-effect",
            "canonical-other-error",
            "noncanonical-rejected-pair",
        )
        observed = 0
        for strategy in IMS_WDS_SECOND_START_STRATEGIES:
            for row in v30_second_start_invalid_rows(strategy):
                classes = (
                    target_classes
                    if strategy
                    == SEND_SECOND_SAME_OWNER_IMS_WDS_START_ONCE_STRATEGY
                    and row[:3] == target
                    else ("not-applicable",)
                )
                for rejection_class in classes:
                    with self.subTest(
                        strategy=strategy,
                        row=row,
                        rejection_class=rejection_class,
                    ):
                        self.assert_v36_second_start_invalid(
                            v36_invalid_stream(
                                strategy, row, rejection_class
                            ),
                            strategy,
                            *row[:3],
                            rejection_class,
                        )
                        observed += 1
        self.assertEqual(observed, 33)

    def test_v36_rejection_class_relation_and_old_adapters_fail_closed(
        self,
    ) -> None:
        strategy = SEND_SECOND_SAME_OWNER_IMS_WDS_START_ONCE_STRATEGY
        target_row = next(
            row
            for row in v30_second_start_invalid_rows(strategy)
            if row[:3]
            == ("action-window", "start-rejected", "start-result")
        )
        non_target_row = next(
            row
            for row in v30_second_start_invalid_rows(strategy)
            if row[:3]
            != ("action-window", "start-rejected", "start-result")
        )
        for row, rejection_class in (
            (target_row, "not-applicable"),
            (non_target_row, "canonical-no-effect"),
            (non_target_row, "canonical-other-error"),
            (non_target_row, "noncanonical-rejected-pair"),
        ):
            with self.subTest(row=row, rejection_class=rejection_class):
                error = self.assert_v36_error(
                    v36_invalid_stream(strategy, row, rejection_class),
                    strategy,
                    ErrorCode.IMS_WDS_SECOND_START_ORDER,
                )
                self.assertIsInstance(error, ImsWdsSecondStartOrderError)
                self.assertEqual(
                    error.detail,
                    "checkpoint=action-invalid subordinate_code=row-tuple",
                )

        exact = v36_invalid_stream(
            strategy, target_row, "canonical-no-effect"
        )
        classified_line = next(
            line
            for line in exact.splitlines()
            if line.startswith(b"ims_wds_second_start phase=invalid ")
        )
        self.assertIsNotNone(V36_IMS_WDS_SECOND_START_INVALID_RE.fullmatch(
            classified_line
        ))
        for label, damaged in (
            (
                "missing",
                exact.replace(
                    b" rejection_class=canonical-no-effect", b"", 1
                ),
            ),
            (
                "extra",
                exact.replace(
                    b" rejection_class=canonical-no-effect",
                    b" rejection_class=canonical-no-effect extra=1",
                    1,
                ),
            ),
            (
                "unknown",
                exact.replace(
                    b"canonical-no-effect", b"canonical-unknown", 1
                ),
            ),
        ):
            with self.subTest(label=label):
                self.assert_v36_error(
                    damaged,
                    strategy,
                    ErrorCode.IMS_WDS_SECOND_START_SHAPE,
                )

        old = v35_invalid_stream(strategy, target_row)
        self.assert_v36_error(
            old, strategy, ErrorCode.IMS_WDS_SECOND_START_SHAPE
        )
        self.assert_v35_second_start_invalid(
            old, strategy, *target_row[:3]
        )
        self.assert_v35_error(
            exact, strategy, ErrorCode.IMS_WDS_SECOND_START_SHAPE
        )

    def test_v36_cli_argc19_projection_and_private_stderr(self) -> None:
        strategy = SEND_SECOND_SAME_OWNER_IMS_WDS_START_ONCE_STRATEGY
        program_args = [
            V30_EXPERIMENT,
            RESERVE_NAS_TAIL_STRATEGY,
            RESERVE_LATE_IMS_RS_STRATEGY,
            CLOSE_NAS_OWNER_AT_CUTOFF_STRATEGY,
            strategy,
            V19_HOST_REDUCTION_CONTRACT,
            V30_CELLULAR_DONE_INVALID_PROJECTION,
            IMS_LINK_LIVENESS_PROJECTION,
            NAS_AUTO_REGISTER_ORDER_PROJECTION,
            STAGE0_PAYLOAD_COMPLETION_PROJECTION,
            NAS_OWNER_LIFETIME_PROJECTION,
            IMS_WDS_SECOND_START_PROJECTION,
            IMS_WDS_SECOND_START_ORDER_PROJECTION,
            POST_QMI_WLAN0_OPTIONAL_STAT_PROJECTION,
            NAS_AUTO_REGISTER_CONTINUITY_ORDER_PROJECTION,
            NAS_AUTO_REGISTER_VOICE_GATE_STATE_PROJECTION,
            POST_QMI_CELLULAR_FAILED_WAIT_TAIL_PROJECTION,
            IMS_WDS_SECOND_START_REJECTION_CLASS_PROJECTION,
        ]
        argv = [sys.executable, "-B", "-I", "-S", str(REDUCER), *program_args]
        success = subprocess.run(
            argv,
            input=v30_stream(strategy),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        self.assertEqual(success.returncode, 0, success.stderr)
        self.assertEqual(len(success.stdout.splitlines()), 132)

        missing = subprocess.run(
            [sys.executable, "-B", "-I", "-S", str(REDUCER), *program_args[:-1]],
            input=v30_stream(strategy),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        self.assertEqual(missing.returncode, 1)
        self.assertEqual(
            missing.stderr,
            b"native IMS diagnostic reduction failed code=experiment_contract\n",
        )
        for label, arguments in (
            ("wrong", [*program_args[:-1], "wrong-rejection-projection"]),
            (
                "swapped-v35",
                [*program_args[:-2], program_args[-1], program_args[-2]],
            ),
        ):
            with self.subTest(label=label):
                failed = subprocess.run(
                    [sys.executable, "-B", "-I", "-S", str(REDUCER), *arguments],
                    input=v30_stream(strategy),
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    check=False,
                )
                self.assertEqual(failed.returncode, 1)
                self.assertEqual(
                    failed.stderr,
                    b"native IMS diagnostic reduction failed "
                    b"code=nas_primary_projection_invalid\n",
                )

        row = next(
            row
            for row in v30_second_start_invalid_rows(strategy)
            if row[:3]
            == ("action-window", "start-rejected", "start-result")
        )
        for rejection_class in (
            "canonical-no-effect",
            "canonical-other-error",
            "noncanonical-rejected-pair",
        ):
            with self.subTest(rejection_class=rejection_class):
                failed = subprocess.run(
                    argv,
                    input=v36_invalid_stream(
                        strategy, row, rejection_class
                    ),
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    check=False,
                )
                self.assertEqual(failed.returncode, 1)
                self.assertEqual(
                    failed.stderr,
                    b"native IMS diagnostic reduction failed "
                    b"code=ims_wds_second_start_invalid "
                    b"boundary=action-window reason=start-rejected "
                    b"failed_check=start-result rejection_class="
                    + rejection_class.encode("ascii")
                    + b"\n",
                )
                for private in (
                    b"result=", b"error=", b"handle=", b"packet=",
                    b"wlan0", b"payload_stat", b"line=79",
                    b"failures=1", b"pid=", b"elapsed=",
                ):
                    self.assertNotIn(private, failed.stderr)

    def test_v37_wms_query_exact_order_projection_and_cli(self) -> None:
        source = v37_stream()
        projection = reduced_v37(source)
        self.assertEqual(projection["wms_transport_registration_success"], 1)
        self.assertEqual(len(projection), 133)
        self.assertEqual(len(V37_OUTPUT_ORDER), 133)
        wms_output_index = V37_OUTPUT_ORDER.index(
            "wms_transport_registration_success"
        )
        self.assertEqual(
            V37_OUTPUT_ORDER[wms_output_index],
            "wms_transport_registration_success",
        )
        self.assertEqual(
            V37_OUTPUT_ORDER[wms_output_index - 1],
            "ims_owner_post_dfs_settings_transaction",
        )
        self.assertEqual(
            PUBLIC_V37_CODE_ONLY_ERROR_CODES - PUBLIC_V36_CODE_ONLY_ERROR_CODES,
            {ErrorCode.WMS_TRANSPORT_REGISTRATION_CONTRACT},
        )
        self.assertEqual(
            PUBLIC_V37_STRUCTURED_ERROR_CODES,
            PUBLIC_V36_STRUCTURED_ERROR_CODES,
        )

        wms_line = WMS_TRANSPORT_REGISTRATION_SUCCESS + b"\n"
        pre_entry = b"imsa_pre_window phase=entry "
        first_pre = next(
            line + b"\n"
            for line in source.splitlines()
            if line.startswith(pre_entry)
        )
        without = source.replace(wms_line, b"", 1)
        malformed = (
            wms_line.replace(b"bytes=18", b"bytes=14"),
            wms_line.replace(b"bytes=18", b"bytes=018"),
            wms_line.replace(b"message=0x004a", b"message=0x004b"),
            wms_line.replace(b"status=0", b"status=1"),
            wms_line.replace(b"qmi_error=0", b"qmi_error=1"),
            wms_line.replace(b"registration_present=1", b"registration_present=0"),
            b"bootstrap domain=wms-transport-registration message=0x004a "
            b"transport_failed errno=110\n",
            wms_line[:-1] + b" extra=1\n",
            wms_line[:-1] + b"\r\n",
        )
        misplaced = (
            without.replace(SOLE_POST_DFS_SETTINGS, wms_line + SOLE_POST_DFS_SETTINGS, 1),
            without.replace(SOLE_POST_DFS_LINK, wms_line + SOLE_POST_DFS_LINK, 1),
            without.replace(first_pre, first_pre + wms_line, 1),
        )
        for label, damaged in (
            ("missing", without),
            ("duplicate", source.replace(wms_line, wms_line * 2, 1)),
            *((f"malformed-{index}", source.replace(wms_line, row, 1))
              for index, row in enumerate(malformed)),
            *((f"misplaced-{index}", row)
              for index, row in enumerate(misplaced)),
        ):
            with self.subTest(label=label), self.assertRaises(ReduceError) as caught:
                reduced_v37(damaged)
            self.assertEqual(
                caught.exception.code,
                ErrorCode.WMS_TRANSPORT_REGISTRATION_CONTRACT,
            )

        with self.assertRaises(ReduceError) as caught:
            reduced_v37(b"x" * (MAX_LINE_BYTES + 1) + b"\n" + source)
        self.assertEqual(caught.exception.code, ErrorCode.INPUT_LINE_BOUND)

        program_args = [
            WMS_TRANSPORT_REGISTRATION_EXPERIMENT,
            RESERVE_NAS_TAIL_STRATEGY,
            RESERVE_LATE_IMS_RS_STRATEGY,
            CLOSE_NAS_OWNER_AT_CUTOFF_STRATEGY,
            RESERVE_SECOND_SAME_OWNER_IMS_WDS_START_STRATEGY,
            V19_HOST_REDUCTION_CONTRACT,
            V30_CELLULAR_DONE_INVALID_PROJECTION,
            IMS_LINK_LIVENESS_PROJECTION,
            NAS_AUTO_REGISTER_ORDER_PROJECTION,
            STAGE0_PAYLOAD_COMPLETION_PROJECTION,
            NAS_OWNER_LIFETIME_PROJECTION,
            IMS_WDS_SECOND_START_PROJECTION,
            IMS_WDS_SECOND_START_ORDER_PROJECTION,
            POST_QMI_WLAN0_OPTIONAL_STAT_PROJECTION,
            NAS_AUTO_REGISTER_CONTINUITY_ORDER_PROJECTION,
            NAS_AUTO_REGISTER_VOICE_GATE_STATE_PROJECTION,
            POST_QMI_CELLULAR_FAILED_WAIT_TAIL_PROJECTION,
            IMS_WDS_SECOND_START_REJECTION_CLASS_PROJECTION,
            WMS_TRANSPORT_REGISTRATION_PROJECTION,
        ]
        completed = subprocess.run(
            [sys.executable, "-B", "-I", "-S", str(REDUCER), *program_args],
            input=source,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertEqual(len(completed.stdout.splitlines()), 133)


if __name__ == "__main__":
    unittest.main()
