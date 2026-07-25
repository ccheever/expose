# Review of LLP 0143 — Claude (Anthropic) family

Review artifact per LLP 0001. The review body below is preserved verbatim.

## Binding review — 2026-07-25

- **Family:** Claude (Anthropic)
- **Provider/runtime:** Claude Code CLI 2.1.220, model `claude-fable-5`, maximum effort, safe mode, all tools disabled, no session persistence; session `d2507e61-31ab-40a2-855d-625261334b68`
- **Date:** 2026-07-25
- **Revision under review:** Working-tree Git blob `c2294d7b3b6716ccaa6ff4490d063ed2a1a4e150`, SHA-256 `549c3ef2cbd4adfb8f67a934fe9884c015b6854f62108c351d584874757a40c3`
- **Topology:** Single-target independent family review; prior review artifacts withheld
- **Method:** Maximum-effort, tool-less binding review of only the exact LLP 0143 document supplied through standard input; required READY / NOT READY verdict
- **Authorization:** Charlie Cheever explicitly authorized sending this exact blob to Claude/Fable for review
- **Redaction:** The reviewer received only the authorized Draft and review instructions; repository files, prior reviews, and local secrets were not supplied
- **Verdict:** **NOT READY** — four material concerns, no blocking concern

### Verbatim review

# Independent Review — LLP 0143

**Review target:** LLP 0143 Git blob `c2294d7b3b6716ccaa6ff4490d063ed2a1a4e150`; SHA-256 `549c3ef2cbd4adfb8f67a934fe9884c015b6854f62108c351d584874757a40c3`.

**Binding verdict: NOT READY** — no blocking defects, but four material concerns are unresolved in these exact bytes. All four are small text amendments requiring an r3 Draft blob under the Plan's own amendment rule; none requires architectural, scope, or safety-posture change.

## Overall assessment

This is a disciplined, internally rigorous draft. The fail-closed pipeline is coherent from source admission through teardown, the evidence-class separation is sound, the scope is tightly bounded, and the source admissions are unusually honest. The material defects are all in the seams: an ambiguity about whether the r2 premise (upstream precondition satisfied) is actually evidenced in-document, an outcome taxonomy that cannot record one plausible end state, one acceptance criterion that is not falsifiable as written, and underdetermined out-of-plan authorizations sitting inside a hard 40-hour clock.

## Strengths

- **Acceptance governance** (preamble; §Hermetic integration build): exact-blob acceptance, prohibition on skipping to `Active`, and the rule that any substantive change requires a fresh reviewed blob are mutually consistent and stated twice without drift.
- **Source admission honesty** (§Fixed Exact input): the Plan discloses that the pinned commit is local-only and that the ordinary checkout is dirty, declares that checkout non-creditable, requires a pristine detached worktree, and forbids silent fetching. It also correctly demotes the file-hash table to a review aid rather than a substitute for full-tree binding.
- **Fail-closed design** (§Fail-closed transaction): the replay-into-fresh-kernel strategy is honestly derived from a stated constraint (Exact `Kernel` non-cloneable, per-frame transaction guarantee), atomic dual-projection publication is enforced in both directions, and pre- versus post-visibility failure handling is distinguished correctly.
- **Evidence credibility** (§Evidence classes; §Verification and artifacts): `RecordedNonCredit` versus `PinnedRealProducerHostCredit` is a clean separation; the receipt definition in the Summary explicitly rejects "newer payload = receipt" and disclaims Snapback receipts; post-build re-attestation before credit closes the mutate-during-build gap.
- **Supply-chain posture** (§Hermetic integration build): offline content-addressed closure, canonical manifest format, ambient-environment allowlist that fails closed, Taffy patch-authority identity check, and the rule that the credited command never generates the lock are all consistent.
- **Scope discipline** (§Authority; §Admitted vertical; §Non-goals): narrow allowlist, the no-silent-presentation-loss rule with a blocker fallback, and the host/deployment-target conflation guard are well drawn.
- **Effort accounting** (§Work plan and ceiling): concurrency-aware person-hour definition and separation of pre-acceptance review effort from the implementation budget.

## Concerns

**MATERIAL 1 — Satisfaction of the six conformance behaviors is asserted but not evidenced in-document** (§Satisfied Exact-side work package). The section header claims satisfaction and the opening asserts "the pinned public boundary provides these required semantics," yet the six minimum conformance tests are stated normatively ("must prove"), and the only cited test evidence is the aggregate 325-test run, never tied to items 1–6. Since the entire r2 premise is that the upstream blocker is removed, this ambiguity invites dispute at Day 1. *Resolution:* r3 states affirmatively that named tests covering each of the six behaviors exist and passed at commit `fc8775a9a5abed8cbcb9a64b2d4803f8cfe8ff4f` (ideally naming them), and makes Day 1's host-boundary confirmation re-verify their presence and pass. Whether the tests actually exist is a source-verification claim; the ambiguity itself is a document defect.

**MATERIAL 2 — Outcome taxonomy cannot record timebox exhaustion without a technical blocker** (§Outcomes; interacts with the large corpus in §Required fixtures). If the 40-hour ceiling is reached with the round trip passing but named requirements (for example, part of the negative suite) unimplemented, Outcome 1 is unearned and Outcome 2 — defined as a verifier "that stops at one earliest named boundary, with exact observed and expected values" — has no failing boundary to name. Yet "exactly one outcome is recorded" is mandatory. Given the breadth of the required negative corpus against five person-days, this state is plausible. *Resolution:* extend Outcome 2 to cover ceiling exhaustion by recording the earliest unmet named requirement and its completion state, or add an explicit mapping rule for this case.

**MATERIAL 3 — The window-path acceptance criterion is not falsifiable as written** (§Required fixtures positive 5; §Outcomes; §Evidence classes). Fixture 5 requires running "the same admitted scene and input path through `backend-window`," Outcome 1 requires only "window build/path," and §Evidence classes says an attended window observation is not a substitute for the automated proof. It is undetermined whether the single unattended credited command must actually execute `backend-window` (potentially infeasible on a headless Ubuntu host) or merely build it and demonstrate shared code path. *Resolution:* define exactly what backend-window evidence is required per host condition (offscreen or virtual-display execution where supported, otherwise build plus shared-path coverage with an explicitly recorded downgrade), and use one term consistently across the three sections.

**MATERIAL 4 — Out-of-plan authorizations and the Ubuntu requirement are underdetermined** (§Fixed Exact input handoff paragraph; §Hermetic integration build closure acquisition; §Work plan Day 5; §Outcomes). The closure acquisition is "a separate, explicitly authorized network-capable acquisition command" and the cross-host source handoff is "separately authorized" — but the Plan does not say who grants either authorization or whether Plan acceptance itself does, and it does not say whether Outcome 1 requires the Ubuntu run that Day 5 schedules. Inside a hard 40-hour clock, this ambiguity risks either an unauthorized network action or a stall. *Resolution:* state who authorizes each step and when relative to the clock start (including whether integration-lock generation is part of the authorized acquisition step), and state Outcome 1's host requirement explicitly (for example: either host suffices; the Ubuntu run is contingent on the handoff and recorded as additional evidence).

**MINOR concerns** (each resolvable with one or two sentences in r3):
- The expected closure identity (SHA-256 of the canonical manifest JSON) has no stated pinned home; record it in the checked-in input lock. Defense-in-depth only, since registry content is already bound by the checked-in lock's checksums.
- `cargo metadata` output embeds absolute paths; specify the normalization that makes the "canonical resolved-graph digest" reproducible across checkouts and hosts.
- Golden-hash determinism scope is unstated: say whether goldens are per host/target-recorded or claimed host-independent.
- The fail-closed transaction is written for one session; state explicitly that it executes independently per fresh session (pointer and semantic) within the one credited command.
- Summary point 4's "targets that identity" should clarify that each fresh session binds to its own freshly issued handler identity.
- State the fail-closed behavior if the bounded replay history bound is exceeded (trivial for this vertical, but the rule should exist).
- State the provenance requirement for "checked recorded protocol fixtures" (recorded from a pinned real-producer run and content-hashed) so the `RecordedNonCredit` corpus is itself admitted.

## Suggestions

- Have the evidence manifest include child-process supervision facts (pid, wait/exit result, transport handshake identity) as the machine-checkable basis for "refuses PASS unless the real external producer participated."
- Pre-rank the negative corpus (protocol, receipt, and atomicity negatives first; provenance-injection negatives second) so that if the ceiling is hit, the omissions land on the least critical cases; this pairs with the MATERIAL 2 fix.
- Naming the six upstream conformance tests in r3 would make Day 1's confirmation mechanical rather than interpretive.

## Open questions

1. Do named upstream tests at the pin cover conformance items 1–6 — in particular item 3 (delayed acceptance without cumulative acknowledgement) and item 5 (child-gone proof on a dropped session)? (Requires source verification.)
2. Is the Expose headless backend's text rasterization host-independent, or are goldens per-host?
3. Does Outcome 1 require the Ubuntu run at all if the source handoff is not authorized within the timebox?
4. When `accept_projection()` emits no frame, on what event does Exact emit the deferred cumulative acknowledgement, and does the pin's behavior match step 5's "acknowledge only after acceptance"? (Requires source verification; the Plan text itself is coherent.)

**Claims requiring source verification rather than document defects:** the existence and API surface of commit `fc8775a9a5abed8cbcb9a64b2d4803f8cfe8ff4f`; the 325-test, clippy, fmt, and `git diff --check` results; the `run_external_root()` wrapper claim; every file, artifact, tuple, and Taffy vendor-tree hash; the LLP 0138 addendum content and LLP 0141 Active status; and the self-reported local-only/dirty-checkout state.

## Final verdict

**NOT READY** (binding). No blocking concerns; MATERIAL 1–4 must be resolved in a new reviewed Draft blob with fresh owner acceptance, per the Plan's own amendment rule. This review does not itself accept or change the Plan. Target reviewed: LLP 0143 Git blob `c2294d7b3b6716ccaa6ff4490d063ed2a1a4e150`; SHA-256 `549c3ef2cbd4adfb8f67a934fe9884c015b6854f62108c351d584874757a40c3`.

## r5 binding review — 2026-07-25

- **Family:** Claude (Anthropic)
- **Provider/runtime:** Claude Code CLI 2.1.220, model `claude-fable-5`, maximum effort, safe mode, all tools disabled, no session persistence; session `228bca85-54ad-4d11-a3ed-abc75f17c1db`
- **Date:** 2026-07-25
- **Revision under review:** Committed Git blob `c0417a5ddb810bebbb71c2f82393273fde3f7535`, SHA-256 `a81021127f15ef5c48939b872fbe6c8e1618790296237ba71be528c29283798c`
- **Topology:** Single-target independent family review; prior review artifacts withheld
- **Method:** Maximum-effort, tool-less binding review of only the exact LLP 0143 document supplied through standard input; required READY / NOT READY verdict
- **Authorization:** Charlie Cheever explicitly authorized sending this exact blob to Claude/Fable for review
- **Redaction:** The reviewer received only the authorized Draft and review instructions; repository files, prior reviews, and local secrets were not supplied
- **Verdict:** **READY**

### Verbatim review

# Independent Review — LLP 0143 Draft (r5), "Exact Native Expose Host Vertical"

## Target identity

- Reviewed artifact: the exact document supplied on standard input, presented as LLP 0143, Type Plan, Status Draft, dated/revised 2026-07-25 (r5).
- Stated target identity: Git blob `c0417a5ddb810bebbb71c2f82393273fde3f7535`, SHA-256 `a81021127f15ef5c48939b872fbe6c8e1618790296237ba71be528c29283798c`.
- I cannot mechanically confirm that the stdin bytes equal that blob/digest. This verdict binds only to the reviewed bytes; the owner's acceptance tooling must hash the actual file and compare to the stated identity before recording acceptance.

## Verdict

**READY** — safe and sufficiently specified for the repository owner to consider accepting as a bounded implementation Plan. This is a review verdict only; I do not and cannot accept on the owner's behalf, and the Plan itself correctly requires explicit owner acceptance of the exact pre-acceptance blob.

Standard applied: every audited dimension (lifecycle authority, authorizations, integration-input approval, dependency/toolchain byte closure, deny-by-default admission, public-API assumptions, protocol accounting, atomicity, receipts, teardown, evidence classes, fixtures, host claims, timebox, terminal outcomes) is either fully specified or fails closed into a named, bounded terminal outcome. The residual issues below affect the *reachability of Outcome 1* and minor interpretive details, not safety or boundedness.

## Blocking concerns

None found. No audited dimension permits unbounded work, silent scope growth, evidence fabrication, network/device action without named authorization, or acceptance-by-implication.

## Material nonblocking concerns (with resolutions)

1. **Outcome 1 may be structurally unreachable on the macOS leg.** Goldens "must match … on macOS and the admitted Ubuntu host," and every credited run requires the deny-by-default read/execute wrapper per admitted host. Complete deny-by-default enforcement *and observation* on macOS is genuinely hard (hardened system toolchain binaries, SIP, entitlement-gated EndpointSecurity), and cross-architecture bit-identical RGBA8 (likely aarch64 macOS vs x86_64 Linux) depends on the pinned rasterizer avoiding platform `libm`. The Plan correctly routes both failures to Outcome 2, but the owner should accept knowing the success outcome may be foreclosed by instrumentation or determinism limits rather than product defects. *Resolution:* owner decides pre-acceptance whether that risk is an acceptable use of the 40 hours; if not, request an r6 that scopes golden cross-host verification to enforceable admitted hosts (any relaxation requires a new Draft blob). If macOS credit is sought, its native-toolchain manifest must appear in the owner-approved integration-input record.

2. **Some named frame-level negatives may be unforgeable via the public API.** Authenticated wrong-orderly-Close schema/payload (and live-transport duplicate/out-of-order) frames require MAC/serialization authority the Plan rightly forbids Expose to copy, and the Plan itself concedes the pin's wrong-Close branches lack direct named upstream coverage. *Resolution:* on Day 1, bind each named frame-level negative to exactly one injection layer — (a) host decode/validation entry with recorded/perturbed payloads, (b) misbehaving worker executable for framing/EOF/exit/hang cases, (c) named upstream `streaming_` tests for authenticated identity/order cases — and, if wrong-Close cases remain unsynthesizable, record Outcome 2 at the supported decoded-host-API/source-admission boundary rather than weakening the reuse boundary.

3. **Wrapper scope and pseudo-device definition are underspecified.** The text places the wrapper around the credited *build*; the verification command also checks admitted read/execute sets, and fixture execution (worker spawn, font asset, MAC-key entropy) plausibly belongs inside. "Byte-free kernel/pseudo-device interactions" is ambiguous for entropy sources (`getrandom`/`/dev/urandom` are byte-bearing). *Resolution:* enclose the entire credited transaction, publish the fixed device/syscall allowlist (including entropy) in evidence, and map a wrapper-incapable host consistently to one named Outcome 2 boundary (build/link or source/admission).

4. **`INTEGRATION_INPUTS_AWAITING_OWNER` has no decision bound.** The two initial grants have a 2026-07-29 deadline, but the mid-plan integration-input approval can pend indefinitely. *Resolution:* the approval request should carry a decision-by date; non-approval closes via the already-specified source/admission Outcome 2.

5. **Grant scope for toolchain bytes.** If an admitted host lacks Rust 1.93.1 or SDK/sysroot bytes, fetching them is network work not clearly inside the single authorized "dependency acquisition transaction … plus closure materialization." *Resolution:* the recorded grant should enumerate any per-host toolchain provisioning, or hosts must be provisioned before the clock starts and manifested as found.

6. **Calendar compression and input durability.** The grants deadline is four days after the document date; late acceptance auto-closes at Outcome 0 (safe, but the owner should decide promptly). The pinned Exact commit is local-only until an authorized hash-attested handoff/push; loss before transfer is an unrecoverable input failure. *Resolution:* prompt acceptance decision; execute the attested transfer early; any GitHub push must be named in the grant.

7. **Replay-overflow disposition is ambiguous.** Overflow is "fatal before publication" yet occurs while a prior generation is visible; the failure rule's two clauses ("before publication" preserves; "after a generation has become visible" removes) both plausibly apply. Both readings are fail-closed. *Resolution:* implement one reading (I recommend poison + remove, matching the post-visibility clause), encode it in the atomicity negatives, and record the interpretation in evidence.

8. **Outcome-1-in-40-hours feasibility.** The mandatory surface — supply-chain verifier, dual byte closures, admission wrapper, adapter, two backends, the full named negative corpus, and the attended proof — plausibly exceeds 40 person-hours unless substantial Expose infrastructure pre-exists. This is safe (deterministic ceiling accounting exists and Outcome 2 is a completed outcome), but the owner should accept with a calibrated expectation that a ceiling stop is the likelier completion.

## Strengths

- **Lifecycle discipline:** exact-blob acceptance, metadata-only Draft→Accepted, `Active` reserved, fresh Draft required for any substantive change; generic prior direction explicitly disclaimed as acceptance.
- **Authorization architecture:** two named operational grants outside Plan acceptance, ledger-first recording, a hard Outcome 0 deadline preventing indefinite WIP occupation, and fresh authorization for any network retry.
- **Two-stage integration-input approval** cleanly separates the one network-capable acquisition from compilation, with an exact-byte owner checkpoint and `INTEGRATION_INPUTS_AWAITING_OWNER` deny state.
- **Byte closure:** canonical-v1 dependency and native-toolchain closures with content-addressed identities, symlink/gitlink rules, Taffy vendor-tree identity enforcement, canonical path-free graph digest, and a no-learn-by-compiling admission rule.
- **Honest provenance accounting:** developer-aggregate results explicitly demoted to non-admission; the clean-archive publisher-test failure disclosed rather than hidden; credit scoped to named, reproduced test filters; Day 1 re-verification required.
- **Protocol accounting:** declared==decoded==materialized `ParsedOp` invariant with an honest Outcome 2 fallback and an explicit ban on reaching into the private dispatcher.
- **Atomicity design** that respects the non-cloneable kernel (bounded replay into a fresh private kernel, pinned 64-frame/8 MiB bound, no eviction), plus a precise receipt definition (cumulative-acknowledgement Interactive observation; "newer payload ≠ receipt") and no-immediate-frame acceptance semantics.
- **Session hygiene:** two fresh sessions for pointer vs semantic routes with no cross-session handler/token/replay reuse.
- **Evidence integrity:** `RecordedNonCredit` non-promotion, `PASS` refusal without a real producer, post-build re-attestation, deterministic ceiling/fixture ordering for Outcome 2, and strict host-claim hygiene (pinned `macos` deployment labels never conflated with actual host; Ubuntu evidence scoped to Expose-host only).
- **Comprehensive non-goals** and a clear, minimal reuse boundary between Exact and Expose authorities.

## Review limitations

- Stdin-only review: I could not verify the blob/SHA-256 binding of the supplied bytes, the existence or content of Exact commit `fc8775a9…`, any listed file/artifact hash, the claimed test results, the referenced LLPs (0001, 0005–0144, 0331–0334), the Ubuntu host qualification, or any standing grants.
- No code, repository, toolchain, or hash computation was executed; feasibility judgments (wrapper enforceability, cross-host determinism, hour estimates) are analytical, not empirical.
- I have not seen and do not speculate about prior review artifacts or earlier revisions (r1–r4); this review evaluates r5 as a standalone document.
- READY here means fit for owner acceptance consideration; it neither accepts the Plan, approves integration inputs, grants either operational authorization, nor asserts Outcome 1 is achievable.
