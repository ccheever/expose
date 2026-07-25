# Reviews of the LLP 0145 + LLP 0146 cluster — Codex (OpenAI) family

Review artifacts per LLP 0001 / llp-super-refine, lockstep cluster topology: the cluster review (both targets) is preserved verbatim once per family, here in the primary target's artifact, with per-target and set-level verdicts. `llp/reviews/0146-*.md` are pointer stubs.

## Round 1 — 2026-07-25

- **Family:** Codex (OpenAI)
- **Provider/runtime:** `codex exec` (codex-cli 0.145.0), model `gpt-5.6-sol`, `model_reasoning_effort="ultra"`, read-only sandbox, `--skip-git-repo-check`, fresh session, working directory set to the round-1 capsule (codex session `019f98e2-8b49-75e0-b80e-aff8246cbca2`, ~57 min)
- **Targets (lockstep cluster, hash vector):** `llp/0145-gravity-schemas-and-floors.spec.md` blob `2883c444e18dd48c786dee965c2ae9f4232b8a19` (primary) + `llp/0146-gravity-ratchet-implementation.plan.md` blob `4a23c29f13963769069d4a9813fa25080bef8209`, both at commit `eb25e47` (rev 1: entering drafts with the authorized `Draft` → `Review` transition applied per target)
- **Topology:** one tightly coupled cluster (0146 implements 0145; both discharge LLP 0142 obligations), lockstep round, independent dual-family, mutually blind; cluster review preserved verbatim once here in the primary target's artifact with per-target and set-level verdicts
- **Capsule:** `git archive` of commit `eb25e47` extracted to a read-only session directory; no review artifacts exist yet for these targets, and the instructions forbid seeking any; the completed LLP 0142 loop's artifacts remain in the capsule as legitimate corpus context; capsule content hash `985070c5f8d0a00ded7320ee8edf52f11023a8e154ca4357c1f6bcbe4e53ea30` (sha256 over sorted per-file sha256s)
- **Instructions:** shared round-1 instruction file, sha256 `de2c3ba44d0151ebdbe6b3d966518b049d019c0e0293c07ef614114ca971ce49`
- **Blindness:** structural for this loop's artifacts (none exist; capsule pinned pre-loop); confinement to the capsule directory is instruction-based and therefore self-attested
- **Method:** LLP 0001 standard review questions plus obligation-coverage, corpus-consistency, and internal-soundness checks; MATERIAL/altitude classification with the Spec-fields-are-decisions clarification; required per-target and set-level READY / NOT READY verdicts; the reviewer was not shown the round's other review
- **Reviser:** the orchestrating session authored rev 1 and revises between rounds; it does not review

### Verbatim review

# Review — LLP 0145 + LLP 0146, round 1

Reviewed at commit `eb25e47`:

- LLP 0145 blob `2883c444e18dd48c786dee965c2ae9f4232b8a19`
- LLP 0146 blob `4a23c29f13963769069d4a9813fa25080bef8209`

Method: LLP 0001 questions and the `llp-review` materiality discipline, applied to the read-only capsule.

## Confirmed coverage

> **Recorded deferral (permitted by LLP 0142):** the aggregate-device schema is deferred until before a second concurrently admitted subsystem, compatibility group, or device exists under LLP 0142.

> The LLP 0142 `target-runtime` legacy set is enumerated extensionally in the registry: every frozen entry (builder roots and emitted runtime nodes) is listed with `frozen: true`.

> This Spec carries LLP 0142's pinned list — display, GPU/media acceleration, input, USB, telephony/modem, camera, audio, sensors, Wi-Fi/Bluetooth connectivity, location, storage/crypto, power/thermal management — extend-only, with the fail-closed residual rule and effective-transitive-provider counting as defined there.

> A claimed input list without a sandbox, or network isolation alone, does not count. The omitted-input checker fixture exercises a real undeclared read.

These correctly carry the permitted aggregate deferral, frozen-set obligation, critical-subsystem carrier, and the core manifest-discovery requirement. LLP 0146’s reset-window standing is faithful to LLP 0138. The round-6 residue is routed where its ticket says: items 1–3 and 5 to LLP 0145, item 6 to LLP 0146 Phase 0, and item 4 to the acceptance edit. The annotation count needs the implementation-phase correction in C18.

## Concerns

### C1 — LLP 0145 §3 — MATERIAL

> `clean` is the default and is not recorded; explicit entries are `adapter-broker`, `vendor-island`, `kernel-firmware`, `target-runtime`, `analysis`, `target-assembly`.

> Portable-core membership (LLP 0140, default-in): exclusions only.

> Each entry: `path` (repo-relative, exact file or directory; no patterns), `zone`, optional `membership: "excluded"`, and the zone-specific pin block

> A host tool may be Android-clean but non-portable; a device adapter is both non-portable and Android-aware. Today all `product/**` code is Android-clean, even where LLP 0140 excludes a host backend from its portable core.  
> — LLP 0142

A clean, membership-excluded entry cannot be serialized: membership exclusion requires an entry, every entry requires `zone`, and `clean` may not be recorded. This breaks the shared LLP 0140 registry contract for current host exclusions.

**Resolution:** permit omitted/default-clean `zone` on membership-only entries or permit explicit `zone:"clean"`. Also specify the registry’s top-level schema, path uniqueness, directory-overlap precedence/prohibition, and one-entry-per-classification rules.

### C2 — LLP 0145 §1 — MATERIAL

> Canonical form: UTF-8, object keys sorted bytewise, no insignificant whitespace, one trailing line feed. Digests are lowercase-hex SHA-256 over canonical bytes, written `sha256:<hex>`.

> No wall-clock values in canonical/digested bytes. Times that must be recorded (admission instants, expirations) are data fields in UTC RFC 3339 (`YYYY-MM-DDTHH:MM:SSZ`), never generation timestamps.

> `original_admission`

> `expires` (≤ 90 days; one renewal ≤ 90 days with `deletion_test_not_run_because`)

The canonicalization rule does not define string escaping, Unicode treatment, number serialization, or ordering/deduplication for set-like arrays. Semantically identical artifacts can therefore hash differently. The wall-clock prohibition also literally conflicts with required canonical admission and expiry fields.

**Resolution:** adopt a named complete JSON canonicalization standard or specify all byte-level rules, including array ordering. State explicitly that semantic timestamps are canonical data while nondeterministic generation metadata is excluded.

### C3 — LLP 0145 §§2, 4, 6 and Open question 1 — MATERIAL

> `envelope` is the admitted maximum across the LLP 0142 Ledger B dimensions, as atoms (§6)

> **Atom identity:** `dimension/family/name[?params]`

> **Comparators** (per family, declared in the schema, never per-instance)

> `range-narrower` | value/range/order/retry envelope equal or narrower (inclusive/exclusive declared)

> `numeric-ceiling` | equal or lower, with declared unit

> Exact serialized grammar for `params` in atom ids (candidate: RFC 3986 query-ish `k=v` pairs, sorted).

> Every admitted atom names its reason and introducing authority.  
> — LLP 0142

Only atom identity is defined. No schema represents an atom’s value, unit, endpoints, inclusivity, access level, required-set relation, family-to-comparator binding, reason, or introducing authority. Parameter serialization remains open. Consequently, the specified comparisons and normalized deltas cannot be implemented interoperably.

**Resolution:** define the complete atom and family schemas, typed value forms, units, comparator binding, reason/authority fields, normalized-delta representation, required-set comparison, and a closed canonical parameter grammar before Acceptance.

### C4 — LLP 0145 §4 — MATERIAL

> `posture` (`research | community | basic | supported | reference` — ceilings per LLP 0142/0059/0104)

> Substrate tier, distribution posture, LLP 0059 support tier, and LLP 0104 product bar are orthogonal; the union of restrictions applies.  
> — LLP 0142

The single `posture` enum mixes distribution/qualification posture with LLP 0059 support tiers. `support_ceiling` does not encode the current support tier, and the schema has no explicit substrate-tier or LLP 0104 product-bar field. This prevents mechanical enforcement of the governing union of four independent axes.

**Resolution:** encode `substrate_tier`, `distribution_posture`, `support_tier_0059`, and `product_bar_0104` separately, with independent comparators and an explicit union-of-restrictions validation rule.

### C5 — LLP 0145 §§1 and 7 — MATERIAL

> v1 fixes a minimal five-class lattice; the companion registry work may strengthen it (extend-only) without a schema bump

> Ordering: `declared < static-closure < observed-coop < enforced-userspace < enforced-attested`.

> the evidence lattice records each class's observer, enforcement point, trust root, bypass assumptions, loss model, and the claim it may support.  
> — LLP 0142

> A migration that changes comparison semantics requires Accepted architecture-level authority (a revised, Accepted revision of this Spec at minimum)

The table omits the assigned bypass-assumption and loss-model fields. Its total order also treats proof classes with different claims as substitutable: cooperative runtime observation does not subsume static packaged-closure proof merely because it occurs later in the sequence. Finally, extend-only changes without a schema bump can alter `lattice-leq` comparison semantics, contradicting §1.

**Resolution:** define a claim-indexed partial/product order, include bypass assumptions and loss models, specify cumulative proof requirements, and bind the lattice by schema version or digest. Any comparison-semantic extension must follow the §1 migration authority rule.

### C6 — LLP 0145 §§5 and 7 — MATERIAL

> **Observation** (`*.obs.json`, generated per qualified scenario): `schema:"gravity-observation"`, `policy` + `lock` digests, `device_identity`, `stock_kmi_tuple`, `scenario` (corpus manifest digest + scenario id), `toolchain` (tracer/broker/normalizer/checker digests), `raw_evidence` (content-addressed pointers; may be private but must be retrievable per the retention rules), `completeness` (per evidence class: lattice class id + dropped-event counters; zero-loss attestation is a claim within the class's permitted-claim bound, §7), `footprint` (normalized observed atoms), `resources`, `violations`, `privacy` (per-item privacy class; retention floor/ceiling, floor ≤ ceiling validated).

> research: none required · community/basic: 365 days · supported: 180 days · reference: 90 days.

The exhaustive observation field inventory contains no acquisition, observation, or validity instant. CI therefore cannot calculate evidence age from authoritative data. It is also unclear whether the scalar posture maximum applies independently to each credited evidence item, scenario, class, or claim.

**Resolution:** add canonical evidence-acquisition/effective times and define the exact age origin, per-item aggregation rule, posture lookup, and behavior for research/non-credit evidence.

### C7 — LLP 0145 §6 — MATERIAL

> **Baseline-chain record** (`*.chain.json`): `schema:"gravity-chain"`, `predecessor` (digest; genesis pins the admission Decision), `authority` (LLP blob/section digest + acceptance commit), `acceptance_or_growth_record` (digest), `normalized_delta` (digest of the canonical atom-level diff).

> Each successor pins its immutable predecessor, acceptance or growth-record digest, authorizing LLP blob/section digest and acceptance commit, and normalized-delta digest.  
> — LLP 0142

> the generated closure and complete mandatory observations prove the entry is no longer packaged, required, or used.  
> — LLP 0142 shrink rule

The chain record does not identify its policy subject, predecessor-policy digest, successor/current-policy digest, transition kind, or authoritative shrink-evidence bindings. The normalized-delta schema is also undefined. A validator cannot recompute the transition, bind the record to the successor policy, or establish the required shrink proof.

**Resolution:** define a transition record binding the stable subject, both endpoint policy digests, canonical delta, authority kind, and applicable lock, observation, conformance, physical-evidence, and escape-test proofs. Give genesis a distinct typed representation.

### C8 — LLP 0145 §6 — MATERIAL

> a growth record's `debt_root` is `sha256(sorted atom ids of the genesis normalized delta)`

> the comparator for "same debt" is overlap of affected atom families in the normalized deltas.

> Replacement, split, and merge records enumerate `constituent_predecessors`

> **Growth/exception record schema** (v1): `schema:"gravity-growth"`, `id`, `debt_root`, `constituent_predecessors`, `original_admission`

> `expires` (≤ 90 days; one renewal ≤ 90 days with `deletion_test_not_run_because`)

Hashing only atom IDs gives identical roots to different widenings of the same atoms. Family overlap can conflate unrelated atoms and is not itself transitive, so it does not define a stable debt identity. A merge of independent roots cannot be represented by the singular `debt_root`. The schema also has no renewal reference, term start, term ordinal, or record kind, so “one renewal” cannot be distinguished from a replacement chain.

**Resolution:** define a canonical, domain-separated normalized-delta preimage; a transitive lineage-DAG algorithm; canonical root-set semantics for split/merge; and immutable term/renewal fields sufficient to enforce the 90-day term, single renewal, and 180-day cumulative limit.

### C9 — LLP 0145 §§5 and 9 — MATERIAL

> The stock-KMI tooling signs a canonical JSON projection (`schema:"stock-kmi-attestation"`, v1) containing: `kmi_tuple`, `kernel_identity` (release, config digest, compiler identity), `boot_chain_tuple`, `modules` (per module: logical name, digest, imported symbol-CRC set digest, exported symbol-CRC set digest, declared parameters, firmware references by logical id + digest), `load_order` (constraint edges), `autoload_policy` (sealed set digest).

> The attestation is derived deterministically from tooling whose digests it records, and the per-device lock references it.

> **Lock** (`*.lock.json`, generated): `schema:"gravity-lock"`, `policy` (digest), `source_revision`, `checker` (digest), `stock_build_identity`, `executables`, `services_config`, `entry_points`, `modules_firmware` (identities).

The attestation projection lists no tooling digest despite saying it records those digests. No signature envelope, algorithm, signer/key identity, trust-chain binding, or verification policy is specified. The strict lock schema contains no attestation-reference field, while unknown keys fail.

**Resolution:** define the attestation’s complete schema and signature contract, including toolchain identity, payload digest, algorithm, signer/trust identity, and verification policy; add an explicit attestation digest/reference to the lock.

### C10 — LLP 0145 §8 — MATERIAL

> Any change to module set, kernel, KMI, or signature policy voids qualification; exact requalification required.

> each rule has an executable negative test, with exact requalification on any change.  
> — LLP 0142

The Spec narrows LLP 0142’s rule. Changes to firmware, effective module parameters, load-order constraints, autoload policy, boot-chain facts, tooling, or other qualified assumptions need not fit “module set, kernel, KMI, or signature policy.”

**Resolution:** retain the governing “any qualified input or assumption changes” rule, optionally followed by a non-exhaustive enumeration. Tie the requalification trigger to every attested and locked semantic field.

### C11 — LLP 0145 §§3 and 10 — MATERIAL

> `image_manifest` (digest of the canonical manifest it owns; exactly one owner per image)

> A `target-assembly` manifest is complete only under a verified mechanism

> **Declarative inputs** — the builder consumes only inputs declared in a checked-in list, executed in a sandbox where nothing else is readable

> **Read-traced execution** — every access is traced (including nested subprocesses, directory enumeration, symlink resolution, file metadata, environment and toolchain identities, network, clock, and randomness sources) and any undeclared access fails the build.

No schema defines the canonical manifest’s image identity, input/output records, digests, ownership, emitted-node linkage, completeness mode/proof, or ordering. The declarative branch also does not explicitly require environment, toolchain, network, clock, and randomness to be declared or sealed as the traced branch does.

**Resolution:** define the canonical manifest schema and completeness-proof binding. Require both mechanisms to close over every information source, with explicit deterministic treatment or denial of environment, toolchain, network, clock, and randomness.

### C12 — LLP 0146 Phases 1, 3, and 5 — MATERIAL

> `./dev check` steps 1–3 and 9: zone/dependency check [...], forbidden-surface check, policy validation, and the checker self-test over the full known-bad fixture set of LLP 0145 §11.

> Gate: CI green on `ubuntu-24.04` for pushes to `main` and PRs; every fixture fails as required

> Phase 3: growth-record lifecycle (expiry, renewal bounds, debt-root lineage, second-reader field)

> Phase 5: Closed-world packaging (step 4)

The full Phase 1 fixture set includes growth, expiry, debt-lineage, omitted-read, and manifest-completeness cases whose implementations are deferred to Phases 3 and 5. A negative-only “fails” gate can pass through reject-all or unimplemented behavior and does not prove the intended rule caused the failure.

**Resolution:** assign fixtures to the phase implementing their mechanism, require the expected diagnostic/rule identity and paired valid controls, and rerun the complete suite at the final gate.

### C13 — LLP 0146 Phases 1–5 — MATERIAL

> `./dev check` steps 1–3 and 9

> Deliverables: the compatibility-absent projection derived from the registry (step 7)

> Deliverables: chain-record generation and validation (step 5)

> Closed-world packaging (step 4)

> **Hard-redline check.** Fail regardless of baseline if a prohibited dependency or authority appears.  
> — LLP 0142 step 6

No phase schedules step 6. A generic statement that the “checker” is green cannot establish fail-regardless-of-baseline enforcement.

**Resolution:** implement and gate the hard-redline check before any import or baseline admission, including a fixture proving that an admitted baseline cannot legalize a redline.

### C14 — LLP 0146 Phase 5 — MATERIAL

> every image/package builder emits its canonical complete manifest under an LLP 0145 §10 completeness mechanism

> packaging invokes the same checker against its complete manifest  
> — LLP 0142

Manifest emission and CI freshness do not ensure that every local or private packaging path refuses a missing or failing gravity check.

**Resolution:** require every packaging entry point to invoke the same checker and fail closed, with fixtures for missing invocation, bypass attempts, and invalid manifests.

### C15 — LLP 0146 Phase 4 — MATERIAL

> then import Nothing without weakening LLP 0137  
> — LLP 0142 implementation boundary

> Draft gravity policy + candidate closure for the Nothing substrate

> `legacy-unbaselined` until its own pinned import; nothing here seeds a baseline or promotion claim.

> Gate: transfer matrix maps every persistent-obligation row of LLP 0142's table to an Accepted home or an explicit remains-in-0137 entry

Phase 4 prepares an import but expressly does not perform the pinned import required by LLP 0142. A transfer matrix and candidate closure cannot seed the baseline, and “remains in 0137” is not an import.

**Resolution:** require the phase exit to include the owner’s Accepted reconciliation/admission artifact pinning the exact Nothing policy and closure while preserving every stricter LLP 0137 obligation. Otherwise rename this phase as preparation and identify the required follow-on Plan.

### C16 — LLP 0146 Standing, Phase 4, and Sequencing — MATERIAL

> Phases 1–5 begin after LLP 0138 closes

> Phases are strictly ordered 0 → 5

> The obligation-by-obligation LLP 0137 transfer matrix (evidence for the owner's 2026-08-26 close-out Decision)

> the close-out record must reconcile LLP 0137's 2026-08-26 carrier obligation against LLP 0142's persistent-obligation table  
> — LLP 0138

> due within the reset close-out (by the 2026-08-26 target Decision at the latest)  
> — LLP 0137

The required reconciliation evidence is placed in Phase 4, after LLP 0138 closes and after three strictly ordered, unscheduled implementation phases. It therefore cannot support LLP 0138’s close-out reconciliation and has no credible gate to the binding 2026-08-26 deadline.

**Resolution:** decouple the transfer matrix and owner Decision from Phases 1–3 and make the corpus reconciliation a dated close-out deliverable, or authorize it through a fully formed LLP 0138 exception.

### C17 — LLP 0146 Phase 5 — MATERIAL

> Gate: LLP 0142's `Active` prerequisite list is satisfiable

> Phase 5 ends where per-device admission Decisions would have to begin.

> the `Active` gate must show every target-runtime entry re-authorized by an Accepted per-device Decision, stripped of its target-runtime Android semantics, or retired.  
> — LLP 0142

> an Accepted companion Spec carrying the v1 schemas  
> — LLP 0142

“Satisfiable” is not a pass/fail gate. Phase 1 deliberately records interim frozen-set authority, Phase 4 leaves Nothing unbaselined, and the Plan ends before the Decisions needed to dispose every `target-runtime` key. The gate also does not require LLP 0145 to be Accepted.

**Resolution:** either add explicit gates for LLP 0145 Acceptance and every target-runtime reauthorization/semantic stripping/retirement, or state that this Plan stops short of LLP 0142 activation readiness and name the follow-on authority.

### C18 — LLP 0146 Phase 0 — implementation-phase

> Repair the 15 stale `@ref LLP 0099` annotations

Repository reality contains 16 source annotations across 12 scripts but 15 unique allowlist path/reference pairs. `scripts/build-phase0-initramfs.sh` contains the same reference twice.

**Resolution:** say “15 allowlist pairs covering 16 source annotations.” The proposed allowlist-removal gate remains valid.

### C19 — LLP 0146 Acceptance criteria — implementation-phase

> Phases are strictly ordered 0 → 5; each is a bounded deliverable set with its gate

> Before `Active`: all five phase gates green.

There are six phases and six stated gates.

**Resolution:** change this to “all six phase gates,” or explicitly exclude Phase 0 and reconcile that exclusion with strict sequencing.

## LLP 0001 assessment

The problem, intended containment direction, authority separation, aggregate deferral, and broad implementation order are sound. The unresolved defects are nevertheless decisions at the documents’ required altitude: they determine what artifacts mean, whether growth and shrink can be compared, whether evidence can qualify or expire, and whether phase completion can be proven. C1–C17 therefore remain MATERIAL.

VERDICT 0145: NOT READY
VERDICT 0146: NOT READY
VERDICT SET: NOT READY


## Round 2 — 2026-07-25 (delta round)

- **Provider/runtime:** `codex exec` (codex-cli 0.145.0), model `gpt-5.6-sol`, ultra, read-only sandbox, `--skip-git-repo-check`, fresh session; session id recorded on receipt
- **Targets (lockstep cluster, hash vector):** `llp/0145-gravity-schemas-and-floors.spec.md` blob `9283954a7e51d51f6a475cfc5508cff4e72e4132` (primary) + `llp/0146-gravity-ratchet-implementation.plan.md` blob `327eca6ed2cf10281e38a9c021ad6b4fc0143bdd`, both at commit `b8ae178` (rev 2)
- **Delta protocol:** instructions enumerate the complete rev1→rev2 unified diff and require every concern classified IN-DELTA vs PRE-EXISTING
- **Capsule:** `git archive` of commit `b8ae178`, structurally excluding this loop's four artifact files; capsule content hash `364c0dfa500c763c75aa124b68ef8b1c73f3b7cff66a03366f8ca8317f119049`
- **Instructions:** shared round-2 instruction file, sha256 `509e43df586a23b14cc105ca05cba59dd99c7f98bf7e7adad33bdec374255bb5`
- **Growth note (disclosed):** rev 2 is 467 lines (0145, +29%) and 195 lines (0146, +22%) vs rev 1 — over the ~20% guidance, driven by round-1's schema-completeness demands
- **Blindness/method/reviser:** as round 1; fresh reviewer, mutually blind, shown neither round-1 review

### Verbatim review

*(pending — written verbatim on receipt)*
