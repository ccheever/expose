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

- **Provider/runtime:** `codex exec` (codex-cli 0.145.0), model `gpt-5.6-sol`, ultra, read-only sandbox, `--skip-git-repo-check`, fresh session (codex session `019f98fc-b1bb-7fa3-b171-f7c49890a664`, ~63 min)
- **Targets (lockstep cluster, hash vector):** `llp/0145-gravity-schemas-and-floors.spec.md` blob `9283954a7e51d51f6a475cfc5508cff4e72e4132` (primary) + `llp/0146-gravity-ratchet-implementation.plan.md` blob `327eca6ed2cf10281e38a9c021ad6b4fc0143bdd`, both at commit `b8ae178` (rev 2)
- **Delta protocol:** instructions enumerate the complete rev1→rev2 unified diff and require every concern classified IN-DELTA vs PRE-EXISTING
- **Capsule:** `git archive` of commit `b8ae178`, structurally excluding this loop's four artifact files; capsule content hash `364c0dfa500c763c75aa124b68ef8b1c73f3b7cff66a03366f8ca8317f119049`
- **Instructions:** shared round-2 instruction file, sha256 `509e43df586a23b14cc105ca05cba59dd99c7f98bf7e7adad33bdec374255bb5`
- **Growth note (disclosed):** rev 2 is 467 lines (0145, +29%) and 195 lines (0146, +22%) vs rev 1 — over the ~20% guidance, driven by round-1's schema-completeness demands
- **Blindness/method/reviser:** as round 1; fresh reviewer, mutually blind, shown neither round-1 review

### Verbatim review

# Independent delta review — LLP 0145 + LLP 0146, rev 2

Reviewed target bytes:

- LLP 0145: `9283954a7e51d51f6a475cfc5508cff4e72e4132` (delta base `2883c44…`)
- LLP 0146: `327eca6ed2cf10281e38a9c021ad6b4fc0143bdd` (delta base `4a23c29…`)

Rev 2 substantially improves registry representation, debt lineage, evidence acquisition, attestation verification, manifest closure, fixture phasing, and the final implementation gate. The aggregate-device deferral and critical-subsystem carrier correctly follow LLP 0142. The Phase 0 claim—“15 allowlist pairs covering 16 in-code instances”—also matches repository reality, as do the stated CI platform and triggers.

The cluster remains not ready because several normative schemas are not yet deterministically implementable, and LLP 0146 does not preserve LLP 0142’s required import-before-tooling sequence.

## Concerns

### C1 — LLP 0145 §1, §§5/9 — MATERIAL — IN-DELTA

> “Set-valued arrays are sorted bytewise by canonical element serialization and deduplicated; order-significant arrays are declared as such in their schema. Digests are lowercase-hex SHA-256 over canonical bytes, written `sha256:<hex>`, and every digest preimage is domain-separated by its `schema` + `schema_version` fields.”

> “`executables` (each: logical id, digest, ELF interpreter, `dt_needed`, `rpath_runpath`, declared/discovered `dlopen` candidates)”

> “`entry_points` (process + args)”

> “`modules` (per module: logical name, digest, imported symbol-CRC set digest, exported symbol-CRC set digest…”

The universal digest rule cannot describe raw executable, module, firmware, and evidence-content digests: those preimages are not versioned JSON objects with `schema` fields. The schemas also do not classify arrays such as argument vectors, dependency lists, load-order edges, and symbol sets as ordered or set-valued. Independent implementations can therefore hash different bytes for the same intended artifact—or sort an argument vector and alter its meaning.

**Resolution:** Define separate framed digest types for canonical JSON artifacts, raw blobs, and typed set/projection values. For every array field, normatively declare whether order is semantic or canonical set ordering applies.

### C2 — LLP 0145 §3 — MATERIAL — IN-DELTA

> “`clean` is the default and is not recorded”

> “Paths are unique; a file governed by a directory entry takes the deepest enclosing entry, and two explicit entries whose paths overlap fail validation.”

> “explicit `zone: "clean"` with an empty pin block is valid”

> “`entries` (sorted by `path`/`node_id`)”

> “`emitted_nodes`: an array of `node_id` references to **emitted-node entries**”

The registry has contradictory path rules. Deepest-enclosing resolution requires nested explicit paths, while the next clause rejects overlapping explicit paths. Likewise, `clean` is simultaneously forbidden from serialization and explicitly valid.

The emitted-node variant remains underspecified: `node_id` uniqueness, the total ordering of mixed path/node entries, the representation of `builder`, and the tagged interpretation of `controlling_input` as path versus input ID are absent. Referential existence, single ownership, acyclicity, inherited-zone equality, and agreement with manifest digests are not stated.

**Resolution:** Choose either prefix nesting with deepest-match semantics or non-overlapping entries; specify one canonical encoding for clean membership exclusions; and define discriminated path/node variants with globally unique IDs, a total sort key, typed references, and complete ownership/zone/digest invariants.

### C3 — LLP 0145 §§2/6 — MATERIAL — IN-DELTA

> “Schemas admit exactly these parameter kinds, each typed and bounded, and no other substitution mechanism”

> “Params serialize as `?k=v` pairs joined by `&`, keys and values drawn from `[a-z0-9._-]`…”

> “Each family is declared once in the policy schema's family table binding `{family → comparator, value type, unit}`”

> “An atom is an object, not a bare id: `{id, value?, unit?, bounds? …, access? …}`”

The added serialization grammar does not define which keys encode each parameter kind, required and prohibited keys, duplicate-key behavior, or where bounds such as fixed major, maximum count, suffix alphabet, and maximum instances are serialized. It also does not distinguish identity parameters from comparator-controlled bounds.

The family table has no actual JSON field or entry schema, and the atom schema does not state which optional members become mandatory or forbidden for each comparator. With unknown keys failing, implementers cannot infer a conforming policy representation.

**Resolution:** Define a discriminated schema for all four parameter kinds, including key multiplicity and bounds; define stable identity versus comparable bounds; and provide the exact `families` field and comparator-specific atom variants.

### C4 — LLP 0145 §§4/6 — MATERIAL — IN-DELTA

> “Required fields: … the four orthogonal posture axes … `mode` … `scenario_corpus`…”

> “**Normalized delta:** its own schema (`schema:"gravity-delta"`, v1): `{added: [atoms], removed: [atom ids], changed: [{id, from, to}]}`”

> “`required-set` | scenario coverage: required set/hash relation equal or stronger”

> “`posture-ceiling` | support/distribution claims equal or lower”

The normalized delta covers only atoms, while `mode`, posture axes, scenario corpus, support ceiling, and other ratcheted values are top-level policy fields. A posture promotion, resident-mode change, or scenario-corpus weakening consequently cannot appear in the exact delta that a growth record authorizes. The schema also does not require `from` and `to` to be full typed atoms or require deterministic recomputation from predecessor and successor policies.

**Resolution:** Either normalize every ratcheted policy field into one typed atom vector or add typed top-level changes to `gravity-delta`. Require exact predecessor-to-successor recomputation and reject any unrepresented semantic change.

### C5 — LLP 0145 §6 — MATERIAL — IN-DELTA

> “`introduced_by (record or Decision digest)`”

> “`{added: [atoms], removed: [atom ids], changed: [{id, from, to}]}`”

> “Growth/exception record schema … `predecessor` + `normalized_delta` digests”

This creates a content-hash cycle for temporary growth. The delta digest includes each added atom’s `introduced_by` growth-record digest, while the growth-record digest includes the delta digest. Using the transition-record digest instead still cycles through its successor-policy and delta bindings.

**Resolution:** Use a stable authority-record ID in atoms and bind that ID separately to the immutable record digest, or define an explicit non-cyclic precommit/commit structure.

### C6 — LLP 0145 §§4/7 — MATERIAL — IN-DELTA

> “`distribution_posture` (`research | community | basic | supported | reference`), `support_tier_0059`, `product_bar_0104`”

> LLP 0142: “The axes are: `substrate_tier` (Tiers 1–4 above), `distribution_posture` (development/research vs. community vs. shipping), `support_tier_0059` (Community/Basic/Supported/Reference), and `product_bar_0104` (LLP 0104's Bars A/B/C…”

> “Evidence age … looks up the maximum from the policy's `distribution_posture`”

> “research: none required · community/basic: 365 days · supported: 180 days · reference: 90 days.”

LLP 0145 puts Basic, Supported, and Reference on the distribution axis even though LLP 0142 explicitly assigns them to `support_tier_0059`. It leaves the support-tier and product-bar enums and comparator orders undefined. The evidence-age table then indexes the incorrectly merged axis, so its maximum cannot be computed under the governing four-axis model.

**Resolution:** Adopt LLP 0142’s exact enum domains and ordering for all four axes, encode its admissibility matrix and union-of-restrictions rule, define `support_ceiling`, and state which axis or union determines evidence age.

### C7 — LLP 0145 §§5/7 — MATERIAL — IN-DELTA

> “the companion registry work may strengthen it (extend-only) without a schema bump”

> “`lattice-leq` is claim-indexed: it compares evidence for the same claim channel”

> “cross-kind substitution is never a strengthening — static-closure proof and runtime observation are cumulative qualification requirements, not substitutes.”

> “any change to lattice content or ordering that alters comparison outcomes is a schema migration … extend-only additions included.”

The versioning rules directly conflict: comparison-affecting extensions both may and may not occur without a schema migration.

The stated product order is also not representable. Observations contain a class ID but no claim-channel identity or pointwise evidence vector. A single scalar chain cannot simultaneously say `static-closure < observed-coop` and require static and runtime evidence cumulatively rather than permitting substitution. Finally, no canonical `gravity-evidence-lattice` representation is defined for the “canonical content digest” observations must bind.

**Resolution:** Define a versioned lattice artifact, stable claim-channel schema, and pointwise evidence vector with separate required evidence kinds. Select one migration rule—every comparison-affecting change should require an explicit versioned migration.

### C8 — LLP 0145 §5 — MATERIAL — IN-DELTA

> “`raw_evidence` (content-addressed pointers…)”

> “`acquired` (semantic acquisition instant; per-item overrides permitted)”

> “`completeness` (per evidence class: lattice class id, the lattice content digest it binds to, and dropped-event counters…)”

> “`privacy` (per-item privacy class; retention floor/ceiling…)”

> “Evidence age is computed from `acquired`, applies per credited evidence item…”

There is no evidence-item object or stable key joining a pointer to its acquisition time, privacy and retention values, completeness/loss statement, and credited claim channel. Parallel “per-item” fields are especially ambiguous after canonical set sorting. Age, retrievability, and qualification expiry therefore cannot be deterministically calculated.

**Resolution:** Replace the parallel structures with one bounded `evidence_items` collection whose entries carry a stable ID, pointer/content digest, acquisition instant, privacy class, retention bounds, claim channels, and completeness/loss binding.

### C9 — LLP 0145 §§8/9 — MATERIAL — IN-DELTA

> “Any change … including … effective parameters … voids qualification”

> “equivalently, any change to an attested or locked semantic field.”

> “`modules` (per module: logical name, digest, imported symbol-CRC set digest, exported symbol-CRC set digest, declared parameters…”

The attestation contains declared parameters, not the effective parameter values whose changes now void qualification. The lock likewise has no effective-value/readback representation. The claimed equivalence is therefore false: effective behavior can change without any specified locked or attested field changing.

**Resolution:** Bind exact argument strings, expected and observed effective values, parameter selectors/sources, and the observation or readback proof used to establish them.

### C10 — LLP 0145 §§8/9 — MATERIAL — PRE-EXISTING

> “**Signature policy.** The signature policy is qualified and recorded.”

> “Any change … to … signature policy … voids qualification”

> “The stock-KMI tooling signs a canonical JSON projection … containing: `kmi_tuple`, `kernel_identity` … `boot_chain_tuple`, `toolchain` … `modules` … `load_order` … `autoload_policy`…”

No lock or attestation field records the qualified module-signature enforcement policy. This defect existed in rev 1; rev 2’s future signature-envelope discussion does not repair it. The cryptographic envelope for the attestation and the kernel’s module-signature acceptance policy are separate contracts.

The sentence saying the tooling “signs” the projection also conflicts with “no cryptographic signature envelope exists yet.”

**Resolution:** Add the complete qualified kernel/module signature-policy tuple and its verification evidence to the lock and attestation. Use “emits” for v1 digest-pinning, reserving “signs” for the future envelope contract.

### C11 — LLP 0145 §§6/9 — MATERIAL — IN-DELTA

> “`predecessor_policy` (digest…)”

> “`proofs` — the lock, observation, conformance, physical-evidence, and escape-test digests the `kind` requires”

> “CI follows this content-addressed chain and verifies the checked-in policy equals some record's `successor_policy`”

> LLP 0142: identity replacement “invalidates prior runtime, conformance, security, rights, and compatibility evidence.”

The transition schema has no predecessor-record link, unique current head, retirement state, or branch rule. Replacing the checked-in policy with any historical successor would satisfy “some record’s `successor_policy`,” permitting rollback while local/missing-base validation still passes.

There is also no per-kind proof matrix. In particular, the enumerated proof vocabulary cannot bind the security and rights requalification LLP 0142 mandates for identity replacement. Cross-field invariants tying the subject, policies, delta, authority, growth/acceptance record, and proofs together are absent. Section 9’s assertion that “the transition record pins the lock” is consequently not guaranteed for any specified kind.

**Resolution:** Add an explicit predecessor-transition digest, unique head per subject, branch/retirement rules, and require the checked-in policy to equal the reachable live head. Define a complete per-kind proof schema, including security and rights evidence, with exact cross-field equality constraints.

### C12 — LLP 0145 §6 — MATERIAL — IN-DELTA

> “Every replacement, split, or merge record MUST enumerate `constituent_predecessors`”

> “a merge's `debt_root` is the digest of the sorted constituent `debt_root` set”

> “a live (or ≤ 180-day-retired) record”

> “A removal and addition touching the same dimension across the same or adjacent transitions trips the same detector”

> “`term_ordinal` (1 or 2 — enforcing the single 90-day renewal mechanically)”

Root derivation is defined for genesis and merge, but not replacement or split. The overlap detector has no stated subject/device scope, so it may either collide across unrelated policies or be implemented inconsistently. Conversely, limiting history to 180-day-retired records and rename detection to adjacent transitions permits debt laundering by waiting or inserting an unrelated transition.

`term_ordinal` does not mechanically enforce renewal bounds unless replacement, split, and merge records inherit the lineage-wide ordinal, original admission, and expiration constraints. As written, a structural successor can declare ordinal 1 and a new term.

**Resolution:** Define deterministic roots for every record kind; scope detection explicitly; preserve a durable retired-debt identity index; detect rename equivalence across the full relevant history; and require lineage-wide inheritance of original admission, term ordinal, and maximum expiry. Structural records must not silently extend a term.

### C13 — LLP 0145 §§10/11 and LLP 0146 Phase 5 — MATERIAL — IN-DELTA

> “`completeness` (`mode: declarative | read-traced` plus the proof digest)”

> “environment, toolchain identity, network, clock, and randomness are each either declared-and-pinned or denied”

> “Every packaging entry point — CI, local, and private candidate packaging alike — invokes the same checker … and fails closed if the check is missing or failing.”

A bare proof digest has no proof schema, tool identity, invocation identity, retention rule, or binding to the exact inputs, outputs, registry revision, and manifest. The manifest’s input shape cannot itself represent the non-file information sources the completeness rules enumerate. If a proof binds the completed manifest digest while the manifest contains the proof digest, another hash cycle results.

The fail-closed packaging claim also lacks an authoritative inventory or non-bypassable choke point. A new or private packager can omit both its manifest and checker call; a skipped-invocation fixture only tests entry points already known to the harness.

**Resolution:** Define canonical proof schemas for both modes with non-cyclic manifest binding and typed information-source records. Require all builders in the registry to use a common enforced packaging wrapper, or require downstream consumers to reject outputs lacking a checker receipt bound to the manifest. Add a complete registered-entry-point inventory and assign its validator and fixtures to a phase.

### C14 — LLP 0145 §3 / LLP 0146 Phases 1 and 5 — MATERIAL — PRE-EXISTING

> LLP 0145: “**`target-assembly`:** `image_manifest` (digest of the canonical manifest it owns…”

> LLP 0146 Phase 1: “the `analysis`, `target-runtime` … and `target-assembly` entries”

> LLP 0146 Phase 5: “every image/package builder emits its canonical complete manifest … existing builders retrofitted”

Phase 1 must land and validate target-assembly entries that require canonical manifest digests, but those manifests are first produced and builders first retrofitted in Phase 5. This infeasible phase dependency existed in rev 1.

**Resolution:** Move initial canonical manifest generation and the minimum completeness validator into Phase 1, defer target-assembly entries until the manifest mechanism exists, or define a distinct pending state that cannot pass packaging or qualification and is removed by the Phase 5 gate.

### C15 — LLP 0146 Phases 4/5 — MATERIAL — IN-DELTA

> LLP 0142: “A bounded companion Plan must first land the zone registry, the companion Spec's schemas, zero-contamination and baseline-chain checks, and compatibility-absent escape test; then import Nothing without weakening LLP 0137; then add static capsule and runtime qualification tooling before any promotion.”

> LLP 0146: “This phase **prepares** the import; the pinned import itself … is the owner's Decision, a follow-on authority outside this Plan.”

> “Remaining Active prerequisites are … the Nothing pinned import Decision (Phase 4's follow-on)”

Rev 2 explicitly moves the actual Nothing import outside the Plan while allowing Phase 5’s static-capsule and runtime tooling to complete first. That reverses LLP 0142’s mandatory “then import Nothing; then add tooling” order. Calling the import an owner act does not remove it from the required sequence.

**Resolution:** Make the Accepted pinned import Decision a hard gate between Phases 4 and 5. If the owner does not intend that order, revise LLP 0142 through the appropriate Accepted authority rather than weakening it in the Plan.

### C16 — LLP 0146 Phase 4 — MATERIAL — PRE-EXISTING

> LLP 0142: “Evidence produced without it cannot seed a policy, lock, observation, or baseline. Retrospective reconciliation exists only for evidence predating this rule's adoption, by artifact-specific Accepted record…”

> LLP 0132: “the existing captures transition per LLP 0142's legacy-evidence path and cannot seed an LLP 0142 policy, lock, observation, or baseline until an artifact-specific Accepted record exists.”

> LLP 0146: “LLP 0132 capture transition records per the legacy-evidence path”

> “Draft gravity policy + candidate closure … from LLP 0137's existing manifests and transitioned LLP 0122/0132 evidence”

> “Gate: transition records exist for every LLP 0132 capture the draft policy relies on”

Mere existence of a transition record does not satisfy the required artifact-specific `Accepted` authority. The Plan also relies on LLP 0122 evidence, while its transition-record deliverable and gate mention only LLP 0132 captures. This authority gap existed in rev 1; rev 2’s ordering and “exist” gate make it clearer but do not close it.

**Resolution:** Require an artifact-specific Accepted record, pinning exact identities and lawful evidence handling, for every relied-on LLP 0122 and LLP 0132 artifact before it contributes to any policy or closure. Otherwise exclude that evidence entirely.

## Overall assessment

LLP 0145 nominally carries every category LLP 0142 assigns to the companion Spec, including the permitted aggregate deferral, but the registry, atom/delta, posture, lattice, transition, attestation, and manifest contracts are not yet closed enough for a single deterministic checker implementation.

LLP 0146 correctly assigns the hard-redline check, stages fixtures with their mechanisms, preserves the narrow LLP 0138 reset-close reconciliation work, and ends with a real pass/fail fixture gate. It nevertheless has an infeasible manifest dependency and omits the actual Nothing import from the required position in the phase ladder.

VERDICT 0145: NOT READY
VERDICT 0146: NOT READY
VERDICT SET: NOT READY


## Round 3 — 2026-07-25 (delta round; final within the default budget)

- **Provider/runtime:** `codex exec` (codex-cli 0.145.0), model `gpt-5.6-sol`, ultra, read-only sandbox, `--skip-git-repo-check`, fresh session; session id recorded on receipt
- **Targets (lockstep cluster, hash vector):** `llp/0145-gravity-schemas-and-floors.spec.md` blob `481a93be3a5269f193093587e31583b2e61c28c4` (primary) + `llp/0146-gravity-ratchet-implementation.plan.md` blob `9e27687776b92af3ad295823a5559af48e292446`, both at commit `dc84bb3` (rev 3)
- **Delta protocol:** instructions enumerate the complete rev2→rev3 unified diff and require IN-DELTA vs PRE-EXISTING classification; the round-2 instruction defect (stale blobs in the Output section) is fixed — Targets and Output cite the same rev-3 hash vector
- **Capsule:** `git archive` of commit `dc84bb3`, structurally excluding this loop's four artifact files; capsule content hash `87cd136e4e745fe974a0f8dc94059acf2af418c7b5473926b15b2cc5e685a010`
- **Instructions:** shared round-3 instruction file, sha256 `70624caddbfd494df4bb06b872324b45791ca3909db6e88c15cadb1c79acbef4`
- **Growth note (disclosed):** rev 3 is 551 lines (0145, +53% over rev 1) and 211 lines (0146, +32%) — well past the ~20% guidance, driven by two rounds of schema-completeness demands from both families
- **Blindness/method/reviser:** as prior rounds; fresh reviewer, mutually blind, shown neither round-2 review

### Verbatim review

*(pending — written verbatim on receipt)*
