# Reviews of LLP 0142 — Codex (OpenAI) family

Review artifacts per LLP 0001 / llp-super-refine. Each round section preserves the received review verbatim; orchestrator notes appear outside the verbatim body.

## Round 1 — 2026-07-24

- **Family:** Codex (OpenAI)
- **Provider/runtime:** `codex exec` (codex-cli 0.145.0), model `gpt-5.6-sol`, `model_reasoning_effort="ultra"`, read-only sandbox, fresh session, working directory set to the review capsule (`--skip-git-repo-check`; codex session `019f97f5-4eb0-7123-bab5-7575df8070da`, ~42 min; a first launch attempt exited immediately on the untrusted-directory check before any model call and is not counted)
- **Date:** 2026-07-24
- **Revision under review:** `llp/0142-android-compatibility-gravity-ratchet.rfc.md` at commit `69df52db77009f3715c05050a379bf05b5abdc47`, blob `9c3ada04b61f9c567e1c0a99ff53efc4921eb9d8` (rev 1: the entering draft with the single authorized `Draft` → `Review` status transition applied)
- **Topology:** single target, independent dual-family round (Fable + Codex), mutually blind
- **Capsule:** `git archive` of commit `69df52d` extracted to a read-only session directory, structurally excluding `llp/reviews/0142*` (none existed at export), run journal, and orchestrator notes; capsule content hash `b1f3c12572ab920cfc91653bb43e26bb08cf19dc8430d4ee7fc8dd41b8847bf4` (sha256 over sorted per-file sha256s)
- **Instructions:** shared round-1 instruction file, sha256 `107ff3856ee0325094df9266fe37462605a8f95bfd67270ea96af7b8e42863d7`
- **Redaction:** none — the capsule is the full tracked repository at `69df52d`; the review runs locally via the Codex CLI under the operator's existing account (external model service; disclosure authorized by the repository owner's standing use of this recipe)
- **Blindness:** structural for this loop's artifacts (excluded from the capsule); confinement to the capsule directory is instruction-based within a read-only sandbox and therefore self-attested
- **Method:** LLP 0001 standard review questions plus MATERIAL/altitude classification and a required binding READY / NOT READY verdict; the reviewer was not shown the round's other review

### Verbatim review

# Review of LLP 0142 — round 1

**Revision reviewed:** blob `9c3ada04b61f9c567e1c0a99ff53efc4921eb9d8`, commit `69df52d`

## Overall assessment

The proposal’s central architecture is strong. In particular:

- separating hard-zero product contamination from nonzero device debt;
- keeping policy, packaged closure, and runtime observations independent;
- using a vector partial order rather than a gameable score;
- distinguishing product, userspace, kernel, and mainline escape;
- preserving LLP 0137 until every obligation is explicitly transferred; and
- treating demotion or retirement as honest outcomes

are all good decisions.

The revision is not ready, however. It has advanced to `Review` despite its own pre-review prerequisites remaining unresolved, and several missing pieces are decision-defining rather than implementation detail.

## Concerns

### C1 — The RFC entered Review before satisfying its own Review-entry gate

**Section:** Acceptance criteria  
**Severity:** MATERIAL

LLP 0142 says:

> “Before moving from `Draft` to `Review`, this RFC must have:
> 1. an exact initial Android-zone/portable-membership registry contract shared with LLP 0140;
> 2. v1 policy, lock, observation, exception, atom/comparator, evidence-lattice, aggregate-device, and baseline-chain schemas complete enough to review;
> 3. a path-free Tier 3 semantic-attestation floor and an owner/approval path for each growth class;
> 4. an obligation-by-obligation LLP 0137 transfer plan …
> 5. a bounded first implementation Plan …”

LLP 0001 defines `Review` as:

> “Draft is complete and undergoing multi-model review.”

Those prerequisites are not present. LLP 0140 explicitly says, “The membership artifact and cfg lint do not exist yet”; LLP 0142 still asks what the Tier 3 projection should be; and the capsule contains no companion gravity schemas, registry, transfer plan, checker, or implementation Plan.

This is not merely process bookkeeping. Atom identity, normalization, comparator behavior, evidence ordering, registry inheritance, and predecessor rules determine what “growth,” “shrink,” and “escape” actually mean.

**Resolution:** Return the RFC to `Draft`, or supply the registry, initial instance, reviewable schema/semantic specification, Tier 3 floor, 0137 transfer matrix, and bounded companion Plan. A companion Spec is preferable to expanding this already 800-line RFC.

### C2 — The standing Tier 3 contract is absent, while the taxonomy is silently broadened

**Section:** Authority and relationship to LLP 0137; Substrate tiers; Runtime enforcement  
**Severity:** MATERIAL

LLP 0142 says:

> “Tier 3 minimum | Generic floor must be completed here or in an Accepted companion Spec”

and defines Tier 3 as:

> “Tier 2 plus pinned stock-KMI vendor kernel modules.”

But it also says:

> “Standing terminology follows LLP 0137”

while LLP 0137 defines Tier 3 more narrowly as:

> “GKI plus pinned stock-KMI kernel modules.”

Because LLP 0142’s Tier 2 includes any device-patched kernel, its Tier 3 definition is broader. Its short runtime summary does not carry LLP 0137’s load-transaction invariants: multi-root necessity auditing, pre-first-insertion autoload sealing, immutable backing, fatal `EEXIST`, mid-sequence safe halt, two independent evidence sinks, firmware integrity, and executable negative tests.

**Resolution:** Put the complete generic Tier 3 floor in this RFC or an atomically Accepted companion Spec. State explicitly whether non-GKI device-patched kernels may host stock-KMI modules and, if so, what proves equivalent KMI and load-transaction safety. Nothing must remain under LLP 0137 until a pinned reconciliation proves full coverage.

### C3 — The zone ontology cannot classify existing Android-aware host tooling

**Section:** Android-contamination zone and portable-core membership; Static enforcement  
**Severity:** MATERIAL

LLP 0142 defines only:

> “`clean` by default, or explicitly `adapter-broker`, `vendor-island`, or `kernel-firmware`”

and proposes to:

> “Treat tracked code as Android-clean by default”

while rejecting Android service, property, and path identities in clean source.

Existing host-side analysis tools are Android-aware without being product adapters, islands, or kernel substrates. For example, `tools/usb-trace-oracle/decode.py` explicitly recognizes:

> `"/dev/binder", "/dev/vndbinder", "/dev/hwbinder"`  
> `"/dev/socket/property_service"`

and emits `vendor.binder.opaque` observations. The firmware-extraction tooling likewise consumes stock Android images and `adb`.

A literal implementation either rejects legitimate analysis tooling or invents an unreviewed exception to the proposed ontology.

**Resolution:** Define the checked universe precisely. Either add an `android-aware-host-analysis` role with hard no-package/no-target/no-product-edge rules, or limit the contamination classification to product, target-runtime, and package-closure inputs while separately governing analysis tooling. The initial registry must classify current tools.

### C4 — Reconnaissance lacks a standing first-execution containment floor

**Section:** Three-artifact proof; Runtime enforcement and observation  
**Severity:** MATERIAL

LLP 0142 permits:

> “`strace`, eBPF, audit logs, or a permissive broker [to] discover behavior during authorized reconnaissance, but promotion requires a default-deny boundary”

and only says reconnaissance may not exceed its Accepted safety envelope. It never specifies the minimum contents of that envelope.

LLP 0137 is materially stricter. Its rule begins:

> “The base profile for any island execution is: a dedicated unprivileged UID and GID … all capability sets … dropped; `PR_SET_NO_NEW_PRIVS`; inherited file descriptors closed or sanitized … mount, PID, and network namespaces … a seccomp syscall allowlist … and cgroup CPU, memory, and `pids.max`/rlimit budgets, each with a negative conformance test.”

That floor applies even to non-credit Gate B0 reconnaissance.

**Resolution:** Specify a mechanism-independent minimum containment floor for every Tier 4 execution. Reconnaissance may relax evidence credit and permit a broader predeclared observation envelope, but it must not relax baseline UID/capability/fd/namespace/filesystem/device/network/seccomp/resource containment or owner risk acceptance.

### C5 — Temporary-growth authority and renewal semantics are undefined

**Section:** Structural growth; Growth escalation  
**Severity:** MATERIAL

The core rule allows debt growth through an expiring record. Such a record contains:

> “owner, approving authority … mandatory UTC expiration date”

and relatively substantial changes—including artifact additions, new reads, callbacks, and resource increases—can use one without an Accepted Decision.

The RFC itself acknowledges the missing decision by requiring before Review:

> “an owner/approval path for each growth class”

It also defines no maximum duration, renewal rule, cumulative temporary envelope, or rule preventing serial replacement records from making “temporary” debt permanent.

**Resolution:** Define which authority may approve each class, how the genesis Decision delegates that authority, the maximum duration and cumulative envelope, and renewal semantics. Recommended rule: a record may exercise only a predelegated class and envelope; extension or replacement beyond one bounded term requires a revised Accepted per-device Decision.

### C6 — Initial admission and aggregate escalation do not prevent a compat-first platform

**Section:** Gravity policy; Hard redlines; Consequences  
**Severity:** MATERIAL

LLP 0142 says:

> “Initial baselining requires an Accepted admission Decision”

and claims that this addresses:

> “a bloated first baseline.”

It generates a per-device aggregate, but its architecture-level redline only prohibits:

> “A shared Android runtime or service plane for multiple unrelated HALs.”

LLP 0089 distinguishes targeted fallback from the point where Android becomes:

> “the default provider for major hardware services on many devices”

and calls that:

> “a qualitatively different strategy [that] should not be adopted accidentally.”

A sequence of Accepted subsystem genesis Decisions can admit modem, camera, audio, sensors, and other islands without ever violating the shared-runtime redline. The aggregate reports the result but triggers no architectural escalation. An Accepted label is an authority mechanism, not a substantive eligibility predicate.

**Resolution:** Add initial-admission criteria—blocked native path or explicit native-disproof evidence, alternatives, resource/security/update/maintenance measurements, and a promotable-vs-reconnaissance distinction. Add categorical device/fleet tripwires requiring a superseding architecture RFC when compatibility becomes the default for multiple critical services or across a material device class. This need not be a scalar score.

### C7 — The claimed standing rights floor omits LLP 0137’s affirmative gate

**Section:** Provenance, rights, and distribution  
**Severity:** MATERIAL

The authority table claims:

> “Update/security ownership, replacement, demotion, shipping, and rights | Standing floor here”

but the operative section only says:

> “a growth record never substitutes for execution or redistribution rights”

and adopts LLP 0118’s four-bucket classification.

LLP 0137’s persistent rule is substantially stronger:

> “the owner-signed lawful-source and modified-environment determination is required from the first Expose-controlled action on any proprietary artifact — acquisition, extraction, static analysis, selection, packaging, Stage0 module loading, and execution alike.”

It also covers tool/provider exposure, evidence handling, second-operator access, and legacy evidence.

**Resolution:** Add the affirmative pre-action rights determination as a standing floor, including approving authority, modified-environment restrictions, tool/provider exposure, evidence handling, legacy-evidence disposition, and second-operator limitations. Clarify that every distribution of proprietary material requires verified rights regardless of support-tier terminology.

### C8 — “Completeness attestation” has no trust model for Tier 3

**Section:** Runtime observations; Runtime enforcement  
**Severity:** MATERIAL

LLP 0142 requires:

> “content-addressed retained raw evidence, zero-loss/completeness attestation”

while recognizing:

> “Tier 3 modules remain inside the kernel trust boundary.”

LLP 0137 carefully limits the corresponding claim:

> “under the unlocked lab boot chain it provides artifact consistency, not adversarial integrity.”

A Tier 3 module can influence in-kernel tracing and userspace observation. The RFC therefore cannot use one undifferentiated “completeness” claim for cooperative measurement, enforcement completeness, and adversarial evidence integrity.

**Resolution:** Define the threat and epistemic model in the evidence lattice. Each evidence class should state its observer, enforcement point, trust root, bypass assumptions, loss model, and permitted claim. Tier 3-influenced observations should be labeled non-adversarial unless independently authenticated; promoted security claims need a measured/signed trust path or an explicit limitation.

### C9 — Retained raw evidence lacks a data-governance rule

**Section:** Runtime observations; Provenance, rights, and distribution  
**Severity:** MATERIAL

The RFC says raw evidence:

> “may remain private but must be retrievable for qualification”

and may cover:

> “IPC/services, properties, files, mounts, descriptors, broker operations, privileges, network, crashes, and recovery.”

For future camera, modem, audio, and sensor scenarios, raw traces can contain sensitive paths, values, identifiers, payload fragments, or user data. “Private and retrievable” is a storage location, not a minimization, access, or retention policy.

**Resolution:** Require synthetic/test-only scenario data by default; payload minimization or redaction; explicit approval for content capture; encrypted access-controlled storage; retention/deletion periods; and evidence manifests that record privacy classification without exposing the content.

### C10 — The Stage0 precedent is overstated

**Section:** Motivation; Static enforcement  
**Severity:** implementation-phase

LLP 0142 says:

> “`./dev check` compares Stage0 recipe failures with a shrink-only baseline.”

The current classifier compares current failures with the checked-in baseline, but does not compare that baseline with its predecessor. The gate even advises contributors to “fix the recipe or baseline it with a reason.” Thus shrink-only is policy guidance, not a mechanically enforced chain.

**Resolution:** Describe Stage0 as a known-failure-diff precedent. Emphasize that LLP 0142’s content-addressed predecessor chain is deliberately stronger.

### C11 — CI coverage wording is broader than repository reality

**Section:** Static enforcement; Product escape  
**Severity:** implementation-phase

The RFC says the checks run on:

> “every push and pull request”

but `.github/workflows/check.yml` runs pushes only for `main`, plus pull requests.

**Resolution:** Say “every push to `main` and every pull request,” or broaden the workflow intentionally.

### C12 — LLP 0140 is misidentified

**Section:** Android-contamination zone and portable-core membership  
**Severity:** implementation-phase

LLP 0142 says:

> “Both RFCs use this one registry if LLP 0140 activates.”

LLP 0140’s metadata says:

> “Type: Principle.”

**Resolution:** Change “Both RFCs” to “both documents” and specify what LLP 0142 does if LLP 0140 never activates.

## Design ideas worth incorporating

1. Use a checked-in coverage matrix mapping every debt atom family to its discovery source, enforcement point, trusted observer, completeness claim, and privacy class.
2. Introduce an explicit compatibility-group concept: tightly coupled subsystems may share support closure only through architecture-level admission and one aggregate envelope, avoiding both silent cross-HAL platforms and wasteful duplicated Android support planes.
3. Keep this RFC architectural; move JSON schemas, comparators, evidence lattice, and canonicalization rules into a companion Spec, and execution sequencing into a companion Plan.

## Recommended next step

Return the RFC to `Draft`; land the registry and schema Spec, generic Tier 3 and reconnaissance floors, growth-authority model, initial-admission/aggregate escalation rules, rights gate, evidence trust/privacy model, and the LLP 0137 transfer matrix; then request another blind review on the resulting exact revision.

VERDICT: NOT READY


## Round 2 — 2026-07-24 (delta round)

- **Provider/runtime:** `codex exec` (codex-cli 0.145.0), model `gpt-5.6-sol`, `model_reasoning_effort="ultra"`, read-only sandbox, `--skip-git-repo-check`, fresh session, working directory set to the round-2 capsule (codex session `019f9808-e4ce-7640-b470-3c6f07b8ebd4`, ~66 min)
- **Revision under review:** `llp/0142-android-compatibility-gravity-ratchet.rfc.md` at commit `93b51afd` (rev 2), blob `cfc1f9c17cf2447deb8e6146d09941c6e0fadb97`
- **Topology:** single target, independent dual-family delta round (Fable + Codex), mutually blind
- **Delta protocol:** instructions enumerate the complete rev1→rev2 unified diff and require every concern classified IN-DELTA vs PRE-EXISTING; convergence per the LLP 0010 §2 addendum if no family reports a MATERIAL concern in pre-existing text
- **Capsule:** `git archive` of commit `93b51af` extracted to a read-only session directory, structurally excluding this target's review artifacts, run journal, and orchestrator notes; capsule content hash `97acee0c39cbe82701175b1f562fa4d0b807235b4cdf8af7f02859171f5ba5b2` (sha256 over sorted per-file sha256s)
- **Instructions:** shared round-2 instruction file (delta enumerated inline), sha256 `6989a323e150678859a7fd58b7b984dac2bdc1623ff6ccce78c61f183428059f`
- **Blindness:** structural for this loop's artifacts (excluded from the capsule); confinement to the capsule directory is instruction-based and therefore self-attested; the reviewer was told which concern areas round 1 raised (in the delta framing) but shown neither round-1 review
- **Reviser:** the orchestrating session produced rev 2 and does not review it

### Verbatim review

# Review of LLP 0142, rev 2

**Revision reviewed:** blob `cfc1f9c17cf2447deb8e6146d09941c6e0fadb97`, commit `93b51af`.

Rev 2 is substantially stronger: the three-artifact separation, reconnaissance floor, Tier 3 block pending a companion Spec, data-exposure dimension, and evidence trust typing are sound directions. Repository claims about Stage0, `./dev check`, Ubuntu CI, and current `product/**` cleanliness are accurate.

However, unresolved material defects remain in the delta. I consulted no prior review artifacts or external sources.

## Concerns

### C1 — `host-analysis` has no coherent classification or authority path

**Section:** Android-contamination zone and portable-core membership  
**Severity:** MATERIAL  
**Classification:** IN-DELTA

> “`host-analysis` covers Expose-owned host-side analysis, extraction, and bench tooling…”  
> “Product code may not depend on it, it may not enter any target package closure, and it exports no product contract.” (`0142:181–185`)

But:

> “Every non-clean entry is exact, wildcard-free, leafward in the dependency graph, tied to an Expose product contract, and pinned to Accepted admission authority.” (`0142:195–197`)

These requirements conflict. Pre-admission analysis commonly produces the evidence needed to obtain admission authority, while the class explicitly exports no product contract. The repository also disproves the “host-side” boundary for the RFC’s named example: `tools/usb-trace-oracle/scenario.sh` begins:

> `#!/system/bin/sh`  
> `# Capture a stock Android USB HAL trace bundle for LLP 0132.`

It executes on stock Android and locates vendor HAL processes. Likewise, the proposed composition-root exception says the root “carries no Android types or semantics itself,” while `scripts/build-nothing-phone-boot-image.sh` explicitly states:

> “the bootloader expects Android boot image structures on target devices”

**Resolution:** Define separate zones and authority rules for non-product analysis collectors, including device-side collectors, and for Android-aware image/build tooling. Analysis tooling should require provenance/rights authority and no-product-edge rules, not a product contract or prior per-device admission. Reconcile composition roots with the blanket “leafward” rule.

### C2 — The aggregate architecture tripwire is not decidable and is fleet-evadable

**Section:** Gravity policy  
**Severity:** MATERIAL  
**Classification:** IN-DELTA

> “Vendor islands becoming the default provider for a third critical subsystem on one device, or for the same critical subsystem across more than one supported device class, is an architecture-level event…” (`0142:471–475`)

Neither `critical subsystem`, `default provider`, nor `device class` is defined. LLP 0089 instead describes the dangerous transition as:

> “The Android environment becomes the default provider for major hardware services on many devices.” (`0089:48–52`)

Elsewhere in the corpus, “device class” denotes form factors such as phone versus laptop. Under that reading, one compatibility backend could become the default across arbitrarily many phone models without triggering escalation.

**Resolution:** Define the counted subsystem set, default-provider test, supported posture, and whether the fleet unit is a SKU, model, family, or form factor. The threshold must cover repetition across supported devices, not merely form-factor classes; ambiguous classifications should escalate.

### C3 — A schema bump can bypass the ratchet without a comparable delta

**Section:** Three-artifact proof / Ratchet semantics  
**Severity:** MATERIAL  
**Classification:** IN-DELTA

> “A schema version bump ships a deterministic translator proving envelope equivalence for existing baselines; a bump without one is growth.” (`0142:427–428`)

But successors must pin:

> “normalized-delta digest. CI follows this content-addressed chain…” (`0142:533–537`)

Without a cross-schema mapping, the checker cannot determine which old atoms were retained, removed, narrowed, or widened, so it cannot produce the required normalized delta. Merely naming the change “growth” is insufficient, especially because ordinary temporary growth records can authorize growth.

**Resolution:** Fail closed unless a total deterministic migration preserves comparability. A semantics-changing schema migration needs an explicit cross-version mapping and appropriately high Accepted authority; it must not be authorizable through an ordinary temporary growth record.

### C4 — `Active` may omit the evidence-trust machinery required for the first backend

**Section:** Runtime observations / Acceptance criteria  
**Severity:** MATERIAL  
**Classification:** IN-DELTA

The authority section says:

> “`Active` requires the registry, schemas, checker, baseline-chain validation, and escape test to be implemented.” (`0142:87–89`)

The evidence rule requires:

> “the evidence lattice records each class’s observer, enforcement point, trust root, bypass assumptions, loss model, and the claim it may support.” (`0142:506–509`)

Yet the Active gate permits:

> “a minimal v1 MAY defer the evidence-lattice and aggregate-device schemas until a second subsystem or device exists…” (`0142:921–923`)

LLP 0001 defines `Active` as “Fully implemented in the codebase.” This exception permits the first backend to qualify or promote without machine-readable trust typing and permits an incomplete architecture to become Active.

**Resolution:** Require the evidence-lattice schema and enforcement before any LLP 0142 qualification or promotion. The aggregate-device schema may be deferred only until before a compatibility group, second subsystem, or second device is admitted.

### C5 — Retained-evidence privacy lacks valid capture and expiry semantics

**Section:** Runtime observations  
**Severity:** MATERIAL  
**Classification:** IN-DELTA

> “capturing real user or environmental content requires explicit owner approval recorded in the policy”  
> “retained raw evidence lives in encrypted, access-controlled storage with a declared retention period” (`0142:515–521`)

Elsewhere:

> “Raw evidence may remain private but must be retrievable for qualification.” (`0142:501`)

Policy-owner approval is not a sufficient authority model for content belonging to users, callers, bystanders, or other data subjects. A “declared retention period” also has no defined maximum, deletion action, or consequence for qualification when the raw evidence ceases to be retrievable.

**Resolution:** Default to synthetic content. Where real content is unavoidable, require documented data-subject consent or another applicable lawful/ethical basis in addition to project approval. Define class-specific retention ceilings, deletion verification, and whether expiry invalidates qualification or triggers requalification.

### C6 — Temporary growth can be renewed indefinitely

**Section:** Structural growth  
**Severity:** MATERIAL  
**Classification:** IN-DELTA

> “a record’s initial term is at most 90 days; one renewal is possible and must record why the deletion test was not executed. A further extension — or a replacement record covering the same normalized delta — requires either executing the deletion test or escalating to the permanent-debt path.” (`0142:597–603`)

Only the initial term is capped; the renewal term is not. More importantly, merely executing the deletion test—even if it fails and proves the debt remains—unlocks a further extension. The exact-“same normalized delta” guard is also avoidable by splitting, merging, or slightly expanding equivalent debt into replacement records.

**Resolution:** Cap both the renewal term and total temporary lifetime. A failed deletion test must force the permanent-debt path rather than authorize another extension. Track cumulative temporary age by affected atoms or semantic overlap so record churn cannot reset the clock.

### C7 — The retrospective cure defeats the affirmative pre-action rights gate

**Section:** Provenance, rights, and distribution  
**Severity:** MATERIAL  
**Classification:** IN-DELTA

> “The rights gate is affirmative and precedes contact.” (`0142:824`)

But:

> “Evidence produced without it cannot seed a policy, lock, observation, or baseline; it is quarantined pending a 0137-style retrospective determination or reacquisition.” (`0142:833–835`)

LLP 0137 restricts retrospective reconciliation to:

> “Legacy evidence already consumed…”  
> “cannot be governed retroactively by a later signature; the rule is prospective.” (`0137:509–512`)

Rev 2 applies the retrospective path to any evidence, including evidence produced after the standing rule takes effect. Future violations can therefore be cured after the fact.

**Resolution:** Limit retrospective reconciliation to evidence predating adoption of the standing rule, using an artifact-specific Accepted record. Post-adoption evidence produced without the gate must remain unusable unless lawfully reacquired and reanalyzed.

### C8 — The standing rights floor weakens two LLP 0137 boundaries

**Section:** Provenance, rights, and distribution  
**Severity:** MATERIAL  
**Classification:** IN-DELTA

Rev 2 requires:

> “the owner-signed lawful-source and modified-environment determination”  
> “The determination names the approving owner…” (`0142:824–832`)

For vendor-island execution, LLP 0137 requires:

> “The project owner’s signed affirmative execution-rights determination…” (`0137:775–780`)

Because LLP 0142 also defines per-policy owners, “owner” does not identify who has rights/legal authority.

Rev 2 also exempts:

> “Pre-Expose platform firmware already resident on a stock device…” (`0142:829–830`)

LLP 0137’s narrower exemption is:

> “Only firmware demonstrably loaded before any Expose-controlled stage…” (`0137:506–509`)

“Resident on a stock device” can include bytes stored on a stock partition but later selected or loaded by Expose.

**Resolution:** Require the project owner or an explicitly predelegated rights/legal authority named by an Accepted Decision. Use LLP 0137’s demonstrably-loaded-before-Expose firmware test verbatim.

### C9 — The pre-Accepted authority criterion conflates two lifecycle gates

**Section:** Acceptance criteria  
**Severity:** implementation-phase  
**Classification:** IN-DELTA

Under “Before `Accepted`”:

> “the owner/approval path for each growth class resolved … bound into the first admission Decision” (`0142:895–904`)

But:

> “Acceptance does not authorize a substrate. It makes these constraints available to future per-device Decisions.” (`0142:908–909`)

The surrounding text makes the intended sequencing recoverable, but the acceptance checklist can be read as requiring a future admission Decision before RFC acceptance.

**Resolution:** Split the checks explicitly: approve the delegation/second-reader contract before RFC acceptance; bind actual named authorities in each admission Decision before that admission takes effect.

## Recommended next step

Keep LLP 0142 in `Review`, resolve C1–C8, clarify C9, and run another delta review. I found no unresolved PRE-EXISTING material concern; the blocking defects above are all introduced or materially altered by rev 2.

VERDICT: NOT READY


## Round 3 — 2026-07-25 (delta round)

- **Provider/runtime:** `codex exec` (codex-cli 0.145.0), model `gpt-5.6-sol`, `model_reasoning_effort="ultra"`, read-only sandbox, `--skip-git-repo-check`, fresh session, working directory set to the round-3 capsule (codex session `019f981e-b8c0-78e2-8c51-f5a204e7f914`, ~54 min)
- **Revision under review:** `llp/0142-android-compatibility-gravity-ratchet.rfc.md` at commit `0733c1d` (rev 3), blob `c3418ffa22dc1e7b29198d025e4cc2c47ae21aff`
- **Topology:** single target, independent dual-family delta round (Fable + Codex), mutually blind
- **Delta protocol:** instructions enumerate the complete rev2→rev3 unified diff and require every concern classified IN-DELTA vs PRE-EXISTING; both round-2 reviews found no PRE-EXISTING MATERIAL concern, so this round tests the rev-3 fixes and re-tests the whole under fresh eyes
- **Capsule:** `git archive` of commit `0733c1d` extracted to a read-only session directory, structurally excluding this target's review artifacts, run journal, and orchestrator notes; capsule content hash `17bdc3037e7a07055a87b52abd747afa2c67645b4c73d76ac572410d7a36432f` (sha256 over sorted per-file sha256s)
- **Instructions:** shared round-3 instruction file (delta enumerated inline), sha256 `fc3db01cff191bf9bffb5e8c45bf9bbcf9ad94ed66b9ba07cef9abe683713c7e`
- **Blindness:** structural for this loop's artifacts (excluded from the capsule); confinement to the capsule directory is instruction-based and therefore self-attested; the reviewer was told which concern areas round 2 raised (in the delta framing) but shown neither round-2 review
- **Reviser:** the orchestrating session produced rev 3 and does not review it

### Verbatim review

# Review — LLP 0142, round 3

**Target revision:** rev 3, blob `c3418ffa22dc1e7b29198d025e4cc2c47ae21aff`

## Overall assessment

The architecture is substantially improved: the two-ledger model, three-artifact proof, typed partial-order ratchet, hard redlines, explicit authority chain, and compatibility-absent escape test form a strong design. Repository checks also support its factual foundation: `product/**` is currently Android-clean, Ubuntu CI runs `./dev check`, and the stock-KMI tooling has the path-bearing state the RFC describes.

I found no PRE-EXISTING material concern. The concerns below are all introduced or materially altered by the rev2→rev3 delta.

## Concerns

### C1 — Target-assembly cannot classify the existing builders it names

**Section:** Android-contamination zone and portable-core membership / Proposed architecture  
**Severity:** MATERIAL  
**Classification:** IN-DELTA

> `target-assembly` covers image, boot, and packaging tooling that assembles  
> Expose for a device: it may know Android packaging structures — boot images,  
> partition layouts — as formats, is the single owner of its image's non-clean  
> edges, and carries no Android runtime semantics into any product contract.

> | Target assembly | Packaging formats only | Single owner of image edges; no runtime semantics |

> Moving or renaming code changes nothing; generated code  
> inherits the zone of the controlling schema/input.

> Android-owned AIDL/HIDL, Binder services, bionic, properties,  
> VINTF-derived configuration, and vendor buffer conventions may exist only  
> inside an admitted adapter or island.

The existing boot-image builders are not format-only. For example, `scripts/build-phase0-init-boot-probe-image.sh:646–677` modifies Android `build.prop`, while lines 743–801 generate a PID-1 wrapper that mounts runtime filesystems, writes state, and hands off to stock `/init`. `scripts/build-pixel-10-pro-xl-init-boot-probe-image.sh:1467–1480` generates `setprop`/`getprop` behavior, and lines 1968–2022 edit Android `init.rc` semantics.

Because generated code inherits its controlling input’s zone, these scripts either place Android runtime semantics in `target-assembly`, contrary to the zone/table and the adapter-or-island rule, or have no valid classification. The nested helper/build delegation used by current builders also makes “one owner per image” undefined unless a target-assembly entry may own a declared helper subgraph.

**Resolution:** Define a root-owned target-assembly subgraph and separate format-only assembly from embedded runtime templates. Generated runtime inputs must belong to an admission-pinned runtime zone—or a newly defined probe/runtime-template zone with equivalent authority and closure rules. Historical builders may instead be explicitly retired before activation.

### C2 — The stock-OS analysis zone lacks a complete dependency and safety contract

**Section:** Android-contamination zone and portable-core membership / Acceptance criteria  
**Severity:** MATERIAL  
**Classification:** IN-DELTA

> `analysis` covers Expose-owned analysis, extraction, and bench tooling —  
> host-side or executing on a bench device's stock OS — that names Android  
> identities (device nodes, properties, stock images, `adb`) as observed data  
> rather than as dependencies.

> Running a collector under the stock OS is not Tier 2–4 substrate execution,  
> but every proprietary artifact it touches is subject to the rights floor  
> below, and applicable per-device bench-safety rules still govern.

> An `analysis` entry instead pins the  
> provenance/rights determinations governing what it touches plus a verified  
> no-product-edge check

The named exemplar, `tools/usb-trace-oracle/scenario.sh`, actually depends on stock Android: it runs under `/system/bin/sh`, requires root, resolves vendor service names, uses stock commands, attaches `strace` to a proprietary HAL, writes trace/log markers, clears logcat, and captures system-wide evidence. Those are legitimate analysis-only dependencies, but they are not merely observed strings.

More importantly, excluding such execution from Tier 2–4 removes the admission requirement while the analysis-entry invariant pins no mandatory device-safety authority. “Applicable” allows the empty case. The acceptance reconciliation list also omits Active LLP 0132, which directly governs this collector under older rights, privacy, and retention rules:

> reconciled authority notes in LLP 0002, LLP 0016, LLP 0039, LLP 0059,  
> LLP 0089, LLP 0133, LLP 0137, LLP 0138, and LLP 0140.

**Resolution:** Permit exact, declared Android/stock-runtime dependencies inside `analysis` solely for collection. Any device-executing entry must pin a scoped bench-operation authority covering device identity, privileges, mutations, recovery/rollback, stop conditions, evidence handling, and risk acceptance. Reconcile LLP 0132 before acceptance and state how its existing captures transition.

### C3 — The standing Tier-4 containment floor retains supplementary-group privilege

**Section:** Runtime enforcement and observation  
**Severity:** MATERIAL  
**Classification:** IN-DELTA

> every Tier 4 execution including first reconnaissance: dedicated unprivileged  
> UID/GID, all capability sets dropped, `no_new_privs`, sanitized inherited  
> descriptors, mount/PID/network namespaces, a seccomp allowlist

> This floor is a minimum modeled on LLP 0137's base profile, not  
> an exhaustive profile.

Accepted LLP 0137’s base profile instead requires:

> a dedicated unprivileged UID and GID with supplementary groups  
> cleared

It also requires a seccomp allowlist synchronized across all threads. Changing primary UID/GID does not clear supplementary groups; retained Android groups can preserve DAC access to files, sockets, or devices despite the claimed privilege drop. A filter that does not cover every current and future thread similarly leaves an execution path outside the syscall boundary.

**Resolution:** Require supplementary groups to be cleared and require all current and future island threads to be under the allowlist before vendor execution. TSYNC may remain an implementation choice if an equally strong pre-exec inheritance construction is proven.

### C4 — The critical-subsystem tripwire omits power and thermal control

**Section:** Gravity policy  
**Severity:** MATERIAL  
**Classification:** IN-DELTA

> Aggregate growth has categorical tripwires over the critical-subsystem list  
> this RFC pins: display, input, telephony/modem, camera, audio, sensors,  
> Wi-Fi/Bluetooth connectivity, location, and storage/crypto (the companion  
> Spec may extend this list, never shrink it).

Power and thermal management are absent even though LLP 0059 identifies mobile power management as a system-level, per-SoC critical domain. A vendor island can supply the low-level power/thermal mechanism while Expose retains policy, so the hard redlines do not necessarily prohibit it.

A device defaulting to vendor islands for modem, camera, and power/thermal would therefore carry three major hardware domains—including an always-on coordinator—while the tripwire counts only two. Optional later extension by the Spec does not close the standing base case.

**Resolution:** Add power/thermal to the pinned list and explicitly decide the treatment of GPU/media acceleration and USB, or define a fail-closed residual category for any other platform-critical default island. The companion Spec should also count the effective transitive provider selected through adapters and automatic fallback routing.

### C5 — The 180-day debt clock is not derivable from required record data

**Section:** Structural growth  
**Severity:** MATERIAL  
**Classification:** IN-DELTA

> Replacement records that split,  
> merge, or modestly expand substantially the same debt inherit the oldest  
> constituent record's clock; cumulative temporary lifetime per debt is 180  
> days.

The required growth-record fields include:

> stable identifier and affected policy

and:

> owner, approving authority, predecessor digest, and exact normalized-diff  
> digest

They include no immutable debt-root identity, constituent-record lineage, or original admission instant. “Substantially the same debt” is also undefined and has no fail-closed ambiguity rule.

At day 179, a property dependency could be replaced by a semantically equivalent broker operation with a new atom and record ID. CI cannot determine from the required data that the new record inherits the old clock. It is also unclear whether 180 days means elapsed time since first admission or the sum of authorized intervals.

**Resolution:** Give debt atoms immutable root/lineage identities; require replacement records to enumerate constituent predecessors and original admission times; define the clock calculation; and require ambiguous semantic replacements to inherit the oldest clock or enter the permanent-debt path.

### C6 — Credited qualification can outlive its deleted raw proof

**Section:** Runtime observations  
**Severity:** MATERIAL  
**Classification:** IN-DELTA

> Raw  
> evidence may remain private but must be retrievable for qualification.

> retained raw  
> evidence lives in encrypted, access-controlled storage with per-class  
> retention ceilings, verified deletion, and a declared retention floor for  
> credited evidence; raw evidence that becomes irretrievable before that  
> floor invalidates the qualification it supported

The RFC defines no minimum floor, no `floor <= ceiling` invariant, and no validity rule after the floor. Under the literal new rule, a zero or short floor permits deletion at the ceiling without saying whether qualification expires. Evidence deletion/expiry is also absent from the re-evaluation triggers, while Open Question 8 still leaves maximum evidence age unresolved.

This makes the Summary’s promise that CI rejects stale evidence undecidable and permits a credited claim to survive after its auditable completeness proof is gone.

**Resolution:** Make claim validity explicitly coextensive with a defined evidence-validity interval; validate floor/ceiling consistency; and automatically expire qualification on deletion, ceiling expiry, or evidence-age expiry unless the Accepted Spec affirmatively defines a retained normalized artifact as sufficient for that exact claim.

### C7 — The firmware rights exemption is artifact-wide rather than action-scoped

**Section:** Provenance, rights, and distribution  
**Severity:** MATERIAL  
**Classification:** IN-DELTA

> the project-owner-signed lawful-source and  
> modified-environment determination — or one signed by a rights/legal  
> authority explicitly predelegated in an Accepted Decision — is required  
> before the first Expose-controlled action on any proprietary artifact:  
> acquisition, extraction, static analysis, closure resolution, selection,  
> packaging, loading, and execution alike. Only firmware demonstrably loaded  
> before any Expose-controlled stage is exempt

Literally, firmware once loaded by a bootloader or stock stage is exempt as an artifact. That can be read to exempt later Expose-controlled dumping, analysis, packaging, reloading, or execution of the same bytes—the actions the preceding sentence deliberately gates.

**Resolution:** Exempt only the unavoidable in-situ presence or continued use of the already-loaded firmware instance. Any later Expose-controlled acquisition, extraction, copying, analysis, selection, packaging, redistribution, reload, or separately controlled execution must still require the determination.

### C8 — Current builders lack the required owner manifests

**Section:** Static enforcement  
**Severity:** implementation-phase  
**Classification:** IN-DELTA  
**Verdict impact:** none independently

> a `target-assembly` entry pins the image manifest it  
> owns, with exactly one owner per image

> Every image/package builder emits its complete  
> source/artifact manifest.

Current builders generally emit an image hash or path-bearing ad hoc summary rather than a canonical complete source/artifact manifest. This is expected implementation work rather than a defective decision.

**Resolution:** Before `Active`, retrofit canonical manifests and add checker fixtures for nested-builder ownership, proprietary-input rights pins, unknown inputs, multiple owners, and machine-local paths.

## Recommended next step

Revise rev 3 while remaining in `Review`, resolving C1–C7, then run another delta review over those changes. C8 belongs in the bounded implementation Plan and activation gate.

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
- **Provider/runtime:** `codex exec` (codex-cli 0.145.0), model `gpt-5.6-sol`, `model_reasoning_effort="ultra"`, read-only sandbox, `--skip-git-repo-check`, fresh session, working directory set to the round-4 capsule (codex session `019f9839-7db8-7963-8e3d-9ade87cea121`, ~44 min)
- **Revision under review:** `llp/0142-android-compatibility-gravity-ratchet.rfc.md` at commit `cf66f2c` (rev 4), blob `205394964477971d252b7800bb7959f085ac2352`
- **Topology:** single target, independent dual-family delta round (Fable + Codex), mutually blind
- **Delta protocol:** instructions enumerate the complete rev3→rev4 unified diff and require every concern classified IN-DELTA vs PRE-EXISTING
- **Capsule:** `git archive` of commit `cf66f2c` extracted to a read-only session directory, structurally excluding this target's review artifacts and the loop's tracking ticket (`issues/20260725-llp-0142-super-refine-residue.md`); capsule content hash `5eaf46cc9ca61ba1b7fd06716c332baab2d16ef754ae6d611d4e72cca1e85950` (sha256 over sorted per-file sha256s)
- **Instructions:** shared round-4 instruction file (delta enumerated inline), sha256 `54bf65e3d54e1a08804b9381a7fe3f7a16885ff991eb5f5dd7ac713625de256f`
- **Blindness:** structural for this loop's artifacts (excluded from the capsule); confinement to the capsule directory is instruction-based and therefore self-attested; the reviewer was told which concern areas round 3 raised (in the delta framing) but shown neither round-3 review
- **Reviser:** the orchestrating session produced rev 4 and does not review it

### Verbatim review

# Review of LLP 0142 — round 4

**Revision reviewed:** rev 4, blob `205394964477971d252b7800bb7959f085ac2352`  
**Method:** LLP 0001 review standard; full target and governing LLP review; repository tooling, builders, product code, and CI cross-check.

The revised critical-subsystem list, debt-root clock, Tier 4 containment floor, evidence validity rule, and firmware-rights scoping are substantively improved. The following concerns remain.

### C1 — Analysis-zone semantics

**Section:** Android-contamination zone / Proposed architecture  
**Severity:** MATERIAL  
**Classification:** IN-DELTA

> “`analysis` covers Expose-owned analysis, extraction, and bench tooling — host-side or executing on a bench device's stock OS — used solely for collection. It may carry exact, declared Android/stock-runtime dependencies (shells, `adb`, stock commands, service names, root access) for that purpose.”

> “| Analysis/bench tooling | As observed data | No product edge; rights floor governs artifacts touched |”

> “Android-owned AIDL/HIDL, Binder services, bionic, properties, VINTF-derived configuration, and vendor buffer conventions may exist only inside an admitted adapter or island.”

LLP 0132 also records:

> “`tools/usb-trace-oracle/decode.py` exists and decodes the stock synthetic fixture plus `stage0/stage0-events.tsv`.”

The revised definition permits operational stock-runtime dependencies, while the unchanged table limits the zone to observed data and the blanket rule permits the named Android surfaces only in adapters or islands. “Used solely for collection” also excludes the concrete decoder and extraction/static-analysis work the zone is supposed to classify. A checker cannot implement these rules consistently.

**Resolution:** Define `analysis` as collection, extraction, and analysis with no product or target-package edge. Explicitly exclude declared non-target analysis dependencies from the “only inside an admitted adapter or island” rule, and update the table accordingly.

### C2 — Modified-substrate analysis has no zone

**Section:** Android-contamination zone and portable-core membership  
**Severity:** MATERIAL  
**Classification:** IN-DELTA

> “The registry carries two independent classifications:
>
> 1. **Android-contamination zone:** `clean` by default, or explicitly `adapter-broker`, `vendor-island`, `kernel-firmware`, `analysis`, or `target-assembly`.”

> “Every proprietary artifact touched is subject to the rights floor below, and an Expose-modified boot chain leaves this zone entirely, requiring per-device admission authority.”

LLP 0132 explicitly permits:

> “`admitted-stock-equivalent`: a modified image is used only to add observability…”

The registry assigns a static zone to each entry, but rev 4 makes execution context remove the same collector from `analysis` without identifying a replacement. None of the remaining zones describes a collection-only tracer executing on an admitted modified substrate. Admission authority is an additional authorization, not a zone classification.

**Resolution:** Keep such source entries classified as `analysis` while requiring Accepted per-device admission authority for execution on a modified/Tier 2–4 substrate. Alternatively, define an explicit additional zone with complete dependency and packaging rules. LLP 0132 reconciliation must then quarantine, recapture, or properly authorize its KernelSU and modified-image evidence.

### C3 — Bench-operation authority lacks an authorizer

**Section:** Android-contamination zone  
**Severity:** MATERIAL  
**Classification:** IN-DELTA

> “Collection under it is not Tier 2–4 substrate execution, but a device-executing entry must pin a scoped bench-operation authority — device identity, privileges, permitted mutations, recovery/rollback, stop conditions, evidence handling, and recorded risk acceptance.”

> “Entries in the debt zones (`adapter-broker`, `vendor-island`, `kernel-firmware`) are additionally leafward in the dependency graph, tied to an Expose product contract, and pinned to Accepted admission authority. An `analysis` entry instead pins […] its bench-operation authority…”

The new record defines scope fields but not who may grant or sign it, what status makes it authoritative, or when changes or expiry require renewal. Because stock-OS collection is exempted from Tier 2–4 admission, a self-authored record could satisfy the literal gate for root access and live mutations.

**Resolution:** Name the minimum approving actor and instrument, such as a project-owner-signed bounded per-device run authority or an Accepted Decision, together with delegation, expiry, revocation, and material-change rules.

### C4 — LLP 0137 is generalized beyond its authority

**Section:** Target assembly  
**Severity:** MATERIAL  
**Classification:** IN-DELTA

> “The existing probe-image builders embed Android runtime semantics under LLP 0137's admission; from this RFC's perspective they are `legacy-unbaselined`…”

LLP 0137 states:

> “This Decision's normative scope is one device and one spike: the Nothing Phone (4a) Pro bootstrap substrate and a single bounded display-island experiment…”

> “For any other device, subsystem, or later window […] they bind nothing outside this one device and this one window…”

The repository contains builders headed:

> `# Expose OS - Pixel 10 Pro XL footer-aware temporary boot probe image builder`

> `# Expose OS - Pixel 10 Pro XL footer-aware init_boot wrapper probe builder`

The blanket statement therefore overstates LLP 0137’s authority over existing builders and conflicts with this RFC’s own per-device admission rule.

**Resolution:** Identify only the exact Nothing runtime nodes covered by LLP 0137. Require every other builder/runtime subgraph to pin its actual authority or remain inert and be retired; do not blanket-classify it as admitted legacy work.

### C5 — Mixed-builder node identity

**Section:** Target assembly  
**Severity:** implementation-phase  
**Classification:** IN-DELTA

> “Content a builder emits that executes on the target […] is classified by its runtime zone and needs that zone's authority, and a builder mixing both declares a root-owned subgraph separating the two.”

> “Generated code inherits the zone of the controlling schema/input.”

The companion registry contract must specify how embedded runtime templates become independently identified subgraph nodes and how their controlling input is determined. Otherwise generated runtime content can incorrectly inherit `target-assembly`.

**Resolution:** Define per-emitted-node identity, controlling-input provenance, zone, authority, and digest rules, with fixtures for embedded init scripts and property edits.

### C6 — Manifest completeness fixtures

**Section:** Static enforcement  
**Severity:** implementation-phase  
**Classification:** IN-DELTA

> “Every image/package builder emits its complete source/artifact manifest. Every entry resolves to exactly one zone; unknown, multiply classified, or unowned entries fail.”

> “Checked-in known-bad fixtures — […] an unknown or multiply-owned manifest entry, and a machine-local path — must fail…”

The fixture floor does not cover omitted used inputs—the principal way to evade “complete”—or the stated multiply-classified and unowned failure branches.

**Resolution:** Require fixtures for an omitted input/artifact, multiple zone classifications, zero ownership, and multiple ownership.

### C7 — Debt-root clock fixtures

**Section:** Structural growth / Static enforcement  
**Severity:** implementation-phase  
**Classification:** IN-DELTA

> “Replacement records covering the same debt root […] inherit the oldest constituent record's clock, and an ambiguous identity inherits the oldest candidate clock or takes the permanent-debt path.”

> “Checked-in known-bad fixtures — […] an expired record, an undeclared growth […] — must fail…”

The decision is sound, but the self-test floor does not prove that replacement, split/merge lineage, changed root identifiers, or ambiguous identities cannot reset the 180-day clock.

**Resolution:** Require fixtures for replacement, split and merge lineage, attempted root-identity reset, ambiguous candidates, invalid original-admission times, and elapsed lifetime beyond 180 days.

### C8 — Evidence irretrievability trigger

**Section:** Re-evaluation triggers  
**Severity:** implementation-phase  
**Classification:** IN-DELTA

> “Deletion, ceiling expiry, irretrievability, or exceeding the posture's maximum evidence age expires the qualification…”

> “The policy and its authority are re-reviewed on […] retained-evidence deletion or age expiry…”

Irretrievability expires qualification but is omitted from the corresponding re-review trigger.

**Resolution:** Add irretrievability explicitly, and clarify whether “age expiry” includes both retention-ceiling and maximum-evidence-age expiry.

### C9 — Firmware continued-use boundary

**Section:** Provenance, rights, and distribution  
**Severity:** implementation-phase  
**Classification:** IN-DELTA

> “The only exemption is the in-situ presence and continued use of firmware demonstrably loaded before any Expose-controlled stage […] later Expose-controlled […] reloading, or separately controlled execution of those same bytes requires the determination.”

“Continued use” versus “separately controlled execution” needs an operational boundary for Expose-triggered firmware reset, restart, or entry-point selection.

**Resolution:** Define these cases normatively in the companion material and require the rights determination whenever classification is ambiguous.

C1–C4 are unresolved MATERIAL concerns. C5–C9 are implementation-phase concerns and do not independently affect the verdict. I found no unresolved PRE-EXISTING MATERIAL concern.

VERDICT: NOT READY


## Round 5 — 2026-07-25 (delta round, author-authorized)

- **Authorization:** continuation of the author's post-round-3 directive ("do another round or two on it and see if it converges"); this is the second and final authorized round.
- **Provider/runtime:** `codex exec` (codex-cli 0.145.0), model `gpt-5.6-sol`, `model_reasoning_effort="ultra"`, read-only sandbox, `--skip-git-repo-check`, fresh session, working directory set to the round-5 capsule. A first round-5 launch failed mid-run on a transient DNS outage (~337k tokens consumed, no final message produced) and is recorded as a failed response, never counted; this review is from the fresh relaunch under identical capsule and instructions (codex session `019f9882-3781-7830-a343-58684b3458e0`, ~35 min)
- **Revision under review:** `llp/0142-android-compatibility-gravity-ratchet.rfc.md` at commit `00dacf7` (rev 5), blob `a5ac74ee56de73861d36e2a700758c84c4f4c5df`
- **Topology:** single target, independent dual-family delta round (Fable + Codex), mutually blind
- **Delta protocol:** instructions enumerate the complete rev4→rev5 unified diff and require every concern classified IN-DELTA vs PRE-EXISTING
- **Capsule:** `git archive` of commit `00dacf7` extracted to a read-only session directory, structurally excluding this target's review artifacts and the loop's tracking ticket; capsule content hash `65a7db7455d4da672712953cc50e0b9a73502921621f7b77432f358c388dbd3a` (sha256 over sorted per-file sha256s)
- **Instructions:** shared round-5 instruction file (delta enumerated inline), sha256 `1e5306df8ecf8005db8f3944503ba008982c1e1ac5df9f13e597afead875759e`
- **Blindness:** structural for this loop's artifacts (excluded from the capsule); confinement to the capsule directory is instruction-based and therefore self-attested; the reviewer was told which concern areas round 4 raised (in the delta framing) but shown neither round-4 review
- **Reviser:** the orchestrating session produced rev 5 and does not review it

### Verbatim review

# Review of LLP 0142 — round 5

**Revision reviewed:** rev 5, blob `a5ac74ee56de73861d36e2a700758c84c4f4c5df`

## C1 — Incorrect and incomplete legacy authority mapping

**Section:** Android-contamination zone and portable-core membership  
**Severity:** MATERIAL  
**Classification:** IN-DELTA

> “The existing probe-image builders and Stage0 lanes carry their Android runtime semantics under their originating lane documents (LLP 0066/0099/0114/0116; LLP 0137 covers only their stock-KMI module loading, and only for Nothing).”

> “a `target-runtime` entry pins its declared bring-up function and governing authority (originating lane document until re-authorization, Accepted per-device Decision thereafter)”

Current LLP 0099 is the unrelated Draft Research document “Phone as Computer — Convergent Desktop Mode,” which says, “This is a thought experiment, not a commitment.” More decisively, `tools/llp-check/allowlist.txt` identifies the affected LLP 0099 boot references as known-broken references renumbered to LLP 0122. Active LLP 0122 contains the actual Nothing boot and probe findings.

The proposed pin also conflates historical provenance with operative authority. Accepted LLP 0138 directly governs write-capable Stage0 execution and imports additional safety obligations. A registry following rev 5 literally could therefore pin an unrelated Draft while omitting applicable Accepted constraints.

**Resolution:** Replace the stale LLP 0099 lineage with LLP 0122 and add it to Related. Represent historical provenance separately from the complete set of operative authorities, including LLP 0138 and its imported obligations where applicable. Repair the corresponding stale code references during implementation.

## C2 — Accepted-to-Active transition permits grandfathering

**Sections:** Authority and relationship to LLP 0137; Android-contamination zone; Acceptance criteria  
**Severity:** MATERIAL  
**Classification:** IN-DELTA

> “At `Accepted`, its architecture and redlines constrain future admission Decisions, but no backend may claim machine-enforced LLP 0142 conformance. `Active` requires the registry, schemas, checker, baseline-chain validation, and escape test to be implemented.”

> “After this RFC activates, a new `target-runtime` entry requires Accepted per-device admission authority.”

> “at initial-registry landing each is re-authorized by an Accepted per-device Decision, stripped of its target-runtime Android semantics, or retired.”

LLP 0001 distinguishes `Accepted`—approved for implementation—from `Active`—fully implemented. The registry and builder retrofits are prerequisites that may land during that interval.

An entry introduced after the initial registry lands but before the RFC becomes Active is neither one of the rev-5 legacy entries nor “new” after activation. Rev 5 therefore permits it to reach Active under an originating lane document without the required per-device admission Decision.

**Resolution:** Make `Accepted` the authority boundary and `Active` the enforcement boundary. Freeze the legacy set to exact entries present at rev 5, require every other target-runtime addition after acceptance to have Accepted per-device authority, and make the Active gate prove that every target-runtime entry has been re-authorized, stripped, or retired.

## C3 — Undefined companion material can weaken the affirmative rights floor

**Section:** Provenance, rights, and distribution  
**Severity:** MATERIAL  
**Classification:** IN-DELTA

> “The only exemption is the in-situ presence and continued use of firmware demonstrably loaded before any Expose-controlled stage, inventoried separately”

> “Expose-triggered firmware reset, restart, or entry-point selection counts as separately controlled execution unless the companion material defines otherwise, and ambiguity requires the determination.”

These clauses are inconsistent. “Companion material” is undefined and is not constrained to the project-owner or predelegated rights/legal authority that signs the required determination. It can apparently create a second exemption to the stated sole exemption, weakening both this RFC’s affirmative pre-action gate and LLP 0137’s first-Expose-controlled-action rule.

**Resolution:** Remove the generic override. A companion Spec may define technical classification tests, but only the same authorized, artifact-specific signed determination should be able to conclude that a named reset, restart, or entry-point action does not constitute separately controlled execution.

## C4 — Shared source needs per-device authority cardinality

**Section:** Android-contamination zone and portable-core membership  
**Severity:** implementation-phase  
**Classification:** IN-DELTA

> “a `target-runtime` entry pins its declared bring-up function and governing authority”

LLP 0116 records that the same `src/phase0/nothing-builtin-init/expose-init.c` source executes on Nothing and Pixel. The companion registry must therefore not model governing authority as one scalar attached only to a source entry.

**Resolution:** Key authority bindings by entry and device/package closure, allowing the same source entry to carry multiple per-device Decisions.

## C5 — Omitted builder inputs require a completeness mechanism

**Sections:** Android-contamination zone; Static enforcement  
**Severity:** implementation-phase  
**Classification:** IN-DELTA

> “the registry contract defines per-emitted-node identity, controlling-input provenance, and digest rules.”

> “an omitted builder input […] must fail in the same CI run.”

A manifest emitted by an arbitrary shell builder cannot by itself prove that the builder declared every input it read. This is a companion-Spec and implementation issue, not a defective architectural decision.

**Resolution:** Require declarative inputs, hermetic or read-traced execution, or another completeness mechanism, and exercise that mechanism with the required omitted-input fixture.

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
- **Provider/runtime:** `codex exec` (codex-cli 0.145.0), model `gpt-5.6-sol`, `model_reasoning_effort="ultra"`, read-only sandbox, `--skip-git-repo-check`, fresh session, working directory set to the round-6 capsule. Two round-6 launch attempts failed on OpenAI-side 503 outages (circuit-open; ~257k tokens consumed on the first, no final message from either) and are recorded as failed responses, never counted; this review is from the third launch after a 10-minute backoff, under identical capsule and instructions (codex session `019f98a8-55a8-71a2-acae-a742ab4b37a9`, ~28 min)
- **Revision under review:** `llp/0142-android-compatibility-gravity-ratchet.rfc.md` blob `08a8d36ec787e94bb741f4f171f5734f1e5b4131` (rev 6, introduced at commit `15daf14`; capsule taken at `e0a8810`, same blob)
- **Topology:** single target, independent dual-family delta round (Fable + Codex), mutually blind
- **Delta protocol:** instructions enumerate the complete rev5→rev6 unified diff and require every concern classified IN-DELTA vs PRE-EXISTING
- **Capsule:** `git archive` of commit `e0a8810` extracted to a read-only session directory, structurally excluding this target's review artifacts and the loop's tracking ticket; capsule content hash `a4eb4de991b8badeea87de3d50c2c1a1b6bd93a729abf59ed934577de4b445de` (sha256 over sorted per-file sha256s)
- **Instructions:** shared round-6 instruction file (delta enumerated inline), sha256 `015a44916564251ac46f67340f69c4241735adbfc03a17207e2df13bdcb8870a`
- **Blindness:** structural for this loop's artifacts (excluded from the capsule); confinement to the capsule directory is instruction-based and therefore self-attested; the reviewer was told which concern areas round 5 raised (in the delta framing) but shown neither round-5 review
- **Reviser:** the orchestrating session produced rev 6 and does not review it

### Verbatim review

# LLP 0142 round-6 review

**Revision reviewed:** rev 6, blob `08a8d36ec787e94bb741f4f171f5734f1e5b4131`

## Assessment

No unresolved MATERIAL concern remains.

The revision correctly:

- Separates historical lane provenance from operative authority. LLP 0138 and its imported obligations govern current write-capable Stage0 work; the cited lane documents are not Accepted admission Decisions.
- Closes the Accepted-to-Active grandfathering window with: “From `Accepted` onward, any target-runtime addition outside the frozen set requires Accepted per-device admission authority.”
- Preserves the firmware rights floor by allowing only the artifact-specific signed determination—not companion material—to classify a named reset, restart, or entry-point action as outside separately controlled execution.
- Makes complete builder manifests and multiply-classified-entry failures explicit. Retrofitting current builders is substantial but feasible, and the RFC correctly makes it an `Active` prerequisite.
- Keeps `target-runtime` within the ratchet through the global compatibility-debt definition, exact target closures, admission-policy genesis, and generic structural-growth rules. The narrower “debt zones” list adds leafward and product-contract restrictions that intentionally do not fit PID-1 target runtime; it does not create a ratchet exemption.

The full document presents a coherent architecture, a fail-closed implementation sequence, meaningful promotion and retirement rules, and a credible extension of the repository’s existing `./dev check` and Stage0 negative-fixture patterns. No PRE-EXISTING MATERIAL concern was found.

## Concerns

### C1 — Android-contamination registry; implementation-phase; IN-DELTA

> Historical provenance is recorded separately from operative authority:  
> Accepted LLP 0138 and its imported obligations govern write-capable Stage0  
> execution today, and none of the lane documents is an Accepted admission  
> Decision

Later:

> a `target-runtime` entry pins its declared bring-up function, its recorded  
> historical provenance, and its operative authorities — for the frozen  
> legacy set, the lane documents plus Accepted LLP 0138's Stage0 rules until  
> re-authorization

The controlling decision is clear, but the second sentence’s compressed grammar could lead the registry implementation to encode lane documents as operative authorities.

Resolve by assigning the fields explicitly: lane documents populate `historical_provenance`; Accepted LLP 0138 and its imported obligations populate current `operative_authority`; the Accepted per-device Decision supplies post-reauthorization authority.

### C2 — Frozen legacy-set identity; implementation-phase; IN-DELTA

> The legacy set is frozen to the exact entries existing at this revision: the  
> probe-image builders and Stage0 lanes

The repository does not yet have the zone registry, while the RFC distinguishes builder roots from their emitted runtime nodes. The category names alone are not suitable registry identities.

Resolve in the initial registry by pinning the accepted repository revision and enumerating every frozen emitted runtime node with its controlling input, device/package-closure scope, identity, and digest. This is already implied by the `Active` gate and does not undermine the underlying freeze decision.

### C3 — Manifest-completeness mechanism; implementation-phase; IN-DELTA

> Manifest completeness rests on declarative inputs, hermetic or read-traced  
> execution, or an equivalent mechanism the companion Spec defines.

The companion Spec must define these terms strongly enough that a claimed input list or merely network-isolated build cannot count as completeness proof.

Resolve by requiring either a sandbox where only declared inputs are accessible or verified tracing that rejects every undeclared access, including nested subprocesses, directory enumeration, symlinks and metadata, environment and toolchain identities, network, clock, and randomness. The omitted-input fixture should exercise a real undeclared read.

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
