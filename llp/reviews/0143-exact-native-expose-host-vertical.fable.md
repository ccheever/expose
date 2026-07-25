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
