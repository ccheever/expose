# LLP 0146: Gravity Ratchet Implementation

**Type:** Plan
**Status:** Accepted
**Systems:** Build, CI, Android Compatibility, Device Support, Architecture
**Author:** Charlie Cheever / Claude
**Date:** 2026-07-25
**Revised:** 2026-07-25
**Related:** LLP 0104, LLP 0122, LLP 0132, LLP 0137, LLP 0138, LLP 0140, LLP 0142, LLP 0145
> **Accepted 2026-07-25.** Owner approval: Charlie Cheever, in the same
> instruction. Fable returned READY on this Plan in rounds 2, 3, and 4
> consecutively; Codex's remaining Plan items are couplings to LLP 0145
> and byte-level validator demands now routed into this Plan's Phase 1.
> The split and identities are recorded in
> `llp/acceptance-records/2026-07-25-llp-0145-0146-acceptance.md`; the
> loop artifacts live in
> `llp/reviews/0145-gravity-schemas-and-floors.{fable,codex}.md` (this
> document's review files are pointer stubs).

## Summary

The bounded first implementation Plan LLP 0142 (Accepted) requires: land
the zone registry and LLP 0145's schemas, the zero-contamination and
baseline-chain checks, and the compatibility-absent escape test; then
prepare the Nothing import without weakening LLP 0137 (the pinned import
itself is the owner's Accepted Decision, gating Phase 5); then add
static-capsule and runtime qualification tooling before any promotion. Each phase is
bounded, has explicit exit gates, and maps onto LLP 0142's `Active`
prerequisites. This Plan schedules no substrate execution and grants no
authority.

## Standing under LLP 0138

This Plan is **not** a reset-window workstream. // @ref LLP 0138#paused-work
— no new implementation programs during the reset

- During the reset, only two things run: Phase 0 (bounded corpus
  cleanup, explicitly permitted as a support task) and Phase 4
  deliverable 2 (the transfer matrix — LLP 0138's own mandated close-out
  reconciliation, not new work). Phase 4 deliverable 1's Accepted
  transition records run during the reset only to the extent the
  close-out Decision itself requires them; any further transition-record
  work waits for reset close or an explicit LLP 0138 exception. All
  other phases begin after LLP 0138 closes, or earlier only as an
  explicit LLP 0138 exception carrying the required owner, finite time
  budget, proof signal, disproof signal, and advanced-outcome fields.
- This Plan does not claim the WIP slot offered to LLP 0143 and does not
  compete with N-CLEAR D6 closure or the host product slice.
- Accepting this Plan changes none of that; it fixes scope and order only.

## Phases

### Phase 0 — Corpus repairs (bounded support task; reset-safe)

Deliverables:

1. Repair the stale `@ref LLP 0099` annotations to LLP 0122 (15 allowlist
   pairs covering 16 in-code instances) in the builder/analysis scripts
   and drop the corresponding entries from `tools/llp-check/allowlist.txt`.
2. Verify no other renumbered `@ref` targets touch LLP 0142's frozen
   legacy set.

Gate: `tools/llp-check` passes with the allowlist entries removed. No
behavior changes; text-only.

### Phase 1 — Registry, schemas, static checks

Deliverables:

1. `gravity/registry.json` per LLP 0145 §3, with the initial
   classification: `product/**` clean; the `analysis`, `target-runtime`
   (frozen legacy set enumerated extensionally against acceptance commit
   `a57c4c0`, including builder-emitted runtime nodes with controlling
   inputs), and `target-assembly` entries — the latter carrying
   `manifest_pending: true` until Phase 5 lands the manifest mechanism
   (pending entries fail any packaging or qualification run by
   construction); LLP 0140's membership exclusions (`backend-window`,
   `expose-host`) as explicit clean-zone membership-only entries.
2. Schema validators for the LLP 0145 v1 artifacts landed by phase —
   registry, policy, growth record, chain record, attestation, and
   bench authority here; delta, lock, observation, lattice, manifest,
   completeness-proof, and receipt validators in Phase 3 — so **every
   non-deferred v1 validator exists and fails closed before the
   pinned-import Decision**; Phase 5 adds only the generation and
   retrofit tooling. Strict-JSON per §1, as `tools/gravity-check/`.
3. `./dev check` steps 1–3, 6, and 9: zone/dependency check (Cargo
   metadata + include/link inputs; syntax-aware, keyword-matching
   supplemental), forbidden-surface check, policy validation, the
   **hard-redline check** (fail regardless of baseline, with the
   redline-cannot-be-baselined fixture), and the checker self-test over
   the fixtures of the steps this phase lands (contaminated crate,
   expired record, stale report, machine-local path, redline-baseline),
   each asserting its expected diagnostic with a paired valid control.
4. Generated human-readable report + freshness check (step 8).

Gate: CI green on `ubuntu-24.04` for pushes to `main` and PRs; every
landed fixture fails with its expected diagnostic; zero contamination
confirmed for `product/**`. Later phases extend the fixture set with the
mechanisms they implement (Phase 3: undeclared growth, debt-clock
lineage; Phase 5: manifest fixtures); LLP 0145 §11's complete suite binds
at the Phase 5 gate.

### Phase 2 — Escape test

Deliverables: the compatibility-absent projection derived from the
registry (step 7), running the portable product scenario and public
backend contract with compatibility source, artifacts, services, and
islands physically absent — `product/backend-headless` and the window
fixtures as the initial witness, explicitly labeled a narrow witness.

Gate: escape test green in the same CI workflow; removing any registry
entry from the projection is detected (fixture).

### Phase 3 — Baseline chain and ratchet

Deliverables: chain-record generation and validation (step 5), atom
normalization and comparators per LLP 0145 §6, growth-record lifecycle
(expiry, renewal bounds, debt-root lineage, second-reader field), the
remaining non-deferred v1 validators (delta, lock, observation, lattice,
manifest, completeness-proof, receipt — schemas fail closed; generation
tooling stays in Phase 5), PR base-SHA comparison plus intrinsic chain
validation for local/missing-base runs, and the debt-clock fixtures.

Gate: a synthetic policy exercises genesis → shrink → attempted-growth →
growth-with-record → expiry → renewal → forced-permanent (the
`permanent-growth` kind) transitions end-to-end in CI fixtures, plus
paired positive/negative fixtures for every intrinsic-chain invariant:
branching, multiple heads, missing predecessor, older-successor replay,
and subject mismatch, in both CI and local/missing-base modes.

### Phase 4 — Nothing import preparation (no weakening)

This phase **prepares** the import; the pinned import itself — an
Accepted reconciliation/admission artifact fixing the exact Nothing
policy and closure while preserving every stricter LLP 0137 obligation —
is the owner's Decision, a follow-on authority outside this Plan.

Deliverables, in order:

1. Artifact-specific **Accepted** transition records per the
   legacy-evidence path for every LLP 0122 and LLP 0132 artifact the
   draft policy will rely on (first: un-transitioned evidence cannot
   seed a policy, lock, observation, or baseline; existence without
   acceptance does not satisfy the path).
2. The obligation-by-obligation LLP 0137 transfer matrix.
3. Draft gravity policy + candidate closure for the Nothing substrate
   from LLP 0137's existing manifests and Accepted-transitioned LLP
   0122/0132 evidence — `legacy-unbaselined` until the owner's pinned
   import; nothing here seeds a baseline or promotion claim.

**Timing exemption:** deliverables 1–2 are document/evidence work with no
dependency on Phases 1–3 tooling. They run during the reset close-out as
part of LLP 0138's reconciliation (bounded support work feeding the dated
2026-08-26 Decision), outside the phase ladder. If the matrix is not
complete by that Decision, the recorded outcome is "LLP 0137 remains
governing" per LLP 0138's addendum, and the matrix feeds a later
transfer.

Gate: artifact-specific Accepted transition records cover every LLP 0122
and LLP 0132 artifact the draft policy relies on; the transfer matrix
maps every persistent-obligation row of LLP 0142's table to an Accepted
home or an explicit remains-in-0137 entry; LLP 0137 is not weakened by
any change in this phase.

### Phase 5 — Packaging and qualification tooling (pre-promotion)

**Entry condition:** Phase 5 begins only after the owner's Accepted
pinned-import Decision (Phase 4's follow-on) lands, preserving LLP
0142's import-before-tooling order; that Decision is the expected
disposal vehicle for the Nothing `target-runtime` keys. If the recorded
Nothing outcome is retirement or "LLP 0137 remains governing" with no
import to pin, this entry condition is the named trigger for a
Plan amendment (owner-approved) rather than an implicit permanent gate.

Deliverables:

1. Closed-world packaging (step 4): every image/package builder emits its
   canonical complete manifest under an LLP 0145 §10 completeness
   mechanism; existing builders retrofitted; nested-builder subgraphs
   declared; the registry's packaging entry-point inventory landed and
   validated; every builder runs through the common packaging wrapper
   (checker invoked, fail closed) and downstream consumers reject images
   without a manifest-bound checker receipt, with fixtures for a missing
   invocation, a bypass attempt, an unregistered entry point, and an
   invalid manifest. No `manifest_pending` registry entries remain.
2. Static-capsule tooling: lock generation (ELF closure resolution,
   `dlopen` discovery, service/config inputs) and the path-free Tier 3
   attestation projection from the stock-KMI tooling.
3. Runtime qualification tooling skeleton: supervisor/cgroup accounting,
   broker negative-test harness, observation normalizer — buildable and
   fixture-tested on host; **no device execution under this Plan**.

Gate (pass/fail): registry validated; all LLP 0145 v1 schema validators
green; checker steps 1–9 running in CI; baseline-chain validation green
on the Phase 3 synthetic lifecycle; escape test green; builder retrofits
complete with LLP 0145 §11's full fixture suite passing.

**This Plan stops short of LLP 0142 activation.** Remaining Active
prerequisites are owner acts outside this Plan and are listed here so
the gap is explicit: LLP 0145 Accepted; every `target-runtime` registry
key disposed (re-authorized by an Accepted per-device Decision —
typically the pinned-import Decision already required at Phase 5 entry —
stripped, or retired); and the owner's Active flip itself.

## Non-goals

No Tier 2–4 execution, reconnaissance, qualification run, promotion, or
distribution change. No new device or subsystem admission. No edits to
LLP 0137's obligations. No aggregate-device schema (deferred per LLP
0145). No Linear migration — tracking stays in the filesystem ticket
until this graduates.

## Sequencing and bounds

Phases are strictly ordered 0 → 5, with one exemption: Phase 4
deliverables 1–2 are calendar-bound to the 2026-08-26 close-out Decision
and run outside the ladder as reset-close support work. Each phase is a
bounded deliverable set with its gate, sized for one engineering slot.
Phase 0 may run during the reset; Phases 1–3 are host-only tooling;
Phase 4 is document/evidence work; Phase 5 ends where per-device
admission Decisions would have to begin. Estimated effort is deliberately not scheduled here; scheduling
belongs to the post-reset planning LLP 0138's close-out produces.

## Acceptance criteria

Owner acceptance under LLP 0001 (small-Plan path acceptable; the
substantive review burden lives on LLP 0145). Before `Active`: all six
phase gates (0–5) green.

## Open questions

1. Should Phase 4's transfer matrix live in this Plan's tree or as an
   appendix to the 2026-08-26 close-out Decision?
2. Does the Phase 5 runtime skeleton belong here or in a per-device
   follow-on Plan written against the first admission Decision?
