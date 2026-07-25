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

- **Provider/runtime:** `codex exec` (codex-cli 0.145.0), model `gpt-5.6-sol`, ultra, read-only sandbox, `--skip-git-repo-check`, fresh session (codex session `019f9919-a90b-72a0-a74c-a8a4389194f9`, ~47 min)
- **Targets (lockstep cluster, hash vector):** `llp/0145-gravity-schemas-and-floors.spec.md` blob `481a93be3a5269f193093587e31583b2e61c28c4` (primary) + `llp/0146-gravity-ratchet-implementation.plan.md` blob `9e27687776b92af3ad295823a5559af48e292446`, both at commit `dc84bb3` (rev 3)
- **Delta protocol:** instructions enumerate the complete rev2→rev3 unified diff and require IN-DELTA vs PRE-EXISTING classification; the round-2 instruction defect (stale blobs in the Output section) is fixed — Targets and Output cite the same rev-3 hash vector
- **Capsule:** `git archive` of commit `dc84bb3`, structurally excluding this loop's four artifact files; capsule content hash `87cd136e4e745fe974a0f8dc94059acf2af418c7b5473926b15b2cc5e685a010`
- **Instructions:** shared round-3 instruction file, sha256 `70624caddbfd494df4bb06b872324b45791ca3909db6e88c15cadb1c79acbef4`
- **Growth note (disclosed):** rev 3 is 551 lines (0145, +53% over rev 1) and 211 lines (0146, +32%) — well past the ~20% guidance, driven by two rounds of schema-completeness demands from both families
- **Blindness/method/reviser:** as prior rounds; fresh reviewer, mutually blind, shown neither round-2 review

### Verbatim review

# Review — LLP 0145 + LLP 0146, round 3 delta

Review vector:

- LLP 0145: `481a93be3a5269f193093587e31583b2e61c28c4`
- LLP 0146: `9e27687776b92af3ad295823a5559af48e292446`
- Commit: `dc84bb3`

Rev 3 substantially improves per-item evidence, emitted-node ownership, debt lineage, unique-head validation, completeness-proof framing, accepted legacy transitions, and the pinned-import gate. The LLP 0142 residue ticket is nominally routed correctly: items 1–3 and 5 land in LLP 0145, item 6 lands in LLP 0146 Phase 0, and item 4 was handled in the acceptance change.

Unresolved material defects remain in the schemas and implementation sequence.

### C1 — LLP 0145 §3 — MATERIAL — IN-DELTA

> Entries may nest by directory prefix: the deepest enclosing entry governs a file; two entries with the same `path` fail validation.

> optional `zone` (default `clean`; explicit `zone: "clean"` with an empty pin block is valid and is how an Android-clean entry exists solely to carry a membership exclusion)

The nesting rule lets a membership-only child silently override a non-clean parent’s zone. For example, a clean membership-exclusion entry nested inside an `analysis` directory becomes the deepest governing entry and therefore reclassifies its files as clean. The schema does not independently resolve the zone and membership axes, despite their different authority.

Resolve by defining independent inheritance: zone comes from the deepest ancestor that explicitly specifies a zone, while membership comes from the deepest entry that specifies membership. Alternatively, forbid clean membership-only entries beneath non-clean entries and validate that prohibition.

### C2 — LLP 0145 §§2 and 6 — MATERIAL — IN-DELTA

> Params serialize as `?k=v` pairs joined by `&` […] Keys other than `max` and `alphabet` are identity (part of the atom id); `max` compares `numeric-ceiling` and `alphabet` compares `set-subset` — widening either is growth.

> **Atom identity:** `dimension/family/name[?params]` […] Atom ids are stable across revisions; renaming is remove+add (growth).

Every serialized parameter is presently part of the atom’s `id`, but `max` and `alphabet` are also supposed to be non-identity comparable values. Changing either therefore changes the atom id and becomes remove-plus-add growth—even when lowering `max` or narrowing `alphabet` should be shrink. The declared comparator path cannot operate across stable identities.

Resolve by separating identity parameters from comparable bound data, such as a stable parameterized id containing only identity keys plus typed atom members for `max` and `alphabet`. Define canonical serialization for both portions.

### C3 — LLP 0145 §§1, 4, 5, and 9 — MATERIAL — IN-DELTA

> A schema field states which type it carries; the two never mix.

Yet later schemas contain fields such as:

> `scenario_corpus` (manifest digest; grow/strengthen-only)

> `checker` (digest) […] `executables` (each: logical id, digest […]), […] `attestation` (digest of the §9 projection)

> `toolchain` (the digests of the producing tools)

The prefixes make values syntactically recognizable, but the schema does not state which prefix each field accepts. In particular, executables and producing tools should use raw-byte digests, while policy, manifest, lattice, lock, and attestation references should use canonical-JSON digests. A validator cannot enforce the stated no-mixing rule from these field definitions.

Resolve by providing a normative field-type table—or explicit types in every artifact schema—covering every digest-bearing field, including nested fields.

### C4 — LLP 0145 §4 — MATERIAL — IN-DELTA

> validated jointly under LLP 0142's union-of-restrictions rule and admissibility ceilings (Tier 4 never `Supported`/`Reference`)

LLP 0137 says:

> Not every combination is valid. The admissibility mapping between `support_tier_0059` and `product_bar_0104` is:

Its mapping includes:

> Community | LLP 0059's Community suite […] it *adds* requirements beyond Bar A but is **not a superset** […] so the union of both applies

> Supported | Bar B plus enough Bar C

> Reference | Bar B plus minimum Bar C, **native-only for critical subsystems**

LLP 0145 supplies only one example ceiling. It does not encode the closed cross-axis admissibility relation or how the Community non-superset union and Supported/Reference Bar-C requirements are represented. Consequently, a validator could accept posture tuples that LLP 0137 forbids.

Resolve by defining a versioned admissibility table or equivalent predicates for all axis combinations, including the Community union and critical-subsystem constraint. Unrepresentable combinations must fail validation.

### C5 — LLP 0145 §§4 and 6 — MATERIAL — IN-DELTA

> `exceptions` (sorted array of `{id, digest}` — records themselves are separate immutable files).

> `policy_changes: [{field, from, to}]` covering every ratcheted top-level policy field (`mode`, the four posture axes, `scenario_corpus`, `support_ceiling`, `update_security_owner`, `exit_trigger`, `families`).

> The delta must recompute exactly from the predecessor and successor policy bytes; a semantic change the delta cannot represent fails validation.

The list is not every ratcheted top-level field. It omits at least `exceptions`, even though adding the growth record authorizing a policy change necessarily changes that array. It also omits other potentially mutable semantic fields such as `product_contract`, `non_vendor_implementation`, and `conformance_suite`.

For the listed fields, no partial order is defined for `mode`, `support_ceiling`, `update_security_owner`, `exit_trigger`, or family-table edits. A raw `from`/`to` pair cannot decide shrink versus growth. As written, ordinary authorized growth is either unrepresentable or validator-dependent.

Resolve by classifying every policy field as immutable, metadata-only, or ratcheted; include every ratcheted change in the delta; and define a comparator and incomparability rule for each mutable field.

### C6 — LLP 0145 §§6–7 — MATERIAL — IN-DELTA

> the comparator fixes which optional atom members are required (`numeric-ceiling` → `value` + `unit`; `range-narrower` → `bounds`; `access-level` → `access`; `set-subset`/`required-set` → membership only; `posture-ceiling` → `value` from the declared axis domain) — others forbidden.

> a policy's evidence posture is the vector of per-channel minima

`lattice-leq` appears in the comparator table, but the atom schema gives it no permitted value representation; “others forbidden” rules out inventing one. The vector also lacks a canonical representation for absent/unclaimed channels and the lattice artifact/version against which its class ids are interpreted.

The required non-deferred evidence lattice therefore cannot be represented in a policy atom.

Resolve by defining the `lattice-leq` atom value schema, including its four-channel vector, explicit bottom/absent semantics, lattice artifact digest/version, and comparison rule.

### C7 — LLP 0145 §7 — MATERIAL — IN-DELTA

> v1 fixes a minimal five-class lattice; the companion registry work may strengthen it (extend-only) without a schema bump

Later the same section says:

> **One migration rule:** every change to the lattice artifact bumps its version

These are contradictory unless “schema bump” and “version” are separate fields, but the artifact defines only `schema:"gravity-lattice", v1`. The document also says observations remain comparable under their bound digest, without defining cross-version comparison for extend-only additions.

Resolve by choosing one version rule and defining the artifact’s explicit version fields. If content versions and schema versions differ, specify both, along with cross-version comparability and translator requirements.

### C8 — LLP 0145 §6 / LLP 0146 Phase 3 — MATERIAL — IN-DELTA

> `proofs` per this kind matrix: […] `growth` → the growth record

> **Growth/exception record schema** (v1): […] `expires` (mandatory UTC date, term ≤ 90 days)

LLP 0142 requires a distinct permanent path:

> Permanent growth instead uses an Accepted Decision pinning the exact delta, support ceiling, re-evaluation triggers, and demotion/retirement gate; it does not carry a renewable temporary record.

No chain kind or proof variant represents that path. A `growth` chain record requires the temporary growth record whose schema mandates expiry, while LLP 0142 says permanent growth uses an Accepted Decision instead. LLP 0146’s “forced-permanent” Phase 3 fixture therefore has no valid artifact sequence to exercise.

Resolve by defining a permanent-growth transition—either a distinct chain kind or a discriminated `growth` proof variant—that binds the Accepted Decision and all four permanent-growth fields without requiring a temporary record.

### C9 — LLP 0145 §6 — MATERIAL — PRE-EXISTING

> `renews` (predecessor record digest; `renewal` only), `term_start`, `term_ordinal` (1 or 2 — enforcing the single 90-day renewal mechanically), `original_admission`

> Cumulative temporary lifetime per lineage DAG is 180 days of elapsed time from the oldest constituent's `original_admission`.

The schema lists the fields but does not state the relational invariants needed for the claimed mechanical enforcement. It does not require a renewal to have ordinal 2, preserve its predecessor’s `debt_root`, policy lineage, and `original_admission`, or prevent gaps and overlapping terms. A validator could accept a renewal with ordinal 1 or a reset admission time.

Resolve by specifying and validating those predecessor-relative invariants, including exact term arithmetic and the one-renewal limit.

### C10 — LLP 0145 §§3 and 10 — MATERIAL — PRE-EXISTING

> **`target-assembly`:** `image_manifest` (canonical-manifest digest; exactly one owner per image)

> The canonical manifest is a v1 schema (`schema:"gravity-manifest"`): `image_id`, `builder` (owning registry entry)

Repository builders produce parameterized, per-invocation images. For example:

> `STAMP="$(date -u +%Y%m%dT%H%M%SZ)"`  
> `PROBE_TAG="${PROBE_TAG:-froggerpro_cmdline_probe_$STAMP}"`  
> `OUTPUT_IMAGE="${OUTPUT_IMAGE:-$EXPOSE_BUILD_ROOT/images/nothing-phone-boot-$PROBE_TAG.img}"`

A path-keyed checked-in builder entry cannot hold one `image_manifest` digest while owning multiple historical, concurrent, local, or CI image instances. Updating the registry for each invocation would also destroy its role as a stable source registry.

Resolve by separating the stable builder declaration from per-image manifests, with a content-addressed manifest index or receipt relation that permits many manifests per builder while retaining exactly one builder owner per image.

### C11 — LLP 0145 §3 — MATERIAL — PRE-EXISTING

> when device-executing, `bench_operation_authority` (signer, scope digest, expiry)

LLP 0142 requires that authority to cover:

> expiry, revocation, and material-change renewal — covering device identity, privileges, permitted mutations, recovery/rollback, stop conditions, evidence handling, and recorded risk acceptance

No schema is defined for the object behind `scope digest`, nor for signature verification, revocation, or renewal. The registry validator therefore cannot establish that the opaque digest carries the governing scope.

Resolve by defining a strict, versioned bench-authority artifact and its signature/revocation verification contract, then making `bench_operation_authority` a typed reference to it.

### C12 — LLP 0145 §10 / LLP 0146 Phase 5 — MATERIAL — IN-DELTA

> downstream consumers reject any image lacking a checker receipt bound to its manifest — so an unregistered or wrapper-bypassing packager produces nothing consumable.

LLP 0146 repeats:

> downstream consumers reject images without a manifest-bound checker receipt

There is no receipt schema, signer/trust rule, manifest-core binding, replay rule, or verification contract. Current consumers accept arbitrary image paths; for example:

> `BOOT_IMAGE="${1:-$EXPOSE_BUILD_ROOT/images/boot-expose.img}"`

> `fastboot_cmd boot "$BOOT_IMAGE"`

The Plan’s wrapper retrofit cannot make the choke point real without specifying both receipt production and verification, including imported or stock images that were not built by a registered builder.

Resolve by defining the canonical receipt schema and trust policy, inventorying all consumption entry points, and specifying a typed external-image ingestion path. Phase 5 must gate on negative tests for missing, mismatched, replayed, and untrusted receipts.

### C13 — LLP 0146 Phases 1 and 5 — MATERIAL — IN-DELTA

LLP 0142’s implementation boundary is explicit:

> A bounded companion Plan must first land the zone registry, the companion Spec's schemas, zero-contamination and baseline-chain checks, and compatibility-absent escape test; then import Nothing

Phase 1 now lands only:

> registry, policy, growth record, chain record, and attestation here (with the delta validator in Phase 3 and the manifest + completeness-proof validators in Phase 5)

Phase 5 begins:

> only after the owner's Accepted pinned-import Decision

Thus the import can occur before the delta, manifest, and completeness-proof validators. Lock, observation, and standalone lattice validators are not assigned to a pre-import phase at all; lock generation and observation tooling arrive only in Phase 5. The final “all validators green” gate does not repair the violated import ordering.

Resolve by landing validators for every non-deferred LLP 0145 v1 schema before the pinned import Decision. Tooling that produces qualification data may remain Phase 5, but the schemas and validators must already exist and fail closed.

### C14 — LLP 0146 Standing and Phase 4 — MATERIAL — PRE-EXISTING

> During the reset, only Phase 0 […] may run. Phases 1–5 begin after LLP 0138 closes, or earlier only as an explicit LLP 0138 exception carrying the required owner, finite time budget, proof signal, disproof signal, and advanced-outcome fields.

Phase 4 later says:

> deliverables 1–2 […] run during the reset close-out […] outside the phase ladder.

The transfer matrix is part of LLP 0138’s required close-out reconciliation, but the artifact-specific transition-record work is additional, and the Plan neither identifies it as already authorized close-out work nor supplies the required exception fields. The direct “only Phase 0” statement also contradicts the later exemption.

Resolve by precisely separating the already-mandated close-out matrix from any additional transition-record work. Either delay the latter until reset close or provide an explicit LLP 0138 exception with all required fields, and amend the Standing section accordingly.

### C15 — LLP 0145 §6 / LLP 0146 Phase 3 — implementation-phase — IN-DELTA

> **The chain has one live head per subject** […] branching fails, and CI verifies the checked-in policy equals the live head's `successor_policy`

Phase 3’s fixture gate exercises:

> genesis → shrink → attempted-growth → growth-with-record → expiry → renewal → forced-permanent

The fixture list does not exercise the new unique-head decisions: branching, multiple heads, a missing predecessor, replaying an older successor, or a subject mismatch. This is implementation-phase because the governing decision itself is clear.

Resolve by adding paired negative and positive fixtures for each intrinsic-chain invariant, including local/missing-base operation.

VERDICT 0145: NOT READY
VERDICT 0146: NOT READY
VERDICT SET: NOT READY


## Loop close-out — 2026-07-25 (orchestrator record, not a review)

The default round budget (3/cluster) is exhausted with a **split final
verdict**: Fable READY ×3 on rev 3 (0145 blob `481a93b…`, 0146 blob
`9e27687…`, commit `dc84bb3`); Codex NOT READY ×3 on the same hash
vector. Terminal state per the llp-super-refine bounds: budget exhaustion
with open MATERIAL concerns, escalated to the author.

- **Final verdicts bind rev 3.** No unreviewed later revision exists.
- **Trajectory:** distinct MATERIAL concerns ~16 (r1) → ~16 (r2, deeper
  altitude) → 14 (r3, Codex only; Fable zero). Both families confirmed
  obligation coverage against LLP 0142 complete (with the recorded
  aggregate-device deferral) in every round; Fable additionally verified
  every round-2 area resolved in rev 3.
- **The disagreement is about Spec altitude, not direction:** Codex holds
  that v1 must fix more machine-validatable detail (per-field digest
  types, cross-axis admissibility tables, receipt/bench-authority
  schemas, permanent-growth chain kind, per-invocation manifest
  indexing); Fable classified equivalent territory implementation-phase
  with fail-closed backstops. Several Codex round-3 items are
  independently real regardless of altitude: the nested clean-entry zone
  override (C1), the param identity/comparator contradiction (C2), the
  missing permanent-growth path in the kind matrix (C8), and
  per-invocation images vs a single `image_manifest` digest (C10).
- **Proposed next step** (author's call): (a) authorize one further
  revision + delta round — rev 4 fixing Codex's enumerated items
  (Fable's 13 implementation-phase notes overlap heavily, so one pass
  serves both); the 0142 precedent converged exactly this way; (b) accept
  0146 (both families READY on it in round 2 or 3 on its own text) and
  continue only 0145; or (c) owner-accept both under LLP 0001 with the
  split verdict recorded, folding Codex's items into the Phase 1
  implementation work its Plan already schedules.

## Round 4 — 2026-07-25 (delta round, author-authorized beyond default budget)

- **Authorization:** the author reviewed the round-3 split-verdict escalation and directed one more round ("ok do one more round").
- **Provider/runtime:** `codex exec` (codex-cli 0.145.0), model `gpt-5.6-sol`, ultra, read-only sandbox, `--skip-git-repo-check`, fresh session (codex session `019f9932-7fc2-78f0-a5b2-bf5553314295`, ~50 min)
- **Targets (lockstep cluster, hash vector):** `llp/0145-gravity-schemas-and-floors.spec.md` blob `b9ff96b53cadc70ffb6726a3cf13dd02c010afff` (primary) + `llp/0146-gravity-ratchet-implementation.plan.md` blob `533f91c12c0e3dd1297e57f9f6331dbbde98ca08`, both at commit `6d0f3ce` (rev 4)
- **Delta protocol:** rev3→rev4 unified diff enumerated; IN-DELTA vs PRE-EXISTING classification mandatory; a **v1 fixation boundary** calibrates the altitude rule for Spec fields (meaning-changing rules MATERIAL; implementer-fixable detail implementation-phase)
- **Capsule:** `git archive` of commit `6d0f3ce`, structurally excluding this loop's four artifact files; capsule content hash `d183e002ac96644aa00c91dceb5592a21fa478d179ca18ddff5c537ee00ce358`
- **Instructions:** shared round-4 instruction file, sha256 `f17fabd25e317d939327043c25d5195ba5e587050d23f86933b9401bbaabb4f0`
- **Growth note (disclosed):** rev 4 is 611 lines (0145, +69% over rev 1) and 226 lines (0146, +41%)
- **Blindness/method/reviser:** as prior rounds; fresh reviewer, mutually blind, shown neither round-3 review

### Verbatim review

# Review — LLP 0145 + LLP 0146, round 4 delta

Reviewed exact target blobs:

- LLP 0145: `b9ff96b53cadc70ffb6726a3cf13dd02c010afff`
- LLP 0146: `533f91c12c0e3dd1297e57f9f6331dbbde98ca08`

Rev 4 substantially improves the cluster: the intended companion-Spec surface is present, the round-6 residue has named homes, and the Plan broadly follows LLP 0142’s required order. However, multiple v1 schema rules remain contradictory or underdefined in ways that change artifact meaning, and two Plan gates do not enforce their claimed boundaries.

## What is working

- The recorded aggregate-device deferral matches LLP 0142, while the evidence lattice remains non-deferred.
- The registry now separates `historical_provenance` from per-closure `operative_authority` and states that “the stronger key's status never bleeds over,” directly carrying residue items 1 and 5.
- The frozen legacy set is extensional: “every frozen entry (builder roots and emitted runtime nodes) is listed with `frozen: true`.”
- The generic Tier 3 floor carries the main LLP 0142/0137 controls: pre-load audit, autoload sealing, immutable backing, fatal duplicates, safe halt, dual evidence sinks, firmware integrity, signature posture, negative tests, and requalification.
- Manifest completeness correctly requires either declared-input hermeticity or comprehensive read tracing, including subprocesses, symlinks, metadata, environment, network, clock, and randomness.
- The critical-subsystem carrier includes GPU/media, USB, power/thermal, the residual fail-closed rule, and transitive-provider counting.
- LLP 0146’s Phase 0 repository claims are accurate: 15 allowlist pairs cover 16 stale in-code references across 12 scripts, and current CI runs `./dev check` on `ubuntu-24.04` for pushes to `main` and pull requests.

## MATERIAL concerns

### C1 — LLP 0145 §3 — MATERIAL — IN-DELTA

> “a file's zone comes from the deepest enclosing entry that specifies `zone`, its membership from the deepest that specifies `membership` — so a clean membership-only child never overrides a non-clean ancestor's zone.”

> “explicit `zone: "clean"` with an empty pin block is valid and is how an Android-clean entry exists solely to carry a membership exclusion”

These rules contradict each other. An explicit `zone:"clean"` specifies a zone, so the deepest-entry rule makes it override a non-clean ancestor—the precise result the first passage forbids. That can misclassify contaminated descendants as clean.

**Resolving change:** require membership-only entries to omit `zone` and inherit it independently. Either prohibit explicit clean resets or define them as a distinct, explicitly authorized operation.

### C2 — LLP 0145 §3 — MATERIAL — IN-DELTA

> “Per-image manifests are content-addressed artifacts outside the registry (builders parameterize per invocation)”

> “the registry pins the contract, not the instances.”

> “An emitted-node entry carries … `digest` (`raw-sha256`, and it must equal the manifest's digest for that node once the manifest exists)”

A parameterized builder may emit different bytes for the same logical node across invocations. One checked-in registry digest cannot equal every invocation’s manifest digest without turning the registry back into an instance registry, contrary to the new contract/instance split.

**Resolving change:** keep stable ownership, classification, and controlling-input identity in the registry, and place invocation-specific node digests only in manifests and receipts; alternatively define content-specific node IDs and an explicit registry-update lifecycle.

### C3 — LLP 0145 §§2 and 6 — MATERIAL — IN-DELTA

> “`instance-suffix` … declared base name + suffix alphabet + max instances”

> “`value`/`unit` under `numeric-ceiling` for `max`; a member set under `set-subset` for `alphabet`”

> “`{family, comparator, value_type, unit?}` declaring each family exactly once”

> “An atom is an object … `{id, value?, unit?, bounds? …, access? …, reason, introduced_by …, provenance?}`”

`instance-suffix` needs two independently comparable bounds on one stable identity, but each family has exactly one comparator. The atom shape also has no member-set field capable of holding `alphabet`. The revised representation therefore cannot encode the parameter kind it defines.

**Resolving change:** define a composite comparator over `{max, alphabet}` or two deterministically linked bound atoms with stable identities, and add the actual bounded member-set field if that representation remains.

### C4 — LLP 0145 §§1 and 6 — MATERIAL — IN-DELTA

> “One rule assigns every field: references to `schema`-bearing artifacts … are `sha256`; content bytes … are `raw-sha256`. The two never mix”

> “every genesis `debt_root` [must] equal its `normalized_delta` digest.”

> “A merge's `debt_root` is the digest of the sorted constituent `debt_root` set (domain-separated)”

A genesis root is a `sha256` reference to a schema-bearing delta. A merge or split root hashes a derived collection that is neither a schema-bearing artifact nor one of the raw-content classes. The same field consequently has no uniform type under the supposedly exhaustive rule. Manifest-core, key-set, symbol-set, and autoload-set digests present the same unassigned derived-digest category.

**Resolving change:** define a schema-bearing canonical derived-identity artifact—or a third explicitly framed derived-digest category—and give every such field a closed assignment.

### C5 — LLP 0145 §4 — MATERIAL — IN-DELTA

> “the validator encodes in full: Tier 4 never `Supported`/`Reference`; `Community` = …; `Supported` = Bar B plus the required Bar C subset; `Reference` = Bar B plus minimum Bar C”

LLP 0137’s actual table also says:

> “Basic | below Bar A (boot + display + touch + WiFi) | lowest tier”

The claimed full mapping omits Basic. Because combinations outside the mapping fail, an implementation must either reject all Basic policies or invent the rule. Moreover, `product_bar_0104` has only `bring-up | A | B | C`, so “Bar B plus the required Bar C subset” is not representable by the named fields.

**Resolving change:** provide a closed matrix covering every support tier, substrate tier, distribution posture, and product-bar value, and give the required Bar C subset an exact schema representation or conformance identity.

### C6 — LLP 0145 §§4 and 6 — MATERIAL — IN-DELTA

> “Every top-level policy field is classified”

> “`product_contract`, `envelope`, `non_vendor_implementation`”

The classification omits `envelope`, despite it being the ratchet’s semantic core. It also omits `schema` and `schema_version`, and specifies family addition and comparator/type/unit changes but not removal of an existing family.

**Resolving change:** state that `envelope` is represented exclusively by the atom portion of the normalized delta, route schema-version changes through migration, fix `schema` as immutable, and classify every family add/remove/change case.

### C7 — LLP 0145 §6 — MATERIAL — IN-DELTA

> “`mode`: any change is growth via the escalation table's `escalation_decision`”

LLP 0142 says:

> “Removing an allowed … policy decision … may update the baseline”

and specifically escalates:

> “One-shot or handoff backend becomes resident | Revised Accepted per-device Decision”

The governing direction is therefore asymmetric: movement toward resident is growth, while removing a resident requirement is a shrink. Treating every mode change as growth prevents an ordinary debt reduction from being recorded as shrink.

**Resolving change:** define `oracle < handoff < resident`; raising mode is growth with the applicable escalation authority, while lowering mode is shrink subject to shrink proofs.

### C8 — LLP 0145 §§4 and 6 — MATERIAL — PRE-EXISTING

> “`conformance_suite` (identity), `support_ceiling`”

> “the four posture axes and `support_ceiling`: `posture-ceiling`”

> “`posture-ceiling` → `value` from the declared axis domain”

No axis domain is declared for `support_ceiling`, nor is there an invariant relating it to `support_tier_0059` or the other posture axes. A validator cannot determine valid values, whether current posture exceeds the ceiling, or whether a change is growth.

**Resolving change:** define its closed domain, current-posture relation, and comparator direction, or remove it as redundant.

### C9 — LLP 0145 §§4, 6, and 7; LLP 0146 Phases 1–3 — MATERIAL — PRE-EXISTING in LLP 0145; IN-DELTA in LLP 0146

> “`scenario_corpus` (manifest digest; grow/strengthen-only)”

> “`required-set` | scenario coverage: required set/hash relation equal or stronger”

> “references to `schema`-bearing artifacts … scenario-corpus manifest … are `sha256`”

LLP 0146 claims:

> “every non-deferred v1 validator exists and fails closed before the pinned-import Decision”

No scenario-corpus schema exists in the corpus, and LLP 0146’s validator inventory does not include one. Opaque digests cannot establish set inclusion or “strengthening,” so this leaves a policy-growth comparator undefined.

**Resolving change:** define `gravity-scenario-corpus` v1 with stable scenario identities and exact add/remove/content-strengthening semantics, then schedule its validator before pinned import.

### C10 — LLP 0145 §6; LLP 0146 Phase 3 — MATERIAL — IN-DELTA

> “`kind` (`genesis | shrink | growth | identity-replacement | migration | retirement`)”

> “`permanent-growth` → the Accepted permanent-debt Decision pinning the exact delta”

> “growth-with-record → expiry → renewal → forced-permanent (the `permanent-growth` kind)”

> “The delta must recompute exactly from the predecessor and successor policy bytes”

The strict chain enum rejects the kind required by both the proof matrix and the Plan gate. Adding the enum value alone is insufficient: after temporary growth, conversion to permanent debt normally leaves predecessor and successor policy bytes equal, producing an empty transition delta, while LLP 0142 requires the permanent Decision to pin the original nonempty debt delta.

**Resolving change:** add the kind and define permanent-conversion semantics, including a required reference to the converted `debt_root` and original normalized delta, with equality to the Accepted Decision, while retaining exact ordinary transition-delta recomputation.

### C11 — LLP 0145 §§1, 4, and 6 — MATERIAL — IN-DELTA renewal invariant over a PRE-EXISTING ambiguity

> “`exceptions` (sorted array of `{id, digest}` — records themselves are separate immutable files)”

> “a `renewal` … preserves its predecessor's … `policy`”

> “Growth/exception record schema … `original_admission`, `policy`”

The growth record never defines whether `policy` is the predecessor policy digest, successor policy digest, policy core, or stable subject. If it means the current/full policy, policy and exception-record digests form a content-hash cycle; a renewal also changes the mechanically derived `exceptions` field, so the full policy digest cannot remain equal. If it means the predecessor or stable subject, the validator needs that stated normatively.

**Resolving change:** replace the field with an explicitly shaped stable subject or policy-core digest, or state exactly which policy snapshot it references and remove any hash cycle.

### C12 — LLP 0145 §6 — MATERIAL — PRE-EXISTING

> “Replacement, split, and merge records inherit the lineage-wide `original_admission` (oldest) and `term_ordinal` (maximum); a structural record declaring `term_ordinal: 1` over existing lineage fails.”

> “`term_ordinal` (1 or 2 — enforcing the single 90-day renewal mechanically)”

For a lineage whose maximum ordinal is 1, a structural record must both inherit 1 and reject 1. Choosing 2 violates the stated inheritance rule and consumes the renewal ordinal without a renewal. The schema also never requires genesis `original_admission == term_start` or prevents structural records from extending the current expiry.

**Resolving change:** require genesis ordinal 1 with admission bound to activation; structural records preserve ordinal and cannot extend expiry; only a renewal advances 1→2; and every expiry must remain within `original_admission + 180 days`.

### C13 — LLP 0145 §6 — MATERIAL — PRE-EXISTING

> “`policy_changes: [{field, from, to}]`”

> “If a new record's delta shares any affected atom family with an indexed record's delta and declares no lineage to it”

Mode, posture, support-ceiling, scenario-corpus, and family-semantics changes can appear solely in `policy_changes`; they touch no atom family. Repeating or relabeling temporary growth on one of those fields therefore avoids the overlap detector and can receive a fresh debt root and clock.

**Resolving change:** assign detector keys to every ratcheted top-level policy field and include those keys in the append-only identity-overlap check.

### C14 — LLP 0145 §§6 and 7 — MATERIAL — IN-DELTA

> “`lattice-leq` → `value` is … the lattice artifact digest and `content_version` it binds”

> “`content_version` (a monotone integer)”

> “extend-only additions leave prior comparisons valid”

There is no authoritative predecessor digest, fork rule, downgrade rule, retained-version requirement, or cross-version comparison procedure. Two unrelated artifacts can both claim successive integers, and a policy transition between different lattice digests cannot prove that the successor is an authorized extension.

**Resolving change:** make lattice versions immutable retained artifacts with predecessor digests, define an exact extend-only predicate and fork/downgrade rejection, and specify cross-version atom comparison.

### C15 — LLP 0145 §§3 and 10 — MATERIAL — IN-DELTA

> “each image binds its own manifest through its receipt”

> “the manifest's core digest, computed over the manifest with its `completeness` field removed”

> “`schema:"gravity-receipt"` v1: manifest core digest, checker `raw-sha256`, result, invocation identity”

The receipt does not bind the completeness mode or proof the checker evaluated. Two manifests with the same core but different completeness proofs can reuse one receipt. The schema also does not require a successful result or require the self-declared checker hash to equal an authoritative expected pin, so “digest-pinning” lacks a trust anchor.

**Resolving change:** bind the full manifest digest and completeness-proof digest, require invocation identity equality across all three artifacts, define a closed successful result, and validate the checker digest against an authoritative pin.

### C16 — LLP 0145 §10; LLP 0146 Phases 3 and 5 — MATERIAL — IN-DELTA

> “Externally produced or stock images enter only through a typed ingestion path: a declared external-image entry pinning the rights determination and `raw-sha256`”

The closed registry has only `entries` and `nodes`, its entry shape has no external-image discriminator or pin block, and manifest inputs contain only logical ID, digest, and zone. Unknown keys fail. No stated v1 artifact can therefore encode this “typed” entry, and LLP 0146 schedules no corresponding validator.

**Resolving change:** define a registry variant or `gravity-external-image` schema covering image identity, raw digest, producer/stock identity, rights authority, zone, ownership, and consumer checks; add its validator and retrofit work to LLP 0146.

### C17 — LLP 0145 §3 — MATERIAL — IN-DELTA

LLP 0142 requires:

> “a scoped bench-operation authority — project-owner-signed or predelegated in an Accepted Decision, with expiry, revocation, and material-change renewal”

LLP 0145 provides:

> “a `schema:"gravity-bench-authority"` v1 artifact carrying signer … expiry, revocation reference, and the material-change renewal rule (v1 verification is digest-pinning)”

A signer string plus a digest pin authenticates neither owner approval nor predelegation. The Spec names no Accepted authority that pins the artifact digest and no operative revocation lookup/check. This weakens LLP 0142’s authorization requirement, independently of whether promoted security claims use signatures.

**Resolving change:** require an Accepted/predelegated approval record to pin the exact bench-authority digest and define an append-only revocation check at every use; if cryptographic signing is intended, define its verification envelope.

### C18 — LLP 0145 §§8 and 9 — MATERIAL — PRE-EXISTING

> “Any change … including … kernel … voids qualification”

> “`kernel_identity` (release, config digest, compiler identity)”

LLP 0137 requires:

> “kernel source commit, configuration, compiler, KMI symbol set”

Different patched kernel binaries can share release, configuration, compiler, and KMI identifiers. No specified field therefore guarantees detection of “any kernel change.”

**Resolving change:** bind the exact kernel image `raw-sha256` and source/build identity in the lock or attestation and include them in requalification comparison.

### C19 — LLP 0146 §Standing and Phase 4 — MATERIAL — IN-DELTA

LLP 0138 says:

> “its companion implementation Plan is post-reset work, or an explicit exception under this Plan's paused-work rules”

and:

> “Every exception names an owner, a finite time budget, a proof signal, a disproof signal, and which required reset outcome it advances.”

The revised Standing says:

> “Phase 4 deliverable 1's Accepted transition records run during the reset only to the extent the close-out Decision itself requires them”

but Phase 4 still says:

> “deliverables 1–2 … run during the reset close-out as part of LLP 0138's reconciliation”

Only deliverable 2—the obligation transfer matrix—is independently mandated by LLP 0138. The unconditional timing paragraph broadens deliverable 1 beyond both the revised Standing and LLP 0138’s five-field exception rule.

**Resolving change:** exempt deliverable 2 only. Permit deliverable 1 before reset close only through an explicit five-field LLP 0138 exception; otherwise defer it.

### C20 — LLP 0146 Phases 1, 3, and 5 — MATERIAL — IN-DELTA

> “every non-deferred v1 validator exists and fails closed before the pinned-import Decision”

The Phase 3 gate requires:

> “a synthetic policy exercises genesis → shrink → attempted-growth → growth-with-record → expiry → renewal → forced-permanent”

The first explicit gate requiring:

> “all LLP 0145 v1 schema validators green”

is the Phase 5 gate, after Phase 5’s pinned-import entry condition. Thus validator-before-import is a deliverable assertion, not an enforceable gate.

**Resolving change:** add a pre-Phase-4 pass/fail gate requiring every non-deferred validator to accept a valid control and reject a schema-invalid control. This need not enumerate every byte-level case.

## Implementation-phase concerns

### C21 — LLP 0145 §§5 and 7 — implementation-phase — PRE-EXISTING

> “the applicable maximum is the most restrictive across the policy's posture axes”

> “Evidence ages … keyed on `support_tier_0059`”

Because every policy has a support tier, expiry remains calculable, so this does not drive the verdict. Clarify that other axes impose no independent v1 cap, or provide their cap tables.

### C22 — LLP 0146 Phase 3 — implementation-phase — IN-DELTA

> “paired positive/negative fixtures for every intrinsic-chain invariant: branching, multiple heads, missing predecessor, older-successor replay, and subject mismatch”

The list omits cross-field equality, authority-record-ID uniqueness, and renewal/lineage invariants. Under the stated altitude rule, exhaustive fixture enumeration is implementation-phase. Change “every …:” to “including” and require a complete validator test suite.

### C23 — LLP 0146 Phase 4 — implementation-phase — PRE-EXISTING

> “Draft gravity policy + candidate closure”

The Phase 4 gate does not explicitly require these candidate artifacts to pass Phase 1–3 validators in `legacy-unbaselined` mode. Add that dry-run before the owner may pin them.

### C24 — LLP 0145 §1 — implementation-phase — IN-DELTA

> “domain-separated by the artifact's `schema` + `schema_version` fields”

The exact byte framing for this domain separation is not stated. Once C4 fixes the digest-category decision, add deterministic framing and test vectors; this is byte-level validator work and does not independently affect readiness.

VERDICT 0145: NOT READY
VERDICT 0146: NOT READY
VERDICT SET: NOT READY


## Loop close-out — 2026-07-25, after the authorized round 4 (orchestrator record, not a review)

The author's post-round-3 authorization ("ok do one more round") is
consumed. Terminal state: **persistent split**.

- **Final verdicts bind rev 4** (commit `6d0f3ce`; 0145 blob `b9ff96b…`,
  0146 blob `533f91c…`). Fable: 0145 NOT READY (three surgical IN-DELTA
  MATERIAL: `permanent-growth` missing from the kind enum;
  `instance-suffix`'s two bounds unrepresentable under one comparator;
  membership-entry shape vs per-axis inheritance), **0146 READY** (third
  consecutive Fable READY on the Plan), SET NOT READY. Codex: NOT READY
  ×3 with 20 MATERIAL — the count grew from 14 despite the round-4
  v1-fixation altitude boundary, including newly-raised PRE-EXISTING
  items earlier Codex rounds did not flag. No unreviewed later revision
  exists.
- **Pattern across four rounds:** zero MATERIAL concerns in pre-existing
  (rev-1) text from Fable in every delta round; both families agree the
  cluster fully discharges LLP 0142's companion obligations and weakens
  nothing in the governing corpus. The families disagree on v1 fixation
  depth, and the round-4 evidence is that this disagreement does not
  converge by iteration: each rev's added precision generates the next
  round's Codex findings.
- **Proposed next step** (author's call): (a) owner-accept 0146 (three
  consecutive Fable READYs; Codex's Plan items are couplings to the
  Spec) and owner-accept 0145 with the split recorded, folding Fable's
  three surgical fixes into the acceptance change (0142 precedent:
  round-6 editorial notes applied at acceptance) and routing Codex's
  round-4 ledger into LLP 0146 Phase 1 implementation where its
  byte-level demands naturally land; (b) same, but keep 0145 in Review
  for one owner-directed revision first; (c) continue rounds —
  not recommended: the escalation pattern indicates non-convergence.
