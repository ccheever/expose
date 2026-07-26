# Review of LLP 0149 — Codex (OpenAI) family

Review artifact per LLP 0001. The review prose below is preserved verbatim.

## Initial binding review — 2026-07-26

- **Family:** Codex (OpenAI)
- **Provider/runtime:** Fresh OpenAI Codex collaboration subagent; model
  identifier and reasoning setting were not exposed to the orchestrator
- **Date:** 2026-07-26
- **Revision under review:** Working-tree Git blob
  `30fe9ee9387273c600fd2131a4ea9c12dc57d4d1`, SHA-256
  `6d5216fb09d97efa5281e22228979e0d17927a59e5848c580100ba6546a96671`,
  18,046 bytes
- **Topology:** Single-target independent family review
- **Method:** Read-only binding review against LLP 0000/0001, accepted LLP
  0147/0148 and their acceptance records, LLP 0147 terminal evidence, the
  frozen implementation candidate, and pinned Exact source
- **Prior-artifact exposure:** None; the reviewer was prohibited from opening
  or listing LLP 0149 review artifacts
- **Remote/device activity:** None
- **Verdict:** **NOT READY**

### Verbatim review

NOT READY

Recomputed identity matches exactly:

- Git blob: `30fe9ee9387273c600fd2131a4ea9c12dc57d4d1`
- SHA-256:
  `6d5216fb09d97efa5281e22228979e0d17927a59e5848c580100ba6546a96671`
- Size: `18,046` bytes

Blocking findings:

1. The viewport source chain is incomplete at two essential handoffs.

   - LLP 0149 jumps from bootstrap decoding to `live_root.rs`, but the actual
     handoff is in pinned `packages/exact-native-worker/src/worker.rs` blob
     `203ed705d9c79be6c317b9bf35f2f7dd737f01d3`, where
     `bootstrap.viewport` is passed to
     `LiveRoot::mount_selection_with_snapback`.
   - It then jumps from `counter.rs` to `contract-native/src/host.rs`, but the
     actual host installation is in pinned
     `packages/exact-native-ui/src/session.rs` blob
     `848ad0176190753173b0a3ad143752d9fc383f79`, where
     `RustNativeSession` passes `viewport` to `install_host(viewport)`.

   Without those two pinned links, the enumerated chain does not itself prove
   that the decoded external caller viewport—not
   `RootSelection::reference_viewport()`—reaches root style and
   `ComputeLayout`.

2. LLP 0148 is described as terminal, but its accepted completion contract has
   not been closed in the repository.

   Its acceptance record says execution state `STARTED` and starts the
   six-hour ceiling at `2026-07-26T12:50:50Z`. LLP 0148 requires a recorded
   outcome, append-only ledger, validated evidence, and current-state/host-gate
   updates. The tracked ledger and current-state documentation still end with
   LLP 0147, and no LLP 0148 terminal evidence packet records the static
   blocker or charged implementation time. LLP 0149’s Draft-only predecessor
   narrative cannot yet substitute for that required closeout. This also
   leaves the execution-slot accounting insufficiently auditable.

Nonblocking concerns:

- The proposed implementation delta is otherwise appropriately minimal: two
  Ready-only reference-viewport negatives plus authority/annotation plumbing,
  with Interactive, adapter, renderer, Exact/V5 inputs, offline/presenter flow,
  evidence semantics, and non-credit fields frozen.
- The adversarial fixture set and successor authority joins are substantively
  complete at Plan level.
- The five-hour outcome definitions are executable and explicitly extinguish
  unused hours.
- No credit upgrade or explicit slot carry-forward is authorized.

## Revised binding review — 2026-07-26

- **Family:** Codex (OpenAI)
- **Provider/runtime:** Fresh OpenAI Codex collaboration subagent; model
  identifier and reasoning setting were not exposed to the orchestrator
- **Date:** 2026-07-26
- **Revision under review:** Working-tree Git blob
  `005ce39812f1c4d9447af4f75a6f600a7a1bf804`, SHA-256
  `d41c8d18b64c0ef0ceb44af5232c857def3d742eabdc013769b510a359a496b9`,
  20,265 bytes
- **Topology:** Single-target independent family re-review
- **Method:** Read-only binding review against LLP 0000/0001, accepted LLP
  0147/0148 and their acceptance records, the tracked LLP 0148 terminal
  closeout, the frozen implementation candidate, and pinned Exact source
- **Prior-artifact exposure:** None; the reviewer was prohibited from opening
  or listing LLP 0149 review artifacts
- **Remote/device activity:** None
- **Verdict:** **READY**

### Verbatim review

READY

Blocking findings: none.

Nonblocking concerns: none.

Recomputed Draft identity:

- Git blob: `005ce39812f1c4d9447af4f75a6f600a7a1bf804`
- SHA-256:
  `d41c8d18b64c0ef0ceb44af5232c857def3d742eabdc013769b510a359a496b9`
- Size: `20,265` bytes

Status-only `Accepted` projection:

- Git blob: `08a6d6d361da29c67ad4df5da155bff6fc36cc90`
- SHA-256:
  `c6ac7991f38e2be5c91cf22bb92371cc943748fdf251fe95be801ae8390d17cf`
- Size: `20,268` bytes

Verified:

- The complete pinned source chain preserves Expose’s `320 x 240` caller
  viewport through host config, bootstrap bit encoding/decoding, worker,
  `LiveRoot`, counter, `RustNativeSession`, `install_host`, root style, and
  `ComputeLayout`.
- All eight claimed source blob identities match pinned Exact commit
  `fc8775a9a5abed8cbcb9a64b2d4803f8cfe8ff4f`.
- LLP 0148’s tracked Outcome 2, 1.51-hour ledger, current-state/host-window
  records, closeout commit `de4b68a…`, and packet hashes are consistent;
  packet `SHA256SUMS` validates.
- All three frozen candidate hashes and sizes match.
- The permitted semantic delta is Ready-only and minimal.
- Required negative names are exact:
  `reference-viewport-layout-as-ready` and
  `reference-viewport-root-style-as-ready`.
- Interactive, adapter, renderer, Exact/V5 inputs, offline boundary, presenter
  policy, schema semantics, teardown, and non-credit fields remain frozen.
- Fresh exact-hash implementation re-review is mandatory before
  implementation commit, transfer, or remote mutation.
- The five-hour ceiling has executable success, reproducible-blocker, and
  ceiling-stop outcomes.
