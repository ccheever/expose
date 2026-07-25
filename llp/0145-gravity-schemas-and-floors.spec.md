# LLP 0145: Gravity Registry, Schemas, and Standing Floors

**Type:** Spec
**Status:** Review
**Systems:** Architecture, Android Compatibility, Device Support, Kernel, Build, CI, Security
**Author:** Charlie Cheever / Claude
**Date:** 2026-07-25
**Related:** LLP 0104, LLP 0118, LLP 0122, LLP 0126, LLP 0130, LLP 0132, LLP 0134, LLP 0137, LLP 0138, LLP 0140, LLP 0142, LLP 0146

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
- Canonical form: UTF-8, object keys sorted bytewise, no insignificant
  whitespace, one trailing line feed. Digests are lowercase-hex SHA-256
  over canonical bytes, written `sha256:<hex>`.
- No wall-clock values in canonical/digested bytes. Times that must be
  recorded (admission instants, expirations) are data fields in UTC
  RFC 3339 (`YYYY-MM-DDTHH:MM:SSZ`), never generation timestamps.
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

## 3. Registry contract (shared with LLP 0140)

One checked-in registry file, `gravity/registry.json`, carries both
independent classifications for every non-default entry:

1. **Android-contamination zone** (LLP 0142): `clean` is the default and
   is not recorded; explicit entries are `adapter-broker`, `vendor-island`,
   `kernel-firmware`, `target-runtime`, `analysis`, `target-assembly`.
2. **Portable-core membership** (LLP 0140, default-in): exclusions only.

If LLP 0140 never activates, the file stands on LLP 0142's authority and
the membership axis is informational.

### Entry shape

Each entry: `path` (repo-relative, exact file or directory; no patterns),
`zone`, optional `membership: "excluded"`, and the zone-specific pin
block:

- **Debt zones** (`adapter-broker`, `vendor-island`, `kernel-firmware`):
  `product_contract` (the Expose contract implemented), `admission`
  (Accepted Decision identity: LLP number + blob digest + acceptance
  commit), `leafward: true` (checker-verified).
- **`analysis`:** `rights_determinations` (array of determination
  identities; updated whenever the touched artifact set changes),
  `no_product_edge_check: true` (checker-verified), and, when
  device-executing, `bench_operation_authority` (signer, scope digest,
  expiry).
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
- **`target-assembly`:** `image_manifest` (digest of the canonical
  manifest it owns; exactly one owner per image), optional
  `emitted_nodes`: array of `{node_id, controlling_input, zone, digest}`
  for builder-emitted target-executing content. Emitted nodes are
  independently identified registry nodes classified by their runtime
  zone; a builder mixing format work and runtime templates declares this
  subgraph or fails the checker.

### Frozen legacy set

The LLP 0142 `target-runtime` legacy set is enumerated extensionally in
the registry: every frozen entry (builder roots and emitted runtime
nodes) is listed with `frozen: true` and pinned against the acceptance
revision (commit `a57c4c0`, document blob recorded in
`llp/acceptance-records/2026-07-25-llp-0142-acceptance.md`). Entries not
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
`posture` (`research | community | basic | supported | reference` —
ceilings per LLP 0142/0059/0104), `mode` (`oracle | handoff | resident`),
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
(inputs), `entry_points` (process + args), `modules_firmware`
(identities). No wall-clock in canonical bytes; presentation metadata
lives in a non-authoritative wrapper.

**Observation** (`*.obs.json`, generated per qualified scenario):
`schema:"gravity-observation"`, `policy` + `lock` digests,
`device_identity`, `stock_kmi_tuple`, `scenario` (corpus manifest digest +
scenario id), `toolchain` (tracer/broker/normalizer/checker digests),
`raw_evidence` (content-addressed pointers; may be private but must be
retrievable per the retention rules), `completeness` (per evidence class:
lattice class id + dropped-event counters; zero-loss attestation is a
claim within the class's permitted-claim bound, §7), `footprint`
(normalized observed atoms), `resources`, `violations`, `privacy`
(per-item privacy class; retention floor/ceiling, floor ≤ ceiling
validated).

## 6. Atoms, comparators, and the baseline chain

**Atom identity:** `dimension/family/name[?params]` with each segment from
a closed grammar (lowercase, `[a-z0-9._-]`, ≤ 128 bytes per segment);
`params` only from §2 kinds. Atom ids are stable across revisions;
renaming is remove+add (growth).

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

**Baseline-chain record** (`*.chain.json`): `schema:"gravity-chain"`,
`predecessor` (digest; genesis pins the admission Decision),
`authority` (LLP blob/section digest + acceptance commit),
`acceptance_or_growth_record` (digest), `normalized_delta` (digest of the
canonical atom-level diff). CI follows this content-addressed chain; Git
ancestry alone is never authority.

**Debt identity:** a growth record's `debt_root` is
`sha256(sorted atom ids of the genesis normalized delta)`. Replacement,
split, and merge records enumerate `constituent_predecessors`; the
comparator for "same debt" is overlap of affected atom families in the
normalized deltas. Any overlap → the clock of the oldest constituent is
inherited; ambiguity inherits the oldest candidate clock or takes the
permanent-debt path. Cumulative temporary lifetime per debt root is 180
days of elapsed time from `original_admission`.
// @ref LLP 0142#ratchet-semantics — renewal and lifetime bounds

**Growth/exception record schema** (v1): `schema:"gravity-growth"`, `id`,
`debt_root`, `constituent_predecessors`, `original_admission`, `policy`,
`owner`, `approving_authority` (predelegated class reference), 
`predecessor` + `normalized_delta` digests, `reason`, `benefit`,
`alternatives`, `effects` (security/update/performance/product-boundary),
`expires` (≤ 90 days; one renewal ≤ 90 days with
`deletion_test_not_run_because`), `deletion_test`, `rollback`,
`disposition` (migration or device-retirement), `second_reader` (human
other than the author, or fresh distinct-family model review — named),
`escalation_decision` (if the escalation table requires one).

## 7. Evidence lattice (v1, embedded)

v1 fixes a minimal five-class lattice; the companion registry work may
strengthen it (extend-only) without a schema bump:

| Class | Observer | Enforcement point | Trust root | Permitted claim |
| --- | --- | --- | --- | --- |
| `declared` | none (static declaration) | none | review | existence of intent only |
| `static-closure` | resolver on artifacts | none | checker digest | packaged/linked surface |
| `observed-coop` | tracer/logs a Tier 3 module could influence | none | cooperative | artifact consistency, never adversarial integrity |
| `enforced-userspace` | broker/sandbox default-deny | userspace boundary | broker build digest | surface actually bounded |
| `enforced-attested` | enforced + measured/signed path | boundary + trust chain | measured/signed | promoted security claims |

Ordering: `declared < static-closure < observed-coop <
enforced-userspace < enforced-attested`. Under an unlocked lab boot
chain, completeness attestations top out at `observed-coop` semantics for
anything a Tier 3 module could influence, following LLP 0137. Scenario
coverage and evidence strength are compared with `required-set` and
`lattice-leq`.

**Evidence ages (v1 defaults, per posture; the expiry rule in LLP 0142
uses these):** research: none required · community/basic: 365 days ·
supported: 180 days · reference: 90 days. A credited claim whose evidence
exceeds its age, ceiling, or retrievability bound expires and triggers
re-evaluation.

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
   independent sinks.
8. **Firmware integrity.** Firmware references are integrity-verified
   against the lock.
9. **Signature policy.** The signature policy is qualified and recorded.
10. **Negative tests.** Every rule above has an executable negative test.
11. **Requalification.** Any change to module set, kernel, KMI, or
    signature policy voids qualification; exact requalification required.

LLP 0137's Nothing contract remains governing for Nothing and is stricter
where it is stricter.

## 9. Path-free Tier 3 semantic attestation

The stock-KMI tooling signs a canonical JSON projection
(`schema:"stock-kmi-attestation"`, v1) containing: `kmi_tuple`,
`kernel_identity` (release, config digest, compiler identity),
`boot_chain_tuple`, `modules` (per module: logical name, digest, imported
symbol-CRC set digest, exported symbol-CRC set digest, declared
parameters, firmware references by logical id + digest), `load_order`
(constraint edges), `autoload_policy` (sealed set digest). No absolute or
machine-local path appears anywhere; logical ids only. The attestation is
derived deterministically from tooling whose digests it records, and the
per-device lock references it. Existing path-bearing audit/copy-plan
outputs are inputs to this projection, not substitutes for it.

## 10. Manifest completeness

A `target-assembly` manifest is complete only under a verified mechanism:

- **Declarative inputs** — the builder consumes only inputs declared in a
  checked-in list, executed in a sandbox where nothing else is readable; or
- **Read-traced execution** — every access is traced (including nested
  subprocesses, directory enumeration, symlink resolution, file metadata,
  environment and toolchain identities, network, clock, and randomness
  sources) and any undeclared access fails the build.

A claimed input list without a sandbox, or network isolation alone, does
not count. The omitted-input checker fixture exercises a real undeclared
read. Nested builders resolve to the root's declared subgraph; unknown,
unowned, multiply-owned, or multiply-classified entries fail.

## 11. Checker and fixtures

`./dev check` gains the LLP 0142 gravity steps (zone/dependency,
forbidden-surface, policy validation, closed-world packaging, ratchet
comparison, hard-redline, escape/conformance, report freshness, checker
self-test). Known-bad fixtures live under `tools/gravity-check/tests/`
(Stage0-check precedent) and must fail in the same CI run: a contaminated
crate, an expired record, an undeclared growth, a stale report, an
omitted builder input (real undeclared read), an unknown/unowned/
multiply-owned/multiply-classified manifest entry, a machine-local path,
and a debt-clock reset attempt through replacement lineage (split, merge,
and renamed-root variants).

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

1. Exact serialized grammar for `params` in atom ids (candidate: RFC 3986
   query-ish `k=v` pairs, sorted).
2. Should the v1 lattice's `enforced-attested` class require a specific
   measurement mechanism per SoC family, or stay mechanism-neutral until
   the first promoted security claim?
3. Registry file sharding once entry count grows (single file vs
   per-directory fragments with a digest index).
4. Whether `gravity/` is the right root, or this belongs under
   `scripts/checks/` + `tools/gravity-check/` only.
