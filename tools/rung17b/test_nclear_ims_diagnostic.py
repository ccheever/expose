#!/usr/bin/env python3

from __future__ import annotations

import ast
from io import BytesIO
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

from tools.rung17b import nclear_ims_admission as admission
from tools.rung17b import reduce_nclear_imss_enable as imss_edge_reducer
from tools.rung17b import reduce_nclear_native_ims as reducer
from tools.rung17b import test_nclear_ims_admission as admission_tests
from tools.rung17b.test_reduce_nclear_native_ims import (
    V26_INVALID_WLAN0_ABSENT,
    V29_SYSHEALTH_ACKNOWLEDGED_1,
    V29_SYSHEALTH_ACKNOWLEDGED_2,
    V29_SYSHEALTH_DONE_0,
    V29_SYSHEALTH_DONE_2,
    V29_SYSHEALTH_LAUNCHED,
    V29_SYSHEALTH_PUBLISHED,
    V29_SYSHEALTH_RECEIVE_FAILED_0,
    V29_SYSHEALTH_REPLY_FAILED,
    pre_wds_failure_marker,
    v17_pre_invalid,
    v19_action_invalid_marker,
    v19_action_invalid_stream,
    v19_continuity_invalid_stream,
    v19_no_action_stream,
    v19_readiness_invalid_marker,
    v19_readiness_invalid_stream,
    v19_replace_done_fields,
    v19_stream,
    v22_cellular_done_invalid_marker,
    v22_insert_cellular_done_marker,
    v22_replace_marker_field,
    v22_terminal_cellular_fixed_stream,
    v26_invalid_stream,
    v26_ims_link_liveness_invalid,
    v26_ims_link_liveness_terminal,
    v26_stream,
    v28_stream,
    v29_cellular_fixed_stream,
    v29_continuity_invalid_release_success_stream,
    v29_invalid_stream,
    v29_liveness_invalid_stream,
    v29_owner_invalid_rows,
    v29_readiness_invalid_stream,
    v29_relocate_syshealth_child_records,
    v29_stream,
    V30_SECOND_START_INVALID_CASES,
    V32_POST_QMI_WLAN0_STAT_SUCCESS,
    reduced_v30,
    v30_cellular_done_invalid_marker,
    v30_ims_wds_second_start_terminal,
    v30_invalid_stream,
    v30_nas_action_invalid_marker,
    v30_nas_action_invalid_stream,
    v30_second_start_invalid_rows,
    v30_stream,
    v36_invalid_stream,
    with_v30_successful_second_start,
    with_v28_pid1_completion,
    with_v29_clean_syshealth,
)


ROOT = Path(__file__).resolve().parents[2]
BUILDER = ROOT / "scripts/build-nothing-phone-nclear-rung17-cellular-probe-from-acm163.sh"
RUNNER = ROOT / "scripts/run-n-clear-rung17b-ims-diagnostic.sh"
IMSS_EDGE_RUNNER = ROOT / "scripts/run-n-clear-rung17b-imss-enable-edge.sh"
REDUCER = ROOT / "tools/rung17b/reduce_nclear_native_ims.py"
ADMISSION = ROOT / "tools/rung17b/nclear_ims_admission.py"
PRODUCER = ROOT / "src/phase0/nothing-builtin-init/payload/expose-qmi-cellular.c"
WIRE = ROOT / "src/phase0/nothing-builtin-init/payload/expose-qmi-wds-wire.h"
EXPOSE_TOOL = (
    ROOT / "src/phase0/nothing-builtin-init/payload/expose-tool.c"
)
PAYLOAD = (
    ROOT
    / "src/phase0/nothing-builtin-init/payload"
    / "expose-rung17b-n-clear-ims-diagnostic-target.rc"
)
V36_EXPERIMENT = (
    "ims-owner-quiet-pre-nas-reserve-tail-reserve-late-ims-rs-110s-"
    "close-nas-owner-at-cutoff-second-same-owner-ims-wds-start-quiet-"
    "final-read-only"
)
EXPERIMENT = admission.EXPERIMENT
V29_EXPERIMENT = (
    "ims-owner-quiet-pre-nas-reserve-tail-reserve-late-ims-rs-110s-"
    "nas-owner-lifetime-quiet-final-read-only"
)
NAS_STRATEGY = "reserve-nas-tail-24"
HOST_CONTRACT = "first-required-substep-qmi-error-class-detail-closed-v8"
CELLULAR_DONE_INVALID_PROJECTION = (
    "producer-marker-joined-closed-first-gate-pre-entry-blocker-"
    "ims-link-liveness-nas-owner-lifetime-ims-wds-second-start-no-raw-v5"
)
V29_CELLULAR_DONE_INVALID_PROJECTION = (
    "producer-marker-joined-closed-first-gate-pre-entry-blocker-"
    "ims-link-liveness-nas-owner-lifetime-no-raw-v4"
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
    "closed-checkpoint-subordinate-error-code-source-ordered-first-failed-"
    "check-no-raw-v1"
)
POST_QMI_CELLULAR_FAILED_WAIT_TAIL_PROJECTION = (
    "fixed-status1-buffered-wait-command-failed-line79-payload-done-"
    "failures1-stage0-exit-status1-values-validated-dropped-no-raw-v1"
)
IMS_WDS_SECOND_START_REJECTION_CLASS_PROJECTION = (
    "result1-error26-no-effect-result1-other-nonzero-error-"
    "noncanonical-rejected-pair-values-validated-dropped-no-raw-v1"
)
STRATEGIES = (
    "close-nas-owner-at-cutoff",
    "retain-nas-owner-through-continuity",
)
IMS_LINK_LIVENESS_STRATEGIES = (
    "reserve-late-ims-rs-once",
)
NAS_OWNER_LIFETIME_STRATEGIES = STRATEGIES
SECOND_START_STRATEGIES = (
    "reserve-second-same-owner-ims-wds-start",
    "send-second-same-owner-ims-wds-start-once",
)
V37_SECOND_START_STRATEGIES = (SECOND_START_STRATEGIES[0],)
IMSS_V2_CONTROL_POLICY = "target-disconnect-or-clean-state0-v2"
IMSS_V3_CONTROL_POLICY = "closed-parser-and-sentinel-v3"
IMSS_V2_EXPERIMENT = (
    "imss-registration-enable-idempotent-reassert-{arm}-"
    "target-disconnect-or-clean-control-no-dial-v2"
)
IMSS_V2_LABELS = {
    "reserve": (
        "174",
        "bootimg-nclear-rung17b-imss-registration-enable-v2-reserve-"
        "no-dial-from-acm163-174",
    ),
    "send": (
        "175",
        "bootimg-nclear-rung17b-imss-registration-enable-v2-send-"
        "no-dial-from-acm163-175",
    ),
}
IMSS_V3_EXPERIMENT = (
    "imss-registration-enable-idempotent-reassert-{arm}-"
    "closed-parser-and-sentinel-control-no-dial-v3"
)
IMSS_V3_LABELS = {
    "reserve": (
        "176",
        "bootimg-nclear-rung17b-imss-registration-enable-v3-reserve-"
        "no-dial-from-acm163-176",
    ),
    "send": (
        "177",
        "bootimg-nclear-rung17b-imss-registration-enable-v3-send-"
        "no-dial-from-acm163-177",
    ),
}
IMSS_V1_LABELS = {
    "reserve": (
        "172",
        "bootimg-nclear-rung17b-imss-registration-enable-reserve-"
        "no-dial-from-acm163-172",
    ),
    "send": (
        "173",
        "bootimg-nclear-rung17b-imss-registration-enable-send-"
        "no-dial-from-acm163-173",
    ),
}
IMSS_V2_IDENTITY_CONTRACT = (
    "imss_registration_enable_control_policy=" + IMSS_V2_CONTROL_POLICY,
    "imss_registration_enable_identity_schema="
    "target-disconnect-or-clean-control-v2",
    "causal_contract=true-to-true-imss-008f-reserve-vs-send-v2",
    "reserve_release_contract="
    "baseline-true-state0-target-disconnected-or-clean-timeout-v1",
    "treatment_matrix_contract=two-control-by-five-treatment-endpoints-v1",
    "wrapper_tail_contract=exact-buffered-wrapper-pid1-tail-through-eof-v1",
    "attempt_policy=one-physical-attempt-per-arm-no-retry-v1",
)
IMSS_V3_IDENTITY_CONTRACT = (
    "imss_registration_enable_control_policy=" + IMSS_V3_CONTROL_POLICY,
    "imss_registration_enable_identity_schema="
    "closed-parser-and-sentinel-control-v3",
    "causal_contract=true-to-true-imss-008f-reserve-vs-send-v2",
    "reserve_release_contract="
    "baseline-true-state0-target-disconnected-or-clean-timeout-v1",
    "treatment_matrix_contract=two-control-by-five-treatment-endpoints-v1",
    "wrapper_tail_contract=exact-buffered-wrapper-pid1-tail-through-eof-v1",
    "parser_contract=crlf-uint32-sentinels-pre-dispatch-tick-closed-v1",
    "reducer_failure_contract=single-allowlisted-code-no-raw-v1",
    "attempt_policy=one-physical-attempt-per-arm-no-retry-v1",
)
IMSS_V2_CANONICAL_MATRIX_ROWS = (
    "control_endpoint_1=target-disconnected-state0",
    "control_endpoint_2=survived-window-state0",
    "treatment_endpoint_1=target-disconnected-state0",
    "treatment_endpoint_2=survived-window-state0",
    "treatment_endpoint_3=target-disconnected-registration-progress",
    "treatment_endpoint_4=survived-window-registration-progress",
    "treatment_endpoint_5=registered-voice-ready",
    "comparison_matrix_rows=10",
    "comparison_matrix_01=control-target-disconnected-state0__treatment-"
    "target-disconnected-state0__comparison-same-target-endpoint__effect-neutral",
    "comparison_matrix_02=control-target-disconnected-state0__treatment-"
    "survived-window-state0__comparison-bearer-survival-progress__effect-progress",
    "comparison_matrix_03=control-target-disconnected-state0__treatment-"
    "target-disconnected-registration-progress__comparison-ims-progress-before-"
    "disconnect__effect-progress",
    "comparison_matrix_04=control-target-disconnected-state0__treatment-"
    "survived-window-registration-progress__comparison-ims-and-bearer-progress__"
    "effect-progress",
    "comparison_matrix_05=control-target-disconnected-state0__treatment-"
    "registered-voice-ready__comparison-registered-voice-ready__effect-ready",
    "comparison_matrix_06=control-survived-window-state0__treatment-"
    "target-disconnected-state0__comparison-bearer-regression__effect-regression",
    "comparison_matrix_07=control-survived-window-state0__treatment-"
    "survived-window-state0__comparison-same-clean-endpoint__effect-neutral",
    "comparison_matrix_08=control-survived-window-state0__treatment-"
    "target-disconnected-registration-progress__comparison-ims-progress-with-"
    "bearer-regression__effect-mixed",
    "comparison_matrix_09=control-survived-window-state0__treatment-"
    "survived-window-registration-progress__comparison-ims-registration-"
    "progress__effect-progress",
    "comparison_matrix_10=control-survived-window-state0__treatment-"
    "registered-voice-ready__comparison-registered-voice-ready__effect-ready",
)
IMSS_V3_REDUCER_FAILURE_CODES = (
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
    "wrapper-pre-ticks", "wrapper-snapshot-shape", "wrapper-snapshot-values",
    "wrapper-stage0-exit-shape", "wrapper-stage0-exit-values",
    "wrapper-status", "wrapper-tick-order", "wrapper-tick-shape",
    "wrapper-tick-start", "wrapper-tick-truncated", "wrapper-truncated",
)
V29_OWNER_INVALID_COMMON = (
    ("cutoff-action", "internal-contract", "terminal-progress"),
    ("cutoff-action", "clock-invalid", "action-origin"),
    ("cutoff-action", "deadline-missed", "action-deadline"),
    ("cutoff-action", "wds-drain-invalid", "entry-wds-drain"),
    ("cutoff-action", "wds-continuity-loss", "entry-wds-continuity"),
)
V29_OWNER_INVALID_PROJECTED = {
    "close-nas-owner-at-cutoff": (
        *V29_OWNER_INVALID_COMMON,
        ("cutoff-action", "owner-close-failed", "owner-action"),
        ("continuity-release", "internal-contract", "continuity-release"),
    ),
    "retain-nas-owner-through-continuity": (
        *V29_OWNER_INVALID_COMMON,
        ("cutoff-action", "internal-contract", "owner-action"),
        ("continuity-release", "internal-contract", "continuity-release"),
        (
            "continuity-release", "owner-close-failed",
            "continuity-release",
        ),
    ),
}


def liveness_strategy(value: str) -> str:
    del value
    return IMS_LINK_LIVENESS_STRATEGIES[0]

ACTION_INVALID_FIELDS = (
    "strategy", "slot", "boundary", "reason", "failed_check",
    "action_window_status", "nas_requests_sent", "nas_responses",
    "nas_transactions_reserved", "nas_slots_completed",
    "nas_drain_checkpoints", "nas_indications_consumed",
    "nas_legacy_registration_one", "nas_next_transaction", "owner_closed",
    "ims_wds_drains", "imsa_drain_checkpoints",
    "ims_wds_next_transaction", "imsa_next_transaction",
)
CONTINUITY_INVALID_FIELDS = (
    "strategy", "boundary", "result", "continuity_status",
    "final_slots_completed", "final_wds_drains", "status",
    "reconfiguration", "wrong_family", "recovered", "current_connected",
    "malformed", "drain", "cause_shape", "basic_end", "verbose_type",
    "verbose_end", "bearer_age_5s_bucket", "final_age_3s_bucket",
    "nas_next_transaction", "ims_wds_next_transaction",
    "imsa_next_transaction",
)
READINESS_INVALID_FIELDS = (
    "strategy", "slot", "boundary", "reason", "failed_check",
    "readiness_status", "slots_completed", "registration_requests",
    "voice_requests", "response_successes", "registration_ready",
    "voice_ready_wwan", "imsa_next_transaction",
)
CELLULAR_DONE_INVALID_FIELDS = (
    "strategy", "failed_gate", "pre_window_entry_blocker",
    "action_state", "action_slots_completed",
    "continuity_state", "continuity_result", "readiness_slots_completed",
    "dms_success", "imsa_pre_window_status", "post_general_wds_success",
    "nas_action_status", "ims_link_liveness_status",
    "nas_owner_lifetime_status",
    "ims_wds_second_start_status",
    "nas_continuity_status", "nas_readiness_status",
    "nas_serving_observation", "nas_legacy_registration_one",
    "expected_nas_legacy_registration_one", "cellular_fixed_failure",
)
PRE_INVALID_FIELDS = (
    "strategy", "slot", "boundary", "reason", "failed_check",
    "pre_window_status", "slots_completed", "imsa_drain_checkpoints",
    "ims_wds_drains", "imsa_registration_requests",
    "imsa_response_successes", "imsa_registration_present",
    "imsa_registration_nonzero", "imsa_next_transaction",
    "ims_wds_next_transaction",
)
PRE_WDS_INVALID_SUFFIX = (
    "status", "reconfiguration", "wrong_family", "recovered",
    "current_connected", "malformed", "drain", "cause_shape",
    "basic_end", "verbose_type", "verbose_end", "bearer_age_5s_bucket",
)


def action_invalid_overrides(**changes: object) -> dict[str, str]:
    values: dict[str, object] = {
        "slot": -1,
        "boundary": "prefix-open",
        "reason": "internal-contract",
        "failed_check": "internal-contract",
        "action_window_status": 1,
        "nas_requests_sent": 0,
        "nas_responses": 0,
        "nas_transactions_reserved": 0,
        "nas_slots_completed": 0,
        "nas_drain_checkpoints": 0,
        "nas_indications_consumed": 0,
        "nas_legacy_registration_one": 0,
        "nas_next_transaction": 1,
        "owner_closed": 0,
        "ims_wds_drains": 0,
        "imsa_drain_checkpoints": 0,
        "ims_wds_next_transaction": 8,
        "imsa_next_transaction": 3,
    }
    values.update(changes)
    return {name: str(value) for name, value in values.items()}


def cellular_done_invalid_overrides(**changes: object) -> dict[str, str]:
    values: dict[str, object] = {
        "failed_gate": "dms",
        "pre_window_entry_blocker": "not-reached",
        "action_state": "before-prefix",
        "action_slots_completed": 0,
        "continuity_state": "before-entry",
        "continuity_result": "absent",
        "readiness_slots_completed": 0,
        "dms_success": 0,
        "imsa_pre_window_status": 3,
        "post_general_wds_success": 0,
        "nas_action_status": 3,
        "ims_link_liveness_status": 3,
        "nas_owner_lifetime_status": 3,
        "ims_wds_second_start_status": 3,
        "nas_continuity_status": 4,
        "nas_readiness_status": 2,
        "nas_serving_observation": 1,
        "nas_legacy_registration_one": 0,
        "expected_nas_legacy_registration_one": 0,
        "cellular_fixed_failure": "none",
    }
    values.update(changes)
    return {name: str(value) for name, value in values.items()}


def continuity_invalid_overrides(**changes: object) -> dict[str, str]:
    values: dict[str, object] = {
        "boundary": "final-entry",
        "result": "infrastructure-invalid",
        "continuity_status": 1,
        "final_slots_completed": 0,
        "final_wds_drains": 0,
        "status": "connected",
        "reconfiguration": 0,
        "wrong_family": 0,
        "recovered": 0,
        "current_connected": 1,
        "malformed": 0,
        "drain": 1,
        "cause_shape": "none",
        "basic_end": "absent",
        "verbose_type": "absent",
        "verbose_end": "absent",
        "bearer_age_5s_bucket": "absent",
        "final_age_3s_bucket": "absent",
        "nas_next_transaction": 31,
        "ims_wds_next_transaction": 9,
        "imsa_next_transaction": 3,
    }
    values.update(changes)
    return {name: str(value) for name, value in values.items()}


def readiness_invalid_overrides(**changes: object) -> dict[str, str]:
    values: dict[str, object] = {
        "slot": -1,
        "boundary": "entry",
        "reason": "internal-contract",
        "failed_check": "entry-transaction",
        "readiness_status": 1,
        "slots_completed": 0,
        "registration_requests": 0,
        "voice_requests": 0,
        "response_successes": 0,
        "registration_ready": 0,
        "voice_ready_wwan": 0,
        "imsa_next_transaction": 3,
    }
    values.update(changes)
    return {name: str(value) for name, value in values.items()}


def pre_invalid_overrides(**changes: object) -> dict[str, str]:
    values: dict[str, object] = {
        "slot": -1,
        "boundary": "entry",
        "reason": "internal-contract",
        "failed_check": "internal-contract",
        "pre_window_status": 1,
        "slots_completed": 0,
        "imsa_drain_checkpoints": 0,
        "ims_wds_drains": 0,
        "imsa_registration_requests": 0,
        "imsa_response_successes": 0,
        "imsa_registration_present": 0,
        "imsa_registration_nonzero": 0,
        "imsa_next_transaction": 3,
        "ims_wds_next_transaction": 8,
    }
    values.update(changes)
    return {name: str(value) for name, value in values.items()}


def pre_wds_invalid_overrides(**changes: object) -> dict[str, str]:
    values: dict[str, object] = {
        **pre_invalid_overrides(
            reason="wds-drain",
            failed_check="entry-wds-drain",
            imsa_drain_checkpoints=1,
        ),
        "status": "connected",
        "reconfiguration": "0",
        "wrong_family": "0",
        "recovered": "0",
        "current_connected": "1",
        "malformed": "0",
        "drain": "1",
        "cause_shape": "none",
        "basic_end": "absent",
        "verbose_type": "absent",
        "verbose_end": "absent",
        "bearer_age_5s_bucket": "absent",
    }
    values.update({name: str(value) for name, value in changes.items()})
    return {name: str(value) for name, value in values.items()}


def embedded_python(shell: str, function_name: str) -> str:
    start = shell.index(function_name + "() {")
    body_start = shell.index("<<'PY'\n", start) + len("<<'PY'\n")
    body_end = shell.index("\nPY\n}", body_start)
    return shell[body_start:body_end] + "\n"


def v26_source(strategy: str, **kwargs: object) -> bytes:
    registration_ready = int(kwargs.pop("registration_ready", 1))
    voice_ready = int(kwargs.pop("voice_ready", 1))
    source = v29_stream(strategy, **kwargs)
    replacements = {
        b"nas_auto_register_readiness phase=slot strategy=reserve-nas-tail-24 "
        b"slot=0 boundary=slot-end query=registration response_success=1 "
        b"registration_ready=1 voice_ready_wwan=0": (
            b"nas_auto_register_readiness phase=slot "
            b"strategy=reserve-nas-tail-24 slot=0 boundary=slot-end "
            b"query=registration response_success=1 registration_ready="
            + str(registration_ready).encode("ascii")
            + b" voice_ready_wwan=0"
        ),
        b"nas_auto_register_readiness phase=slot strategy=reserve-nas-tail-24 "
        b"slot=1 boundary=slot-end query=voice response_success=1 "
        b"registration_ready=1 voice_ready_wwan=1": (
            b"nas_auto_register_readiness phase=slot "
            b"strategy=reserve-nas-tail-24 slot=1 boundary=slot-end "
            b"query=voice response_success=1 registration_ready="
            + str(registration_ready).encode("ascii")
            + b" voice_ready_wwan=" + str(voice_ready).encode("ascii")
        ),
        b"nas_auto_register_readiness phase=terminal "
        b"strategy=reserve-nas-tail-24 result=complete readiness_status=0 "
        b"slots_completed=2 registration_requests=1 voice_requests=1 "
        b"response_successes=2 registration_ready=1 voice_ready_wwan=1": (
            b"nas_auto_register_readiness phase=terminal "
            b"strategy=reserve-nas-tail-24 result=complete readiness_status=0 "
            b"slots_completed=2 registration_requests=1 voice_requests=1 "
            b"response_successes=2 registration_ready="
            + str(registration_ready).encode("ascii")
            + b" voice_ready_wwan=" + str(voice_ready).encode("ascii")
        ),
    }
    for old, new in replacements.items():
        if old in source:
            source = source.replace(old, new, 1)
    return source


def v26_upgrade_source(
    source: bytes,
    strategy: str,
    *,
    liveness_status: int,
    include_terminal: bool,
) -> bytes:
    """Lift a frozen v25 fixture into the v26 wire grammar."""
    if include_terminal:
        slot4 = next(
            line for line in source.splitlines()
            if line.startswith(
                b"nas_auto_register phase=slot "
                b"strategy=reserve-nas-tail-24 slot=4 "
            )
        )
        source = source.replace(
            slot4 + b"\n",
            v26_ims_link_liveness_terminal(liveness_strategy(strategy))
            + b"\n" + slot4 + b"\n",
            1,
        )
    insertion = (
        f"nas_action_status={liveness_status} "
        f"ims_link_liveness_status={liveness_status} "
        "nas_owner_lifetime_status=3 "
    ).encode("ascii")
    source = source.replace(
        f"nas_action_status={liveness_status} ".encode("ascii"),
        insertion,
        2,
    )
    return source


def reduced(strategy: str, **kwargs: object) -> bytes:
    selected_liveness = liveness_strategy(strategy)
    return reducer._reduce_v29_stream(
        BytesIO(v26_source(strategy, **kwargs)),
        V29_EXPERIMENT,
        NAS_STRATEGY,
        selected_liveness,
        strategy,
        HOST_CONTRACT,
        V29_CELLULAR_DONE_INVALID_PROJECTION,
        IMS_LINK_LIVENESS_PROJECTION,
        NAS_AUTO_REGISTER_ORDER_PROJECTION,
        STAGE0_PAYLOAD_COMPLETION_PROJECTION,
        NAS_OWNER_LIFETIME_PROJECTION,
    )


def reduced_current(strategy: str, **kwargs: object) -> bytes:
    registration_ready = int(kwargs.pop("registration_ready", 1))
    voice_ready = int(kwargs.pop("voice_ready", 1))
    source = v30_stream(strategy, **kwargs)
    replacements = {
        b"nas_auto_register_readiness phase=slot strategy=reserve-nas-tail-24 "
        b"slot=0 boundary=slot-end query=registration response_success=1 "
        b"registration_ready=1 voice_ready_wwan=0": (
            b"nas_auto_register_readiness phase=slot "
            b"strategy=reserve-nas-tail-24 slot=0 boundary=slot-end "
            b"query=registration response_success=1 registration_ready="
            + str(registration_ready).encode("ascii")
            + b" voice_ready_wwan=0"
        ),
        b"nas_auto_register_readiness phase=slot strategy=reserve-nas-tail-24 "
        b"slot=1 boundary=slot-end query=voice response_success=1 "
        b"registration_ready=1 voice_ready_wwan=1": (
            b"nas_auto_register_readiness phase=slot "
            b"strategy=reserve-nas-tail-24 slot=1 boundary=slot-end "
            b"query=voice response_success=1 registration_ready="
            + str(registration_ready).encode("ascii")
            + b" voice_ready_wwan=" + str(voice_ready).encode("ascii")
        ),
        b"nas_auto_register_readiness phase=terminal "
        b"strategy=reserve-nas-tail-24 result=complete readiness_status=0 "
        b"slots_completed=2 registration_requests=1 voice_requests=1 "
        b"response_successes=2 registration_ready=1 voice_ready_wwan=1": (
            b"nas_auto_register_readiness phase=terminal "
            b"strategy=reserve-nas-tail-24 result=complete readiness_status=0 "
            b"slots_completed=2 registration_requests=1 voice_requests=1 "
            b"response_successes=2 registration_ready="
            + str(registration_ready).encode("ascii")
            + b" voice_ready_wwan=" + str(voice_ready).encode("ascii")
        ),
    }
    for old, new in replacements.items():
        if old in source:
            source = source.replace(old, new, 1)
    return reducer.reduce_v31_stream(
        BytesIO(source),
        V36_EXPERIMENT,
        NAS_STRATEGY,
        IMS_LINK_LIVENESS_STRATEGIES[0],
        STRATEGIES[0],
        strategy,
        HOST_CONTRACT,
        CELLULAR_DONE_INVALID_PROJECTION,
        IMS_LINK_LIVENESS_PROJECTION,
        NAS_AUTO_REGISTER_ORDER_PROJECTION,
        STAGE0_PAYLOAD_COMPLETION_PROJECTION,
        NAS_OWNER_LIFETIME_PROJECTION,
        IMS_WDS_SECOND_START_PROJECTION,
        IMS_WDS_SECOND_START_ORDER_PROJECTION,
    )


def v37_summary_from_v36(summary: bytes) -> bytes:
    """Lift one frozen 132-field v36 projection into v37's field order."""
    rows = summary.decode("ascii").splitlines()
    if len(rows) != len(reducer.V36_OUTPUT_ORDER):
        raise AssertionError("historical summary field count changed")
    values: dict[str, str] = {}
    for expected, row in zip(reducer.V36_OUTPUT_ORDER, rows, strict=True):
        key, separator, value = row.partition("=")
        if separator != "=" or key != expected or key in values:
            raise AssertionError("historical summary field order changed")
        values[key] = value
    values["wms_transport_registration_success"] = "1"
    return (
        "".join(f"{key}={values[key]}\n" for key in reducer.V37_OUTPUT_ORDER)
    ).encode("ascii")


class NclearImsDiagnosticV29Test(unittest.TestCase):
    maxDiff = None

    @classmethod
    def setUpClass(cls) -> None:
        cls.builder = BUILDER.read_text(encoding="utf-8")
        cls.runner = RUNNER.read_text(encoding="utf-8")
        cls.imss_edge_runner = IMSS_EDGE_RUNNER.read_text(encoding="utf-8")
        cls.producer = PRODUCER.read_text(encoding="utf-8")
        cls.wire = WIRE.read_text(encoding="utf-8")
        cls.payload = PAYLOAD.read_text(encoding="utf-8")
        cls.payload_bytes = PAYLOAD.read_bytes()
        cls.bash = shutil.which("bash")
        if cls.bash is None:
            raise unittest.SkipTest("bash is unavailable")

    def run_imss_builder_selector(
        self,
        arguments: tuple[str, ...],
        environment_overrides: dict[str, str] | None = None,
    ) -> subprocess.CompletedProcess[str]:
        initialization_start = self.builder.index(
            'RUNG17B_IMS_DIAGNOSTIC="${RUNG17B_IMS_DIAGNOSTIC:-}"'
        )
        initialization_end = self.builder.index(
            '\nMODULE_SIGNING_CERTS_STATE_DIR=', initialization_start
        )
        parser_start = self.builder.index(
            'diagnostic_ims_wds_second_start_strategy_argument=""'
        )
        parser_end = self.builder.index("\ncommand -v jq", parser_start)
        mapping_start = self.builder.index(
            '        case "$RUNG17B_IMSS_REGISTRATION_ENABLE_CONTROL_POLICY:'
            '$RUNG17B_IMSS_REGISTRATION_ENABLE_ARM" in'
        )
        mapping_end = self.builder.index("\n        esac", mapping_start) + len(
            "\n        esac"
        )
        experiment_start = self.builder.index(
            'diagnostic_experiment="ims-owner-quiet-pre-nas-reserve-tail-'
        )
        experiment_end = self.builder.index(
            "\ndiagnostic_ims_link_liveness_packets_reserved=", experiment_start
        )
        shell = "\n".join(
            (
                "set -euo pipefail",
                'die() { printf "ERROR: %s\\n" "$*" >&2; exit 97; }',
                self.builder[initialization_start:initialization_end],
                self.builder[parser_start:parser_end],
                self.builder[mapping_start:mapping_end],
                self.builder[experiment_start:experiment_end],
                'printf "image_number=%s\\n" '
                '"$expected_diagnostic_image_number"',
                'printf "output_label=%s\\n" '
                '"$expected_diagnostic_output_label"',
                'printf "experiment=%s\\n" "$diagnostic_experiment"',
                'printf "control_policy=%s\\n" '
                '"$RUNG17B_IMSS_REGISTRATION_ENABLE_CONTROL_POLICY"',
            )
        )
        environment = {
            "LC_ALL": "C",
            "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
            "PYTHONDONTWRITEBYTECODE": "1",
        }
        if environment_overrides is not None:
            environment.update(environment_overrides)
        return subprocess.run(
            [self.bash, "-c", shell, "imss-builder-selector", *arguments],
            check=False,
            text=True,
            env=environment,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )

    def run_imss_builder_identity(
        self, arm: str, policy: str, experiment: str
    ) -> subprocess.CompletedProcess[str]:
        function_start = self.builder.index(
            "emit_imss_registration_enable_contract() {"
        )
        function_end = self.builder.index("\n}", function_start) + 2
        shell = "\n".join(
            (
                "set -euo pipefail",
                f'IMSS_REGISTRATION_ENABLE_CONTROL_POLICY_V2="{IMSS_V2_CONTROL_POLICY}"',
                f'IMSS_REGISTRATION_ENABLE_CONTROL_POLICY_V3="{IMSS_V3_CONTROL_POLICY}"',
                'RUNG17B_IMSS_REGISTRATION_ENABLE_ARM="$1"',
                'RUNG17B_IMSS_REGISTRATION_ENABLE_CONTROL_POLICY="$2"',
                'diagnostic_experiment="$3"',
                self.builder[function_start:function_end],
                "emit_imss_registration_enable_contract",
            )
        )
        return subprocess.run(
            [self.bash, "-c", shell, "imss-builder-identity", arm, policy,
             experiment],
            check=False,
            text=True,
            env={
                "LC_ALL": "C",
                "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
                "PYTHONDONTWRITEBYTECODE": "1",
            },
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )

    def run_imss_edge_failure_code_parser(
        self, payload: bytes
    ) -> subprocess.CompletedProcess[bytes]:
        function_start = self.imss_edge_runner.index(
            "read_reducer_failure_code() {"
        )
        function_end = self.imss_edge_runner.index(
            "\n}\n\ncapture_acm()", function_start
        ) + 2
        with tempfile.TemporaryDirectory() as directory:
            status_path = Path(directory) / "reducer-status.txt"
            status_path.write_bytes(payload)
            status_path.chmod(0o600)
            shell = "\n".join(
                (
                    "set -euo pipefail",
                    'PYTHON_LAUNCH=("$1" -I -S -B)',
                    self.imss_edge_runner[function_start:function_end],
                    'read_reducer_failure_code "$2"',
                )
            )
            return subprocess.run(
                [self.bash, "-c", shell, "imss-failure-code", sys.executable,
                 str(status_path)],
                check=False,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )

    def run_imss_edge_comparison(
        self, control: str, treatment: str
    ) -> subprocess.CompletedProcess[str]:
        function_start = self.imss_edge_runner.index(
            "comparison_for_endpoints() {"
        )
        function_end = self.imss_edge_runner.index(
            "\n}\n\nopen_and_lock_device()", function_start
        ) + 2
        shell = "\n".join(
            (
                "set -euo pipefail",
                self.imss_edge_runner[function_start:function_end],
                'comparison_for_endpoints "$1" "$2"',
            )
        )
        return subprocess.run(
            [self.bash, "-c", shell, "imss-comparison", control, treatment],
            check=False,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )

    def run_imss_edge_summary_verifier(
        self, arm: str, payload: bytes
    ) -> subprocess.CompletedProcess[bytes]:
        function_start = self.imss_edge_runner.index("verify_summary() {")
        function_end = self.imss_edge_runner.index(
            "\n}\n\nsummary_value()", function_start
        ) + 2
        with tempfile.TemporaryDirectory() as directory:
            summary_path = Path(directory) / "imss-summary.txt"
            summary_path.write_bytes(payload)
            shell = "\n".join(
                (
                    "set -euo pipefail",
                    'PYTHON_LAUNCH=("$1" -I -S -B)',
                    'ARM="$2"',
                    self.imss_edge_runner[function_start:function_end],
                    'verify_summary "$3"',
                )
            )
            return subprocess.run(
                [self.bash, "-c", shell, "imss-summary", sys.executable,
                 arm, str(summary_path)],
                check=False,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )

    def run_imss_edge_pair_manifest_verifier(
        self, arm: str, payload: bytes
    ) -> subprocess.CompletedProcess[bytes]:
        function_start = self.imss_edge_runner.index("verify_pair_manifest() {")
        function_end = self.imss_edge_runner.index(
            "\n}\n\nverify_reserve_pair()", function_start
        ) + 2
        hashes = tuple(str(index) * 64 for index in range(1, 8))
        with tempfile.TemporaryDirectory() as directory:
            manifest_path = Path(directory) / "pair-common.txt"
            manifest_path.write_bytes(payload)
            shell = "\n".join(
                (
                    "set -euo pipefail",
                    'PYTHON_LAUNCH=("$1" -I -S -B)',
                    'PAIR_MANIFEST="$2"',
                    'EXPECTED_PAIR_MANIFEST_SHA256="$3"',
                    'ARM="$4"',
                    'PAIR_REPO_COMMIT="$5"',
                    'EXPECTED_IMAGE_SHA256="$6"',
                    'EXPECTED_BUILD_IDENTITY_SHA256="$7"',
                    'EXPECTED_REDUCER_SHA256="$8"',
                    'EXPECTED_RUNNER_SHA256="$9"',
                    'STOCK_KERNEL_SHA256="${10}"',
                    self.imss_edge_runner[function_start:function_end],
                    "verify_pair_manifest",
                )
            )
            selected = hashes[0:2] if arm == "reserve" else hashes[2:4]
            return subprocess.run(
                [
                    self.bash, "-c", shell, "imss-pair", sys.executable,
                    str(manifest_path), hashlib.sha256(payload).hexdigest(), arm,
                    "a" * 40, *selected, hashes[4], hashes[5], hashes[6],
                ],
                check=False,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )

    def run_summary_contract(
        self, summary: bytes, strategy: str
    ) -> subprocess.CompletedProcess[str]:
        functions_start = self.runner.index("summary_value() {")
        functions_end = self.runner.index("\nfsync_paths() {", functions_start)
        validation_start = self.runner.index(
            'summary="$EVIDENCE_ROOT/ims-summary.txt"'
        )
        validation_end = self.runner.index(
            "# This is the last device observation", validation_start
        )
        shell = "\n".join(
            (
                "set -euo pipefail",
                'die() { printf "ERROR: %s\\n" "$*" >&2; exit 97; }',
                'EVIDENCE_ROOT="$1"',
                f'EXPECTED_NAS_TAIL_STRATEGY="{NAS_STRATEGY}"',
                f'EXPECTED_IMS_LINK_LIVENESS_STRATEGY="{IMS_LINK_LIVENESS_STRATEGIES[0]}"',
                'EXPECTED_NAS_OWNER_LIFETIME_STRATEGY="close-nas-owner-at-cutoff"',
                'expected_owner_tuple="1:0:1:1:1:1:0:0:1"',
                'EXPECTED_IMS_WDS_SECOND_START_STRATEGY="$2"',
                'case "$EXPECTED_IMS_WDS_SECOND_START_STRATEGY" in',
                '  reserve-second-same-owner-ims-wds-start) '
                'expected_second_start_tuple="1:0:1:1:2:1:0:0:0" ;;',
                '  *) exit 98 ;;',
                'esac',
                "PYTHON_LAUNCH=(/usr/bin/env -i LC_ALL=C PATH=/usr/bin:/bin "
                "PYTHONDONTWRITEBYTECODE=1 /usr/bin/python3 -I -S)",
                self.runner[functions_start:functions_end],
                self.runner[validation_start:validation_end],
                'printf "result=%s\\n" "$result"',
                'printf "registration_ready_boolean=%s\\n" '
                '"$registration_ready_boolean"',
                'printf "voice_ready_wwan_boolean=%s\\n" '
                '"$voice_ready_wwan_boolean"',
            )
        )
        with tempfile.TemporaryDirectory() as temporary:
            summary_path = Path(temporary) / "ims-summary.txt"
            summary_path.write_bytes(summary)
            return subprocess.run(
                [
                    self.bash, "-c", shell, "runner-summary-test", temporary,
                    strategy,
                ],
                check=False,
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )

    @staticmethod
    def status_record(
        code: str,
        fields: tuple[str, ...],
        strategy: str,
        overrides: dict[str, str] | None = None,
    ) -> bytes:
        overrides = {} if overrides is None else overrides
        values = []
        for name in fields:
            if name in overrides:
                value = overrides[name]
            elif name == "strategy":
                if code == "ims_link_liveness_invalid":
                    value = liveness_strategy(strategy)
                elif code == "imsa_pre_window_invalid":
                    value = strategy
                else:
                    value = NAS_STRATEGY
            elif name == "result":
                value = "infrastructure-invalid"
            else:
                value = "0"
            values.append(name + "=" + value)
        suffix = "" if not values else " " + " ".join(values)
        return (
            "native IMS diagnostic reduction failed code="
            + code
            + suffix
            + "\n"
        ).encode("ascii")

    def classify_status(
        self,
        status: bytes,
        summary: bytes = b"",
        selected_strategy: str | None = None,
        selected_second_start_strategy: str | None = None,
    ) -> str:
        if selected_strategy is None:
            selected_strategy = STRATEGIES[0]
        elif selected_strategy in IMS_LINK_LIVENESS_STRATEGIES:
            selected_strategy = STRATEGIES[0]
        elif selected_strategy in SECOND_START_STRATEGIES:
            selected_second_start_strategy = selected_strategy
            selected_strategy = STRATEGIES[0]
        if selected_second_start_strategy is None:
            selected_second_start_strategy = SECOND_START_STRATEGIES[0]
        body = embedded_python(self.runner, "classify_reducer_status")
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            os.chmod(root, 0o700)
            status_path = root / "reducer-status.txt"
            summary_path = root / "ims-summary.txt"
            status_path.write_bytes(status)
            summary_path.write_bytes(summary)
            os.chmod(status_path, 0o600)
            os.chmod(summary_path, 0o600)
            value = os.stat(root)
            identity = f"{value.st_dev}:{value.st_ino}"
            completed = subprocess.run(
                [
                    sys.executable,
                    "-c",
                    body,
                    str(root),
                    identity,
                    NAS_STRATEGY,
                    IMS_LINK_LIVENESS_STRATEGIES[0],
                    selected_strategy,
                    selected_second_start_strategy,
                ],
                check=False,
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )
            self.assertEqual(completed.returncode, 0, completed.stderr)
            return completed.stdout.strip()

    def reducer_failure(self, source: bytes, strategy: str) -> bytes:
        if strategy not in SECOND_START_STRATEGIES:
            try:
                reducer._reduce_v29_stream(
                    BytesIO(source), V29_EXPERIMENT, NAS_STRATEGY,
                    IMS_LINK_LIVENESS_STRATEGIES[0], strategy,
                    HOST_CONTRACT, V29_CELLULAR_DONE_INVALID_PROJECTION,
                    IMS_LINK_LIVENESS_PROJECTION,
                    NAS_AUTO_REGISTER_ORDER_PROJECTION,
                    STAGE0_PAYLOAD_COMPLETION_PROJECTION,
                    NAS_OWNER_LIFETIME_PROJECTION,
                )
            except reducer.ReduceError as error:
                detail = (
                    " " + error.detail
                    if error.code in reducer.PUBLIC_V29_STRUCTURED_ERROR_CODES
                    and hasattr(error, "detail")
                    else ""
                )
                return (
                    "native IMS diagnostic reduction failed code="
                    + error.code.value + detail + "\n"
                ).encode("ascii")
            self.fail("v29 failure fixture unexpectedly reduced")
        completed = subprocess.run(
            [
                sys.executable,
                "-B",
                "-I",
                "-S",
                str(REDUCER),
                V36_EXPERIMENT,
                NAS_STRATEGY,
                IMS_LINK_LIVENESS_STRATEGIES[0],
                STRATEGIES[0],
                strategy,
                HOST_CONTRACT,
                CELLULAR_DONE_INVALID_PROJECTION,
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
            ],
            input=source,
            check=False,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        self.assertEqual(completed.returncode, 1)
        self.assertEqual(completed.stdout, b"")
        self.assertNotIn(b"pre_strategy=", completed.stderr)
        self.assertNotIn(b"legacy_nas_attempts=", completed.stderr)
        return completed.stderr

    def failure_receipt_classifies(
        self, status: bytes, selected_strategy: str | None = None,
        selected_second_start_strategy: str | None = None,
    ) -> bool:
        if selected_strategy is None:
            selected_strategy = STRATEGIES[0]
        elif selected_strategy in IMS_LINK_LIVENESS_STRATEGIES:
            selected_strategy = STRATEGIES[0]
        elif selected_strategy in SECOND_START_STRATEGIES:
            selected_second_start_strategy = selected_strategy
            selected_strategy = STRATEGIES[0]
        if selected_second_start_strategy is None:
            selected_second_start_strategy = SECOND_START_STRATEGIES[0]
        body = embedded_python(self.runner, "persist_failure_receipt")
        declarations = body[:body.index("\ndef fail():")]
        namespace: dict[str, object] = {}
        exec(declarations, namespace)
        return bool(
            namespace["closed_reducer_status"](
                status, NAS_STRATEGY, IMS_LINK_LIVENESS_STRATEGIES[0],
                selected_strategy,
                selected_second_start_strategy,
            )
        )

    def test_shell_syntax_and_v37_host_contracts(self) -> None:
        for path in (BUILDER, RUNNER):
            with self.subTest(path=path.name):
                completed = subprocess.run(
                    [self.bash, "-n", str(path)],
                    check=False,
                    text=True,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                )
                self.assertEqual(completed.returncode, 0, completed.stderr)
        for token in (
            'BASE_INIT_SOURCE_COMMIT="c2b5bcecdefbbb0b215599554605aefeca97a93d"',
            'BASE_INIT_SOURCE_SHA256="12edc66f693204c854ae46133544c3a83a6553c8808eed4aa6cfae234b3be871"',
            "-DEXPOSE_ENABLE_STAGE0_POLL_NO_HANDOFF=1",
            "-DEXPOSE_STAGE0_DWELL_SECONDS=10",
            "-DEXPOSE_STAGE0_CONTROL_SECONDS=420",
            "-DEXPOSE_STAGE0_PAYLOAD_DISPATCH_DELAY_SECONDS=0",
            "-DEXPOSE_ENABLE_STAGE0_USB_CONTROL=1",
            "-DEXPOSE_ENABLE_STAGE0_USB_CONTROL_BIND=1",
            "-DEXPOSE_ENABLE_STAGE0_PAYLOAD=1",
        ):
            with self.subTest(stage0_source_contract=token):
                self.assertIn(token, self.builder)
        for forbidden in (
            "-DEXPOSE_ENABLE_STAGE0_USB_GADGET_NCM=1",
            "-DEXPOSE_ENABLE_STAGE0_USB_GADGET_HID=1",
            "-DEXPOSE_ENABLE_STAGE0_POLL_NO_HANDOFF_PANIC_EXIT=1",
        ):
            with self.subTest(stage0_source_default=forbidden):
                self.assertNotIn(forbidden, self.builder)
        for token in (
            "nclear-rung17b-ims-diagnostic-admission-v37",
            EXPERIMENT,
            HOST_CONTRACT,
            "EXPECTED_NAS_OWNER_LIFETIME_STRATEGY",
            "nclear-rung17b-ims-diagnostic-launch-v16",
            "nclear-rung17b-ims-diagnostic-failure-v16",
            "nclear-rung17b-ims-diagnostic-result-v19",
            "post_qmi_wlan0_optional_stat_projection",
            POST_QMI_WLAN0_OPTIONAL_STAT_PROJECTION,
            "nas_auto_register_continuity_order_projection",
            NAS_AUTO_REGISTER_CONTINUITY_ORDER_PROJECTION,
            "nas_auto_register_voice_gate_state_projection",
            NAS_AUTO_REGISTER_VOICE_GATE_STATE_PROJECTION,
            "post_qmi_cellular_failed_wait_tail_projection",
            POST_QMI_CELLULAR_FAILED_WAIT_TAIL_PROJECTION,
            "ims_wds_second_start_rejection_class_projection",
            IMS_WDS_SECOND_START_REJECTION_CLASS_PROJECTION,
            "ims_wds_second_start_rejection_class_field_position",
            "after-failed-check-universal-v1",
            "ims_wds_second_start_rejection_class_raw_retention",
            # Historical adapters retain the byte-for-byte v30 identity.
            "nclear-rung17b-ims-diagnostic-launch-v10",
            "nclear-rung17b-ims-diagnostic-failure-v10",
            "nclear-rung17b-ims-diagnostic-result-v13",
            "pdc_target_selector_contract=compile-time-minus1-call-admission-blocked-v1",
        ):
            self.assertIn(token, self.runner + ADMISSION.read_text())
        self.assertNotIn("EXPECTED_PRE_STRATEGY", self.runner)
        for stale_fact in (
            "nas_tail_pair_request_wire_delta",
            "nas_tail_pair_response_wire_delta",
            "nas_owner_lifetime_final_observer_delta",
            "nas_owner_lifetime_readiness_delta",
            "ims_link_liveness_owner_lifetime_delta",
            "ims_link_liveness_owner_lifetime_role",
            "ims_link_liveness_final_observer_delta",
            "nas_owner_lifetime_private_queue_contract",
        ):
            self.assertNotIn(stale_fact, self.builder + self.runner)
            self.assertNotIn(stale_fact, admission.COMMON_SAFETY)
        observer_role = (
            "fixed-common-primary-endpoint-observer-after-second-start-v1"
        )
        self.assertEqual(
            admission.COMMON_SAFETY[
                "ims_link_liveness_final_observer_role"
            ],
            observer_role,
        )
        self.assertIn(
            "ims_link_liveness_final_observer_role=" + observer_role,
            self.builder,
        )
        self.assertIn(
            '"ims_link_liveness_final_observer_role":', self.runner
        )
        self.assertNotIn("first-required-substep-qmi-error-class-detail-closed-v3", self.runner)
        self.assertNotIn("first-required-substep-qmi-error-class-detail-closed-v5", self.runner)
        self.assertNotIn("first-required-substep-qmi-error-class-detail-closed-v4", self.runner)
        self.assertNotIn("first-required-substep-qmi-error-class-detail-closed-v6", self.runner)
        self.assertNotIn("nclear-rung17b-ims-diagnostic-admission-v19", self.runner)
        self.assertNotIn("nclear-rung17b-ims-diagnostic-admission-v21", self.runner)
        self.assertEqual(reducer.HOST_REDUCTION_CONTRACT, HOST_CONTRACT)
        self.assertEqual(
            reducer.CELLULAR_DONE_INVALID_PROJECTION,
            CELLULAR_DONE_INVALID_PROJECTION,
        )
        self.assertEqual(
            reducer.IMS_LINK_LIVENESS_PROJECTION,
            IMS_LINK_LIVENESS_PROJECTION,
        )
        self.assertEqual(
            reducer.NAS_AUTO_REGISTER_ORDER_PROJECTION,
            NAS_AUTO_REGISTER_ORDER_PROJECTION,
        )
        self.assertEqual(
            reducer.STAGE0_PAYLOAD_COMPLETION_PROJECTION,
            STAGE0_PAYLOAD_COMPLETION_PROJECTION,
        )
        self.assertEqual(
            reducer.NAS_OWNER_LIFETIME_PROJECTION,
            NAS_OWNER_LIFETIME_PROJECTION,
        )
        self.assertEqual(
            reducer.IMS_WDS_SECOND_START_PROJECTION,
            IMS_WDS_SECOND_START_PROJECTION,
        )
        self.assertEqual(
            admission.COMMON_SAFETY["runner_child_status_contract"],
            "closed-reducer-primary-v3",
        )
        self.assertEqual(
            self.builder.count(
                "-DEXPOSE_RUNG17B_DIAGNOSTIC_PRE_WINDOW_ENTRY_BLOCKER=1"
            ),
            2,
        )
        capture_facts: dict[str, object] = {
            "acm_capture_completion_projection":
                "returned-transport-after-acm-closed-v9",
            "acm_capture_completion_transport_contract":
                "pinned-fastboot-or-full-exact-stock-after-acm-v1",
            "acm_capture_completion_requires_acm_observed": 1,
            "acm_capture_completion_descriptor_contract":
                "full-stage0-descriptor-single-tty-v1",
            "acm_capture_completion_eof_policy":
                "reader-0-or1-reenumerate-124-child-done-v1",
            "acm_capture_completion_default_deadline_seconds": 600,
            "acm_capture_completion_deadline_range_seconds": "240-600",
            "acm_capture_completion_modem_qmi_wire_delta": 0,
            "acm_capture_completion_treatment_schedule_delta": 0,
            "acm_capture_completion_raw_retention": "none",
        }
        for key, value in capture_facts.items():
            with self.subTest(capture_fact=key):
                self.assertEqual(admission.HOST_REDUCTION[key], value)
                self.assertIs(type(admission.HOST_REDUCTION[key]), type(value))
                self.assertNotIn(key, admission.COMMON_SAFETY)
                python_value = f'"{value}"' if isinstance(value, str) else str(value)
                self.assertRegex(
                    self.runner,
                    re.compile(
                        rf'"{re.escape(key)}"\s*:\s*'
                        rf'{re.escape(python_value)}'
                    ),
                )
        self.assertEqual(
            admission.HOST_REDUCTION["cellular_done_invalid_projection"],
            CELLULAR_DONE_INVALID_PROJECTION,
        )
        self.assertEqual(
            admission.HOST_REDUCTION["ims_link_liveness_projection"],
            IMS_LINK_LIVENESS_PROJECTION,
        )
        self.assertEqual(
            admission.HOST_REDUCTION["nas_auto_register_order_projection"],
            NAS_AUTO_REGISTER_ORDER_PROJECTION,
        )
        self.assertEqual(
            admission.HOST_REDUCTION[
                "stage0_payload_completion_projection"
            ],
            STAGE0_PAYLOAD_COMPLETION_PROJECTION,
        )
        self.assertEqual(
            admission.HOST_REDUCTION["nas_owner_lifetime_projection"],
            NAS_OWNER_LIFETIME_PROJECTION,
        )
        self.assertEqual(
            admission.HOST_REDUCTION["ims_wds_second_start_projection"],
            IMS_WDS_SECOND_START_PROJECTION,
        )
        self.assertNotIn(
            "nas_auto_register_order_projection", admission.COMMON_SAFETY
        )
        self.assertNotIn(
            "nas_auto_register_order_projection", self.builder
        )
        self.assertNotIn(
            "stage0_payload_completion_projection", admission.COMMON_SAFETY
        )
        self.assertNotIn(
            "stage0_payload_completion_projection", self.builder
        )
        self.assertNotIn(
            "nas_owner_lifetime_projection", admission.COMMON_SAFETY
        )
        self.assertNotIn("nas_owner_lifetime_projection", self.builder)
        self.assertNotIn(
            "ims_wds_second_start_projection", admission.COMMON_SAFETY
        )
        self.assertNotIn("ims_wds_second_start_projection", self.builder)
        self.assertNotIn("cellular_done_invalid_projection", admission.COMMON_SAFETY)
        self.assertNotIn("cellular_done_invalid_projection", self.builder)
        self.assertIn(
            '"cellular_done_invalid_projection":\n'
            '                "producer-marker-joined-closed-first-gate-pre-entry-blocker-ims-link-liveness-nas-owner-lifetime-ims-wds-second-start-no-raw-v5"',
            self.runner,
        )
        marker_facts = {
            "nas_action_terminal_failure_projection":
                "closed-first-gate-pre-entry-blocker-ims-link-liveness-nas-owner-lifetime-ims-wds-second-start-no-raw-v5",
            "nas_action_terminal_failure_causal_behavior_delta": 0,
            "nas_action_terminal_failure_report_line_delta": 1,
            "nas_action_terminal_failure_success_report_line_delta": 0,
            "nas_action_terminal_failure_qmi_wire_delta": 0,
            "nas_action_terminal_failure_marker_family":
                "nas-auto-register-cellular-done-invalid-v1",
            "nas_action_terminal_failure_field_order":
                "cellular-done-invalid-21-field-order-v5",
            "nas_action_terminal_failure_field_count": 21,
            "nas_action_terminal_failure_emission_cardinality":
                "exactly-one-on-projected-failure-otherwise-zero",
            "pre_window_entry_blocker_projection":
                "first-blocking-prefix-closed-enum-v1",
            "pre_window_entry_blocker_field": "pre_window_entry_blocker",
            "pre_window_entry_blocker_field_position": "after-failed-gate-v1",
            "pre_window_entry_blocker_values":
                "not-reached|ims-wds-prefix|dfs-policy-prefix|post-dfs-settings|none",
            "pre_window_entry_blocker_priority":
                "ims-wds-prefix-then-dfs-policy-prefix-then-post-dfs-settings-v1",
            "pre_window_entry_blocker_report_field_delta": 1,
            "pre_window_entry_blocker_qmi_wire_delta": 0,
            "pre_window_entry_blocker_schedule_delta": 0,
            "pre_window_entry_blocker_owner_lifetime_delta": 0,
            "pre_window_entry_blocker_raw_retention": "none",
        }
        for key, value in marker_facts.items():
            with self.subTest(marker_fact=key):
                self.assertEqual(admission.COMMON_SAFETY[key], value)
                emitted = f"{key}={value}"
                self.assertIn(f'echo "{emitted}"', self.builder)
                self.assertIn(f'"{key}=', self.runner)
        self.assertEqual(
            reducer.V30_CELLULAR_DONE_INVALID_MARKER_PREFIX,
            b"nas_auto_register_cellular_done phase=invalid ",
        )
        self.assertEqual(
            reducer.V30_CELLULAR_DONE_INVALID_MARKER_FAMILY,
            marker_facts["nas_action_terminal_failure_marker_family"],
        )
        self.assertEqual(
            reducer.V30_CELLULAR_DONE_INVALID_FIELD_ORDER,
            marker_facts["nas_action_terminal_failure_field_order"],
        )
        self.assertEqual(
            reducer.V30_CELLULAR_DONE_INVALID_FIELD_COUNT,
            marker_facts["nas_action_terminal_failure_field_count"],
        )
        self.assertEqual(
            reducer.V30_CELLULAR_DONE_INVALID_FIELD_COUNT,
            len(reducer.V30_CELLULAR_DONE_INVALID_FIELD_NAMES),
        )
        self.assertEqual(
            reducer.V30_CELLULAR_DONE_INVALID_CARDINALITY,
            marker_facts["nas_action_terminal_failure_emission_cardinality"],
        )
        for key, value in (
            ("payload_done_public_physical_lines", 81),
            ("payload_done_private_v18_physical_lines", 80),
            ("payload_done_normalization", "public-v19-to-private-v18-v1"),
        ):
            with self.subTest(safety=key):
                self.assertEqual(admission.COMMON_SAFETY[key], value)
                python_value = f'"{value}"' if isinstance(value, str) else str(value)
                self.assertIn(f'"{key}": {python_value}', self.runner)
                self.assertIn(f'"{key}={value}"', self.runner)

    def test_imss_v2_builder_selector_preserves_history_and_refuses_mixes(
        self,
    ) -> None:
        arm_option = "--imss-registration-enable-arm"
        policy_option = "--imss-registration-enable-control-policy"
        for arm, (image_number, output_label) in IMSS_V2_LABELS.items():
            with self.subTest(generation="v2", arm=arm):
                completed = self.run_imss_builder_selector(
                    (
                        arm_option, arm,
                        policy_option, IMSS_V2_CONTROL_POLICY,
                    ),
                    {"RUNG17B_IMS_DIAGNOSTIC": "1"},
                )
                self.assertNotEqual(completed.returncode, 0)
                self.assertIn(
                    "images 174/175 are historical; use frozen source commit "
                    "e22aaa554479ef9cb22f202e59d2486419a3e043",
                    completed.stderr,
                )
                self.assertIn(f"expected_diagnostic_image_number={image_number}",
                              self.builder)
                self.assertIn(f'expected_diagnostic_output_label="{output_label}"',
                              self.builder)

        for arm, (image_number, output_label) in IMSS_V3_LABELS.items():
            with self.subTest(generation="v3", arm=arm):
                completed = self.run_imss_builder_selector(
                    (
                        arm_option, arm,
                        policy_option, IMSS_V3_CONTROL_POLICY,
                    ),
                    {"RUNG17B_IMS_DIAGNOSTIC": "1"},
                )
                self.assertEqual(completed.returncode, 0, completed.stderr)
                self.assertEqual(
                    dict(row.split("=", 1) for row in completed.stdout.splitlines()),
                    {
                        "image_number": image_number,
                        "output_label": output_label,
                        "experiment": IMSS_V3_EXPERIMENT.format(arm=arm),
                        "control_policy": IMSS_V3_CONTROL_POLICY,
                    },
                )

        for arm, (image_number, output_label) in IMSS_V1_LABELS.items():
            with self.subTest(generation="v1", arm=arm):
                completed = self.run_imss_builder_selector(
                    (arm_option, arm), {"RUNG17B_IMS_DIAGNOSTIC": "1"}
                )
                self.assertNotEqual(completed.returncode, 0)
                self.assertIn(
                    "images 172/173 are historical; use frozen source commit "
                    "513ee9d30ce309aa8033f6f6fdebf2348c830cd4",
                    completed.stderr,
                )
                self.assertIn(f"expected_diagnostic_image_number={image_number}",
                              self.builder)
                self.assertIn(f'expected_diagnostic_output_label="{output_label}"',
                              self.builder)
                self.assertIn(
                    'diagnostic_experiment="imss-registration-enable-'
                    'idempotent-reassert-$RUNG17B_IMSS_REGISTRATION_ENABLE_ARM-'
                    'positive-imsa-no-dial"',
                    self.builder,
                )

        mixed_second_start = (
            arm_option, "reserve",
            policy_option, IMSS_V2_CONTROL_POLICY,
            "--ims-wds-second-start-strategy", SECOND_START_STRATEGIES[0],
        )
        refusal_cases = (
            (
                (policy_option,), {"RUNG17B_IMS_DIAGNOSTIC": "1"},
                "requires a value",
            ),
            (
                (policy_option, IMSS_V2_CONTROL_POLICY),
                {"RUNG17B_IMS_DIAGNOSTIC": "1"},
                "requires an explicit arm",
            ),
            (
                (arm_option, "reserve", policy_option, "wrong-policy"),
                {"RUNG17B_IMS_DIAGNOSTIC": "1"},
                "control-policy is invalid",
            ),
            (
                (
                    arm_option, "reserve",
                    policy_option, IMSS_V2_CONTROL_POLICY,
                    policy_option, IMSS_V2_CONTROL_POLICY,
                ),
                {"RUNG17B_IMS_DIAGNOSTIC": "1"},
                "must be passed exactly once",
            ),
            (
                mixed_second_start, {"RUNG17B_IMS_DIAGNOSTIC": "1"},
                "rejects historical second-Start selectors",
            ),
            (
                (arm_option, "reserve"),
                {
                    "RUNG17B_IMS_DIAGNOSTIC": "1",
                    "RUNG17B_IMSS_REGISTRATION_ENABLE_CONTROL_POLICY":
                        IMSS_V2_CONTROL_POLICY,
                },
                "conflicts with the inherited selector",
            ),
            (
                (
                    arm_option, "reserve",
                    policy_option, IMSS_V3_CONTROL_POLICY,
                ),
                {
                    "RUNG17B_IMS_DIAGNOSTIC": "1",
                    "RUNG17B_IMSS_REGISTRATION_ENABLE_CONTROL_POLICY":
                        IMSS_V2_CONTROL_POLICY,
                },
                "conflicts with the inherited selector",
            ),
            (
                (
                    arm_option, "reserve",
                    policy_option, IMSS_V2_CONTROL_POLICY,
                ),
                {},
                "valid only in IMS diagnostic mode",
            ),
        )
        for arguments, environment, expected_error in refusal_cases:
            with self.subTest(refusal=expected_error, arguments=arguments):
                completed = self.run_imss_builder_selector(
                    arguments, environment
                )
                self.assertNotEqual(completed.returncode, 0)
                self.assertIn(expected_error, completed.stderr)

    def test_imss_v2_builder_identity_emits_canonical_matrix_and_schemas(
        self,
    ) -> None:
        for arm in ("reserve", "send"):
            with self.subTest(generation="v2", arm=arm):
                completed = self.run_imss_builder_identity(
                    arm,
                    IMSS_V2_CONTROL_POLICY,
                    IMSS_V2_EXPERIMENT.format(arm=arm),
                )
                self.assertEqual(completed.returncode, 0, completed.stderr)
                rows = completed.stdout.splitlines()
                for contract_row in IMSS_V2_IDENTITY_CONTRACT:
                    self.assertEqual(rows.count(contract_row), 1)
                matrix_start = rows.index(IMSS_V2_CANONICAL_MATRIX_ROWS[0])
                self.assertEqual(
                    tuple(rows[
                        matrix_start:
                        matrix_start + len(IMSS_V2_CANONICAL_MATRIX_ROWS)
                    ]),
                    IMSS_V2_CANONICAL_MATRIX_ROWS,
                )
                self.assertEqual(
                    rows.count("runner_summary_schema=nclear-imss-enable-edge-v2"),
                    1,
                )
                self.assertEqual(
                    rows.count("runner_reducer_schema=nclear-imss-enable-edge-v2"),
                    1,
                )
                self.assertEqual(
                    rows.count("runner_success_summary_field_count=12"), 1
                )
                self.assertIn(
                    f"imss_registration_enable_set_requests="
                    f"{int(arm == 'send')}",
                    rows,
                )
                self.assertIn(
                    f"imss_registration_enable_transactions_reserved="
                    f"{int(arm == 'reserve')}",
                    rows,
                )

        for arm in ("reserve", "send"):
            with self.subTest(generation="v3", arm=arm):
                completed = self.run_imss_builder_identity(
                    arm,
                    IMSS_V3_CONTROL_POLICY,
                    IMSS_V3_EXPERIMENT.format(arm=arm),
                )
                self.assertEqual(completed.returncode, 0, completed.stderr)
                rows = completed.stdout.splitlines()
                for contract_row in IMSS_V3_IDENTITY_CONTRACT:
                    self.assertEqual(rows.count(contract_row), 1)
                matrix_start = rows.index(IMSS_V2_CANONICAL_MATRIX_ROWS[0])
                self.assertEqual(
                    tuple(rows[
                        matrix_start:
                        matrix_start + len(IMSS_V2_CANONICAL_MATRIX_ROWS)
                    ]),
                    IMSS_V2_CANONICAL_MATRIX_ROWS,
                )
                self.assertEqual(
                    rows.count("runner_summary_schema=nclear-imss-enable-edge-v3"),
                    1,
                )
                self.assertEqual(
                    rows.count("runner_reducer_schema=nclear-imss-enable-edge-v3"),
                    1,
                )
                self.assertEqual(
                    rows.count("runner_success_summary_field_count=12"), 1
                )
                self.assertNotIn(
                    "runner_summary_schema=nclear-imss-enable-edge-v2", rows
                )
                self.assertIn(
                    f"imss_registration_enable_set_requests="
                    f"{int(arm == 'send')}",
                    rows,
                )
                self.assertIn(
                    f"imss_registration_enable_transactions_reserved="
                    f"{int(arm == 'reserve')}",
                    rows,
                )

        for arm in ("reserve", "send"):
            with self.subTest(generation="v1", arm=arm):
                historical = self.run_imss_builder_identity(
                    arm,
                    "",
                    "imss-registration-enable-idempotent-reassert-"
                    f"{arm}-positive-imsa-no-dial",
                )
                self.assertEqual(historical.returncode, 0, historical.stderr)
                historical_rows = historical.stdout.splitlines()
                self.assertIn(
                    "runner_reducer_schema=nclear-imss-enable-edge-v1",
                    historical_rows,
                )
                self.assertIn(
                    "runner_success_summary_field_count=12", historical_rows
                )
                self.assertNotIn(
                    "runner_summary_schema=nclear-imss-enable-edge-v2",
                    historical_rows,
                )
                for row in (*IMSS_V2_IDENTITY_CONTRACT,
                            *IMSS_V3_IDENTITY_CONTRACT,
                            *IMSS_V2_CANONICAL_MATRIX_ROWS):
                    self.assertNotIn(row, historical_rows)

    def test_imss_v3_runner_failure_code_parser_is_exact_and_privacy_closed(
        self,
    ) -> None:
        self.assertEqual(
            frozenset(IMSS_V3_REDUCER_FAILURE_CODES),
            imss_edge_reducer.CONTRACT_CODES,
        )
        for code in IMSS_V3_REDUCER_FAILURE_CODES:
            with self.subTest(allowed=code):
                completed = self.run_imss_edge_failure_code_parser(
                    f"imss_enable_contract code={code}\n".encode("ascii")
                )
                self.assertEqual(completed.returncode, 0, completed.stderr)
                self.assertEqual(completed.stdout, f"{code}\n".encode("ascii"))

        rejected = (
            b"",
            b"imss_enable_contract\n",
            b"imss_enable_contract code=\n",
            b"imss_enable_contract code=not-allowlisted\n",
            b"imss_enable_contract code=arm",
            b"imss_enable_contract code=arm\r\n",
            b"imss_enable_contract code=arm\nsecond-line\n",
            b"prefix imss_enable_contract code=arm\n",
            b"imss_enable_contract code=arm\xff\n",
        )
        for payload in rejected:
            with self.subTest(rejected=payload):
                completed = self.run_imss_edge_failure_code_parser(payload)
                self.assertNotEqual(completed.returncode, 0)
                self.assertEqual(completed.stdout, b"")

        self.assertIn(
            'echo "reducer_failure_code=$REDUCER_FAILURE_CODE"',
            self.imss_edge_runner,
        )
        self.assertIn('REDUCER_FAILURE_CODE="absent"', self.imss_edge_runner)
        self.assertNotIn(
            'cat "$EVIDENCE_ROOT/reducer-status.txt"', self.imss_edge_runner
        )
        self.assertIn(
            'reducer_failure_contract=single-allowlisted-code-no-raw-v1',
            self.imss_edge_runner,
        )

    def test_imss_v3_preserves_v2_action_and_exact_runtime_matrix(self) -> None:
        for arm in ("reserve", "send"):
            with self.subTest(action=arm):
                v2 = self.run_imss_builder_identity(
                    arm, IMSS_V2_CONTROL_POLICY,
                    IMSS_V2_EXPERIMENT.format(arm=arm),
                )
                v3 = self.run_imss_builder_identity(
                    arm, IMSS_V3_CONTROL_POLICY,
                    IMSS_V3_EXPERIMENT.format(arm=arm),
                )
                self.assertEqual(v2.returncode, 0, v2.stderr)
                self.assertEqual(v3.returncode, 0, v3.stderr)
                v2_rows = v2.stdout.splitlines()
                v3_rows = v3.stdout.splitlines()
                v2_contract = v2_rows.index(IMSS_V2_IDENTITY_CONTRACT[0])
                v3_contract = v3_rows.index(IMSS_V3_IDENTITY_CONTRACT[0])
                # Row zero is the intentionally versioned experiment name.
                # Every modem-action identity byte before the policy block is
                # otherwise unchanged across v2 and v3.
                self.assertEqual(v2_rows[1:v2_contract], v3_rows[1:v3_contract])

        for row in IMSS_V2_CANONICAL_MATRIX_ROWS[8:]:
            match = re.fullmatch(
                r"comparison_matrix_[0-9]{2}=control-(.+)__treatment-(.+)"
                r"__comparison-(.+)__effect-(.+)",
                row,
            )
            self.assertIsNotNone(match, row)
            assert match is not None
            control, treatment, comparison, effect = match.groups()
            with self.subTest(control=control, treatment=treatment):
                completed = self.run_imss_edge_comparison(control, treatment)
                self.assertEqual(completed.returncode, 0, completed.stderr)
                self.assertEqual(completed.stdout, f"{comparison} {effect}\n")

        for row in (*IMSS_V3_IDENTITY_CONTRACT[:-1],
                    *IMSS_V2_CANONICAL_MATRIX_ROWS):
            self.assertIn(f'"{row}"', self.imss_edge_runner)
        self.assertIn('"attempt_policy=$ATTEMPT_POLICY"', self.imss_edge_runner)
        for schema in (
            "nclear-imss-enable-edge-v3",
            "nclear-imss-enable-edge-pair-v3",
            "nclear-imss-enable-edge-launch-v3",
            "nclear-imss-enable-edge-result-v3",
            "nclear-imss-enable-edge-commit-v3",
            "nclear-imss-enable-edge-failure-v3",
        ):
            self.assertIn(schema, self.imss_edge_runner)

    def test_imss_v3_runner_verifies_exact_summary_and_pair_manifest(self) -> None:
        reserve_summary = (
            b"schema=nclear-imss-enable-edge-v3\n"
            b"arm=reserve\n"
            b"baseline_enabled=1\n"
            b"set_requests=0\n"
            b"transactions_reserved=1\n"
            b"value_delta=0\n"
            b"imsa_pre_attempts=60\n"
            b"imsa_registration_max=0\n"
            b"imsa_state1_seen=0\n"
            b"imsa_state2_seen=0\n"
            b"imsa_voice_ready_wwan=0\n"
            b"outcome=target-disconnected\n"
        )
        send_summary = (
            b"schema=nclear-imss-enable-edge-v3\n"
            b"arm=send\n"
            b"baseline_enabled=1\n"
            b"set_requests=1\n"
            b"transactions_reserved=0\n"
            b"value_delta=0\n"
            b"imsa_pre_attempts=1\n"
            b"imsa_registration_max=2\n"
            b"imsa_state1_seen=0\n"
            b"imsa_state2_seen=1\n"
            b"imsa_voice_ready_wwan=1\n"
            b"outcome=registered-voice-ready\n"
        )
        for arm, payload in (("reserve", reserve_summary),
                             ("send", send_summary)):
            with self.subTest(summary=arm):
                completed = self.run_imss_edge_summary_verifier(arm, payload)
                self.assertEqual(completed.returncode, 0, completed.stderr)
                for invalid in (
                    payload.replace(b"edge-v3", b"edge-v2", 1),
                    payload.replace(b"\n", b"\r\n", 1),
                    payload + b"outcome=target-disconnected\n",
                ):
                    refused = self.run_imss_edge_summary_verifier(arm, invalid)
                    self.assertNotEqual(refused.returncode, 0)

        hashes = tuple(str(index) * 64 for index in range(1, 8))
        pair_rows = (
            "schema=nclear-imss-enable-edge-pair-v3",
            "repo_commit=" + "a" * 40,
            "reserve_image_sha256=" + hashes[0],
            "reserve_build_identity_sha256=" + hashes[1],
            "send_image_sha256=" + hashes[2],
            "send_build_identity_sha256=" + hashes[3],
            "reducer_sha256=" + hashes[4],
            "runner_sha256=" + hashes[5],
            "stock_kernel_sha256=" + hashes[6],
            "causal_contract=true-to-true-imss-008f-reserve-vs-send-v2",
            "reserve_release_contract="
            "baseline-true-state0-target-disconnected-or-clean-timeout-v1",
            "treatment_matrix_contract="
            "two-control-by-five-treatment-endpoints-v1",
            "wrapper_tail_contract="
            "exact-buffered-wrapper-pid1-tail-through-eof-v1",
            "parser_contract="
            "crlf-uint32-sentinels-pre-dispatch-tick-closed-v1",
            "reducer_failure_contract=single-allowlisted-code-no-raw-v1",
            "attempt_policy=one-physical-attempt-per-arm-no-retry-v1",
        )
        pair_payload = ("\n".join(pair_rows) + "\n").encode("ascii")
        for arm in ("reserve", "send"):
            with self.subTest(pair=arm):
                completed = self.run_imss_edge_pair_manifest_verifier(
                    arm, pair_payload
                )
                self.assertEqual(completed.returncode, 0, completed.stderr)

        invalid_pairs = (
            pair_payload.replace(b"pair-v3", b"pair-v2", 1),
            pair_payload.replace(
                b"parser_contract=crlf-uint32-sentinels-pre-dispatch-tick-"
                b"closed-v1\n", b"", 1
            ),
            pair_payload.replace(
                b"single-allowlisted-code-no-raw-v1",
                b"unclosed-raw-v0",
                1,
            ),
            pair_payload.replace(b"\n", b"\r\n", 1),
        )
        for payload in invalid_pairs:
            with self.subTest(invalid_pair=payload[:80]):
                completed = self.run_imss_edge_pair_manifest_verifier(
                    "reserve", payload
                )
                self.assertNotEqual(completed.returncode, 0)

    def test_builder_selector_is_exactly_once_and_cli_only_for_v36_v37(
        self,
    ) -> None:
        for token in (
            "--ims-wds-second-start-strategy",
            "diagnostic_ims_wds_second_start_strategy_argument_count",
            "--ims-wds-second-start-rejection-class-projection",
            "diagnostic_ims_wds_second_start_rejection_class_projection_"
            "argument_count",
            "expected_diagnostic_image_number=169",
            "expected_diagnostic_image_number=170",
            "expected_diagnostic_image_number=171",
            "bootimg-nclear-rung17b-ims-bootstrap-no-dial-diagnostic-"
            "from-acm163-169",
            "bootimg-nclear-rung17b-ims-bootstrap-no-dial-diagnostic-"
            "from-acm163-170",
            "bootimg-nclear-rung17b-ims-bootstrap-wms-transport-query-"
            "no-dial-from-acm163-171",
            "EXPOSE_RUNG17B_DIAGNOSTIC_NAS_AUTO_REGISTER_PACKAGE=1",
            "EXPOSE_RUNG17B_DIAGNOSTIC_NAS_TAIL_RESERVE24=1",
            "EXPOSE_RUNG17B_DIAGNOSTIC_IMSA_PRE_WINDOW_QUIET=1",
            "EXPOSE_RUNG17B_DIAGNOSTIC_IMS_LINK_LIVENESS_PACKAGE=1",
            "EXPOSE_RUNG17B_DIAGNOSTIC_IMS_LINK_LIVENESS_RESERVE_LATE_RS_ONCE=1",
            "EXPOSE_RUNG17B_DIAGNOSTIC_NAS_OWNER_LIFETIME_PACKAGE=1",
            "EXPOSE_RUNG17B_DIAGNOSTIC_NAS_OWNER_LIFETIME_CLOSE_AT_CUTOFF=1",
            "EXPOSE_RUNG17B_DIAGNOSTIC_IMS_WDS_SECOND_START_PACKAGE=1",
            "EXPOSE_RUNG17B_DIAGNOSTIC_IMS_WDS_SECOND_START_RESERVE=1",
            "EXPOSE_RUNG17B_DIAGNOSTIC_IMS_WDS_SECOND_START_SEND_ONCE=1",
            "EXPOSE_RUNG17B_DIAGNOSTIC_WMS_TRANSPORT_QUERY=1",
        ):
            self.assertIn(token, self.builder)
        exact_pair = (
            "--ims-wds-second-start-strategy",
            SECOND_START_STRATEGIES[0],
            "--ims-wds-second-start-rejection-class-projection",
            IMS_WDS_SECOND_START_REJECTION_CLASS_PROJECTION,
        )
        cases = (
            (
                {"RUNG17B_IMS_DIAGNOSTIC": "1"}, (),
                "requires --ims-wds-second-start-strategy",
            ),
            (
                {"RUNG17B_IMS_DIAGNOSTIC": "1"},
                exact_pair[:2],
                "requires --ims-wds-second-start-rejection-class-projection",
            ),
            (
                {"RUNG17B_IMS_DIAGNOSTIC": "1"},
                (
                    "--ims-wds-second-start-strategy", "bad",
                    *exact_pair[2:],
                ),
                "--ims-wds-second-start-strategy is invalid",
            ),
            (
                {"RUNG17B_IMS_DIAGNOSTIC": "1"},
                (*exact_pair[:3], "wrong-projection"),
                "--ims-wds-second-start-rejection-class-projection is invalid",
            ),
            (
                {"RUNG17B_IMS_DIAGNOSTIC": "1"},
                (
                    "--ims-wds-second-start-strategy",
                    SECOND_START_STRATEGIES[0],
                    "--ims-wds-second-start-strategy",
                    SECOND_START_STRATEGIES[0],
                    *exact_pair[2:],
                ),
                "exactly once",
            ),
            (
                {"RUNG17B_IMS_DIAGNOSTIC": "1"},
                (
                    *exact_pair,
                    "--ims-wds-second-start-rejection-class-projection",
                    IMS_WDS_SECOND_START_REJECTION_CLASS_PROJECTION,
                ),
                "exactly once",
            ),
            (
                {
                    "RUNG17B_IMS_DIAGNOSTIC": "1",
                    "RUNG17B_DIAGNOSTIC_IMS_WDS_SECOND_START_STRATEGY":
                        SECOND_START_STRATEGIES[1],
                },
                (
                    "--ims-wds-second-start-strategy",
                    SECOND_START_STRATEGIES[0],
                    *exact_pair[2:],
                ),
                "conflicts with the inherited selector",
            ),
            (
                {
                    "RUNG17B_IMS_DIAGNOSTIC": "1",
                    "RUNG17B_DIAGNOSTIC_IMS_WDS_SECOND_START_"
                    "REJECTION_CLASS_PROJECTION": "wrong-projection",
                },
                exact_pair,
                "conflicts with the inherited selector",
            ),
            (
                {},
                exact_pair,
                "IMS WDS second-Start selectors are valid only in IMS "
                "diagnostic mode",
            ),
            (
                {"RUNG17B_IMS_DIAGNOSTIC": "1"},
                ("--nas-owner-lifetime-strategy", STRATEGIES[0]),
                "rejected v29 selector",
            ),
            (
                {"RUNG17B_IMS_DIAGNOSTIC": "1"},
                ("--nas-tail-strategy", NAS_STRATEGY),
                "rejected v23-v25 selector",
            ),
            ({}, ("--unknown",), "unknown builder argument"),
        )
        for extra_environment, arguments, expected in cases:
            with self.subTest(arguments=arguments):
                environment = os.environ.copy()
                environment.update(extra_environment)
                completed = subprocess.run(
                    [self.bash, str(BUILDER), *arguments],
                    check=False,
                    text=True,
                    env=environment,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                )
                self.assertNotEqual(completed.returncode, 0)
                self.assertIn(expected, completed.stderr)

    def test_builder_identity_and_noncredit_share_v37_admission_contract(
        self,
    ) -> None:
        start = self.builder.index("emit_v36_diagnostic_contract() {")
        end = self.builder.index("\n}", start)
        block = self.builder[start:end]
        # The builder retains a field-minimal historical branch for auditing
        # v36 images.  Select only the v37 WMS-enabled branch plus the common
        # tail when comparing the fresh identity with the v37 admission.
        wms_else = block.index("    else\n")
        wms_fi = block.index("    fi\n", wms_else) + len("    fi\n")
        v37_block = block[:wms_else] + block[wms_fi:]
        emitted: dict[str, str] = {}
        for line in v37_block.splitlines():
            stripped = line.strip()
            if not stripped.startswith('echo "') or not stripped.endswith('"'):
                continue
            key, value = stripped[6:-1].split("=", 1)
            self.assertNotIn(key, emitted)
            emitted[key] = value
        for key, value in admission.V37_IDENTITY_COMMON_SAFETY.items():
            with self.subTest(key=key):
                if key == "ims_wds_second_start_rejection_class_projection":
                    self.assertEqual(
                        emitted[key],
                        "$RUNG17B_DIAGNOSTIC_IMS_WDS_SECOND_START_"
                        "REJECTION_CLASS_PROJECTION",
                    )
                    self.assertIn(
                        'IMS_WDS_SECOND_START_REJECTION_CLASS_PROJECTION="'
                        + str(value) + '"',
                        self.builder,
                    )
                elif key == "runner_success_summary_field_count":
                    self.assertEqual(
                        emitted[key],
                        "$diagnostic_runner_success_summary_field_count",
                    )
                    self.assertIn(
                        "diagnostic_runner_success_summary_field_count=133",
                        self.builder,
                    )
                else:
                    self.assertEqual(emitted[key], str(value))
        for host_only_key in (
            "ims_wds_second_start_order_projection",
            "post_qmi_wlan0_optional_stat_projection",
            "nas_auto_register_continuity_order_projection",
            "nas_auto_register_voice_gate_state_projection",
            "post_qmi_cellular_failed_wait_tail_projection",
            "wms_transport_registration_projection",
        ):
            with self.subTest(host_only_identity_key=host_only_key):
                self.assertNotIn(host_only_key, emitted)
                self.assertNotIn(host_only_key, admission.IDENTITY_KEYS)
                self.assertIn(host_only_key, admission.HOST_REDUCTION)
        projection_key = "ims_wds_second_start_rejection_class_projection"
        self.assertEqual(
            admission.V37_IDENTITY_COMMON_SAFETY[projection_key],
            admission.HOST_REDUCTION[projection_key],
        )
        self.assertIn(projection_key, admission.IDENTITY_KEYS)
        self.assertEqual(self.builder.count("emit_v36_diagnostic_contract"), 2)
        self.assertIn("emit_diagnostic_contract() {", self.builder)
        self.assertIn("emit_imss_registration_enable_contract", self.builder)
        self.assertIn("jq -Rn 'reduce inputs as $line", self.builder)
        self.assertNotIn("qmi_tx_wire_delta_from_v18", self.builder)

    def test_builder_proves_production_tu_v36_branches_before_link(self) -> None:
        for literal in (
            'AARCH64_NM="${AARCH64_NM:-aarch64-linux-gnu-nm}"',
            '"$AARCH64_CC" -E -P -Os -Wall -Wextra -Werror',
            'source.count(b"send_ims_link_liveness_router_solicitation")',
            'source.count(b"expose_qmi_ims_link_liveness_send_exact_packet_once")',
            'source.count(b"return (int)sendmsg(")',
            'source_input.count(b"return (int)sendmsg(") != 1',
            '"reserve-late-ims-rs-once": (0, 0, 0)',
            'b"close_nas_owner_at_cutoff_once"',
            'b"retain_nas_owner_through_continuity"',
            'b"release_retained_nas_owner_after_continuity_once"',
            '"close-nas-owner-at-cutoff": (2, 0, 0)',
            '"retain-nas-owner-through-continuity": (0, 2, 2)',
            '!= (2, 2, 2)',
            'b"run_ims_wds_second_start_slot5_action"',
            'b"pump_ims_wds_second_start_action_window"',
            'b"reserve_ims_wds_second_start_transaction"',
            'b"build_ims_wds_second_start_request"',
            'b"send_ims_wds_second_start_request_once"',
            'b"expose_qmi_ims_wds_second_start_request_is_exact"',
            '"reserve-second-same-owner-ims-wds-start": (2, 2, 2, 0, 0, 1)',
            '"send-second-same-owner-ims-wds-start-once": (2, 2, 0, 2, 2, 3)',
            'qmi_cellular_selector_proof_object="$tmp_lifecycle_dir/expose-qmi-cellular-selector-proof.o"',
            '"$AARCH64_CC" -static -c -Os -fno-inline -Wall -Wextra -Werror',
            '"$AARCH64_NM" -u "$qmi_cellular_object"',
            '"$AARCH64_NM" -a "$qmi_cellular_selector_proof_object"',
            'matches("reserve_ims_wds_second_start_transaction")',
            'matches("expose_qmi_ims_wds_second_start_request_is_exact")',
            '"reserve-second-same-owner-ims-wds-start": (1, 0, 0, 0)',
            '"send-second-same-owner-ims-wds-start-once": (0, 1, 1, 1)',
            'reserve-late-ims-rs-once:0)',
            'production QMI liveness sendmsg object contract changed',
            'production QMI second-Start selector-proof object contract changed',
        ):
            with self.subTest(literal=literal):
                self.assertIn(literal, self.builder)
        preprocess = self.builder.index(
            'qmi_cellular_preprocessed="$tmp_lifecycle_dir/expose-qmi-cellular.i"'
        )
        optimized_object_compile = self.builder.index(
            '"$AARCH64_CC" -static -c -Os -Wall -Wextra -Werror',
            preprocess,
        )
        object_gate = self.builder.index(
            '"$AARCH64_NM" -u "$qmi_cellular_object"',
            optimized_object_compile,
        )
        proof_object_compile = self.builder.index(
            '"$AARCH64_CC" -static -c -Os -fno-inline -Wall -Wextra -Werror',
            object_gate,
        )
        second_start_object_gate = self.builder.index(
            '"$AARCH64_NM" -a "$qmi_cellular_selector_proof_object"',
            proof_object_compile,
        )
        final_link = self.builder.index(
            '"$AARCH64_CC" -static -Os -s -Wall -Wextra -Werror',
            second_start_object_gate,
        )
        self.assertLess(preprocess, optimized_object_compile)
        self.assertLess(optimized_object_compile, object_gate)
        self.assertLess(object_gate, proof_object_compile)
        self.assertLess(proof_object_compile, second_start_object_gate)
        self.assertLess(second_start_object_gate, final_link)
        self.assertEqual(self.builder.count("-fno-inline"), 1)
        self.assertNotIn(
            '"expose_qmi_ims_wds_second_start_request_is_exact.exact"',
            self.builder,
        )
        optimized_object_block = self.builder[
            optimized_object_compile:proof_object_compile
        ]
        self.assertIn(
            '-o "$qmi_cellular_object" "$QMI_CELLULAR_SOURCE"',
            optimized_object_block,
        )
        self.assertIn(
            '"$AARCH64_NM" -u "$qmi_cellular_object"',
            optimized_object_block,
        )
        self.assertNotIn("-fno-inline", optimized_object_block)
        self.assertNotIn(
            "qmi_cellular_selector_proof_object", optimized_object_block
        )
        selector_proof_block = self.builder[
            proof_object_compile:second_start_object_gate
        ]
        self.assertIn(
            '-o "$qmi_cellular_selector_proof_object" "$QMI_CELLULAR_SOURCE"',
            selector_proof_block,
        )
        self.assertNotIn(
            '-o "$qmi_cellular_object" "$QMI_CELLULAR_SOURCE"',
            selector_proof_block,
        )
        final_link_line = self.builder[
            final_link:self.builder.index("\n", final_link)
        ]
        self.assertNotIn("-fno-inline", final_link_line)

    def test_producer_exact_wire_axis_schedule_and_markers(self) -> None:
        self.assertIn(
            "#define EXPOSE_RUNG17B_PDC_TARGET_SELECTOR (-1)",
            self.producer,
        )
        self.assertRegex(
            self.producer,
            re.compile(
                r"#if defined\(EXPOSE_RUNG17B_DIAGNOSTIC_NAS_OWNER_LIFETIME_PACKAGE\)\s*&&\s*\\\s*"
                r"EXPOSE_RUNG17B_PDC_TARGET_SELECTOR != -1\s*"
                r"#error \"v29 NAS owner lifetime is targetless and forbids call-target admission\""
            ),
        )
        self.assertEqual(
            self.producer.count("voice_prerequisites_ok ="), 1
        )
        self.assertIn(
            'printf("voice_dial_gate prerequisites_ok=%d\\n",\n'
            "        voice_prerequisites_ok);",
            self.producer,
        )
        for strategy in STRATEGIES:
            source_lines = v29_stream(strategy).splitlines()
            self.assertIn(
                b"voice_dial_gate prerequisites_ok=0", source_lines
            )
            call_done = next(
                line for line in source_lines
                if line.startswith(b"qmi_call_done ")
            )
            self.assertIn(b" prerequisites_ok=0 ", call_done)
            self.assertNotIn(
                b"voice_dial_gate prerequisites_ok=1", source_lines
            )
        for literal in (
            "#define EXPOSE_QMI_NAS_AUTO_REGISTER_SLOTS 7u",
            "#define EXPOSE_QMI_NAS_AUTO_REGISTER_SLOT_MS 9000u",
            "#define EXPOSE_QMI_NAS_AUTO_REGISTER_REQUEST_WINDOW_MS 900u",
            "#define EXPOSE_QMI_NAS_AUTO_REGISTER_RX_CUTOFF_MS 1000u",
            "#define EXPOSE_QMI_NAS_AUTO_REGISTER_TAIL_CUTOFF_MS 63000u",
            "#define EXPOSE_QMI_NAS_AUTO_REGISTER_HORIZON_MS 111000u",
            "#define EXPOSE_QMI_NAS_AUTO_REGISTER_RECEIVE_CAP 64u",
            "#define EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_RECEIVE_CAP 64u",
            "#define EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_INVALID_MARKER \\",
            '"nas_auto_register_cellular_done phase=invalid"',
            "#define EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_INVALID_FAMILY \\",
            '"nas-auto-register-cellular-done-invalid-v1"',
            "#define EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_INVALID_FIELD_ORDER \\",
            '"cellular-done-invalid-21-field-order-v5"',
            "#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_PRE_WINDOW_ENTRY_BLOCKER",
            "#define EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_INVALID_CARDINALITY \\",
            '"exactly-one-on-projected-failure-otherwise-zero"',
            "#define EXPOSE_QMI_NAS_AUTO_REGISTER_TREATMENT_TRANSACTION 6u",
            "#define EXPOSE_QMI_NAS_AUTO_REGISTER_COMMON_TAIL_FIRST_TRANSACTION 7u",
            "#define EXPOSE_QMI_NAS_AUTO_REGISTER_FINAL_TRANSACTION 31u",
            "#define EXPOSE_QMI_NAS_AUTO_REGISTER_POLL24_TOTAL_REQUESTS 29u",
            "#define EXPOSE_QMI_NAS_AUTO_REGISTER_POLL24_TOTAL_RESPONSES 29u",
            "#define EXPOSE_QMI_NAS_AUTO_REGISTER_POLL24_TOTAL_RESERVATIONS 1u",
            "#define EXPOSE_QMI_NAS_AUTO_REGISTER_RESERVE24_TOTAL_REQUESTS 5u",
            "#define EXPOSE_QMI_NAS_AUTO_REGISTER_RESERVE24_TOTAL_RESPONSES 5u",
            "#define EXPOSE_QMI_NAS_AUTO_REGISTER_RESERVE24_TOTAL_RESERVATIONS 25u",
            "EXPOSE_QMI_IMS_LINK_LIVENESS_FIRST_CONNECTED_AGE_MS 110000",
            "EXPOSE_QMI_IMS_LINK_LIVENESS_ACTION_DEADLINE_MS 100",
        ):
            self.assertIn(literal, self.wire)
        self.assertEqual(self.producer.count("return (int)sendmsg("), 1)
        voice_gate_helper = self.wire[
            self.wire.index(
                "static inline int expose_qmi_ims_link_liveness_voice_gate_complete("
            ) : self.wire.index(
                "\n}",
                self.wire.index(
                    "static inline int expose_qmi_ims_link_liveness_voice_gate_complete("
                ),
            ) + 2
        ]
        self.assertIn(
            "nas_action_status ==\n"
            "            EXPOSE_QMI_NAS_AUTO_REGISTER_ACTION_COMPLETE &&",
            voice_gate_helper,
        )
        self.assertIn(
            "liveness_status == EXPOSE_QMI_IMS_LINK_LIVENESS_COMPLETE",
            voice_gate_helper,
        )
        self.assertIn(
            "expose_qmi_ims_link_liveness_voice_gate_complete(\n"
            "            nas_action_status, ims_link_liveness_status)",
            self.producer,
        )
        for literal in (
            "static const uint8_t automatic_registration_tlv[] = {",
            "0x01u, 0x01u, 0x00u, 0x01u",
            "EXPOSE_QMI_NAS_INITIATE_NETWORK_REGISTER",
            "client.transaction++;",
            "progress.nas_transactions_reserved = 1u;",
            "nas_auto_register phase=prefix-terminal",
            "nas_auto_register phase=entry",
            "nas_auto_register phase=slot",
            "nas_auto_register phase=cutoff",
            "nas_auto_register_continuity phase=terminal",
            "continuity_status=%u",
            "nas_action_status=%d ims_link_liveness_status=%u nas_owner_lifetime_status=%u nas_continuity_status=%d",
            "ims_link_liveness phase=terminal",
            "first_connected_age_ms=110000",
            "EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_INVALID_MARKER",
            "expose_qmi_nas_auto_register_cellular_done_no_action",
            "expose_qmi_nas_auto_register_cellular_done_syshealth",
        ):
            self.assertIn(literal, self.producer)
        self.assertRegex(
            self.producer,
            re.compile(
                r"if \(slot == 0u\).*?if \(treatment_sends != 0\).*?"
                r"EXPOSE_QMI_NAS_INITIATE_NETWORK_REGISTER.*?else \{.*?"
                r"client\.transaction\+\+;",
                re.DOTALL,
            ),
        )
        self.assertRegex(
            self.producer,
            re.compile(
                r"if \(tail_sends != 0\).*?"
                r"send_and_receive_nas_auto_register_request.*?else \{.*?"
                r"progress\.nas_transactions_reserved\+\+;",
                re.DOTALL,
            ),
        )
        snapshot = self.producer.index(
            "expose_qmi_nas_auto_register_cellular_done_liveness_invalid("
        )
        teardown = self.producer.index(
            "if (retained_wds_client.fd >= 0)", snapshot
        )
        syshealth_stop = self.producer.index(
            "syshealth = stop_syshealth_server(syshealth_pid);", teardown
        )
        saved_precedence = self.producer.index(
            "if (cellular_done_projection_present == 0u &&", syshealth_stop
        )
        report = self.producer.index(
            "report_nas_auto_register_cellular_done_invalid(\n"
            "            &cellular_done_projection);",
            saved_precedence,
        )
        cellular_done = self.producer.index(
            'printf("qmi_cellular_done ', report
        )
        call_done = self.producer.index('printf("qmi_call_done ', cellular_done)
        self.assertLess(
            snapshot,
            teardown,
        )
        self.assertLess(teardown, syshealth_stop)
        self.assertLess(syshealth_stop, saved_precedence)
        self.assertLess(saved_precedence, report)
        self.assertLess(report, cellular_done)
        self.assertLess(cellular_done, call_done)
        bootstrap_result_start = self.producer.index(
            "#ifdef EXPOSE_RUNG17B_BOOTSTRAP_DIAGNOSTIC_ONLY", call_done
        )
        bootstrap_result_end = self.producer.index(
            "        final_result = 1;", bootstrap_result_start
        )
        bootstrap_result_block = self.producer[
            bootstrap_result_start:bootstrap_result_end
        ]
        owner_result_start = bootstrap_result_block.index(
            "#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_NAS_OWNER_LIFETIME_PACKAGE"
        )
        owner_result_end = bootstrap_result_block.index(
            "#endif", owner_result_start
        )
        owner_result_block = bootstrap_result_block[
            owner_result_start:owner_result_end
        ]
        self.assertIn(
            "            syshealth != 0 ||\n"
            "            nas_owner_lifetime_status !=\n"
            "                EXPOSE_QMI_NAS_OWNER_LIFETIME_COMPLETE ||",
            owner_result_block,
        )
        self.assertRegex(
            self.producer,
            re.compile(
                r"if \(cellular_done_projection_present != 0u\)\s+"
                r"report_nas_auto_register_cellular_done_invalid\(\s*"
                r"&cellular_done_projection\);\s*"
                r"#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_IMS_WDS_SECOND_START_PACKAGE\s*"
                r'printf\("qmi_cellular_done ',
            ),
        )
        self.assertEqual(
            len(re.findall(
                r"report_nas_auto_register_cellular_done_invalid\(\n"
                r"\s*&cellular_done_projection\);",
                self.producer,
            )),
            1,
        )
        blocker_start = self.wire.index(
            "expose_qmi_nas_auto_register_cellular_done_no_action_with_entry_blocker("
        )
        blocker_end = self.wire.index("\n#endif", blocker_start)
        blocker_body = self.wire[blocker_start:blocker_end]
        ims_first = blocker_body.index("if (ims_wds_prefix_result != 0)")
        dfs_second = blocker_body.index(
            "else if (dfs_policy_prefix_result != 0)", ims_first
        )
        settings_third = blocker_body.index(
            "else if (post_dfs_settings_result != 0)", dfs_second
        )
        unexplained_reject = blocker_body.index(
            "else {\n            return 0;", settings_third
        )
        self.assertLess(ims_first, dfs_second)
        self.assertLess(dfs_second, settings_third)
        self.assertLess(settings_third, unexplained_reject)
        marker_format = re.search(
            r"printf\(EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_INVALID_MARKER\n"
            r'\s+" (?P<fields>[^"\\]*(?:\\.[^"\\]*)*)\\n",',
            self.producer,
        )
        self.assertIsNotNone(marker_format)
        assert marker_format is not None
        self.assertEqual(
            tuple(re.findall(r"([a-z_]+)=%[su]", marker_format.group("fields"))),
            CELLULAR_DONE_INVALID_FIELDS,
        )

    def test_v36_reducer_projection_arguments_are_separate_and_closed(self) -> None:
        invocation = (
            '"$EXPECTED_NAS_TAIL_STRATEGY" "$EXPECTED_IMS_LINK_LIVENESS_STRATEGY" \\\n'
            '    "$EXPECTED_NAS_OWNER_LIFETIME_STRATEGY" \\\n'
            '    "$EXPECTED_IMS_WDS_SECOND_START_STRATEGY" \\\n'
            '    "$ADMITTED_HOST_REDUCTION_CONTRACT" \\\n'
            '    "$ADMITTED_CELLULAR_DONE_INVALID_PROJECTION" \\\n'
            '    "$ADMITTED_IMS_LINK_LIVENESS_PROJECTION" \\\n'
            '    "$ADMITTED_NAS_AUTO_REGISTER_ORDER_PROJECTION" \\\n'
            '    "$ADMITTED_STAGE0_PAYLOAD_COMPLETION_PROJECTION" \\\n'
            '    "$ADMITTED_NAS_OWNER_LIFETIME_PROJECTION" \\\n'
            '    "$ADMITTED_IMS_WDS_SECOND_START_PROJECTION" \\\n'
            '    "$ADMITTED_IMS_WDS_SECOND_START_ORDER_PROJECTION" \\\n'
            '    "$ADMITTED_POST_QMI_WLAN0_OPTIONAL_STAT_PROJECTION" \\\n'
            '    "$ADMITTED_NAS_AUTO_REGISTER_CONTINUITY_ORDER_PROJECTION" \\\n'
            '    "$ADMITTED_NAS_AUTO_REGISTER_VOICE_GATE_STATE_PROJECTION" \\\n'
            '    "$ADMITTED_POST_QMI_CELLULAR_FAILED_WAIT_TAIL_PROJECTION" \\\n'
            '    "$ADMITTED_IMS_WDS_SECOND_START_REJECTION_CLASS_PROJECTION" \\\n'
        )
        self.assertIn(invocation, self.runner)
        base = (
            V36_EXPERIMENT, NAS_STRATEGY, IMS_LINK_LIVENESS_STRATEGIES[0],
            STRATEGIES[0], SECOND_START_STRATEGIES[0], HOST_CONTRACT,
            CELLULAR_DONE_INVALID_PROJECTION, IMS_LINK_LIVENESS_PROJECTION,
            NAS_AUTO_REGISTER_ORDER_PROJECTION,
            STAGE0_PAYLOAD_COMPLETION_PROJECTION,
            NAS_OWNER_LIFETIME_PROJECTION, IMS_WDS_SECOND_START_PROJECTION,
            IMS_WDS_SECOND_START_ORDER_PROJECTION,
            POST_QMI_WLAN0_OPTIONAL_STAT_PROJECTION,
            NAS_AUTO_REGISTER_CONTINUITY_ORDER_PROJECTION,
            NAS_AUTO_REGISTER_VOICE_GATE_STATE_PROJECTION,
            POST_QMI_CELLULAR_FAILED_WAIT_TAIL_PROJECTION,
            IMS_WDS_SECOND_START_REJECTION_CLASS_PROJECTION,
        )
        cases: list[tuple[tuple[str, ...], str]] = [
            (base[:-1], "experiment_contract"),
            (("wrong-experiment", *base[1:]), "experiment_contract"),
            (
                (base[0], "poll-nas-tail-24", *base[2:]),
                "final_observation_strategy_contract",
            ),
            (
                (*base[:4], "wrong-strategy", *base[5:]),
                "final_observation_strategy_contract",
            ),
        ]
        for index, code in {
            5: "nas_primary_projection_invalid",
            6: "cellular_done_shape",
            7: "ims_link_liveness_shape",
            8: "nas_primary_projection_invalid",
            9: "nas_primary_projection_invalid",
            10: "nas_primary_projection_invalid",
            11: "nas_primary_projection_invalid",
            12: "nas_primary_projection_invalid",
            13: "nas_primary_projection_invalid",
            14: "nas_primary_projection_invalid",
            15: "nas_primary_projection_invalid",
            16: "nas_primary_projection_invalid",
            17: "nas_primary_projection_invalid",
        }.items():
            mutated = list(base)
            mutated[index] = "wrong-projection"
            cases.append((tuple(mutated), code))
        swapped = list(base)
        swapped[13], swapped[16] = swapped[16], swapped[13]
        cases.append((tuple(swapped), "nas_primary_projection_invalid"))
        swapped_final = list(base)
        swapped_final[16], swapped_final[17] = (
            swapped_final[17], swapped_final[16]
        )
        cases.append((tuple(swapped_final), "nas_primary_projection_invalid"))
        for arguments, expected_code in cases:
            with self.subTest(expected_code=expected_code):
                completed = subprocess.run(
                    [sys.executable, "-B", "-I", "-S", str(REDUCER), *arguments],
                    input=b"",
                    check=False,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                )
                self.assertEqual(completed.returncode, 1)
                self.assertEqual(completed.stdout, b"")
                self.assertEqual(
                    completed.stderr,
                    (
                        "native IMS diagnostic reduction failed code="
                        + expected_code + "\n"
                    ).encode("ascii"),
                )

    def test_v30_actual_success_wrapper_and_pid1_tail_preserve_projection(self) -> None:
        private_prefixes = (
            b"rung17b_general_data result=connected ",
            b"voice_dial_gate prerequisites_ok=0",
            b"EXPOSE payload event=payload_qmi_cellular_buffered_result ",
            b"EXPOSE payload event=payload_stat_optional_missing ",
            b"EXPOSE stage0 event=stage0_payload_exit ",
            b"EXPOSE stage0 event=stage0_control_payload_snapshot ",
            b"EXPOSE stage0 event=stage0_control_done ",
            b"EXPOSE stage0 event=stage0_control_dispatch ",
            b"EXPOSE stage0 event=stage0_control_begin ",
            b"EXPOSE stage0 event=stage0_payload_begin ",
            b"EXPOSE stage0 tick=",
            b"EXPOSE payload event=payload_enter ",
        )
        for strategy in SECOND_START_STRATEGIES:
            baseline = None
            for first_tick in (1, 2, 3):
                trigger_tick = first_tick - 1
                wrapper_prefix = (
                    f"EXPOSE stage0 tick={trigger_tick} "
                    "command=status|reboot|panic\n"
                    "EXPOSE stage0 event=stage0_control_dispatch "
                    f"tick={trigger_tick} by_name=72 usb_ready=1\n"
                    "EXPOSE stage0 event=stage0_control_begin "
                    f"trigger_tick={trigger_tick} seconds=420 metadata=1\n"
                    "EXPOSE stage0 event=stage0_payload_begin "
                    "tool=/expose-tool rc=/expose-rc timeout=420 "
                    "metadata=1 acm_fd=3\n"
                    "EXPOSE payload event=payload_enter "
                    "script=/expose-rc argc=2\n"
                ).encode("ascii")
                source = wrapper_prefix + v30_stream(
                    strategy,
                    result="target-disconnected",
                    boundary="slot-post-subslots",
                    slot=2,
                    first_tick=first_tick,
                )
                with self.subTest(
                    strategy=strategy, trigger_tick=trigger_tick
                ):
                    projected = reducer.reduce_stream(
                        BytesIO(source), V36_EXPERIMENT, NAS_STRATEGY,
                        IMS_LINK_LIVENESS_STRATEGIES[0], STRATEGIES[0],
                        strategy,
                        HOST_CONTRACT, CELLULAR_DONE_INVALID_PROJECTION,
                        IMS_LINK_LIVENESS_PROJECTION,
                        NAS_AUTO_REGISTER_ORDER_PROJECTION,
                        STAGE0_PAYLOAD_COMPLETION_PROJECTION,
                        NAS_OWNER_LIFETIME_PROJECTION,
                        IMS_WDS_SECOND_START_PROJECTION,
                    )
                    if baseline is None:
                        baseline = projected
                    self.assertEqual(projected, baseline)
                    self.assertEqual(projected.count(b"\n"), 132)
                    for private in private_prefixes:
                        self.assertNotIn(private, projected)

    def test_v30_pid1_completion_tail_failures_are_closed_and_classified(self) -> None:
        for strategy in SECOND_START_STRATEGIES:
            source = v30_stream(
                strategy,
                result="target-disconnected",
                boundary="slot-post-subslots",
                slot=2,
            )
            exit_prefix = b"EXPOSE stage0 event=stage0_payload_exit "
            exit_index = source.index(exit_prefix)
            lines = source.splitlines(keepends=True)
            exit_line = next(
                line for line in lines if line.startswith(exit_prefix)
            )
            snapshot_line = next(
                line for line in lines
                if line.startswith(
                    b"EXPOSE stage0 event=stage0_control_payload_snapshot "
                )
            )
            swapped = source.replace(
                exit_line + snapshot_line,
                snapshot_line + exit_line,
                1,
            )
            cases = (
                (
                    "missing-tail",
                    source[:exit_index],
                    "payload-exit",
                    "order",
                ),
                (
                    "reordered-exit-snapshot",
                    swapped,
                    "payload-exit",
                    "order",
                ),
                (
                    "exit-shape",
                    source.replace(b"pid=317", b"pid=0317", 1),
                    "payload-exit",
                    "shape",
                ),
                (
                    "exit-relation",
                    source.replace(
                        b"pid=317 timed_out=0 status=0",
                        b"pid=317 timed_out=1 status=0",
                        1,
                    ),
                    "payload-exit",
                    "relation",
                ),
                (
                    "snapshot-relation",
                    source.replace(
                        b"metadata_entries=18", b"metadata_entries=-2", 1
                    ),
                    "payload-snapshot",
                    "relation",
                ),
                (
                    "control-relation",
                    source.replace(b"seconds=420", b"seconds=419", 1),
                    "control-done",
                    "relation",
                ),
                (
                    "tick-shape",
                    source.replace(
                        b"tick=5 command=status|reboot|panic",
                        b"tick=5 command=status",
                        1,
                    ),
                    "tail-ticks",
                    "shape",
                ),
                (
                    "tick-relation",
                    source.replace(b"tick=5 command=", b"tick=6 command=", 1),
                    "tail-ticks",
                    "relation",
                ),
                (
                    "missing-final-tick",
                    source.replace(
                        b"EXPOSE stage0 tick=10 "
                        b"command=status|reboot|panic\n",
                        b"",
                        1,
                    ),
                    "tail-ticks",
                    "order",
                ),
                (
                    "post-terminal-extra",
                    source + b"EXPOSE stage0 tick=11 "
                    b"command=status|reboot|panic\n",
                    "terminal-eof",
                    "order",
                ),
            )
            for label, mutated, checkpoint, reason in cases:
                with self.subTest(strategy=strategy, case=label):
                    status = self.reducer_failure(mutated, strategy)
                    self.assertEqual(
                        status,
                        (
                            "native IMS diagnostic reduction failed "
                            "code=stage0_payload_completion_invalid "
                            f"checkpoint={checkpoint} reason={reason}\n"
                        ).encode("ascii"),
                    )
                    self.assertEqual(
                        self.classify_status(
                            status, selected_strategy=strategy
                        ),
                        "closed",
                    )
                    self.assertTrue(
                        self.failure_receipt_classifies(status, strategy)
                    )

    def test_payload_is_fixed_v19_no_dial_recipe(self) -> None:
        physical_lines = self.payload_bytes.splitlines(keepends=True)
        self.assertTrue(self.payload_bytes.endswith(b"\n"))
        self.assertNotIn(b"\r", self.payload_bytes)
        self.assertEqual(self.payload_bytes.count(b"\n"), 81)
        self.assertEqual(len(physical_lines), 81)
        self.assertTrue(all(line.endswith(b"\n") for line in physical_lines))
        self.assertEqual(
            reducer.V19_PAYLOAD_DONE,
            b"EXPOSE payload event=payload_done script=/expose-rc "
            b"lines=81 failures=0",
        )
        self.assertEqual(
            reducer.PAYLOAD_DONE,
            b"EXPOSE payload event=payload_done script=/expose-rc "
            b"lines=80 failures=0",
        )
        self.assertEqual(
            admission.COMMON_SAFETY["payload_done_public_physical_lines"],
            len(physical_lines),
        )
        self.assertEqual(
            admission.COMMON_SAFETY[
                "payload_done_private_v18_physical_lines"
            ],
            80,
        )
        commands = [
            line for line in self.payload.splitlines()
            if line and not line.startswith("#")
        ]
        self.assertEqual(
            sum("start-qmi-cellular-buffered ims_diagnostic" in line for line in commands),
            1,
        )
        self.assertEqual(
            sum("wait-qmi-cellular-buffered ims_diagnostic" in line for line in commands),
            1,
        )
        self.assertFalse(
            any(
                re.match(r"(?:optional:)?(?:voice-)?dial(?:[ :]|$)", line.lower())
                for line in commands
            )
        )
        self.assertIn("transactions 7 through 30 remain common", self.payload)
        self.assertIn("sent or reserved locally", self.payload)

    def test_v19_fixture_and_reducer_reject_wrong_public_payload_line_count(self) -> None:
        line_82 = reducer.V19_PAYLOAD_DONE.replace(b"lines=81", b"lines=82")
        for strategy in STRATEGIES:
            source = v26_source(strategy)
            with self.subTest(strategy=strategy, fixture="public-81"):
                self.assertEqual(source.count(reducer.V19_PAYLOAD_DONE), 1)
                self.assertNotIn(reducer.PAYLOAD_DONE, source)
                reduced(strategy)
            for label, marker in (
                ("private-80", reducer.PAYLOAD_DONE),
                ("public-82", line_82),
            ):
                with self.subTest(strategy=strategy, fixture=label):
                    status = self.reducer_failure(
                        source.replace(reducer.V19_PAYLOAD_DONE, marker, 1),
                        strategy,
                    )
                    self.assertEqual(
                        status,
                        b"native IMS diagnostic reduction failed "
                        b"code=nas_auto_register_continuity_order\n",
                    )

    def test_reducer_emits_exact_v30_order_for_each_arm_and_outcome(self) -> None:
        self.assertEqual(len(reducer.V30_OUTPUT_ORDER), 132)
        self.assertEqual(len(reducer.V29_OUTPUT_ORDER), 123)
        self.assertEqual(len(reducer.V28_OUTPUT_ORDER), 114)
        self.assertEqual(
            tuple(
                name for name in reducer.V23_OUTPUT_ORDER
                if name in {
                    "nas_tail_poll24_strategy",
                    "nas_tail_reserve24_strategy",
                    "nas_tail_transactions_reserved",
                    "nas_tail_groups",
                    "nas_tail_requests",
                    "nas_tail_responses",
                }
            ),
            (
                "nas_tail_poll24_strategy",
                "nas_tail_reserve24_strategy",
                "nas_tail_transactions_reserved",
                "nas_tail_groups",
                "nas_tail_requests",
                "nas_tail_responses",
            ),
        )
        outcomes = (
            ("survived", {}),
            (
                "target-disconnected",
                {"result": "target-disconnected", "boundary": "slot-post-subslots", "slot": 6},
            ),
            (
                "non-target",
                {"result": "non-target", "boundary": "slot-start", "slot": 4},
            ),
        )
        for strategy in SECOND_START_STRATEGIES:
            for result, kwargs in outcomes:
                with self.subTest(strategy=strategy, result=result):
                    output = reduced_current(strategy, **kwargs)
                    rows = output.decode("ascii").splitlines()
                    keys = tuple(row.split("=", 1)[0] for row in rows)
                    self.assertEqual(keys, reducer.V30_OUTPUT_ORDER)
                    self.assertNotIn("legacy_nas_terminal", keys)
                    self.assertNotIn("legacy_nas_attempts", keys)
                    values = dict(row.split("=", 1) for row in rows)
                    self.assertEqual(
                        int(values["nas_auto_register_total_requests"]),
                        5,
                    )
                    self.assertEqual(
                        int(values["nas_tail_transactions_reserved"]),
                        25,
                    )
                    expected_liveness = reducer.IMS_LINK_LIVENESS_STRATEGIES[
                        liveness_strategy(strategy)
                    ]
                    self.assertEqual(
                        int(values["ims_link_liveness_packets_reserved"]),
                        expected_liveness["reserve"],
                    )
                    self.assertEqual(
                        int(values["ims_link_liveness_packets_sent"]),
                        expected_liveness["send"],
                    )
                    expected_owner = reducer.NAS_OWNER_LIFETIME_STRATEGIES[
                        STRATEGIES[0]
                    ]
                    self.assertEqual(
                        tuple(
                            int(values[name])
                            for name in reducer.V29_NAS_OWNER_LIFETIME_OUTPUT_FIELDS
                        ),
                        (
                            expected_owner["close_at_cutoff"],
                            expected_owner["retain_through_continuity"],
                            1, 1, 1,
                            expected_owner["owner_closed_at_cutoff"],
                            expected_owner["owner_retained_at_cutoff"],
                            expected_owner[
                                "owner_released_after_continuity"
                            ],
                            1,
                        ),
                    )
                    expected_second = reducer.IMS_WDS_SECOND_START_STRATEGIES[
                        strategy
                    ]
                    self.assertEqual(
                        tuple(
                            int(values[name])
                            for name in reducer.V30_IMS_WDS_SECOND_START_OUTPUT_FIELDS
                        ),
                        (
                            expected_second["reserve"],
                            expected_second["send"],
                            1, 1, 2,
                            expected_second["reserve"],
                            expected_second["send"],
                            expected_second["response_successes"],
                            expected_second["accepted"],
                        ),
                    )

    def test_runner_accepts_all_reduced_outcomes_and_readiness_booleans(self) -> None:
        cases = []
        for strategy in V37_SECOND_START_STRATEGIES:
            for registration_ready in (0, 1):
                for voice_ready in (0, 1):
                    cases.append(
                        (
                            strategy,
                            v37_summary_from_v36(reduced_current(
                                strategy,
                                registration_ready=registration_ready,
                                voice_ready=voice_ready,
                            )),
                            "continuity-survived",
                            bool(registration_ready),
                            bool(voice_ready),
                        )
                    )
            cases.extend(
                (
                    (
                        strategy,
                        v37_summary_from_v36(reduced_current(
                            strategy,
                            result="target-disconnected",
                            boundary="slot-post-subslots",
                            slot=6,
                        )),
                        "primary-disconnect-observed",
                        False,
                        False,
                    ),
                    (
                        strategy,
                        v37_summary_from_v36(reduced_current(
                            strategy,
                            result="non-target",
                            boundary="slot-start",
                            slot=4,
                        )),
                        "non-target-semantic-observed",
                        False,
                        False,
                    ),
                )
            )
        for strategy, summary, outcome, registration, voice in cases:
            with self.subTest(strategy=strategy, outcome=outcome):
                completed = self.run_summary_contract(summary, strategy)
                self.assertEqual(completed.returncode, 0, completed.stderr)
                self.assertIn("result=" + outcome, completed.stdout)
                self.assertIn(
                    "registration_ready_boolean=" + str(registration).lower(),
                    completed.stdout,
                )
                self.assertIn(
                    "voice_ready_wwan_boolean=" + str(voice).lower(),
                    completed.stdout,
                )

    def test_runner_rejects_reordered_mutated_and_cross_arm_summaries(self) -> None:
        clean = v37_summary_from_v36(
            reduced_current(SECOND_START_STRATEGIES[0])
        )
        send_clean = v37_summary_from_v36(
            reduced_current(SECOND_START_STRATEGIES[1])
        )
        rows = clean.splitlines(keepends=True)
        reordered = b"".join((rows[1], rows[0], *rows[2:]))
        mutated = clean.replace(
            b"nas_auto_register_total_requests=5\n",
            b"nas_auto_register_total_requests=6\n",
            1,
        )
        reserve_latch = clean.replace(
            b"ims_wds_second_start_reserve_strategy=1\n",
            b"ims_wds_second_start_reserve_strategy=0\n",
            1,
        )
        wms_zero = clean.replace(
            b"wms_transport_registration_success=1\n",
            b"wms_transport_registration_success=0\n",
            1,
        )
        leading_zero_unused = clean.replace(
            b"voice_dial_disabled_records=0\n",
            b"voice_dial_disabled_records=00\n",
            1,
        )
        leading_zero_range = clean.replace(
            b"nas_auto_register_indications_consumed=0\n",
            b"nas_auto_register_indications_consumed=00\n",
            1,
        )
        leading_zero_exact = clean.replace(
            b"qmi_begin=1\n", b"qmi_begin=01\n", 1
        )
        unicode_digit = clean.replace(
            b"voice_dial_disabled_records=0\n",
            "voice_dial_disabled_records=٠\n".encode("utf-8"),
            1,
        )
        for label, summary, strategy in (
            ("reordered", reordered, SECOND_START_STRATEGIES[0]),
            ("mutated", mutated, SECOND_START_STRATEGIES[0]),
            ("cross-arm", send_clean, SECOND_START_STRATEGIES[0]),
            ("reserve-latch", reserve_latch, SECOND_START_STRATEGIES[0]),
            ("wms-zero", wms_zero, SECOND_START_STRATEGIES[0]),
            ("leading-zero-unused", leading_zero_unused, SECOND_START_STRATEGIES[0]),
            ("leading-zero-range", leading_zero_range, SECOND_START_STRATEGIES[0]),
            ("leading-zero-exact", leading_zero_exact, SECOND_START_STRATEGIES[0]),
            ("unicode-digit", unicode_digit, SECOND_START_STRATEGIES[0]),
        ):
            with self.subTest(label=label):
                completed = self.run_summary_contract(summary, strategy)
                self.assertNotEqual(completed.returncode, 0)

    def test_closed_status_classifier_binds_v19_detail_order(self) -> None:
        exact = (
            ("nas_auto_register_invalid", ACTION_INVALID_FIELDS),
            ("nas_auto_register_continuity_invalid", CONTINUITY_INVALID_FIELDS),
            ("nas_auto_register_readiness_invalid", READINESS_INVALID_FIELDS),
        )
        for strategy in STRATEGIES:
            for code, fields in exact:
                with self.subTest(strategy=strategy, code=code):
                    overrides = (
                        action_invalid_overrides()
                        if code == "nas_auto_register_invalid"
                        else continuity_invalid_overrides()
                        if code == "nas_auto_register_continuity_invalid"
                        else readiness_invalid_overrides()
                    )
                    record = self.status_record(
                        code, fields, strategy, overrides
                    )
                    self.assertEqual(self.classify_status(record), "closed")
                    self.assertTrue(self.failure_receipt_classifies(record))
                    swapped = (*fields[:1], fields[2], fields[1], *fields[3:])
                    self.assertEqual(
                        self.classify_status(
                            self.status_record(code, swapped, strategy)
                        ),
                        "invalid",
                    )
        pre = self.status_record(
            "imsa_pre_window_invalid",
            PRE_INVALID_FIELDS,
            "quiet-imsa-rx-60x1s",
            pre_invalid_overrides(),
        )
        self.assertEqual(self.classify_status(pre), "closed")
        pre_wds = self.status_record(
            "imsa_pre_window_invalid",
            PRE_INVALID_FIELDS + PRE_WDS_INVALID_SUFFIX,
            "quiet-imsa-rx-60x1s",
            pre_wds_invalid_overrides(),
        )
        self.assertEqual(self.classify_status(pre_wds), "closed")
        pre_imsa = self.status_record(
            "imsa_pre_window_invalid",
            PRE_INVALID_FIELDS
            + (
                "entry_imsa_drain_failure_class",
                "entry_imsa_indications_consumed",
            ),
            "quiet-imsa-rx-60x1s",
            pre_invalid_overrides(
                reason="imsa-drain",
                failed_check="entry-imsa-drain",
                entry_imsa_drain_failure_class="receive-transport",
                entry_imsa_indications_consumed=0,
            ),
        )
        self.assertEqual(self.classify_status(pre_imsa), "closed")
        self.assertEqual(
            self.classify_status(
                self.status_record(
                    "imsa_pre_window_invalid",
                    PRE_INVALID_FIELDS + PRE_WDS_INVALID_SUFFIX,
                    "quiet-imsa-rx-60x1s",
                    pre_wds_invalid_overrides(
                        reason="imsa-drain",
                        failed_check="entry-imsa-drain",
                    ),
                )
            ),
            "invalid",
        )
        for unreachable in (
            "imsa_final_observation_invalid",
            "ims_owner_passive_connect_invalid",
            "ims_wds_continuity_invalid",
        ):
            with self.subTest(unreachable=unreachable):
                self.assertEqual(
                    self.classify_status(
                        self.status_record(unreachable, ("boundary",), "0")
                    ),
                    "invalid",
                )
                self.assertEqual(
                    self.classify_status(
                        self.status_record(unreachable, (), "0")
                    ),
                    "invalid",
                )
        self.assertEqual(
            self.classify_status(
                b"native IMS diagnostic reduction failed "
                b"code=nas_auto_register_order\n"
            ),
            "invalid",
        )
        self.assertEqual(
            self.classify_status(
                b"native IMS diagnostic reduction failed "
                b"code=nas_auto_register_order "
                b"checkpoint=action-slot-state "
                b"subordinate_code=nas_auto_register_order\n"
            ),
            "closed",
        )
        mixed = (
            b"native IMS diagnostic reduction failed code=begin_contract "
            b"pre_strategy=quiet-imsa-rx-60x1s\n"
        )
        self.assertEqual(self.classify_status(mixed), "invalid")

    def test_v23_continuity_readiness_and_pre_reachability_is_exact(self) -> None:
        def classified(
            code: str,
            fields: tuple[str, ...],
            strategy: str,
            overrides: dict[str, str],
            selected_strategy: str | None = None,
        ) -> tuple[str, bool]:
            record = self.status_record(code, fields, strategy, overrides)
            return (
                self.classify_status(record, selected_strategy=selected_strategy),
                self.failure_receipt_classifies(record, selected_strategy),
            )

        continuity_valid = (
            ("final-entry-clean-drain", continuity_invalid_overrides()),
            (
                "slot-zero-clean-no-drain",
                continuity_invalid_overrides(
                    boundary="slot-start", drain=0,
                ),
            ),
            (
                "slot-post-nonconnected",
                continuity_invalid_overrides(
                    boundary="slot-post-subslots",
                    final_slots_completed=7,
                    final_wds_drains=15,
                    status="disconnected",
                    current_connected=0,
                    drain=1,
                    bearer_age_5s_bucket=18,
                    final_age_3s_bucket=7,
                ),
            ),
        )
        continuity_invalid = (
            (
                "bad-boundary",
                continuity_invalid_overrides(boundary="bogus"),
            ),
            (
                "bearer-below-position-floor",
                continuity_invalid_overrides(
                    boundary="slot-post-subslots",
                    final_slots_completed=7,
                    final_wds_drains=15,
                    status="disconnected",
                    current_connected=0,
                    bearer_age_5s_bucket=17,
                    final_age_3s_bucket=7,
                ),
            ),
            (
                "slot-zero-drain",
                continuity_invalid_overrides(boundary="slot-start"),
            ),
            ("none-status", continuity_invalid_overrides(status="none")),
            (
                "nonconnected-without-drain",
                continuity_invalid_overrides(
                    boundary="slot-post-subslots",
                    final_slots_completed=7,
                    final_wds_drains=15,
                    status="disconnected",
                    current_connected=0,
                    drain=0,
                    bearer_age_5s_bucket=18,
                    final_age_3s_bucket=7,
                ),
            ),
            (
                "leading-zero-bearer",
                continuity_invalid_overrides(
                    boundary="slot-post-subslots",
                    final_slots_completed=7,
                    final_wds_drains=15,
                    status="disconnected",
                    current_connected=0,
                    bearer_age_5s_bucket="018",
                    final_age_3s_bucket=7,
                ),
            ),
            (
                "wrong-transaction",
                continuity_invalid_overrides(nas_next_transaction=30),
            ),
        )
        readiness_valid = (
            ("entry", readiness_invalid_overrides()),
            (
                "registration-rx",
                readiness_invalid_overrides(
                    slot=0,
                    boundary="registration-request",
                    reason="peer-mismatch",
                    failed_check="request-window-rx",
                    registration_requests=1,
                    imsa_next_transaction=4,
                ),
            ),
            (
                "voice-slot-end",
                readiness_invalid_overrides(
                    slot=1,
                    boundary="voice-slot-end",
                    reason="wire-invalid",
                    failed_check="slot-end-rx",
                    slots_completed=1,
                    registration_requests=1,
                    voice_requests=1,
                    response_successes=2,
                    registration_ready=1,
                    voice_ready_wwan=1,
                    imsa_next_transaction=5,
                ),
            ),
            (
                "terminal-defensive-mismatch",
                readiness_invalid_overrides(
                    slot=2,
                    boundary="terminal",
                    reason="transaction",
                    failed_check="terminal-transaction",
                    slots_completed=1,
                    registration_requests=1,
                    voice_requests=1,
                    response_successes=2,
                    registration_ready=1,
                    voice_ready_wwan=1,
                    imsa_next_transaction=5,
                ),
            ),
        )
        readiness_invalid = (
            ("bad-boundary", readiness_invalid_overrides(boundary="bogus")),
            (
                "terminal-exact",
                readiness_invalid_overrides(
                    slot=2,
                    boundary="terminal",
                    reason="transaction",
                    failed_check="terminal-transaction",
                    slots_completed=2,
                    registration_requests=1,
                    voice_requests=1,
                    response_successes=2,
                    registration_ready=1,
                    voice_ready_wwan=1,
                    imsa_next_transaction=5,
                ),
            ),
            (
                "registration-slot-has-voice-ready",
                readiness_invalid_overrides(
                    slot=0,
                    boundary="registration-slot-end",
                    reason="peer-mismatch",
                    failed_check="slot-end-rx",
                    registration_requests=1,
                    response_successes=1,
                    voice_ready_wwan=1,
                    imsa_next_transaction=4,
                ),
            ),
            (
                "responses-exceed-requests",
                readiness_invalid_overrides(response_successes=1),
            ),
            ("noncanonical-slot", readiness_invalid_overrides(slot="00")),
        )

        for strategy in STRATEGIES:
            for label, overrides in continuity_valid:
                with self.subTest(strategy=strategy, continuity_valid=label):
                    self.assertEqual(
                        classified(
                            "nas_auto_register_continuity_invalid",
                            CONTINUITY_INVALID_FIELDS,
                            strategy,
                            overrides,
                        ),
                        ("closed", True),
                    )
            for label, overrides in readiness_valid:
                with self.subTest(strategy=strategy, readiness_valid=label):
                    self.assertEqual(
                        classified(
                            "nas_auto_register_readiness_invalid",
                            READINESS_INVALID_FIELDS,
                            strategy,
                            overrides,
                        ),
                        ("closed", True),
                    )
        for label, overrides in continuity_invalid:
            with self.subTest(continuity_invalid=label):
                self.assertEqual(
                    classified(
                        "nas_auto_register_continuity_invalid",
                        CONTINUITY_INVALID_FIELDS,
                        STRATEGIES[0],
                        overrides,
                    ),
                    ("invalid", False),
                )
        for label, overrides in readiness_invalid:
            with self.subTest(readiness_invalid=label):
                self.assertEqual(
                    classified(
                        "nas_auto_register_readiness_invalid",
                        READINESS_INVALID_FIELDS,
                        STRATEGIES[0],
                        overrides,
                    ),
                    ("invalid", False),
                )

        pre_valid = (
            ("base-entry", PRE_INVALID_FIELDS, pre_invalid_overrides()),
            (
                "base-slot-60",
                PRE_INVALID_FIELDS,
                pre_invalid_overrides(
                    slot=60,
                    boundary="request-window",
                    reason="imsa-drain",
                    failed_check="request-window-rx",
                    slots_completed=60,
                    imsa_drain_checkpoints=61,
                    ims_wds_drains=1,
                ),
            ),
            (
                "entry-imsa-cap",
                PRE_INVALID_FIELDS
                + (
                    "entry_imsa_drain_failure_class",
                    "entry_imsa_indications_consumed",
                ),
                pre_invalid_overrides(
                    reason="imsa-drain",
                    failed_check="entry-imsa-drain",
                    entry_imsa_drain_failure_class="indication-cap",
                    entry_imsa_indications_consumed=64,
                ),
            ),
            (
                "cutoff-wds-continuity",
                PRE_INVALID_FIELDS + PRE_WDS_INVALID_SUFFIX,
                pre_wds_invalid_overrides(
                    slot=60,
                    boundary="window-end",
                    reason="wds-continuity",
                    failed_check="cutoff-wds-continuity",
                    pre_window_status=2,
                    slots_completed=60,
                    imsa_drain_checkpoints=61,
                    ims_wds_drains=1,
                    status="disconnected",
                    current_connected=0,
                    drain=0,
                    bearer_age_5s_bucket=12,
                ),
            ),
        )
        for label, fields, overrides in pre_valid:
            for selected_strategy in (STRATEGIES[0],):
                with self.subTest(
                    pre_valid=label, selected_strategy=selected_strategy
                ):
                    self.assertEqual(
                        classified(
                            "imsa_pre_window_invalid",
                            fields,
                            "quiet-imsa-rx-60x1s",
                            overrides,
                            selected_strategy,
                        ),
                        ("closed", True),
                    )

        pre_invalid = (
            (
                "public-query-strategy",
                PRE_INVALID_FIELDS,
                STRATEGIES[0],
                pre_invalid_overrides(),
            ),
            (
                "cap-underflow",
                PRE_INVALID_FIELDS
                + (
                    "entry_imsa_drain_failure_class",
                    "entry_imsa_indications_consumed",
                ),
                "quiet-imsa-rx-60x1s",
                pre_invalid_overrides(
                    reason="imsa-drain",
                    failed_check="entry-imsa-drain",
                    entry_imsa_drain_failure_class="indication-cap",
                    entry_imsa_indications_consumed=63,
                ),
            ),
            (
                "noncap-overflow",
                PRE_INVALID_FIELDS
                + (
                    "entry_imsa_drain_failure_class",
                    "entry_imsa_indications_consumed",
                ),
                "quiet-imsa-rx-60x1s",
                pre_invalid_overrides(
                    reason="imsa-drain",
                    failed_check="entry-imsa-drain",
                    entry_imsa_drain_failure_class="receive-transport",
                    entry_imsa_indications_consumed=64,
                ),
            ),
            (
                "cutoff-bearer-underflow",
                PRE_INVALID_FIELDS + PRE_WDS_INVALID_SUFFIX,
                "quiet-imsa-rx-60x1s",
                pre_wds_invalid_overrides(
                    slot=60,
                    boundary="window-end",
                    reason="wds-continuity",
                    failed_check="cutoff-wds-continuity",
                    pre_window_status=2,
                    slots_completed=60,
                    imsa_drain_checkpoints=61,
                    ims_wds_drains=1,
                    status="disconnected",
                    current_connected=0,
                    drain=0,
                    bearer_age_5s_bucket=11,
                ),
            ),
            (
                "wds-drain-nonconnected",
                PRE_INVALID_FIELDS + PRE_WDS_INVALID_SUFFIX,
                "quiet-imsa-rx-60x1s",
                pre_wds_invalid_overrides(
                    status="disconnected",
                    current_connected=0,
                    bearer_age_5s_bucket=0,
                ),
            ),
            (
                "leading-zero-bearer",
                PRE_INVALID_FIELDS + PRE_WDS_INVALID_SUFFIX,
                "quiet-imsa-rx-60x1s",
                pre_wds_invalid_overrides(
                    slot=60,
                    boundary="window-end",
                    reason="wds-continuity",
                    failed_check="cutoff-wds-continuity",
                    pre_window_status=2,
                    slots_completed=60,
                    imsa_drain_checkpoints=61,
                    ims_wds_drains=1,
                    status="disconnected",
                    current_connected=0,
                    drain=0,
                    bearer_age_5s_bucket="012",
                ),
            ),
        )
        for label, fields, strategy, overrides in pre_invalid:
            with self.subTest(pre_invalid=label):
                self.assertEqual(
                    classified(
                        "imsa_pre_window_invalid", fields, strategy, overrides
                    ),
                    ("invalid", False),
                )
        valid_pre = self.status_record(
            "imsa_pre_window_invalid",
            PRE_INVALID_FIELDS,
            "quiet-imsa-rx-60x1s",
            pre_invalid_overrides(),
        )
        self.assertEqual(
            self.classify_status(valid_pre, selected_strategy="invalid-arm"),
            "invalid",
        )
        self.assertFalse(
            self.failure_receipt_classifies(valid_pre, "invalid-arm")
        )

    def test_v26_structured_failure_statuses_bind_only_their_actual_axis(self) -> None:
        records = (
            self.status_record(
                "nas_auto_register_invalid",
                ACTION_INVALID_FIELDS,
                STRATEGIES[0],
                action_invalid_overrides(),
            ),
            self.status_record(
                "nas_auto_register_continuity_invalid",
                CONTINUITY_INVALID_FIELDS,
                STRATEGIES[0],
                continuity_invalid_overrides(),
            ),
            self.status_record(
                "nas_auto_register_readiness_invalid",
                READINESS_INVALID_FIELDS,
                STRATEGIES[0],
                readiness_invalid_overrides(),
            ),
            self.status_record(
                "cellular_done_invalid",
                CELLULAR_DONE_INVALID_FIELDS,
                STRATEGIES[0],
                cellular_done_invalid_overrides(),
            ),
        )
        for record in records:
            with self.subTest(code=record.split(b"code=", 1)[1].split(b" ", 1)[0]):
                # These families bind the fixed NAS/PRE contract, so changing
                # only the selected liveness arm must not reinterpret them.
                for selected in (STRATEGIES[0],):
                    self.assertEqual(
                        self.classify_status(
                            record, selected_strategy=selected
                        ),
                        "closed",
                    )
                    self.assertTrue(
                        self.failure_receipt_classifies(record, selected)
                    )

        for strategy in STRATEGIES:
            status = self.reducer_failure(
                v29_liveness_invalid_stream(
                    strategy,
                    "internal-contract",
                    boundary="prepare",
                ),
                strategy,
            )
            for selected_owner in (STRATEGIES[0],):
                with self.subTest(
                    emitted_under=strategy, selected_owner=selected_owner
                ):
                    self.assertEqual(
                        self.classify_status(
                            status, selected_strategy=selected_owner
                        ),
                        "closed",
                    )
                    self.assertTrue(
                        self.failure_receipt_classifies(
                            status, selected_owner
                        )
                    )

    def test_v26_liveness_invalid_union_is_exact_in_both_classifiers(self) -> None:
        common_cases = (
            ("internal-contract", "prepare", "default"),
            ("action-origin", "prepare", "default"),
            ("interface-ready", "prepare", "default"),
            ("source-ready", "prepare", "default"),
            ("socket-ready", "prepare", "default"),
            ("packet-ready", "prepare", "default"),
            ("action-deadline", "slot-idle", "default"),
            ("action-deadline", "slot-idle", "post-drain"),
            ("action-deadline", "slot-idle", "post-action"),
            ("interface-revalidate", "slot-idle", "default"),
            ("source-revalidate", "slot-idle", "default"),
            ("entry-wds-drain", "slot-idle", "default"),
            ("entry-wds-continuity", "slot-idle", "default"),
            ("socket-close", "slot-idle", "default"),
            ("terminal-progress", "slot-idle", "default"),
            ("terminal-progress", "slot-idle", "post-drain"),
            ("terminal-progress", "slot-idle", "closed"),
        )
        representative: dict[str, bytes] = {}
        for strategy in STRATEGIES:
            selected = liveness_strategy(strategy)
            cases = list(common_cases)
            cases.append((
                "packet-reserve"
                if selected == "reserve-late-ims-rs-once"
                else "packet-send",
                "slot-idle",
                "default",
            ))
            for failed_check, boundary, stage in cases:
                source = v29_liveness_invalid_stream(
                    strategy,
                    failed_check,
                    boundary=boundary,
                    stage=stage,
                )
                lines = source.splitlines()
                # The forked syshealth child shares stdout and may emit a
                # validated record between any two synchronous producer
                # records.  Its private lifecycle is checked by the reducer;
                # parent-order assertions intentionally discard those lines.
                parent_lines = [
                    line for line in lines
                    if not line.startswith(b"syshealth ")
                ]
                entry_index = next(
                    index for index, line in enumerate(parent_lines)
                    if line.startswith(b"nas_auto_register phase=entry ")
                )
                invalid_index = next(
                    index for index, line in enumerate(parent_lines)
                    if line.startswith(b"ims_link_liveness phase=invalid ")
                )
                voice_gate_index = parent_lines.index(
                    reducer.V26_INVALID_VOICE_DIAL_GATE
                )
                marker_index = next(
                    index for index, line in enumerate(parent_lines)
                    if line.startswith(
                        reducer.V26_CELLULAR_DONE_INVALID_MARKER_PREFIX
                    )
                )
                self.assertLess(entry_index, invalid_index)
                self.assertEqual(voice_gate_index, invalid_index + 1)
                self.assertEqual(marker_index, voice_gate_index + 1)
                status = self.reducer_failure(source, strategy)
                with self.subTest(
                    strategy=strategy,
                    failed_check=failed_check,
                    stage=stage,
                ):
                    self.assertIn(
                        b"code=ims_link_liveness_invalid ", status
                    )
                    self.assertEqual(
                        self.classify_status(
                            status, selected_strategy=STRATEGIES[0]
                        ),
                        "closed",
                    )
                    self.assertTrue(
                        self.failure_receipt_classifies(status, STRATEGIES[0])
                    )
                representative.setdefault(boundary, status)

        prepare = representative["prepare"]
        slot_idle = representative["slot-idle"]
        mutations = (
            ("prepare-slot", prepare.replace(b" slot=-1 ", b" slot=4 ", 1)),
            (
                "prepare-progress",
                prepare.replace(
                    b"nas_transactions_reserved=0 ",
                    b"nas_transactions_reserved=1 ",
                    1,
                ),
            ),
            (
                "prepare-offset-low",
                prepare.replace(
                    b"action_origin_offset_ms=40000 ",
                    b"action_origin_offset_ms=36999 ",
                    1,
                ),
            ),
            (
                "prepare-status",
                prepare.replace(b"liveness_status=1 ", b"liveness_status=2 ", 1),
            ),
            (
                "slot-boundary",
                slot_idle.replace(b" boundary=slot-idle ", b" boundary=prepare ", 1),
            ),
            (
                "slot-age",
                slot_idle.replace(
                    b"first_connected_age_ms=110000 ",
                    b"first_connected_age_ms=110001 ",
                    1,
                ),
            ),
            (
                "slot-deadline",
                slot_idle.replace(
                    b"action_deadline_ms=100 ", b"action_deadline_ms=101 ", 1
                ),
            ),
            (
                "noncanonical-age",
                slot_idle.replace(
                    b"first_connected_age_ms=110000 ",
                    b"first_connected_age_ms=0110000 ",
                    1,
                ),
            ),
        )
        for label, record in mutations:
            with self.subTest(invalid=label):
                for strategy in STRATEGIES:
                    self.assertEqual(
                        self.classify_status(
                            record, selected_strategy=strategy
                        ),
                        "invalid",
                    )
                    self.assertFalse(
                        self.failure_receipt_classifies(record, strategy)
                    )

    def test_v23_action_invalid_reachability_is_exact_in_both_classifiers(self) -> None:
        def classified(
            strategy: str, overrides: dict[str, str]
        ) -> tuple[str, bool]:
            values = dict(overrides)
            if int(values["slot"]) > 5:
                values["ims_wds_next_transaction"] = "9"
            values["strategy"] = (
                NAS_STRATEGY if strategy in STRATEGIES else strategy
            )
            record = self.status_record(
                "nas_auto_register_invalid",
                ACTION_INVALID_FIELDS,
                strategy,
                values,
            )
            return (
                self.classify_status(record),
                self.failure_receipt_classifies(record),
            )

        active = {
            "owner_closed": 1,
            "ims_wds_drains": 1,
            "imsa_drain_checkpoints": 1,
        }
        for strategy in STRATEGIES:
            poll = False
            total_sent = 5
            total_reserved = 25
            slot_zero_full = {
                **active,
                "slot": 0,
                "nas_requests_sent": 5,
                "nas_responses": 5,
                "nas_transactions_reserved": 1,
                "nas_next_transaction": 7,
            }
            valid = (
                ("internal", action_invalid_overrides()),
                (
                    "prefix-open",
                    action_invalid_overrides(
                        reason="lookup", failed_check="prefix-open"
                    ),
                ),
                (
                    "prefix-transaction",
                    action_invalid_overrides(
                        boundary="prefix-rf-band-response",
                        reason="transaction",
                        failed_check="transaction",
                        nas_requests_sent=5,
                        nas_responses=5,
                        nas_next_transaction=6,
                        owner_closed=1,
                    ),
                ),
                (
                    "origin",
                    action_invalid_overrides(
                        boundary="origin",
                        reason="clock",
                        failed_check="origin-clock",
                        nas_requests_sent=5,
                        nas_responses=5,
                        nas_next_transaction=6,
                        owner_closed=1,
                        ims_wds_drains=1,
                        imsa_drain_checkpoints=1,
                    ),
                ),
                (
                    "slot-zero-outer-cursor",
                    action_invalid_overrides(
                        **active,
                        slot=0,
                        boundary="slot-start",
                        reason="transaction",
                        failed_check="transaction",
                        nas_requests_sent=5,
                        nas_responses=5,
                        nas_next_transaction=6,
                    ),
                ),
                (
                    "slot-zero-inner-reservation-contract",
                    action_invalid_overrides(
                        **active,
                        slot=0,
                        boundary="request-window",
                        reason="transaction",
                        failed_check="treatment-reserve",
                        nas_requests_sent=5,
                        nas_responses=5,
                        nas_next_transaction=6,
                    ),
                ),
                (
                    "slot-zero-request-window-rx",
                    action_invalid_overrides(
                        **slot_zero_full,
                        boundary="request-window",
                        reason="deadline",
                        failed_check="request-window-rx",
                    ),
                ),
                (
                    "slot-zero-post-slot",
                    action_invalid_overrides(
                        **slot_zero_full,
                        boundary="slot-end",
                        reason="transaction",
                        failed_check="transaction",
                        nas_slots_completed=1,
                        nas_drain_checkpoints=2,
                    ),
                ),
                (
                    "window-end",
                    action_invalid_overrides(
                        **active,
                        slot=7,
                        boundary="window-end",
                        reason="indication-cap",
                        failed_check="window-end-rx",
                        nas_requests_sent=total_sent,
                        nas_responses=total_sent,
                        nas_transactions_reserved=total_reserved,
                        nas_slots_completed=7,
                        nas_drain_checkpoints=14,
                        nas_indications_consumed=64,
                        nas_next_transaction=31,
                    ),
                ),
                (
                    "owner-close-defensive-mismatch",
                    action_invalid_overrides(
                        **active,
                        slot=7,
                        boundary="owner-close",
                        reason="transaction",
                        failed_check="owner-close",
                        nas_requests_sent=4,
                        nas_responses=4,
                        nas_transactions_reserved=total_reserved,
                        nas_slots_completed=7,
                        nas_drain_checkpoints=15,
                        nas_next_transaction=31,
                    ),
                ),
            )
            if poll:
                valid += (
                    (
                        "poll-tail-outer-cursor",
                        action_invalid_overrides(
                            **active,
                            slot=1,
                            boundary="request-window",
                            reason="transaction",
                            failed_check="transaction",
                            nas_requests_sent=5,
                            nas_responses=5,
                            nas_transactions_reserved=1,
                            nas_slots_completed=1,
                            nas_drain_checkpoints=2,
                            nas_next_transaction=7,
                        ),
                    ),
                    (
                        "poll-tail-request-send",
                        action_invalid_overrides(
                            **active,
                            slot=1,
                            boundary="request-window",
                            reason="transport",
                            failed_check="request-send",
                            nas_requests_sent=6,
                            nas_responses=6,
                            nas_transactions_reserved=1,
                            nas_slots_completed=1,
                            nas_drain_checkpoints=2,
                            nas_next_transaction=8,
                        ),
                    ),
                    (
                        "poll-tail-serving-response",
                        action_invalid_overrides(
                            **active,
                            slot=1,
                            boundary="request-window",
                            reason="serving-state",
                            failed_check="request-response",
                            nas_requests_sent=6,
                            nas_responses=5,
                            nas_transactions_reserved=1,
                            nas_slots_completed=1,
                            nas_drain_checkpoints=2,
                            nas_next_transaction=8,
                        ),
                    ),
                )
            else:
                valid += (
                    (
                        "reserve-tail-first",
                        action_invalid_overrides(
                            **active,
                            slot=1,
                            boundary="request-window",
                            reason="transaction",
                            failed_check="treatment-reserve",
                            nas_requests_sent=5,
                            nas_responses=5,
                            nas_transactions_reserved=1,
                            nas_slots_completed=1,
                            nas_drain_checkpoints=2,
                            nas_next_transaction=7,
                        ),
                    ),
                    (
                        "reserve-tail-fourth",
                        action_invalid_overrides(
                            **active,
                            slot=1,
                            boundary="request-window",
                            reason="transaction",
                            failed_check="treatment-reserve",
                            nas_requests_sent=5,
                            nas_responses=5,
                            nas_transactions_reserved=4,
                            nas_slots_completed=1,
                            nas_drain_checkpoints=2,
                            nas_next_transaction=10,
                        ),
                    ),
                )
            for label, overrides in valid:
                with self.subTest(strategy=strategy, valid=label):
                    self.assertEqual(
                        classified(strategy, overrides), ("closed", True)
                    )

            invalid = (
                (
                    "old-strategy",
                    "send-nas-auto-register-once",
                    action_invalid_overrides(),
                ),
                (
                    "slot-zero-old-send",
                    strategy,
                    action_invalid_overrides(
                        **active,
                        slot=0,
                        boundary="request-window",
                        reason="transport",
                        failed_check="request-send",
                        nas_requests_sent=5,
                        nas_responses=5,
                        nas_next_transaction=6,
                    ),
                ),
                (
                    "wrong-cursor",
                    strategy,
                    action_invalid_overrides(
                        **active,
                        slot=1,
                        boundary="slot-start",
                        reason="deadline",
                        failed_check="slot-start-deadline",
                        nas_requests_sent=5,
                        nas_responses=5,
                        nas_transactions_reserved=1,
                        nas_slots_completed=1,
                        nas_drain_checkpoints=2,
                        nas_next_transaction=8,
                    ),
                ),
                (
                    "owner-close-exact",
                    strategy,
                    action_invalid_overrides(
                        **active,
                        slot=7,
                        boundary="owner-close",
                        reason="transaction",
                        failed_check="owner-close",
                        nas_requests_sent=total_sent,
                        nas_responses=total_sent,
                        nas_transactions_reserved=total_reserved,
                        nas_slots_completed=7,
                        nas_drain_checkpoints=15,
                        nas_next_transaction=31,
                    ),
                ),
                (
                    "owner-close-sent-over-bound",
                    strategy,
                    action_invalid_overrides(
                        **active,
                        slot=7,
                        boundary="owner-close",
                        reason="transaction",
                        failed_check="owner-close",
                        nas_requests_sent=30,
                        nas_responses=4,
                        nas_transactions_reserved=total_reserved,
                        nas_slots_completed=7,
                        nas_drain_checkpoints=15,
                        nas_next_transaction=31,
                    ),
                ),
                (
                    "owner-close-reserved-over-bound",
                    strategy,
                    action_invalid_overrides(
                        **active,
                        slot=7,
                        boundary="owner-close",
                        reason="transaction",
                        failed_check="owner-close",
                        nas_requests_sent=4,
                        nas_responses=4,
                        nas_transactions_reserved=26,
                        nas_slots_completed=7,
                        nas_drain_checkpoints=15,
                        nas_next_transaction=31,
                    ),
                ),
                (
                    "owner-close-response-over-bound",
                    strategy,
                    action_invalid_overrides(
                        **active,
                        slot=7,
                        boundary="owner-close",
                        reason="transaction",
                        failed_check="owner-close",
                        nas_requests_sent=4,
                        nas_responses=30,
                        nas_transactions_reserved=total_reserved,
                        nas_slots_completed=7,
                        nas_drain_checkpoints=15,
                        nas_next_transaction=31,
                    ),
                ),
                (
                    "owner-close-completed-over-bound",
                    strategy,
                    action_invalid_overrides(
                        **active,
                        slot=7,
                        boundary="owner-close",
                        reason="transaction",
                        failed_check="owner-close",
                        nas_requests_sent=4,
                        nas_responses=4,
                        nas_transactions_reserved=total_reserved,
                        nas_slots_completed=8,
                        nas_drain_checkpoints=15,
                        nas_next_transaction=31,
                    ),
                ),
                (
                    "owner-close-drains-over-bound",
                    strategy,
                    action_invalid_overrides(
                        **active,
                        slot=7,
                        boundary="owner-close",
                        reason="transaction",
                        failed_check="owner-close",
                        nas_requests_sent=4,
                        nas_responses=4,
                        nas_transactions_reserved=total_reserved,
                        nas_slots_completed=7,
                        nas_drain_checkpoints=16,
                        nas_next_transaction=31,
                    ),
                ),
                (
                    "owner-close-cursor-zero",
                    strategy,
                    action_invalid_overrides(
                        **active,
                        slot=7,
                        boundary="owner-close",
                        reason="transaction",
                        failed_check="owner-close",
                        nas_requests_sent=4,
                        nas_responses=4,
                        nas_transactions_reserved=total_reserved,
                        nas_slots_completed=7,
                        nas_drain_checkpoints=15,
                        nas_next_transaction=0,
                    ),
                ),
                (
                    "owner-close-cursor-over-bound",
                    strategy,
                    action_invalid_overrides(
                        **active,
                        slot=7,
                        boundary="owner-close",
                        reason="transaction",
                        failed_check="owner-close",
                        nas_requests_sent=4,
                        nas_responses=4,
                        nas_transactions_reserved=total_reserved,
                        nas_slots_completed=7,
                        nas_drain_checkpoints=15,
                        nas_next_transaction=32,
                    ),
                ),
            )
            if poll:
                invalid += (
                    (
                        "poll-slot-one-pre-success-latch",
                        strategy,
                        action_invalid_overrides(
                            **active,
                            slot=1,
                            boundary="request-window",
                            reason="transaction",
                            failed_check="transaction",
                            nas_requests_sent=5,
                            nas_responses=5,
                            nas_transactions_reserved=1,
                            nas_slots_completed=1,
                            nas_drain_checkpoints=2,
                            nas_legacy_registration_one=1,
                            nas_next_transaction=7,
                        ),
                    ),
                )
            else:
                invalid += (
                    (
                        "reserve-owner-close-latch",
                        strategy,
                        action_invalid_overrides(
                            **active,
                            slot=7,
                            boundary="owner-close",
                            reason="transaction",
                            failed_check="owner-close",
                            nas_requests_sent=4,
                            nas_responses=4,
                            nas_transactions_reserved=25,
                            nas_slots_completed=7,
                            nas_drain_checkpoints=15,
                            nas_legacy_registration_one=1,
                            nas_next_transaction=31,
                        ),
                    ),
                    (
                        "reserve-tail-send",
                        strategy,
                        action_invalid_overrides(
                            **active,
                            slot=1,
                            boundary="request-window",
                            reason="transport",
                            failed_check="request-send",
                            nas_requests_sent=5,
                            nas_responses=5,
                            nas_transactions_reserved=1,
                            nas_slots_completed=1,
                            nas_drain_checkpoints=2,
                            nas_next_transaction=7,
                        ),
                    ),
                )
            for label, record_strategy, overrides in invalid:
                with self.subTest(strategy=strategy, invalid=label):
                    self.assertEqual(
                        classified(record_strategy, overrides),
                        ("invalid", False),
                    )

    def test_relational_action_indication_violation_normalizes_before_host_classification(self) -> None:
        for strategy in STRATEGIES:
            marker = v19_action_invalid_marker(
                NAS_STRATEGY, slot=0, boundary="slot-start", reason="deadline",
                failed_check="slot-start-deadline", sent=5, responses=5,
                transaction=6, indications=1, wds_drains=1, imsa_drains=1,
            )
            impossible = v19_action_invalid_stream(
                NAS_STRATEGY, marker, action_records=2
            )
            impossible_status = self.reducer_failure(impossible, strategy)
            self.assertEqual(
                impossible_status,
                b"native IMS diagnostic reduction failed "
                b"code=nas_auto_register_order "
                b"checkpoint=action-invalid-reachability "
                b"subordinate_code=nas_auto_register_order\n",
            )
            self.assertEqual(self.classify_status(impossible_status), "closed")
            self.assertTrue(self.failure_receipt_classifies(impossible_status))

            # C is intentionally private.  With the same public I=1 tuple but
            # a prior raw checkpoint C=1, the admitted reducer emits the
            # structured record and both host classifiers must accept it.
            reachable = impossible.replace(
                b"nas_indications_consumed=0",
                b"nas_indications_consumed=1",
            )
            reachable_status = self.reducer_failure(reachable, strategy)
            self.assertIn(b"code=nas_auto_register_invalid ", reachable_status)
            self.assertIn(b"nas_indications_consumed=1 ", reachable_status)
            self.assertEqual(self.classify_status(reachable_status), "closed")
            self.assertTrue(self.failure_receipt_classifies(reachable_status))

    def test_actual_reducer_invalid_receipts_cross_host_classifier(self) -> None:
        for strategy in STRATEGIES:
            clean_lines = v19_stream(NAS_STRATEGY).splitlines()
            pre_entry = next(
                index
                for index, line in enumerate(clean_lines)
                if line.startswith(b"imsa_pre_window phase=entry ")
            )
            pre_prefix = clean_lines[:pre_entry]
            pre_base = v17_pre_invalid(
                "quiet-imsa-rx-60x1s",
                -1,
                "entry",
                "internal-contract",
                "internal-contract",
                (0, 0, 0, 0, 0, 0, 0, 3),
            )
            pre_imsa = v17_pre_invalid(
                "quiet-imsa-rx-60x1s",
                -1,
                "entry",
                "imsa-drain",
                "entry-imsa-drain",
                (0, 0, 0, 0, 0, 0, 0, 3),
                entry_imsa_drain_projection=("receive-transport", 0),
            )
            pre_wds = v17_pre_invalid(
                "quiet-imsa-rx-60x1s",
                -1,
                "entry",
                "wds-drain",
                "entry-wds-drain",
                (0, 1, 0, 0, 0, 0, 0, 3),
            )
            action = v19_action_invalid_stream(
                NAS_STRATEGY,
                v19_action_invalid_marker(
                    NAS_STRATEGY,
                    slot=-1,
                    boundary="prefix-open",
                    reason="internal-contract",
                    failed_check="internal-contract",
                    owner_closed=0,
                ),
            )
            contract = reducer.NAS_STRATEGIES[NAS_STRATEGY]
            action_slot_end = v19_action_invalid_stream(
                NAS_STRATEGY,
                v19_action_invalid_marker(
                    NAS_STRATEGY,
                    slot=0,
                    boundary="slot-end",
                    reason="transaction",
                    failed_check="transaction",
                    sent=5 + contract["action_sent"],
                    responses=5 + contract["action_sent"],
                    reserved=contract["action_reserved"],
                    completed=1,
                    drains=2,
                    transaction=7,
                    wds_drains=1,
                    imsa_drains=1,
                ),
                action_records=2,
            )
            readiness_marker = v19_readiness_invalid_marker(
                NAS_STRATEGY,
                slot=-1,
                boundary="entry",
                reason="internal-contract",
                failed_check="entry-transaction",
                completed=0,
                registration_requests=0,
                voice_requests=0,
                responses=0,
                registration_ready=0,
                voice_ready=0,
                transaction=3,
            )
            readiness = v29_readiness_invalid_stream(
                strategy, readiness_marker, completed_slots=0
            )
            sources = (
                ("pre-base", b"\n".join((*pre_prefix, pre_base)) + b"\n"),
                ("pre-imsa", b"\n".join((*pre_prefix, pre_imsa)) + b"\n"),
                (
                    "pre-wds",
                    b"\n".join(
                        (
                            *pre_prefix,
                            pre_wds_failure_marker(-1, "entry", "drain"),
                            pre_wds,
                        )
                    )
                    + b"\n",
                ),
                ("action", action),
                ("action-slot-end", action_slot_end),
                (
                    "continuity",
                    v29_continuity_invalid_release_success_stream(strategy),
                ),
                ("readiness", readiness),
                (
                    "cellular-dms",
                    with_v29_clean_syshealth(
                        v26_upgrade_source(
                            v19_no_action_stream(
                                NAS_STRATEGY, dms=1, pre_status=3, wds=1
                            ),
                            strategy,
                            liveness_status=3,
                            include_terminal=False,
                        ),
                    ),
                ),
                (
                    "cellular-pre-window",
                    with_v29_clean_syshealth(
                        v26_upgrade_source(
                            v19_no_action_stream(
                                NAS_STRATEGY, dms=0, pre_status=3, wds=1
                            ),
                            strategy,
                            liveness_status=3,
                            include_terminal=False,
                        ),
                    ),
                ),
                (
                    "cellular-post-general-wds",
                    with_v29_clean_syshealth(
                        v26_upgrade_source(
                            v19_no_action_stream(
                                NAS_STRATEGY, dms=0, pre_status=0, wds=1
                            ),
                            strategy,
                            liveness_status=3,
                            include_terminal=False,
                        ),
                    ),
                ),
                (
                    "cellular-fixed",
                    v29_cellular_fixed_stream(strategy),
                ),
            )
            expected_codes = {
                "pre-base": "imsa_pre_window_invalid",
                "pre-imsa": "imsa_pre_window_invalid",
                "pre-wds": "imsa_pre_window_invalid",
                "action": "nas_auto_register_invalid",
                "action-slot-end": "nas_auto_register_invalid",
                "continuity": "nas_auto_register_continuity_invalid",
                "readiness": "nas_auto_register_readiness_invalid",
                "cellular-dms": "cellular_done_invalid",
                "cellular-pre-window": "cellular_done_invalid",
                "cellular-post-general-wds": "cellular_done_invalid",
                "cellular-fixed": "cellular_done_invalid",
            }
            for label, source in sources:
                with self.subTest(strategy=strategy, label=label):
                    status = self.reducer_failure(source, strategy)
                    self.assertIn(
                        ("code=" + expected_codes[label] + " ").encode("ascii"),
                        status,
                    )
                    active_v30_shape = (
                        strategy == STRATEGIES[0]
                        and label
                        not in {
                            "continuity", "cellular-dms",
                            "cellular-pre-window",
                            "cellular-post-general-wds", "cellular-fixed",
                        }
                    )
                    self.assertEqual(
                        self.classify_status(
                            status, selected_strategy=strategy
                        ),
                        "closed" if active_v30_shape else "invalid",
                    )
                    self.assertEqual(
                        self.failure_receipt_classifies(status, strategy),
                        active_v30_shape,
                    )

    def test_v29_actual_owner_invalid_rows_and_failure_precedence(self) -> None:
        for strategy in STRATEGIES:
            rows = v29_owner_invalid_rows(strategy)
            self.assertEqual(
                len(rows), 9 if strategy == STRATEGIES[0] else 10
            )
            projected = set()
            for row in rows:
                boundary, reason, failed_check, _status, _progress = row
                projected.add((boundary, reason, failed_check))
                with self.subTest(
                    strategy=strategy,
                    boundary=boundary,
                    reason=reason,
                    failed_check=failed_check,
                    row=row,
                ):
                    status = self.reducer_failure(
                        v29_invalid_stream(strategy, row), strategy
                    )
                    self.assertEqual(
                        status,
                        (
                            "native IMS diagnostic reduction failed "
                            "code=nas_owner_lifetime_invalid "
                            f"boundary={boundary} reason={reason} "
                            f"failed_check={failed_check}\n"
                        ).encode("ascii"),
                    )
                    self.assertEqual(
                        self.classify_status(
                            status, selected_strategy=strategy
                        ),
                        "closed" if strategy == STRATEGIES[0] else "invalid",
                    )
                    self.assertEqual(
                        self.failure_receipt_classifies(status, strategy),
                        strategy == STRATEGIES[0],
                    )
            self.assertEqual(
                projected, set(V29_OWNER_INVALID_PROJECTED[strategy])
            )

        # A continuity infrastructure failure remains authoritative after a
        # successful owner release.  A retained-owner close failure at that
        # same release point supersedes the held continuity failure.
        for strategy in STRATEGIES:
            continuity_status = self.reducer_failure(
                v29_continuity_invalid_release_success_stream(strategy),
                strategy,
            )
            self.assertIn(
                b"code=nas_auto_register_continuity_invalid ",
                continuity_status,
            )
            self.assertNotIn(b"code=nas_owner_lifetime_invalid ", continuity_status)
            self.assertEqual(
                self.classify_status(
                    continuity_status, selected_strategy=strategy
                ),
                "invalid",
            )
            self.assertFalse(
                self.failure_receipt_classifies(continuity_status, strategy)
            )
        retain_release_close_failure = next(
            row
            for row in v29_owner_invalid_rows(STRATEGIES[1])
            if row[:3]
            == (
                "continuity-release",
                "owner-close-failed",
                "continuity-release",
            )
        )
        superseding_status = self.reducer_failure(
            v29_invalid_stream(
                STRATEGIES[1],
                retain_release_close_failure,
                result="infrastructure-invalid",
                result_boundary="final-entry",
                result_slot=0,
            ),
            STRATEGIES[1],
        )
        self.assertEqual(
            superseding_status,
            b"native IMS diagnostic reduction failed "
            b"code=nas_owner_lifetime_invalid "
            b"boundary=continuity-release reason=owner-close-failed "
            b"failed_check=continuity-release\n",
        )
        self.assertEqual(
            self.classify_status(
                superseding_status, selected_strategy=STRATEGIES[1]
            ),
            "invalid",
        )
        self.assertFalse(
            self.failure_receipt_classifies(
                superseding_status, STRATEGIES[1]
            )
        )

    def test_v29_syshealth_interleavings_are_private_and_post_reap_is_closed(
        self,
    ) -> None:
        def reduce_source(source: bytes, strategy: str) -> bytes:
            return reducer._reduce_v29_stream(
                BytesIO(source),
                V29_EXPERIMENT,
                NAS_STRATEGY,
                IMS_LINK_LIVENESS_STRATEGIES[0],
                strategy,
                HOST_CONTRACT,
                V29_CELLULAR_DONE_INVALID_PROJECTION,
                IMS_LINK_LIVENESS_PROJECTION,
                NAS_AUTO_REGISTER_ORDER_PROJECTION,
                STAGE0_PAYLOAD_COMPLETION_PROJECTION,
                NAS_OWNER_LIFETIME_PROJECTION,
            )

        for strategy in (STRATEGIES[0],):
            clean = v29_stream(strategy)
            release = next(
                line
                for line in clean.splitlines()
                if line.startswith(
                    b"nas_owner_lifetime phase=continuity-release "
                )
            )
            readiness = [
                line
                for line in clean.splitlines()
                if line.startswith(b"nas_auto_register_readiness phase=slot ")
            ]
            readiness_terminal = next(
                line
                for line in clean.splitlines()
                if line.startswith(
                    b"nas_auto_register_readiness phase=terminal "
                )
            )
            survived_interleaving = v29_relocate_syshealth_child_records(
                clean,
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
                    (readiness_terminal, (V29_SYSHEALTH_DONE_2,)),
                ),
            )
            with self.subTest(strategy=strategy, result="survived"):
                self.assertEqual(
                    reduce_source(survived_interleaving, strategy),
                    reduce_source(clean, strategy),
                )
                self.assertNotIn(
                    b"syshealth", reduce_source(survived_interleaving, strategy)
                )

            for result, boundary, slot in (
                ("target-disconnected", "slot-start", 3),
                ("non-target", "slot-post-subslots", 2),
            ):
                with self.subTest(strategy=strategy, result=result):
                    semantic = v29_stream(
                        strategy, result=result, boundary=boundary, slot=slot
                    )
                    semantic_release = next(
                        line
                        for line in semantic.splitlines()
                        if line.startswith(
                            b"nas_owner_lifetime phase=continuity-release "
                        )
                    )
                    semantic_interleaving = (
                        v29_relocate_syshealth_child_records(
                            semantic,
                            (
                                (
                                    semantic_release,
                                    (
                                        V29_SYSHEALTH_PUBLISHED,
                                        V29_SYSHEALTH_REPLY_FAILED,
                                        V29_SYSHEALTH_DONE_0,
                                    ),
                                ),
                            ),
                        )
                    )
                    self.assertEqual(
                        reduce_source(semantic_interleaving, strategy),
                        reduce_source(semantic, strategy),
                    )

            fixed = v29_cellular_fixed_stream(
                strategy,
                result="target-disconnected",
                boundary="slot-start",
                slot=3,
            )
            fixed_lines = fixed.splitlines()
            buffered_result = next(
                line
                for line in fixed_lines
                if line.startswith(
                    b"EXPOSE payload "
                    b"event=payload_qmi_cellular_buffered_result "
                )
            )
            self.assertEqual(
                buffered_result, reducer.V26_INVALID_BUFFERED_RESULT
            )
            marker_index = next(
                index
                for index, line in enumerate(fixed_lines)
                if line.startswith(b"nas_auto_register_cellular_done ")
            )
            self.assertTrue(
                fixed_lines[marker_index + 1].startswith(b"qmi_cellular_done ")
            )
            self.assertTrue(
                fixed_lines[marker_index + 2].startswith(b"qmi_call_done ")
            )
            fixed_status = self.reducer_failure(fixed, strategy)
            self.assertIn(b"code=cellular_done_invalid ", fixed_status)
            self.assertEqual(
                self.classify_status(
                    fixed_status, selected_strategy=strategy
                ),
                "invalid",
            )
            self.assertFalse(
                self.failure_receipt_classifies(fixed_status, strategy)
            )
            post_reap_child = fixed.replace(
                fixed_lines[marker_index] + b"\n",
                fixed_lines[marker_index]
                + b"\n"
                + V29_SYSHEALTH_REPLY_FAILED
                + b"\n",
                1,
            )
            post_reap_status = self.reducer_failure(
                post_reap_child, strategy
            )
            self.assertEqual(
                post_reap_status,
                b"native IMS diagnostic reduction failed "
                b"code=nas_owner_lifetime_order\n",
            )
            self.assertEqual(
                self.classify_status(
                    post_reap_status, selected_strategy=strategy
                ),
                "closed",
            )
            self.assertTrue(
                self.failure_receipt_classifies(post_reap_status, strategy)
            )

            fork_failed = b"syshealth result=fork-failed errno=5"
            fork_continuity = (
                v29_continuity_invalid_release_success_stream(strategy).replace(
                    V29_SYSHEALTH_LAUNCHED
                    + b"\n"
                    + V29_SYSHEALTH_PUBLISHED
                    + b"\n",
                    fork_failed + b"\n",
                    1,
                )
                .replace(V29_SYSHEALTH_DONE_0 + b"\n", b"", 1)
                .replace(b"syshealth=0", b"syshealth=1", 1)
            )
            fork_continuity_status = self.reducer_failure(
                fork_continuity, strategy
            )
            self.assertIn(
                b"code=nas_auto_register_continuity_invalid ",
                fork_continuity_status,
            )
            self.assertEqual(
                self.classify_status(
                    fork_continuity_status, selected_strategy=strategy
                ),
                "invalid",
            )
            self.assertFalse(
                self.failure_receipt_classifies(
                    fork_continuity_status, strategy
                )
            )

            fork_owner_triple = (
                (
                    "cutoff-action",
                    "owner-close-failed",
                    "owner-action",
                )
                if strategy == STRATEGIES[0]
                else (
                    "continuity-release",
                    "owner-close-failed",
                    "continuity-release",
                )
            )
            fork_owner_row = next(
                row
                for row in v29_owner_invalid_rows(strategy)
                if row[:3] == fork_owner_triple
            )
            fork_owner = v29_invalid_stream(
                strategy, fork_owner_row
            ).replace(
                V29_SYSHEALTH_LAUNCHED
                + b"\n"
                + V29_SYSHEALTH_PUBLISHED
                + b"\n",
                fork_failed + b"\n",
                1,
            ).replace(V29_SYSHEALTH_DONE_0 + b"\n", b"", 1)
            fork_owner = fork_owner.replace(
                b"syshealth=0", b"syshealth=1", 1
            )
            fork_owner_status = self.reducer_failure(fork_owner, strategy)
            self.assertEqual(
                fork_owner_status,
                b"native IMS diagnostic reduction failed "
                b"code=nas_owner_lifetime_order\n",
            )
            self.assertEqual(
                self.classify_status(
                    fork_owner_status, selected_strategy=strategy
                ),
                "closed",
            )
            self.assertTrue(
                self.failure_receipt_classifies(fork_owner_status, strategy)
            )

    def test_v26_producer_marker_join_cardinality_and_precedence(self) -> None:
        def joined(lines: list[bytes]) -> bytes:
            return b"\n".join(lines) + b"\n"

        def error_code(source: bytes, strategy: str) -> tuple[str, bytes]:
            status = self.reducer_failure(source, strategy)
            match = re.search(rb"(?:^| )code=([^ \n]+)", status)
            self.assertIsNotNone(match, status)
            assert match is not None
            return match.group(1).decode("ascii"), status

        for strategy in STRATEGIES:
            valid = with_v29_clean_syshealth(
                v26_upgrade_source(
                    v19_no_action_stream(
                        NAS_STRATEGY, dms=1, pre_status=3, wds=1
                    ),
                    strategy,
                    liveness_status=3,
                    include_terminal=False,
                ),
            )
            lines = valid.splitlines()
            marker_indexes = [
                index for index, line in enumerate(lines)
                if line.startswith(reducer.V26_CELLULAR_DONE_INVALID_MARKER_PREFIX)
            ]
            self.assertEqual(len(marker_indexes), 1)
            marker_index = marker_indexes[0]
            self.assertTrue(lines[marker_index + 1].startswith(b"qmi_cellular_done "))
            self.assertTrue(lines[marker_index + 2].startswith(b"qmi_call_done "))
            with self.subTest(strategy=strategy, case="joined"):
                code, status = error_code(valid, strategy)
                self.assertEqual(code, "cellular_done_invalid")
                # The historical v29 marker has 20 fields.  The active v30
                # host must not reinterpret it as the 21-field v5 marker.
                self.assertEqual(self.classify_status(status), "invalid")
                self.assertFalse(self.failure_receipt_classifies(status))

            marker = lines[marker_index]
            without_marker = joined(lines[:marker_index] + lines[marker_index + 1:])
            duplicate = joined(
                lines[:marker_index] + [marker, marker] + lines[marker_index + 1:]
            )
            moved_lines = lines[:marker_index] + lines[marker_index + 1:]
            moved_cellular = next(
                index for index, line in enumerate(moved_lines)
                if line.startswith(b"qmi_cellular_done ")
            )
            moved_lines.insert(moved_cellular - 1, marker)
            misordered = joined(moved_lines)
            wrong_strategy = valid.replace(
                b"phase=invalid strategy=reserve-nas-tail-24 ",
                b"phase=invalid strategy=poll-nas-tail-24 ",
                1,
            )
            mismatched = v22_replace_marker_field(valid, "dms_success", "1")
            noncanonical = v22_replace_marker_field(
                valid, "action_slots_completed", "00"
            )
            reordered_lines = list(lines)
            tokens = reordered_lines[marker_index].split(b" ")
            tokens[3], tokens[4] = tokens[4], tokens[3]
            reordered_lines[marker_index] = b" ".join(tokens)
            malformed_order = joined(reordered_lines)
            for label, source in (
                ("missing", without_marker),
                ("duplicate", duplicate),
                ("misordered", misordered),
                ("wrong-strategy", wrong_strategy),
                ("value-mismatch", mismatched),
                ("noncanonical", noncanonical),
                ("field-order", malformed_order),
            ):
                with self.subTest(strategy=strategy, case=label):
                    code, status = error_code(source, strategy)
                    self.assertNotEqual(code, "cellular_done_invalid")
                    self.assertEqual(self.classify_status(status), "closed")
                    self.assertTrue(self.failure_receipt_classifies(status))

            # A v25 18-field marker and old qmi_cellular_done record are not
            # reinterpreted under the v26 19-field grammar.
            with self.subTest(strategy=strategy, case="old-18-field-marker"):
                code, status = error_code(
                    v19_no_action_stream(
                        NAS_STRATEGY, dms=1, pre_status=3, wds=1
                    ),
                    strategy,
                )
                self.assertNotEqual(code, "cellular_done_invalid")
                self.assertEqual(self.classify_status(status), "closed")
                self.assertTrue(self.failure_receipt_classifies(status))

            late_syshealth = v19_replace_done_fields(
                valid, cellular={"syshealth": 1}
            ).replace(
                V29_SYSHEALTH_DONE_0,
                V29_SYSHEALTH_RECEIVE_FAILED_0,
                1,
            )
            with self.subTest(strategy=strategy, case="saved-no-action-wins"):
                code, status = error_code(late_syshealth, strategy)
                self.assertEqual(code, "cellular_done_invalid")
                self.assertIn(b" failed_gate=dms ", status)
                self.assertIn(b" cellular_fixed_failure=none\n", status)
                self.assertEqual(self.classify_status(status), "invalid")
                self.assertFalse(self.failure_receipt_classifies(status))

    def test_runner_code_only_allowlist_is_emitter_backed_and_structured_is_bare_rejected(self) -> None:
        body = embedded_python(self.runner, "classify_reducer_status")
        declarations = body[:body.index("\ndef closed_reducer_status")]
        namespace: dict[str, object] = {}
        exec(declarations, namespace)
        structured = {
            code.value for code in reducer.PUBLIC_V37_STRUCTURED_ERROR_CODES
        }
        code_only = {
            code.value for code in reducer.PUBLIC_V37_CODE_ONLY_ERROR_CODES
        }
        unreachable = {
            code.value for code in reducer.ErrorCode
        } - structured - code_only
        self.assertEqual(len(code_only), 21)
        self.assertEqual(len(structured), 12)
        self.assertEqual(namespace["CODE_ONLY_REDUCER_CODES"], code_only)
        self.assertEqual(namespace["STRUCTURED_REDUCER_CODES"], structured)
        self.assertEqual(namespace["REDUCER_CODES"], code_only | structured)
        self.assertEqual(
            namespace["V19_DETAIL_FIELDS"]["cellular_done_invalid"],
            reducer.V30_CELLULAR_DONE_INVALID_FIELD_NAMES,
        )
        expected_nas_order = {
            checkpoint: frozenset(code.value for code in subordinate_codes)
            for checkpoint, subordinate_codes in (
                reducer.V27_NAS_AUTO_REGISTER_ORDER_SUBORDINATE_ALLOWLIST
            )
        }
        self.assertEqual(
            namespace["V27_NAS_AUTO_REGISTER_ORDER_ALLOWED"],
            expected_nas_order,
        )
        self.assertEqual(
            namespace["V19_DETAIL_FIELDS"]["nas_auto_register_order"],
            reducer.V27_NAS_AUTO_REGISTER_ORDER_DETAIL_FIELDS,
        )
        expected_stage0_completion = {
            checkpoint: frozenset(reasons)
            for checkpoint, reasons in (
                reducer.V28_STAGE0_PAYLOAD_COMPLETION_ALLOWLIST
            )
        }
        self.assertEqual(
            namespace["V28_STAGE0_PAYLOAD_COMPLETION_ALLOWED"],
            expected_stage0_completion,
        )
        self.assertEqual(
            namespace["V19_DETAIL_FIELDS"][
                "stage0_payload_completion_invalid"
            ],
            reducer.V28_STAGE0_PAYLOAD_COMPLETION_DETAIL_FIELDS,
        )
        receipt_body = embedded_python(self.runner, "persist_failure_receipt")
        receipt_declarations = receipt_body[:receipt_body.index("\ndef fail():")]
        receipt_namespace: dict[str, object] = {}
        exec(receipt_declarations, receipt_namespace)
        self.assertEqual(
            receipt_namespace["CODE_ONLY_REDUCER_CODES"], code_only
        )
        self.assertEqual(
            receipt_namespace["STRUCTURED_REDUCER_CODES"], structured
        )
        self.assertEqual(
            receipt_namespace["V19_DETAIL_FIELDS"]["cellular_done_invalid"],
            reducer.V30_CELLULAR_DONE_INVALID_FIELD_NAMES,
        )
        self.assertEqual(
            receipt_namespace["V27_NAS_AUTO_REGISTER_ORDER_ALLOWED"],
            expected_nas_order,
        )
        self.assertEqual(
            receipt_namespace["V19_DETAIL_FIELDS"]["nas_auto_register_order"],
            reducer.V27_NAS_AUTO_REGISTER_ORDER_DETAIL_FIELDS,
        )
        self.assertEqual(
            receipt_namespace["V28_STAGE0_PAYLOAD_COMPLETION_ALLOWED"],
            expected_stage0_completion,
        )
        self.assertEqual(
            receipt_namespace["V19_DETAIL_FIELDS"][
                "stage0_payload_completion_invalid"
            ],
            reducer.V28_STAGE0_PAYLOAD_COMPLETION_DETAIL_FIELDS,
        )
        expected_owner_invalid = {
            strategy: frozenset(triples)
            for strategy, triples in V29_OWNER_INVALID_PROJECTED.items()
        }
        self.assertEqual(
            namespace["V29_NAS_OWNER_LIFETIME_ALLOWED"],
            expected_owner_invalid,
        )
        self.assertEqual(
            receipt_namespace["V29_NAS_OWNER_LIFETIME_ALLOWED"],
            expected_owner_invalid,
        )
        expected_second_start_invalid = {
            strategy: frozenset(
                row[:3] for row in v30_second_start_invalid_rows(strategy)
            )
            for strategy in SECOND_START_STRATEGIES
        }
        self.assertEqual(
            {key: len(value) for key, value in expected_second_start_invalid.items()},
            {
                "reserve-second-same-owner-ims-wds-start": 11,
                "send-second-same-owner-ims-wds-start-once": 16,
            },
        )
        self.assertEqual(
            namespace["V30_IMS_WDS_SECOND_START_ALLOWED"],
            expected_second_start_invalid,
        )
        self.assertEqual(
            receipt_namespace["V30_IMS_WDS_SECOND_START_ALLOWED"],
            expected_second_start_invalid,
        )
        expected_v36_second_start_invalid = {
            strategy: frozenset(details)
            for strategy, details in (
                reducer.V36_IMS_WDS_SECOND_START_INVALID_ARM_DETAIL_ALLOWLIST
            )
        }
        self.assertEqual(
            {
                key: len(value)
                for key, value in expected_v36_second_start_invalid.items()
            },
            {
                "reserve-second-same-owner-ims-wds-start": 11,
                "send-second-same-owner-ims-wds-start-once": 18,
            },
        )
        for classifier in (namespace, receipt_namespace):
            self.assertEqual(
                classifier["V36_IMS_WDS_SECOND_START_ALLOWED"],
                expected_v36_second_start_invalid,
            )
        self.assertEqual(
            namespace["V19_DETAIL_FIELDS"]["ims_wds_second_start_invalid"],
            reducer.V36_IMS_WDS_SECOND_START_INVALID_DETAIL_FIELDS,
        )
        self.assertEqual(
            receipt_namespace["V19_DETAIL_FIELDS"][
                "ims_wds_second_start_invalid"
            ],
            reducer.V36_IMS_WDS_SECOND_START_INVALID_DETAIL_FIELDS,
        )
        for strategy, details in expected_v36_second_start_invalid.items():
            for boundary, reason, failed_check, rejection_class in details:
                record = (
                    "native IMS diagnostic reduction failed "
                    "code=ims_wds_second_start_invalid "
                    f"boundary={boundary} reason={reason} "
                    f"failed_check={failed_check} "
                    f"rejection_class={rejection_class}\n"
                ).encode("ascii")
                with self.subTest(
                    v36_second_start_strategy=strategy,
                    v36_second_start_detail=(
                        boundary, reason, failed_check, rejection_class,
                    ),
                ):
                    self.assertEqual(
                        self.classify_status(
                            record,
                            selected_second_start_strategy=strategy,
                        ),
                        "closed",
                    )
                    self.assertTrue(
                        self.failure_receipt_classifies(
                            record,
                            selected_second_start_strategy=strategy,
                        )
                    )
        expected_second_start_order = {
            checkpoint: frozenset(subordinate_codes)
            for checkpoint, subordinate_codes in (
                reducer.V31_IMS_WDS_SECOND_START_ORDER_SUBORDINATE_ALLOWLIST
            )
        }
        self.assertEqual(
            sum(len(values) for values in expected_second_start_order.values()),
            20,
        )
        expected_v35_second_start_order = {
            checkpoint: frozenset(subordinate_codes)
            for checkpoint, subordinate_codes in (
                reducer.V35_IMS_WDS_SECOND_START_ORDER_SUBORDINATE_ALLOWLIST
            )
        }
        self.assertEqual(
            sum(
                len(values)
                for values in expected_v35_second_start_order.values()
            ),
            21,
        )
        self.assertEqual(
            expected_v35_second_start_order["invalid-tail"],
            expected_second_start_order["invalid-tail"]
            | {"failed-wait-marker"},
        )
        self.assertEqual(
            {
                checkpoint: values
                for checkpoint, values
                in expected_v35_second_start_order.items()
                if checkpoint != "invalid-tail"
            },
            {
                checkpoint: values
                for checkpoint, values in expected_second_start_order.items()
                if checkpoint != "invalid-tail"
            },
        )
        for classifier in (namespace, receipt_namespace):
            self.assertEqual(
                classifier["V31_IMS_WDS_SECOND_START_ORDER_ALLOWED"],
                expected_second_start_order,
            )
            self.assertEqual(
                classifier["V35_IMS_WDS_SECOND_START_ORDER_ALLOWED"],
                expected_v35_second_start_order,
            )
            self.assertEqual(
                classifier["V19_DETAIL_FIELDS"][
                    "ims_wds_second_start_order"
                ],
                reducer.V35_IMS_WDS_SECOND_START_ORDER_DETAIL_FIELDS,
            )
        self.assertEqual(
            self.runner.count("V30_IMS_WDS_SECOND_START_ALLOWED = {"), 2
        )
        self.assertEqual(
            self.runner.count("V36_IMS_WDS_SECOND_START_ALLOWED = {"), 2
        )
        self.assertEqual(
            self.runner.count("V31_IMS_WDS_SECOND_START_ORDER_ALLOWED = {"),
            2,
        )
        self.assertEqual(
            self.runner.count("V35_IMS_WDS_SECOND_START_ORDER_ALLOWED = {"),
            2,
        )
        expected_continuity_order = {
            checkpoint: frozenset(code.value for code in subordinate_codes)
            for checkpoint, subordinate_codes in (
                reducer.V33_NAS_AUTO_REGISTER_CONTINUITY_ORDER_SUBORDINATE_ALLOWLIST
            )
        }
        self.assertEqual(len(expected_continuity_order), 25)
        self.assertEqual(
            sum(len(values) for values in expected_continuity_order.values()),
            270,
        )
        expected_v34_continuity_order = {
            (checkpoint, subordinate_code): frozenset({"not-applicable"})
            for checkpoint, subordinate_codes in expected_continuity_order.items()
            for subordinate_code in subordinate_codes
        }
        expected_v34_continuity_order[
            ("voice-gate-state", "nas_auto_register_continuity_order")
        ] = frozenset(reducer.V34_VOICE_GATE_STATE_FAILED_CHECKS)
        self.assertEqual(len(expected_v34_continuity_order), 270)
        self.assertEqual(
            sum(len(values) for values in expected_v34_continuity_order.values()),
            275,
        )
        for classifier in (namespace, receipt_namespace):
            self.assertEqual(
                classifier[
                    "V33_NAS_AUTO_REGISTER_CONTINUITY_ORDER_ALLOWED"
                ],
                expected_continuity_order,
            )
            self.assertEqual(
                classifier["V19_DETAIL_FIELDS"][
                    "nas_auto_register_continuity_order"
                ],
                reducer.V34_NAS_AUTO_REGISTER_CONTINUITY_ORDER_DETAIL_FIELDS,
            )
            self.assertEqual(
                classifier[
                    "V34_NAS_AUTO_REGISTER_CONTINUITY_ORDER_ALLOWED"
                ],
                expected_v34_continuity_order,
            )
            self.assertEqual(
                classifier[
                    "V34_NAS_AUTO_REGISTER_VOICE_GATE_STATE_FAILED_CHECKS"
                ],
                frozenset(reducer.V34_VOICE_GATE_STATE_FAILED_CHECKS),
            )
        self.assertEqual(
            self.runner.count(
                "V33_NAS_AUTO_REGISTER_CONTINUITY_ORDER_ALLOWED = {"
            ),
            2,
        )
        self.assertEqual(
            self.runner.count(
                "V34_NAS_AUTO_REGISTER_CONTINUITY_ORDER_ALLOWED = {"
            ),
            2,
        )
        self.assertNotIn(
            "nas_auto_register_continuity_order",
            namespace["CODE_ONLY_REDUCER_CODES"],
        )
        self.assertIn(
            "nas_auto_register_continuity_order",
            namespace["STRUCTURED_REDUCER_CODES"],
        )
        for checkpoint, subordinate_codes in sorted(
            expected_v35_second_start_order.items()
        ):
            for subordinate_code in sorted(subordinate_codes):
                record = (
                    "native IMS diagnostic reduction failed "
                    "code=ims_wds_second_start_order "
                    f"checkpoint={checkpoint} "
                    f"subordinate_code={subordinate_code}\n"
                ).encode("ascii")
                with self.subTest(
                    order_checkpoint=checkpoint,
                    subordinate_code=subordinate_code,
                ):
                    self.assertEqual(self.classify_status(record), "closed")
                    self.assertTrue(self.failure_receipt_classifies(record))
        for malformed in (
            b"native IMS diagnostic reduction failed "
            b"code=ims_wds_second_start_order\n",
            b"native IMS diagnostic reduction failed "
            b"code=ims_wds_second_start_order "
            b"subordinate_code=unexpected-parent-record "
            b"checkpoint=action-await\n",
            b"native IMS diagnostic reduction failed "
            b"code=ims_wds_second_start_order "
            b"checkpoint=action-await "
            b"subordinate_code=unexpected-parent-record extra=1\n",
            b"native IMS diagnostic reduction failed "
            b"code=ims_wds_second_start_order "
            b"checkpoint=action-await subordinate_code=producer-state\n",
        ):
            with self.subTest(malformed_order_status=malformed):
                self.assertEqual(self.classify_status(malformed), "invalid")
                self.assertFalse(self.failure_receipt_classifies(malformed))
        classifier_trees = tuple(
            ast.parse(embedded_python(self.runner, function))
            for function in ("classify_reducer_status", "persist_failure_receipt")
        )
        for function_name in (
            "v23_action_invalid_detail_reachable",
            "v30_action_invalid_wds_cursor_reachable",
            "v30_defensive_nas_progress_guard_reachable",
        ):
            definitions = []
            for tree in classifier_trees:
                definition = next(
                    node for node in tree.body
                    if isinstance(node, ast.FunctionDef)
                    and node.name == function_name
                )
                definitions.append(ast.dump(definition, include_attributes=False))
            self.assertEqual(*definitions)

        source = REDUCER.read_text(encoding="utf-8")
        self.assertIn("return actual, synthetic, projection, continuity", source)
        self.assertIn("*_prepare_v19_stream(", source)
        self.assertIn("core = _reduce_v18_stream", source)
        by_value = {code.value: code for code in reducer.ErrorCode}
        for code in sorted(code_only):
            with self.subTest(code_only=code):
                # Enum declarations do not contain the `ErrorCode.` prefix, so
                # this proves a concrete fieldless emitter reference exists on
                # the public preparation/core/main call graph.
                self.assertIn("ErrorCode." + by_value[code].name, source)
                record = self.status_record(code, (), "0")
                self.assertEqual(self.classify_status(record), "closed")
                self.assertTrue(self.failure_receipt_classifies(record))
                detailed = self.status_record(code, ("unexpected",), "0")
                self.assertEqual(self.classify_status(detailed), "invalid")
                self.assertFalse(self.failure_receipt_classifies(detailed))

        for code in sorted(structured):
            with self.subTest(structured_bare=code):
                bare = self.status_record(code, (), "0")
                self.assertEqual(self.classify_status(bare), "invalid")
                self.assertFalse(self.failure_receipt_classifies(bare))

        for code in sorted(unreachable):
            with self.subTest(unreachable=code):
                bare = self.status_record(code, (), "0")
                self.assertEqual(self.classify_status(bare), "invalid")
                self.assertFalse(self.failure_receipt_classifies(bare))

    def test_v34_continuity_order_allowlist_is_exact_in_both_classifiers(
        self,
    ) -> None:
        outer = {
            checkpoint: tuple(code.value for code in subordinate_codes)
            for checkpoint, subordinate_codes in (
                reducer.V33_NAS_AUTO_REGISTER_CONTINUITY_ORDER_SUBORDINATE_ALLOWLIST
            )
        }
        self.assertEqual(len(outer), 25)
        self.assertEqual(
            {checkpoint: len(outer[checkpoint]) for checkpoint in (
                "continuity-invalid-private-core",
                "finish-actual-core",
                "finish-observed-core",
                "finish-synthetic-core",
            )},
            {
                "continuity-invalid-private-core": 61,
                "finish-actual-core": 63,
                "finish-observed-core": 62,
                "finish-synthetic-core": 63,
            },
        )
        self.assertEqual(sum(map(len, outer.values())), 270)
        triples = tuple(
            (checkpoint, subordinate_code.value, failed_check)
            for checkpoint, subordinate_code, failed_check in (
                reducer.V34_NAS_AUTO_REGISTER_CONTINUITY_ORDER_DETAIL_ALLOWLIST
            )
        )
        self.assertEqual(len(triples), 275)
        self.assertEqual(len(set(triples)), 275)
        self.assertEqual(
            tuple(reducer.V34_VOICE_GATE_STATE_FAILED_CHECKS),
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
            sum(failed_check == "not-applicable" for _, _, failed_check in triples),
            269,
        )
        for checkpoint, subordinate_code, failed_check in triples:
            record = (
                "native IMS diagnostic reduction failed "
                "code=nas_auto_register_continuity_order "
                f"checkpoint={checkpoint} "
                f"subordinate_code={subordinate_code} "
                f"failed_check={failed_check}\n"
            ).encode("ascii")
            with self.subTest(
                checkpoint=checkpoint,
                subordinate_code=subordinate_code,
                failed_check=failed_check,
            ):
                self.assertEqual(self.classify_status(record), "closed")
                self.assertTrue(self.failure_receipt_classifies(record))

        for checkpoint, subordinate_code in (
            (
                "continuity-invalid-private-core",
                "imsa_final_observation_invalid",
            ),
            (
                "continuity-invalid-private-core",
                "ims_wds_continuity_invalid",
            ),
            ("finish-observed-core", "ims_wds_continuity_invalid"),
        ):
            self.assertNotIn(subordinate_code, outer[checkpoint])
            record = (
                "native IMS diagnostic reduction failed "
                "code=nas_auto_register_continuity_order "
                f"checkpoint={checkpoint} "
                f"subordinate_code={subordinate_code} "
                "failed_check=not-applicable\n"
            ).encode("ascii")
            with self.subTest(
                excluded_checkpoint=checkpoint,
                excluded_subordinate_code=subordinate_code,
            ):
                self.assertEqual(self.classify_status(record), "invalid")
                self.assertFalse(self.failure_receipt_classifies(record))

        for malformed in (
            b"native IMS diagnostic reduction failed "
            b"code=nas_auto_register_continuity_order\n",
            b"native IMS diagnostic reduction failed "
            b"code=nas_auto_register_continuity_order "
            b"subordinate_code=nas_auto_register_continuity_order "
            b"checkpoint=continuity-terminal-position "
            b"failed_check=not-applicable\n",
            b"native IMS diagnostic reduction failed "
            b"code=nas_auto_register_continuity_order "
            b"checkpoint=unknown "
            b"subordinate_code=nas_auto_register_continuity_order "
            b"failed_check=not-applicable\n",
            b"native IMS diagnostic reduction failed "
            b"code=nas_auto_register_continuity_order "
            b"checkpoint=continuity-terminal-position "
            b"subordinate_code=nas_auto_register_continuity_order "
            b"failed_check=not-applicable extra=1\n",
            b"native IMS diagnostic reduction failed "
            b"code=nas_auto_register_continuity_order "
            b"checkpoint=continuity-terminal-position "
            b"subordinate_code=nas_auto_register_continuity_order\n",
            b"native IMS diagnostic reduction failed "
            b"code=nas_auto_register_continuity_order "
            b"checkpoint=voice-gate-state "
            b"subordinate_code=nas_auto_register_continuity_order "
            b"failed_check=not-applicable\n",
            b"native IMS diagnostic reduction failed "
            b"code=nas_auto_register_continuity_order "
            b"checkpoint=continuity-terminal-position "
            b"subordinate_code=nas_auto_register_continuity_order "
            b"failed_check=gate-required\n",
        ):
            with self.subTest(malformed_continuity_order=malformed):
                self.assertEqual(self.classify_status(malformed), "invalid")
                self.assertFalse(self.failure_receipt_classifies(malformed))

    def test_v36_second_start_invalid_union_is_exact_in_both_classifiers(
        self,
    ) -> None:
        self.assertEqual(len(V30_SECOND_START_INVALID_CASES), 31)
        projected = {
            strategy: {
                row[:3] for row in v30_second_start_invalid_rows(strategy)
            }
            for strategy in SECOND_START_STRATEGIES
        }
        self.assertEqual(
            {strategy: len(rows) for strategy, rows in projected.items()},
            {
                SECOND_START_STRATEGIES[0]: 11,
                SECOND_START_STRATEGIES[1]: 16,
            },
        )
        for strategy in SECOND_START_STRATEGIES:
            rows = v30_second_start_invalid_rows(strategy)
            self.assertEqual(
                len(rows), 12 if strategy == SECOND_START_STRATEGIES[0] else 19
            )
            for row in rows:
                boundary, reason, failed_check, _status, _progress = row
                rejection_class = (
                    "canonical-no-effect"
                    if strategy == SECOND_START_STRATEGIES[1]
                    and row[:3]
                    == ("action-window", "start-rejected", "start-result")
                    else "not-applicable"
                )
                source = v36_invalid_stream(strategy, row, rejection_class)
                with self.subTest(strategy=strategy, row=row):
                    if failed_check in {
                        "entry-wds-drain", "entry-wds-continuity",
                        "action-window-continuity", "exit-wds-drain",
                        "exit-wds-continuity",
                    }:
                        lines = source.splitlines()
                        invalid_indexes = [
                            index
                            for index, line in enumerate(lines)
                            if line.startswith(
                                b"ims_wds_second_start phase=invalid "
                            )
                        ]
                        self.assertEqual(len(invalid_indexes), 1)
                        invalid_index = invalid_indexes[0]
                        self.assertTrue(
                            lines[invalid_index - 1].startswith(
                                b"ims_wds "
                                b"result=connection-continuity-invalid "
                                b"phase=ims-wds-second-start "
                            )
                        )
                        if failed_check in {
                            "entry-wds-drain", "exit-wds-drain"
                        }:
                            predecessor = lines[invalid_index - 1]
                            missing = (
                                b"\n".join(
                                    (*lines[:invalid_index - 1],
                                     *lines[invalid_index:])
                                )
                                + b"\n"
                            )
                            wrong = source.replace(
                                predecessor,
                                predecessor.replace(
                                    b"status=connected",
                                    b"status=disconnected",
                                    1,
                                ),
                                1,
                            )
                            damaged_cases = (
                                (
                                    missing,
                                    b"checkpoint=action-invalid "
                                    b"subordinate_code=predecessor-relation",
                                ),
                                (
                                    wrong,
                                    b"checkpoint=wds-predecessor "
                                    b"subordinate_code=continuity-relation",
                                ),
                            )
                            for damaged, order_detail in damaged_cases:
                                damaged_status = self.reducer_failure(
                                    damaged, strategy
                                )
                                self.assertEqual(
                                    damaged_status,
                                    b"native IMS diagnostic reduction failed "
                                    b"code=ims_wds_second_start_order "
                                    + order_detail + b"\n",
                                )
                                self.assertEqual(
                                    self.classify_status(
                                        damaged_status,
                                        selected_second_start_strategy=strategy,
                                    ),
                                    "closed",
                                )
                    status = self.reducer_failure(source, strategy)
                    expected = (
                        "native IMS diagnostic reduction failed "
                        "code=ims_wds_second_start_invalid "
                        f"boundary={boundary} reason={reason} "
                        f"failed_check={failed_check} "
                        f"rejection_class={rejection_class}\n"
                    ).encode("ascii")
                    self.assertEqual(status, expected)
                    self.assertEqual(
                        self.classify_status(
                            status,
                            selected_second_start_strategy=strategy,
                        ),
                        "closed",
                    )
                    self.assertTrue(
                        self.failure_receipt_classifies(
                            status,
                            selected_second_start_strategy=strategy,
                        )
                    )

        for strategy, other in (
            (SECOND_START_STRATEGIES[0], SECOND_START_STRATEGIES[1]),
            (SECOND_START_STRATEGIES[1], SECOND_START_STRATEGIES[0]),
        ):
            arm_only = next(iter(projected[strategy] - projected[other]))
            boundary, reason, failed_check = arm_only
            rejection_class = (
                "canonical-no-effect"
                if strategy == SECOND_START_STRATEGIES[1]
                and arm_only
                == ("action-window", "start-rejected", "start-result")
                else "not-applicable"
            )
            record = (
                "native IMS diagnostic reduction failed "
                "code=ims_wds_second_start_invalid "
                f"boundary={boundary} reason={reason} "
                f"failed_check={failed_check} "
                f"rejection_class={rejection_class}\n"
            ).encode("ascii")
            with self.subTest(cross_arm=strategy):
                self.assertEqual(
                    self.classify_status(
                        record, selected_second_start_strategy=other
                    ),
                    "invalid",
                )
                self.assertFalse(
                    self.failure_receipt_classifies(
                        record, selected_second_start_strategy=other
                    )
                )

        rejected = (
            b"native IMS diagnostic reduction failed "
            b"code=ims_wds_second_start_invalid\n",
            b"native IMS diagnostic reduction failed "
            b"code=ims_wds_second_start_invalid reason=clock-invalid "
            b"boundary=action-entry failed_check=action-origin "
            b"rejection_class=not-applicable\n",
            b"native IMS diagnostic reduction failed "
            b"code=ims_wds_second_start_invalid boundary=action-entry "
            b"reason=unknown failed_check=action-origin "
            b"rejection_class=not-applicable\n",
            b"native IMS diagnostic reduction failed "
            b"code=ims_wds_second_start_invalid boundary=action-entry "
            b"reason=clock-invalid failed_check=action-origin "
            b"rejection_class=not-applicable raw=secret\n",
        )
        for record in rejected:
            for strategy in SECOND_START_STRATEGIES:
                with self.subTest(rejected=record, strategy=strategy):
                    self.assertEqual(
                        self.classify_status(
                            record,
                            selected_second_start_strategy=strategy,
                        ),
                        "invalid",
                    )
                    self.assertFalse(
                        self.failure_receipt_classifies(
                            record,
                            selected_second_start_strategy=strategy,
                        )
                    )

    def test_v36_stat_success_tail_surfaces_the_classified_second_start_invalid(
        self,
    ) -> None:
        strategy = "send-second-same-owner-ims-wds-start-once"
        row = next(
            candidate
            for candidate in v30_second_start_invalid_rows(strategy)
            if candidate[:3]
            == ("action-window", "start-rejected", "start-result")
        )
        source = v36_invalid_stream(
            strategy,
            row,
            "canonical-no-effect",
            optional_stat=V32_POST_QMI_WLAN0_STAT_SUCCESS,
        )
        status = self.reducer_failure(source, strategy)
        self.assertEqual(
            status,
            b"native IMS diagnostic reduction failed "
            b"code=ims_wds_second_start_invalid boundary=action-window "
            b"reason=start-rejected failed_check=start-result "
            b"rejection_class=canonical-no-effect\n",
        )
        self.assertEqual(
            self.classify_status(
                status, selected_second_start_strategy=strategy
            ),
            "closed",
        )
        self.assertTrue(
            self.failure_receipt_classifies(
                status, selected_second_start_strategy=strategy
            )
        )
        for private in (
            b"wlan0",
            b"payload_stat",
            b"mode=",
            b"dir=",
            b"reg=",
            b"blk=",
            b"size=",
            b"path=",
        ):
            with self.subTest(private=private):
                self.assertNotIn(private, status)

    def test_v30_generic_nas_cursor_and_defensive_projection_match_both_classifiers(
        self,
    ) -> None:
        bodies = tuple(
            embedded_python(self.runner, function)
            for function in ("classify_reducer_status", "persist_failure_receipt")
        )
        namespaces: list[dict[str, object]] = []
        for body in bodies:
            declarations = body[:body.index("\ndef closed_reducer_status")]
            namespace: dict[str, object] = {}
            exec(declarations, namespace)
            namespaces.append(namespace)

        phase_cases = (
            (5, "rx-cutoff", "rx-cutoff-rx", 8),
            (5, "slot-end", "slot-end-deadline", 9),
            (5, "slot-end", "transaction", 9),
            (6, "slot-start", "slot-start-clock", 9),
            (7, "window-end", "window-end-rx", 9),
        )
        for namespace in namespaces:
            cursor = namespace["v30_action_invalid_wds_cursor_reachable"]
            assert callable(cursor)
            for slot, boundary, failed_check, expected in phase_cases:
                values = {
                    "slot": str(slot), "boundary": boundary,
                    "failed_check": failed_check,
                    "ims_wds_next_transaction": str(expected),
                }
                self.assertTrue(cursor(values))
                values["ims_wds_next_transaction"] = str(
                    9 if expected == 8 else 8
                )
                self.assertFalse(cursor(values))

        defensive_bases = (
            action_invalid_overrides(
                slot=5, boundary="rx-cutoff", reason="transaction",
                failed_check="transaction", action_window_status=1,
                nas_requests_sent=5, nas_responses=5,
                nas_transactions_reserved=21, nas_slots_completed=5,
                nas_drain_checkpoints=12, nas_indications_consumed=0,
                nas_legacy_registration_one=0, nas_next_transaction=27,
                owner_closed=1, ims_wds_drains=1,
                imsa_drain_checkpoints=1, ims_wds_next_transaction=8,
                imsa_next_transaction=3,
            ),
            action_invalid_overrides(
                slot=7, boundary="window-end", reason="transaction",
                failed_check="transaction", action_window_status=1,
                nas_requests_sent=5, nas_responses=5,
                nas_transactions_reserved=25, nas_slots_completed=7,
                nas_drain_checkpoints=15, nas_indications_consumed=0,
                nas_legacy_registration_one=0, nas_next_transaction=31,
                owner_closed=1, ims_wds_drains=1,
                imsa_drain_checkpoints=1, ims_wds_next_transaction=9,
                imsa_next_transaction=3,
            ),
        )
        in_domain = {
            "nas_requests_sent": (0, 29),
            "nas_responses": (0, 29),
            "nas_transactions_reserved": (0, 25),
            "nas_slots_completed": (0, 7),
            "nas_drain_checkpoints": (0, 15),
            "nas_indications_consumed": (0, 64),
            "nas_legacy_registration_one": (0, 1),
            "nas_next_transaction": (1, 31),
            "ims_wds_drains": (0, 1),
            "imsa_drain_checkpoints": (0, 1),
            "ims_wds_next_transaction": (8, 9),
        }
        for namespace in namespaces:
            defensive = namespace["v30_defensive_nas_progress_guard_reachable"]
            assert callable(defensive)
            for base in defensive_bases:
                self.assertTrue(defensive(base))
                for field, domain in in_domain.items():
                    for value in domain:
                        with self.subTest(
                            helper="defensive", slot=base["slot"],
                            field=field, value=value,
                        ):
                            self.assertTrue(
                                defensive({**base, field: str(value)})
                            )
                self.assertFalse(defensive({**base, "owner_closed": "0"}))
                self.assertFalse(defensive({**base, "reason": "deadline"}))
                self.assertFalse(
                    defensive({**base, "failed_check": "window-end-rx"})
                )
                self.assertFalse(
                    defensive({**base, "action_window_status": "2"})
                )
                out_of_domain = {
                    "nas_next_transaction": (0, 32),
                    "ims_wds_next_transaction": (*range(0, 8), 10),
                    "imsa_next_transaction": (0, 1, 2, 4),
                }
                for field, values in out_of_domain.items():
                    for value in values:
                        with self.subTest(
                            helper="defensive-domain", slot=base["slot"],
                            field=field, value=value,
                        ):
                            self.assertFalse(
                                defensive({**base, field: str(value)})
                            )

        source_cases = (
            (
                "pre-action",
                dict(
                    slot=5, boundary="rx-cutoff", reason="wire-invalid",
                    failed_check="rx-cutoff-rx", sent=5, responses=5,
                    reserved=21, completed=5, drains=11, transaction=27,
                    wds_drains=1, imsa_drains=1,
                    ims_wds_next_transaction=8,
                ),
            ),
            (
                "post-action-slot5",
                dict(
                    slot=5, boundary="slot-end", reason="deadline",
                    failed_check="slot-end-deadline", sent=5, responses=5,
                    reserved=21, completed=5, drains=12, transaction=27,
                    wds_drains=1, imsa_drains=1,
                    ims_wds_next_transaction=9,
                ),
            ),
            (
                "slot6",
                dict(
                    slot=6, boundary="slot-start", reason="clock",
                    failed_check="slot-start-clock", sent=5, responses=5,
                    reserved=21, completed=6, drains=12, transaction=27,
                    wds_drains=1, imsa_drains=1,
                    ims_wds_next_transaction=9,
                ),
            ),
            (
                "window-end",
                dict(
                    slot=7, boundary="window-end", reason="wire-invalid",
                    failed_check="window-end-rx", sent=5, responses=5,
                    reserved=25, completed=7, drains=14, transaction=31,
                    wds_drains=1, imsa_drains=1,
                    ims_wds_next_transaction=9,
                ),
            ),
            (
                "pre-action",
                dict(
                    slot=5, boundary="rx-cutoff", reason="transaction",
                    failed_check="transaction", sent=5, responses=5,
                    reserved=21, completed=5, drains=12, transaction=27,
                    wds_drains=1, imsa_drains=1,
                    ims_wds_next_transaction=8,
                ),
            ),
            (
                "window-end",
                dict(
                    slot=7, boundary="window-end", reason="transaction",
                    failed_check="transaction", sent=5, responses=5,
                    reserved=25, completed=7, drains=15, transaction=31,
                    wds_drains=1, imsa_drains=1,
                    ims_wds_next_transaction=9,
                ),
            ),
        )
        for strategy in SECOND_START_STRATEGIES:
            for phase, fields in source_cases:
                marker = v30_nas_action_invalid_marker(**fields)
                status = self.reducer_failure(
                    v30_nas_action_invalid_stream(
                        strategy, marker, phase=phase
                    ),
                    strategy,
                )
                with self.subTest(strategy=strategy, phase=phase, fields=fields):
                    self.assertIn(
                        b"code=nas_auto_register_invalid ", status
                    )
                    self.assertEqual(
                        self.classify_status(
                            status,
                            selected_second_start_strategy=strategy,
                        ),
                        "closed",
                    )
                    self.assertTrue(
                        self.failure_receipt_classifies(
                            status,
                            selected_second_start_strategy=strategy,
                        )
                    )
                    for field, replacement in (
                        (b"nas_next_transaction=", b"32"),
                        (b"ims_wds_next_transaction=", b"10"),
                        (b"imsa_next_transaction=", b"4"),
                    ):
                        mutated = re.sub(
                            field + rb"[0-9]+", field + replacement,
                            status, count=1,
                        )
                        self.assertEqual(
                            self.classify_status(
                                mutated,
                                selected_second_start_strategy=strategy,
                            ),
                            "invalid",
                        )
                        self.assertFalse(
                            self.failure_receipt_classifies(
                                mutated,
                                selected_second_start_strategy=strategy,
                            )
                        )

        llp = (
            ROOT / "llp/0157-visceral-checkpoint-ladder.plan.md"
        ).read_text(encoding="utf-8")
        self.assertIn(
            "No out-of-domain defensive value enters\n"
            "structured detail; within-domain actual progress remains visible "
            "only in the\nexisting closed NAS-invalid field order.",
            llp,
        )
        self.assertNotIn("No defensive value enters public detail.", llp)

    def test_v27_nas_order_checkpoint_projection_is_exact_in_both_classifiers(self) -> None:
        allowed = {
            checkpoint: tuple(code.value for code in subordinate_codes)
            for checkpoint, subordinate_codes in (
                reducer.V27_NAS_AUTO_REGISTER_ORDER_SUBORDINATE_ALLOWLIST
            )
        }
        self.assertEqual(len(allowed), 37)
        self.assertEqual(len(allowed["upstream-success-adapter"]), 63)
        self.assertEqual(len(allowed["completed-action-prefix-adapter"]), 63)
        self.assertEqual(len(allowed["pre-window-adapter"]), 61)
        self.assertEqual(sum(map(len, allowed.values())), 221)
        for checkpoint, subordinate_codes in allowed.items():
            for subordinate_code in subordinate_codes:
                with self.subTest(
                    checkpoint=checkpoint, subordinate_code=subordinate_code
                ):
                    record = (
                        "native IMS diagnostic reduction failed "
                        "code=nas_auto_register_order "
                        f"checkpoint={checkpoint} "
                        f"subordinate_code={subordinate_code}\n"
                    ).encode("ascii")
                    self.assertEqual(self.classify_status(record), "closed")
                    self.assertTrue(self.failure_receipt_classifies(record))

        rejected = (
            b"native IMS diagnostic reduction failed "
            b"code=nas_auto_register_order\n",
            b"native IMS diagnostic reduction failed "
            b"code=nas_auto_register_order checkpoint=unknown "
            b"subordinate_code=nas_auto_register_order\n",
            b"native IMS diagnostic reduction failed "
            b"code=nas_auto_register_order checkpoint=action-slot-state "
            b"subordinate_code=payload_done_duplicate\n",
            b"native IMS diagnostic reduction failed "
            b"code=nas_auto_register_order checkpoint=post-payload "
            b"subordinate_code=nas_auto_register_order\n",
            b"native IMS diagnostic reduction failed "
            b"code=nas_auto_register_order "
            b"subordinate_code=nas_auto_register_order "
            b"checkpoint=action-slot-state\n",
            b"native IMS diagnostic reduction failed "
            b"code=nas_auto_register_order checkpoint=action-slot-state "
            b"subordinate_code=nas_auto_register_order extra=0\n",
        )
        for record in rejected:
            with self.subTest(rejected=record):
                self.assertEqual(self.classify_status(record), "invalid")
                self.assertFalse(self.failure_receipt_classifies(record))

    def test_v31_llp_host_only_order_contract_and_anchor_are_exact(self) -> None:
        llp = (
            ROOT / "llp/0157-visceral-checkpoint-ladder.plan.md"
        ).read_text(encoding="utf-8")
        heading = (
            "##### v31 closed IMS-WDS second-Start order checkpoint projection"
        )
        self.assertEqual(llp.count(heading), 1)
        section = llp[
            llp.index(heading):llp.index(
                "\n##### v35 post-QMI failed buffered-wait wrapper tail "
                "normalization"
            )
        ]
        for token in (
            V36_EXPERIMENT,
            "nclear-rung17b-ims-diagnostic-admission-v31",
            "ims_wds_second_start_order_projection="
            + IMS_WDS_SECOND_START_ORDER_PROJECTION,
            "nclear-rung17b-ims-diagnostic-launch-v11",
            "nclear-rung17b-ims-diagnostic-failure-v11",
            "nclear-rung17b-ims-diagnostic-result-v14",
            "nclear-rung17b-ims-diagnostic-167-v31-reserve-second-same-owner-"
            "ims-wds-start-closed-order-checkpoint",
            "nclear-rung17b-ims-diagnostic-168-v31-send-second-same-owner-"
            "ims-wds-start-once-closed-order-checkpoint",
            "program therefore sees `argc == 14`",
            "No builder or product artifact changes.",
            "next exact-framed\nobserved non-syshealth parent line",
            "discarded at that checkpoint without body-specific\nvalidation",
        ):
            with self.subTest(v31_llp_token=token):
                self.assertIn(token, section)
        expected_order = {
            checkpoint: tuple(subordinate_codes)
            for checkpoint, subordinate_codes in (
                reducer.V31_IMS_WDS_SECOND_START_ORDER_SUBORDINATE_ALLOWLIST
            )
        }
        self.assertEqual(sum(map(len, expected_order.values())), 20)
        for checkpoint, subordinate_codes in expected_order.items():
            row = "| `" + checkpoint + "` | " + "; ".join(
                "`" + code + "`" for code in subordinate_codes
            ) + " |"
            with self.subTest(v31_llp_checkpoint=checkpoint):
                self.assertIn(row, section)
        anchor = (
            "#v31-closed-ims-wds-second-start-order-checkpoint-projection"
        )
        referenced = ADMISSION.read_text(encoding="utf-8") + self.runner
        self.assertEqual(referenced.count(anchor), 3)

    def test_v32_llp_optional_stat_contract_and_anchor_are_exact(self) -> None:
        llp = (
            ROOT / "llp/0157-visceral-checkpoint-ladder.plan.md"
        ).read_text(encoding="utf-8")
        heading = "##### v32 post-QMI wlan0 optional-stat tail normalization"
        self.assertEqual(llp.count(heading), 1)
        section = llp[llp.index(heading):llp.index("\n### 17c. SMS")]
        for token in (
            V36_EXPERIMENT,
            "nclear-rung17b-ims-diagnostic-admission-v32",
            "post_qmi_wlan0_optional_stat_projection="
            + POST_QMI_WLAN0_OPTIONAL_STAT_PROJECTION,
            "passed positionally after the v31 order\nprojection",
            "reducer program\ntherefore sees `argc == 15`",
            "V31 arity (`argc == 14`)",
            "`experiment_contract`",
            "`nas_primary_projection_invalid`",
            "nclear-rung17b-ims-diagnostic-launch-v12",
            "nclear-rung17b-ims-diagnostic-failure-v12",
            "nclear-rung17b-ims-diagnostic-result-v15",
            "nclear-rung17b-ims-diagnostic-167-v32-reserve-second-same-owner-"
            "ims-wds-start-post-qmi-wlan0-optional-stat-tail-normalization",
            "nclear-rung17b-ims-diagnostic-168-v32-send-second-same-owner-"
            "ims-wds-start-once-post-qmi-wlan0-optional-stat-tail-"
            "normalization",
            "maps *every* `stat` error, not only `ENOENT`",
            "it is not proof of path absence",
            "A second-stat\n`payload_stat_failed` record",
            "exact 132-field v30/v31\norder",
            "600-second envelope",
            "replaces only\n`runner`, `reducer`, and `admission_tool`",
            "not new image numbers",
        ):
            with self.subTest(v32_llp_token=token):
                self.assertIn(token, section)
        anchor = "#v32-post-qmi-wlan0-optional-stat-tail-normalization"
        referenced = (
            ADMISSION.read_text(encoding="utf-8")
            + self.runner
            + REDUCER.read_text(encoding="utf-8")
        )
        self.assertEqual(referenced.count(anchor), 3)
        self.assertNotIn(POST_QMI_WLAN0_OPTIONAL_STAT_PROJECTION, self.builder)

    def test_v33_llp_continuity_order_contract_and_anchor_are_exact(
        self,
    ) -> None:
        llp = (
            ROOT / "llp/0157-visceral-checkpoint-ladder.plan.md"
        ).read_text(encoding="utf-8")
        heading = (
            "##### v33 closed NAS auto-register continuity-order checkpoint "
            "projection"
        )
        self.assertEqual(llp.count(heading), 1)
        section = llp[llp.index(heading):llp.index("\n### 17c. SMS")]
        for token in (
            V36_EXPERIMENT,
            "nclear-rung17b-ims-diagnostic-admission-v33",
            "nas_auto_register_continuity_order_projection="
            + NAS_AUTO_REGISTER_CONTINUITY_ORDER_PROJECTION,
            "fifteenth and final user argument",
            "`argc == 16`",
            "V32 arity (`argc == 15`)",
            "`experiment_contract`",
            "`nas_primary_projection_invalid`",
            "wrong, stale, or\nnon-identically swapped final projection",
            "v31 and v33 literals intentionally have identical bytes",
            "Swapping the final\nvalue with the unequal v32 optional-stat "
            "projection is rejected",
            "exact 132-field\nsuccess output",
            "600-second capture envelope",
            "all 25 current direct or mapped\ncontinuity-order sites",
            "21\ndirect sites use the outer",
            "four\nmapped catches preserve the caught `ErrorCode`",
            "exactly 270 pairs, not the 273-pair\nCartesian expansion",
            "nclear-rung17b-ims-diagnostic-launch-v13",
            "nclear-rung17b-ims-diagnostic-failure-v13",
            "nclear-rung17b-ims-diagnostic-result-v16",
            "nclear-rung17b-ims-diagnostic-167-v33-reserve-second-same-owner-"
            "ims-wds-start-closed-nas-auto-register-continuity-order-"
            "checkpoint",
            "nclear-rung17b-ims-diagnostic-168-v33-send-second-same-owner-"
            "ims-wds-start-once-closed-nas-auto-register-continuity-order-"
            "checkpoint",
            "The v32 status timing does not locate the failed relation",
            "does not prove that the optional-stat tail,\n`payload_done`",
            "replaces only `runner`, `reducer`, and `admission_tool`",
        ):
            with self.subTest(v33_llp_token=token):
                self.assertIn(token, section)
        expected = {
            checkpoint: tuple(code.value for code in subordinate_codes)
            for checkpoint, subordinate_codes in (
                reducer.V33_NAS_AUTO_REGISTER_CONTINUITY_ORDER_SUBORDINATE_ALLOWLIST
            )
        }
        self.assertEqual(len(expected), 25)
        self.assertEqual(sum(map(len, expected.values())), 270)
        for checkpoint in expected:
            with self.subTest(v33_llp_checkpoint=checkpoint):
                self.assertIn(checkpoint, section)
        for checkpoint, count in (
            ("continuity-invalid-private-core", 61),
            ("finish-actual-core", 63),
            ("finish-observed-core", 62),
            ("finish-synthetic-core", 63),
        ):
            row = re.compile(
                rf"\| `{re.escape(checkpoint)}` \| .* \| {count} \|"
            )
            self.assertRegex(section, row)
        anchor = (
            "#v33-closed-nas-auto-register-continuity-order-checkpoint-"
            "projection"
        )
        referenced = (
            ADMISSION.read_text(encoding="utf-8")
            + self.runner
            + REDUCER.read_text(encoding="utf-8")
        )
        self.assertEqual(referenced.count(anchor), 5)
        self.assertNotIn(
            NAS_AUTO_REGISTER_CONTINUITY_ORDER_PROJECTION,
            self.builder,
        )

    def test_v34_llp_voice_gate_state_contract_and_anchor_are_exact(
        self,
    ) -> None:
        llp = (
            ROOT / "llp/0157-visceral-checkpoint-ladder.plan.md"
        ).read_text(encoding="utf-8")
        heading = (
            "##### v34 closed voice-gate-state source-ordered "
            "first-failed-check projection"
        )
        self.assertEqual(llp.count(heading), 1)
        section = llp[llp.index(heading):llp.index("\n### 17c. SMS")]
        for token in (
            V36_EXPERIMENT,
            "nclear-rung17b-ims-diagnostic-admission-v34",
            "nas_auto_register_voice_gate_state_projection="
            + NAS_AUTO_REGISTER_VOICE_GATE_STATE_PROJECTION,
            "sixteenth and final user argument",
            "`argc == 17`",
            "V33 arity (`argc == 16`)",
            "`experiment_contract`",
            "`nas_primary_projection_invalid`",
            "exact v33 relation of 25 checkpoints\nand 270",
            "exact ordered detail fields `checkpoint subordinate_code "
            "failed_check`",
            "269 non-voice-gate pairs admit only "
            "`failed_check=not-applicable`",
            "exactly 275 triples",
            "voice_dial_gate prerequisites_ok=0",
            "invariant-unreachable",
            "remains `nas_auto_register_continuity_shape`",
            "nclear-rung17b-ims-diagnostic-launch-v14",
            "nclear-rung17b-ims-diagnostic-failure-v14",
            "nclear-rung17b-ims-diagnostic-result-v17",
            "nclear-rung17b-ims-diagnostic-167-v34-reserve-second-same-owner-"
            "ims-wds-start-closed-voice-gate-state-source-ordered-first-"
            "failed-check",
            "nclear-rung17b-ims-diagnostic-168-v34-send-second-same-owner-"
            "ims-wds-start-once-closed-voice-gate-state-source-ordered-first-"
            "failed-check",
            "changes no product or\nbuilder artifact",
            "exact 132-field\nsuccess output",
            "600-second capture envelope",
            "replaces only `runner`, `reducer`, and `admission_tool`",
            "Only a valid semantic reserve result plus durable exact-stock "
            "restoration\nreleases send",
        ):
            with self.subTest(v34_llp_token=token):
                self.assertIn(token, section)
        for token in (
            "20260821T032133Z.nclear-ims.10EhHx",
            "checkpoint=voice-gate-state\nsubordinate_code="
            "nas_auto_register_continuity_order",
            "The v33 pair is invalid and inconclusive; there is no v33 retry",
            "does not prove the gate value,\na duplicate, missing cutoff, "
            "second-Start status",
            "the summary is\nthe empty SHA-256 object at zero bytes, "
            "`LATEST` is absent",
        ):
            with self.subTest(v33_durable_closure=token):
                self.assertIn(token, llp)
        for failed_check in reducer.V34_VOICE_GATE_STATE_FAILED_CHECKS:
            with self.subTest(v34_llp_failed_check=failed_check):
                self.assertEqual(section.count("\n" + failed_check + "\n"), 1)
        self.assertEqual(
            len(reducer.V34_NAS_AUTO_REGISTER_CONTINUITY_ORDER_DETAIL_ALLOWLIST),
            275,
        )
        anchor = (
            "#v34-closed-voice-gate-state-source-ordered-first-failed-check-"
            "projection"
        )
        referenced = (
            ADMISSION.read_text(encoding="utf-8")
            + self.runner
            + REDUCER.read_text(encoding="utf-8")
        )
        self.assertEqual(referenced.count(anchor), 5)
        self.assertNotIn(
            NAS_AUTO_REGISTER_VOICE_GATE_STATE_PROJECTION,
            self.builder,
        )

    def test_v35_llp_failed_wait_tail_contract_and_anchor_are_exact(
        self,
    ) -> None:
        llp = (
            ROOT / "llp/0157-visceral-checkpoint-ladder.plan.md"
        ).read_text(encoding="utf-8")
        heading = (
            "##### v35 post-QMI failed buffered-wait wrapper tail "
            "normalization"
        )
        self.assertEqual(llp.count(heading), 1)
        section = llp[llp.index(heading):llp.index("\n### 17c. SMS")]
        for token in (
            V36_EXPERIMENT,
            "nclear-rung17b-ims-diagnostic-admission-v35",
            "post_qmi_cellular_failed_wait_tail_projection="
            + POST_QMI_CELLULAR_FAILED_WAIT_TAIL_PROJECTION,
            "seventeenth and final user argument",
            "`argc == 18`",
            "V34 arity (`argc == 17`)",
            "`experiment_contract`",
            "`nas_primary_projection_invalid`",
            "requires exactly one\nfixed line-79 command-failure marker",
            "payload_done script=/expose-rc lines=81 failures=1",
            "`timed_out=0 status=1`",
            "ordinary failures-0/status-0\nwrapper lane remains exact",
            "No unrelated lane gains the v35\nlinked normalization; legacy "
            "generic-line behavior remains unchanged",
            "`invalid-tail/failed-wait-marker`, for exactly 21 pairs",
            "nclear-rung17b-ims-diagnostic-launch-v15",
            "nclear-rung17b-ims-diagnostic-failure-v15",
            "nclear-rung17b-ims-diagnostic-result-v18",
            "nclear-rung17b-ims-diagnostic-167-v35-reserve-second-same-owner-"
            "ims-wds-start-post-qmi-failed-buffered-wait-wrapper-tail-"
            "normalization",
            "nclear-rung17b-ims-diagnostic-168-v35-send-second-same-owner-"
            "ims-wds-start-once-post-qmi-failed-buffered-wait-wrapper-tail-"
            "normalization",
            "changes no product or builder artifact",
            "exact 132-field success output",
            "600-second capture\nenvelope",
            "replaces only `runner`, `reducer`, and `admission_tool`",
            "Only a valid semantic reserve result plus durable exact-stock "
            "restoration\nreleases send",
        ):
            with self.subTest(v35_llp_token=token):
                self.assertIn(token, section)
        for token in (
            "20260821T050615Z.nclear-ims.txieQ5",
            "checkpoint=invalid-tail subordinate_code=wlan0-absence",
            "The v34 pair is invalid; there is no v34 retry",
            "It does not expose\nthe held row, prove which invalid reason "
            "occurred",
            "LATEST` is absent and failure-v14 proves restoration",
            "payload_command_failed line=79 optional=1 text=wait-qmi-"
            "cellular-buffered ims_diagnostic /tmp/expose-control/"
            "qmi-cellular.txt",
            "the v34 receipt does not validate\nthe downstream chain",
            "failure increments the recipe failure count to at least one",
            "A fresh v35 transcript must validate every link",
        ):
            with self.subTest(v34_durable_closure=token):
                self.assertIn(token, llp)
        self.assertEqual(
            reducer.POST_QMI_CELLULAR_FAILED_WAIT_TAIL_PROJECTION,
            POST_QMI_CELLULAR_FAILED_WAIT_TAIL_PROJECTION,
        )
        self.assertEqual(reducer.V35_OUTPUT_ORDER, reducer.V34_OUTPUT_ORDER)
        self.assertEqual(len(reducer.V35_OUTPUT_ORDER), 132)
        v35_order = {
            checkpoint: tuple(subordinate_codes)
            for checkpoint, subordinate_codes in (
                reducer.V35_IMS_WDS_SECOND_START_ORDER_SUBORDINATE_ALLOWLIST
            )
        }
        self.assertEqual(sum(map(len, v35_order.values())), 21)
        self.assertIn("failed-wait-marker", v35_order["invalid-tail"])
        self.assertEqual(
            reducer.V35_INVALID_WAIT_COMMAND_FAILED,
            b"EXPOSE payload event=payload_command_failed line=79 optional=1 "
            b"text=wait-qmi-cellular-buffered ims_diagnostic "
            b"/tmp/expose-control/qmi-cellular.txt",
        )
        self.assertEqual(
            reducer.V35_INVALID_PAYLOAD_DONE,
            b"EXPOSE payload event=payload_done script=/expose-rc lines=81 "
            b"failures=1",
        )
        recipe_lines = self.payload_bytes.splitlines()
        self.assertEqual(
            recipe_lines[78],
            b"optional:wait-qmi-cellular-buffered ims_diagnostic "
            b"/tmp/expose-control/qmi-cellular.txt",
        )
        self.assertEqual(
            recipe_lines[79],
            b"optional:stat-optional wlan0_absent_after_qmi "
            b"/sys/class/net/wlan0",
        )
        expose_tool = EXPOSE_TOOL.read_text(encoding="utf-8")
        for token in (
            'payload_acm_markerf("event=payload_command_failed line=%d '
            'optional=%d text=%.160s",',
            'payload_acm_markerf("event=payload_done script=%s lines=%d '
            'failures=%d",',
            "return failures == 0 && !payload_acm_required_write_failed ? "
            "0 : 1;",
        ):
            self.assertIn(token, expose_tool)
        anchor = (
            "#v35-post-qmi-failed-buffered-wait-wrapper-tail-normalization"
        )
        for path in (ADMISSION, RUNNER, REDUCER):
            with self.subTest(v35_ref_path=path.name):
                self.assertIn(anchor, path.read_text(encoding="utf-8"))
        self.assertNotIn(
            POST_QMI_CELLULAR_FAILED_WAIT_TAIL_PROJECTION,
            self.builder,
        )
        self.assertNotIn(
            "--post-qmi-cellular-failed-wait-tail-projection",
            self.runner + section,
        )

    def test_v36_llp_rejection_class_contract_and_anchor_are_exact(
        self,
    ) -> None:
        llp = (
            ROOT / "llp/0157-visceral-checkpoint-ladder.plan.md"
        ).read_text(encoding="utf-8")
        heading = (
            "##### v36 privacy-closed IMS WDS second-Start "
            "rejection-class projection"
        )
        self.assertEqual(llp.count(heading), 1)
        section = llp[llp.index(heading):llp.index("\n### 17c. SMS")]
        for token in (
            V36_EXPERIMENT,
            "nclear-rung17b-ims-diagnostic-admission-v36",
            "ims_wds_second_start_rejection_class_projection="
            + IMS_WDS_SECOND_START_REJECTION_CLASS_PROJECTION,
            "ims_wds_second_start_rejection_class_field_position="
            "after-failed-check-universal-v1",
            "ims_wds_second_start_rejection_class_raw_retention=none",
            "eighteenth\nand final user argument",
            "`argc == 19`",
            "V35 arity\n(`argc == 18`)",
            "`experiment_contract`",
            "`nas_primary_projection_invalid`",
            "exactly 12 reserve rows and 21 send rows, for 33",
            "11 reserve quadruples and 18 send quadruples, 29 total",
            "yields 19 distinct public quadruples",
            "`boundary reason failed_check rejection_class`",
            "nclear-rung17b-ims-diagnostic-launch-v16",
            "nclear-rung17b-ims-diagnostic-failure-v16",
            "nclear-rung17b-ims-diagnostic-result-v19",
            "EXPOSE_RUNG17B_DIAGNOSTIC_IMS_WDS_SECOND_START_REJECTION_"
            "CLASS_PROJECTION=1",
            "/home/ccheever/expose-build/nclear-source-ims-wds-second-"
            "start-v36-169",
            "bootimg-nclear-rung17b-ims-bootstrap-no-dial-diagnostic-"
            "from-acm163-169",
            "bootimg-nclear-rung17b-ims-bootstrap-no-dial-diagnostic-"
            "from-acm163-170",
            "nclear-rung17b-ims-diagnostic-169-v36-reserve-second-same-"
            "owner-ims-wds-start-closed-second-start-rejection-class",
            "nclear-rung17b-ims-diagnostic-170-v36-send-second-same-owner-"
            "ims-wds-start-once-closed-second-start-rejection-class",
            "fresh\nImages 169/170",
            "exact 132-field success output",
            "600-second capture envelope",
            "transfer and run reserve169 first exactly once",
            "Send170 remains held",
        ):
            with self.subTest(v36_llp_token=token):
                self.assertIn(token, section)
        for rejection_class in (
            "not-applicable",
            "canonical-no-effect",
            "canonical-other-error",
            "noncanonical-rejected-pair",
        ):
            with self.subTest(v36_llp_rejection_class=rejection_class):
                self.assertIn(rejection_class, section)
        for token in (
            "20260821T094902Z.nclear-ims.YuE4Ql",
            "20260821T075216Z.nclear-ims.092b3z",
            "boundary=action-window reason=start-rejected "
            "failed_check=start-result",
            "The v35 pair is invalid;\nthere is no v35 retry",
            "not credited as received or accepted",
            "cannot\ndistinguish QMI no-effect from another QMI error",
            "LATEST` is absent, and failure-v15 proves exact-stock",
            "3058bbcf44250c4b972fe2985ed9c577597104f8dd8dfe69875e27249ae31548/193",
        ):
            with self.subTest(v35_durable_closure=token):
                self.assertIn(token, llp)
        self.assertEqual(
            reducer.IMS_WDS_SECOND_START_REJECTION_CLASS_PROJECTION,
            IMS_WDS_SECOND_START_REJECTION_CLASS_PROJECTION,
        )
        self.assertEqual(reducer.V36_OUTPUT_ORDER, reducer.V35_OUTPUT_ORDER)
        self.assertEqual(len(reducer.V36_OUTPUT_ORDER), 132)
        self.assertEqual(
            len(reducer._V36_IMS_WDS_SECOND_START_INVALID_ROWS), 33
        )
        arm_maps = dict(
            reducer.V36_IMS_WDS_SECOND_START_INVALID_ARM_DETAIL_ALLOWLIST
        )
        self.assertEqual(
            {key: len(value) for key, value in arm_maps.items()},
            {
                SECOND_START_STRATEGIES[0]: 11,
                SECOND_START_STRATEGIES[1]: 18,
            },
        )
        self.assertEqual(
            len(reducer.V36_IMS_WDS_SECOND_START_INVALID_DETAIL_ALLOWLIST),
            19,
        )
        projection_key = "ims_wds_second_start_rejection_class_projection"
        self.assertEqual(
            admission.HOST_REDUCTION[projection_key],
            admission.V36_IDENTITY_COMMON_SAFETY[projection_key],
        )
        self.assertIn(projection_key, admission.IDENTITY_KEYS)
        for host_only_key in (
            "ims_wds_second_start_order_projection",
            "post_qmi_wlan0_optional_stat_projection",
            "nas_auto_register_continuity_order_projection",
            "nas_auto_register_voice_gate_state_projection",
            "post_qmi_cellular_failed_wait_tail_projection",
        ):
            self.assertNotIn(host_only_key, admission.IDENTITY_KEYS)
        anchor = (
            "#v36-privacy-closed-ims-wds-second-start-rejection-class-"
            "projection"
        )
        for path in (ADMISSION, RUNNER, REDUCER, PRODUCER, WIRE, BUILDER):
            with self.subTest(v36_ref_path=path.name):
                self.assertIn(anchor, path.read_text(encoding="utf-8"))
        self.assertIn(
            "--ims-wds-second-start-rejection-class-projection",
            self.builder,
        )
        self.assertNotIn(
            "--ims-wds-second-start-rejection-class-projection",
            self.runner,
        )

    def test_v37_wms_transport_query_is_one_empty_read_before_imsa(
        self,
    ) -> None:
        function_start = self.producer.index(
            "static int bootstrap_wms_transport_registration("
        )
        function_end = self.producer.index(
            "\n}\n#endif", function_start
        )
        function = self.producer[function_start:function_end]
        for token in (
            "client_open(client, 5)",
            "qmi_request(client, 0x004a, NULL, 0",
            "response_length != sizeof(struct qmi_header) + 11u",
            "type == 0x02 && tlv_length == 4",
            "type == 0x10 && tlv_length == 1",
            "registration_present=1 bytes=%zu",
        ):
            with self.subTest(producer_token=token):
                self.assertIn(token, function)
        self.assertNotIn("response[offset]", function)
        self.assertEqual(function.count("qmi_request(client, 0x004a"), 1)

        main_call = self.producer.index(
            "wms_transport_query = bootstrap_wms_transport_registration("
        )
        imsa_pre = self.producer.index(
            "imsa_pre_window_status = run_imsa_pre_window(", main_call
        )
        cleanup = self.producer.index(
            "if (wms_transport_client.fd >= 0) "
            "close(wms_transport_client.fd);",
            imsa_pre,
        )
        self.assertLess(main_call, imsa_pre)
        self.assertLess(imsa_pre, cleanup)
        guard_start = self.producer.index(
            "#if defined(EXPOSE_RUNG17B_DIAGNOSTIC_WMS_TRANSPORT_QUERY)"
        )
        guard_end = self.producer.index("#endif", guard_start)
        guard = self.producer[guard_start:guard_end]
        self.assertIn(
            "EXPOSE_RUNG17B_DIAGNOSTIC_IMS_WDS_SECOND_START_RESERVE",
            guard,
        )
        self.assertIn(
            "EXPOSE_RUNG17B_DIAGNOSTIC_IMS_WDS_SECOND_START_SEND_ONCE",
            guard,
        )

        for token in (
            "expected_diagnostic_image_number=171",
            "bootimg-nclear-rung17b-ims-bootstrap-wms-transport-query-"
            "no-dial-from-acm163-171",
            "-DEXPOSE_RUNG17B_DIAGNOSTIC_WMS_TRANSPORT_QUERY=1",
            'echo "wms_transport_query_strategy='
            'send-empty-once-post-dfs-pre-imsa"',
            'echo "wms_transport_query_service=5"',
            'echo "wms_transport_query_message=0x004a"',
            'echo "wms_transport_query_request_body_bytes=0"',
            'echo "wms_transport_query_requests_sent=1"',
            'echo "wms_transport_query_owner_retained_through_observation=1"',
            "diagnostic_runner_success_summary_field_count=133",
        ):
            with self.subTest(builder_token=token):
                self.assertIn(token, self.builder)

        self.assertEqual(
            admission.WMS_TRANSPORT_REGISTRATION_PROJECTION,
            reducer.WMS_TRANSPORT_REGISTRATION_PROJECTION,
        )
        self.assertEqual(len(reducer.V37_OUTPUT_ORDER), 133)
        wms_index = reducer.V37_OUTPUT_ORDER.index(
            "wms_transport_registration_success"
        )
        self.assertEqual(
            reducer.V37_OUTPUT_ORDER[wms_index - 1],
            "ims_owner_post_dfs_settings_transaction",
        )

    def test_v28_stage0_completion_failure_projection_is_exact_in_both_classifiers(self) -> None:
        allowed = {
            checkpoint: tuple(reasons)
            for checkpoint, reasons in (
                reducer.V28_STAGE0_PAYLOAD_COMPLETION_ALLOWLIST
            )
        }
        self.assertEqual(
            allowed,
            {
                "payload-exit": ("shape", "order", "relation"),
                "payload-snapshot": ("shape", "order", "relation"),
                "control-done": ("shape", "order", "relation"),
                "tail-ticks": ("shape", "order", "relation"),
                "terminal-eof": ("order",),
            },
        )
        self.assertEqual(sum(map(len, allowed.values())), 13)
        for selected_strategy in IMS_LINK_LIVENESS_STRATEGIES:
            for checkpoint, reasons in allowed.items():
                for reason in reasons:
                    with self.subTest(
                        selected_strategy=selected_strategy,
                        checkpoint=checkpoint,
                        reason=reason,
                    ):
                        record = (
                            "native IMS diagnostic reduction failed "
                            "code=stage0_payload_completion_invalid "
                            f"checkpoint={checkpoint} reason={reason}\n"
                        ).encode("ascii")
                        self.assertEqual(
                            self.classify_status(
                                record, selected_strategy=selected_strategy
                            ),
                            "closed",
                        )
                        self.assertTrue(
                            self.failure_receipt_classifies(
                                record, selected_strategy=selected_strategy
                            )
                        )

        rejected = (
            b"native IMS diagnostic reduction failed "
            b"code=stage0_payload_completion_invalid\n",
            b"native IMS diagnostic reduction failed "
            b"code=stage0_payload_completion_invalid checkpoint=unknown "
            b"reason=order\n",
            b"native IMS diagnostic reduction failed "
            b"code=stage0_payload_completion_invalid checkpoint=terminal-eof "
            b"reason=shape\n",
            b"native IMS diagnostic reduction failed "
            b"code=stage0_payload_completion_invalid checkpoint=payload-exit "
            b"reason=unknown\n",
            b"native IMS diagnostic reduction failed "
            b"code=stage0_payload_completion_invalid reason=shape "
            b"checkpoint=payload-exit\n",
            b"native IMS diagnostic reduction failed "
            b"code=stage0_payload_completion_invalid checkpoint=payload-exit "
            b"reason=shape extra=0\n",
        )
        for record in rejected:
            with self.subTest(rejected=record):
                self.assertEqual(self.classify_status(record), "invalid")
                self.assertFalse(self.failure_receipt_classifies(record))

    def test_v29_owner_invalid_projection_is_exact_in_both_classifiers(self) -> None:
        for strategy, triples in V29_OWNER_INVALID_PROJECTED.items():
            self.assertEqual(
                len(triples), 7 if strategy == STRATEGIES[0] else 8
            )
            for boundary, reason, failed_check in triples:
                with self.subTest(
                    strategy=strategy,
                    boundary=boundary,
                    reason=reason,
                    failed_check=failed_check,
                ):
                    record = (
                        "native IMS diagnostic reduction failed "
                        "code=nas_owner_lifetime_invalid "
                        f"boundary={boundary} reason={reason} "
                        f"failed_check={failed_check}\n"
                    ).encode("ascii")
                    self.assertEqual(
                        self.classify_status(record, selected_strategy=strategy),
                        "closed" if strategy == STRATEGIES[0] else "invalid",
                    )
                    self.assertEqual(
                        self.failure_receipt_classifies(record, strategy),
                        strategy == STRATEGIES[0],
                    )

        close_only = (
            b"native IMS diagnostic reduction failed "
            b"code=nas_owner_lifetime_invalid boundary=cutoff-action "
            b"reason=owner-close-failed failed_check=owner-action\n"
        )
        retain_only = (
            b"native IMS diagnostic reduction failed "
            b"code=nas_owner_lifetime_invalid boundary=continuity-release "
            b"reason=owner-close-failed failed_check=continuity-release\n"
        )
        retain_only_owner_action = (
            b"native IMS diagnostic reduction failed "
            b"code=nas_owner_lifetime_invalid boundary=cutoff-action "
            b"reason=internal-contract failed_check=owner-action\n"
        )
        self.assertEqual(
            self.classify_status(close_only, selected_strategy=STRATEGIES[1]),
            "invalid",
        )
        self.assertFalse(self.failure_receipt_classifies(close_only, STRATEGIES[1]))
        self.assertEqual(
            self.classify_status(retain_only, selected_strategy=STRATEGIES[0]),
            "invalid",
        )
        self.assertFalse(self.failure_receipt_classifies(retain_only, STRATEGIES[0]))
        self.assertEqual(
            self.classify_status(
                retain_only_owner_action, selected_strategy=STRATEGIES[0]
            ),
            "invalid",
        )
        self.assertFalse(
            self.failure_receipt_classifies(
                retain_only_owner_action, STRATEGIES[0]
            )
        )

        rejected = (
            b"native IMS diagnostic reduction failed "
            b"code=nas_owner_lifetime_invalid\n",
            b"native IMS diagnostic reduction failed "
            b"code=nas_owner_lifetime_invalid boundary=cutoff-action "
            b"reason=owner-close-failed failed_check=continuity-release\n",
            b"native IMS diagnostic reduction failed "
            b"code=nas_owner_lifetime_invalid boundary=continuity-release "
            b"reason=internal-contract failed_check=terminal-progress\n",
            b"native IMS diagnostic reduction failed "
            b"code=nas_owner_lifetime_invalid reason=clock-invalid "
            b"boundary=cutoff-action failed_check=action-origin\n",
            b"native IMS diagnostic reduction failed "
            b"code=nas_owner_lifetime_invalid boundary=cutoff-action "
            b"reason=clock-invalid failed_check=action-origin raw=secret\n",
        )
        for record in rejected:
            for strategy in STRATEGIES:
                with self.subTest(rejected=record, strategy=strategy):
                    self.assertEqual(
                        self.classify_status(
                            record, selected_strategy=strategy
                        ),
                        "invalid",
                    )
                    self.assertFalse(
                        self.failure_receipt_classifies(record, strategy)
                    )

    def test_cellular_done_invalid_is_exact_and_reachable_in_both_runner_classifiers(self) -> None:
        classify_body = embedded_python(self.runner, "classify_reducer_status")
        receipt_body = embedded_python(self.runner, "persist_failure_receipt")
        helper_start = "def v23_action_invalid_detail_reachable(values):"
        helper_end = "\ndef closed_reducer_status"
        classify_helpers = ast.parse(
            classify_body[
                classify_body.index(helper_start):classify_body.index(helper_end)
            ]
        )
        receipt_helpers = ast.parse(
            receipt_body[
                receipt_body.index(helper_start):receipt_body.index(helper_end)
            ]
        )
        def helper_definitions(tree: ast.Module) -> dict[str, str]:
            return {
                node.name: ast.dump(node, include_attributes=False)
                for node in tree.body
                if isinstance(node, ast.FunctionDef)
            }

        self.assertEqual(
            helper_definitions(classify_helpers),
            helper_definitions(receipt_helpers),
        )
        self.assertEqual(
            CELLULAR_DONE_INVALID_FIELDS,
            reducer.V30_CELLULAR_DONE_INVALID_FIELD_NAMES,
        )

        def assert_pair(overrides: dict[str, str], accepted: bool) -> None:
            record = self.status_record(
                "cellular_done_invalid",
                CELLULAR_DONE_INVALID_FIELDS,
                STRATEGIES[0],
                overrides,
            )
            self.assertEqual(
                self.classify_status(record), "closed" if accepted else "invalid"
            )
            self.assertEqual(self.failure_receipt_classifies(record), accepted)

        gate_cases = {
            "dms": {},
            "pre-window": {
                "pre_window_entry_blocker": "ims-wds-prefix",
                "dms_success": 1,
            },
            "post-general-wds": {
                "pre_window_entry_blocker": "none",
                "dms_success": 1, "imsa_pre_window_status": 0,
            },
            "cellular-fixed": {
                "pre_window_entry_blocker": "none",
                "action_state": "owner-release", "action_slots_completed": 7,
                "continuity_state": "terminal",
                "continuity_result": "survived",
                "readiness_slots_completed": 2,
                "dms_success": 1, "imsa_pre_window_status": 0,
                "post_general_wds_success": 1, "nas_action_status": 0,
                "ims_link_liveness_status": 0,
                "nas_owner_lifetime_status": 0,
                "ims_wds_second_start_status": 0,
                "nas_continuity_status": 0, "nas_readiness_status": 0,
                "nas_serving_observation": 0,
                "cellular_fixed_failure": "syshealth",
            },
        }
        self.assertEqual(
            set(gate_cases),
            set(reducer.V30_CELLULAR_DONE_INVALID_FAILED_GATES)
            - {
                "ims-link-liveness", "nas-owner-lifetime",
                "ims-wds-second-start",
            },
        )
        for gate, changes in gate_cases.items():
            for strategy in STRATEGIES:
                with self.subTest(valid_gate=gate, strategy=strategy):
                    values = cellular_done_invalid_overrides(
                        failed_gate=gate, **changes
                    )
                    assert_pair(values, True)
                    values["failed_gate"] = (
                        "dms" if gate != "dms" else "pre-window"
                    )
                    assert_pair(values, False)

        # The raw v26 marker joins the liveness error internally, but the
        # reducer can only publish that state as ims_link_liveness_invalid.
        # A forged cross-family cellular_done_invalid receipt is impossible.
        for action_state, slots in (
            ("liveness-prepare", 0), ("liveness-slot4", 4)
        ):
            with self.subTest(forged_liveness_cellular_family=action_state):
                assert_pair(
                    cellular_done_invalid_overrides(
                        failed_gate="ims-link-liveness",
                        pre_window_entry_blocker="none",
                        action_state=action_state,
                        action_slots_completed=slots,
                        dms_success=1,
                        imsa_pre_window_status=0,
                        post_general_wds_success=1,
                        nas_action_status=1,
                        ims_link_liveness_status=1,
                        nas_owner_lifetime_status=3,
                        nas_continuity_status=4,
                        nas_readiness_status=2,
                        nas_serving_observation=0,
                    ),
                    False,
                )

        # The raw v29 marker joins owner failures internally, but the reducer
        # publishes those only as nas_owner_lifetime_invalid.
        for action_state, slots in (("owner-cutoff", 7), ("owner-release", 7)):
            with self.subTest(forged_owner_cellular_family=action_state):
                assert_pair(
                    cellular_done_invalid_overrides(
                        failed_gate="nas-owner-lifetime",
                        pre_window_entry_blocker="none",
                        action_state=action_state,
                        action_slots_completed=slots,
                        dms_success=1,
                        imsa_pre_window_status=0,
                        post_general_wds_success=1,
                        nas_action_status=1,
                        ims_link_liveness_status=0,
                        nas_owner_lifetime_status=1,
                        nas_continuity_status=4,
                        nas_readiness_status=2,
                        nas_serving_observation=0,
                    ),
                    False,
                )

        for blocker in (
            "ims-wds-prefix", "dfs-policy-prefix", "post-dfs-settings",
        ):
            with self.subTest(valid_pre_window_blocker=blocker):
                assert_pair(
                    cellular_done_invalid_overrides(
                        failed_gate="pre-window",
                        pre_window_entry_blocker=blocker,
                        dms_success=1,
                    ),
                    True,
                )
        for blocker in (
            "ims-wds-prefix", "dfs-policy-prefix", "post-dfs-settings", "none",
        ):
            with self.subTest(invalid_dms_blocker=blocker):
                assert_pair(
                    cellular_done_invalid_overrides(
                        pre_window_entry_blocker=blocker
                    ),
                    False,
                )
        for blocker in ("not-reached", "none"):
            with self.subTest(invalid_pre_window_blocker=blocker):
                assert_pair(
                    cellular_done_invalid_overrides(
                        failed_gate="pre-window",
                        pre_window_entry_blocker=blocker,
                        dms_success=1,
                    ),
                    False,
                )
        for blocker in (
            "not-reached", "ims-wds-prefix", "dfs-policy-prefix",
            "post-dfs-settings",
        ):
            with self.subTest(invalid_post_general_wds_blocker=blocker):
                assert_pair(
                    cellular_done_invalid_overrides(
                        failed_gate="post-general-wds",
                        pre_window_entry_blocker=blocker,
                        dms_success=1,
                        imsa_pre_window_status=0,
                    ),
                    False,
                )

        progress_cases = (
            {"continuity_result": "survived", "nas_continuity_status": 0,
             "readiness_slots_completed": 2, "nas_readiness_status": 0},
            {"continuity_result": "target-disconnected",
             "nas_continuity_status": 2, "readiness_slots_completed": 0,
             "nas_readiness_status": 2},
            {"continuity_result": "non-target", "nas_continuity_status": 3,
             "readiness_slots_completed": 0, "nas_readiness_status": 2,
             "nas_legacy_registration_one": 0,
             "expected_nas_legacy_registration_one": 0},
        )
        for index, changes in enumerate(progress_cases):
            with self.subTest(valid_progress=index):
                assert_pair(
                    cellular_done_invalid_overrides(
                        failed_gate="cellular-fixed",
                        pre_window_entry_blocker="none",
                        action_state="owner-release", action_slots_completed=7,
                        continuity_state="terminal", dms_success=1,
                        imsa_pre_window_status=0,
                        post_general_wds_success=1, nas_action_status=0,
                        ims_link_liveness_status=0,
                        nas_owner_lifetime_status=0,
                        ims_wds_second_start_status=0,
                        nas_serving_observation=0,
                        cellular_fixed_failure="syshealth", **changes,
                    ),
                    True,
                )

        invalid_progress = (
            {"action_state": "owner-release", "action_slots_completed": 7,
             "continuity_state": "terminal", "continuity_result": "survived",
             "readiness_slots_completed": 2},
            {"action_state": "prefix"},
            {"action_slots_completed": 1},
            {"continuity_state": "active"},
            {"continuity_result": "survived"},
            {"readiness_slots_completed": 1},
            {"nas_action_status": 0},
            {"nas_continuity_status": 0},
            {"nas_readiness_status": 0},
            {"nas_serving_observation": 0},
            {"nas_legacy_registration_one": 1},
            {"expected_nas_legacy_registration_one": 1},
            {"dms_success": 1},
            {"imsa_pre_window_status": 0},
            {"post_general_wds_success": 1},
        )
        for index, changes in enumerate(invalid_progress):
            with self.subTest(invalid_progress=index):
                assert_pair(cellular_done_invalid_overrides(**changes), False)

        terminal_base = cellular_done_invalid_overrides(
            failed_gate="cellular-fixed", pre_window_entry_blocker="none",
            action_state="owner-release",
            action_slots_completed=7, continuity_state="terminal",
            continuity_result="survived", readiness_slots_completed=2,
            dms_success=1, imsa_pre_window_status=0,
            post_general_wds_success=1, nas_action_status=0,
            ims_link_liveness_status=0,
            nas_owner_lifetime_status=0,
            ims_wds_second_start_status=0,
            nas_continuity_status=0, nas_readiness_status=0,
            nas_serving_observation=0,
            cellular_fixed_failure="syshealth",
        )
        terminal_mutations = {
            "partial-action": {"action_state": "active"},
            "short-action": {"action_slots_completed": "6"},
            "active-continuity": {"continuity_state": "active"},
            "absent-result": {"continuity_result": "absent"},
            "bad-dms": {"dms_success": "0"},
            "bad-pre": {"imsa_pre_window_status": "3"},
            "bad-wds": {"post_general_wds_success": "0"},
            "bad-action-status": {"nas_action_status": "1"},
            "survival-continuity": {"nas_continuity_status": "2"},
            "survival-readiness-slots": {"readiness_slots_completed": "1"},
            "survival-readiness-status": {"nas_readiness_status": "2"},
            "serving": {"nas_serving_observation": "1"},
            "legacy-join": {"nas_legacy_registration_one": "1"},
            "unknown-expected-legacy": {
                "expected_nas_legacy_registration_one": "2"
            },
        }
        for label, changes in terminal_mutations.items():
            with self.subTest(terminal_mutation=label):
                assert_pair({**terminal_base, **changes}, False)
        for blocker in (
            "not-reached", "ims-wds-prefix", "dfs-policy-prefix",
            "post-dfs-settings",
        ):
            with self.subTest(invalid_cellular_fixed_blocker=blocker):
                assert_pair(
                    {**terminal_base, "pre_window_entry_blocker": blocker},
                    False,
                )

        invalid_domains = {
            "strategy": "wrong-arm",
            "failed_gate": "raw-qmi",
            "pre_window_entry_blocker": "raw-qmi",
            "action_state": "done",
            "action_slots_completed": 8,
            "continuity_state": "done",
            "continuity_result": "infrastructure-invalid",
            "readiness_slots_completed": 3,
            "dms_success": 2,
            "imsa_pre_window_status": 4,
            "post_general_wds_success": -1,
            "nas_action_status": 4,
            "nas_owner_lifetime_status": 4,
            "ims_wds_second_start_status": 4,
            "nas_continuity_status": 5,
            "nas_readiness_status": 3,
            "nas_serving_observation": 2,
            "nas_legacy_registration_one": 2,
            "expected_nas_legacy_registration_one": -1,
            "cellular_fixed_failure": "raw-field",
        }
        for field, value in invalid_domains.items():
            with self.subTest(invalid_field=field):
                assert_pair(
                    cellular_done_invalid_overrides(**{field: value}), False
                )
        for field in (
            "action_slots_completed", "readiness_slots_completed",
            "dms_success", "imsa_pre_window_status",
            "post_general_wds_success", "nas_action_status",
            "nas_owner_lifetime_status",
            "ims_wds_second_start_status",
            "nas_continuity_status", "nas_readiness_status",
            "nas_serving_observation", "nas_legacy_registration_one",
            "expected_nas_legacy_registration_one",
        ):
            with self.subTest(noncanonical_integer=field):
                assert_pair(
                    cellular_done_invalid_overrides(**{field: "00"}), False
                )

        for failed_gate in (
            "action-status", "continuity-status", "readiness-status",
            "serving-observation", "legacy-join",
        ):
            with self.subTest(unreachable_failed_gate=failed_gate):
                assert_pair(
                    cellular_done_invalid_overrides(failed_gate=failed_gate),
                    False,
                )
        for field in (
            "imsa_pre_window_status", "nas_action_status",
            "nas_owner_lifetime_status",
            "ims_wds_second_start_status",
            "nas_continuity_status", "nas_readiness_status",
            "nas_serving_observation", "nas_legacy_registration_one",
        ):
            with self.subTest(sentinel_rejected=field):
                assert_pair(
                    cellular_done_invalid_overrides(**{field: -1}), False
                )

        fixed_failures = tuple(
            reducer.V19_CELLULAR_DONE_INVALID_FIXED_FAILURES
        )
        self.assertEqual(set(fixed_failures), {"none", "syshealth"})
        for gate, prefix in (
            ("dms", {}),
            ("pre-window", {"dms_success": 1}),
            (
                "post-general-wds",
                {"dms_success": 1, "imsa_pre_window_status": 0},
            ),
        ):
            for fixed_failure in fixed_failures:
                with self.subTest(
                    early_gate=gate, fixed_failure=fixed_failure
                ):
                    assert_pair(
                        cellular_done_invalid_overrides(
                        failed_gate=gate,
                            pre_window_entry_blocker={
                                "dms": "not-reached",
                                "pre-window": "ims-wds-prefix",
                                "post-general-wds": "none",
                            }[gate],
                            cellular_fixed_failure=fixed_failure,
                            **prefix,
                        ),
                        fixed_failure == "none",
                    )
        for fixed_failure in set(fixed_failures) - {"syshealth"}:
            with self.subTest(terminal_fixed_rejected=fixed_failure):
                assert_pair(
                    cellular_done_invalid_overrides(
                        failed_gate="cellular-fixed", action_state="owner-release",
                        pre_window_entry_blocker="none",
                        action_slots_completed=7, continuity_state="terminal",
                        continuity_result="survived",
                        readiness_slots_completed=2, dms_success=1,
                        imsa_pre_window_status=0,
                        post_general_wds_success=1, nas_action_status=0,
                        ims_wds_second_start_status=0,
                        nas_continuity_status=0, nas_readiness_status=0,
                        nas_serving_observation=0,
                        cellular_fixed_failure=fixed_failure,
                    ),
                    False,
                )

        reordered = list(CELLULAR_DONE_INVALID_FIELDS)
        reordered[1], reordered[2] = reordered[2], reordered[1]
        record = self.status_record(
            "cellular_done_invalid", tuple(reordered), STRATEGIES[0],
            cellular_done_invalid_overrides(),
        )
        self.assertEqual(self.classify_status(record), "invalid")
        self.assertFalse(self.failure_receipt_classifies(record))
        legacy_fields = tuple(
            field for field in CELLULAR_DONE_INVALID_FIELDS
            if field != "pre_window_entry_blocker"
        )
        legacy_record = self.status_record(
            "cellular_done_invalid", legacy_fields, STRATEGIES[0],
            cellular_done_invalid_overrides(),
        )
        self.assertEqual(self.classify_status(legacy_record), "invalid")
        self.assertFalse(self.failure_receipt_classifies(legacy_record))
        extra = self.status_record(
            "cellular_done_invalid",
            CELLULAR_DONE_INVALID_FIELDS + ("raw_qmi",),
            STRATEGIES[0],
            cellular_done_invalid_overrides(raw_qmi="secret"),
        )
        self.assertEqual(self.classify_status(extra), "invalid")
        self.assertFalse(self.failure_receipt_classifies(extra))

    def test_failure_receipt_v16_is_private_restoration_proved_and_axes_bound(self) -> None:
        body = embedded_python(self.runner, "persist_failure_receipt")
        with tempfile.TemporaryDirectory() as temporary:
            run_root = Path(temporary) / "run"
            runs_root = run_root / "runs"
            evidence_root = runs_root / "20260819T120000Z"
            for path in (run_root, runs_root, evidence_root):
                path.mkdir()
                os.chmod(path, 0o700)
            identity = lambda path: (
                f"{os.stat(path).st_dev}:{os.stat(path).st_ino}"
            )
            digest = "1" * 64
            arguments = (
                str(evidence_root),
                str(run_root),
                "20260819T120000Z",
                identity(run_root),
                identity(runs_root),
                identity(evidence_root),
                "1",
                "1",
                "true",
                "restored-and-proved",
                "absent",
                "absent",
                "not-checked",
                "not-started",
                EXPERIMENT,
                NAS_STRATEGY,
                IMS_LINK_LIVENESS_STRATEGIES[0],
                STRATEGIES[0],
                SECOND_START_STRATEGIES[0],
                digest,
                digest,
                digest,
                digest,
                digest,
                digest,
            )
            completed = subprocess.run(
                [sys.executable, "-c", body, *arguments],
                check=False,
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )
            self.assertEqual(completed.returncode, 0, completed.stderr)
            receipt = evidence_root / "failure-result.txt"
            values = dict(
                row.split("=", 1)
                for row in receipt.read_text(encoding="ascii").splitlines()
            )
            self.assertEqual(
                values["schema"], "nclear-rung17b-ims-diagnostic-failure-v16"
            )
            self.assertEqual(values["nas_tail_strategy"], NAS_STRATEGY)
            self.assertEqual(
                values["ims_link_liveness_strategy"],
                IMS_LINK_LIVENESS_STRATEGIES[0],
            )
            self.assertEqual(
                values["nas_owner_lifetime_strategy"], STRATEGIES[0]
            )
            expected_owner = admission.NAS_OWNER_LIFETIME_SAFETY
            for key, value in expected_owner.items():
                self.assertEqual(values["expected_" + key], str(value))
            self.assertNotIn("nas_owner_lifetime_status", values)
            self.assertEqual(
                values["ims_wds_second_start_strategy"],
                SECOND_START_STRATEGIES[0],
            )
            expected_second = admission.IMS_WDS_SECOND_START_STRATEGIES[
                SECOND_START_STRATEGIES[0]
            ]
            for key, value in expected_second.items():
                self.assertEqual(values["expected_" + key], str(value))
            self.assertNotIn("ims_wds_second_start_status", values)
            self.assertEqual(values["stock_state"], "restored-and-proved")
            self.assertEqual(values["restore_required"], "true")
            self.assertEqual(os.stat(receipt).st_mode & 0o777, 0o600)
            self.assertEqual(
                (run_root / "LATEST_FAILURE").read_text(encoding="ascii"),
                str(evidence_root) + "\n",
            )

    def test_failure_receipt_rejects_noncanonical_primary_and_final_status(self) -> None:
        body = embedded_python(self.runner, "persist_failure_receipt")
        for index, field, value in (
            (6, "primary-leading-zero", "01"),
            (7, "final-leading-zero", "01"),
            (6, "primary-unicode-digit", "١"),
            (7, "final-unicode-digit", "١"),
        ):
            with self.subTest(field=field):
                with tempfile.TemporaryDirectory() as temporary:
                    run_root = Path(temporary) / "run"
                    runs_root = run_root / "runs"
                    evidence_root = runs_root / "20260819T120000Z"
                    for path in (run_root, runs_root, evidence_root):
                        path.mkdir()
                        os.chmod(path, 0o700)
                    identity = lambda path: (
                        f"{os.stat(path).st_dev}:{os.stat(path).st_ino}"
                    )
                    digest = "1" * 64
                    arguments = [
                        str(evidence_root),
                        str(run_root),
                        "20260819T120000Z",
                        identity(run_root),
                        identity(runs_root),
                        identity(evidence_root),
                        "1",
                        "1",
                        "true",
                        "restored-and-proved",
                        "absent",
                        "absent",
                        "not-checked",
                        "not-started",
                        EXPERIMENT,
                        NAS_STRATEGY,
                        IMS_LINK_LIVENESS_STRATEGIES[0],
                        STRATEGIES[0],
                        SECOND_START_STRATEGIES[0],
                        digest,
                        digest,
                        digest,
                        digest,
                        digest,
                        digest,
                    ]
                    arguments[index] = value
                    completed = subprocess.run(
                        [sys.executable, "-c", body, *arguments],
                        check=False,
                        text=True,
                        stdout=subprocess.PIPE,
                        stderr=subprocess.PIPE,
                    )
                    self.assertNotEqual(completed.returncode, 0)
                    self.assertFalse(
                        (evidence_root / "failure-result.txt").exists()
                    )

    def stage_artifacts(self, root: Path, strategy: str) -> tuple[Path, str]:
        fixture = admission_tests.NclearImsAdmissionTest(
            methodName=(
                "test_create_and_verify_v37_reserve_arm_binds_every_role"
            )
        )
        fixture.setUp()
        try:
            arguments = fixture.fixture(
                root,
                ims_wds_second_start_strategy=strategy,
            )
            names = {
                "boot_image": "boot.img",
                "build_identity": "rung17-build-identity.txt",
                "integration_inputs": "integration-inputs.sha256",
                "qmi_binary": "expose-qmi-cellular",
                "qmi_source": "expose-qmi-cellular.c",
                "payload": "expose-rung17b-n-clear-ims-diagnostic-target.rc",
                "builder": BUILDER.name,
                "runner": RUNNER.name,
                "reducer": REDUCER.name,
                "admission_tool": ADMISSION.name,
                "kernel_manifest": "kernel-manifest.txt",
                "builtin_initramfs_manifest": "builtin-initramfs.manifest",
            }
            for role, name in names.items():
                source = Path(getattr(arguments, role))
                destination = root / name
                destination.write_bytes(source.read_bytes())
                os.chmod(destination, 0o600)
                setattr(arguments, role, str(destination))
            (root / RUNNER.name).write_bytes(RUNNER.read_bytes())
            os.chmod(root / RUNNER.name, 0o700)
            (root / REDUCER.name).write_bytes(REDUCER.read_bytes())
            os.chmod(root / REDUCER.name, 0o600)
            admitted_source = ADMISSION.read_text(encoding="utf-8").replace(
                fixture.production_topology_sha256,
                fixture.FIXTURE_TOPOLOGY_SHA256,
            )
            (root / ADMISSION.name).write_text(
                admitted_source, encoding="utf-8"
            )
            os.chmod(root / ADMISSION.name, 0o600)
            arguments.output = str(root / "diagnostic-admission.json")
            admission.create(arguments)
            admission_path = Path(arguments.output)
            return (
                root / RUNNER.name,
                hashlib.sha256(admission_path.read_bytes()).hexdigest(),
            )
        finally:
            fixture.tearDown()

    def test_verify_artifacts_only_accepts_v37_reserve_and_rejects_old_selectors(
        self,
    ) -> None:
        for strategy in V37_SECOND_START_STRATEGIES:
            with self.subTest(strategy=strategy):
                with tempfile.TemporaryDirectory() as temporary:
                    root = Path(temporary)
                    runner_path, admission_sha = self.stage_artifacts(root, strategy)
                    environment = os.environ.copy()
                    environment.update(
                        {
                            "RUN_ROOT": str(root),
                            "EXPECTED_ADMISSION_SHA256": admission_sha,
                            "EXPECTED_EXPERIMENT": EXPERIMENT,
                            "EXPECTED_IMS_WDS_SECOND_START_STRATEGY": strategy,
                            "CAPTURE_SECONDS": "240",
                        }
                    )
                    completed = subprocess.run(
                        [self.bash, str(runner_path), "--verify-artifacts-only"],
                        check=False,
                        text=True,
                        env=environment,
                        stdout=subprocess.PIPE,
                        stderr=subprocess.PIPE,
                    )
                    self.assertEqual(completed.returncode, 0, completed.stderr)
                    self.assertIn(
                        "N-CLEAR diagnostic artifact admission verified",
                        completed.stdout,
                    )
                    environment["EXPECTED_NAS_TAIL_STRATEGY"] = NAS_STRATEGY
                    stale_tail = subprocess.run(
                        [self.bash, str(runner_path), "--verify-artifacts-only"],
                        check=False,
                        text=True,
                        env=environment,
                        stdout=subprocess.PIPE,
                        stderr=subprocess.PIPE,
                    )
                    self.assertNotEqual(stale_tail.returncode, 0)
                    self.assertIn(
                        "EXPECTED_NAS_TAIL_STRATEGY is a rejected v23-v25 selector",
                        stale_tail.stderr,
                    )
                    environment.pop("EXPECTED_NAS_TAIL_STRATEGY")
                    environment["EXPECTED_IMS_LINK_LIVENESS_STRATEGY"] = (
                        IMS_LINK_LIVENESS_STRATEGIES[0]
                    )
                    stale_liveness = subprocess.run(
                        [self.bash, str(runner_path), "--verify-artifacts-only"],
                        check=False,
                        text=True,
                        env=environment,
                        stdout=subprocess.PIPE,
                        stderr=subprocess.PIPE,
                    )
                    self.assertNotEqual(stale_liveness.returncode, 0)
                    self.assertIn(
                        "EXPECTED_IMS_LINK_LIVENESS_STRATEGY is a rejected "
                        "v26-v28 selector",
                        stale_liveness.stderr,
                    )
                    environment.pop("EXPECTED_IMS_LINK_LIVENESS_STRATEGY")
                    environment["EXPECTED_NAS_OWNER_LIFETIME_STRATEGY"] = (
                        STRATEGIES[0]
                    )
                    stale_owner = subprocess.run(
                        [self.bash, str(runner_path), "--verify-artifacts-only"],
                        check=False,
                        text=True,
                        env=environment,
                        stdout=subprocess.PIPE,
                        stderr=subprocess.PIPE,
                    )
                    self.assertNotEqual(stale_owner.returncode, 0)
                    self.assertIn(
                        "EXPECTED_NAS_OWNER_LIFETIME_STRATEGY is a rejected "
                        "v29 selector",
                        stale_owner.stderr,
                    )
                    environment.pop("EXPECTED_NAS_OWNER_LIFETIME_STRATEGY")
                    environment["EXPECTED_NAS_STRATEGY"] = (
                        "send-nas-auto-register-once"
                    )
                    rejected = subprocess.run(
                        [self.bash, str(runner_path), "--verify-artifacts-only"],
                        check=False,
                        text=True,
                        env=environment,
                        stdout=subprocess.PIPE,
                        stderr=subprocess.PIPE,
                    )
                    self.assertNotEqual(rejected.returncode, 0)
                    self.assertIn(
                        "EXPECTED_NAS_STRATEGY is a rejected v22 selector",
                        rejected.stderr,
                    )

    def test_rooted_artifact_admission_rejects_kernel_source_join_mutations(self) -> None:
        mutations = (
            (
                "kernel_manifest",
                "kernel_source_commit=" + admission.BASE_KERNEL_COMMIT,
                "kernel_source_commit=" + "2" * 40,
            ),
            (
                "kernel_manifest",
                "kernel_source_archive_sha256=" + "1" * 64,
                "kernel_source_archive_sha256=" + "0" * 64,
            ),
            (
                "build_identity",
                "base_kernel_commit=" + admission.BASE_KERNEL_COMMIT,
                "base_kernel_commit=" + "2" * 40,
            ),
        )
        for role, old, new in mutations:
            with self.subTest(role=role, replacement=new):
                with tempfile.TemporaryDirectory() as temporary:
                    root = Path(temporary)
                    runner_path, _ = self.stage_artifacts(
                        root, SECOND_START_STRATEGIES[0]
                    )
                    role_path = root / {
                        "kernel_manifest": "kernel-manifest.txt",
                        "build_identity": "rung17-build-identity.txt",
                    }[role]
                    raw = role_path.read_text(encoding="ascii")
                    self.assertEqual(raw.count(old), 1)
                    role_path.write_text(raw.replace(old, new), encoding="ascii")
                    os.chmod(role_path, 0o600)
                    admission_path = root / "diagnostic-admission.json"
                    document = json.loads(admission_path.read_bytes())
                    changed = role_path.read_bytes()
                    document["files"][role] = {
                        "sha256": hashlib.sha256(changed).hexdigest(),
                        "size": len(changed),
                    }
                    admission_path.write_bytes(admission._canonical(document))
                    admission_sha = hashlib.sha256(
                        admission_path.read_bytes()
                    ).hexdigest()
                    environment = os.environ.copy()
                    environment.update(
                        {
                            "RUN_ROOT": str(root),
                            "EXPECTED_ADMISSION_SHA256": admission_sha,
                            "EXPECTED_EXPERIMENT": EXPERIMENT,
                            "EXPECTED_IMS_WDS_SECOND_START_STRATEGY":
                                SECOND_START_STRATEGIES[0],
                            "CAPTURE_SECONDS": "240",
                        }
                    )
                    completed = subprocess.run(
                        [self.bash, str(runner_path), "--verify-artifacts-only"],
                        check=False,
                        text=True,
                        env=environment,
                        stdout=subprocess.PIPE,
                        stderr=subprocess.PIPE,
                    )
                    self.assertNotEqual(completed.returncode, 0)
                    self.assertIn(
                        "diagnostic artifact admission failed",
                        completed.stderr,
                    )

    def test_runner_rejects_old_or_mutated_payload_normalization_contract(self) -> None:
        mutations = (
            (
                "admission-v35",
                lambda document: document.__setitem__(
                    "schema", "nclear-rung17b-ims-diagnostic-admission-v35"
                ),
            ),
            (
                "admission-v34",
                lambda document: document.__setitem__(
                    "schema", "nclear-rung17b-ims-diagnostic-admission-v34"
                ),
            ),
            (
                "admission-v33",
                lambda document: document.__setitem__(
                    "schema", "nclear-rung17b-ims-diagnostic-admission-v33"
                ),
            ),
            (
                "admission-v32",
                lambda document: document.__setitem__(
                    "schema", "nclear-rung17b-ims-diagnostic-admission-v32"
                ),
            ),
            (
                "admission-v31",
                lambda document: document.__setitem__(
                    "schema", "nclear-rung17b-ims-diagnostic-admission-v31"
                ),
            ),
            (
                "admission-v30",
                lambda document: document.__setitem__(
                    "schema", "nclear-rung17b-ims-diagnostic-admission-v30"
                ),
            ),
            (
                "admission-v29",
                lambda document: document.__setitem__(
                    "schema", "nclear-rung17b-ims-diagnostic-admission-v29"
                ),
            ),
            (
                "admission-v28",
                lambda document: document.__setitem__(
                    "schema", "nclear-rung17b-ims-diagnostic-admission-v28"
                ),
            ),
            (
                "admission-v27",
                lambda document: document.__setitem__(
                    "schema", "nclear-rung17b-ims-diagnostic-admission-v27"
                ),
            ),
            (
                "admission-v26",
                lambda document: document.__setitem__(
                    "schema", "nclear-rung17b-ims-diagnostic-admission-v26"
                ),
            ),
            (
                "admission-v24",
                lambda document: document.__setitem__(
                    "schema", "nclear-rung17b-ims-diagnostic-admission-v24"
                ),
            ),
            (
                "admission-v23",
                lambda document: document.__setitem__(
                    "schema", "nclear-rung17b-ims-diagnostic-admission-v23"
                ),
            ),
            (
                "admission-v21",
                lambda document: document.__setitem__(
                    "schema", "nclear-rung17b-ims-diagnostic-admission-v21"
                ),
            ),
            (
                "admission-v20",
                lambda document: document.__setitem__(
                    "schema", "nclear-rung17b-ims-diagnostic-admission-v20"
                ),
            ),
            (
                "admission-v19",
                lambda document: document.__setitem__(
                    "schema", "nclear-rung17b-ims-diagnostic-admission-v19"
                ),
            ),
            (
                "host-reduction-closed-v6",
                lambda document: document["host_reduction"].__setitem__(
                    "bootstrap_nas_primary_projection",
                    "first-required-substep-qmi-error-class-detail-closed-v6",
                ),
            ),
            (
                "host-reduction-closed-v5",
                lambda document: document["host_reduction"].__setitem__(
                    "bootstrap_nas_primary_projection",
                    "first-required-substep-qmi-error-class-detail-closed-v5",
                ),
            ),
            (
                "host-reduction-closed-v4",
                lambda document: document["host_reduction"].__setitem__(
                    "bootstrap_nas_primary_projection",
                    "first-required-substep-qmi-error-class-detail-closed-v4",
                ),
            ),
            (
                "missing-cellular-done-invalid-projection",
                lambda document: document["host_reduction"].pop(
                    "cellular_done_invalid_projection"
                ),
            ),
            (
                "v21-cellular-done-invalid-projection",
                lambda document: document["host_reduction"].__setitem__(
                    "cellular_done_invalid_projection",
                    "closed-first-failed-gate-no-raw-v1",
                ),
            ),
            (
                "mutated-cellular-done-invalid-projection",
                lambda document: document["host_reduction"].__setitem__(
                    "cellular_done_invalid_projection",
                    "producer-marker-joined-closed-first-gate-no-raw-v2",
                ),
            ),
            (
                "missing-nas-order-projection",
                lambda document: document["host_reduction"].pop(
                    "nas_auto_register_order_projection"
                ),
            ),
            (
                "mutated-nas-order-projection",
                lambda document: document["host_reduction"].__setitem__(
                    "nas_auto_register_order_projection",
                    "code-only-no-raw-v0",
                ),
            ),
            (
                "missing-stage0-payload-completion-projection",
                lambda document: document["host_reduction"].pop(
                    "stage0_payload_completion_projection"
                ),
            ),
            (
                "mutated-stage0-payload-completion-projection",
                lambda document: document["host_reduction"].__setitem__(
                    "stage0_payload_completion_projection",
                    "payload-done-is-terminal-no-raw-v0",
                ),
            ),
            (
                "wrong-type-stage0-payload-completion-projection",
                lambda document: document["host_reduction"].__setitem__(
                    "stage0_payload_completion_projection", 0
                ),
            ),
            (
                "missing-post-qmi-wlan0-optional-stat-projection",
                lambda document: document["host_reduction"].pop(
                    "post_qmi_wlan0_optional_stat_projection"
                ),
            ),
            (
                "mutated-post-qmi-wlan0-optional-stat-projection",
                lambda document: document["host_reduction"].__setitem__(
                    "post_qmi_wlan0_optional_stat_projection",
                    "fixed-label-path-missing-or-present-values-validated-"
                    "dropped-no-raw-v1",
                ),
            ),
            (
                "missing-nas-continuity-order-projection",
                lambda document: document["host_reduction"].pop(
                    "nas_auto_register_continuity_order_projection"
                ),
            ),
            (
                "mutated-nas-continuity-order-projection",
                lambda document: document["host_reduction"].__setitem__(
                    "nas_auto_register_continuity_order_projection",
                    "code-only-no-raw-v0",
                ),
            ),
            (
                "wrong-type-nas-continuity-order-projection",
                lambda document: document["host_reduction"].__setitem__(
                    "nas_auto_register_continuity_order_projection", 0
                ),
            ),
            (
                "missing-voice-gate-state-projection",
                lambda document: document["host_reduction"].pop(
                    "nas_auto_register_voice_gate_state_projection"
                ),
            ),
            (
                "mutated-voice-gate-state-projection",
                lambda document: document["host_reduction"].__setitem__(
                    "nas_auto_register_voice_gate_state_projection",
                    "closed-first-failed-check-no-raw-v0",
                ),
            ),
            (
                "wrong-type-voice-gate-state-projection",
                lambda document: document["host_reduction"].__setitem__(
                    "nas_auto_register_voice_gate_state_projection", 0
                ),
            ),
            (
                "missing-failed-wait-tail-projection",
                lambda document: document["host_reduction"].pop(
                    "post_qmi_cellular_failed_wait_tail_projection"
                ),
            ),
            (
                "mutated-failed-wait-tail-projection",
                lambda document: document["host_reduction"].__setitem__(
                    "post_qmi_cellular_failed_wait_tail_projection",
                    "fixed-command-failed-marker-only-no-raw-v0",
                ),
            ),
            (
                "wrong-type-failed-wait-tail-projection",
                lambda document: document["host_reduction"].__setitem__(
                    "post_qmi_cellular_failed_wait_tail_projection", 0
                ),
            ),
            (
                "missing-rejection-class-host-projection",
                lambda document: document["host_reduction"].pop(
                    "ims_wds_second_start_rejection_class_projection"
                ),
            ),
            (
                "mutated-rejection-class-host-projection",
                lambda document: document["host_reduction"].__setitem__(
                    "ims_wds_second_start_rejection_class_projection",
                    "raw-result-error-v0",
                ),
            ),
            (
                "missing-rejection-class-safety-projection",
                lambda document: document["safety"].pop(
                    "ims_wds_second_start_rejection_class_projection"
                ),
            ),
            (
                "cross-role-rejection-class-projection-mismatch",
                lambda document: document["safety"].__setitem__(
                    "ims_wds_second_start_rejection_class_projection",
                    "raw-result-error-v0",
                ),
            ),
            (
                "mutated-rejection-class-field-position",
                lambda document: document["safety"].__setitem__(
                    "ims_wds_second_start_rejection_class_field_position",
                    "after-second-start-status-v0",
                ),
            ),
            (
                "mutated-rejection-class-raw-retention",
                lambda document: document["safety"].__setitem__(
                    "ims_wds_second_start_rejection_class_raw_retention",
                    "retained",
                ),
            ),
            (
                "missing-public-lines",
                lambda document: document["safety"].pop(
                    "payload_done_public_physical_lines"
                ),
            ),
            (
                "mutated-private-lines",
                lambda document: document["safety"].__setitem__(
                    "payload_done_private_v18_physical_lines", 81
                ),
            ),
            (
                "mutated-normalization",
                lambda document: document["safety"].__setitem__(
                    "payload_done_normalization",
                    "public-v19-to-private-v18-v2",
                ),
            ),
        )
        marker_facts: dict[str, object] = {
            key: value
            for key, value in admission.COMMON_SAFETY.items()
            if key.startswith((
                "nas_action_terminal_failure_",
                "pre_window_entry_blocker_",
                "ims_link_liveness_",
            ))
        }
        mutations += tuple(
            (
                f"missing-{key}",
                lambda document, key=key: document["safety"].pop(key),
            )
            for key in marker_facts
        )
        mutations += tuple(
            (
                f"mutated-{key}",
                lambda document, key=key, value=value:
                    document["safety"].__setitem__(
                        key,
                        value + 1 if type(value) is int else value + "-changed",
                    ),
            )
            for key, value in marker_facts.items()
        )
        capture_facts = {
            key: value
            for key, value in admission.HOST_REDUCTION.items()
            if key.startswith("acm_capture_completion_")
        }
        mutations += tuple(
            (
                f"missing-{key}",
                lambda document, key=key:
                    document["host_reduction"].pop(key),
            )
            for key in capture_facts
        )
        mutations += tuple(
            (
                f"mutated-{key}",
                lambda document, key=key, value=value:
                    document["host_reduction"].__setitem__(
                        key,
                        value + 1 if type(value) is int else value + "-changed",
                    ),
            )
            for key, value in capture_facts.items()
        )
        mutations += tuple(
            (
                f"bool-{key}",
                lambda document, key=key, value=value:
                    document["host_reduction"].__setitem__(key, bool(value)),
            )
            for key, value in admission.HOST_REDUCTION.items()
            if type(value) is int
        )
        for label, mutate in mutations:
            with self.subTest(mutation=label):
                with tempfile.TemporaryDirectory() as temporary:
                    root = Path(temporary)
                    runner_path, _ = self.stage_artifacts(
                        root, SECOND_START_STRATEGIES[0]
                    )
                    admission_path = root / "diagnostic-admission.json"
                    document = json.loads(admission_path.read_bytes())
                    mutate(document)
                    admission_path.write_bytes(admission._canonical(document))
                    admission_sha = hashlib.sha256(
                        admission_path.read_bytes()
                    ).hexdigest()
                    environment = os.environ.copy()
                    environment.update(
                        {
                            "RUN_ROOT": str(root),
                            "EXPECTED_ADMISSION_SHA256": admission_sha,
                            "EXPECTED_EXPERIMENT": EXPERIMENT,
                            "EXPECTED_IMS_WDS_SECOND_START_STRATEGY":
                                SECOND_START_STRATEGIES[0],
                            "CAPTURE_SECONDS": "240",
                        }
                    )
                    completed = subprocess.run(
                        [
                            self.bash,
                            str(runner_path),
                            "--verify-artifacts-only",
                        ],
                        check=False,
                        text=True,
                        env=environment,
                        stdout=subprocess.PIPE,
                        stderr=subprocess.PIPE,
                    )
                    self.assertNotEqual(completed.returncode, 0)
                    self.assertIn(
                        "diagnostic artifact admission failed",
                        completed.stderr,
                    )

    def test_acm_capture_completion_uses_one_exact_post_acm_transport_set(self) -> None:
        def function(name: str) -> str:
            start = self.runner.index(name + "() {")
            end = self.runner.index("\n}\n", start) + len("\n}\n")
            return self.runner[start:end]

        shell = "\n".join(
            (
                "set -u",
                'PRODUCT="FroggerPro"',
                'MODEL="A069P"',
                'BUILD="2601281407"',
                'SLOT_SUFFIX="_a"',
                'FINGERPRINT="Nothing/FroggerPro/FroggerPro:16/test"',
                'EXPECTED_STOCK_KERNEL_SHA256="' + "a" * 64 + '"',
                "fastboot_usb_matches() { [ \"${MOCK_FASTBOOT:-0}\" = 1 ]; }",
                "adb_usb_matches() { [ \"${MOCK_ADB:-0}\" = 1 ]; }",
                """adb_value() {
    case "$*" in
        "getprop ro.product.device") printf '%s\\n' "${MOCK_PRODUCT:-$PRODUCT}" ;;
        "getprop ro.product.model") printf '%s\\n' "${MOCK_MODEL:-$MODEL}" ;;
        "getprop ro.build.version.incremental") printf '%s\\n' "${MOCK_BUILD:-$BUILD}" ;;
        "getprop ro.boot.slot_suffix") printf '%s\\n' "${MOCK_SLOT:-$SLOT_SUFFIX}" ;;
        "getprop ro.build.fingerprint") printf '%s\\n' "${MOCK_FINGERPRINT:-$FINGERPRINT}" ;;
        "getprop sys.boot_completed") printf '%s\\n' "${MOCK_BOOT_COMPLETED:-1}" ;;
        *) return 1 ;;
    esac
}""",
                """adb_kernel_sha256() {
    printf '%s\\n' "${MOCK_KERNEL:-$EXPECTED_STOCK_KERNEL_SHA256}"
}""",
                function("stock_identity_matches"),
                function("returned_transport_matches"),
                function("acm_capture_completion_matches"),
                function("positive_remaining_seconds"),
                function("capture_reader_action"),
                """case "$1" in
    completion) acm_capture_completion_matches "$2" ;;
    reader) capture_reader_action "$2" ;;
    remaining) positive_remaining_seconds "$2" "$3" ;;
    *) exit 99 ;;
esac""",
            )
        )

        def run(
            *arguments: str, **overrides: str
        ) -> subprocess.CompletedProcess[str]:
            environment = {"PATH": os.environ.get("PATH", "/usr/bin:/bin")}
            environment.update(overrides)
            return subprocess.run(
                [self.bash, "-c", shell, "capture-contract", *arguments],
                check=False,
                text=True,
                env=environment,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )

        with self.subTest(transport="pinned-fastboot-after-acm"):
            self.assertEqual(
                run("completion", "1", MOCK_FASTBOOT="1").returncode, 0
            )
        with self.subTest(transport="full-exact-stock-direct-return"):
            self.assertEqual(
                run("completion", "1", MOCK_ADB="1").returncode, 0
            )
        for field, override in (
            ("adb", {"MOCK_ADB": "0"}),
            ("product", {"MOCK_ADB": "1", "MOCK_PRODUCT": "wrong"}),
            ("model", {"MOCK_ADB": "1", "MOCK_MODEL": "wrong"}),
            ("build", {"MOCK_ADB": "1", "MOCK_BUILD": "wrong"}),
            ("slot", {"MOCK_ADB": "1", "MOCK_SLOT": "_b"}),
            (
                "fingerprint",
                {"MOCK_ADB": "1", "MOCK_FINGERPRINT": "wrong"},
            ),
            (
                "boot-completed",
                {"MOCK_ADB": "1", "MOCK_BOOT_COMPLETED": "0"},
            ),
            ("kernel", {"MOCK_ADB": "1", "MOCK_KERNEL": "wrong"}),
        ):
            with self.subTest(wrong_stock_field=field):
                self.assertNotEqual(
                    run("completion", "1", **override).returncode, 0
                )
        for transport in (
            {"MOCK_FASTBOOT": "1"},
            {"MOCK_ADB": "1"},
        ):
            with self.subTest(before_acm=transport):
                self.assertNotEqual(
                    run("completion", "0", **transport).returncode, 0
                )

        for reader_status in ("0", "1"):
            with self.subTest(reader_status=reader_status):
                completed = run("reader", reader_status)
                self.assertEqual(completed.returncode, 0, completed.stderr)
                self.assertEqual(completed.stdout, "retry\n")
        timed_out = run("reader", "124")
        self.assertEqual(timed_out.returncode, 0, timed_out.stderr)
        self.assertEqual(timed_out.stdout, "done\n")
        self.assertNotEqual(run("reader", "2").returncode, 0)
        remaining = run("remaining", "11", "10")
        self.assertEqual(remaining.returncode, 0, remaining.stderr)
        self.assertEqual(remaining.stdout, "1\n")
        self.assertNotEqual(run("remaining", "10", "10").returncode, 0)
        self.assertNotEqual(run("remaining", "9", "10").returncode, 0)

        capture_start = self.runner.index("capture_acm() {")
        capture_end = self.runner.index("\n}\n", capture_start) + 3
        capture = self.runner[capture_start:capture_end]
        self.assertIn('acm_capture_completion_matches "$saw_acm"', capture)
        self.assertEqual(capture.count("acm_capture_completion_matches"), 1)
        self.assertIn('for device in /dev/ttyACM*; do', capture)
        self.assertIn('[ -c "$device" ] || continue', capture)
        self.assertIn('[ "${#matches[@]}" -le 1 ] || return 1', capture)
        self.assertEqual(capture.count("stage0_usb_matches"), 2)
        self.assertIn('deadline=$((SECONDS + CAPTURE_SECONDS))', capture)
        self.assertIn('while [ "$SECONDS" -lt "$deadline" ]; do', capture)
        self.assertIn(
            'remaining="$(positive_remaining_seconds "$deadline" "$SECONDS")"',
            capture,
        )
        self.assertEqual(self.runner.count("returned_transport_matches"), 3)
        returned = function("returned_transport_matches")
        self.assertEqual(
            returned,
            "returned_transport_matches() {\n"
            "    fastboot_usb_matches || stock_identity_matches\n"
            "}\n",
        )
        completion = function("acm_capture_completion_matches")
        self.assertEqual(
            completion,
            "acm_capture_completion_matches() {\n"
            '    [ "$1" = 1 ] && returned_transport_matches\n'
            "}\n",
        )
        self.assertNotIn("adb_usb_matches", returned)
        self.assertNotIn("usb_sysfs_matches", returned)
        fastboot = function("fastboot_usb_matches")
        self.assertIn("fastboot_host devices -l", fastboot)
        self.assertIn("fastboot_listing_matches && usb_sysfs_matches", fastboot)
        fastboot_listing = function("fastboot_listing_matches")
        self.assertIn('$1 == serial', fastboot_listing)
        self.assertIn('usb="usb:$USB_PORT"', fastboot_listing)
        self.assertIn(
            "target_rows == 1 && matches == 1 && !bad", fastboot_listing
        )
        descriptor = function("stage0_usb_descriptor_matches")
        for attribute, expected in (
            ("idVendor", "STAGE0_USB_VENDOR"),
            ("idProduct", "STAGE0_USB_PRODUCT_ID"),
            ("bcdDevice", "STAGE0_USB_BCD_DEVICE"),
            ("manufacturer", "STAGE0_USB_MANUFACTURER"),
            ("product", "STAGE0_USB_PRODUCT"),
            ("serial", "STAGE0_USB_SERIAL"),
        ):
            self.assertIn(
                f'usb_attribute_matches "$root/{attribute}" "${expected}"',
                descriptor,
            )
        self.assertEqual(descriptor.count("usb_attribute_matches"), 6)
        self.assertIn(
            'stage0_usb_descriptor_matches "/sys/bus/usb/devices/$USB_PORT"',
            function("stage0_usb_matches"),
        )
        self.assertIn(
            '*"/$USB_PORT/"*|*"/$USB_PORT:"*) matches+=("$device")',
            capture,
        )
        self.assertIn(
            '[[ "$CAPTURE_SECONDS" =~ ^[0-9]+$ ]] &&\n'
            '    [ "$CAPTURE_SECONDS" -ge 240 ] && '
            '[ "$CAPTURE_SECONDS" -le 600 ]',
            self.runner,
        )
        self.assertIn(
            'while [ "$SECONDS" -lt "$transport_deadline" ]; do\n'
            '    if returned_transport_matches; then',
            self.runner,
        )

    def test_host_never_persists_raw_acm_stream(self) -> None:
        self.assertIn('mkfifo -m 0600 "$FIFO_PATH"', self.runner)
        self.assertIn('<"$FIFO_PATH" >"$EVIDENCE_ROOT/ims-summary.txt"', self.runner)
        self.assertIn('capture_acm >"$FIFO_PATH" &', self.runner)
        self.assertNotIn("tee ", self.runner)
        self.assertNotRegex(
            self.runner,
            re.compile(r"(?:acm|raw)[-_](?:capture|output|stream)\\.(?:txt|bin|log)"),
        )
        self.assertEqual(admission.HOST_REDUCTION["raw_retention"], "forbidden")


if __name__ == "__main__":
    unittest.main()
