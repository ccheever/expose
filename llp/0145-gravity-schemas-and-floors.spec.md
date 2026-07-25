# LLP 0145: Gravity Registry, Schemas, and Standing Floors

**Type:** Spec
**Status:** Accepted
**Systems:** Architecture, Android Compatibility, Device Support, Kernel, Build, CI, Security
**Author:** Charlie Cheever / Claude
**Date:** 2026-07-25
**Revised:** 2026-07-25
**Related:** LLP 0104, LLP 0118, LLP 0122, LLP 0126, LLP 0130, LLP 0132, LLP 0134, LLP 0137, LLP 0138, LLP 0140, LLP 0142, LLP 0146
> **Accepted 2026-07-25.** Owner approval: Charlie Cheever, by direct
> instruction after a four-round dual-family super-refine loop ended in a
> persistent split — Fable: NOT READY on rev 4
> (blob `b9ff96b53cadc70ffb6726a3cf13dd02c010afff`) with three surgical
> items, zero pre-existing MATERIAL, "no decision reversal is needed
> anywhere"; Codex: NOT READY with an escalating findings ledger (14 → 20
> MATERIAL across rounds 3–4), judged non-convergent by iteration. Full
> provenance: `llp/reviews/0145-gravity-schemas-and-floors.{fable,codex}.md`.
> This acceptance change applies Fable's three round-4 surgical fixes (the
> `permanent-growth` kind enum, the per-member comparator vector for
> parameter-kind bounds, the membership-only entry shape) and routes the
> Codex round-4 ledger into LLP 0146 Phase 1 implementation. Identities
> pinned in `llp/acceptance-records/2026-07-25-llp-0145-0146-acceptance.md`.

## Summary

This Spec is the companion normative document LLP 0142 (Accepted) requires
before it can become `Active`. It defines the shared zone/membership
registry contract, the v1 strict-JSON schemas (policy, lock, observation,
growth/exception record, atom/comparator, evidence lattice, baseline
chain), the canonicalization and typed-parameterization rules, the generic
Tier 3 floor, the path-free Tier 3 semantic-attestation contract, and the
manifest-completeness mechanism. LLP 0146 is the bounded implementation
Plan that lands it.

Authority is inherited, not created: this Spec grants no admission,
execution, or distribution authority. Per LLP 0142, no qualification,
promotion, or new-device Tier 2–4 admission may cite LLP 0142's machinery
before this Spec is **Accepted**. // @ref LLP 0142#acceptance-criteria —
the Spec is a Before-Active deliverable and an admission precondition

**Recorded deferral (permitted by LLP 0142):** the aggregate-device schema
is deferred until before a second concurrently admitted subsystem,
compatibility group, or device exists under LLP 0142. LLP 0137's Nothing
work does not count toward that trigger. The evidence-lattice schema is
NOT deferred; v1 embeds a fixed minimal lattice (§7) sufficient for the
first credited qualification.

## 1. Common JSON conventions

Every artifact defined here is strict, versioned JSON:

- Top-level required fields: `schema` (name), `schema_version` (integer ≥ 1).
- Unknown keys fail. Duplicate keys fail (parsers must reject, not
  last-wins). Missing required keys fail.
- Every string and collection carries a bound defined in this Spec;
  unbounded growth is a parse error, not a warning. Default bounds unless
  stated: strings ≤ 1024 bytes, arrays ≤ 4096 entries, nesting depth ≤ 8.
- Canonical form is RFC 8785 (JCS) — UTF-8, bytewise-sorted keys, JCS
  string escaping and number serialization — plus one trailing line feed.
  Arrays are set-valued by default (sorted bytewise by canonical element
  serialization, deduplicated); order-significant arrays are the ones
  this Spec names — argument vectors, `dt_needed` sequences,
  `rpath_runpath` search paths, and `load_order` edge lists — plus any a schema explicitly declares.
- Two framed digest types: `sha256:<hex>` over canonical JSON bytes,
  domain-separated by the artifact's `schema` + `schema_version` fields;
  and `raw-sha256:<hex>` over raw bytes. One rule assigns every field:
  references to `schema`-bearing artifacts (policy, lock, observation,
  delta, growth record, chain record, lattice, manifest, completeness
  proof, receipt, attestation, bench authority, scenario-corpus
  manifest) are `sha256`; content bytes (executables, modules, firmware,
  retained evidence, emitted nodes, checker and toolchain binaries) are
  `raw-sha256`. The two never mix, and a validator enforces the
  assignment.
- No generation timestamps in canonical/digested bytes. Semantic instants
  (admission, expiration, evidence acquisition) are canonical data fields
  in UTC RFC 3339 (`YYYY-MM-DDTHH:MM:SSZ`); nondeterministic generation
  metadata never appears in canonical bytes.
- Machine-local paths and proprietary bytes never appear in any canonical
  artifact. Logical identities, hashes, and evidence pointers only.

### Schema migration

A `schema_version` bump fails closed: it ships a total deterministic
translator old→new that preserves atom identity and comparability and
yields the required normalized cross-version delta, or the baseline chain
cannot continue. A migration that changes comparison semantics requires
Accepted architecture-level authority (a revised, Accepted revision of
this Spec at minimum) and is never authorizable by a temporary growth
record. // @ref LLP 0142#three-artifact-proof — fail-closed bump rule

## 2. Typed parameterization

Exact, wildcard-free atoms must survive runtime-variable identifiers.
Schemas admit exactly these parameter kinds, each typed and bounded, and
no other substitution mechanism:

| Kind | Form | Bound |
| --- | --- | --- |
| `boot-minor` | device node whose minor varies per boot | fixed major + declared node class |
| `pid-path` | `/proc/<pid>/...` for a declared process identity | the owning process atom |
| `alloc-index` | allocation-numbered node (dma-buf, heap) | declared node family + max count |
| `instance-suffix` | service/name instance suffix | declared base name + suffix alphabet + max instances |

A parameterized atom compares as its declared family; widening a bound is
growth. Globs, regexes, and opaque passthrough remain forbidden
everywhere. // @ref LLP 0142#gravity-policy — exactness via typed bounds

Params serialize as `?k=v` pairs joined by `&`, keys and values drawn
from `[a-z0-9._-]` (no escaping is possible by construction), pairs
sorted bytewise, duplicate keys rejected. Each kind's keys are closed
and **identity-only** — `boot-minor` → `major`, `class`; `pid-path` →
`proc` (the owning process atom's name); `alloc-index` → `family`;
`instance-suffix` → `base`. Comparable bound data (`max`, `alphabet`)
never enters the id: it lives in the atom object's typed members
(`value`/`unit` compared `numeric-ceiling` for `max`; the typed
`members` set compared `set-subset` for `alphabet` — a parameter-kind
family declares this per-member comparator vector, §6), so narrowing
either bound is an ordinary comparator shrink on a stable id, and delta matching keys atoms by this
identity projection. This closes former Open question 1.

## 3. Registry contract (shared with LLP 0140)

One checked-in registry file, `gravity/registry.json`, carries both
independent classifications for every non-default entry:

1. **Android-contamination zone** (LLP 0142): `clean` is the default and
   is not recorded; explicit entries are `adapter-broker`, `vendor-island`,
   `kernel-firmware`, `target-runtime`, `analysis`, `target-assembly`.
2. **Portable-core membership** (LLP 0140, default-in): exclusions only.

If LLP 0140 never activates, the file stands on LLP 0142's authority and
the membership axis is informational.

The registry file is itself a validated v1 schema:
`schema:"gravity-registry"`, `schema_version:1`, with two collections:
`entries` (path-keyed, sorted by `path`) and `nodes` (emitted-node
entries, keyed by globally unique `node_id`, sorted by `node_id`).
Entries may nest by directory prefix, and the two classification axes
inherit **independently**: a file's zone comes from the deepest
enclosing entry that specifies `zone`, its membership from the deepest
that specifies `membership` — so a clean membership-only child never
overrides a non-clean ancestor's zone. Two entries with the same `path`
fail validation. An entry exists either because its zone is non-clean or
solely to carry a membership exclusion; absence of any enclosing entry
means Android-clean, portable-core-default.

### Entry shape

Each entry: `path` (repo-relative, exact file or directory; no patterns),
optional `zone` (non-clean zones only — a membership-only entry
**omits** `zone` entirely, which is how an Android-clean entry exists
solely to carry a membership exclusion; LLP 0140's current
`backend-window` and `expose-host` exclusions are exactly this shape,
and an explicit `zone: "clean"` is invalid everywhere, so a
membership-only child can never enter the zone-inheritance projection),
optional `membership: "excluded"`, and the zone-specific pin block:

- **Debt zones** (`adapter-broker`, `vendor-island`, `kernel-firmware`):
  `product_contract` (the Expose contract implemented), `admission`
  (Accepted Decision identity: LLP number + blob digest + acceptance
  commit), `leafward: true` (checker-verified).
- **`analysis`:** `rights_determinations` (array of determination
  identities; updated whenever the touched artifact set changes),
  `no_product_edge_check: true` (checker-verified), and, when
  device-executing, `bench_operation_authority` — a `sha256` reference to
  a `schema:"gravity-bench-authority"` v1 artifact carrying signer,
  device identity, privileges, permitted mutations, recovery/rollback,
  stop conditions, evidence handling, recorded risk acceptance, expiry,
  revocation reference, and the material-change renewal rule (v1
  verification is digest-pinning per §9's posture).
- **`target-runtime`:** `bring_up_function` (short declared purpose),
  `historical_provenance` (array of lane-document identities — provenance
  only, never operative authority), and `operative_authority` — an array
  **keyed per device/package closure**, each element
  `{closure, authority}` where `authority` is Accepted LLP 0138's Stage0
  rules (interim, frozen legacy set only) or an Accepted per-device
  Decision identity. Per-key status is independent: one source entry may
  be re-authorized for one device and interim for another, and the
  stronger key's status never bleeds over.
  // @ref LLP 0142#terminology — provenance vs operative authority
- **`target-assembly`:** `manifest_contract: true` (the builder is
  wrapped and emits a §10 canonical manifest per invocation) or
  `manifest_pending: true` — a typed interim state valid only until the
  manifest mechanism lands (LLP 0146 Phase 5): a pending entry passes
  registry validation but fails any packaging or qualification run.
  Per-image manifests are content-addressed artifacts outside the
  registry (builders parameterize per invocation); each image binds its
  own manifest through its receipt, the manifest's `builder` field names
  exactly one owner, and the registry pins the contract, not the
  instances. When the builder emits
  target-executing content, `emitted_nodes` lists `node_id` references
  into `nodes`. An emitted-node entry carries `node_id`, `builder` (the
  owning target-assembly entry's `path`; each node is owned by exactly
  one builder, references must resolve, and the builder graph is
  acyclic), `controlling_input` (discriminated: `{path: …}` or
  `{input_id: …}`), `digest` (`raw-sha256`, and it must equal the
  manifest's digest for that node once the manifest exists), its runtime
  zone with that zone's full pin block (for `target-runtime` nodes:
  `bring_up_function`, `historical_provenance`, per-closure
  `operative_authority`), and `frozen` where applicable. The runtime
  zone governs target-executing emitted content; the checker validates
  it against the controlling input's zone and flags a mismatch rather
  than silently accepting either. A builder mixing format work and
  runtime templates declares this subgraph or fails the checker.

### Frozen legacy set

The LLP 0142 `target-runtime` legacy set is enumerated extensionally in
the registry: every frozen entry (builder roots and emitted runtime
nodes) is listed with `frozen: true` and pinned against the acceptance
revision — commit `a57c4c0`'s blob of the LLP 0142 document (the accepted
bytes; note the acceptance record separately pins the earlier reviewed
blob `08a8d36e…`, which is not the frozen-set pin). Entries not
in that enumeration are not legacy; from LLP 0142's `Accepted` onward
they require an Accepted per-device admission Decision.

### Target-closure rule

A target package closure admits only `clean`, `adapter-broker`,
`vendor-island`, `kernel-firmware`, and `target-runtime` entries.
`analysis` and `target-assembly` entries in a closure fail the
closed-world check.

## 4. Gravity policy schema (v1)

`gravity/policies/<device>/<subsystem>.policy.json` — one per
device-level substrate or device/subsystem backend. Human-reviewed.

Required fields: `schema:"gravity-policy"`, `schema_version:1`, `device`,
`subsystem`, `backend`, `owner`, `governing_decision` (Accepted identity),
the four orthogonal posture axes with their closed, ordered domains —
`substrate_tier` (`1 < 2 < 3 < 4`; lower is the shrink direction),
`distribution_posture` (`research < community < shipping`, per LLP
0137's axis), `support_tier_0059` (`Basic < Community < Supported <
Reference`, per LLP 0137's low→high crosswalk), `product_bar_0104`
(`bring-up < A < B < C`, where `bring-up` is this Spec's name for the
below-Bar-A state, not an LLP 0104 bar) — each compared by `posture-ceiling` on its
declared order, unlisted or cross-axis pairs incomparable (growth),
validated jointly under LLP 0142's union-of-restrictions rule and LLP
0137's versioned cross-axis admissibility mapping, which the validator
encodes in full: Tier 4 never `Supported`/`Reference`; `Community` =
the LLP 0059 Community suite unioned with Bar A (neither subsumes the
other); `Supported` = Bar B plus the required Bar C subset; `Reference`
= Bar B plus minimum Bar C with native-only critical subsystems;
combinations outside the mapping fail validation. `mode`
(`oracle | handoff | resident`),
`product_contract`, `envelope`, `non_vendor_implementation` (named), 
`scenario_corpus` (manifest digest; grow/strengthen-only),
`conformance_suite` (identity), `support_ceiling`, `update_security_owner`,
`exit_trigger` (removal, demotion, or retirement rule), `exceptions`
(sorted array of `{id, digest}` — records themselves are separate
immutable files).

`envelope` is the admitted maximum across the LLP 0142 Ledger B
dimensions, as atoms (§6): `artifacts`, `processes`, `ipc`,
`properties_files`, `hardware_authority`, `privilege`, `kernel_coupling`,
`resources` (numeric ceilings with units), `update_coupling`,
`policy_ownership`, `migration`, `evidence_posture`, `data_exposure`
(declared observable content classes, retention locations, and the
negative tests proving exclusion).

## 5. Packaged-closure lock and runtime observation schemas (v1)

**Lock** (`*.lock.json`, generated): `schema:"gravity-lock"`, `policy`
(digest), `source_revision`, `checker` (digest), `stock_build_identity`,
`executables` (each: logical id, digest, ELF interpreter, `dt_needed`,
`rpath_runpath`, declared/discovered `dlopen` candidates), `services_config`
(inputs), `entry_points` (process + args), `symbols` (per executable:
digests of the sorted imported and exported symbol sets),
`modules_firmware` (identities), `attestation` (digest of the §9
projection, where Tier 3 applies). No generation timestamps in canonical
bytes; presentation metadata lives in a non-authoritative wrapper.

**Observation** (`*.obs.json`, generated per qualified scenario):
`schema:"gravity-observation"`, `policy` + `lock` digests,
`device_identity`, `stock_kmi_tuple`, `scenario` (corpus manifest digest +
scenario id), `toolchain` (tracer/broker/normalizer/checker digests),
`evidence_items` — one bounded collection replacing parallel per-item
fields: each item carries a stable `item_id`, content pointer +
`raw-sha256` digest (may be private but must be retrievable per the
retention rules), `acquired` (semantic acquisition instant),
`privacy_class`, `retention` (floor/ceiling, floor ≤ ceiling validated),
`claim_channels` (§7), and `completeness` (lattice class id, the lattice
artifact digest it binds to, dropped-event counters; a zero-loss
attestation is a claim within the class's permitted-claim and loss-model
bounds) — plus `footprint` (normalized observed atoms), `resources`, and
`violations`. Evidence age is computed per credited evidence item from its
`acquired` instant; the applicable maximum is the most restrictive across
the policy's posture axes (§7's table keys on `support_tier_0059`;
`distribution_posture: research` policies with no credited claims carry
no age requirement).

## 6. Atoms, comparators, and the baseline chain

**Atom identity:** `dimension/family/name[?params]` with each segment from
a closed grammar (lowercase, `[a-z0-9._-]`, ≤ 128 bytes per segment);
`params` only from §2 kinds. Atom ids are stable across revisions;
renaming is remove+add (growth).

**Atom schema.** An atom is an object, not a bare id: `{id, value?,
unit?, bounds? {lo, hi, lo_inclusive, hi_inclusive}, access? (write |
read | none), members? (typed set), reason, introduced_by (stable authority-record **id**, not
a digest — the id→digest binding lives in the transition record's
`acceptance_or_growth_record`, avoiding a content-hash cycle),
provenance?}` — `provenance` (license, redistribution class, source
identity) is required for artifact-dimension atoms per Ledger B
dimension 1. The policy carries a `families` field: an array of
`{family, comparator, value_type, unit?}` declaring each family exactly
once; per-instance comparator choices are invalid, and the comparator
fixes which optional atom members are required (`numeric-ceiling` →
`value` + `unit`; `range-narrower` → `bounds`; `access-level` →
`access`; `set-subset`/`required-set` → membership only;
`posture-ceiling` → `value` from the declared axis domain;
parameter-kind families instead declare a per-member comparator
vector — `numeric-ceiling` on `value`/`unit` for `max`, `set-subset` on
`members` for `alphabet` — one comparator per bound member;
`lattice-leq` → `value` is the four-channel evidence vector
`{packaged-surface, runtime-behavior, enforcement, integrity}`, each a
lattice class id or `none` (bottom), plus the lattice artifact digest
and `content_version` it binds) — others forbidden.

**Normalized delta:** its own schema (`schema:"gravity-delta"`, v1):
`{added: [atoms], removed: [atom ids], changed: [{id, from, to}]}` with
`from`/`to` full typed atoms, plus `policy_changes: [{field, from, to}]`.
Every top-level policy field is classified: **immutable identity**
(`device`, `subsystem`, `backend` — a change is a new subject);
**authority-bound** (`owner`, `governing_decision`, `product_contract`,
`non_vendor_implementation`, `conformance_suite`,
`update_security_owner`, `exit_trigger` — changes ride
`identity-replacement` or `migration` kinds under the record's
`authority` binding); **derived** (`exceptions` — mechanically recomputed
from the record set, excluded from delta comparison); **ratcheted**
(`mode`: any change is growth via the escalation table's
`escalation_decision`; the four posture axes and `support_ceiling`:
`posture-ceiling`; `scenario_corpus`: grow/strengthen-only per
`required-set`; `families`: a new family is ordinary growth, while
changing an existing family's comparator, value type, or unit alters
comparison semantics and falls under §1's migration authority — never a
growth record). The delta must recompute exactly from the predecessor
and successor policy bytes; a semantic change the delta cannot represent
fails validation.

**Comparators** (per family, declared in the schema, never per-instance):

| Comparator | Rule (successor vs predecessor) |
| --- | --- |
| `set-subset` | successor set ⊆ predecessor set |
| `access-level` | only `write` → `read` → `none` |
| `range-narrower` | value/range/order/retry envelope equal or narrower (inclusive/exclusive declared) |
| `numeric-ceiling` | equal or lower, with declared unit |
| `lattice-leq` | evidence strength equal or stronger in the §7 lattice |
| `required-set` | scenario coverage: required set/hash relation equal or stronger |
| `posture-ceiling` | support/distribution claims equal or lower |

An incomparable change is growth. No dimension offsets another.

**Baseline transition record** (`*.chain.json`): `schema:"gravity-chain"`,
`subject` (stable policy identity: device + subsystem + backend),
`kind` (`genesis | shrink | growth | permanent-growth |
identity-replacement | migration | retirement`), `predecessor_record` (digest of the prior transition
record; absent only for `genesis`), `predecessor_policy` +
`successor_policy` (digests — the record binds the exact policy bytes it
admits; genesis pins the admission Decision in place of a predecessor),
`authority` (LLP blob/section digest + acceptance commit),
`acceptance_or_growth_record` (record id + digest — the binding that
resolves atom `introduced_by` ids), `normalized_delta` (digest), and
`proofs` per this kind matrix: `genesis` → authority only; `shrink` →
lock + complete mandatory observations + conformance + escape test +
physical evidence where the claim is physical; `growth` → the temporary
growth record; `permanent-growth` → the Accepted permanent-debt Decision
pinning the exact delta, support ceiling, re-evaluation triggers, and
demotion/retirement gate (no temporary record, per LLP 0142);
`identity-replacement` → full requalification proofs including
security review and the rights-determination identity; `migration` →
translator digest + cross-version delta; `retirement` → the exit-trigger
evidence. Cross-field equality (subject, policies, delta, authority,
proofs) is validated, and authority-record ids are unique per subject
(validator-checked) so `introduced_by` resolution is well-defined.
**The chain has one live head per subject** — the unique record no other
record names in `predecessor_record`; branching fails, and CI verifies
the checked-in policy equals the live head's `successor_policy`, so a
policy revert against an intact record set fails even on local or
missing-base runs (coordinated record truncation is the base-SHA
comparison's job, per LLP 0142). Git ancestry alone is never authority.

**Debt identity is lineage-declared, detector-enforced.** A genesis
growth record's `debt_root` is the digest of its full domain-separated
normalized delta (not bare ids, so distinct widenings of the same atoms
get distinct roots). Every replacement, split, or merge record MUST
enumerate `constituent_predecessors` (record digests), forming an
explicit lineage DAG with validated relational invariants — a `renewal`
carries `term_ordinal: 2`, preserves its predecessor's `debt_root`,
`policy`, and `original_admission`, starts no earlier than the
predecessor's `expires`, and is the lineage's only renewal; a violation
fails validation. A merge's `debt_root` is the digest of the sorted
constituent `debt_root` set (domain-separated); a replacement or split
inherits its sole constituent's root, a split appending the digest of
its own normalized delta as discriminator, and a validator check
requires every genesis `debt_root` to equal its `normalized_delta`
digest. Identity is what the DAG declares. The family-overlap comparator
is the checker's *detector* for undeclared identity, scoped per device
(cross-subsystem laundering through shared closures is in scope) and
consulting an **append-only debt index** that is never pruned: any
lineage match at any age inherits. If a new record's delta shares any affected atom family
with an indexed record's delta and declares no lineage to it, the record
is identity-ambiguous and fails CI until it either declares the lineage
— inheriting the oldest constituent's clock — or takes the
permanent-debt path. A removal and addition touching the same dimension
anywhere in the indexed history trips the same detector (the rename
case), and the named second reader attests no undeclared rename. The
debt index declares its own bound (65536 entries), exempt from §1's
default array bound.
Replacement, split, and merge records inherit the lineage-wide
`original_admission` (oldest) and `term_ordinal` (maximum); a structural
record declaring `term_ordinal: 1` over existing lineage fails.
Cumulative temporary lifetime per lineage DAG is 180 days of elapsed
time from the oldest constituent's `original_admission`.
// @ref LLP 0142#ratchet-semantics — renewal and lifetime bounds

**Growth/exception record schema** (v1): `schema:"gravity-growth"`, `id`,
`kind` (`genesis | renewal | replacement | split | merge`), `debt_root`,
`constituent_predecessors`, `renews` (predecessor record digest;
`renewal` only), `term_start`, `term_ordinal` (1 or 2 — enforcing the
single 90-day renewal mechanically), `original_admission`, `policy`,
`owner`, `approving_authority` (predelegated class reference),
`predecessor` + `normalized_delta` digests, `reason`, `benefit`,
`alternatives`, `effects` (security/update/performance/product-boundary),
`expires` (mandatory UTC date, term ≤ 90 days) and optional
`expiration_event` (earlier trigger), `deletion_test_not_run_because`
(renewals), `deletion_test`, `rollback`, `disposition` (migration or
device-retirement), `second_reader` (human other than the author, or
fresh distinct-family model review — named per record, including on each
renewal), `escalation_decision` (if the escalation table requires one).
Records are separate immutable files; a renewal is a successor record,
never an edit.

## 7. Evidence lattice (v1, embedded)

v1 fixes a minimal five-class lattice; the companion registry work may
strengthen it (extend-only) without a schema bump:

| Class | Observer | Enforcement point | Trust root | Bypass assumptions | Loss model | Permitted claim |
| --- | --- | --- | --- | --- | --- | --- |
| `declared` | none (static declaration) | none | review | anything can bypass a declaration | n/a | existence of intent only |
| `static-closure` | resolver on artifacts | none | checker digest | runtime behavior unobserved | complete over resolvable static inputs | packaged/linked surface |
| `observed-coop` | tracer/logs a Tier 3 module could influence | none | cooperative | bypassable by kernel-trust code | loss counted, not bounded | artifact consistency, never adversarial integrity |
| `enforced-userspace` | broker/sandbox default-deny | userspace boundary | broker build digest | kernel-trust code out of scope | no silent loss on the enforced surface | surface actually bounded |
| `enforced-attested` | enforced + measured/signed path | boundary + trust chain | measured/signed | per trust-chain statement | no silent loss on the attested surface | promoted security claims |

The lattice is a versioned canonical artifact
(`schema:"gravity-lattice"`, v1) fixing the class table above and the
**claim channels**: `packaged-surface`, `runtime-behavior`,
`enforcement`, `integrity`. Each class serves declared channels
(`static-closure` → packaged-surface; `observed-coop` →
runtime-behavior; `enforced-userspace` → enforcement;
`enforced-attested` → integrity; `declared` → none). `lattice-leq` is
claim-indexed: it compares evidence for the same channel on the strength
order `declared < static-closure < observed-coop < enforced-userspace <
enforced-attested`; classes serving different channels are incomparable
(a product order over the channel vector), and qualification is
cumulative per channel — a policy's evidence posture is the vector of
per-channel minima, so static-closure proof and runtime observation are
both required, never substitutes. Observations bind the lattice artifact
digest (§5) and stay comparable under the digest they bound. The artifact carries two version fields: `schema_version` (structure)
and `content_version` (a monotone integer). **One migration rule:**
every content change bumps `content_version`; a change that alters any
existing comparison outcome is additionally a schema migration under
§1's authority rule; observations compare under the content_version
they bound, and extend-only additions leave prior comparisons valid. Under an
unlocked lab boot chain, completeness attestations top out at
`observed-coop` semantics for anything a Tier 3 module could influence,
following LLP 0137. Scenario coverage and evidence strength are compared
with `required-set` and `lattice-leq`.

**Evidence ages (v1 defaults, keyed on `support_tier_0059`; the expiry
rule in LLP 0142 uses these):** Basic/Community: 365 days · Supported:
180 days · Reference: 90 days; `distribution_posture: research` policies
with no credited claims require none, and the most restrictive
applicable maximum across the posture axes governs. A credited claim
whose evidence exceeds its age, ceiling, or retrievability bound expires
and triggers re-evaluation.

## 8. Generic Tier 3 floor (normative)

For any device admitting pinned stock-KMI vendor kernel modules under an
Accepted per-device Decision:

1. **KMI/ABI evidence.** A GKI kernel on the stock KMI qualifies as in
   LLP 0137; a non-GKI device-patched kernel qualifies only with explicit
   KMI- and ABI-equivalence evidence in the admission Decision.
2. **Per-root pre-load audit.** Every module root's identity (digest) and
   necessity are audited before load; unnecessary roots are not loaded.
3. **Autoload seal.** Autoload policy is sealed before first insertion.
4. **Immutable backing.** Module and firmware backing stores are
   immutable for the session.
5. **Fatal duplicates.** Duplicate insertion (`EEXIST`) is fatal, never
   retried or ignored.
6. **Safe halt.** A mid-sequence failure halts to a declared safe state.
7. **Dual evidence sinks.** Load-transaction evidence lands in two
   independent sinks, both operational before the transaction begins and
   neither depending on loading any module from the closure under test.
8. **Firmware integrity.** Firmware references are integrity-verified
   against the lock.
9. **Signature policy.** The signature policy is qualified and recorded.
10. **Negative tests.** Every rule above has an executable negative test.
11. **Requalification.** Any change to a qualified input or assumption
    voids qualification and requires exact requalification — including,
    non-exhaustively, module set, kernel, KMI, signature policy, firmware
    content, effective parameters, load order, autoload policy,
    boot-chain facts, and the tooling whose digests the §9 projection
    records. Effective parameter values are established by a declared
    readback recorded in the qualification observation, so a change in
    effective behavior is a change in a bound field.

LLP 0137's Nothing contract remains governing for Nothing and is stricter
where it is stricter.

## 9. Path-free Tier 3 semantic attestation

The stock-KMI tooling deterministically emits a canonical JSON
projection (`schema:"stock-kmi-attestation"`, v1) containing:
`kmi_tuple`, `kernel_identity` (release, config digest, compiler
identity), `boot_chain_tuple`, `toolchain` (the digests of the producing
tools), `signature_policy` (the qualified kernel module-signature
enforcement tuple: enforcement mode, accepted algorithms, key-set
digest, lockdown state — with its verification evidence recorded in the
qualification observation), `modules` (per module: logical name, digest,
imported symbol-CRC set digest, exported symbol-CRC set digest, declared
parameters, expected effective parameter values with their
selectors/sources), `load_order` (constraint edges, order-significant),
`autoload_policy` (sealed set digest), and firmware references by
logical id + `raw-sha256` digest. No absolute or
machine-local path appears anywhere; logical ids only. The attestation is
derived deterministically from the recorded toolchain, and the per-device
lock records its digest (§5). **v1 verification is digest-pinning:** the
lock pins the attestation, the transition record pins the lock, and the
chain's authority pins both — no cryptographic signature envelope exists
yet. A signature contract (algorithm, signer identity, key custody, trust
chain, verification policy) is required before the first promoted
security claim; this resolves former Open question 2. Existing
path-bearing audit/copy-plan outputs are inputs to this projection, not
substitutes for it.

## 10. Manifest completeness

The canonical manifest is a v1 schema (`schema:"gravity-manifest"`):
`image_id`, `builder` (owning registry entry), `inputs` (per input:
logical id, digest, zone), `outputs` and `emitted_nodes` (node_id +
digest), `information_sources` (environment, toolchain, network, clock,
randomness — each `declared-and-pinned` with its pin, or `denied`), and
`completeness` (`mode: declarative | read-traced` plus the digest of a
**completeness proof**: `schema:"gravity-completeness-proof"`, v1 —
mode, tool identity digests, invocation identity, the registry revision
as consumed by the check (pre-update), and
the manifest's *core digest*, computed over the manifest with its
`completeness` field removed, so proof and manifest bind without a hash
cycle). It is complete only under a verified mechanism:

- **Declarative inputs** — the builder consumes only inputs declared in a
  checked-in list, executed in a sandbox where nothing else is readable
  and where environment, toolchain identity, network, clock, and
  randomness are each either declared-and-pinned or denied; or
- **Read-traced execution** — every access is traced (including nested
  subprocesses, directory enumeration, symlink resolution, file metadata,
  environment and toolchain identities, network, clock, and randomness
  sources) and any undeclared access fails the build.

Both branches close over every information source. A claimed input list
without a sandbox, or network isolation alone, does not count. The
omitted-input checker fixture exercises a real undeclared read. Nested
builders resolve to the root's declared subgraph; unknown, unowned,
multiply-owned, or multiply-classified entries fail. The registry
carries the complete packaging entry-point inventory; every
target-assembly builder runs through the common packaging wrapper, which
invokes the checker and fails closed if the check is missing or failing,
and downstream consumers reject any image lacking a checker receipt —
`schema:"gravity-receipt"` v1: manifest core digest, checker
`raw-sha256`, result, invocation identity; v1 trust is digest-pinning
(a defense against accidental bypass; adversarial forgery is out of
scope until §9's signature contract lands) — so an unregistered or
wrapper-bypassing packager produces nothing consumable. Externally
produced or stock images enter only through a typed ingestion path: a
declared external-image entry pinning the rights determination and
`raw-sha256`, never a receipt-less side door.

## 11. Checker and fixtures

`./dev check` gains the LLP 0142 gravity steps (zone/dependency,
forbidden-surface, policy validation, closed-world packaging, ratchet
comparison, hard-redline, escape/conformance, report freshness, checker
self-test). Known-bad fixtures live under `tools/gravity-check/tests/`
(Stage0-check precedent) and must fail in the same CI run: a contaminated
crate, an expired record, an undeclared growth, a stale report, an
omitted builder input (real undeclared read), an unknown/unowned/
multiply-owned/multiply-classified manifest entry, a machine-local path,
a redline that an admitted baseline attempts to legalize, a packaging
entry point that skips the checker, and a debt-clock reset attempt
through replacement lineage (split, merge, and renamed-root variants —
the renamed-root fixture exercises the §6 rename detector). Each fixture
asserts the expected diagnostic identity (the specific rule that fired),
paired with a passing valid control, so reject-all or unimplemented
behavior cannot satisfy the suite. Fixtures land with the phase that
implements their mechanism and the complete suite runs at the final
gate (LLP 0146).

## 12. Critical-subsystem list (carrier)

This Spec carries LLP 0142's pinned list — display, GPU/media
acceleration, input, USB, telephony/modem, camera, audio, sensors,
Wi-Fi/Bluetooth connectivity, location, storage/crypto, power/thermal
management — extend-only, with the fail-closed residual rule and
effective-transitive-provider counting as defined there.

## 13. Acceptance criteria

Before `Accepted`: LLP 0001 review (this Spec inherits LLP 0142's
two-family review standard — it defines what growth and shrink mean and
must not be single-reviewed), and Charlie's explicit acceptance. Before
`Active`: the schemas, registry, checker, and fixtures implemented per
LLP 0146 and green in CI.

## Open questions

1. *(resolved in §2: sorted `?k=v&k=v` pairs over `[a-z0-9._-]`.)*
2. *(resolved in §9: v1 is digest-pinning; a cryptographic signature
   contract is required before the first promoted security claim.)*
3. Registry file sharding once entry count grows (single file vs
   per-directory fragments with a digest index).
4. *(resolved: §3's `gravity/registry.json` is normative; tooling lives
   in `tools/gravity-check/`.)*
