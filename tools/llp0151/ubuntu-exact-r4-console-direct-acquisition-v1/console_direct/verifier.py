"""Integrated console verifier/collector skeleton with no contact entry point."""

from __future__ import annotations

from dataclasses import dataclass
import enum
from typing import Any, Mapping, Protocol

from .common import (
    CLAIM_LIMIT,
    PROFILE,
    REMOTE_CONTACT,
    TRANSPORT_UNIT,
    CandidateError,
    canonical_bytes,
    require,
    require_execution_disabled,
    sha256_bytes,
)
from .schema import validate_run_config
from .snapshots import SnapshotCollector, require_three_snapshot_relation


class FaultHandler(Protocol):
    def disable(self) -> None:
        ...

    def is_enabled(self) -> bool:
        ...


class VerifierState(enum.Enum):
    NEW = "NEW"
    RUNTIME_ATTESTED = "RUNTIME_ATTESTED"
    PRESTATE_CAPTURED = "PRESTATE_CAPTURED"
    PRESTATE_ACKED = "PRESTATE_ACKED"
    OPERATOR_EVENT_CAPTURED = "OPERATOR_EVENT_CAPTURED"
    AUTHORITY_ACKED = "AUTHORITY_ACKED"
    SNAPSHOTS_STABLE = "SNAPSHOTS_STABLE"
    RESULT_BUILT = "RESULT_BUILT"


@dataclass(frozen=True)
class AuthorityJoins:
    started_identity: str
    source_latch_identity: str
    control_latch_identity: str
    result_latch_identity: str

    def validate(self) -> None:
        for field, value in self.__dict__.items():
            require(
                isinstance(value, str)
                and len(value) == 64
                and value != "0" * 64,
                f"{field} differs",
            )


def disable_fault_dumps(handler: FaultHandler) -> dict[str, Any]:
    """Disable ``-X dev`` faulthandler before any protected observation."""

    # @ref LLP 0152#hard-disable-and-activation-boundary — Dev mode remains
    # useful, but protected work must not gain a traceback/core dump channel.
    handler.disable()
    require(handler.is_enabled() is False, "faulthandler remained enabled")
    return {
        "faulthandler": "DISABLED_READBACK",
        "protected_fault_dump": "NONE",
    }


def synthetic_fault_no_dump(handler: FaultHandler) -> str:
    """Fixture hook: a synthetic protected failure yields only a fixed label."""

    disable_fault_dumps(handler)
    try:
        raise CandidateError("synthetic protected fault")
    except CandidateError:
        return "VERIFIER_FAIL:SYNTHETIC_PROTECTED_FAULT:NO_DUMP"


class IntegratedVerifierModel:
    """Pure causal model used by static fixtures and later reviewed source."""

    def __init__(
        self,
        *,
        config: Mapping[str, Any],
        collector: SnapshotCollector,
        run_label: str,
    ) -> None:
        validate_run_config(config, commissioned=False)
        require(
            isinstance(run_label, str)
            and run_label.startswith("UNCOMMISSIONED_REVIEW_REQUIRED_DO_NOT_EXECUTE_RUN_"),
            "run label differs",
        )
        self.config = config
        self.collector = collector
        self.run_label = run_label
        self.state = VerifierState.NEW
        self.prestate: Mapping[str, Any] | None = None
        self.operator_event: Mapping[str, Any] | None = None
        self.authority: Mapping[str, Any] | None = None
        self.relation: Mapping[str, Any] | None = None

    def attest_runtime(
        self,
        *,
        handler: FaultHandler,
        runtime_attestation: Mapping[str, Any],
    ) -> None:
        require(self.state is VerifierState.NEW, "runtime attestation order differs")
        dump_state = disable_fault_dumps(handler)
        require(
            runtime_attestation.get("late_import_gate") == "CLOSED"
            and runtime_attestation.get("one_task_only") is True
            and runtime_attestation.get("deleted_mapping_count") == 0
            and runtime_attestation.get("unexpected_fd_count") == 0,
            "runtime closure differs",
        )
        require(
            runtime_attestation.get("source_fd_sealed") is True
            and runtime_attestation.get("config_fd_sealed") is True
            and runtime_attestation.get("source_fd") != runtime_attestation.get("config_fd"),
            "sealed source/config fd relation differs",
        )
        self.runtime_attestation = {
            **dict(runtime_attestation),
            **dump_state,
        }
        self.state = VerifierState.RUNTIME_ATTESTED

    def capture_prestate(self) -> Mapping[str, Any]:
        require(
            self.state is VerifierState.RUNTIME_ATTESTED,
            "prestate capture order differs",
        )
        self.prestate = self.collector.capture("P")
        self.prestate_identity = sha256_bytes(canonical_bytes(self.prestate))
        self.state = VerifierState.PRESTATE_CAPTURED
        return self.prestate

    def accept_prestate_ack(
        self,
        *,
        prestate_identity: str,
        joins: AuthorityJoins,
    ) -> Mapping[str, Any]:
        require(
            self.state is VerifierState.PRESTATE_CAPTURED,
            "prestate acknowledgment order differs",
        )
        joins.validate()
        require(prestate_identity == self.prestate_identity, "prestate ack differs")
        self.joins = joins
        self.state = VerifierState.PRESTATE_ACKED
        return {
            "control_hello_accepted": {
                "control_latch_identity": joins.control_latch_identity,
                "result_latch_identity": joins.result_latch_identity,
                "source_latch_identity": joins.source_latch_identity,
                "started_identity": joins.started_identity,
            },
            "prestate_identity": prestate_identity,
        }

    def semantic_prompt(self) -> str:
        require(self.state is VerifierState.PRESTATE_ACKED, "prompt order differs")
        return (
            "EXPOSE LLP 0151 R4 CONSOLE-DIRECT READ-ONLY ACQUISITION\n"
            f"RUN: {self.run_label}\n"
            "HOST: expo-build-1000\n"
            f"PROFILE: {PROFILE}\n"
            "CONFIG + SOURCE SEALED AND VERIFIED\n"
            "PRESTATE ACCEPTED LOCALLY\n"
            "NO SSH / NO SYSTEMD MUTATION / NO PHONE ACTION\n"
            "TYPE PROCEED\n"
        )

    def observe_operator_input(self, raw: bytes) -> Mapping[str, Any]:
        require(
            self.state is VerifierState.PRESTATE_ACKED,
            "operator input order differs",
        )
        require(raw == b"PROCEED\n", "operator input differs")
        self.operator_event = {
            "boot_id": self.prestate["boot_id"],
            "control_latch_identity": self.joins.control_latch_identity,
            "prestate_identity": self.prestate_identity,
            "profile": PROFILE,
            "run_label": self.run_label,
            "schema": "llp0152-operator-event-v1",
            "semantic_word": "PROCEED",
        }
        self.operator_event_identity = sha256_bytes(canonical_bytes(self.operator_event))
        self.state = VerifierState.OPERATOR_EVENT_CAPTURED
        return self.operator_event

    def accept_observation_authority_ack(
        self,
        *,
        operator_event_identity: str,
        observation_authority_identity: str,
    ) -> None:
        require(
            self.state is VerifierState.OPERATOR_EVENT_CAPTURED,
            "authority acknowledgment order differs",
        )
        require(
            operator_event_identity == self.operator_event_identity,
            "operator-event ack differs",
        )
        require(
            isinstance(observation_authority_identity, str)
            and len(observation_authority_identity) == 64
            and observation_authority_identity != "0" * 64,
            "observation-authority identity differs",
        )
        self.authority = {
            "identity": observation_authority_identity,
            "operator_event_identity": operator_event_identity,
        }
        self.state = VerifierState.AUTHORITY_ACKED

    def collect(self) -> Mapping[str, Any]:
        require(
            self.state is VerifierState.AUTHORITY_ACKED,
            "collection began before authority acknowledgment",
        )
        first = self.collector.capture("S1")
        second = self.collector.capture("S2")
        self.relation = require_three_snapshot_relation(
            self.prestate,
            first,
            second,
        )
        self.snapshots = {"P": self.prestate, "S1": first, "S2": second}
        self.state = VerifierState.SNAPSHOTS_STABLE
        return self.relation

    def build_result(self) -> Mapping[str, Any]:
        require(
            self.state is VerifierState.SNAPSHOTS_STABLE,
            "result built before stable snapshots",
        )
        self.result = {
            "claim_limit": CLAIM_LIMIT,
            "credit": "NONE_PENDING_LOCAL_TERMINAL_AND_INDEPENDENT_REVIEW",
            "operator_event_identity": self.operator_event_identity,
            "prestate_identity": self.prestate_identity,
            "profile": PROFILE,
            "remote_contact": REMOTE_CONTACT,
            "remote_project_package_transaction_service_runtime_mutation": "NONE",
            "run_label": self.run_label,
            "schema": "llp0152-console-result-v1",
            "snapshot_relation": self.relation,
            "transport_unit": TRANSPORT_UNIT,
        }
        self.state = VerifierState.RESULT_BUILT
        return self.result


def execute_console_direct_transaction(*_: Any, **__: Any) -> None:
    """Only eventual execution entry point; hard stop is the first operation."""

    require_execution_disabled()
    raise ExecutionDisabled("unreachable")  # type: ignore[name-defined]
