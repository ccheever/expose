# Review of LLP 0143 — Codex (OpenAI) family

Review artifact per LLP 0001. The review prose below is preserved verbatim;
inconsequential Markdown hard-break whitespace is normalized to repository
conventions.

## Binding review — 2026-07-25

- **Family:** Codex (OpenAI)
- **Provider/runtime:** Fresh OpenAI Codex collaboration subagent; model identifier and reasoning setting were not exposed to the orchestrator
- **Date:** 2026-07-25
- **Revision under review:** Working-tree Git blob `c2294d7b3b6716ccaa6ff4490d063ed2a1a4e150`, SHA-256 `549c3ef2cbd4adfb8f67a934fe9884c015b6854f62108c351d584874757a40c3`
- **Topology:** Single-target independent family review
- **Method:** Read-only binding review against the Plan, its pinned Exact source/API, and governing repository context; required READY / NOT READY verdict
- **Prior-artifact exposure:** No LLP 0143 review artifacts were consulted
- **Redaction:** None; local repository context
- **Verdict:** **READY**

### Verbatim review

## Binding verdict: READY

Review target: Git blob `c2294d7b3b6716ccaa6ff4490d063ed2a1a4e150`, SHA-256 `549c3ef2cbd4adfb8f67a934fe9884c015b6854f62108c351d584874757a40c3`.

### Overall assessment

READY for Charlie Cheever’s explicit owner acceptance. This verdict does not itself accept the Plan.

No blocking or unresolved material concern remains. The Plan is narrow, fail-closed, time-bounded, and permits an honest reproducible-blocker outcome.

### Strengths

- **Source and Cargo admission (§Fixed Exact input; §Hermetic integration build):** Explicit source roots, exact commit, clean-tree re-attestation, generated integration manifest, dedicated lock/graph identity, external target/cache directories, verified offline closure, and Exact’s vendored Taffy tree are all correctly separated. This avoids hard-coded sibling paths and accidental crates.io Taffy resolution.
- **Public API compatibility (§Static admission result):** The pinned commit publicly exports the claimed session, projection, action, receipt, acceptance-token, shutdown, and teardown surfaces. The file hashes, compatibility tuple, Taffy tree, deployment hash, schema hash, and toolchain pin all check out.
- **Target identity:** The Plan correctly preserves Exact’s deployment target as `macos` while separately recording the actual host OS and Rust target. Ubuntu evidence is explicitly not misrepresented as Exact Linux-GUI or presenter qualification.
- **Atomic publication (§Fail-closed transaction):** Fresh-kernel replay of accepted history plus candidate frames fixes the multi-frame rollback problem. Scene and semantics are staged together, acknowledgements follow admission, and post-publication failure removes both projections together.
- **Receipt causality:** Credit depends on the authenticated `Interactive` observation acknowledging the dispatched host sequence and being paired with a newer `Count: 1` projection. Output alone cannot masquerade as a receipt.
- **Failure teardown:** Exact retains sole child ownership and synchronously kills/reaps on poisoned, failed, or dropped sessions; Expose separately removes all owner-scoped state.
- **Evidence integrity (§Evidence classes; §Outcomes):** Recorded and synthetic fixtures are non-credit; success requires two fresh real-producer sessions, real handlers/layout/semantics/receipts, deterministic pixels, and teardown. Outcome 2 prevents timebox pressure from producing counterfeit success.
- **Fixture executability:** The named cases can be covered without copying the private wire protocol: pinned Exact session tests and process wrappers cover transport/lifecycle behavior; public projection records and protocol payloads support Expose-side perturbation and validation.

### Non-blocking implementation cautions

- `OpParser` counts allocated non-view/skipped operations separately from returned `ParsedOp`s. The narrow allowlist should reject any unexplained `ops_decoded`/accepted-operation discrepancy, with the named unknown-property test enforcing this. Do not reach into Exact’s private dispatcher.
- `receive_projection()` returns the complete composite only after the terminal `Interactive` observation. “Output before receipt” should mean candidate frames collected inside that returned projection—not a new private streaming callback.
- The evidence packet should map every negative case to its owning boundary and exact test ID: source/Cargo admission, Exact session authority, protocol parser, or Expose projection/publication validator.
- Offline-closure acquisition, commit transfer, and Ubuntu execution need separate authority where applicable. If unavailable, the Plan correctly requires a named Outcome 2 rather than fetching, relabeling, or weakening admission.

No 0143 review artifacts were consulted, and no files were edited.

## r3 binding review — 2026-07-25

- **Family:** Codex (OpenAI)
- **Provider/runtime:** Fresh OpenAI Codex collaboration subagent; model identifier and reasoning setting were not exposed to the orchestrator
- **Date:** 2026-07-25
- **Revision under review:** Working-tree Git blob `4437691cac8df05e514e0ff0bef821c901635e81`, SHA-256 `91d0acee104364a47635d3fcb6749223273c81fea35e5c78aa6cbcf5de07028b`
- **Topology:** Single-target independent family review
- **Method:** Read-only binding audit against governing repository context and pinned Exact source, plus execution of the two named conformance commands from a clean Exact archive with its pinned Ibex gitlink, Rust 1.93.1, `--locked --offline`, and an external temporary target
- **Prior-artifact exposure:** No LLP 0143 review artifacts were consulted
- **Redaction:** None; local repository context
- **Verdict:** **NOT READY** — three target defects

### Verbatim review

## Binding verdict: NOT READY

Reviewed target:

- Git blob: `4437691cac8df05e514e0ff0bef821c901635e81`
- SHA-256: `91d0acee104364a47635d3fcb6749223273c81fea35e5c78aa6cbcf5de07028b`
- Exact pin: `fc8775a9a5abed8cbcb9a64b2d4803f8cfe8ff4f`

The working file matches both target digests exactly. I did not read any prior `llp/reviews/0143*` artifact.

### Strengths

- Exact commit metadata, all nine stated file hashes, the compatibility digest, external-deployment digest, toolchain pin, and vendored Taffy tree all match.
- Static source inspection confirms the public `ExternalRootSession`, opaque acceptance tokens, issued-handler binding, action-ack receipt, no-frame acceptance, authenticated shutdown, poisoning, and synchronous kill/reap behavior.
- From a clean archive of the pinned Exact commit plus pinned Ibex gitlink, Rust 1.93.1, locked/offline:

  - `streaming_`: **8 passed, 0 failed**
  - `real_external_contract_and_rust_roots_match_embedded_traces`: **1 passed, 0 failed**

- Recorded/synthetic fixtures are correctly non-credit; only the pinned real producer can earn success.
- Automated `WindowBackendParity` and attended `UbuntuNativeWindowProof` are honestly separated. The former does not claim display evidence; the latter is additive.
- Once execution starts, the outcome taxonomy handles both a technical blocker and a ceiling stop without manufacturing success.
- Scope and fail-closed publication/teardown rules are unusually precise.

### Blocking target defects

- **HIGH — the initial integration dependency graph is accepted sight unseen.**
  The exact integration `Cargo.lock`, canonical graph digest, and closure manifest hash do not exist in the reviewed bytes. They are first resolved during a later network-capable transaction; only subsequent changes require fresh Plan acceptance. Exact’s pinned `Cargo.lock` does not control resolution in the generated external workspace. Thus the first credited dependency set can differ from Exact’s tested set and becomes authoritative without exact-byte review.

  **Resolution:** Generate the dedicated manifest/lock/graph and closure identity first, then put their exact hashes into a new reviewed Draft; alternatively require a separate exact-byte owner approval record for that initial lock, graph, and closure before any build can earn credit.

- **HIGH — `NOT_STARTED` has no terminal disposition or deadline.**
  Both operational grants are required before the clock starts, but a denied or indefinitely delayed acquisition/Ubuntu grant leaves an Accepted Plan occupying the WIP slot forever. Neither Outcome 1 nor Outcome 2 applies because the timebox never opens. This can outlive LLP 0138’s reset window.

  **Resolution:** Add a fixed pre-start decision deadline and a terminal “not authorized/not started” outcome that records missing grants, zero charged hours, releases the WIP slot, and requires owner action to reopen.

- **MEDIUM — native-toolchain hermeticity is underspecified.**
  The pinned graph builds bundled SQLite through `cc`/`libsqlite3-sys`. The explicit fail-closed environment list covers Rust/Cargo variables but not `CC`, `AR`, `CFLAGS`, target-qualified variants, `CARGO_TARGET_*_LINKER`, `PKG_CONFIG_*`, SDK/deployment-target variables, or ambient `PATH`. Merely recording the resulting artifact hash does not prevent injected native code. The broader negative-fixture phrase “ambient compiler” helps, but does not define a closed implementation contract.

  **Resolution:** Specify a closed per-host build environment and attest/pin the compiler, linker, archiver, SDK/sysroot, and pkg-config behavior; reject all non-allowlisted build-script/toolchain variables with named negatives.

### Evidence qualification

The historical “325 tests passed” claim was not reproducible from the clean pinned archive: the full package run reached **226 passed, 1 failed** in the library suite because `publisher_generated_contract_artifact_is_byte_fresh` invoked Bun and could not resolve `@exact/contract/compiler`. This does not invalidate the named streaming API tests, which passed, but the 325-test statement is environment-dependent and lacks durable command provenance.

Resolution: label it as reported upstream evidence with its populated JS environment, or remove it and rely on the independently rerunnable named conformance commands. I did not rerun the claimed clippy/fmt commands.

### Corpus-maintenance drift, not defects in the target bytes

- Active LLP 0141 still says LLP 0143 has an unresolved Exact public-API precondition.
- Draft LLP 0144 still says the pinned Exact revision lacks the streaming API.
- `docs/host-window.md` carries the same stale blocker statement.
- `docs/current-state.md` says “r2” where the bound target is r3.

These should be reconciled with the new pin, but they do not negate the target’s verified API claims.

### Blob persistence

The supplied Git blob was initially absent from the local object database even though the file hashes to it. `git hash-object -w` is sufficient for immediate local object-addressed re-review, but not durable acceptance provenance: an unreachable blob is pruneable and is not transferred by clone/fetch. Commit the pre-acceptance Draft, or anchor it with a durable ref, before the status-only acceptance commit.

### Nonblocking cautions

- Outcome 1 is aggressive for 40 hours, but the deterministic ceiling-stop branch makes that honest.
- Exact LLP 0333’s v0.6 façade amendment remains Draft, so treat this as a pin-local experimental API, not a stabilized upstream contract.
- Because `OpParser` gracefully skips unknown property IDs, the implementation must prove a zero-skipped-op invariant using exposed accounting; otherwise the supported decoded-host API should become the recorded Outcome 2 boundary.
- The attended Ubuntu record should include operator, UTC/session identity, HostWindow PID/executable, ordered native pointer trace, screen-side capture hashes, exit status, and teardown—not merely a Boolean result.

## r4 binding review — 2026-07-25

- **Family:** Codex (OpenAI)
- **Provider/runtime:** Fresh OpenAI Codex collaboration subagent; model identifier and reasoning setting were not exposed to the orchestrator
- **Date:** 2026-07-25
- **Revision under review:** Working-tree Git blob `532196d3668b0eeb787afb38843f9bf2afe4ad04`, SHA-256 `bfbd5d21f78c86480fd97caecfc2c05510ee6d597d40808d8c7129d7da5a9fc3`
- **Topology:** Single-target independent family review, with two read-only child audits
- **Method:** Read-only binding review against the Plan, its pinned Exact source/API, and governing repository context; required READY / NOT READY verdict
- **Prior-artifact exposure:** No LLP 0143 review artifacts were opened. A collaboration-status call unexpectedly exposed a prior-agent summary; the reviewer did not rely on it and independently checked the findings against the target blob and pinned source.
- **Redaction:** None; local repository context
- **Verdict:** **NOT READY** — two high-severity blockers and living-corpus drift

### Verbatim review

## Binding verdict: NOT READY

Reviewed target:

- Plan Git blob: `532196d3668b0eeb787afb38843f9bf2afe4ad04`
- Plan SHA-256: `bfbd5d21f78c86480fd97caecfc2c05510ee6d597d40808d8c7129d7da5a9fc3`
- Exact commit: `fc8775a9a5abed8cbcb9a64b2d4803f8cfe8ff4f`
- Exact tree: `f900cd86e9e8c70bef8492fb87b2315133ec6b77`

The working Plan matches both supplied hashes. No files were edited and no large tests were run.

### Blocking concerns

- **HIGH — native SDK/sysroot inputs are not closed by bytes.**

  Plan lines 426–447 hash named executables and linked native libraries, but require only an unspecified “identity” for the SDK/sysroot. Headers, CRT objects, compiler resource directories, linker scripts, module maps, and absolute-path ancillary tools can alter output while the stated checks still pass.

  **Resolution:** define a canonical native-toolchain closure manifest containing every build-reachable tool and SDK/sysroot file with path, mode, size, and SHA-256; bind its digest and storage pointer in `input.lock` and the owner-approved input record. Build inside a filesystem/process sandbox or trace that rejects every unmanifested executable or file read.

- **HIGH — the protocol-count invariant does not reject false header counts.**

  Plan lines 525–532 require only:

  `OpParser::ops_decoded() == parsed_ops.len()`.

  At the pin, `parse_all()` uses the declared header `op_count` only for capacity, while `next_raw_op()` cleanly stops at body EOF. A frame can therefore declare too many or too few operations while every body operation materializes, contradicting the Plan’s malformed-frame rejection claim.

  **Resolution:** require and test:

  `header.op_count as usize == parser.ops_decoded() == parsed_ops.len()`.

  Add explicit over-declared and under-declared header-count negatives. Public `HostInterpositionFrame` already exposes declared and decoded counts.

- **MEDIUM — living-corpus API-blocker drift remains.**

  The r4 edits correctly reconcile LLP 0141, LLP 0144, `docs/current-state.md`, and `docs/host-window.md`, but current guidance still says Exact lacks the streaming API:

  - Active LLP 0016 lines 42–44 and 85–88
  - LLP 0002 lines 39–41 and 324–326
  - LLP 0004 lines 17–18
  - LLP 0058 lines 21–48 and several later sequencing passages
  - LLP 0062 lines 34–36
  - LLP 0090 lines 31–34

  **Resolution:** update these living notes consistently: the source/API prerequisite is satisfied at `fc8775…`; LLP 0143 remains Draft pending exact-byte review, owner acceptance, integration-input approval, implementation, and evidence.

### Verified closures

- The unresolved initial manifest/lock/graph/closure/toolchain set cannot become authoritative without the separate exact-byte owner approval record, and no integration compilation or credit may precede it.
- `NOT_STARTED` now terminates deterministically at `2026-07-29T23:59:59Z` through Outcome 0, records zero action/hours, releases WIP, and forbids a late implicit restart.
- The public Exact streaming façade, opaque projection acceptance, handler/session binding, authenticated action acknowledgement, shutdown, poisoning, synchronous kill/reap, and one-shot-wrapper parity are present in source.
- The eight named streaming tests and one parity test exist with the described scope. Historical execution results are appropriately qualified as provenance and must be rerun on Day 1.
- Window evidence is coherently separated between automated `WindowBackendParity` and attended `UbuntuNativeWindowProof`.
- Fresh-session isolation, receipt-before-publication, replay staging, atomic scene/semantics publication, and terminal outcomes are otherwise coherent.

### Nonblocking corrections

- The Plan names `exact_kernel::protocol::{OpParser, execute_ops}`, but `execute_ops` is public at `exact_kernel::protocol::parser::execute_ops`.
- The target Plan blob is currently unreachable from repository refs. Commit or durably anchor the pre-acceptance Draft before recording acceptance.
- Rephrase the preamble’s “these bytes remain unaccepted” before the status-only transition; otherwise an Accepted copy will retain stale lifecycle prose.

Fixing the Plan-level blockers requires a new Git blob and SHA-256 for binding re-review. The Exact pin can remain `fc8775…`.

Independence caveat: I did not open `llp/reviews/0143*`, but a collaboration-status call unexpectedly displayed a prior agent summary. I did not rely on it; the findings above were independently checked against the target blob and pinned source.

## r5 binding review — 2026-07-25

- **Family:** Codex (OpenAI)
- **Provider/runtime:** Fresh OpenAI Codex collaboration subagent; model identifier and reasoning setting were not exposed to the orchestrator
- **Date:** 2026-07-25
- **Revision under review:** Working-tree Git blob `c0417a5ddb810bebbb71c2f82393273fde3f7535`, SHA-256 `a81021127f15ef5c48939b872fbe6c8e1618790296237ba71be528c29283798c`
- **Topology:** Single-target independent family review; no subagents
- **Method:** Static/source binding review against the immutable Plan, governing LLPs, related plans, current-state documentation, pinned Exact implementation/tests, and relevant Expose surfaces; no tests or builds
- **Prior-artifact exposure:** An initial status check exposed only the two LLP 0143 review filenames. Their contents, hashes, metadata, and verdicts were not opened or relied upon.
- **Redaction:** None; local repository context
- **Verdict:** **READY**

### Verbatim review

## Binding verdict: READY

No unresolved material concerns were found.

The owner may separately accept exactly:

- Plan blob: `c0417a5ddb810bebbb71c2f82393273fde3f7535`
- SHA-256: `a81021127f15ef5c48939b872fbe6c8e1618790296237ba71be528c29283798c`
- Exact pin: `fc8775a9a5abed8cbcb9a64b2d4803f8cfe8ff4f`
- Exact tree: `f900cd86e9e8c70bef8492fb87b2315133ec6b77`

This verdict is not owner acceptance and does not grant dependency acquisition, execution, or host access.

Material concerns: none.

Strengths:

- The pinned Exact public streaming API and every named conformance test were verified in source.
- Source, toolchain, compatibility-fixture, and vendored dependency identities are immutable and reproducible.
- Deny-by-default read/execute admission, environment closure, and generated integration isolation are unusually explicit.
- Session identity, transaction atomicity, acknowledgements, teardown, reaping, and two-fresh-session evidence requirements are well specified.
- Outcomes 0–2 provide deterministic handling of missing authorization, success, or the earliest reproducible boundary failure.
- Related LLPs and current-state documentation consistently reflect that the API exists while the Plan remains lifecycle-gated.

Nonblocking corrections:

- Prefer “public pin-local experimental façade” over “supported API” to avoid ambiguity while upstream LLP 0333 remains Draft.
- Represent action receipts and child PID/executable hashes as per-session arrays in the evidence manifest; the governing success criteria already require evidence from both fresh sessions.
- Treat native toolchain/SDK read-execute closure as an early implementation hotspot. If it cannot be proven within the declared model, record Outcome 2 rather than weakening admission.

Method and topology:

- One independent Codex-family reviewer; no subagents.
- Static/source review only, following the `llp-review` skill’s review criteria.
- Read the immutable Plan, governing LLPs, related plans, current-state documentation, pinned Exact implementation/tests, and relevant Expose surfaces.
- Verified Git object identities, file hashes, API exports, protocol behavior, named-test presence, and living-corpus consistency.
- No files changed; no review artifact written.

Tests run: none, as requested. No builds, network, fleet, device, or host operations were performed.

Prior-artifact exposure caveat: an initial status check exposed only these filenames:

- `llp/reviews/0143-exact-native-expose-host-vertical.codex.md`
- `llp/reviews/0143-exact-native-expose-host-vertical.fable.md`

Their contents, hashes, metadata, and verdicts were not opened or relied upon. This filenames-only exposure does not alter the verdict.
