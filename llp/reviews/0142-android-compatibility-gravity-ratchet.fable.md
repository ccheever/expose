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

- **Provider/runtime:** Fresh Claude Fable 5 subagent (workflow agent, model `claude-fable-5`, reasoning effort `max`), fresh context, no memory of earlier rounds (workflow run `wf_960f75a6-443`, label `fable-review:llp-0142-r3`; 21 tool calls, ~163k tokens, ~10.1 min)
- **Revision under review:** `llp/0142-android-compatibility-gravity-ratchet.rfc.md` at commit `0733c1d` (rev 3), blob `c3418ffa22dc1e7b29198d025e4cc2c47ae21aff`
- **Topology:** single target, independent dual-family delta round (Fable + Codex), mutually blind
- **Delta protocol:** instructions enumerate the complete rev2→rev3 unified diff and require every concern classified IN-DELTA vs PRE-EXISTING; both round-2 reviews found no PRE-EXISTING MATERIAL concern, so this round tests the rev-3 fixes and re-tests the whole under fresh eyes
- **Capsule:** `git archive` of commit `0733c1d` extracted to a read-only session directory, structurally excluding this target's review artifacts, run journal, and orchestrator notes; capsule content hash `17bdc3037e7a07055a87b52abd747afa2c67645b4c73d76ac572410d7a36432f` (sha256 over sorted per-file sha256s)
- **Instructions:** shared round-3 instruction file (delta enumerated inline), sha256 `fc3db01cff191bf9bffb5e8c45bf9bbcf9ad94ed66b9ba07cef9abe683713c7e`
- **Blindness:** structural for this loop's artifacts (excluded from the capsule); confinement to the capsule directory is instruction-based and therefore self-attested; the reviewer was told which concern areas round 2 raised (in the delta framing) but shown neither round-2 review
- **Reviser:** the orchestrating session produced rev 3 and does not review it

### Verbatim review

# LLP 0142 — Round 3 delta review (blind, family B)

**Target:** `llp/0142-android-compatibility-gravity-ratchet.rfc.md`, rev 3 — blob verified in the capsule as `c3418ffa22dc1e7b29198d025e4cc2c47ae21aff` (984 lines).
**Method:** full read of rev 3; full read of LLP 0001 and LLP 0140; LLP 0137 read in the sections the delta generalizes (base profile, Gate A-0 rights rule, legacy-evidence rule, Tier 3 contract, activation matrix); LLP 0138 (activation, Tier 3 precondition, workstreams, terminal-outcome table); LLP 0089 in full; repository reality checked in the capsule (`dev`, `.github/workflows/check.yml`, `product/`, `tools/`, `scripts/`).

## Verification of factual claims touched by the delta

- `./dev check` exists and implements the Stage0 shrink-only known-failures baseline (`dev` lines 192–218, `scripts/checks/stage0-recipe-baseline.txt`); `.github/workflows/check.yml` runs it `on: push: branches: [main]` and `pull_request` on `ubuntu-24.04`. The RFC's CI claims hold.
- The tools the initial registry must classify exist: `tools/usb-trace-oracle/`, firmware-extraction tooling (`scripts/extract-nothing-phone-firmware.sh`), and boot-image build scripts (`scripts/build-nothing-phone-boot-image.sh`, `scripts/build-*-boot-probe-image.sh`, `scripts/repack-nothing-phone-stock-*-image.sh`). Device-side stock-OS collectors also exist (`scripts/collect-nothing-phone-device-info.sh`, `scripts/capture-pixel-10a-stock-admission.sh` — adb-based), so the widened `analysis` scope ("host-side or executing on a bench device's stock OS") matches repository reality.
- "Today all `product/**` code is Android-clean" holds: the only match for "android" under `product/` is a boundary comment in `product/scene/src/backend.rs` ("Android/vendor details terminate below it"), which is not a dependency; the RFC itself says checks "classify ownership and semantics rather than keywords."

## Disposition of the ten round-2 MATERIAL areas

1. **Registry invariant vs tooling zones** — restructured: "Every non-clean entry is exact and wildcard-free. Entries in the debt zones (`adapter-broker`, `vendor-island`, `kernel-firmware`) are additionally leafward…, tied to an Expose product contract, and pinned to Accepted admission authority," with distinct pins for `analysis` (rights determinations + verified no-product-edge) and `target-assembly` (image manifest, single owner). The incoherence is fixed, but the fix leaves one load-bearing boundary unstated (C1 below).
2. **Tripwire decidability** — resolved. The critical-subsystem list is pinned ("display, input, telephony/modem, camera, audio, sensors, Wi-Fi/Bluetooth connectivity, location, and storage/crypto"), extend-only by the Spec; the default-provider test is operational ("shipped default configuration selects it"); the fleet unit is "device model"; "An ambiguous classification escalates as if the tripwire fired" makes the scheme fail-safe. Consistent with LLP 0089's Model-3 boundary ("The Android environment becomes the default provider for major hardware services on many devices").
3. **Schema-bump bypass** — resolved. "A schema version bump fails closed: it ships a total deterministic translator that preserves atom identity and comparability… or the chain cannot continue," and comparison-semantics migrations "requir[e] Accepted architecture-level authority… never authorizable by a temporary growth record."
4. **Evidence-lattice deferral** — resolved. "[T]he evidence-lattice schema is required before the first credited qualification under this RFC"; only the aggregate-device schema may be deferred, until before a second concurrently admitted subsystem/group/device, with 0137's unimported Nothing work expressly not counting (coherent with `legacy-unbaselined`).
5. **Retained-evidence capture/expiry** — resolved. Lawful/ethical basis and data-subject consent added atop owner approval; per-class retention ceilings, verified deletion, a declared retention floor for credited evidence, and "raw evidence that becomes irretrievable before that floor invalidates the qualification it supported" close the expiry-vs-credit gap coherently with the invalidation semantics ("blocks new packaging, release, promotion, and credited claims").
6. **Growth-record renewal/lifetime** — resolved. Renewal capped at 90 days, cumulative 180 days per debt (arithmetically consistent with 90+90); failed deletion test "forces the permanent-debt path, not another extension"; replacement records "inherit the oldest constituent record's clock," closing the laundering path in the conservative direction. Renewal-count reporting survives in §Generated report.
7. **Retrospective rights cure** — resolved and now matches LLP 0137's prospective rule: "Retrospective reconciliation exists only for evidence predating this rule's adoption… evidence produced after adoption without the gate stays unusable, and the material must be lawfully reacquired and reanalyzed."
8. **Signer identity / firmware exemption** — resolved. "[P]roject-owner-signed… or one signed by a rights/legal authority explicitly predelegated in an Accepted Decision"; the exemption narrows to LLP 0137's own test, "Only firmware demonstrably loaded before any Expose-controlled stage is exempt," replacing the looser "already resident on a stock device." Nothing's stricter owner-signed rule survives via "Any stricter Accepted per-device rule governs."
9. **Containment floor** — resolved. The floor now carries 0137's non-dumpable/ptrace-denied, read-only mounts, and device-node/sysfs allowlist via mount controls plus the cgroup-v2 BPF device hook, and the honest cap "This floor is a minimum modeled on LLP 0137's base profile, not an exhaustive profile" absorbs the remaining wording deltas (supplementary groups, all-threads seccomp sync) at the right altitude.
10. **Non-predelegated escalation** — resolved. "A class that is not predelegated requires a revised Accepted per-device Decision, regardless of its escalation-table row" removes the circularity; it cannot be read to weaken the redline row because §Hard redlines independently requires the superseding architecture RFC and forbids per-device waiver.
11. **Acceptance-criteria wording** — both fixed: criterion 3 no longer depends on a not-yet-existing first admission Decision ("resolved in this RFC… each future admission Decision binds its named authorities before taking effect"), and Before-Active item 1 names the renamed tooling zones.

## Concerns

**C1 — `target-assembly` entries are not barred from the target package closures they assemble, so Android-packaging-aware code could ship without any admission authority.**
Section: Terminology §Android-contamination zone and portable-core membership (and §Static enforcement item 4). Severity: **MATERIAL**. Classification: **IN-DELTA**.
The `analysis` zone carries an explicit shipping bar: "Product code may not depend on it, it may not enter any target package closure, and it exports no product contract." The parallel `target-assembly` paragraph has no such bar: "`target-assembly` covers image, boot, and packaging tooling that assembles Expose for a device: it may know Android packaging structures — boot images, partition layouts — as formats, is the single owner of its image's non-clean edges, and carries no Android runtime semantics into any product contract," and its entry pin is only "the image manifest it owns, with exactly one owner per image and no runtime semantics exported" — deliberately without the debt-zone pins ("tied to an Expose product contract, and pinned to Accepted admission authority"). Nothing else closes the gap: the closed-world check passes any manifest entry that "resolves to exactly one zone"; Ledger A binds only "every Android-clean member"; Ledger B covers admitted substrate backends; no hard redline covers Expose-owned boot-image/partition-format parsing; "no runtime semantics exported" restricts what enters product *contracts*, not where the code executes. Consequence: an on-device component that knows Android packaging structures (an updater/flasher is the realistic case) could be registered `target-assembly` and enter a shipped closure while every mechanically specified check passes — precisely the "quiet legalization" failure mode this RFC exists to prevent, and by the RFC's own standard ("Review alone does not ratchet") classification review is not the accepted backstop. In rev 2 this hole did not exist because composition roots were `adapter-broker` and therefore admission-authority-pinned. Resolution (small): state the closure rule explicitly — either "`target-assembly` tooling likewise may not itself enter any target package closure" (with on-device packaging-format needs routed through `adapter-broker` under an Expose contract and admission authority), or enumerate the admissible zones for target-closure entries as `clean` plus the three debt zones.

**C2 — "stock OS" in the analysis carve-out needs a boundary definition.**
Section: same. Severity: implementation-phase. Classification: IN-DELTA.
"Running a collector under the stock OS is not Tier 2–4 substrate execution" is the first carve-out from the tier taxonomy. On the natural reading an Expose-modified boot chain (e.g. an instrumented-stockcert-oracle-style run, which LLP 0137 treats as a conditioned `runtime_mutation` exception) is not "the stock OS," and the rights floor independently covers module loading/execution; but the registry/Spec should define "stock OS" as an unmodified boot chain so the carve-out cannot be stretched to cover Expose-controlled kernel-context vendor execution on future devices. No defective decision — the decision (stock-OS collectors are not substrate admission events, rights floor and bench-safety rules still bind) is sound and matches existing practice (LLP 0108/0122/0135-class collection).

**C3 — "shipped default configuration" vs "any distribution posture."**
Section: Gravity policy (tripwires). Severity: implementation-phase. Classification: IN-DELTA.
The tripwire counts device models "in any distribution posture," but the default-provider test keys on "shipped default configuration," which a development/research image arguably never has. The ambiguity-escalates rule backstops this conservatively, so no decision is defective; tighten to "the image's default configuration" in the Spec.

**C4 — replacement-record identity terms are judgment-valued.**
Section: Structural growth. Severity: implementation-phase. Classification: IN-DELTA.
"Replacement records that split, merge, or modestly expand substantially the same debt inherit the oldest constituent record's clock" — "modestly expand" and "substantially the same" are not machine-decidable. The direction is fail-safe (inheritance, plus the independent second reader), and any expansion is itself growth needing its own record; the companion Spec should define the debt-identity relation over normalized-delta digests.

**C5 — `analysis` entry pin lifecycle.**
Section: Terminology (registry invariants). Severity: implementation-phase. Classification: IN-DELTA.
An `analysis` entry "pins the provenance/rights determinations governing what it touches," but long-lived multi-device tools touch a changing artifact set; the registry contract should say when the pin updates (per artifact class, per use, or on change). Detail for the registry contract deliverable.

No unresolved MATERIAL concern was found in pre-existing text; the delta's remaining fixes are faithful to LLP 0137 where they generalize it, and the document's factual claims about the repository check out.

## Summary

Rev 3 convincingly closes nine of the ten round-2 areas and both acceptance-criteria defects, and the tripwire, rights-gate, and growth-lifetime rewrites are now decidable and fail-safe. The one remaining defect is inside the delta's central fix: the new `target-assembly` zone lacks the target-closure exclusion its sibling zone has, which reopens — through a different door — the unauthorized-shipping path the round-2 registry concern was about. It is a one-to-two-sentence fix, but until it lands the enforcement semantics admit Android-aware code into shipped images with no admission authority, which is material under this RFC's own standard.

VERDICT: NOT READY


## Loop close-out — 2026-07-25 (orchestrator record, not a review)

The default round budget (3/document) is exhausted. Terminal state per the
llp-super-refine bounds: **round-budget exhaustion with open MATERIAL
concerns**, escalated to the author.

- **Final verdicts bind to rev 3**: commit `0733c1d`, blob
  `c3418ffa22dc1e7b29198d025e4cc2c47ae21aff`. Both families: NOT READY.
- **No unreviewed later revision exists.** The working tree equals rev 3 at
  close-out.
- **Pre-existing text is clean by both families in both delta rounds**
  (rounds 2 and 3): every remaining MATERIAL concern is IN-DELTA — a defect
  in text this loop itself added. The entering document's architecture was
  endorsed by both families in every round.
- **Open MATERIAL queue** (merged, round 3): (1) target-assembly
  closure/authority bar and a home for probe builders that embed Android
  runtime semantics [Fable C1 + Codex C1]; (2) analysis-zone declared
  stock-runtime dependencies, mandatory bench-operation authority pin, and
  LLP 0132 reconciliation [Codex C2]; (3) supplementary-groups clear +
  all-thread seccomp in the containment floor [Codex C3]; (4) power/thermal
  (and GPU/USB disposition or a fail-closed residual category) in the
  critical-subsystem list [Codex C4]; (5) derivable debt-clock lineage
  identities [Codex C5]; (6) evidence floor/ceiling and claim-validity
  coupling [Codex C6]; (7) action-scoped firmware rights exemption
  [Codex C7].
- **Implementation-phase residue**: Fable r3 C2–C5; Codex r3 C8; tracked in
  `issues/20260725-llp-0142-super-refine-residue.md`.
- **Growth**: rev 3 is 984 lines vs 800 entering (+23%, slightly over the
  ~20% guidance; disclosed).
- **Proposed next step** (author's call): stay `Review` and authorize one
  further revision plus a fourth dual-family delta round (recommended — the
  queue is bounded and mostly mechanical); or stay `Review` and fold the
  queue into pre-acceptance work; or revert to `Draft`.

## Round 4 — 2026-07-25 (delta round, author-authorized beyond default budget)

- **Authorization:** the author reviewed the round-3 terminal escalation and directed the loop to continue ("do another round or two on it and see if it converges"), authorizing up to two further rounds.
- **Provider/runtime:** Fresh Claude Fable 5 subagent (workflow agent, model `claude-fable-5`, reasoning effort `max`), fresh context, no memory of earlier rounds (workflow run `wf_a26fccab-cb1`, label `fable-review:llp-0142-r4`; 54 tool calls, ~373k tokens, ~31 min)
- **Revision under review:** `llp/0142-android-compatibility-gravity-ratchet.rfc.md` at commit `cf66f2c` (rev 4), blob `205394964477971d252b7800bb7959f085ac2352`
- **Topology:** single target, independent dual-family delta round (Fable + Codex), mutually blind
- **Delta protocol:** instructions enumerate the complete rev3→rev4 unified diff and require every concern classified IN-DELTA vs PRE-EXISTING
- **Capsule:** `git archive` of commit `cf66f2c` extracted to a read-only session directory, structurally excluding this target's review artifacts and the loop's tracking ticket (`issues/20260725-llp-0142-super-refine-residue.md`); capsule content hash `5eaf46cc9ca61ba1b7fd06716c332baab2d16ef754ae6d611d4e72cca1e85950` (sha256 over sorted per-file sha256s)
- **Instructions:** shared round-4 instruction file (delta enumerated inline), sha256 `54bf65e3d54e1a08804b9381a7fe3f7a16885ff991eb5f5dd7ac713625de256f`
- **Blindness:** structural for this loop's artifacts (excluded from the capsule); confinement to the capsule directory is instruction-based and therefore self-attested; the reviewer was told which concern areas round 3 raised (in the delta framing) but shown neither round-3 review
- **Reviser:** the orchestrating session produced rev 4 and does not review it

### Verbatim review

# Blind delta review — LLP 0142 (rev 4, blob 2053949…), round 4

**Reviewer scope.** I read `llp/0142-android-compatibility-gravity-ratchet.rfc.md` in full at rev 4 inside the pinned capsule; LLP 0001, 0137, 0138, 0140 in full; LLP 0132 in full; LLP 0089, 0059, 0104, 0116, 0114, 0109, 0099, 0118, 0126, 0130, 0131, 0134 as needed for status and factual checks; and repository reality (`dev`, `.github/workflows/check.yml`, `product/**`, `scripts/**`, `src/phase0/**`, `tools/**`). No review artifacts, run journals, or loop notes were consulted.

**Verified pre-existing factual claims (spot checks, all accurate).** `./dev check` is the single host-safe gate and CI runs it on `push: branches: [main]` + `pull_request` on `ubuntu-24.04` (`.github/workflows/check.yml`); the Stage0 known-failure baseline is real and its shrink-only property is guidance only (`dev` prints `note: baselined recipe(s) now passing` without failing); `product/**` is Android-clean (the only hit for `android|binder|hidl|aidl` under `product/` is a comment in `product/scene/src/backend.rs`); `tools/usb-trace-oracle`, `scripts/extract-nothing-phone-firmware.sh`, and the boot-image build scripts all exist as named.

**Delta assessment.** Nine of the ten round-3 areas the diff targets are, in my independent reading, genuinely closed: the Tier 4 containment floor now matches LLP 0137's base profile on supplementary groups and all-thread seccomp ("dedicated unprivileged UID/GID with supplementary groups cleared … a seccomp allowlist covering every current and future thread before vendor execution"); the critical-subsystem list adds GPU/media, USB, and power/thermal plus a fail-safe catch-all and counts defaults "through adapters and automatic fallback routing to the effective provider"; the growth clock is now derivable and non-gameable ("immutable debt-root identity with constituent-predecessor lineage and original admission time" + "180 days of elapsed time from its original admission" + the ambiguity rule); evidence retention is bounded on both sides ("validated as floor ≤ ceiling") and coupled to claim validity with a matching new re-evaluation trigger; and the firmware rights exemption is correctly narrowed to "the in-situ presence and continued use," with every later Expose-controlled action re-gated. The residue is in the two rewritten zone paragraphs.

---

## C1 — The narrowed target-closure zone list has no admissible zone for Expose's own Android-aware target-runtime code (Stage0), which ships in every probe image

**Section:** Terminology → Android-contamination zone (`target-assembly` paragraph); Static enforcement item 4.
**Severity:** MATERIAL. **Classification:** IN-DELTA (both the closure restriction and the "classified by its runtime zone" routing rule are new in rev 4).

Rev 4 adds:

> "Like `analysis`, it never itself enters any target package closure: a target closure admits only `clean`, `adapter-broker`, `vendor-island`, and `kernel-firmware` entries. Content a builder emits that executes on the target — runtime templates, init scripts, property edits — is not format work: it is classified by its runtime zone and needs that zone's authority…"

The registry's zone enumeration is closed:

> "1. **Android-contamination zone:** `clean` by default, or explicitly `adapter-broker`, `vendor-island`, `kernel-firmware`, `analysis`, or `target-assembly`."

and the checker fails closed:

> "4. **Closed-world packaging.** Every image/package builder emits its complete source/artifact manifest. Every entry resolves to exactly one zone; unknown, multiply classified, or unowned entries fail."

with scope explicitly covering non-product target code: "Contamination checks bind product code, target-runtime code, and package-closure inputs".

Now apply that to what the repository actually puts inside a target closure. `scripts/build-phase0-init-boot-probe-image.sh:33` and the Pixel equivalent install Stage0 as PID 1:

```
EXPOSE_INIT_SOURCE="${EXPOSE_INIT_SOURCE:-$REPO_ROOT/src/phase0/nothing-builtin-init/expose-init.c}"
EXPOSE_INIT_PAYLOAD_TOOL_SOURCE="${…:-$REPO_ROOT/src/phase0/nothing-builtin-init/payload/expose-tool.c}"
```

Both carry Android-derived runtime semantics: `struct android_pmsg_log_header` / `ANDROID_LOGGER_MAGIC` / `ANDROID_LOG_ID_MAIN` (`expose-init.c:582–603`, `expose-tool.c:186–255` — Android's logd/pmsg record layout), stock-Android `/init` handoff (`STOCK_INIT_BACKUP_NAME=init.expose-stock`, `-DEXPOSE_STOCK_INIT_ARG0="/init"`), and vendor-module loading (`EXPOSE_ENABLE_STAGE0_LOAD_VENDOR_MODULES`, `expose-init.c:118`). Under Ledger A ("no Android or vendor headers, generated IPC types, libraries, service names, properties, filesystem paths, or lifecycle primitives") this cannot be `clean`. It is not `adapter-broker` — that zone is defined as "Expose-owned target-specific code implementing an Expose backend contract," which Stage0 does not do. It is not `vendor-island` ("a bounded process or process group containing vendor userspace"). It is not a `kernel-firmware` artifact; it is userspace that *loads* such artifacts. And if a registry author forced it into a debt zone anyway, that zone's own rule is unsatisfiable for PID 1: debt-zone entries must be "leafward in the dependency graph, tied to an Expose product contract, and pinned to Accepted admission authority."

The same gap hits the delta's own example content: an emitted "init script" or "property edit" is Android-derived by construction, so it can never be `clean`, yet each debt zone's definition excludes it too. `legacy-unbaselined` does not rescue this — it is a status word, not a member of the zone enumeration, so check item 4 ("every entry resolves to exactly one zone") cannot accept it.

Net effect: the initial registry — an `Active` prerequisite ("an exact initial Android-zone/portable-membership registry contract shared with LLP 0140, with the initial registry classifying the existing analysis and target-assembly tooling") — cannot be produced for the repository's real target-runtime content without silently redefining a zone. This is precisely the case the paragraph was rewritten to handle.

**Resolving change.** Give target-executing Expose-owned code that is neither adapter/broker, vendor island, nor kernel/firmware artifact an explicit home: either add a `target-runtime` zone (with its own authority rule, since the leafward/product-contract test is wrong for bring-up code), or widen `adapter-broker`'s definition to "Expose-owned target-specific code implementing an Expose backend contract **or performing target bring-up/substrate control**" and state which structural requirements apply to the latter. Then update the closure sentence to admit that zone.

---

## C2 — "under LLP 0137's admission" misattributes the probe-image builders' authority, and the misattribution is load-bearing

**Section:** Terminology → `target-assembly` paragraph.
**Severity:** MATERIAL. **Classification:** IN-DELTA (sentence is new in rev 4).

> "The existing probe-image builders embed Android runtime semantics under LLP 0137's admission; from this RFC's perspective they are `legacy-unbaselined` and must be classified under these rules or retired when the initial registry lands."

This is not what the repository or LLP 0137 says.

- LLP 0137 fixes its own reach: "This Decision's **normative scope is one device and one spike**: the Nothing Phone (4a) Pro bootstrap substrate and a single bounded display-island experiment, both inside the 2026-08-19 window."
- Every `@ref LLP 0137` in the build scripts points at `#stock-kmi-kernel-module-contract` — i.e. module/firmware loading only (`build-nothing-phone-builtin-initramfs-boot-probe.sh`, `build-nothing-phone-source-kernel-boot-probe.sh`, `build-stock-kmi-emergency-record-recovery-reader.sh`).
- The builder that actually embeds the Android *runtime* semantics — `scripts/build-phase0-init-boot-probe-image.sh`, which wraps stock `/init`, installs `system/etc/init/…rc`, and calls `/system/bin/setprop` — carries **no** LLP 0137 reference; its refs are `@ref LLP 0066#why-android-boot-images-…` and `@ref LLP 0114#m6-early-userspace-init_boot-gate`.
- The Pixel builder is outside 0137 entirely: `scripts/build-pixel-10-pro-xl-init-boot-probe-image.sh:5` refs `@ref LLP 0116#…`. LLP 0116 is **Draft**; LLP 0099 is **Draft**; LLP 0114 and 0109 are **Active Plans**, not Accepted admission Decisions.

The attribution is load-bearing, not decorative, for two reasons. First, the RFC's `legacy-unbaselined` provision is defined only over 0137 work — "Existing LLP 0137 work remains under 0137 before and after activation until its own pinned import; unimported work is `legacy-unbaselined` only from LLP 0142's perspective" — so extending it to these builders is valid only if the premise holds. Second, the delta's own routing rule says builder-emitted target-executing content "needs that zone's authority," and debt-zone entries must be "pinned to Accepted admission authority"; combined with "Initial baselining requires an Accepted admission Decision: checking in an unknown or bloated closure does not grandfather it," the true consequence for the Pixel-lane and pre-0137 Nothing builders is not "classify" but "retire." The sentence conceals a substantive disposition (retirement of Active-Plan-backed tooling at registry landing) behind a false authority claim.

**Resolving change.** Replace the attribution with the accurate one and state the disposition explicitly, e.g.: "The existing probe-image builders embed Android runtime semantics under their originating lane documents (LLP 0066/0099/0114/0116; LLP 0137 covers only their stock-KMI module loading, and only for Nothing). None of those is an Accepted admission Decision, so from this RFC's perspective they are `legacy-unbaselined`: at initial-registry landing each is either re-authorized by an Accepted per-device Decision, stripped of its target-runtime Android semantics, or retired."

---

## C3 — The zone summary table still states the rule rev 4 reversed

**Section:** Proposed architecture → zone table (lines 297–298), against the rewritten Terminology paragraphs.
**Severity:** MATERIAL (direct internal contradiction on a definitional rule the checker will implement). **Classification:** IN-DELTA (the body changed; the table did not).

Rev 4 body: "It may carry exact, declared Android/stock-runtime dependencies (shells, `adb`, stock commands, service names, root access) for that purpose."
Table, unchanged: "| Analysis/bench tooling | **As observed data** | No product edge; rights floor governs artifacts touched |"

"As observed data" is verbatim the rev-3 rule that the delta deliberately overturned (rev 3: "names Android identities … **as observed data rather than as dependencies**"). A registry or checker author reading the table implements the repealed rule — and would reject `tools/usb-trace-oracle/scenario.sh`, whose whole function is to depend on `adb`, `dumpsys`, `logcat`, `getprop`, and the resolved service name `vendor.usb-hal`.

The `target-assembly` row has the same staleness in weaker form: "| Target assembly | Packaging formats only | Single owner of image edges; **no runtime semantics** |" now reads as an absolute prohibition, while the body permits a builder to emit runtime content and routes it to a runtime zone.

Neither row carries the two new hard rules either (no target-closure membership for `analysis`/`target-assembly`; the bench-operation authority for device-executing analysis entries).

**Resolving change.** Update both table rows to the rev-4 rules — Analysis: "Declared Android/stock-runtime dependencies, collection only; never in a target closure; device execution needs a pinned bench-operation authority"; Target assembly: "Packaging formats only; never in a target closure; emitted runtime content is classified by its runtime zone."

---

## C4 — The bench-operation authority names no grantor, and the delta deleted the deference to existing per-device bench-safety rules

**Section:** Terminology → `analysis` paragraph.
**Severity:** implementation-phase. **Classification:** IN-DELTA (both the new clause and the deletion).

Rev 3 ended: "…and applicable per-device bench-safety rules still govern." Rev 4 removes that and substitutes a self-contained list: "a device-executing entry must pin a scoped bench-operation authority — device identity, privileges, permitted mutations, recovery/rollback, stop conditions, evidence handling, and recorded risk acceptance."

Two gaps. (a) Unlike every other authority in this RFC — debt zones "pinned to Accepted admission authority," the rights floor "project-owner-signed," and the RFC's own principle "Approval authority is predelegated, never assumed" — the bench-operation authority names no signer. (b) The repository's operative bench regime is no longer referenced: LLP 0126 (Active) host-and-serial identification, LLP 0130 (Active) run capsules, LLP 0134 (Active) Claim Rules / Atomic Locks / Common Safety Rules / Destructive Write Policy / Stop Conditions — all of which LLP 0137 imports globally ("Every phone-side action authorized by this Decision … inherits LLP 0126's host-and-serial identification rule and LLP 0134's Claim Rules, Atomic Locks, Run Capsule Requirements, Common Safety Rules, Destructive Write Policy, and Stop Conditions"). Those documents bind on their own Active authority, so no safety hole is created — which is why this is implementation-phase rather than MATERIAL — but 0142 is the standing floor for analysis-zone device work on devices 0137 never covered, and it should not read as self-sufficient when it is not.

**Resolving change.** Name the signer (owner, or an authority predelegated in an Accepted Decision) and restore one clause: "and applicable per-device bench-safety rules (LLP 0126/0130/0134) continue to govern; a bench-operation authority may be stricter, never looser."

---

## C5 — Zone membership is made contingent on a runtime condition the static checker cannot see

**Section:** Terminology → `analysis` paragraph; Static enforcement items 1–2.
**Severity:** implementation-phase. **Classification:** IN-DELTA.

> "'Stock OS' means an unmodified boot chain; … an Expose-modified boot chain leaves this zone entirely, requiring per-device admission authority."

Zones classify checked-in code entries, statically ("inspect the checked-in zone registry"; "Every non-clean entry is exact and wildcard-free"). Whether a given collector runs against an unmodified boot chain is a per-session fact. `tools/usb-trace-oracle/scenario.sh` is tracked code with Android identities, so it cannot be `clean`; if the session's boot chain decides whether it is `analysis` or "not in this zone at all," the registry entry is undecidable at check time — and the concrete instance is not hypothetical: LLP 0132 (Active) records "Control path: Windows bench ADB, serial `003163628001520`, root via KernelSU" and "Nothing already runs with KernelSU on Pink," i.e. the project's primary collection platform is a modified boot chain, and LLP 0132's own `admitted-stock-equivalent` label expressly contemplates "a modified image … used only to add observability."

Acceptance criterion 4's new hook — "LLP 0132 (including how its existing captures transition to the `analysis`-zone rules)" — is the right place for the answer, which is why this is implementation-phase, but the RFC should say the classification attaches to the entry's *declared* envelope, not to the boot chain of the day.

**Resolving change.** Bind the rule to the declaration: "an entry whose declared bench-operation authority permits an Expose-modified boot chain is not an `analysis` entry; it needs per-device admission authority," and state whether pre-adoption captures follow the legacy-evidence path already used for rights evidence.

---

## C6 — "used solely for collection" is narrower than the zone it defines

**Section:** Terminology → `analysis` paragraph.
**Severity:** implementation-phase. **Classification:** IN-DELTA.

> "`analysis` covers Expose-owned analysis, extraction, and bench tooling … used solely for collection. It may carry exact, declared Android/stock-runtime dependencies … **for that purpose**."

The permission is scoped to collection, but the zone by name and by the RFC's own examples covers decoding and extraction: `tools/usb-trace-oracle/decode.py` decodes Android binder `BINDER_WRITE_READ` headers, `NETLINK_KOBJECT_UEVENT` messages, and Android log/property surfaces without collecting anything, and `scripts/extract-nothing-phone-firmware.sh` extracts rather than collects. Under a literal reading, their Android dependencies are not licensed by this sentence and they land in no zone.

**Resolving change.** Say "used solely for collection, decoding, and analysis of observed device state — never as a product or target dependency," and keep the "for that purpose" clause tied to that broader purpose.

---

## C7 — Retention coupling pushes retention ceilings up, with no cap and an undefined "maximum evidence age"

**Section:** Runtime observations → retained evidence.
**Severity:** implementation-phase. **Classification:** IN-DELTA.

> "A credited claim is valid only while its evidence is: deletion, ceiling expiry, irretrievability, or exceeding the posture's maximum evidence age expires the qualification, unless the companion Spec affirmatively defines a retained normalized artifact as sufficient for that exact claim."

This correctly closes the "delete the evidence, keep the credit" hole, but it now creates the opposite pressure against the same paragraph's minimization intent ("normalized outputs minimize or redact payloads", "per-class retention ceilings, verified deletion"): the cheapest way to keep a qualification alive is a long ceiling. Nothing caps a class ceiling, and "the posture's maximum evidence age" is undefined — Open question 8 still asks "What maximum age should physical escape and conformance evidence have at each support posture?" and it is not on the Before-`Accepted`/Before-`Active` lists.

**Resolving change.** State that ceilings are set by privacy class first and requalification cadence second (a claim whose evidence must expire is requalified, not retained longer), and name the carrier for the posture max-age values (companion Spec, per posture) so the expiry rule has a defined input.

---

## C8 — Two divergent lists of activation prerequisites

**Section:** Implementation boundary vs Acceptance criteria (Before `Active`) and the authority section.
**Severity:** implementation-phase. **Classification:** IN-DELTA (the retrofit clause is new).

Rev 4 adds "…and existing builders retrofit canonical manifests before activation," but neither the authority section's list ("the registry, schemas, checker, baseline-chain validation, and escape test to be implemented") nor the three-item Before-`Active` list mentions it, even though the latter is written as the complete ladder ("in addition to every implementation prerequisite named in the authority section").

**Resolving change.** Add builder manifest retrofit to the Before-`Active` list (or to the authority section's enumeration) so one list is authoritative.

---

## Concerns explicitly *not* raised

I found no unresolved MATERIAL concern in pre-existing text. In particular I checked and accept: the Tier 3 KMI-equivalence admission rule against LLP 0137's contract; the tripwire framing against LLP 0089's Model 2/Model 3 boundary and its "what must stay native" list (reconciled by hard redline 2); the LLP 0137 persistent-obligation table and the non-Tombstone guard against 0137's own guard text; the schema-migration fail-closed rule; the escape/conformance separation; and the Ledger A/Ledger B split. The lifecycle statement that `Accepted` grants no substrate authority is consistent with LLP 0137 and LLP 0138 as Accepted, and the RFC correctly schedules no work into the 0138 window.

**Bottom line.** Rev 4 closes almost all of the round-3 surface, and the two rewritten zone paragraphs are the right idea. But in narrowing the target closure to four zones (C1) and asserting a 0137 pedigree the code does not have (C2), the delta produced a registry the repository's own Stage0 and probe-image content cannot satisfy, and left the zone summary table stating the rule the delta repealed (C3). All three are small, local edits away from resolution.

VERDICT: NOT READY


## Round 5 — 2026-07-25 (delta round, author-authorized)

- **Authorization:** continuation of the author's post-round-3 directive ("do another round or two on it and see if it converges"); this is the second and final authorized round.
- **Provider/runtime:** Fresh Claude Fable 5 subagent (workflow agent, model `claude-fable-5`, reasoning effort `max`), fresh context, no memory of earlier rounds (workflow run `wf_22c482b1-8eb`, label `fable-review:llp-0142-r5`; 37 tool calls, ~152k tokens, ~13.6 min)
- **Revision under review:** `llp/0142-android-compatibility-gravity-ratchet.rfc.md` at commit `00dacf7` (rev 5), blob `a5ac74ee56de73861d36e2a700758c84c4f4c5df`
- **Topology:** single target, independent dual-family delta round (Fable + Codex), mutually blind
- **Delta protocol:** instructions enumerate the complete rev4→rev5 unified diff and require every concern classified IN-DELTA vs PRE-EXISTING
- **Capsule:** `git archive` of commit `00dacf7` extracted to a read-only session directory, structurally excluding this target's review artifacts and the loop's tracking ticket; capsule content hash `65a7db7455d4da672712953cc50e0b9a73502921621f7b77432f358c388dbd3a` (sha256 over sorted per-file sha256s)
- **Instructions:** shared round-5 instruction file (delta enumerated inline), sha256 `1e5306df8ecf8005db8f3944503ba008982c1e1ac5df9f13e597afead875759e`
- **Blindness:** structural for this loop's artifacts (excluded from the capsule); confinement to the capsule directory is instruction-based and therefore self-attested; the reviewer was told which concern areas round 4 raised (in the delta framing) but shown neither round-4 review
- **Reviser:** the orchestrating session produced rev 5 and does not review it

### Verbatim review

# LLP 0142 rev 5 — Round 5 blind delta review

**Target:** `llp/0142-android-compatibility-gravity-ratchet.rfc.md`, blob `a5ac74ee56de73861d36e2a700758c84c4f4c5df` (verified against the capsule by content hash), commit 00dacf7.
**Reviewer basis:** full read of the target at rev 5; LLP 0001, 0132, 0137, 0138, 0140 read for authority claims; the delta's newly cited documents (LLP 0066, 0099, 0105, 0108, 0114, 0116, 0120, 0122, 0126, 0130, 0134) checked at their headers, headings, and relevant sections; repository reality checked in `dev`, `.github/workflows/check.yml`, `product/**`, `src/phase0/`, `scripts/`, `tools/` (including `tools/llp-check/allowlist.txt`).

## Verification of the round-4 MATERIAL areas the diff claims resolved

1. **Target-runtime admissibility gap — resolved.** Rev 5 adds `target-runtime` to the zone list, and the target-closure rule now reads: "a target closure admits only `clean`, `adapter-broker`, `vendor-island`, `kernel-firmware`, and `target-runtime` entries." Stage0's exemption is correctly scoped: "Entries are exact; the leafward and product-contract rules do not apply (Stage0 is PID 1), but the zone confers no product-policy authority and is excluded from the portable core." Repo reality matches: `src/phase0/nothing-builtin-init/expose-init.c` is a native PID 1 carrying Android-derived property semantics (`ro.bootimage.expose` markers, ramdisk `build.prop` channel), and the builders' init-wrapper modes (`PROBE_MODE=init-wrapper-minimal-with-build-prop` in `scripts/build-phase0-init-boot-probe-image.sh`) match the named "current instances."
2. **LLP 0137 misattribution — replaced, but the replacement citation is itself partly wrong.** The narrow claim "LLP 0137 covers only their stock-KMI module loading, and only for Nothing" checks out: LLP 0137's "normative scope is one device and one spike," it states "Stage0's own vendor-module loading is explicitly in scope, since Stage0 is Expose," and every `@ref LLP 0137` in the Nothing builders points at `#stock-kmi-kernel-module-contract`. The new lane-document enumeration, however, cites a wrong document — see C1.
3. **Zone summary table repealed rules — resolved.** The rewritten rows ("Never in a target closure; device execution pins a bench-operation authority"; "Never in a target closure; emitted runtime content classified by its runtime zone"; "No product-policy authority; admission-pinned after activation") now match the prose rules.
4. **`analysis` underdetermination — resolved.** Signer: "project-owner-signed or predelegated in an Accepted Decision, with expiry, revocation, and material-change renewal" mirrors the rights-gate delegation pattern. Bench-rule relation: "(LLP 0126/0130/0134) continue to govern, and a bench-operation authority may be stricter, never looser" — those are the correct per-device bench documents (they are exactly the safety corpus LLP 0137 imports for phone-side work). Classification: "The zone is static: executing an entry against an Expose-modified boot chain or any Tier 2–4 substrate does not reclassify it but additionally requires Accepted per-device admission authority" is consistent with the standing tier rule. Dependency carve-out: the Android-owned-surfaces paragraph now admits "declared dependencies of `analysis` entries that never enter a target closure." The LLP 0132 hook is real and coherent: LLP 0132 is Active, its `admitted-stock-equivalent` captures use "a modified image ... only to add observability" (0132 line 253), and Before-Accepted item 4 requires the reconciled note "including how its existing captures transition to the `analysis`-zone rules."

Other delta chunks verified sound: the retention-ceiling sentence closes the privacy-vs-retention conflict in the fail-safe direction ("requalified, not retained longer") with the Spec escape hatch already present; the re-evaluation trigger list now matches the evidence-expiry list ("deletion, ceiling expiry, irretrievability, or exceeding the posture's maximum evidence age"); the new self-test fixtures ("an omitted builder input", "a debt-clock reset attempt through replacement lineage") pair with the closed-world packaging check and the replacement-lineage clock rule; Before-Active item 4 matches the pre-existing implementation-boundary sentence "existing builders retrofit canonical manifests before activation." Repo checks supporting unchanged claims still hold at this commit: `./dev check` carries the shrink-only Stage0 recipe baseline (`scripts/checks/stage0-recipe-baseline.txt`), CI runs `./dev check` on every push to `main` and every PR, `product/**` is Android-clean, and `tools/usb-trace-oracle`, `scripts/extract-nothing-phone-firmware.sh`, and the boot-image build scripts exist as named.

## Concerns

**C1 — The lane-document attribution cites LLP 0099, which is not an originating document of anything in this space; the real document is LLP 0122.**
Section: Terminology › `target-runtime` paragraph. Severity: **MATERIAL**. Classification: **IN-DELTA**.
The text: "The existing probe-image builders and Stage0 lanes carry their Android runtime semantics under their originating lane documents (LLP 0066/0099/0114/0116; LLP 0137 covers only their stock-KMI module loading, and only for Nothing)." In this corpus, LLP 0099 is "Phone as Computer — Convergent Desktop Mode" (Draft research on docked desktop sessions); it contains nothing about boot probes, builders, Stage0, or boot chains. The number comes from stale in-code annotations: the builder scripts carry refs such as `scripts/build-phase0-init-boot-probe-image.sh @ref LLP 0099#third-temporary-boot-probe` and `scripts/build-phase0-initramfs.sh @ref LLP 0099#stock-bootargs-clues`, whose anchors resolve to headings of **LLP 0122 "Nothing Phone (4a) Pro Initial Stock Findings" (Active)** ("Third Temporary Boot Probe", "Stock Bootargs Clues", "Upstream Kernel Reality Check", "Silver Unit Stock `boot.img` Control Probe"). The repository itself records the renumbering: `tools/llp-check/allowlist.txt` marks fifteen such refs "renumbered: Nothing 4a Pro stock findings are now LLP 0122; anchor exists there." This matters because the entry-pin rule makes the cited documents interim governing authority — "a `target-runtime` entry pins its declared bring-up function and governing authority (originating lane document until re-authorization, Accepted per-device Decision thereafter)" — so the RFC's own enumeration directs legacy governance at a desktop-convergence thought experiment. This is the same defect class round 4 treated as MATERIAL when the attribution was to LLP 0137. Secondary inaccuracies in the same parenthetical: it omits LLP 0120 (the dominant Stage0-payload authority — 319 `@ref LLP 0120` annotations in `src/phase0/` alone) and the Pixel probe-builder documents LLP 0105/0108 (the only LLP refs in `scripts/build-pixel-10-pro-xl-boot-probe-image.sh`), while including LLP 0066 — a partition/boot-image *format* RFC — in a claim about *runtime* semantics, blurring the RFC's own format-vs-runtime distinction. **Resolution:** replace 0099 with 0122, and either complete the enumeration (0105/0108/0114/0116/0120/0122, with 0066 as format authority if kept) or mark it explicitly exemplary ("for example"); optionally note the recorded stale in-code refs. The surrounding decision survives the fix unchanged — "None of those is an Accepted admission Decision" remains true of the corrected set (0122/0108 Active research, 0105/0116/0120 Draft plans, 0114 Active plan).

**C2 — Landing-time disposition vs. the interim pin state is under-sequenced.**
Section: Terminology › `target-runtime` paragraph and the entry-pin sentence. Severity: implementation-phase. Classification: IN-DELTA.
"at initial-registry landing each is re-authorized by an Accepted per-device Decision, stripped of its target-runtime Android semantics, or retired" vs. the pin option "originating lane document until re-authorization": if disposition completes at landing, no landed registry ever contains a lane-document-pinned entry and the pin option is vacuous; if the registry may land with disposition pending, the trichotomy's timing is loose and the interim is unbounded. The decision itself (interim lane-doc governance, forced disposition, Accepted pin thereafter) is sound; the registry contract/companion Spec should pin whether a landed registry may carry a not-yet-re-authorized `target-runtime` entry and until when. Not NOT-READY material under the altitude rule.

**C3 — "the companion material" is an undefined override authority.**
Section: Provenance, rights, and distribution. Severity: implementation-phase. Classification: IN-DELTA.
"Expose-triggered firmware reset, restart, or entry-point selection counts as separately controlled execution unless the companion material defines otherwise, and ambiguity requires the determination." Every other override hook names "the companion Spec"; "companion material" could be read to include the Plan or per-device records. The failure mode is over-strictness (the default counts as execution and ambiguity forces the determination), so there is no rights hole; pin the referent (the Accepted companion Spec, or a stricter per-device Decision) at next edit.

**C4 — Newly load-bearing citations are absent from the Related header.**
Section: metadata header. Severity: implementation-phase. Classification: IN-DELTA.
The delta adds normative reliance on LLP 0066/0099(→0122)/0114/0116 (interim governing authority) and LLP 0126/0130/0134 ("continue to govern"), but the **Related:** line lists none of them. Update together with the C1 fix.

**C5 — Two small vocabulary alignments.**
Sections: Static enforcement › checker self-test; Runtime observations › retention. Severity: implementation-phase. Classification: IN-DELTA.
(a) The fixture list says "an unknown, unowned, or multiply-owned manifest entry" while check 4 fails "unknown, multiply classified, or unowned entries" — multiply-classified and multiply-owned are distinct defined failure modes; the fixture set should eventually cover both. (b) The new retention sentence has the Spec carry "the per-posture maximum evidence ages (Open question 8)" while OQ8 asks only about "physical escape and conformance evidence"; widen OQ8 to all credited evidence classes. Neither identifies a defective decision.

## Summary

Rev 5 genuinely resolves three of the four round-4 MATERIAL areas, and the fourth (authority attribution for the legacy bring-up instances) is structurally right but factually wrong in one citation: it canonizes a stale, repository-documented renumbered reference (LLP 0099 instead of LLP 0122) in the sentence that assigns interim governing authority. Because that sentence is normative under the new entry-pin rule, C1 is an unresolved MATERIAL correctness defect. The fix is surgical and does not disturb any decision. No pre-existing MATERIAL concern was found, consistent with prior rounds.

This review binds to rev 5, blob `a5ac74ee56de73861d36e2a700758c84c4f4c5df`.

VERDICT: NOT READY


## Loop close-out — 2026-07-25, after authorized rounds 4–5 (orchestrator record, not a review)

The author's post-round-3 authorization ("do another round or two on it and
see if it converges") is exhausted after rounds 4 and 5.

- **Final family verdicts bind to rev 5**: commit `00dacf7`, blob
  `a5ac74ee56de73861d36e2a700758c84c4f4c5df`. Both families: NOT READY.
- **A later unreviewed revision exists**: rev 6 (commit `15daf14`, blob
  `08a8d36e…`) applies exactly the enumerated round-5 fixes — the
  0099→0122 lineage correction with provenance/operative-authority
  separation (both families' C1), the frozen legacy set with `Accepted` as
  the authority boundary (Codex C2), removal of the companion-material
  override on the firmware exemption (Codex C3), per-device authority
  cardinality, manifest-completeness mechanism, and vocabulary alignments.
  No review round has run on rev 6.
- **Convergence trajectory**: distinct MATERIAL concerns per round:
  13 (r1) → 9 (r2) → 7 (r3) → 5 (r4) → 3 (r5), with round 5's three
  reducing to one wrong LLP number, one lifecycle-window rule, and one
  overbroad override — all fixed in rev 6. In every delta round (2–5) both
  families found **zero MATERIAL concerns in pre-existing text**; every
  finding since round 1 has been in loop-added text, and the round-5
  residue was confined to two paragraphs.
- **Growth**: rev 6 is 1074 lines vs 800 entering (+34%; the ~20% guidance
  was passed at rev 3 and disclosed each round — the overage is the six-zone
  taxonomy, the containment/rights floors, and the lifecycle gates the
  reviews demanded).
- **Proposed next step** (author's call): (a) one final dual-family delta
  round on rev 6 — the rev5→rev6 diff is ~50 lines and mechanical, so this
  is very likely to converge dual-READY; or (b) owner acceptance under LLP
  0001 (model reviews are required inputs, not approvers), recording that
  final family verdicts bind rev 5 with rev 6's fixes unreviewed; or
  (c) stay in `Review` as-is.

## Round 6 — 2026-07-25 (delta round, author-authorized)

- **Authorization:** the author reviewed the rounds-4–5 close-out and chose option 1: one final dual-family delta round on rev 6.
- **Provider/runtime:** Fresh Claude Fable 5 subagent (workflow agent, model `claude-fable-5`, reasoning effort `max`), fresh context, no memory of earlier rounds (workflow run `wf_a8973706-8cf`, label `fable-review:llp-0142-r6`; 22 tool calls, ~127k tokens, ~7.4 min)
- **Revision under review:** `llp/0142-android-compatibility-gravity-ratchet.rfc.md` blob `08a8d36ec787e94bb741f4f171f5734f1e5b4131` (rev 6, introduced at commit `15daf14`; capsule taken at `e0a8810`, same blob)
- **Topology:** single target, independent dual-family delta round (Fable + Codex), mutually blind
- **Delta protocol:** instructions enumerate the complete rev5→rev6 unified diff and require every concern classified IN-DELTA vs PRE-EXISTING
- **Capsule:** `git archive` of commit `e0a8810` extracted to a read-only session directory, structurally excluding this target's review artifacts and the loop's tracking ticket; capsule content hash `a4eb4de991b8badeea87de3d50c2c1a1b6bd93a729abf59ed934577de4b445de` (sha256 over sorted per-file sha256s)
- **Instructions:** shared round-6 instruction file (delta enumerated inline), sha256 `015a44916564251ac46f67340f69c4241735adbfc03a17207e2df13bdcb8870a`
- **Blindness:** structural for this loop's artifacts (excluded from the capsule); confinement to the capsule directory is instruction-based and therefore self-attested; the reviewer was told which concern areas round 5 raised (in the delta framing) but shown neither round-5 review
- **Reviser:** the orchestrating session produced rev 6 and does not review it

### Verbatim review

# LLP 0142 rev 6 — blind delta review (round 6)

**Target:** `llp/0142-android-compatibility-gravity-ratchet.rfc.md`, revision blob `08a8d36ec787e94bb741f4f171f5734f1e5b4131` (verified: recomputed git blob hash of the capsule file matches exactly), capsule commit e0a8810.

**Method.** Read the target in full at rev 6; read LLP 0001, 0137, 0138, 0140 and consulted LLP 0066, 0105, 0108, 0114, 0116, 0120, 0122, 0126, 0130, 0132, 0134; checked repository reality: `tools/llp-check/allowlist.txt` and `llp_check.py`, `dev` (Stage0 recipe baseline), `.github/workflows/check.yml`, `product/`, `src/phase0/`, and the probe-image builder scripts. Every factual claim touched by the diff was verified against the tree.

## Verification of the round-5 MATERIAL areas

**1. Stale lane citation and provenance/authority conflation — resolved, and factually verified.**

- The rev-6 text reads: "stale in-code `@ref LLP 0099` annotations are recorded renumberings to LLP 0122". Verified: fourteen `@ref LLP 0099#...` annotations exist across the probe/boot builder scripts (e.g. `scripts/build-nothing-phone-boot-image.sh`, `scripts/build-phase0-initramfs.sh`), and `tools/llp-check/allowlist.txt` records each with the reason comment "renumbered: Nothing 4a Pro stock findings are now LLP 0122; anchor exists there". The renumbering is a recorded repository fact, not an assertion invented by the RFC.
- The corrected exemplary lane list "for example LLP 0105/0108/0114/0116/0120/0122, with LLP 0066 as format authority" is accurate: all six documents exist and are the Nothing/Pixel lane plans and stock-findings docs; the boot-image builders carry `@ref LLP 0066#why-android-boot-images-...` annotations (format authority), and `src/phase0/nothing-builtin-init/expose-init.c` carries `@ref LLP 0114`, `@ref LLP 0120`, and `@ref LLP 0137#stock-kmi-kernel-module-contract` refs, matching "LLP 0137 covers only their stock-KMI module loading, and only for Nothing" (LLP 0137's normative scope is explicitly "one device and one spike").
- The conflation is fixed by an explicit separation: "Historical provenance is recorded separately from operative authority: Accepted LLP 0138 and its imported obligations govern write-capable Stage0 execution today". Verified against LLP 0138 (Status: Accepted; Workstream B: "No new write-capable phone payload may run during the reset until these minimum changes are implemented and tested", items 1–12, importing LLP 0134's rollback/destructive-write rules). The claim "none of the lane documents is an Accepted admission Decision" is correct — 0105/0116/0120 are Draft Plans, 0114 an Active Plan, 0108/0122 Active Research, 0066 a Draft RFC; none is a Decision at all.
- The registry-entry pinning now carries both records: "a `target-runtime` entry pins its declared bring-up function, its recorded historical provenance, and its operative authorities — for the frozen legacy set, the lane documents plus Accepted LLP 0138's Stage0 rules until re-authorization; an Accepted per-device Decision thereafter". This is internally consistent with the freeze paragraph: the lane documents remain the (non-Accepted, hence `legacy-unbaselined`) interim authorities for lane semantics, while Accepted LLP 0138 governs the write-capable execution surface — the union is coherent, and the separate provenance field prevents the round-5 conflation from recurring.

**2. Accepted-to-Active grandfathering window — resolved.** Rev 6 adds: "The legacy set is frozen to the exact entries existing at this revision" and "From `Accepted` onward, any target-runtime addition outside the frozen set requires Accepted per-device admission authority, and the `Active` gate must show every target-runtime entry re-authorized by an Accepted per-device Decision, stripped of its target-runtime Android semantics, or retired." The freeze forecloses new entries joining the lane-document interim regime, the authority requirement now begins at `Accepted` rather than activation, and the Active-gate sweep quantifies over "every target-runtime entry", not only the frozen set. The window round 5 identified is closed at the decision level.

**3. Companion-material override on the firmware rights exemption — resolved, strictly tighter.** Rev 5's "unless the companion material defines otherwise" is replaced by: "only the same artifact-specific signed determination may conclude that a named action does not, ambiguity requires the determination, and a companion Spec may define classification tests but can never create an exemption." The only instrument that can narrow the separately-controlled-execution classification is now the same owner-signed (or predelegated) artifact-specific determination the gate already requires, so the authority floor cannot be lowered by companion material; the Spec's role is confined to classification tests that inform, never exempt. This is consistent with LLP 0137's Gate A-0 rule and with the RFC's own "Any stricter Accepted per-device rule governs."

## Other delta content checked

- **Related header expansion** (adds 0066, 0105, 0108, 0114, 0116, 0120, 0122, 0126, 0130, 0134): every added document exists; every LLP number cited in the body now appears in Related except LLP 0099, whose omission is correct — it is named only as the stale annotation string, and the actual LLP 0099 (phone-as-computer) is unrelated.
- **Checker self-test fixture** now includes a "multiply-classified" manifest entry, matching static-enforcement item 4's failure mode ("unknown, multiply classified, or unowned entries fail"); the fixture list and the enforcement list are now aligned.
- **Manifest-completeness sentence** ("declarative inputs, hermetic or read-traced execution, or an equivalent mechanism the companion Spec defines") names real mechanisms and bounds the escape hatch to a Spec that must be Accepted before Active.
- **Open question 8** ("physical escape, conformance, and other credited evidence classes") now matches the retention machinery, which already says "the companion Spec carries the per-posture maximum evidence ages (Open question 8)" and applies maximum ages to credited evidence generally.
- Repository-reality claims spot-checked and confirmed: CI runs on push to `main` and pull requests on `ubuntu-24.04` (`.github/workflows/check.yml`); `dev` implements the shrink-only Stage0 recipe known-failures baseline (`scripts/checks/stage0-recipe-baseline.txt`); `product/**` contains no Android/Binder/AIDL/HIDL dependency (the sole grep hit is a boundary comment in `product/scene/src/backend.rs`); `product/backend-headless` exists as the narrow escape witness.

## Concerns

**C1 — Redundant, differently-scoped admission-authority sentences for new target-runtime entries.** Section: Terminology, `target-runtime`. Severity: implementation-phase. Classification: IN-DELTA. The paragraph retains "After this RFC activates, a new `target-runtime` entry requires Accepted per-device admission authority." and the diff adds the strictly stronger "From `Accepted` onward, any target-runtime addition outside the frozen set requires Accepted per-device admission authority". The first sentence is fully subsumed by the second, and the zone-table row still summarizes "admission-pinned after activation". No state exists in which the two disagree (the stricter clause governs), so no decision is defective — but the dead sentence invites an expressio-unius misreading. Resolution: delete or merge the activation-scoped sentence into the from-Accepted rule at next edit; optionally update the table gloss.

**C2 — The frozen set is defined intensionally, not enumerated.** Section: Terminology, `target-runtime`. Severity: implementation-phase. Classification: IN-DELTA. "Frozen to the exact entries existing at this revision: the probe-image builders and Stage0 lanes" is determinate only via repository state at the pinned revision (commit e0a8810), and the lane-document list is expressly exemplary ("for example"). The decision is sound — membership is content-addressed and the initial registry is the enumeration vehicle — but the registry landing must reconstruct membership against this exact revision. Resolution: at initial-registry landing, enumerate the frozen entries with an explicit pointer to this revision's commit/blob; registry-contract detail per the altitude rule.

**C3 — The Active-gate Spec deliverable list does not name the manifest-completeness mechanism.** Section: Terminology `target-assembly` / Acceptance criteria. Severity: implementation-phase. Classification: IN-DELTA. The new sentence permits "an equivalent mechanism the companion Spec defines", but acceptance-criteria item 2's enumeration of required Spec contents (schemas, canonicalization, typed parameterization, Tier 3 floor, attestation contract) does not list manifest completeness. Two named mechanisms are available without the Spec, so no decision is defective. Resolution: add manifest-completeness to the companion Spec's enumerated contents when the Spec is drafted or at next revision.

**C4 — Mixed per-device authority states for one source entry need a schema rule.** Section: Terminology, non-clean entry requirements. Severity: implementation-phase. Classification: IN-DELTA. "Keyed per device/package closure, so one source entry may carry multiple per-device authorities" is the right decision (one Stage0 source serves both Nothing and Pixel lanes), and per-key status is derivable, but the registry schema must represent partially re-authorized entries (one device Accepted, another still on interim authority) without letting the stronger key's status bleed over. Resolution: registry-contract/companion-Spec detail — represent authority status per key.

No MATERIAL concern was found in the delta, and my full read of the pre-existing text surfaced no unresolved MATERIAL concern, consistent with the four prior delta rounds. The document's decisions — zero product contamination as a hard ledger, the vector ratchet with content-addressed predecessor chains, the frozen legacy set with separated provenance/operative authority, the affirmative rights gate with a determination-only override, and the laddered lifecycle gates — are coherent, feasible in the stated implementation boundary, and correctly deferential to LLP 0137/0138 authority.

VERDICT: READY


## Loop convergence — 2026-07-25 (orchestrator record, not a review)

**The loop has converged: dual-READY on one revision.** Both families
returned `VERDICT: READY` binding rev 6, blob
`08a8d36ec787e94bb741f4f171f5734f1e5b4131` (introduced at commit `15daf14`;
round-6 capsule at `e0a8810` carries the same blob). No unreviewed later
revision exists.

- Six rounds total: rounds 1–3 under the default budget, rounds 4–5 under
  the author's first extension, round 6 under the author's second
  authorization. Distinct MATERIAL concerns per round: 13 → 9 → 7 → 5 → 3
  → 0. In every delta round (2–6), both families found zero MATERIAL
  concerns in pre-existing text.
- Remaining implementation-phase residue (registry/companion-Spec detail,
  per the altitude rule): Fable r6 C1–C4 and Codex r6 C1–C3 — recorded in
  the loop ticket for the companion-Spec/registry work.
- **Recommendation:** the document is ready for the author's acceptance
  under LLP 0001. The skill applies no status transition beyond
  `Draft` → `Review`; `Accepted` is the author's. The acceptance change
  should carry the cross-LLP reconciliation sweep required by the RFC's own
  criterion 4 (prepared plan in
  `issues/20260725-llp-0142-super-refine-residue.md`), plus the recommended
  criterion-4 additions (LLP 0104, LLP 0118) surfaced during preparation.
