# Frozen implementation review of LLP 0150 — Codex (OpenAI) family

This is an implementation review artifact, not a second Plan review and not
acceptance authority.

## Binding review — 2026-07-26

- **Family:** Codex (OpenAI)
- **Provider/runtime:** Fresh OpenAI Codex collaboration subagent; model
  identifier and reasoning setting were not exposed to the orchestrator
- **Date:** 2026-07-26
- **Review interval:** `2026-07-26T23:24:42Z` through
  `2026-07-26T23:41:13Z`
- **Revision under review:** Expose base commit
  `52055e1c41486dfbdbc491a416bb81e256c187f9` plus the frozen three-file
  candidate identified in the verbatim review below
- **Canonical complete diff:** SHA-256
  `a78fafbe279616a7275cb67a8cdcf19eb121e4f926ed4550f50b754bd873a966`,
  165,595 bytes
- **Method:** Fresh independent read-only audit of the complete accepted Plan,
  acceptance record, all 4,006 changed diff lines, eight pinned Exact source
  objects, integration lock and resolved graph, actual-producer parity,
  success/failure/partial v1 evidence joins, watchdog and targeted teardown,
  and all target-independent host/static checks
- **Prior-artifact exposure:** None; the reviewer was prohibited from reading
  or listing existing LLP 0150 review artifacts
- **Remote/device/provider activity:** None
- **Verdict:** **READY**

### Verbatim review

## Findings

- Severity: none. No mandatory or advisory findings.

## Frozen identity attestation

Review ran from `2026-07-26T23:24:42Z` to `2026-07-26T23:41:13Z`.

- Baseline commit/tree: `52055e1c41486dfbdbc491a416bb81e256c187f9` / `585add8e4b45936c8d5bc77a775cfcaee6fb0c93`.
- Accepted Plan: blob `1e593d9a8d0f5528f5de3812a3f8fe84457a1609`, SHA-256 `fc7a0d97b9639f01f1d7d8e517d672c9508bbd4c9699e8a2e722def525e21670`, 28,809 bytes.
- Acceptance record: blob `ebec101d4e51e39921827dba6760719ebb4b3724`, SHA-256 `e1e8b831ccac170eee20c4a5aa90b251a9626244b9cbbf43978f190ea8017195`, 13,307 bytes.
- Frozen candidate:
  - `developer_runner.py`: blob `3483a2714177437f9edeefde088935f632ab27e5`, SHA-256 `a5f9e0bd5101ef6065c87126255ecfb5f7d4aafb2553c8f9cbbdb5dbf60a8ddc`, 427,679 bytes.
  - `main.rs`: blob `3c1342935e4bceac531b553ff5834bf776dc789b`, SHA-256 `2320e7734651e36b6d053f1cf439686292976eb2467379154eed0df9032c6a20`, 121,435 bytes.
  - `test_developer_runner.py`: blob `f00e94bd1f32f7acc653a30c9fed54b5475ca49a`, SHA-256 `807a40d1d565c648e8ae59ad141882bf31b920536216efdafcaaab625fd0bc38`, 253,266 bytes.
- Canonical complete diff: SHA-256 `a78fafbe279616a7275cb67a8cdcf19eb121e4f926ed4550f50b754bd873a966`, 165,595 bytes.
- No fourth implementation path changed.

Exact commit/tree matched `fc8775a9a5abed8cbcb9a64b2d4803f8cfe8ff4f` / `f900cd86e9e8c70bef8492fb87b2315133ec6b77`. All eight reviewed objects matched their Plan blob, SHA-256, and size identities.

## Mandatory conditions

- M1 passes: the corrected Ready slice is `testId`, label, role at [main.rs](/Users/ccheever/projects/expose/tools/exact-native-host/src/main.rs:2072), while `swap(13,14)` is independently verified as `testId`, role, label before rejection at [main.rs](/Users/ccheever/projects/expose/tools/exact-native-host/src/main.rs:362).
- M2 passes: reconnect’s own operations 13–15 are `testId`, label, role at [main.rs](/Users/ccheever/projects/expose/tools/exact-native-host/src/main.rs:2214), and are verified at offset 13 before Ready rejection at [main.rs](/Users/ccheever/projects/expose/tools/exact-native-host/src/main.rs:313).
- M3 passes: existing v1 shapes exact-join ordered self-check evidence, metadata authority, process/unit teardown, re-attestation, eight source pins, and terminal authority at [developer_runner.py](/Users/ccheever/projects/expose/tools/exact-native-host/developer_runner.py:7271), [developer_runner.py](/Users/ccheever/projects/expose/tools/exact-native-host/developer_runner.py:8524), and [developer_runner.py](/Users/ccheever/projects/expose/tools/exact-native-host/developer_runner.py:8887).
- M4 passes: this review consumed approximately 0.28 worker-hours, below its conservative 0.34-hour reservation. The team’s conservative projected total remains 2.25 hours, leaving 3.75 hours under the six-hour ceiling.
- M5 passes: the actual-producer self-check runs inside `OfflineUnitExecutor` at [developer_runner.py](/Users/ccheever/projects/expose/tools/exact-native-host/developer_runner.py:10410), whose parent timeout and exact-unit cgroup cleanup are at [developer_runner.py](/Users/ccheever/projects/expose/tools/exact-native-host/developer_runner.py:1977) and [developer_runner.py](/Users/ccheever/projects/expose/tools/exact-native-host/developer_runner.py:2021). The fixed Exact `ExternalRootSession::drop` remains explicitly synchronous and unbounded at `fc8775…:packages/exact-native-worker/src/host.rs:1418-1427`; it is not misrepresented as independently bounded.

The fixed Rust producer chain establishes `testId`, `accessibilityLabel`, `accessibilityRole`, then `BindEvent`. Actual-producer parity independently compares the live FullSnapshot slice against the hand-authored fixture, rejects the stale TypeScript order, accepts the projection, and verifies exact-worker shutdown at [main.rs](/Users/ccheever/projects/expose/tools/exact-native-host/src/main.rs:562).

The integration lock and resolved graph identities matched. The graph contains exactly one `serde_json@1.0.151` node with `default,float_roundtrip,indexmap,preserve_order,std`; locked/offline live metadata is enforced before build at [developer_runner.py](/Users/ccheever/projects/expose/tools/exact-native-host/developer_runner.py:2680) and [developer_runner.py](/Users/ccheever/projects/expose/tools/exact-native-host/developer_runner.py:10337).

## Verification

- `test_developer_runner.py`: 185 tests, `OK`.
- `test_acquire.py`: 26 tests, `OK`.
- Python compilation checks: exit 0.
- `rustfmt +1.93.1 --check`: exit 0.
- `git diff --check`: exit 0.
- LLP checker: 150 documents, 1,014 references, `OK`.
- Root-reported `./dev check`: 38 passed, 5 declared skips, 0 failed.
- Final candidate and canonical-diff hashes remained unchanged.

No review artifact was read or written. No repository file, network/provider state, remote host, or device was mutated. No Ubuntu target result is claimed.

READY
