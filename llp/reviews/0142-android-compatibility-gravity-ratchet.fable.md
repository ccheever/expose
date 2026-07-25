# Reviews of LLP 0142 — Claude (Fable) family

Review artifacts per LLP 0001 / llp-super-refine. Each round section preserves the received review verbatim; orchestrator notes appear outside the verbatim body.

## Round 1 — 2026-07-24

- **Family:** Claude (Anthropic)
- **Provider/runtime:** Fresh Claude Fable 5 subagent (workflow agent, model `claude-fable-5`, reasoning effort `max`), spawned via the Workflow tool from the Claude Code session orchestrating the `llp-super-refine` loop (workflow run `wf_21e8f601-da9`, label `fable-review:llp-0142-r1`; 24 tool calls, ~185k tokens, ~11.4 min)
- **Date:** 2026-07-24
- **Revision under review:** `llp/0142-android-compatibility-gravity-ratchet.rfc.md` at commit `69df52db77009f3715c05050a379bf05b5abdc47`, blob `9c3ada04b61f9c567e1c0a99ff53efc4921eb9d8` (rev 1: the entering draft with the single authorized `Draft` → `Review` status transition applied)
- **Topology:** single target, independent dual-family round (Fable + Codex), mutually blind
- **Capsule:** `git archive` of commit `69df52d` extracted to a read-only session directory, structurally excluding `llp/reviews/0142*` (none existed at export), run journal, and orchestrator notes; capsule content hash `b1f3c12572ab920cfc91653bb43e26bb08cf19dc8430d4ee7fc8dd41b8847bf4` (sha256 over sorted per-file sha256s)
- **Instructions:** shared round-1 instruction file, sha256 `107ff3856ee0325094df9266fe37462605a8f95bfd67270ea96af7b8e42863d7`
- **Redaction:** none — the reviewer read the full capsule locally; nothing left the machine
- **Blindness:** structural for this loop's artifacts (excluded from the capsule); confinement to the capsule directory is instruction-based and therefore self-attested
- **Method:** LLP 0001 standard review questions plus MATERIAL/altitude classification and a required binding READY / NOT READY verdict; the reviewer was not shown the round's other review

### Verbatim review

# LLP 0142 review — round 1 (blind)

**Target:** `llp/0142-android-compatibility-gravity-ratchet.rfc.md` (RFC, Status: Review; blob 9c3ada04, commit 69df52d)
**Reviewer basis:** full read of the target; full reads of LLP 0137, 0138, 0140, 0001; targeted reads of LLP 0059, 0089, 0104, 0118, 0133, 0002/0016/0039/0004/0011 statuses; repository checks of `dev`, `scripts/checks/`, `.github/workflows/check.yml`, the Cargo workspace, `product/**`, `tools/`, and `docs/current-state.md`.

## Overall judgment

This is a good proposal, and the right one to exist: LLP 0137 mandates exactly this document ("promoting this material to standing architecture requires that RFC under the LLP 0001 process"), and the RFC's core design choices are correct and in several places better than typical practice:

- The **two-ledger split** (hard-zero product contamination vs. a nonzero, honest device-debt vector) matches the project's real epistemics — "Passing the first does not imply the second or third" is the load-bearing honesty this corpus has repeatedly had to relearn.
- The **three-artifact proof** (reviewed policy / generated lock / scenario-tagged observations) closes a real gaming vector: "Keeping them separate prevents an incomplete test run from masquerading as a smaller dependency surface." Correct, and not obvious.
- The **typed vector partial order with "an incomparable change is growth"** is the right default; a scalar score would be gamed, as the Alternatives table says.
- The **content-addressed baseline chain** ("Git ancestry alone is not authority") matches the project's existing acceptance-pin practice and closes the missing-base-SHA hole.
- The **non-credit reconnaissance state** and the product/userspace/kernel/mainline **escape-level split** carry forward 0137's hard-won distinctions faithfully.
- The lifecycle-authority section (what Draft/Review/Accepted/Active each bind; `legacy-unbaselined` cannot seed a baseline) is unusually careful.

The factual spine checks out. Verified against the capsule: the 2026-08-26 carrier deadline ("due within the reset close-out (by the 2026-08-26 target Decision at the latest)" — LLP 0137); the claimed 0137 inventory (island manifest, non-vendor implementation, shared conformance, no-bypass broker, island-disabled build, exit records, eligibility ceilings, standing-RFC mandate — all present); "Reference: native-only for critical subsystems" (LLP 0089); LLP 0118's provenance classes and Draft status; the shrink-only precedent (`dev` line 192: "Corpus validation with a shrink-only known-failures baseline"); CI on `ubuntu-24.04` with `push: branches [main]` plus `pull_request`; and `product/**` containing no Android dependencies (one comment aside). The only overstatement I found is "runs on every push" — the workflow runs on pushes to `main` plus PRs (nit, folded into C8).

The concerns below are therefore about coherence and completeness of the ratchet's own machinery, not about the direction. Four are MATERIAL; all four have modest, local fixes.

## Concerns

### C1 — Acceptance criteria contradict the document's status and its own open questions
**Section:** Acceptance criteria; Open questions. **Severity: MATERIAL (coherence).**

The document says: "Before moving from `Draft` to `Review`, this RFC must have: 1. an exact initial Android-zone/portable-membership registry contract shared with LLP 0140; 2. v1 policy, lock, observation, exception, atom/comparator, evidence-lattice, aggregate-device, and baseline-chain schemas complete enough to review; 3. a path-free Tier 3 semantic-attestation floor and an owner/approval path for each growth class; 4. an obligation-by-obligation LLP 0137 transfer plan…; 5. a bounded first implementation Plan…; and 6. a full two-model-family review request…"

The document's status is `Review`, yet items 1–5 are unmet under either reading (artifacts in the repo, or content in the document):

- No registry, schema, or checker artifact exists anywhere in the capsule (searched; nothing outside the LLP text itself), and LLP 0140 confirms "**The membership artifact and cfg lint do not exist yet**."
- Item 1 is directly contradicted by Open question 1: "Which exact crates and non-Rust paths are Android-clean and portable at version 1…?"
- Item 3 is directly contradicted by Open question 2: "What exact path-free semantic projection should the stock-KMI tooling sign?"
- Item 4 is deferred by the document's own body ("The close-out must pin an obligation-by-obligation transfer. Until that atomic reconciliation exists, LLP 0137 remains governing") and Open question 5 leaves the absorb-or-not question open.
- Item 5's companion Plan is described only in future tense ("A bounded companion Plan must first land…").

So the RFC is in a state its own rules forbid, and a reader cannot tell whether these are Review-entry gates (violated), Accepted-entry gates (mislabeled), or Active-entry gates. LLP 0001 itself imposes no such pre-Review gate ("A draft moves to `Review` when it's ready for multi-model review"), so this bar is the RFC's own creation — and it then breaks it.

**Resolution:** Re-ladder the criteria explicitly: item 6 (and only it) is pre-Review; the transfer plan and reconciliation set are pre-Accepted (matching the existing "Before `Accepted`, LLP 0001 review artifacts… must be complete" paragraph); the registry, schemas, and attestation floor are pre-Active implementation prerequisites (the authority section already says "`Active` requires the registry, schemas, checker, baseline-chain validation, and escape test to be implemented" — the criteria should agree with it). Reconcile with Open questions 1/2/5 so criteria and open questions no longer assert opposite states. While doing so, consider descoping the v1 schema list (see the proportionality note below).

### C2 — Temporary growth records can be renewed forever, making the expiry ceremonial
**Section:** Ratchet semantics › Structural growth; Growth escalation. **Severity: MATERIAL (decision-quality; ratchet integrity).**

A growth record carries a "mandatory UTC expiration date and optional earlier expiration event," and "An expired record referenced by a non-retired policy fails CI." But nothing bounds re-issuance: when a record expires and the dependency is still wanted, issuing a fresh record with a later date costs exactly what the first one cost, so the expiry converts into a periodic paperwork refresh rather than a forcing function. The document itself implies renewability — permanent growth "does not carry a *renewable* temporary record" (emphasis mine) — while never bounding renewal for temporary growth. This is the "ceremonial policy" failure mode the Consequences section names as the top risk, sitting inside the headline mechanism ("it may not grow without an expiring growth record or an Accepted permanent-debt Decision").

**Resolution:** Add a renewal rule: e.g., at most one renewal per record (or a cumulative lifetime cap per stable identifier); any further extension requires either executing the record's own deletion test or escalating to the Accepted permanent-debt Decision; each renewal must state why the deletion test was not executed and is reported distinctly in the generated report (renewal count is a visible debt signal).

### C3 — The standing architecture drops 0137's rights-determination timing rule for new devices
**Section:** Substrate tiers; Three-artifact proof; Provenance, rights, and distribution. **Severity: MATERIAL (safety/legal).**

LLP 0137 (Accepted) establishes: "the owner-signed lawful-source and modified-environment determination is required from the **first Expose-controlled action** on any proprietary artifact — acquisition, extraction, static analysis, selection, packaging, Stage0 module loading, and execution alike," with only pre-Expose platform firmware exempt — and it had to add a painful retroactive-reconciliation rule for legacy evidence (the May composer review) precisely because that rule came late.

LLP 0142 generalizes admission but not this timing rule. It says "Any Tier 2–4 execution, including reconnaissance, requires Accepted per-device admission authority; static analysis alone does not," and its Static-candidate state requires a "resolved candidate closure" — which for any real device means acquiring and statically analyzing proprietary binaries — *before* any per-device authority exists. The Provenance section governs storage and publication ("repository records contain hashes, identities, clean protocol facts, and lawful extraction instructions") and says "a growth record never substitutes for execution or redistribution rights," but nowhere requires the owner-signed determination before first contact. "Any stricter Accepted per-device rule governs" cannot save this: at static-candidate time on a new device, no per-device rule exists yet — that is exactly the gap. The standing RFC, whose stated job is to "define the standing constraints and evidence any such Decision must use," thus re-opens for every future device the hole 0137 closed for Nothing, guaranteeing a repeat of the legacy-evidence retrofit.

**Resolution:** Add a standing floor generalizing Gate A-0: any Expose-controlled action on a proprietary artifact — acquisition, extraction, static analysis, closure resolution, packaging, loading, execution — requires the owner-signed lawful-source/modified-environment determination first; pre-Expose platform firmware is inventoried separately; evidence produced without it cannot seed a policy, lock, or observation and requires the 0137-style retrospective record or quarantine-and-reacquisition.

### C4 — The debt vector has no data-exposure dimension, though 0137 treats it as first-class
**Section:** Ledger B; Hard redlines; Runtime observations. **Severity: MATERIAL (safety/privacy completeness).**

Ledger B claims to be "The complete device-specific dependency and authority carried below the portable boundary," enumerated as twelve dimensions (artifacts, processes, IPC, properties/files, hardware authority, privilege, kernel coupling, resources, update coupling, policy ownership, migration, evidence/posture). None of them captures **what user or system content the dependency can observe through its sanctioned data plane**. LLP 0137 treats exactly this as first-class for the one admitted case: "The copy boundary makes final display pixels vendor-visible, so those pixels are **sensitive**," with the synthetic test-frame profile and a negative test "proving they never reach the vendor-visible buffer." A promoted resident display island under the standing rules would see every user's screen; a camera or audio island sees sensor content. That is a promotion-relevant, growth-relevant axis — and under the current vector it is invisible: a change that widens vendor-visible content classes without touching processes, files, or privileges would compare as "equal" and pass the ratchet. The generalized data-plane exception ("an explicitly scoped data-plane handle only when kernel enforcement proves it cannot become control-plane authority") makes this more pressing, since it deliberately legalizes content-bearing fast paths.

**Resolution:** Add a thirteenth dimension — data exposure: the declared classes of user/app/system content observable by the dependency (and retained where), with any widening classified as structural growth requiring at minimum the class-4 escalation row; and add a standing floor mirroring 0137's rule that expanding vendor-visible content classes on a promoted backend needs an Accepted per-device Decision plus a negative test that excluded content never reaches vendor-visible memory.

### C5 — The static checker has no required negative fixtures
**Section:** Static enforcement. **Severity: implementation-phase.**

Broker and runtime enforcement require negative tests ("broker negative tests prove forbidden operations are rejected"), but the eight-step static check has no analogous requirement. A silently broken zone/forbidden-surface/ratchet checker green-lights everything; the Stage0 precedent the RFC cites ships fixtures (`tools/stage0-check/tests`). **Resolution:** require checked-in known-bad fixtures (a deliberately contaminated crate/manifest, an expired record, a growth without record, a stale report) that the checker must fail, validated in the same CI run.

### C6 — "Exact, wildcard-free" needs a canonicalization story for runtime-variable identifiers
**Section:** Terminology (non-clean entries); Hard redlines item 6; Gravity policy. **Severity: implementation-phase.**

Real vendor stacks involve per-boot device minors, PID-bearing proc paths, allocation-numbered dma-buf/heap nodes, and instance-suffixed service names. "Sets are exact; globs and opaque passthrough are forbidden" is right as a posture, but v1 schemas must define typed, bounded parameterization (the atom/comparator machinery can carry it) or exactness is unachievable and pressure to wildcard returns. **Resolution:** name this explicitly as a schema requirement (fits Open question 3's neighborhood).

### C7 — The persistent-obligation table omits rows 0137 enumerates
**Section:** Authority and relationship to LLP 0137. **Severity: implementation-phase.**

0137's tombstone guard enumerates "tier eligibility/promotion ceilings, the Tier 3 contract, island isolation/no-bypass/conformance, update/security ownership, replacement/retirement gates, distribution/shipping/legal review, **provenance rules, terminology**, and any remaining dated close-out actions." The RFC's five-row table has no provenance or terminology rows (both are handled in body text, but the table is the artifact the close-out transfer will be checked against). **Resolution:** add the missing rows so the table is the complete obligation checklist it will be used as.

### C8 — Wording and precision nits
**Severity: implementation-phase.**
(a) "Both RFCs use this one registry" — LLP 0140 is a Principle, not an RFC; also name the shared artifact and its single owner explicitly so 0140's membership file and 0142's zone registry cannot fork. (b) "runs on every push and pull request" — the workflow triggers on pushes to `main` and on PRs; say "every update to `main` (pushes and pull requests)" as 0140 does. (c) Growth-record approval: the escalation rows "Growth record, security review" never say who may approve/perform them in a single-operator project — 0137 added a named second reader at its highest-risk record, and 0140's open question 11 raises the same issue; consider requiring a second reader or model review for growth records and stating it, or add it to Open questions.

## Suggestions beyond the concerns (non-blocking)

1. **Proportionality of v1.** Eight schema families, a twelve-dimension vector, and aggregate-device tooling is a lot of machinery for a program with one device, zero admitted islands, and a single operator mid-reset. The Implementation boundary's sequencing (registry + zero-contamination + escape test first; runtime qualification tooling only "before any promotion") is right — lean into it by explicitly permitting a minimal v1 (policy + lock + observation + baseline-chain schemas; defer evidence-lattice and aggregate-device until a second subsystem exists). This also shrinks the C1 fix.
2. **SBOM projection.** The packaged-closure lock is close to an SBOM plus linkage facts. Keep the canonical lock bespoke (canonicalization and comparators justify it), but *generate* an SPDX/CycloneDX projection from it — free tooling leverage for the license/corresponding-source obligations the Provenance section already carries.
3. **Trend view.** Since baselines form an immutable content-addressed chain, a per-dimension debt trend over time is nearly free and is the single most owner-legible artifact the report could add ("is gravity actually shrinking?").
4. **Schema evolution.** Define now that a schema version bump must ship a deterministic translator proving envelope equivalence, else the bump itself is growth — otherwise the first schema revision makes every policy "incomparable" and forces a fleet of growth records (or, worse, a norm of hand-waving comparability).
5. **Composition-root zone.** Ledger A forbids Android-clean code from depending on "a target-specific adapter or island package," and non-clean entries must be "leafward in the dependency graph" — but some target image root must link the adapter, and the current zone taxonomy (clean / adapter-broker / vendor-island / kernel-firmware, with adapter defined as "code implementing an Expose backend contract") has no home for it. One sentence assigning composition roots/image assembly a zone (or widening adapter-broker) prevents the first real image build from failing the closed-world check ("unknown, multiply classified, or unowned entries fail").
6. **Evidence age.** "Maximum supported age" exists for update coupling, and the report shows "last escape and conformance evidence" — but no maximum age for physical escape/conformance evidence is defined anywhere. Consider a posture-scaled staleness bound (or add it to Open questions).

## Key open questions to add

To the existing six: renewal policy for growth records (C2); the standing rights-determination floor's exact scope (C3); the data-exposure dimension's class vocabulary (C4); zone of composition roots (suggestion 5); schema-migration comparability (suggestion 4); who approves growth records under single-operator governance (C8c).

## Verdict rationale

The direction is right, the factual spine is accurate, and the design core (two ledgers, three artifacts, typed partial order, content-addressed chain, escape levels, honest permanence) should survive revision essentially intact. But C1 leaves the document in a state its own rules forbid, and C2–C4 are unresolved defects in the ratchet's central guarantees (non-regression, rights hygiene, and debt completeness respectively). Each has a bounded, local fix; none requires rethinking the architecture.

VERDICT: NOT READY


## Round 2 — 2026-07-24 (delta round)

- **Provider/runtime:** Fresh Claude Fable 5 subagent (workflow agent, model `claude-fable-5`, reasoning effort `max`), fresh context, no memory of round 1; run identifiers recorded on receipt
- **Revision under review:** `llp/0142-android-compatibility-gravity-ratchet.rfc.md` at commit `93b51afd` (rev 2), blob `cfc1f9c17cf2447deb8e6146d09941c6e0fadb97`
- **Topology:** single target, independent dual-family delta round (Fable + Codex), mutually blind
- **Delta protocol:** instructions enumerate the complete rev1→rev2 unified diff and require every concern classified IN-DELTA vs PRE-EXISTING; convergence per the LLP 0010 §2 addendum if no family reports a MATERIAL concern in pre-existing text
- **Capsule:** `git archive` of commit `93b51af` extracted to a read-only session directory, structurally excluding this target's review artifacts, run journal, and orchestrator notes; capsule content hash `97acee0c39cbe82701175b1f562fa4d0b807235b4cdf8af7f02859171f5ba5b2` (sha256 over sorted per-file sha256s)
- **Instructions:** shared round-2 instruction file (delta enumerated inline), sha256 `6989a323e150678859a7fd58b7b984dac2bdc1623ff6ccce78c61f183428059f`
- **Blindness:** structural for this loop's artifacts (excluded from the capsule); confinement to the capsule directory is instruction-based and therefore self-attested; the reviewer was told which concern areas round 1 raised (in the delta framing) but shown neither round-1 review
- **Reviser:** the orchestrating session produced rev 2 and does not review it

### Verbatim review

*(pending — written verbatim on receipt)*
