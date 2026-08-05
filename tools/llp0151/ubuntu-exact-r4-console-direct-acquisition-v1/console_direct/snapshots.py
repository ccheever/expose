"""P/S1/S2 capture model and exact stable/dynamic relation."""

from __future__ import annotations

from dataclasses import dataclass
import time
from typing import Any, Callable, Mapping, Protocol

from .common import (
    PROFILE,
    CandidateError,
    canonical_bytes,
    require,
    require_exact_keys,
    sha256_bytes,
)
from .dbus_getunit import GET_UNIT_MEMBER, NO_SUCH_UNIT_ERROR, UnitAbsenceQuery


PSEUDO_FILE_CAPS = {
    "/proc/1/stat": 65_536,
    "/proc/1/status": 1_048_576,
    "/proc/loadavg": 4_096,
    "/proc/meminfo": 1_048_576,
    "/proc/self/cgroup": 1_048_576,
    "/proc/self/mountinfo": 8_388_608,
    "/proc/self/stat": 65_536,
    "/proc/self/status": 1_048_576,
    "/proc/sys/kernel/random/boot_id": 256,
    "/proc/sys/kernel/tainted": 256,
    "/proc/uptime": 4_096,
}

SNAPSHOT_KEYS = frozenset(
    {
        "schema",
        "profile",
        "phase",
        "boot_id",
        "stable",
        "dynamic",
        "codec_identity",
        "operator_event",
    }
)


class TreeObservation(Protocol):
    def __call__(self, root: str) -> dict[str, Any]:
        ...


class PseudoObservation(Protocol):
    def __call__(self, path: str, maximum: int) -> bytes:
        ...


class ReadinessObservation(Protocol):
    def __call__(self) -> dict[str, Any]:
        ...


@dataclass(frozen=True)
class CollectorScope:
    boot_id: str
    roots: tuple[str, ...]
    unit_names: tuple[str, ...]
    codec_identity: str

    def validate(self) -> None:
        require(
            isinstance(self.boot_id, str) and len(self.boot_id) == 36,
            "boot ID differs",
        )
        require(
            self.roots and list(self.roots) == sorted(set(self.roots)),
            "collector roots differ",
        )
        require(
            self.unit_names and list(self.unit_names) == sorted(set(self.unit_names)),
            "collector units differ",
        )
        require(
            isinstance(self.codec_identity, str) and len(self.codec_identity) == 64,
            "codec identity differs",
        )


class SnapshotCollector:
    """Integrated observation surface shared by P, S1, and S2."""

    def __init__(
        self,
        *,
        scope: CollectorScope,
        tree_observation: TreeObservation,
        pseudo_observation: PseudoObservation,
        readiness_observation: ReadinessObservation,
        unit_query: UnitAbsenceQuery,
        monotonic_ns: Callable[[], int] = time.monotonic_ns,
    ) -> None:
        scope.validate()
        self.scope = scope
        self.tree_observation = tree_observation
        self.pseudo_observation = pseudo_observation
        self.readiness_observation = readiness_observation
        self.unit_query = unit_query
        self.monotonic_ns = monotonic_ns

    def capture(self, phase: str) -> dict[str, Any]:
        # @ref LLP 0152#three-snapshot-credit — P, S1, and S2 use this exact
        # collector, including the same direct GetUnit codec and role caps.
        require(phase in {"P", "S1", "S2"}, "snapshot phase differs")
        started = self.monotonic_ns()
        trees = {
            root: self.tree_observation(root)
            for root in self.scope.roots
        }
        pseudo = {}
        for path, maximum in sorted(PSEUDO_FILE_CAPS.items()):
            raw = self.pseudo_observation(path, maximum)
            require(
                isinstance(raw, bytes) and len(raw) <= maximum,
                f"pseudo-file role exceeds cap: {path}",
            )
            pseudo[path] = {
                "sha256": sha256_bytes(raw),
                "size": len(raw),
            }
        unit_proofs: dict[str, Any] = {}
        unit_dynamic: dict[str, Any] = {}
        for unit in self.scope.unit_names:
            result = self.unit_query.query_absent(unit)
            require(
                result.get("method") == GET_UNIT_MEMBER
                and result.get("error_name") == NO_SUCH_UNIT_ERROR
                and result.get("unit") == unit
                and result.get("manager_mutation") == "NONE",
                "unit-absence query result differs",
            )
            unit_proofs[unit] = {
                "error_name": result["error_name"],
                "error_text": result["error_text"],
                "manager_mutation": result["manager_mutation"],
                "method": result["method"],
                "request_sha256": result["request_sha256"],
                "sender_policy": result["sender_policy"],
                "unit": result["unit"],
            }
            unit_dynamic[unit] = {
                "response_serial": result["response_serial"],
            }
        readiness = self.readiness_observation()
        ended = self.monotonic_ns()
        require(type(started) is int and type(ended) is int and ended >= started, "clock")
        snapshot = {
            "boot_id": self.scope.boot_id,
            "codec_identity": self.scope.codec_identity,
            "dynamic": {
                "ended_monotonic_ns": ended,
                "readiness": readiness,
                "started_monotonic_ns": started,
                "unit_queries": unit_dynamic,
            },
            "operator_event": None,
            "phase": phase,
            "profile": PROFILE,
            "schema": "llp0152-snapshot-v1",
            "stable": {
                "pseudo_files": pseudo,
                "trees": trees,
                "unit_absence": unit_proofs,
            },
        }
        validate_snapshot(snapshot, phase=phase)
        return snapshot


def _contains_future_operator_value(value: Any) -> bool:
    forbidden = {
        "operator_event_identity",
        "observation_authority",
        "semantic_word",
    }
    if isinstance(value, Mapping):
        return any(
            key in forbidden or _contains_future_operator_value(item)
            for key, item in value.items()
        )
    if isinstance(value, list):
        return any(_contains_future_operator_value(item) for item in value)
    return False


def validate_snapshot(value: Any, *, phase: str) -> Mapping[str, Any]:
    require_exact_keys(value, SNAPSHOT_KEYS, "snapshot")
    require(value["schema"] == "llp0152-snapshot-v1", "snapshot schema differs")
    require(value["profile"] == PROFILE, "snapshot profile differs")
    require(value["phase"] == phase and phase in {"P", "S1", "S2"}, "phase differs")
    require(value["operator_event"] is None, "snapshot embeds operator event")
    require(
        not _contains_future_operator_value(value),
        "snapshot contains future operator authority",
    )
    require(
        isinstance(value["boot_id"], str) and len(value["boot_id"]) == 36,
        "snapshot boot differs",
    )
    require(
        isinstance(value["codec_identity"], str)
        and len(value["codec_identity"]) == 64,
        "snapshot codec identity differs",
    )
    stable = value["stable"]
    require_exact_keys(stable, {"pseudo_files", "trees", "unit_absence"}, "stable")
    require(
        set(stable["pseudo_files"]) == set(PSEUDO_FILE_CAPS),
        "pseudo-file role set differs",
    )
    dynamic = value["dynamic"]
    require_exact_keys(
        dynamic,
        {"ended_monotonic_ns", "readiness", "started_monotonic_ns", "unit_queries"},
        "dynamic",
    )
    require(
        type(dynamic["started_monotonic_ns"]) is int
        and type(dynamic["ended_monotonic_ns"]) is int
        and dynamic["ended_monotonic_ns"] >= dynamic["started_monotonic_ns"],
        "dynamic clock ordering differs",
    )
    return value


def require_three_snapshot_relation(
    prestate: Mapping[str, Any],
    first: Mapping[str, Any],
    second: Mapping[str, Any],
) -> dict[str, Any]:
    validate_snapshot(prestate, phase="P")
    validate_snapshot(first, phase="S1")
    validate_snapshot(second, phase="S2")
    require(
        prestate["boot_id"] == first["boot_id"] == second["boot_id"],
        "boot changed across P/S1/S2",
    )
    require(
        prestate["codec_identity"]
        == first["codec_identity"]
        == second["codec_identity"],
        "GetUnit codec changed across P/S1/S2",
    )
    stable_raw = [canonical_bytes(item["stable"]) for item in (prestate, first, second)]
    require(stable_raw[0] == stable_raw[1] == stable_raw[2], "stable P/S1/S2 differs")
    ordered_dynamic = [item["dynamic"] for item in (prestate, first, second)]
    previous_end = -1
    for sample in ordered_dynamic:
        require(
            sample["started_monotonic_ns"] >= previous_end,
            "dynamic samples overlap or reorder",
        )
        previous_end = sample["ended_monotonic_ns"]
        readiness = sample["readiness"]
        require(
            isinstance(readiness, Mapping)
            and readiness.get("within_bounds") is True,
            "readiness sample exceeds bound",
        )
    return {
        "codec_identity": prestate["codec_identity"],
        "dynamic_samples": ordered_dynamic,
        "stable_identity": sha256_bytes(stable_raw[0]),
        "stable_projection": prestate["stable"],
    }
