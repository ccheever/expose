# Review of LLP 0149 — Claude (Anthropic) family

Review artifact per LLP 0001. The review prose below is preserved verbatim;
inconsequential Markdown hard-break whitespace is normalized to repository
conventions.

## Binding review — 2026-07-26

- **Family:** Claude (Anthropic)
- **Provider/runtime:** Claude Code CLI 2.1.220, model `claude-fable-5`,
  maximum effort, safe mode, all tools disabled, no session persistence;
  session `433276ff-f6cb-4651-8868-7f41e96c18c1`
- **Date:** 2026-07-26
- **Revision under review:** Working-tree Git blob
  `30fe9ee9387273c600fd2131a4ea9c12dc57d4d1`, SHA-256
  `6d5216fb09d97efa5281e22228979e0d17927a59e5848c580100ba6546a96671`,
  18,046 bytes
- **Topology:** Single-target independent family review
- **Method:** Maximum-effort, tool-less binding review of only the exact LLP
  0149 Plan bytes supplied through standard input; required unqualified
  `READY` / `NOT READY` verdict
- **Authorization:** Charlie Cheever explicitly requested independent review
  of the successor Ubuntu Exact pixel tranche
- **Prior-artifact exposure:** None; prior and concurrent reviews were withheld
- **Redaction:** Only the Plan bytes, their stated identities, and review
  instructions were supplied; repository files, credentials, unrelated
  working-tree state, and other reviews were withheld
- **Cost:** USD 1.274534 reported by the provider
- **Verdict:** **READY**

### Verbatim review

VERDICT: READY

**Reviewed identity (sender-stated, recorded, not recomputed):** Git blob
`30fe9ee9387273c600fd2131a4ea9c12dc57d4d1`, SHA-256
`6d5216fb09d97efa5281e22228979e0d17927a59e5848c580100ba6546a96671`,
18,046 bytes, `llp/0149-exact-caller-viewport-ready-retry.plan.md`. I reviewed
only the bytes between BEGIN PLAN and END PLAN, with no tool or repository
access, and did not verify any cited blob or hash.

## Blocking findings

None.

On the specific audit questions:

- **Source chain (Why the caller viewport is exact):** The six-blob chain is a
  complete, deterministic transport argument — Expose constants `WIDTH=320`/
  `HEIGHT=240` through `ExternalRootViewport::new`,
  `config.viewport.as_tuple()` in the worker host, IEEE-754 encode/decode in
  `bootstrap.rs`, `live_root.rs` into `CounterSession::mount`, and
  `contract-native` writing the viewport into both root style and
  `ComputeLayout`. It explicitly distinguishes
  `RootSelection::reference_viewport()` (393×852) as a different,
  selection-based launch path from the external M2 embedder path in use. The
  Plan is honest that LLP 0147's run proved the 30-operation count but not
  values, and that value-level proof is static; crucially, the design is
  falsifiable — a wrong value fails the Ready gate at Session A and terminates
  as Outcome 2 with exact expected/observed identity.
- **Minimality (Normative baseline and allowed delta):** The
  implementation-semantic delta is exactly three items — two 393×852 negatives
  (operation 28 root style, operation 29 `ComputeLayout`) and annotations on
  the unchanged positive fixture — with "the positive candidate's Ready bytes
  do not change" stated outright and an explicit prohibition on touching
  `WIDTH`/`HEIGHT`, `ExternalRootSessionConfig.viewport`, adapter viewport,
  render target, window size, hit testing, Interactive, and parity. Mechanical
  plumbing is enumerated and bounded. This is a minimum Ready-only correction.
- **Unchanged surfaces:** Interactive is restated verbatim as the same two
  operations; the Fixed inputs table carries the full LLP 0147 identity set
  unchanged; offline boundary proof, presenter closure handling (159 packages,
  install only if absent, after simulation),
  `exact-developer-pixel-proof-v1` schema without semantic change, bounded
  targeted teardown, and the six verbatim non-credit fields are all preserved
  (Fixed inputs; Execution; Evidence and outcomes).
- **LLP 0148 disposition (Predecessor disposition):** Honest and complete —
  terminal pre-execution Outcome 2 with accepted-Plan, acceptance-record, and
  all three frozen candidate identities pinned; the exact verdict and cause
  stated; explicit that no transfer, remote root, package, or device action
  occurred; unused ceiling extinguished; no slot, nonce, evidence root,
  workspace, target, receipt, or marker reuse;
  `historical_input_only=true` retained.
- **Fixtures and authority joins (Required host/static fixtures):** Complete
  for the delta. Both viewport-bearing operations get negatives; structural
  adversaries (operation 22 removal/misposition/wrong-type, 31st operation,
  header over/under-declaration, child-flush swap, 29-operation reconnect
  rejection) are retained; self-check names are policed for
  missing/duplicate/failed/unexpected; host fixtures reject LLP 0147, LLP
  0148, wrong successor blob, and started/terminal disagreement; the validator
  must reconstruct the 320×240 Ready identity and reject anything naming the
  LLP 0148 corpus.
- **Five-hour contract (Evidence and outcomes):** Executable — three mutually
  exclusive terminal outcomes cover success, earliest-boundary blocker, and
  honest ceiling stop; one slot; any result extinguishes unused hours;
  append-only ledger.
- **Laundering:** No path found. Non-credit fields are verbatim; success
  explicitly does not touch LLP 0143 credit or LLP 0144 (Summary; Completion);
  LLP 0148's ceiling does not carry forward; all roots and transaction
  namespaces are new; acceptance cannot be inferred from LLP 0148, the
  standing machine grant, or Draft correctness (Acceptance boundary).

## Material non-blocking concerns

1. **No independent frozen-implementation re-review of the delta is
   scheduled.** The Acceptance boundary reviews Plan bytes only, and Execution
   proceeds after acceptance with "commit and read back the implementation" —
   a byte read-back, not a semantic review. The previous cycle's error was
   caught precisely by an independent implementation review. Mitigations
   exist (the three frozen LLP 0148 candidate hashes are pinned, the self-check
   corpus and unexpected-name fixtures constrain behavior, and any semantic
   discrepancy stops the Plan), but I recommend recording the exact three-file
   diff against the pinned frozen identities (`224a4d…`, `b05341…`,
   `4d7da3…`) as an acceptance or preflight artifact demonstrating the delta is
   exactly items 1–3 plus enumerated plumbing.
2. **The 320×240 value claim is static-only until Session A.** Both the source
   chain and the LLP 0148 candidate's agreement are source-level evidence; no
   run has logged the real producer's operand values. This is acceptable
   because the gate fail-closes, but the chain should be treated as
   hypothesis-until-Session-A, not established fact.
3. **The two new self-check names are specified functionally, not as pinned
   strings** (Normative baseline; Required host/static fixtures). The
   unexpected-name rejection and identity binding limit drift, but pinning the
   strings at acceptance would remove ambiguity.
4. **Operation 28 is symbolic**
   (`exact_root_style(width=320, height=240)`) while other `SetStyle` rows carry
   full mask literals (Exact initial Ready allowlist). The gate should pin the
   full style bytes; the LLP 0148 review of operations 0–28 implies it already
   does.
5. **Minor disposition ambiguity:** the failure is attributed to operation 29
   only, yet the delta adds an operation 28 negative. Since operations 0–28
   passed the LLP 0148 review, the operation 28 entry evidently carried no
   conflicting numeric literal and the new negative is defense-in-depth; one
   sentence saying so would close the question.

## Strengths

- **The correction locus is right.** It fixes the reviewed normative literal
  rather than silently bending shared code, correctly noting that changing
  shared dimensions would leak into Interactive, adapter, renderer, and window
  behavior outside Ready-only authority (Summary; Normative baseline).
- **Internal coherence corroborates the fix:** the accepted-unchanged
  Interactive frame recomputes layout at 320×240; an initial 393×852 layout
  followed immediately by a 320×240 relayout with no resize operation would
  be incoherent, which supports reading LLP 0148's operation 29 as a copy
  error.
- **The disposition is a model of honest closure** — exact identities, exact
  verdict, exact non-actions, extinguished ceiling, no reuse.
- **Fail-closed throughout:** re-attestation before use, offline boundary
  proven by readback, exact-count/exact-order gate that refuses "29 or 30,"
  earliest-boundary stop discipline, bounded targeted teardown with no broad
  kill.
- **Acceptance discipline:** two independent model families, unqualified
  READY on one byte set, owner-only acceptance, status-only lifecycle change
  with a byte-pinned record.

## Recommended next step

Obtain the second independent model-family review of these exact bytes. If
both verdicts are unqualified READY, Charlie accepts with the status-only
change and byte-pinned acceptance record. As a hardening measure (not a
readiness condition), record the exact implementation diff against the three
pinned LLP 0148 frozen candidate identities before execution step 1, then
execute under the five-hour single-slot contract as written.

## Revised review outcome record — 2026-07-26

- **Family:** Claude (Anthropic)
- **Provider/runtime:** Claude Code CLI 2.1.220, model `claude-fable-5`,
  maximum effort, safe mode, all tools disabled, no session persistence;
  session `1f1eb96f-815f-4508-855e-8d55b429cbba`
- **Date:** 2026-07-26
- **Revision under review:** Working-tree Git blob
  `005ce39812f1c4d9447af4f75a6f600a7a1bf804`, SHA-256
  `d41c8d18b64c0ef0ceb44af5232c857def3d742eabdc013769b510a359a496b9`,
  20,265 bytes
- **Topology:** Single-target independent family re-review
- **Method:** Maximum-effort, tool-less binding review of only the exact LLP
  0149 Plan bytes supplied through standard input
- **Authorization:** Charlie Cheever explicitly requested independent review
  of the successor Ubuntu Exact pixel tranche
- **Prior-artifact exposure:** None; prior and concurrent reviews were withheld
- **Redaction:** Only the Plan bytes, their stated identities, and review
  instructions were supplied; repository files, credentials, unrelated
  working-tree state, and other reviews were withheld
- **Cost:** USD 1.426147 reported by the provider
- **Verdict:** **READY**
- **Preservation note:** Conversation compaction retained the result envelope,
  verdict, and findings summary but not the complete response prose. This
  section therefore records the attempt honestly but is not the binding
  verbatim review. The immediately following exact-byte replay supplies the
  preserved binding transcript.

### Retained result summary

Blocking findings: none.

Material non-blocking concerns:

1. The caller-viewport value proof remains static until Session A; the
   implementation reviewer should spot-check all eight source hops.
2. The predecessor blocker schema is novel in the run namespace; its committed
   closeout must be confirmed.
3. The inherited phrase “indices corrected for the 30-operation sequence”
   must not license any new fixture-index edits.
4. The post-acceptance implementation/review coordination ceiling should
   remain explicit in the ledger.

Strengths recorded by the provider included the correct specification fix,
honest LLP 0148 closeout, minimal Ready-only delta, no credit laundering,
unchanged execution boundaries, executable outcomes, and mandatory frozen
implementation review.

## Binding exact-byte replay — 2026-07-26

- **Family:** Claude (Anthropic)
- **Provider/runtime:** Claude Code CLI 2.1.220, model `claude-fable-5`,
  maximum effort, safe mode, all tools disabled, no session persistence;
  session `6192df7a-496f-4926-8f17-07a1963fff01`
- **Date:** 2026-07-26
- **Revision under review:** Working-tree Git blob
  `005ce39812f1c4d9447af4f75a6f600a7a1bf804`, SHA-256
  `d41c8d18b64c0ef0ceb44af5232c857def3d742eabdc013769b510a359a496b9`,
  20,265 bytes
- **Topology:** Single-target independent family re-review
- **Method:** Maximum-effort, tool-less binding review of only the exact LLP
  0149 Plan bytes supplied through standard input; required unqualified
  `READY` / `NOT READY` verdict
- **Authorization:** Charlie Cheever explicitly requested independent review
  of the successor Ubuntu Exact pixel tranche
- **Prior-artifact exposure:** None; prior and concurrent reviews were withheld
- **Redaction:** Only the Plan bytes, their stated identities, and review
  instructions were supplied; repository files, credentials, unrelated
  working-tree state, and other reviews were withheld
- **Cost:** USD 1.487114 reported by the provider
- **Verdict:** **READY**

### Verbatim review

VERDICT: READY

Reviewed identity (sender-stated, echoed per the Plan's acceptance boundary):
Git blob `005ce39812f1c4d9447af4f75a6f600a7a1bf804`, SHA-256
`d41c8d18b64c0ef0ceb44af5232c857def3d742eabdc013769b510a359a496b9`,
20,265 bytes, `llp/0149-exact-caller-viewport-ready-retry.plan.md`. I
reviewed only the supplied bytes; all cited blobs, hashes, and file contents
are treated as sender-stated.

## Blocking findings

None. All six audited surfaces are internally coherent and fail-closed as
written.

1. **Eight-hop caller-viewport argument:** The chain is complete from the
   caller constant (`WIDTH=320`, `HEIGHT=240` in Expose `main.rs`) through
   bootstrap encode/decode, the worker/live-root/counter/session mount chain,
   to the `commit_batch` write into root style and `ComputeLayout`. It is
   consistent with every 320 x 240 literal elsewhere in the Plan (operations
   28–29, Interactive operation 2, fixtures), explicitly disambiguates the
   393 x 852 `RootSelection::reference_viewport()` as a different launch path,
   and honestly concedes that LLP 0147's dynamic evidence proved operation
   count only. Crucially, the design does not rest on the static argument
   alone: the real Session A must emit the exact 320 x 240 frame or the run
   stops as a clean blocker, so a wrong static argument cannot produce false
   evidence.
2. **LLP 0148 closeout:** Terminal pre-execution Reproducible blocker under
   its accepted Outcome 2, with pinned Plan/acceptance/candidate identities, a
   dual-hashed static packet, a justified narrow blocker schema (avoiding a run
   across a known-invalid boundary), a 1.51-hour append-only ledger, explicit
   non-carryforward of the unused ceiling, and no reuse of any run slot, nonce,
   root, receipt, or marker.
3. **Ready-only delta:** Exactly three items, and the two adversarial fixture
   names — `reference-viewport-layout-as-ready` (operation 29) and
   `reference-viewport-root-style-as-ready` (operation 28) — appear
   byte-identically in both the delta and fixture sections with no semantic
   swap. The positive candidate's Ready bytes are frozen, and the operation-28
   negative is coherently justified as defense in depth against partial
   application of the rejected reference viewport.
4. **Frozen surfaces:** The two-operation Interactive frame,
   adapter/renderer/window/hit-testing, input dispatch, offline boundary and
   acquisition prohibitions, 159-package presenter closure and disposition
   recording, evidence schema (reused without semantic change), bounded
   targeted teardown with no broad kill, and the verbatim six-line non-credit
   block are all explicitly out of scope, with a catch-all stop clause for
   anything beyond the delta.
5. **Implementation re-review:** Mandatory, exact-hash-binding, compares the
   complete diff against the frozen LLP 0148 candidate identities (which are
   supplied with SHA-256s and sizes, so the baseline is verifiable), reruns the
   host/static gates, and requires unqualified READY strictly before commit,
   transfer, or remote mutation, with the artifact and diff identity recorded.
6. **Outcomes:** The three outcomes (round trip / reproducible blocker /
   ceiling stop) are exhaustive and mutually closing; hours are additive
   post-acceptance only, drafting and review are excluded, any result consumes
   the single execution slot and extinguishes unused hours, and the ledger is
   append-only.

## Material non-blocking concerns

- **The value-level viewport proof is entirely static and unverifiable here.**
  The only dynamic evidence to date is the operation count from LLP 0147. Hop
  4's method name, `mount_selection_with_snapback`, nominally evokes the
  selection path that owns the 393 x 852 reference viewport, and the Plan
  asserts rather than shows that the explicit bootstrap viewport wins on the
  external M2 path. The Session A gate makes the worst case a clean Outcome 2
  rather than laundered evidence, but the implementation re-reviewer should
  independently confirm the hop-4/hop-8 claims in source.
- **LLP 0148's acceptance record is pinned by Git blob only**
  (`9763fb11…`), without the SHA-256 and size given for the LLP 0147 and LLP
  0148 Plan blobs. Blob IDs are content-addressed, and LLP 0148 authority must
  be rejected by fixtures regardless, but the pinning depth is inconsistent
  with sibling identities.
- **"Indices corrected for the 30-operation sequence" is inherited phrasing.**
  Against the frozen LLP 0148 candidate — already built for 30 operations —
  the required index diff is zero. A literal-minded implementer could misread
  this as authorizing fixture-index edits. The exhaustive delta bound and the
  mandated full diff against the frozen 0148 identities control this, but the
  implementation reviewer should treat any index change as out-of-delta.
- **A failed implementation re-review has no explicitly mapped outcome.** The
  three outcomes are execution-framed. Precedent (LLP 0148 closing
  pre-execution under its Outcome 2 with a narrow schema) plus the "stops for a
  fresh decision" clause cover it, but one sentence stating that a failed
  re-review closes this Plan the same way would remove ambiguity.
- **The implementation re-review is a single reviewer with no model-family
  independence requirement,** unlike the two-family Plan review. Given the
  tiny, hash-bounded diff and that a single such review caught the LLP 0148
  defect, this is acceptable, but stating an independence requirement (and
  clarifying that "read-only" permits executing gates but not mutating the
  candidate) would tighten it.

## Strengths

- The Plan makes the structurally correct correction: it fixes the erroneous
  reviewed literal rather than silently bending the implementation to a wrong
  spec or the spec to an unreviewed implementation, and it documents candidly
  that the candidate matched the real producer while the accepted table did
  not.
- The delta is genuinely minimal and Ready-only, with frozen positive bytes,
  an enumerated must-not list covering runner control flow, evidence formats,
  claim fields, packages, isolation, and presentation, and a hard stop clause
  for anything further.
- The predecessor's exact failure mode is converted into permanent executable
  regression armor, including the non-obvious operation-28 root-style
  negative.
- Anti-laundering is layered and specific: verbatim non-credit fields, no
  ceiling carryforward, one execution slot, fresh exclusive
  `expose-llp0149-*` identities, `historical_input_only=true` on all
  predecessors, validator rejection of receipts naming the LLP 0148 corpus,
  and fixture rejection of LLP 0147/0148/wrong-successor authority or
  started/terminal disagreement.
- The execution pipeline is fail-closed end to end: dual-hashed pinned inputs
  with sizes, re-attestation before use, offline boundary proven by readback,
  `--locked --offline` build, exact 30-operation allowlist with header tuple
  and a thorough adversarial set (operation 22 protected against normalization,
  the 29-operation reconnect snapshot rejected, no "29 or 30" tolerance),
  bounded targeted teardown, and explicit non-claims against LLP 0143/0144
  credit.

## Recommended next step

Collect the second independent model-family review of these exact bytes. If it
also returns unqualified READY, Charlie may accept: apply the status-only
lifecycle change, write the byte-pinned acceptance record, implement and
freeze the three-file delta, and run the mandatory exact-hash implementation
re-review (bind candidate hashes, verify the complete diff against the frozen
LLP 0148 identities — flagging any change beyond the two negatives,
annotations, and enumerated plumbing — and rerun the host/static gates) before
any commit, transfer, or remote mutation, then execute within the five-hour
ceiling. When writing the acceptance record, consider dual-pinning the LLP
0148 acceptance-record identity and stating explicitly that a failed
implementation re-review closes this Plan under Outcome 2.
