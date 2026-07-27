# Review of LLP 0151 — Claude (Anthropic) family

Review artifact per LLP 0001. Review prose is preserved verbatim. These
reviews are inputs, not acceptance; LLP 0151 records Charlie's direct
Decision.

## Round 1 — 2026-07-26

- **Provider/runtime:** Claude Code CLI 2.1.220, model `claude-fable-5`,
  maximum effort, safe mode, all tools disabled, no session persistence;
  session `d747513c-20bf-4513-83ea-8482783317c0`
- **Method:** Fresh, tool-less adversarial review of only the complete
  uncommitted LLP 0151 text transmitted through standard input
- **Target identity:** The first working revision was revised immediately
  after review; no separate pre-revision identity was frozen
- **Cost:** USD 1.128751 reported by the provider
- **Verdict:** **READY**

### Verbatim review

VERDICT: READY

All six requested checks pass on the substance. I found no blocking issues, three material clarifications that should be made in a revision, and a handful of minor edits. Check-by-check:

1. **Owner delegation without agent acceptance** — Pass. The Summary explicitly states the `Active` status records Charlie's decision rather than an agent accepting on the owner's behalf, and the semantic-approval section flatly bars agents from deciding an RFC, Spec, or Plan is `Accepted`, permitting only the mechanical status edit after an explicit owner decision in ordinary language.
2. **Recitation removed, machine provenance preserved** — Pass. The removal is scoped to the human role only, and the machine duties (freeze, compare, attest, record, fail closed) are reaffirmed twice: "remain in force" and "removes only the requirement that Charlie act as the human verifier of machine identities."
3. **No silent authority expansion** — Pass. Destructive, credential/secret/private-data, expense, public-commitment, physical-device, goal-change, and attended-evidence categories all appear in the stop boundary. The carve-outs that do exist (pushes to existing `main` branches, non-secret material to Codex/Claude/Fable, fleet builds) are explicit rather than silent, and the supersession paragraph expressly disclaims waiving findings, authorizing device mutation, expanding ceilings, or relaxing safety boundaries. The anti-loophole sentence ("does not convert unrelated, destructive, or high-consequence work into routine work") is well placed.
4. **Honest credited-pixel definition** — Pass, with the material gap in M1 below. The five conditions (physical display, Expose-owned init/service boundary, Exact content via DRM/KMS, Android-userspace exclusion, honest recording) are sound, and the substrate paragraph correctly distinguishes permitted kernel ancestry from forbidden Android userspace.
5. **Host evidence and substrate gates** — Pass. Ubuntu host runs are explicitly `DeveloperPixelProof` and "not on-device credit"; stock Android is oracle only; the LLP 0137/0142 stock-KMI, containment, and fail-closed gates are preserved in both the substrate paragraph and sequencing item 3; and the closing section explicitly declines to promote host pixels or declare the module closure audited.
6. **Internal coherence on precedence and ceilings** — Pass, with the ambiguity in M2 below. The Decision is prospective-only, forbids retro-editing the accepted bytes of 0143–0150, and scopes the supersession to owner-utterance-for-machine-identity clauses.

## Blocking findings

None.

## Material findings

**M1 — The operative Android-userspace exclusion is narrower than the headline.** The outcome statement says "without Android userspace in the pixel-production path," but credited condition 4's catch-all is limited to "other Android userspace compositor," and its verbs are "produces or composites." Non-compositor Android userspace components — a vendor gralloc/allocator service, or Android userspace HAL/driver libraries (EGL/Vulkan blobs, an HWC HAL used as a library) linked into or serving the credited process — are not clearly excluded. Condition 2 (Expose-owned init/service boundary) and condition 5 (honest limitations) substantially backstop this, which is why it is not blocking. **Edit:** broaden condition 4 to exclude any Android userspace process, service, or library from the credited pixel-production or composition path, or, if a vendor-library exception is intended, name it and require it recorded as a limitation under condition 5.

**M2 — Allowances coupled to superseded utterances are unresolved.** The supersession removes clauses requiring an owner utterance approving machine identities, while the same paragraph says the Decision does not "expand an accepted execution ceiling." If a prior clause in 0143–0150 tied an execution allowance to such an utterance (for example, one run per owner-approved digest), it is ambiguous whether that allowance now renews under standing authority or remains consumed with no way to satisfy its removed condition. **Edit:** add one sentence, for example: "Where a prior allowance for routine reversible work was conditioned on an owner identity-approval utterance, standing authority now supplies that condition; numeric ceilings and ceilings guarding high-consequence or physical actions remain binding until Charlie renews them semantically."

**M3 — "Mechanically revised Plan" is undefined.** The supersession covers owner re-approval of a "mechanically revised Plan," but without a definition a substantive revision could be mislabeled mechanical, brushing against the never-accept clause. **Edit:** define mechanical revision (status-line edits, insertion of recorded machine identities, formatting and cross-reference fixes) and state explicitly that any semantic revision to an Accepted Plan re-enters the semantic approval path.

## Minor findings

- The supersession enumerates LLPs 0143–0150, while the semantic-approval section states the no-recitation principle globally. If any earlier LLP contains an equivalent recitation clause, the two sections read differently; harmonize with "including but not limited to" or confirm the range is exhaustive.
- Sequencing item 2 is garbled: "use host/static Exact and Ubuntu evidence to make the eventual attended physical run validation rather than live authoring." Reword, for example: "…so that the attended physical run is validation rather than live authoring."
- "Primary Nothing Phone" is not identified. Cite the device guide or device identity that defines it so credited condition 1 is testable.
- There is no general provenance rule for future agent-recorded owner Decisions; this document asserts its own provenance, but the never-accept clause covers only RFCs, Specs, and Plans. Consider requiring future Decisions recorded by an agent to cite the owner instruction (date and channel).
- "Material" is undefined at two stop boundaries (new expense; device modification), and some nominally read-only device interactions (enabling ADB, authorizing keys) do mutate device state. The deference to the device guide covers the latter, but a conservative definition of "read-only" and an example threshold for "material" would reduce judgment calls.
- "Agents report these actions afterward" does not say where; naming the destination (for example, run records or the LLP 0016 key-decisions log) would make the reporting obligation auditable.

This is a review only; acceptance of the Decision remains with Charlie.

## Round 2 — 2026-07-26

- **Provider/runtime:** Claude Code CLI 2.1.220, model `claude-fable-5`,
  maximum effort, safe mode, all tools disabled, no session persistence;
  session `5ca65527-d401-421b-b5c3-1bcea65c90c5`
- **Method:** Fresh complete-text delta review after the three material
  findings and selected minor findings were repaired
- **Target identity:** The reviewed revision was followed only by the
  cross-reference and fail-closed wording repairs requested below; its
  intermediate identity was not separately frozen
- **Cost:** USD 0.793616 reported by the provider
- **Verdict:** **READY**

### Verbatim review

VERDICT: READY

## Repair verification

All four repairs requested by the prior review are present in this revision:

1. **Android userspace exclusion — repaired.** Credited-boundary item 4 now explicitly bars any Android userspace application, process, service, framework, runtime library, SurfaceFlinger, Hardware Composer service, or other Android userspace component from producing or compositing the credited pixels, and the kernel-substrate paragraph separately states that vendor firmware and admitted stock-KMI modules do not authorize Android userspace in the credited display path. Item 2 (Expose-owned Linux userspace including the init/service boundary controls the run) and item 3 (an Exact/Expose native process supplies content through Linux DRM/KMS) close most side channels. One wording residue remains (minor finding 1).
2. **Routine successor transactions — repaired.** The "Routine successor transaction binding" section states that standing authority does not reopen, extend, or create a second slot for a closed bounded Plan; it requires the closed Plan and its ledger to be recorded as historical input only, binds this Decision plus a named machine-reviewed execution profile plus the source commit actually run as the operative authority, requires re-attestation of every inherited input and gate, requires fresh roots/unit names/nonces/evidence/ledger, and closes only the named run. Numeric ceilings remain consumed or binding unless Charlie renews them semantically.
3. **Mechanical versus semantic revisions — repaired.** Mechanical is defined with an exhaustive "means only" list (a lifecycle-status edit after an explicit semantic decision, insertion of machine identities or results that do not alter the authorized operation, and non-semantic formatting/cross-reference/transcription repair). Any revision changing behavior, risk, scope, evidence credit, a ceiling, or a human stop boundary is semantic and must take the semantic decision path.
4. **N-CLEAR identity and attended-validation wording — repaired.** Item 1 pins credit to the physical display of the primary Nothing Phone, identified as the N-CLEAR Nothing Phone (4a) Pro lane defined by LLP 0126. The attended physical run is expressly validation rather than live authoring, remains a human checkpoint because it may require a flash, and an attended checkpoint authorizes only the described observation or interaction, never an unrelated physical mutation.

## Re-checks on standing authority

- **Accepting proposals:** prohibited. "An agent never decides that an RFC, Spec, or Plan is `Accepted` on Charlie's behalf," and this document's `Active` status is expressly the owner's own decision with a cited source instruction, not an agent acceptance.
- **Reopening consumed slots:** prohibited. No second slot exists under a closed Plan, ceilings stay consumed or binding absent semantic renewal by Charlie, and a successor transaction closes only its own run/profile.
- **Weakening machine provenance, safety, or evidence gates:** not permitted. Freeze, compare, attest, and fail-closed checks remain in force wherever a governing contract requires them; the supersession clause removes only the owner-utterance step and explicitly does not waive unresolved findings, change evidence claims, expand ceilings, or relax safety boundaries. The LLP 0137/0142 fail-closed gates are re-affirmed in sequencing item 3.
- **Physical-device mutation:** not authorized. Flashing or material modification sits behind the human stop boundary, prospective precedence explicitly does not authorize device mutation, the read-only observation carve-out remains subject to device-guide and safety constraints, and attended authorization does not transfer to unrelated mutations.

## Blocking findings

None.

## Material findings

None.

## Minor findings

1. **Verb-scope mismatch in the Android exclusion.** Item 4 excludes Android userspace from "producing or compositing" credited pixels, while the kernel-substrate paragraph uses the broader phrase "in the credited display path." A strict reader could argue an Android userspace helper that only configures the display (panel initialization, mode setting) falls outside item 4. Items 2 and 3 make that reading hard to sustain, but harmonizing item 4 to the display-path phrasing (or adding "or configuring") would eliminate the residue.
2. **LLP 0126 missing from Related.** It is the defining source for the credited device lane's identity but is not listed in the Related header. Add it.
3. **Decision type absent from the never-accept rule.** The rule enumerates RFC, Spec, and Plan. This document protects itself with an explicit source-authority citation (owner instruction, date, retained conversation); consider requiring that citation pattern for any future agent-recorded Decision so the type omission cannot be exploited.
4. **Undefined lineage terms.** "Named machine-reviewed execution profile" and "profile-specific roots" are not defined in this Decision and lean on the LLP 0147/0148 lineage; a one-line pointer to the defining LLP would make the successor rule self-contained.
5. **Slight understatement in the supersession summary.** The closing sentence ("It removes only the requirement that Charlie act as the human verifier of machine identities") also covers removal of owner re-utterance for mechanically revised Plans. Because "mechanical" is now strictly defined and requires a prior explicit semantic decision, this is a wording nit rather than a scope change.

## Round 3 — final exact revision — 2026-07-26

- **Provider/runtime:** Claude Code CLI 2.1.220, model `claude-fable-5`,
  maximum effort, safe mode, all tools disabled, no session persistence;
  session `924baddc-c6b9-4e94-bf24-c0a2d390faa0`
- **Method:** Fresh final complete-text review; the model had no tools and
  treated the sender-stated identity as provenance to be machine-verified
- **Revision under review:** Git blob
  `dfd35b634e975341a5e66ae1ea7bb15a81914e1c`, SHA-256
  `236071f4149d1f156293ccb3a81f77e609033ce6b046278b052237767133d858`,
  10,685 bytes
- **Cost:** USD 0.757410 reported by the provider
- **Verdict:** **READY**

### Verbatim review

VERDICT: READY

Prior READY residues verified closed in this revision: credited-boundary clause 4 now bars any Android userspace component from configuring, producing, or compositing the credited display path; LLP 0126 appears in the Related header and anchors the N-CLEAR lane in clause 1 of the credited pixel boundary; the semantic-approval section now requires every agent-recorded `Active` Decision to identify the retained owner instruction or other already-authoritative source it records; and the named machine-reviewed execution profile is defined as reviewer-frozen provenance for one class of routine transactions, explicitly not an LLP lifecycle status or an agent-created acceptance. Standing-authority scope, the human stop boundary, consumed-slot binding, exact-byte provenance (machine gates retained, historical bytes of LLPs 0143–0150 untouched, supersession limited to owner-utterance requirements for routine reversible work), physical-device stops, evidence-credit limits (host runs as DeveloperPixelProof only, stock Android as oracle only), and the Linux-driven Nothing Phone boundary all hold. No blocking or material findings remain.

Minor findings:

1. Byte identity is sender-attested only. This review was performed without tools on the transmitted text; the stated blob ID dfd35b63…, SHA-256 236071f4…, and 10,685-byte length were not independently recomputed here and should be confirmed by the normal machine provenance gate before freezing. Per this Decision's own doctrine this is a machine check, not an owner action.

2. Cross-reference gap in the Related header: the body cites Draft LLP 0144 in "What this Decision does not settle," and the supersession clause spans "LLPs 0143 through 0150," yet 0144 (and 0145–0146 within that range) are absent from Related. Repairing this is a non-semantic cross-reference fix under this Decision's own mechanical-revision definition, but note that any edit changes the frozen byte identity above.

3. Non-read-only but non-persistent device interactions (for example, transiently booting a test image without flashing) are excluded from standing authority only by inference: they are absent from the enumerated routine-work grant, fall outside the read-only-observation carve-out, and are caught by the operative attended-evidence-contract stop where one applies. The text holds fail-closed as written, but a future revision could explicitly name any non-read-only physical-device interaction as sitting at the human stop boundary absent an operative contract.
