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

- **Provider/runtime:** Fresh Claude Fable 5 subagent (workflow agent, model `claude-fable-5`, reasoning effort `max`), fresh context, no memory of round 1 (workflow run `wf_4ad44c9e-fb1`, label `fable-review:llp-0142-r2`; 16 tool calls, ~163k tokens, ~11.4 min)
- **Revision under review:** `llp/0142-android-compatibility-gravity-ratchet.rfc.md` at commit `93b51afd` (rev 2), blob `cfc1f9c17cf2447deb8e6146d09941c6e0fadb97`
- **Topology:** single target, independent dual-family delta round (Fable + Codex), mutually blind
- **Delta protocol:** instructions enumerate the complete rev1→rev2 unified diff and require every concern classified IN-DELTA vs PRE-EXISTING; convergence per the LLP 0010 §2 addendum if no family reports a MATERIAL concern in pre-existing text
- **Capsule:** `git archive` of commit `93b51af` extracted to a read-only session directory, structurally excluding this target's review artifacts, run journal, and orchestrator notes; capsule content hash `97acee0c39cbe82701175b1f562fa4d0b807235b4cdf8af7f02859171f5ba5b2` (sha256 over sorted per-file sha256s)
- **Instructions:** shared round-2 instruction file (delta enumerated inline), sha256 `6989a323e150678859a7fd58b7b984dac2bdc1623ff6ccce78c61f183428059f`
- **Blindness:** structural for this loop's artifacts (excluded from the capsule); confinement to the capsule directory is instruction-based and therefore self-attested; the reviewer was told which concern areas round 1 raised (in the delta framing) but shown neither round-1 review
- **Reviser:** the orchestrating session produced rev 2 and does not review it

### Verbatim review

# LLP 0142 rev 2 — round 2 blind delta review

**Target:** `llp/0142-android-compatibility-gravity-ratchet.rfc.md`, rev 2 (blob `cfc1f9c17cf2447deb8e6146d09941c6e0fadb97`, commit 93b51af).
**Method:** full read of the target at rev 2; full or sectional reads of LLP 0001, 0089, 0118, 0137, 0138, 0140; repository reality checks against `dev`, `.github/workflows/check.yml`, `product/`, `tools/`, `scripts/`. All quotes verified against capsule files.

## Overall assessment

This remains a good proposal, and rev 2 is a substantial improvement. The core decisions — hard-zero product contamination as a separate ledger from vector-valued device debt, three mutually checking artifacts, content-addressed ratchet chains instead of Git ancestry, honest permanent-debt/demotion/retirement exits, and fail-closed gating of all new Tier 3 admission on an Accepted companion Spec — are sound, are consistent with LLP 0137's Accepted obligations, and answer LLP 0137's demand for a standing RFC without stealing its authority. Nothing in the delta is wrongheaded.

Factual claims the delta touches now check out against the repository, which was not fully true at rev 1:

- The Stage0 precedent is now described accurately. `dev` compares `tools/stage0-check/validate.py` output against `scripts/checks/stage0-recipe-baseline.txt`; only NEW entries fail, stale entries produce only `"note: baselined recipe(s) now passing (remove from baseline)"`, and nothing chains the baseline to a predecessor — so rev 2's "That gate's shrink-only property is policy guidance, not an enforced chain" is correct where rev 1 overclaimed.
- The CI-trigger narrowing is correct: `check.yml` declares `push: branches: [main]` and `pull_request:`, on `ubuntu-24.04`.
- The `host-analysis` examples are real and apt: `tools/usb-trace-oracle/scenario.sh` names `android.hardware.usb-service.qti` and captures "a stock Android USB HAL trace bundle", and `scripts/extract-nothing-phone-firmware.sh` exists. (`tools/stock-kmi-check` and `tools/stock-kmi-emergency-record` are further instances; the RFC's "for example" accommodates them.)
- `product/**` contains no Android dependency (one boundary comment only), supporting "Today all `product/**` code is Android-clean."
- The acceptance ladder's process claim is accurate: LLP 0001 says "A draft moves to `Review` when it's ready for multi-model review," nothing more.

## Round-1 area disposition

All ten round-1 MATERIAL areas are materially addressed in the diff:

1. **Acceptance-criteria ladder** — resolved (Review/Accepted/Active gates; residue C7).
2. **Growth-record renewal bounds and approval authority** — resolved in substance (90-day initial term, single renewal, second reader, predelegation; residues C4, C5).
3. **Pre-action rights-determination floor** — resolved; faithfully generalizes LLP 0137's Gate A-0 rule ("required from the **first Expose-controlled action** on any proprietary artifact"), including the separate inventory of pre-Expose platform firmware and the quarantine/retrospective path.
4. **Data-exposure debt dimension** — resolved (dimension 13, escalation row, open question 7), correctly generalizing 0137's sensitive-pixels negative test ("proving they never reach the vendor-visible buffer").
5. **Generic Tier 3 definition/floor** — resolved: the KMI/ABI-equivalence admission clause closes the Tier 3 drift against 0137's "GKI plus pinned stock-KMI" definition, the load-transaction floor tracks 0137's contract, and the fail-closed rule "until that Spec is Accepted, no device other than Nothing … may admit Tier 3 modules under this RFC" is the right containment for a floor that is deliberately not the complete contract.
6. **Android-aware host tooling zone** — addressed, but the fix introduces the one MATERIAL defect I find (C1).
7. **Reconnaissance containment floor** — resolved (residue C3).
8. **Initial-admission substance and fleet tripwires** — resolved (substantive admission Decision; compatibility groups "never emergent"; categorical tripwires per LLP 0089's Model 2/Model 3 boundary, which 0089 supports: Model 3 is "The Android environment becomes the default provider for major hardware services on many devices … a qualitatively different strategy"; residue C6).
9. **Evidence trust typing** — resolved; matches 0137's TCB table ("Artifact **consistency**, not adversarial integrity or authenticated boot") (residue C2 on the deferral clause).
10. **Retained-evidence privacy** — resolved (synthetic-content default, owner approval for real content, encrypted retention, privacy-classified manifest).

## Concerns

**C1 — Registry invariant now contradicts two entry kinds this revision introduces.**
Section: Terminology, "Android-contamination zone and portable-core membership". Severity: **MATERIAL**. Classification: **IN-DELTA** (the invariant sentence is rev-1 text, but the contradiction is created by the diff's additions).

The unchanged invariant reads: "Every non-clean entry is exact, wildcard-free, leafward in the dependency graph, tied to an Expose product contract, and pinned to Accepted admission authority." The diff makes `host-analysis` a non-clean zone ("`clean` by default, or explicitly `adapter-broker`, `vendor-island`, `kernel-firmware`, or `host-analysis`") while simultaneously stating that a host-analysis tool "exports no product contract" — directly contradicting "tied to an Expose product contract". It also has no per-device admission authority to pin: the RFC itself says "Any Tier 2–4 execution, including reconnaissance, requires Accepted per-device admission authority; static analysis alone does not," and no Accepted authority exists or is required for `tools/usb-trace-oracle`. The diff likewise makes an image composition root a non-clean entry ("target-specific code classified `adapter-broker`") that is by construction rootward — "the single owner of that image's non-clean edges" — contradicting "leafward in the dependency graph". This is not latent: the diff mandates immediate population ("the initial registry must classify the existing tools (for example `tools/usb-trace-oracle` and the firmware-extraction tooling)"), so the first registry either violates the invariant or fabricates a contract/authority for bench tools. The Proposed-architecture zone table also still enumerates only four zones and files "host tools" under Android-clean ("Android-clean code | No | Product behavior, host tools, and public contracts"), compounding the incoherence.
**Resolution:** scope the invariant to the target-facing debt zones (adapter-broker, vendor-island, kernel-firmware), and state the entry invariants for `host-analysis` (exact, no-edge-verified, pinned to this RFC's own authority) and for composition roots (single owner, no Android types/semantics, exempt from leafwardness) explicitly; add a `host-analysis` row to the zone table and qualify "host tools" in the Android-clean row.

**C2 — Deferral clause for companion-Spec schemas has an unanchored trigger and lumps two unlike schemas.**
Section: Acceptance criteria, Before `Active` item 2. Severity: implementation-phase. Classification: IN-DELTA.
"a minimal v1 MAY defer the evidence-lattice and aggregate-device schemas until a second subsystem or device exists" — "second" is unanchored (second admitted under this RFC? does 0137-governed Nothing count? do the six physical fleet devices count, making the clause vacuous?). The aggregate-device schema genuinely becomes needed at a second concurrent subsystem; the evidence lattice is needed at the *first* qualification, since qualification and the ratchet comparator already require it ("Evidence classes are typed by trust…"; "evidence strength an explicit finite lattice"). The binding qualification requirements prevent a real loophole (a lattice-less qualification cannot claim conformance), so this is a precision defect, not an unsound decision.
**Resolution:** split the triggers: aggregate-device deferred until a second concurrently admitted subsystem/policy on one device; evidence-lattice required before the first qualification that produces credited runtime observations, with a note that v1 may embed a fixed minimal lattice in the observation schema.

**C3 — The standing containment floor drops three items of the LLP 0137 profile it generalizes.**
Section: Runtime enforcement and observation. Severity: implementation-phase. Classification: IN-DELTA.
The new floor enumerates UID/GID, capability drop, `no_new_privs`, descriptor sanitization, mount/PID/network namespaces, seccomp, and cgroup budgets, but omits 0137's "the process non-dumpable with ptrace denied," "read-only mounts outside declared private state," and "a device-node and sysfs-path allowlist enforced by mount controls and the cgroup-v2 BPF device hook." 0137's stricter profile persists only for Nothing; a first reconnaissance on a new device would read this list as exhaustive. The broker-mediation rule and per-device admission Decisions partially cover the gap, so no defective decision — but the compression looks unintentional.
**Resolution:** add the three items, or mark the list a non-exhaustive minimum modeled on 0137's base profile.

**C4 — Renewal term of a growth record is uncapped.**
Section: Ratchet semantics, Structural growth. Severity: implementation-phase. Classification: IN-DELTA.
"a record's initial term is at most 90 days; one renewal is possible" bounds the initial term and the renewal count but not the renewal's own duration; a single renewal with a distant expiration defeats the bound the fix was meant to create.
**Resolution:** "one renewal of at most 90 days."

**C5 — Non-predelegated classes "escalate" to rows that are not Decision rows.**
Section: Ratchet semantics / Growth escalation. Severity: implementation-phase. Classification: IN-DELTA.
"A class that is not predelegated escalates to its escalation-table Decision row" — but the first three table rows prescribe growth-record-level authority, not a Decision, so a non-predelegated record-level class has no defined target as written.
**Resolution:** state that a class not predelegated in the admission Decision requires a revised Accepted per-device Decision (or an explicit named approver), regardless of its table row.

**C6 — Tripwire vocabulary is ambiguous where it must be mechanical.**
Section: Gravity policy, aggregate tripwires. Severity: implementation-phase. Classification: IN-DELTA.
"for the same critical subsystem across more than one supported device class": read as the defined `Supported` tier the tripwire is vacuous, because "Tier 4 remains outside Supported and Reference eligibility"; it must mean any shipped/supported device class. "Critical subsystem" is also undefined in this RFC (inherited usage from 0089/0137) yet is the predicate of a mandatory architecture-RFC trigger.
**Resolution:** replace "supported device class" with tier-neutral wording ("any device class in any distribution posture") and pin the critical-subsystem list or its authoritative source.

**C7 — Before-`Accepted` item 3 references an artifact that cannot exist at acceptance.**
Section: Acceptance criteria. Severity: implementation-phase. Classification: IN-DELTA.
"the owner/approval path for each growth class resolved (the predelegation and second-reader rules above, bound into the first admission Decision)" — no admission Decision exists at acceptance time (the RFC "grants no device, subsystem, execution, or distribution authority"), so the parenthetical is uncheckable as an acceptance gate.
**Resolution:** rephrase as "resolved in this RFC, with binding into every admission Decision required by the predelegation rule."

## Key open questions

The two added open questions (data-exposure class vocabulary; maximum evidence age per posture) are the right ones to open. Beyond the concerns above, the remaining decision-shaping questions are the ones the document already carries (notably OQ 5, whether the first Accepted revision fully absorbs 0137's persistent core), and C1's scoping question is the only one that must be answered in-document before acceptance.

## Verdict

Rev 2 resolves all ten round-1 areas in substance and its repository claims now verify. One coherence defect introduced by the delta remains (C1): the registry's categorical entry invariant contradicts the two new entry kinds the same revision creates and orders populated. It is cheap to fix but sits in the document's central mechanism, so it must be resolved before this revision can be READY. Binding to rev 2, blob `cfc1f9c17cf2447deb8e6146d09941c6e0fadb97`:

VERDICT: NOT READY


## Round 3 — 2026-07-25 (delta round)

- **Provider/runtime:** Fresh Claude Fable 5 subagent (workflow agent, model `claude-fable-5`, reasoning effort `max`), fresh context, no memory of earlier rounds; run identifiers recorded on receipt
- **Revision under review:** `llp/0142-android-compatibility-gravity-ratchet.rfc.md` at commit `0733c1d` (rev 3), blob `c3418ffa22dc1e7b29198d025e4cc2c47ae21aff`
- **Topology:** single target, independent dual-family delta round (Fable + Codex), mutually blind
- **Delta protocol:** instructions enumerate the complete rev2→rev3 unified diff and require every concern classified IN-DELTA vs PRE-EXISTING; both round-2 reviews found no PRE-EXISTING MATERIAL concern, so this round tests the rev-3 fixes and re-tests the whole under fresh eyes
- **Capsule:** `git archive` of commit `0733c1d` extracted to a read-only session directory, structurally excluding this target's review artifacts, run journal, and orchestrator notes; capsule content hash `17bdc3037e7a07055a87b52abd747afa2c67645b4c73d76ac572410d7a36432f` (sha256 over sorted per-file sha256s)
- **Instructions:** shared round-3 instruction file (delta enumerated inline), sha256 `fc3db01cff191bf9bffb5e8c45bf9bbcf9ad94ed66b9ba07cef9abe683713c7e`
- **Blindness:** structural for this loop's artifacts (excluded from the capsule); confinement to the capsule directory is instruction-based and therefore self-attested; the reviewer was told which concern areas round 2 raised (in the delta framing) but shown neither round-2 review
- **Reviser:** the orchestrating session produced rev 3 and does not review it

### Verbatim review

*(pending — written verbatim on receipt)*
