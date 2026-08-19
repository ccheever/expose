#!/usr/bin/env python3

from __future__ import annotations

from io import BytesIO
from pathlib import Path
import subprocess
import sys
import unittest

from tools.rung17b.reduce_nclear_native_ims import ContinuityError
from tools.rung17b.reduce_nclear_native_ims import ErrorCode, MAX_INPUT_BYTES
from tools.rung17b.reduce_nclear_native_ims import FINAL_OBSERVATION_FAILED_CHECKS
from tools.rung17b.reduce_nclear_native_ims import FinalObservationError
from tools.rung17b.reduce_nclear_native_ims import HOST_REDUCTION_CONTRACT
from tools.rung17b.reduce_nclear_native_ims import PassiveConnectError
from tools.rung17b.reduce_nclear_native_ims import ReduceError
from tools.rung17b.reduce_nclear_native_ims import _nas_qmi_error_class
from tools.rung17b.reduce_nclear_native_ims import _nas_qmi_error_detail
from tools.rung17b.reduce_nclear_native_ims import reduce_stream


REDUCER = Path(__file__).with_name("reduce_nclear_native_ims.py")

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


class NativeImsReducerTest(unittest.TestCase):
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

    def test_v9_fixed_window_projects_both_exact_strategies(self) -> None:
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

    def test_v16_legacy_nas_terminal_matrix_is_exhaustive(self) -> None:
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

    def test_v16_legacy_nas_terminal_once_position_and_health_join(self) -> None:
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

    def test_v16_legacy_nas_terminal_joins_reachable_partial_prefixes(self) -> None:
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

    def test_v16_legacy_nas_cardinality_is_partitioned_at_data_dms(self) -> None:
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

    def test_v16_absent_legacy_nas_is_rejected_at_every_final_boundary(self) -> None:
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

    def test_v16_post_nas_failure_suffix_is_exact_and_not_borrowed(self) -> None:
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

    def test_v9_strategy_entry_slot_and_terminal_contracts_fail_closed(self) -> None:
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

    def test_v9_accepts_only_producer_reachable_infrastructure_failures(self) -> None:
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

    def test_v9_prerequisite_failed_check_set_and_prefix_matrix(self) -> None:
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

    def test_v9_prerequisite_failed_check_spoofing_fails_closed(self) -> None:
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

    def test_v9_continuity_requires_immediate_matching_invalid_receipt(self) -> None:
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

    def test_v9_continuity_requires_semantic_failure_without_drain(self) -> None:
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

    def test_v14_nas_primary_required_failure_projection_matrix(self) -> None:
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

    def test_v14_nas_qmi_error_projection_is_exhaustive_over_nonzero_u16(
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

    def test_v14_nas_qmi_error_projection_reaches_both_strategies(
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

    def test_v14_nas_qmi_error_class_detail_suffix_grammar_is_closed(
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

    def test_v14_nas_primary_first_required_failure_ignores_optionals(self) -> None:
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

    def test_v14_nas_primary_order_and_join_fail_closed(self) -> None:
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

    def test_v14_nas_primary_numeric_and_shape_inputs_fail_closed(self) -> None:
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

    def test_v14_host_contract_requires_nas_on_every_terminal_path(self) -> None:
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

    def test_v14_nas_projection_cli_is_closed_and_private(self) -> None:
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

    def test_cli_failure_code_is_closed_and_does_not_echo_input(self) -> None:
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

    def test_v14_cli_requires_experiment_strategy_and_host_contract(self) -> None:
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


if __name__ == "__main__":
    unittest.main()
