# Frozen implementation review of LLP 0149 — Codex (OpenAI) family

This is an implementation review artifact, not a second Plan review and not
acceptance authority.

## Binding review — 2026-07-26

- **Family:** Codex (OpenAI)
- **Provider/runtime:** Fresh OpenAI Codex collaboration subagent; model
  identifier and reasoning setting were not exposed to the orchestrator
- **Date:** 2026-07-26
- **Revision under review:** Expose base commit
  `b966d390a8f58e6133c3ad3edbd60966aa11611a` plus the frozen three-file
  candidate:
  - `tools/exact-native-host/src/main.rs`: Git blob
    `8beb4583fc3c936c16ef17cea81fd4d313f63998`, SHA-256
    `dcfe5ca1dada468170e3fea2f91b9ff7b1f344d859e7d3c526a193050708996f`,
    107,992 bytes;
  - `tools/exact-native-host/developer_runner.py`: Git blob
    `4c4ae2150bb031f7e718ff3e035cbb1d2125cdd0`, SHA-256
    `e0cc35b684d2f285e04fc50bc2158aa073fe78166358eea499019de9c20ca709`,
    397,801 bytes; and
  - `tools/exact-native-host/test_developer_runner.py`: Git blob
    `21801b14db47783762e9a45ed0532164b0ec71c1`, SHA-256
    `732a31bd989683298a321558d85b631125fd2b9f1dcca59ef4813b5e8b5270c5`,
    205,336 bytes.
- **Canonical diff identity:** SHA-256
  `c9961e890cb66880fba61b2750114d697b114e775374c720e526fbefa1d5b1c4`,
  52,620 bytes
- **Method:** Read-only exact-hash review against accepted LLP 0149, its
  acceptance record, frozen LLP 0148, inherited LLP 0147, all eight pinned
  Exact caller-viewport source hops, and the retained LLP 0148 closeout;
  host/static, offline-build, strict-Clippy, and binary self-check gates were
  independently rerun
- **Remote/device activity:** None
- **Verdict:** **READY**

### Verbatim review

READY

Candidate identities:

- `main.rs`: blob `8beb4583fc3c936c16ef17cea81fd4d313f63998`, SHA-256 `dcfe5ca1dada468170e3fea2f91b9ff7b1f344d859e7d3c526a193050708996f`, 107,992 bytes.
- `developer_runner.py`: blob `4c4ae2150bb031f7e718ff3e035cbb1d2125cdd0`, SHA-256 `e0cc35b684d2f285e04fc50bc2158aa073fe78166358eea499019de9c20ca709`, 397,801 bytes.
- `test_developer_runner.py`: blob `21801b14db47783762e9a45ed0532164b0ec71c1`, SHA-256 `732a31bd989683298a321558d85b631125fd2b9f1dcca59ef4813b5e8b5270c5`, 205,336 bytes.
- All identities were rechecked unchanged after verification.

Diff identity:

- Reconstructed as `basename baseline_blob candidate_blob\n` followed by `git diff --binary --no-renames baseline candidate`, in main/runner/tests order.
- SHA-256 `c9961e890cb66880fba61b2750114d697b114e775374c720e526fbefa1d5b1c4`.
- Size 52,620 bytes.

Complete-diff audit:

- Positive Ready remains exactly 30 ordered operations at `320 x 240`.
- Ready fixture and matcher indices are unchanged.
- Interactive remains exactly two operations, ending in `ComputeLayout(0, 320, 240)`.
- Added negatives are exactly:
  - `reference-viewport-root-style-as-ready`
  - `reference-viewport-layout-as-ready`
- Rust’s remaining changes are LLP 0149 references and transient-unit namespace plumbing.
- Runner changes are mechanical LLP 0149 Plan/acceptance pins, authority/error/module/vendor/unit namespaces, required self-check names, and local re-attestation of LLP 0148 as historical input.
- LLP 0148 is not admitted as successor authority.
- Tests reject LLP 0147, LLP 0148, wrong-successor authority, the old LLP 0148 self-check corpus, missing/duplicate/failed/unexpected self-check names, and started/terminal authority disagreement.
- Evidence formats, claim fields, package policy, transaction flow, fixed inputs, offline boundary, presenter behavior, receipt validation, and teardown semantics are unchanged apart from authorized authority attestations and namespace substitutions.

Checks:

- Candidate blob/SHA-256/size checks: PASS.
- Canonical diff identity: PASS.
- `rustfmt --edition 2021 --check`: PASS.
- Runner fixtures: 159/159 PASS.
- Complete host/static corpus: 250/250 PASS, including acquisition and runner fixtures.
- `git diff --check` for candidates and whole worktree: PASS.
- Rust 1.93.1 cached `cargo build --locked --offline`: PASS.
- Rust 1.93.1 strict Clippy with `-D warnings`: PASS.
- Fresh binary `--self-checks`: PASS, exact 27-name corpus.
- Fresh and retained self-check reports validated with the current LLP 0149 runner: PASS.
- `./dev check`: 37 passed, 5 declared skips, one unrelated 60-second timeout in `test-stock-kmi-emergency-record`; that exact script then passed independently with all 36 tests and host/static checks in 37.7 seconds. No assertion failed.

Pinned source chain:

- Exact commit `fc8775a9a5abed8cbcb9a64b2d4803f8cfe8ff4f`, tree `f900cd86e9e8c70bef8492fb87b2315133ec6b77`.
- Verified blobs:
  - Expose `main.rs`: `0d30d438e55a4f7c7be2fcf7d14a450a8d0f6981`
  - `host.rs`: `28b281dbdce91ce1f548a961399423788dea9e17`
  - `bootstrap.rs`: `d2d7dbc165b5a30c78adee326bc3dcb4c9e8eb8c`
  - `worker.rs`: `203ed705d9c79be6c317b9bf35f2f7dd737f01d3`
  - `live_root.rs`: `ee1de4d70b21e864e8d7ad0df52a5acf656fcef5`
  - `counter.rs`: `c526c12a8795641e0075824eab6b5f7faa921245`
  - `session.rs`: `848ad0176190753173b0a3ad143752d9fc383f79`
  - `contract-native/src/host.rs`: `32cf4f385e610db792c5e8cfdfdc1c51a0ebe45a`
- Source confirms the caller’s `320 x 240` tuple is transported unchanged through bootstrap IEEE-754 bit encoding/decoding, worker, `LiveRoot`, counter, `RustNativeSession`, `install_host`, root style, and `ComputeLayout`.
- `393 x 852` belongs to the separate selection-based reference-viewport path.

LLP 0148 closeout:

- `SHA256SUMS` SHA-256 `df44464c5fe64cdb401e0464d64698feb260593379a151d7b193bb2552378775`.
- Receipt SHA-256 `57b1ccb3933503d9583f249e4298b7ef3bb170a065ca993a2b7f70aebe4b01e4`.
- All four packet checksums and documented receipt predicates pass.
- The tracked ledger closes Outcome 2 at 1.51 person-hours; current-state and host-window preserve the same no-execution boundary.
- Closeout commit `de4b68a65c8c3eb61db5503efc94b37aa065bef4` is an ancestor of reviewed HEAD.

Blocking findings: none.

Nonblocking concerns:

- `docs/current-state.md` and `docs/host-window.md` still describe LLP 0149 as Draft/proposed, although the Plan and host-gate now say Accepted.
- The first full `./dev check` invocation recorded the unrelated timeout described above; the isolated fixture rerun passed.

Scope-preservation conclusion: the complete frozen delta stays within LLP 0149’s Ready-only semantic authority and authorized mechanical successor plumbing. No repository file was edited, and no network, remote machine, or device was accessed.

Review method followed the [LLP skill](/Users/ccheever/.codex/skills/llp/SKILL.md).
