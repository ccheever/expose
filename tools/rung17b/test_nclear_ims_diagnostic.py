#!/usr/bin/env python3

from __future__ import annotations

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
from tools.rung17b import reduce_nclear_native_ims as reducer
from tools.rung17b import test_nclear_ims_admission as admission_tests
from tools.rung17b.test_reduce_nclear_native_ims import (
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
)


ROOT = Path(__file__).resolve().parents[2]
BUILDER = ROOT / "scripts/build-nothing-phone-nclear-rung17-cellular-probe-from-acm163.sh"
RUNNER = ROOT / "scripts/run-n-clear-rung17b-ims-diagnostic.sh"
REDUCER = ROOT / "tools/rung17b/reduce_nclear_native_ims.py"
ADMISSION = ROOT / "tools/rung17b/nclear_ims_admission.py"
PRODUCER = ROOT / "src/phase0/nothing-builtin-init/payload/expose-qmi-cellular.c"
WIRE = ROOT / "src/phase0/nothing-builtin-init/payload/expose-qmi-wds-wire.h"
PAYLOAD = (
    ROOT
    / "src/phase0/nothing-builtin-init/payload"
    / "expose-rung17b-n-clear-ims-diagnostic-target.rc"
)
EXPERIMENT = (
    "ims-owner-quiet-pre-nas-reserve-tail-late-ims-rs-110s-quiet-final-read-only"
)
NAS_STRATEGY = "reserve-nas-tail-24"
HOST_CONTRACT = "first-required-substep-qmi-error-class-detail-closed-v8"
CELLULAR_DONE_INVALID_PROJECTION = (
    "producer-marker-joined-closed-first-gate-pre-entry-blocker-"
    "ims-link-liveness-no-raw-v3"
)
IMS_LINK_LIVENESS_PROJECTION = (
    "producer-c0-plus110-slot4-single-rs-no-raw-closed-v1"
)
# Historical names are retained as two stable loop labels in this test module;
# v26 maps them onto its actual liveness arms while fixing NAS to reserve.
STRATEGIES = (
    "poll-nas-tail-24",
    "reserve-nas-tail-24",
)
IMS_LINK_LIVENESS_STRATEGIES = (
    "reserve-late-ims-rs-once",
    "send-late-ims-rs-once",
)
LIVENESS_BY_LEGACY_LABEL = dict(zip(STRATEGIES, IMS_LINK_LIVENESS_STRATEGIES))


def liveness_strategy(value: str) -> str:
    return LIVENESS_BY_LEGACY_LABEL.get(value, value)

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
        "ims_wds_next_transaction": 8,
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
    selected_liveness = liveness_strategy(strategy)
    source = v19_stream(NAS_STRATEGY, **kwargs)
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
        v26_ims_link_liveness_terminal(selected_liveness)
        + b"\n"
        + slot4
        + b"\n",
        1,
    ).replace(
        b"nas_action_status=0 nas_continuity_status=",
        b"nas_action_status=0 ims_link_liveness_status=0 "
        b"nas_continuity_status=",
        1,
    )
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
    ).encode("ascii")
    source = source.replace(
        f"nas_action_status={liveness_status} ".encode("ascii"),
        insertion,
        2,
    )
    return source


def reduced(strategy: str, **kwargs: object) -> bytes:
    selected_liveness = liveness_strategy(strategy)
    return reducer.reduce_stream(
        BytesIO(v26_source(strategy, **kwargs)),
        EXPERIMENT,
        NAS_STRATEGY,
        selected_liveness,
        HOST_CONTRACT,
        CELLULAR_DONE_INVALID_PROJECTION,
        IMS_LINK_LIVENESS_PROJECTION,
    )


class NclearImsDiagnosticV26Test(unittest.TestCase):
    maxDiff = None

    @classmethod
    def setUpClass(cls) -> None:
        cls.builder = BUILDER.read_text(encoding="utf-8")
        cls.runner = RUNNER.read_text(encoding="utf-8")
        cls.producer = PRODUCER.read_text(encoding="utf-8")
        cls.wire = WIRE.read_text(encoding="utf-8")
        cls.payload = PAYLOAD.read_text(encoding="utf-8")
        cls.payload_bytes = PAYLOAD.read_bytes()
        cls.bash = shutil.which("bash")
        if cls.bash is None:
            raise unittest.SkipTest("bash is unavailable")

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
                'EXPECTED_IMS_LINK_LIVENESS_STRATEGY="$2"',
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
                    liveness_strategy(strategy),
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
    ) -> str:
        if selected_strategy is None:
            match = re.search(rb"(?:^| )strategy=([^ \n]+)", status)
            selected_strategy = (
                match.group(1).decode("ascii")
                if match is not None
                and match.group(1).decode("ascii")
                    in IMS_LINK_LIVENESS_STRATEGIES
                else IMS_LINK_LIVENESS_STRATEGIES[0]
            )
        selected_strategy = liveness_strategy(selected_strategy)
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
                    selected_strategy,
                ],
                check=False,
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )
            self.assertEqual(completed.returncode, 0, completed.stderr)
            return completed.stdout.strip()

    def reducer_failure(self, source: bytes, strategy: str) -> bytes:
        completed = subprocess.run(
            [
                sys.executable,
                "-I",
                "-S",
                str(REDUCER),
                EXPERIMENT,
                NAS_STRATEGY,
                liveness_strategy(strategy),
                HOST_CONTRACT,
                CELLULAR_DONE_INVALID_PROJECTION,
                IMS_LINK_LIVENESS_PROJECTION,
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
        self, status: bytes, selected_strategy: str | None = None
    ) -> bool:
        if selected_strategy is None:
            match = re.search(rb"(?:^| )strategy=([^ \n]+)", status)
            selected_strategy = (
                match.group(1).decode("ascii")
                if match is not None
                and match.group(1).decode("ascii")
                    in IMS_LINK_LIVENESS_STRATEGIES
                else IMS_LINK_LIVENESS_STRATEGIES[0]
            )
        selected_strategy = liveness_strategy(selected_strategy)
        body = embedded_python(self.runner, "persist_failure_receipt")
        declarations = body[:body.index("\ndef fail():")]
        namespace: dict[str, object] = {}
        exec(declarations, namespace)
        return bool(
            namespace["closed_reducer_status"](
                status, NAS_STRATEGY, selected_strategy
            )
        )

    def test_shell_syntax_and_v26_host_contracts(self) -> None:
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
        self.assertEqual(
            hashlib.sha256(BUILDER.read_bytes()).hexdigest(),
            "6371a1fe184465a3140dbc40288775aeb96d2a406f84f49b0501c0f15c2d7fc2",
        )
        for token in (
            "nclear-rung17b-ims-diagnostic-admission-v26",
            EXPERIMENT,
            HOST_CONTRACT,
            "EXPECTED_IMS_LINK_LIVENESS_STRATEGY",
            "nclear-rung17b-ims-diagnostic-launch-v8",
            "nclear-rung17b-ims-diagnostic-failure-v8",
            "nclear-rung17b-ims-diagnostic-result-v11",
        ):
            self.assertIn(token, self.runner + ADMISSION.read_text())
        self.assertNotIn("EXPECTED_PRE_STRATEGY", self.runner)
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
        self.assertNotIn("cellular_done_invalid_projection", admission.COMMON_SAFETY)
        self.assertNotIn("cellular_done_invalid_projection", self.builder)
        self.assertIn(
            '"cellular_done_invalid_projection":\n'
            '                "producer-marker-joined-closed-first-gate-pre-entry-blocker-ims-link-liveness-no-raw-v3"',
            self.runner,
        )
        marker_facts = {
            "nas_action_terminal_failure_projection":
                "closed-first-gate-pre-entry-blocker-ims-link-liveness-no-raw-v3",
            "nas_action_terminal_failure_causal_behavior_delta": 0,
            "nas_action_terminal_failure_report_line_delta": 1,
            "nas_action_terminal_failure_success_report_line_delta": 0,
            "nas_action_terminal_failure_qmi_wire_delta": 0,
            "nas_action_terminal_failure_marker_family":
                "nas-auto-register-cellular-done-invalid-v1",
            "nas_action_terminal_failure_field_order":
                "cellular-done-invalid-19-field-order-v3",
            "nas_action_terminal_failure_field_count": 19,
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
            reducer.V26_CELLULAR_DONE_INVALID_MARKER_PREFIX,
            b"nas_auto_register_cellular_done phase=invalid ",
        )
        self.assertEqual(
            reducer.V26_CELLULAR_DONE_INVALID_MARKER_FAMILY,
            marker_facts["nas_action_terminal_failure_marker_family"],
        )
        self.assertEqual(
            reducer.V26_CELLULAR_DONE_INVALID_FIELD_ORDER,
            marker_facts["nas_action_terminal_failure_field_order"],
        )
        self.assertEqual(
            reducer.V26_CELLULAR_DONE_INVALID_FIELD_COUNT,
            marker_facts["nas_action_terminal_failure_field_count"],
        )
        self.assertEqual(
            reducer.V26_CELLULAR_DONE_INVALID_FIELD_COUNT,
            len(reducer.V26_CELLULAR_DONE_INVALID_FIELD_NAMES),
        )
        self.assertEqual(
            reducer.V26_CELLULAR_DONE_INVALID_CARDINALITY,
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

    def test_builder_selector_is_exactly_once_and_cli_only_for_v26(self) -> None:
        for token in (
            "--ims-link-liveness-strategy",
            "diagnostic_ims_link_liveness_strategy_argument_count",
            "EXPOSE_RUNG17B_DIAGNOSTIC_NAS_AUTO_REGISTER_PACKAGE=1",
            "EXPOSE_RUNG17B_DIAGNOSTIC_NAS_TAIL_RESERVE24=1",
            "EXPOSE_RUNG17B_DIAGNOSTIC_IMSA_PRE_WINDOW_QUIET=1",
            "EXPOSE_RUNG17B_DIAGNOSTIC_IMS_LINK_LIVENESS_PACKAGE=1",
            "EXPOSE_RUNG17B_DIAGNOSTIC_IMS_LINK_LIVENESS_RESERVE_LATE_RS_ONCE=1",
            "EXPOSE_RUNG17B_DIAGNOSTIC_IMS_LINK_LIVENESS_SEND_LATE_RS_ONCE=1",
        ):
            self.assertIn(token, self.builder)
        cases = (
            (
                {"RUNG17B_IMS_DIAGNOSTIC": "1"}, (),
                "requires --ims-link-liveness-strategy",
            ),
            (
                {"RUNG17B_IMS_DIAGNOSTIC": "1"},
                ("--ims-link-liveness-strategy", "bad"),
                "--ims-link-liveness-strategy is invalid",
            ),
            (
                {"RUNG17B_IMS_DIAGNOSTIC": "1"},
                (
                    "--ims-link-liveness-strategy",
                    IMS_LINK_LIVENESS_STRATEGIES[0],
                    "--ims-link-liveness-strategy",
                    IMS_LINK_LIVENESS_STRATEGIES[0],
                ),
                "exactly once",
            ),
            (
                {
                    "RUNG17B_IMS_DIAGNOSTIC": "1",
                    "RUNG17B_DIAGNOSTIC_IMS_LINK_LIVENESS_STRATEGY":
                        IMS_LINK_LIVENESS_STRATEGIES[1],
                },
                (
                    "--ims-link-liveness-strategy",
                    IMS_LINK_LIVENESS_STRATEGIES[0],
                ),
                "conflicts with the inherited selector",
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

    def test_builder_identity_and_noncredit_share_admission_contract(self) -> None:
        start = self.builder.index("emit_v26_diagnostic_contract() {")
        end = self.builder.index("\n}", start)
        block = self.builder[start:end]
        emitted: dict[str, str] = {}
        for line in block.splitlines():
            stripped = line.strip()
            if not stripped.startswith('echo "') or not stripped.endswith('"'):
                continue
            key, value = stripped[6:-1].split("=", 1)
            self.assertNotIn(key, emitted)
            emitted[key] = value
        for key, value in admission.COMMON_SAFETY.items():
            with self.subTest(key=key):
                self.assertEqual(emitted[key], str(value))
        self.assertEqual(self.builder.count("emit_v26_diagnostic_contract"), 3)
        self.assertIn("jq -Rn 'reduce inputs as $line", self.builder)
        self.assertNotIn("qmi_tx_wire_delta_from_v18", self.builder)

    def test_builder_proves_production_tu_liveness_branch_before_link(self) -> None:
        for literal in (
            'AARCH64_NM="${AARCH64_NM:-aarch64-linux-gnu-nm}"',
            '"$AARCH64_CC" -E -P -Os -Wall -Wextra -Werror',
            'source.count(b"send_ims_link_liveness_router_solicitation")',
            'source.count(b"expose_qmi_ims_link_liveness_send_exact_packet_once")',
            'source.count(b"return (int)sendmsg(")',
            'source_input.count(b"return (int)sendmsg(") != 1',
            '"reserve-late-ims-rs-once": (0, 0, 0)',
            '"send-late-ims-rs-once": (2, 2, 1)',
            '"$AARCH64_NM" -u "$qmi_cellular_object"',
            'reserve-late-ims-rs-once:0|send-late-ims-rs-once:1',
            'production QMI liveness sendmsg object contract changed',
        ):
            with self.subTest(literal=literal):
                self.assertIn(literal, self.builder)
        preprocess = self.builder.index(
            'qmi_cellular_preprocessed="$tmp_lifecycle_dir/expose-qmi-cellular.i"'
        )
        object_gate = self.builder.index(
            '"$AARCH64_NM" -u "$qmi_cellular_object"', preprocess
        )
        final_link = self.builder.index(
            '"$AARCH64_CC" -static -Os -s -Wall -Wextra -Werror',
            object_gate,
        )
        self.assertLess(preprocess, object_gate)
        self.assertLess(object_gate, final_link)

    def test_producer_exact_wire_axis_schedule_and_markers(self) -> None:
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
            '"cellular-done-invalid-19-field-order-v3"',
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
            "nas_action_status=%d ims_link_liveness_status=%u nas_continuity_status=%d",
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
        self.assertRegex(
            self.producer,
            re.compile(
                r"if \(cellular_done_projection_present != 0u\)\s+"
                r"report_nas_auto_register_cellular_done_invalid\(\s*"
                r"&cellular_done_projection\);\s*"
                r"#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_IMS_LINK_LIVENESS_PACKAGE\s*"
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

    def test_v26_reducer_projection_arguments_are_separate_and_closed(self) -> None:
        invocation = (
            '"$EXPECTED_NAS_TAIL_STRATEGY" "$EXPECTED_IMS_LINK_LIVENESS_STRATEGY" \\\n'
            '    "$ADMITTED_HOST_REDUCTION_CONTRACT" \\\n'
            '    "$ADMITTED_CELLULAR_DONE_INVALID_PROJECTION" \\\n'
            '    "$ADMITTED_IMS_LINK_LIVENESS_PROJECTION" \\\n'
        )
        self.assertIn(invocation, self.runner)
        cases = (
            (
                (
                    EXPERIMENT, NAS_STRATEGY,
                    IMS_LINK_LIVENESS_STRATEGIES[0], HOST_CONTRACT,
                    CELLULAR_DONE_INVALID_PROJECTION,
                ),
                "experiment_contract",
            ),
            (
                (
                    EXPERIMENT, NAS_STRATEGY,
                    IMS_LINK_LIVENESS_STRATEGIES[0], HOST_CONTRACT,
                    "wrong-projection", IMS_LINK_LIVENESS_PROJECTION,
                ),
                "cellular_done_shape",
            ),
            (
                (
                    EXPERIMENT, NAS_STRATEGY,
                    IMS_LINK_LIVENESS_STRATEGIES[0], HOST_CONTRACT,
                    CELLULAR_DONE_INVALID_PROJECTION, "wrong-projection",
                ),
                "ims_link_liveness_shape",
            ),
        )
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

    def test_reducer_emits_exact_v26_order_for_each_arm_and_outcome(self) -> None:
        self.assertEqual(len(reducer.V26_OUTPUT_ORDER), 114)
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
        for strategy in STRATEGIES:
            for result, kwargs in outcomes:
                with self.subTest(strategy=strategy, result=result):
                    output = reduced(strategy, **kwargs)
                    rows = output.decode("ascii").splitlines()
                    keys = tuple(row.split("=", 1)[0] for row in rows)
                    self.assertEqual(keys, reducer.V26_OUTPUT_ORDER)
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

    def test_runner_accepts_all_reduced_outcomes_and_readiness_booleans(self) -> None:
        cases = []
        for strategy in STRATEGIES:
            for registration_ready in (0, 1):
                for voice_ready in (0, 1):
                    cases.append(
                        (
                            strategy,
                            reduced(
                                strategy,
                                registration_ready=registration_ready,
                                voice_ready=voice_ready,
                            ),
                            "continuity-survived",
                            bool(registration_ready),
                            bool(voice_ready),
                        )
                    )
            cases.extend(
                (
                    (
                        strategy,
                        reduced(
                            strategy,
                            result="target-disconnected",
                            boundary="slot-post-subslots",
                            slot=6,
                        ),
                        "primary-disconnect-observed",
                        False,
                        False,
                    ),
                    (
                        strategy,
                        reduced(
                            strategy,
                            result="non-target",
                            boundary="slot-start",
                            slot=4,
                        ),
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
        clean = reduced(STRATEGIES[0])
        reserve_clean = reduced(STRATEGIES[1])
        rows = clean.splitlines(keepends=True)
        reordered = b"".join((rows[1], rows[0], *rows[2:]))
        mutated = clean.replace(
            b"nas_auto_register_total_requests=5\n",
            b"nas_auto_register_total_requests=6\n",
            1,
        )
        reserve_latch = reserve_clean.replace(
            b"nas_legacy_registration_one=0\n",
            b"nas_legacy_registration_one=1\n",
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
            ("reordered", reordered, STRATEGIES[0]),
            ("mutated", mutated, STRATEGIES[0]),
            ("cross-arm", clean, STRATEGIES[1]),
            ("reserve-latch", reserve_latch, STRATEGIES[1]),
            ("leading-zero-unused", leading_zero_unused, STRATEGIES[0]),
            ("leading-zero-range", leading_zero_range, STRATEGIES[0]),
            ("leading-zero-exact", leading_zero_exact, STRATEGIES[0]),
            ("unicode-digit", unicode_digit, STRATEGIES[0]),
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
            for selected_strategy in STRATEGIES:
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
                for selected in STRATEGIES:
                    self.assertEqual(
                        self.classify_status(
                            record, selected_strategy=selected
                        ),
                        "closed",
                    )
                    self.assertTrue(
                        self.failure_receipt_classifies(record, selected)
                    )

        for index, strategy in enumerate(STRATEGIES):
            status = self.reducer_failure(
                v26_invalid_stream(
                    liveness_strategy(strategy),
                    "internal-contract",
                    boundary="prepare",
                ),
                strategy,
            )
            other = STRATEGIES[1 - index]
            with self.subTest(liveness_arm=strategy):
                self.assertEqual(
                    self.classify_status(status, selected_strategy=strategy),
                    "closed",
                )
                self.assertTrue(
                    self.failure_receipt_classifies(status, strategy)
                )
                self.assertEqual(
                    self.classify_status(status, selected_strategy=other),
                    "invalid",
                )
                self.assertFalse(
                    self.failure_receipt_classifies(status, other)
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
                source = v26_invalid_stream(
                    selected,
                    failed_check,
                    boundary=boundary,
                    stage=stage,
                )
                lines = source.splitlines()
                entry_index = next(
                    index for index, line in enumerate(lines)
                    if line.startswith(b"nas_auto_register phase=entry ")
                )
                invalid_index = next(
                    index for index, line in enumerate(lines)
                    if line.startswith(b"ims_link_liveness phase=invalid ")
                )
                voice_gate_index = lines.index(
                    reducer.V26_INVALID_VOICE_DIAL_GATE
                )
                marker_index = next(
                    index for index, line in enumerate(lines)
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
                            status, selected_strategy=strategy
                        ),
                        "closed",
                    )
                    self.assertTrue(
                        self.failure_receipt_classifies(status, strategy)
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
                b"code=nas_auto_register_order\n",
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
            readiness = v19_readiness_invalid_stream(
                NAS_STRATEGY,
                v19_readiness_invalid_marker(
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
                ),
                completed_slots=0,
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
                    v26_upgrade_source(
                        v19_continuity_invalid_stream(
                            NAS_STRATEGY, "final-entry", 0
                        ),
                        strategy,
                        liveness_status=0,
                        include_terminal=True,
                    ),
                ),
                (
                    "readiness",
                    v26_upgrade_source(
                        readiness,
                        strategy,
                        liveness_status=0,
                        include_terminal=True,
                    ),
                ),
                (
                    "cellular-dms",
                    v26_upgrade_source(
                        v19_no_action_stream(
                            NAS_STRATEGY, dms=1, pre_status=3, wds=1
                        ),
                        strategy,
                        liveness_status=3,
                        include_terminal=False,
                    ),
                ),
                (
                    "cellular-pre-window",
                    v26_upgrade_source(
                        v19_no_action_stream(
                            NAS_STRATEGY, dms=0, pre_status=3, wds=1
                        ),
                        strategy,
                        liveness_status=3,
                        include_terminal=False,
                    ),
                ),
                (
                    "cellular-post-general-wds",
                    v26_upgrade_source(
                        v19_no_action_stream(
                            NAS_STRATEGY, dms=0, pre_status=0, wds=1
                        ),
                        strategy,
                        liveness_status=3,
                        include_terminal=False,
                    ),
                ),
                (
                    "cellular-fixed",
                    v26_upgrade_source(
                        v22_terminal_cellular_fixed_stream(
                            NAS_STRATEGY,
                            result="survived",
                            boundary="final-cutoff",
                            slot=16,
                        ),
                        strategy,
                        liveness_status=0,
                        include_terminal=True,
                    ),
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
                    self.assertEqual(
                        self.classify_status(
                            status, selected_strategy=strategy
                        ),
                        "closed",
                    )
                    self.assertTrue(
                        self.failure_receipt_classifies(status, strategy)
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
            valid = v26_upgrade_source(
                v19_no_action_stream(
                    NAS_STRATEGY, dms=1, pre_status=3, wds=1
                ),
                strategy,
                liveness_status=3,
                include_terminal=False,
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
                self.assertEqual(self.classify_status(status), "closed")
                self.assertTrue(self.failure_receipt_classifies(status))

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
            )
            with self.subTest(strategy=strategy, case="saved-no-action-wins"):
                code, status = error_code(late_syshealth, strategy)
                self.assertEqual(code, "cellular_done_invalid")
                self.assertIn(b" failed_gate=dms ", status)
                self.assertIn(b" cellular_fixed_failure=none\n", status)
                self.assertEqual(self.classify_status(status), "closed")
                self.assertTrue(self.failure_receipt_classifies(status))

    def test_runner_code_only_allowlist_is_emitter_backed_and_structured_is_bare_rejected(self) -> None:
        body = embedded_python(self.runner, "classify_reducer_status")
        declarations = body[:body.index("\ndef closed_reducer_status")]
        namespace: dict[str, object] = {}
        exec(declarations, namespace)
        structured = {
            code.value for code in reducer.PUBLIC_V26_STRUCTURED_ERROR_CODES
        }
        code_only = {
            code.value for code in reducer.PUBLIC_V26_CODE_ONLY_ERROR_CODES
        }
        unreachable = {
            code.value for code in reducer.ErrorCode
        } - structured - code_only
        self.assertEqual(len(code_only), 19)
        self.assertEqual(len(structured), 6)
        self.assertEqual(namespace["CODE_ONLY_REDUCER_CODES"], code_only)
        self.assertEqual(namespace["STRUCTURED_REDUCER_CODES"], structured)
        self.assertEqual(namespace["REDUCER_CODES"], code_only | structured)
        self.assertEqual(
            namespace["V19_DETAIL_FIELDS"]["cellular_done_invalid"],
            reducer.V26_CELLULAR_DONE_INVALID_FIELD_NAMES,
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
            reducer.V26_CELLULAR_DONE_INVALID_FIELD_NAMES,
        )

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

    def test_cellular_done_invalid_is_exact_and_reachable_in_both_runner_classifiers(self) -> None:
        classify_body = embedded_python(self.runner, "classify_reducer_status")
        receipt_body = embedded_python(self.runner, "persist_failure_receipt")
        helper_start = "def v23_action_invalid_detail_reachable(values):"
        helper_end = "\ndef closed_reducer_status"
        self.assertEqual(
            classify_body[
                classify_body.index(helper_start):classify_body.index(helper_end)
            ],
            receipt_body[
                receipt_body.index(helper_start):receipt_body.index(helper_end)
            ],
        )
        self.assertEqual(
            CELLULAR_DONE_INVALID_FIELDS,
            reducer.V26_CELLULAR_DONE_INVALID_FIELD_NAMES,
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
                "action_state": "cutoff", "action_slots_completed": 7,
                "continuity_state": "terminal",
                "continuity_result": "survived",
                "readiness_slots_completed": 2,
                "dms_success": 1, "imsa_pre_window_status": 0,
                "post_general_wds_success": 1, "nas_action_status": 0,
                "ims_link_liveness_status": 0,
                "nas_continuity_status": 0, "nas_readiness_status": 0,
                "nas_serving_observation": 0,
                "cellular_fixed_failure": "syshealth",
            },
        }
        self.assertEqual(
            set(gate_cases),
            set(reducer.V26_CELLULAR_DONE_INVALID_FAILED_GATES)
            - {"ims-link-liveness"},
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
                        action_state="cutoff", action_slots_completed=7,
                        continuity_state="terminal", dms_success=1,
                        imsa_pre_window_status=0,
                        post_general_wds_success=1, nas_action_status=0,
                        ims_link_liveness_status=0,
                        nas_serving_observation=0,
                        cellular_fixed_failure="syshealth", **changes,
                    ),
                    True,
                )

        invalid_progress = (
            {"action_state": "cutoff", "action_slots_completed": 7,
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
            action_state="cutoff",
            action_slots_completed=7, continuity_state="terminal",
            continuity_result="survived", readiness_slots_completed=2,
            dms_success=1, imsa_pre_window_status=0,
            post_general_wds_success=1, nas_action_status=0,
            ims_link_liveness_status=0,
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
                        failed_gate="cellular-fixed", action_state="cutoff",
                        pre_window_entry_blocker="none",
                        action_slots_completed=7, continuity_state="terminal",
                        continuity_result="survived",
                        readiness_slots_completed=2, dms_success=1,
                        imsa_pre_window_status=0,
                        post_general_wds_success=1, nas_action_status=0,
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

    def test_failure_receipt_v8_is_private_restoration_proved_and_liveness_bound(self) -> None:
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
                values["schema"], "nclear-rung17b-ims-diagnostic-failure-v8"
            )
            self.assertEqual(values["nas_tail_strategy"], NAS_STRATEGY)
            self.assertEqual(
                values["ims_link_liveness_strategy"],
                IMS_LINK_LIVENESS_STRATEGIES[0],
            )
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
                        STRATEGIES[0],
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
            methodName="test_create_and_verify_each_strategy_binds_every_role"
        )
        fixture.setUp()
        try:
            arguments = fixture.fixture(
                root,
                ims_link_liveness_strategy=liveness_strategy(strategy),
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

    def test_verify_artifacts_only_accepts_each_v26_arm_and_rejects_old_selectors(self) -> None:
        for strategy in STRATEGIES:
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
                            "EXPECTED_IMS_LINK_LIVENESS_STRATEGY":
                                liveness_strategy(strategy),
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
                    runner_path, _ = self.stage_artifacts(root, STRATEGIES[0])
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
                            "EXPECTED_IMS_LINK_LIVENESS_STRATEGY":
                                IMS_LINK_LIVENESS_STRATEGIES[0],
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
                    runner_path, _ = self.stage_artifacts(root, STRATEGIES[0])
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
                            "EXPECTED_IMS_LINK_LIVENESS_STRATEGY":
                                IMS_LINK_LIVENESS_STRATEGIES[0],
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
