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

- **Provider/runtime:** `codex exec` (codex-cli 0.145.0), model `gpt-5.6-sol`, `model_reasoning_effort="ultra"`, read-only sandbox, `--skip-git-repo-check`, fresh session, working directory set to the round-3 capsule; session id recorded on receipt
- **Revision under review:** `llp/0142-android-compatibility-gravity-ratchet.rfc.md` at commit `0733c1d` (rev 3), blob `c3418ffa22dc1e7b29198d025e4cc2c47ae21aff`
- **Topology:** single target, independent dual-family delta round (Fable + Codex), mutually blind
- **Delta protocol:** instructions enumerate the complete rev2→rev3 unified diff and require every concern classified IN-DELTA vs PRE-EXISTING; both round-2 reviews found no PRE-EXISTING MATERIAL concern, so this round tests the rev-3 fixes and re-tests the whole under fresh eyes
- **Capsule:** `git archive` of commit `0733c1d` extracted to a read-only session directory, structurally excluding this target's review artifacts, run journal, and orchestrator notes; capsule content hash `17bdc3037e7a07055a87b52abd747afa2c67645b4c73d76ac572410d7a36432f` (sha256 over sorted per-file sha256s)
- **Instructions:** shared round-3 instruction file (delta enumerated inline), sha256 `fc3db01cff191bf9bffb5e8c45bf9bbcf9ad94ed66b9ba07cef9abe683713c7e`
- **Blindness:** structural for this loop's artifacts (excluded from the capsule); confinement to the capsule directory is instruction-based and therefore self-attested; the reviewer was told which concern areas round 2 raised (in the delta framing) but shown neither round-2 review
- **Reviser:** the orchestrating session produced rev 3 and does not review it

### Verbatim review

*(pending — written verbatim on receipt)*
