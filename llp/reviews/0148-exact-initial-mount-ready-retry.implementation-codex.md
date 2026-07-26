# Frozen implementation review of LLP 0148 — Codex (OpenAI) family

This is an implementation review artifact, not a second Plan review and not
acceptance authority.

## Binding review — 2026-07-26

- **Family:** Codex (OpenAI)
- **Provider/runtime:** Fresh OpenAI Codex collaboration subagent; model
  identifier and reasoning setting were not exposed to the orchestrator
- **Date:** 2026-07-26
- **Revision under review:** Expose base commit
  `ca06edaea3adf895e8a3e320e4bae2098a58a649` plus the frozen three-file
  candidate:
  - `tools/exact-native-host/src/main.rs` SHA-256
    `224a4d421cfd59504c2b1f5d981736c72a8b4f31727fd3f51f0a5888bbb117cf`,
    106,371 bytes;
  - `tools/exact-native-host/developer_runner.py` SHA-256
    `b0534172d0a09d6ac2186712ffe345596fef04b44b07cab9cd4f5b84714ed1a3`,
    396,690 bytes; and
  - `tools/exact-native-host/test_developer_runner.py` SHA-256
    `4d7da34ddd516524f28dd52f6afe1a8a8d539bf081fb6513a669c8392046b2c6`,
    203,482 bytes.
- **Method:** Read-only exact-hash review against accepted LLP 0148, inherited
  LLP 0147, the current Expose implementation, and pinned Exact source;
  relevant host/static checks were rerun
- **Remote/device activity:** None
- **Verdict:** **NOT READY**

### Verbatim review

NOT READY.

Blocking mismatch:

- LLP 0148 requires operation 29: `ComputeLayout(0, 393, 852)`.
- Frozen `main.rs` defines `WIDTH=320`, `HEIGHT=240`, uses them in the Ready
  fixture/gate, and passes that viewport to the real producer.
- Pinned Exact propagates that viewport through `install_host`, so the actual
  frame is `ComputeLayout(0, 320, 240)`. The accepted Plan is therefore
  inconsistent with the frozen implementation and producer behavior.
  Correcting shared dimensions would also alter Interactive, rendering,
  window, and viewport behavior beyond the Ready-only authority; this needs
  corrected Plan bytes, review, and owner authority.

Everything else audited cleanly:

- All three frozen hashes and sizes match.
- Operations 0–28 match; reconnect 29-op snapshot is rejected.
- Required adversarial fixtures exist.
- Interactive remains exactly two operations.
- LLP 0148 authority joins, checkpoint sidecar, re-attestations, and
  namespaces are consistent.
- No credit/schema/offline/presenter/control-flow weakening found.

Checks passed:

- `python3 -m unittest tools/exact-native-host/test_developer_runner.py`: 158
  tests.
- `rustfmt --check --edition 2021 .../main.rs`.
- `cargo fmt --all -- --check`.
- `git diff --check`.

No files, remotes, or devices were touched.
