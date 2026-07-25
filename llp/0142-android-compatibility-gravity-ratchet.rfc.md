# LLP 0142: Android-Derived Hardware Compatibility Containment and Gravity Ratchet

**Type:** RFC
**Status:** Accepted
**Systems:** Architecture, Android Compatibility, Device Support, Kernel, Runtime, Security, Build, CI, Distribution
**Author:** Charlie Cheever / Codex
**Date:** 2026-07-24
**Revised:** 2026-07-25
**Related:** LLP 0001, LLP 0002, LLP 0004, LLP 0011, LLP 0016, LLP 0039, LLP 0059, LLP 0066, LLP 0089, LLP 0104, LLP 0105, LLP 0108, LLP 0114, LLP 0116, LLP 0118, LLP 0120, LLP 0122, LLP 0126, LLP 0130, LLP 0132, LLP 0133, LLP 0134, LLP 0137, LLP 0138, LLP 0140, LLP 0145, LLP 0146

> **Accepted 2026-07-25.** Owner approval: Charlie Cheever, by direct
> instruction after the llp-super-refine loop converged dual-READY at round
> 6 on the reviewed revision
> (blob `08a8d36ec787e94bb741f4f171f5734f1e5b4131`);
> verdicts and full provenance in
> `llp/reviews/0142-android-compatibility-gravity-ratchet.{fable,codex}.md`).
> This acceptance change applies the criterion-4 reconciliation sweep
> (authority notes in LLP 0002, 0016, 0039, 0059, 0089, 0104, 0118, 0132,
> 0133, 0137, 0138, 0140), adds LLP 0104 and LLP 0118 to criterion 4, and
> applies the two round-6 editorial notes; exact identities are pinned in
> `llp/acceptance-records/2026-07-25-llp-0142-acceptance.md`.

## Summary

Expose may sometimes use Android-derived kernels, vendor modules, firmware, or
userspace components to bring up hardware. This RFC proposes a standing
architecture and enforcement system that prevents those dependencies from
quietly becoming the platform.

The governing rule is:

> **Product contamination stays at zero. Device-specific compatibility debt is
> explicit, measured, and ratcheted: it may shrink through ordinary review, but
> it may not grow without an expiring growth record or an Accepted
> permanent-debt Decision.**

Every admitted Tier 2–4 substrate is represented by three distinct records: a
reviewed **gravity policy**, a generated **packaged-closure lock**, and
scenario-tagged **runtime observations**. Keeping them separate prevents an
incomplete test run from masquerading as a smaller dependency surface. Static
checks constrain source and build dependencies; runtime boundaries constrain
actual processes, IPC, properties, files, devices, operations, privileges, and
resources. A compatibility-disabled product path runs continuously. CI rejects
undeclared growth, expired exceptions, stale evidence, and Android-owned
dependencies above the Expose-owned backend boundary.

This RFC does **not** authorize a HAL, compatibility island, vendor module, or
new device. Those still require the applicable Accepted per-device Decision.
It defines the standing constraints and evidence any such Decision must use.
Accepted LLP 0137 continues to govern the Nothing Phone substrate until an
explicit reconciliation transfers each persistent obligation.

## Authority and relationship to LLP 0137

LLP 0137 is an Accepted, one-device, one-window Decision. It already requires
exact dependency manifests, a real non-vendor implementation, shared
conformance tests, a no-bypass broker, an island-disabled build, exit records,
promotion limits, and a later standing RFC. It also contains a detailed
Nothing-specific Tier 3 kernel-module contract.

This RFC proposes to become the standing cross-device architecture requested by
LLP 0137. It generalizes containment, promotion, provenance, conformance, and
ratchet rules. Even if Accepted, it grants no device, subsystem, execution, or
distribution authority. It does not erase or weaken LLP 0137:

- LLP 0137 remains the authority for its dated Nothing display experiment.
- Every new Tier 2–4 device execution or compatibility subsystem needs Accepted
  per-device admission authority.
- Any Nothing-specific obligation that is more restrictive than this RFC
  remains in force.
- LLP 0137 may not be retired merely because this RFC exists. Its close-out may
  name this RFC as a carrier only after an acceptance review proves that every
  persistent obligation has an Accepted home.
- This RFC introduces no new reset-window workstream. Implementation scheduling
  remains subject to LLP 0138 until that Plan closes.

In particular, the Nothing-specific Tier 3 contract, spike window, admission
gates, and any stricter rule remain in LLP 0137 until an explicit reconciliation
transfers them. A new device or a second subsystem cannot borrow an existing
device's debt budget; it needs its own Accepted admission Decision.

LLP 0137 requires its persistent core to gain an Accepted home by 2026-08-26.
As drafted, this RFC is **not yet its complete carrier**:

| Persistent obligation | Standing treatment | Nothing treatment |
| --- | --- | --- |
| Tier vocabulary, terminology, and eligibility ceilings | Adopt here on acceptance | LLP 0137 until reconciled |
| Tier 3 minimum | Generic floor stated here; complete normative contract in the Accepted companion Spec | LLP 0137 contract remains |
| Island isolation, no-bypass, and conformance | Standing floor here | Stricter display profile remains in LLP 0137 |
| Update/security ownership, replacement, demotion, shipping, and rights | Standing floor here | Device facts and gates remain in LLP 0137 |
| Provenance and rights-determination rules | Standing floor here (affirmative pre-action gate) | Stricter and dated determinations remain in LLP 0137 |
| Remaining window actions and outcome | Not generalized | LLP 0137 only |

The close-out must pin an obligation-by-obligation transfer. Until that atomic
reconciliation exists, LLP 0137 remains governing and may not be Tombstoned.

Lifecycle authority is explicit. In `Draft`/`Review`, this is a proposal. At
`Accepted`, its architecture and redlines constrain future admission Decisions,
but no backend may claim machine-enforced LLP 0142 conformance. `Active`
requires the registry, schemas, checker, baseline-chain validation, and escape
test to be implemented. Existing LLP 0137 work remains under 0137 before and
after activation until its own pinned import; unimported work is
`legacy-unbaselined` only from LLP 0142's perspective and cannot seed an LLP
0142 baseline or promotion claim.

## Motivation

### HAL weight is transitive

A vendor HAL is rarely just the file named in a service manifest. Its effective
weight includes its ELF and dynamic-loading closure, support processes, Binder
or HIDL services, properties, configuration, SELinux-shaped privileges,
allocator and fence conventions, device access, kernel ABI, stock-build
identity, and update relationship.

Disk size is therefore a poor proxy for architectural gravity. A large opaque
library behind one stable, narrow interface can shape less of the product than
a small daemon that requires global properties, Android-owned service graphs,
and product lifecycle changes. Conversely, generic Linux Binder or SELinux use
is not Android contamination merely because Android also uses it. Ownership,
protocol semantics, and dependency direction determine the classification.

### Review alone does not ratchet

LLP 0137 contains strong prose boundaries, but prose does not reveal that a
later change added one library, one Binder service, one writable property, or
one direct device descriptor. Individual additions often look harmless. Their
accumulation produces a shadow platform.

The repository already uses a related pattern elsewhere: `./dev check` diffs
Stage0 recipe failures against a checked-in known-failures baseline. That
gate's shrink-only property is policy guidance, not an enforced chain; the
gravity ratchet needs the same diff discipline made mechanical, extended
across build and runtime evidence.

### Containment and replacement are different claims

Expose can guarantee that product code remains portable. It cannot guarantee
that a particular phone will eventually run without vendor code. A resident
compatibility backend may remain permanent device debt. Device demotion or
retirement is therefore a valid exit; pretending every exception will
eventually be rewritten is not.

The system must distinguish:

1. **Product portability:** can the Expose product run without this backend?
2. **Device portability:** can this hardware perform the function without it?
3. **Mainline readiness:** can the device run without private kernel ABIs and
   stock-KMI modules?

Passing the first does not imply the second or third.

## Goals and limits

The RFC keeps Android authority out of product code, makes device debt
reviewable as exact data, rejects unapproved growth, continuously exercises a
product escape, and turns lawful vendor execution into migration evidence. It
keeps kernel lineage, kernel modules, firmware, and vendor userspace separate,
with honest permanent-debt, support, and retirement outcomes.

It does not ban all firmware or Android-derived kernels, pretend userspace
contains kernel modules, require every dependency to be rewritten, authorize
Android app compatibility, adopt an Android lifecycle/runtime, collapse debt
into one score, treat host evidence as physical evidence, or add work to LLP
0138 outside that Plan's rules.

## Terminology

### Android-derived dependency

Any kernel, module, firmware, executable, library, interface, service,
configuration, or behavior imported from an Android device-support stack. The
term describes provenance and coupling, not licensing; open Android common
kernel code and proprietary HAL binaries both qualify.

### Android-contamination zone and portable-core membership

Expose-owned contracts and implementation that define compositor behavior,
scene transactions, input, semantics, application/runtime integration,
permissions, lifecycle, storage, and public SDK behavior.

The registry carries two independent classifications:

1. **Android-contamination zone:** `clean` by default, or explicitly
   `adapter-broker`, `vendor-island`, `kernel-firmware`, `target-runtime`,
   `analysis`, or `target-assembly`.
2. **Portable-core membership:** portable or target-specific under LLP 0140's
   default-in model.

A host tool may be Android-clean but non-portable; a device adapter is both
non-portable and Android-aware. Today all `product/**` code is Android-clean,
even where LLP 0140 excludes a host backend from its portable core.

`analysis` covers Expose-owned analysis, extraction, decoding, and bench
tooling — host-side or executing on a bench device's stock OS — used solely
for collection, decoding, and analysis of observed device state, never as a
product or target dependency. It may carry exact, declared
Android/stock-runtime dependencies (shells, `adb`, stock commands, service
names, root access) for that purpose. Product code may not depend on it, it
may not enter any target package closure, and it exports no product
contract. "Stock OS" means an unmodified boot chain. Collection under it is
not Tier 2–4 substrate execution, but a device-executing entry must pin a
scoped bench-operation authority — project-owner-signed or predelegated in
an Accepted Decision, with expiry, revocation, and material-change renewal —
covering device identity, privileges, permitted mutations,
recovery/rollback, stop conditions, evidence handling, and recorded risk
acceptance; applicable per-device bench rules (LLP 0126/0130/0134) continue
to govern, and a bench-operation authority may be stricter, never looser.
The zone is static: executing an entry against an Expose-modified boot
chain or any Tier 2–4 substrate does not reclassify it but additionally
requires Accepted per-device admission authority. Every proprietary
artifact touched is subject to the rights floor below; LLP 0132's existing
modified-image captures transition under the acceptance reconciliation.

`target-runtime` covers Expose-owned code that executes on the target and
carries Android-derived semantics for bring-up or substrate control without
implementing a product backend contract — Stage0 init and its payload
tooling, generated init wrappers, and property edits are the current
instances. Entries are exact; the leafward and product-contract rules do
not apply (Stage0 is PID 1), but the zone confers no product-policy
authority and is excluded from the portable core.
The legacy set is frozen to the exact entries existing at this
revision: the probe-image builders and Stage0 lanes, whose Android runtime
semantics arose under their originating lane documents (for example LLP
0105/0108/0114/0116/0120/0122, with LLP 0066 as format authority; LLP 0137
covers only their stock-KMI module loading, and only for Nothing; stale
in-code `@ref LLP 0099` annotations are recorded renumberings to LLP 0122).
Historical provenance is recorded separately from operative authority:
Accepted LLP 0138 and its imported obligations govern write-capable Stage0
execution today, and none of the lane documents is an Accepted admission
Decision, so from this RFC's perspective the legacy set is
`legacy-unbaselined`. From `Accepted` onward, any target-runtime addition
outside the frozen set requires Accepted per-device admission authority,
and the `Active` gate must show every target-runtime entry re-authorized
by an Accepted per-device Decision, stripped of its target-runtime Android
semantics, or retired.

`target-assembly` covers image, boot, and packaging tooling that assembles
Expose for a device. It may know Android packaging structures — boot
images, partition layouts — as formats. Like `analysis`, it never itself
enters any target package closure: a target closure admits only `clean`,
`adapter-broker`, `vendor-island`, `kernel-firmware`, and `target-runtime`
entries. Content a builder emits that executes on the target — runtime
templates, init scripts, property edits — is not format work: it is
classified by its runtime zone and needs that zone's authority; a builder
mixing both declares a root-owned subgraph separating the two, and the
registry contract defines per-emitted-node identity, controlling-input
provenance, and digest rules. Manifest completeness rests on declarative
inputs, hermetic or read-traced execution, or an equivalent mechanism the
companion Spec defines.
Contamination checks bind product code, target-runtime code, and
package-closure inputs; the initial registry must classify the existing
tools (for example `tools/usb-trace-oracle`, the firmware-extraction
scripts, and the boot-image build scripts).

Every non-clean entry is exact and wildcard-free. Entries in the debt zones
(`adapter-broker`, `vendor-island`, `kernel-firmware`) are additionally
leafward in the dependency graph, tied to an Expose product contract, and
pinned to Accepted admission authority. An `analysis` entry instead pins the
provenance/rights determinations governing what it touches — updated
whenever its touched artifact set changes — plus a verified no-product-edge
check and, when device-executing, its bench-operation authority; a
`target-runtime` entry pins its declared bring-up function, its recorded
historical provenance, and its operative authorities — for the frozen
legacy set, the lane documents plus Accepted LLP 0138's Stage0 rules until
re-authorization; an Accepted per-device Decision thereafter — keyed per
device/package closure, so one source entry may carry multiple per-device
authorities; a
`target-assembly` entry pins the image manifest it owns, with exactly one
owner per image (a declared builder subgraph counts as its root's entry)
and no runtime semantics exported.
Reclassifying clean code is structural growth and cannot legalize an
existing dependency. Moving or renaming code changes nothing; generated code
inherits the zone of the controlling schema/input. Both documents — this RFC
and the LLP 0140 Principle — use this one registry if LLP 0140 activates; if
LLP 0140 never activates, the registry stands on this RFC's authority alone
and carries the zone classification without portable-core membership. LLP
0140's cost exception cannot waive zero contamination; only an **Accepted**
superseding architecture RFC can.

### Compatibility adapter

Expose-owned target-specific code implementing an Expose backend contract. It
may know Android/vendor details locally and translate typed Expose requests
into a broker protocol. Android types, names, paths, and lifecycle assumptions
terminate here or below.

Adapters and brokers are Expose-owned and never link, map, or `dlopen`
proprietary vendor code. A process that does is an island. The broker validates
an Expose-owned typed protocol and never loads vendor plugins.

### Compatibility island

A bounded process or process group containing vendor userspace and only the
support closure admitted for one hardware function. An island is not part of
the portable product core and has no product-policy authority.

### Product contamination

An Android-derived dependency or semantic assumption above the target-specific
backend boundary. Examples include product code importing AIDL/HIDL types,
looking up vendor service names, relying on Android properties, making package
lifecycle decisions from HAL state, or requiring a vendor backend as the only
implementation of a product contract.

Product contamination is architectural dependency leakage. It is a hard-zero
ledger, not an exception budget, and is distinct from the proprietary-analysis
and clean-room provenance classifications in LLP 0118.

### Compatibility debt

The complete device-specific dependency and authority carried below the
portable boundary. Debt can be justified and long-lived, but it must be
declared, measured, owned, and subject to an exit or device-retirement rule.

## Proposed architecture

The permitted dependency direction is:

```text
portable product core
        |
        v
Expose-owned versioned backend contract
        |
        v
target-specific adapter and enforcing broker
        |
        v
declared Android-derived island or kernel substrate
        |
        v
hardware
```

No edge points from the portable core directly to Android-derived code. The
vendor component does not call back into product policy. Events cross upward as
versioned Expose-owned data with explicit error and lifecycle semantics.

| Zone | May know Android/vendor details? | Rule |
| --- | --- | --- |
| Android-clean code | No | Product behavior, Android-blind host tools, and public contracts |
| Expose device adapter/broker | Locally | Expose-owned; exports only Expose contracts |
| Vendor userspace island | Yes | Exact declared closure; no product-policy authority |
| Kernel/firmware substrate | Yes | Separate trust ledger; not userspace-contained |
| Expose target-runtime (bring-up) | Locally, for substrate control | No product-policy authority; admission-pinned from `Accepted` outside the frozen legacy set |
| Analysis/bench tooling | Declared stock-runtime deps, observation work only | Never in a target closure; device execution pins a bench-operation authority |
| Target assembly | Packaging formats only | Never in a target closure; emitted runtime content classified by its runtime zone |

Android-owned AIDL/HIDL, Binder services, bionic, properties,
VINTF-derived configuration, and vendor buffer conventions may exist only
inside an admitted adapter or island, as declared dependencies of
`analysis` entries that never enter a target closure, or within an
authorized `target-runtime` entry — never in product code or product
contracts. Generic mainline Binder with an
Expose-owned protocol, and generic SELinux use, are not contamination. Checks
classify ownership and semantics rather than keywords.

The broker mediates every privileged control-plane action; an island cannot
receive opaque device/sysfs/ioctl authority. A per-subsystem Accepted Decision
may grant an explicitly scoped data-plane handle only when kernel enforcement
proves it cannot become control-plane authority. LLP 0137's Nothing display
profile is stricter: the island receives no real DRM fd.

## Substrate tiers

Standing terminology follows LLP 0137:

1. **Tier 1 — upstream Linux plus open userspace.** Target state.
2. **Tier 2 — device-patched or Android common/GKI Linux plus open userspace.**
3. **Tier 3 — Tier 2 plus pinned stock-KMI vendor kernel modules.**
4. **Tier 4 — a bounded vendor-userspace compatibility island.**

Firmware used by an open driver is recorded separately from a running vendor
service. Tier 3 code executes in the kernel trust boundary and cannot be
contained by a Tier 4 userspace sandbox. Tier 3 admission requires the
running kernel to prove KMI compatibility with the pinned stock modules: a
GKI kernel on the stock KMI qualifies as in LLP 0137; a non-GKI
device-patched kernel qualifies only with explicit KMI- and ABI-equivalence
evidence in its admission Decision.

Any Tier 2–4 execution, including reconnaissance, requires Accepted per-device
admission authority; static analysis alone does not. Qualification, use outside
research, and distribution require the additional gates below and an Accepted
promotion/shipping Decision.

Substrate tier, distribution posture, LLP 0059 support tier, and LLP 0104
product bar are orthogonal; the union of restrictions applies. Tier 4 remains
outside Supported and Reference eligibility, and Reference critical backends
remain native-only. Community/Basic Tier 4 still needs a per-device
distribution Decision. Changing these ceilings requires an **Accepted**
superseding architecture RFC and marks this RFC `Superseded`.

## The two-ledger rule

### Ledger A: product contamination

The required value is zero. For every Android-clean member:

- no Android or vendor headers, generated IPC types, libraries, service names,
  properties, filesystem paths, or lifecycle primitives;
- no dependency on a target-specific adapter or island package;
- no product behavior defined only by the compatibility backend;
- no Android-shaped identity, permission, package, storage, or lifecycle model;
- no vendor-specific status code exposed without mapping into an Expose-owned
  versioned error contract; and
- no conditional compilation that silently changes public semantics when an
  Android backend is selected.

Target-neutral tests may contain fixtures representing adapter failures. They
must use Expose-owned types and must not need vendor artifacts.

### Ledger B: device compatibility debt

This ledger may be nonzero. It is a vector with independent dimensions:

1. **Artifacts:** kernels, modules, firmware, executables, libraries,
   configurations, exact digests, provenance, licenses, and redistribution
   classification.
2. **Processes:** entry points, identities, support daemons, startup order,
   residency, restart relationships, and crash behavior.
3. **IPC:** Binder domains, AIDL/HIDL interfaces, service registrations,
   callbacks, shared memory, queues, sockets, and broker RPC.
4. **Properties and files:** every read and write, mount, linker namespace,
   configuration path, and private state path.
5. **Hardware authority:** device nodes, sysfs paths, ioctls or typed broker
   operations, buffers, fences, clocks, regulators, and firmware endpoints.
6. **Privilege:** UID/GID, capabilities, namespaces, seccomp surface, cgroup
   device access, network access, and writable persistent state.
7. **Kernel coupling:** lineage and patch delta, Android-specific configuration,
   private UAPIs/symbols, source/config/compiler identity, boot-chain tuple,
   KMI, module/firmware closure, parameters, autoload, signature policy, taint,
   upstream replacement state, and update/security owner.
8. **Resources:** disk, peak and steady RSS, process/thread/fd counts, startup
   time, call latency and jitter, CPU, power where measurable, and recovery time.
9. **Update coupling:** stock release, vendor image, OTA compatibility, ABI
   versions, requalification event, security owner, and maximum supported age.
10. **Policy ownership:** every operation the dependency may propose or decide,
    and the Expose component that validates and remains authoritative.
11. **Migration:** understanding, replacement, and temporary/permanent
    disposition states with their evidence.
12. **Evidence and posture:** mandatory scenario corpus, instrumentation
    completeness, conformance strength, support ceiling, and distribution
    authority.
13. **Data exposure:** the declared classes of user, application, and system
    content observable by the dependency through its sanctioned data plane,
    where any of it is retained, and the negative tests proving excluded
    content never reaches vendor-visible memory (generalizing LLP 0137's
    sensitive-pixels rule).

No scalar total replaces this vector, and improvement in one dimension cannot
pay for regression in another.

## Hard redlines

The following fail under this RFC and require an **Accepted** superseding
architectural RFC, not an ordinary exception:

1. ART, Zygote, `system_server`, PackageManager, Android `init`, or a general
   Android application/service graph as hardware-enablement dependencies.
2. SurfaceFlinger, Android system UI, or vendor code owning Expose
   composition, presentation timing, input, semantics, application lifecycle,
   permissions, package identity, storage authority, lock state, or update
   policy.
3. Android/vendor-owned IPC types, identities, or lifecycle semantics in a
   product interface.
4. Vendor code loaded into an Android-clean, adapter, or broker process.
5. A shared Android runtime or service plane for multiple unrelated HALs.
6. Wildcard processes, libraries, services, properties, paths, devices,
   operations, ioctls, capabilities, or network access.
7. Opaque privileged passthrough or unmediated control-plane hardware authority;
   only the explicitly restricted data-plane exception above is possible.
8. Claiming Tier 3 kernel modules are contained by a Tier 4 userspace sandbox.
9. A product feature whose only real implementation is the compatibility
   backend after its non-vendor conformance implementation is removed or rots.
10. Updating a baseline merely to hide observed undeclared behavior, reducing
    the mandatory scenario corpus to manufacture a shrink, or increasing
    support/distribution posture without the governing Decision.

A per-device Decision may be stricter. It may not waive these redlines while
claiming conformance with this RFC.

## Three-artifact proof

One combined footprint file is too easy to game. The proof matures across this
lifecycle:

| State | Minimum evidence and authority |
| --- | --- |
| Static candidate | Draft policy and resolved candidate closure; no Tier 2–4 execution |
| Admitted reconnaissance | Accepted per-device authority pins policy and closure; observations are produced; research-only and non-credit |
| Qualified | Complete lossless observations, default-deny enforcement, conformance, and escape evidence |
| Promoted | Accepted promotion/shipping Decision within the standing ceilings |
| Retired | Immutable history; backend cannot be selected or packaged |

Thus policy and closure precede first execution; runtime evidence cannot be a
circular precondition to collecting it. Qualification requires all three
independently checked artifacts:

| Artifact | Source | Question answered |
| --- | --- | --- |
| Gravity policy | Human-reviewed | What is the maximum admitted architecture and authority? |
| Packaged-closure lock | Generated from the candidate | What exact code and configuration will ship or execute? |
| Runtime observations | Generated per qualified scenario | What actually happened, and how completely was it observed? |

All use strict, versioned JSON: duplicate or unknown keys fail, strings and
collections are bounded, and canonical output is sorted compact JSON plus one
line feed. A schema version bump fails closed: it ships a total
deterministic translator that preserves atom identity and comparability and
yields the required normalized cross-version delta, or the chain cannot
continue. A migration that changes comparison semantics requires Accepted
architecture-level authority — a revised companion Spec at minimum — and is
never authorizable by a temporary growth record.
Proprietary bytes and machine-local paths stay out of the
repository; logical identities, hashes, normalized facts, and evidence
pointers may be checked in.

An unresolved trigger invalidates qualification and blocks new packaging,
release, promotion, and credited claims. Already deployed systems follow the
predeclared safe rollback/degradation plan. A retired policy never causes
repository-wide failure merely by remaining as immutable history.

### Gravity policy

There is one policy per device-level substrate or device/subsystem backend.
Version 1 identifies the schema, device/subsystem/backend, owner, governing
Decision, posture, product contract, and `oracle`/`handoff`/`resident` mode.
Its envelope covers artifacts, processes, IPC, properties, files, hardware
operations, privilege, resource ceilings, stock-KMI reference, tests, and
migration. Exception records are separate immutable files; the policy contains
only their sorted IDs and digests.

Every admitted atom names its reason and introducing authority. Sets are exact;
globs and opaque passthrough are forbidden. Exactness is achievable because
the schemas define typed, bounded parameterization for runtime-variable
identifiers — per-boot device minors, PID-bearing paths, allocation-numbered
buffer nodes, instance-suffixed service names — so exact atoms never
degenerate into wildcards. The policy also names the real
non-vendor implementation, mandatory scenario corpus, shared conformance suite,
support ceiling, update/security owner, and removal, demotion, or retirement
trigger. Initial baselining requires an Accepted admission Decision: checking
in an unknown or bloated closure does not grandfather it.

An admission Decision is substantive, not a label. It must show with evidence
that the native path is blocked or disproportionate, enumerate alternatives,
measure resource, security, update, and maintenance costs, and mark the
admission promotable or reconnaissance-only. Tightly coupled subsystems may
share support closure only as an explicitly admitted compatibility group with
one aggregate envelope and one owner; sharing is never emergent.

Tooling also generates a per-device aggregate envelope and lock: the union of
all subsystem envelopes and realizations. Shared dependencies have one explicit
owner, unowned cross-subsystem edges fail, and the most restrictive posture
wins. A dependency cannot disappear by being charged elsewhere.

Aggregate growth has categorical tripwires over the critical-subsystem list
this RFC pins: display, GPU/media acceleration, input, USB, telephony/modem,
camera, audio, sensors, Wi-Fi/Bluetooth connectivity, location,
storage/crypto, and power/thermal management (the companion Spec may extend
this list, never shrink it; any other subsystem whose compromise defeats
availability, privacy, or data integrity platform-wide is treated as
critical). A backend is the default provider when the image's default
configuration selects it for that subsystem, counted through adapters and
automatic fallback routing to the effective provider.
Vendor islands becoming the default provider for a third critical subsystem
on one device model, or for the same critical subsystem on more than one
device model in any distribution posture, is an architecture-level event: it
requires an Accepted superseding architecture RFC before the admitting
Decision, per LLP 0089's boundary between targeted fallback and a
compatibility-first platform. An ambiguous classification escalates as if
the tripwire fired.

### Packaged-closure lock

The lock resolves the exact executable and library hashes; ELF interpreter,
`DT_NEEDED`, `RPATH`/`RUNPATH`, symbols, and declared or discovered `dlopen`
candidates; service/configuration inputs; process entry points and arguments;
and relevant module/firmware identities. It binds the policy digest, source
revision, checker digest, and stock-build identity. Wall-clock generation time
is absent from canonical/digested bytes; optional presentation metadata derives
from a pinned source epoch or lives in a non-authoritative wrapper.

Tier 3 uses a canonical, path-free semantic attestation produced from the
stock-KMI tooling. Current path-bearing audit/copy-plan outputs are not that
portable attestation, and no real Nothing report is checked in yet. The current
Nothing entry will reference the eventual per-device attestation; other devices
need an equivalent contract meeting the standing Tier 3 floor. Packaging
re-derives private closure and fails on missing, extra, or mismatched entries.

### Runtime observations

Each observation binds the policy and closure digests, device/stock identity,
exact scenario-corpus manifest digest, tracer/broker/normalizer/checker digests,
content-addressed retained raw evidence, zero-loss/completeness attestation,
dropped-event counters, normalized footprint, resources, and violations. Raw
evidence may remain private but must be retrievable for qualification. The
record covers descendants and loaded mappings, IPC/services, properties,
files, mounts, descriptors, broker operations, privileges, network, crashes,
and recovery where applicable.

Evidence classes are typed by trust, not treated as one undifferentiated
"completeness" claim: the evidence lattice records each class's observer,
enforcement point, trust root, bypass assumptions, loss model, and the claim
it may support. Observations a Tier 3 module could influence are cooperative
consistency evidence, not adversarial integrity; under an unlocked lab boot
chain, completeness attestations assert artifact consistency only, following
LLP 0137. A promoted security claim needs a measured or signed trust path or
carries its limitation explicitly.

Retained evidence is governed, not merely stored: mandatory scenarios use
synthetic or test-only content wherever the subsystem permits; capturing
real user or environmental content requires, beyond recorded project-owner
approval, a documented lawful and ethical basis — data-subject consent where
applicable; normalized outputs minimize or redact payloads; retained raw
evidence lives in encrypted, access-controlled storage with per-class
retention ceilings, verified deletion, and a declared retention floor for
credited evidence, validated as floor ≤ ceiling; and the evidence manifest
records each item's privacy classification without exposing content. A
credited claim is valid only while its evidence is: deletion, ceiling
expiry, irretrievability, or exceeding the posture's maximum evidence age
expires the qualification, unless the companion Spec affirmatively defines
a retained normalized artifact as sufficient for that exact claim.
Retention ceilings are set by privacy class first: a claim whose evidence
must expire is requalified, not retained longer, and the companion Spec
carries the per-posture maximum evidence ages (Open question 8).

Static and dynamic discovery are both incomplete. “Not observed” never means
“forbidden” unless a runtime boundary enforces it. A missing scenario,
incomplete tracer, or dropped events can never prove shrink. The mandatory
scenario corpus may grow or strengthen but may not shrink silently.
Reconnaissance may reveal candidate-policy differences, but never exceed its
Accepted safety/authority envelope. Such a run is non-credit, non-promotable,
and non-distributable.

## Ratchet semantics

An admission Decision pins the genesis policy digest and explicitly delegates
monotonic shrink. Each successor pins its immutable predecessor, acceptance or
growth-record digest, authorizing LLP blob/section digest and acceptance
commit, and normalized-delta digest. CI follows this content-addressed chain;
Git ancestry alone is not authority.

Comparison is a typed vector partial order, never a score. Every atom has a
stable ID; schemas define units, inclusive/exclusive ranges, and comparators.
Scenario coverage is a required-set/hash relation and evidence strength an
explicit finite lattice:

- set-valued dependencies and grants must be subsets;
- access moves only `write` -> `read` -> `none`;
- value/range/order/retry envelopes must be equal or narrower;
- resource ceilings must be equal or lower;
- scenario and evidence coverage must be equal or stronger; and
- support and distribution claims must be equal or lower.

An incomparable change is growth. No dimension offsets another.

### Shrink

Removing an allowed artifact, process, service, property, path, hardware
operation, privilege, or policy decision—or lowering a numeric resource
ceiling—may update the baseline when:

- the shared conformance suite still passes;
- required physical-device evidence still passes where the claim is physical;
- the escape test remains green; and
- the generated closure and complete mandatory observations prove the entry is
  no longer packaged, required, or used.

Shrink changes need ordinary review. They require no exception.
Deleting a constraint or budget is growth, never shrink.

### Identity replacement

A new digest or vendor version with the same declared structure is not
automatically architectural growth, but it invalidates prior runtime,
conformance, security, rights, and compatibility evidence. Requalification must
complete before promotion or use under a fail-closed profile.

If the replacement adds closure or authority, the added portion is growth.

### Structural growth

Examples include a new process, library edge, service, property write, device,
operation, privilege, resident requirement, product-visible semantic, or larger
resource budget. CI rejects structural growth unless the change carries a
valid temporary growth record or Accepted permanent-debt Decision.

A growth record contains:

- stable identifier, immutable debt-root identity with
  constituent-predecessor lineage and original admission time, and affected
  policy;
- owner, approving authority, predecessor digest, and exact normalized-diff
  digest;
- reason and user or milestone benefit;
- alternatives considered;
- security, update, performance, and product-boundary effects;
- mandatory UTC expiration date and optional earlier expiration event;
- deletion test and rollback;
- migration or device-retirement disposition; and
- the Accepted Decision required by the escalation table below, if any.

An expired record referenced by a non-retired policy fails CI. Temporary
growth always uses the record above, and renewal is bounded: a record's
initial term is at most 90 days; one renewal of at most 90 days is possible
and must record why the deletion test was not executed. A deletion test that
runs and fails proves the debt is not temporary and forces the
permanent-debt path, not another extension. Replacement records covering
the same debt root — the companion Spec defines the identity relation over
normalized-delta digests — inherit the oldest constituent record's clock,
and an ambiguous identity inherits the oldest candidate clock or takes the
permanent-debt path. Cumulative temporary lifetime per debt root is 180
days of elapsed time from its original admission. A growth record and each
renewal require an independent second reader — a human other than the
author, or a fresh distinct-family model review — named in the record.

Permanent growth instead uses an Accepted
Decision pinning the exact delta, support ceiling, re-evaluation triggers, and
demotion/retirement gate; it does not carry a renewable temporary record.

Approval authority is predelegated, never assumed: the admission Decision
names which growth classes the policy owner may approve by record. A class
that is not predelegated requires a revised Accepted per-device Decision,
regardless of its escalation-table row.

## Growth escalation

| Change | Minimum authority |
| --- | --- |
| Artifact identity update with unchanged closure | Policy review plus full requalification |
| Artifact addition with unchanged enforced external-authority envelope | Growth record, security review, and full closure/runtime requalification |
| New property read, file read, callback, or resource-budget increase | Growth record, conformance evidence, and security review |
| New write, device, broker operation, ioctl family, capability, network access, or persistent state | Revised Accepted per-device Decision |
| Widened vendor-visible content class or retention (data exposure) | Revised Accepted per-device Decision plus negative-test evidence |
| One-shot or handoff backend becomes resident | Revised Accepted per-device Decision |
| New process, narrowly scoped service stub, HAL, or cross-subsystem dependency | New or superseding Accepted per-device Decision |
| Any hard redline | Accepted superseding architecture RFC; mark this RFC `Superseded` |

An implementation issue may track the work, but it does not grant authority.

## Static enforcement

The root `./dev check` gate gains an Android-gravity check. It is host-safe
and runs on every push to `main` and every pull request through the existing
Ubuntu CI workflow.

The check performs:

1. **Zone and dependency check.** Treat tracked code as Android-clean by default,
   inspect the checked-in zone registry, Cargo metadata, C/C++ include/link
   inputs, generated IPC code, and target-specific package edges. Today
   `product/**` is wholly Android-clean.
2. **Forbidden-surface check.** Reject Android/vendor imports, libraries,
   generated types, service/property identities, or vendor paths in
   Android-clean source and interfaces. Checks are syntax/dependency-aware; raw
   keyword matching is supplemental.
3. **Policy validation.** Validate schema, authority, ownership, expiration,
   wildcard absence, required tests, and provenance fields.
4. **Closed-world packaging.** Every image/package builder emits its complete
   source/artifact manifest. Every entry resolves to exactly one zone; unknown,
   multiply classified, or unowned entries fail. Private candidate packaging
   re-derives all applicable closure facts.
5. **Ratchet comparison.** Follow the registered predecessor/authority chain
   and verify every normalized delta and growth record.
6. **Hard-redline check.** Fail regardless of baseline if a prohibited
   dependency or authority appears.
7. **Escape and conformance tests.** Derive the compatibility-absent projection
   from the same zone registry and run product plus shared contract scenarios.
8. **Report freshness.** Regenerate the human-readable report and fail if the
   checked-in generated view differs.
9. **Checker self-test.** Checked-in known-bad fixtures — a contaminated
   crate, an expired record, an undeclared growth, a stale report, an
   omitted builder input, an unknown, unowned, multiply-owned, or
   multiply-classified manifest entry, a machine-local path, and a
   debt-clock reset attempt through replacement lineage — must fail in the
   same CI run.

The Stage0 known-failure baseline is the implementation precedent. Unlike
that legacy-failure baseline, a gravity baseline records an admitted
envelope, not known failing tests, and its predecessor chain is enforced
mechanically rather than by policy guidance. Compatibility code remains downstream of
product interfaces; it does not become a root product-workspace dependency.

On pull requests CI also compares with the PR base SHA; on pushes it uses the
event's prior SHA. Local or missing-base runs still validate the intrinsic
content-addressed chain, so a committed growth cannot hide behind absent Git
history.

## Runtime enforcement and observation

Static closure is necessary but insufficient. Before a Tier 4 backend earns
device credit:

- artifact identity is verified before execution;
- the broker and sandbox enforce the admitted process, file, device, operation,
  privilege, and network surface;
- a dedicated supervisor/cgroup accounts for all descendants, executable
  identities, loaded mappings, descriptors, namespaces, credentials, and
  resource use;
- dynamic library loads, IPC/service use, properties, files, devices, broker
  operations, crashes, and resource use are recorded;
- observed behavior is compared with the policy and closure lock;
- undeclared writes, hardware operations, IPC authority, or privileges fail
  closed;
- undeclared read-only observations fail the experiment and require review;
- broker negative tests prove forbidden operations are rejected; and
- the retained evidence binds the policy, lock, binaries, broker build,
  device identity, stock/KMI tuple, scenario, and result.

Observation is not enforcement. `strace`, eBPF, audit logs, or a permissive
broker may discover behavior during authorized reconnaissance, but promotion
requires a default-deny boundary that rejects it. Reconnaissance relaxes only
evidence credit and the breadth of the predeclared observation envelope. It
never relaxes the standing execution containment floor, which applies to
every Tier 4 execution including first reconnaissance: dedicated unprivileged
UID/GID with supplementary groups cleared, all capability sets dropped,
`no_new_privs`, sanitized inherited descriptors, mount/PID/network
namespaces, a seccomp allowlist covering every current and future thread
before vendor execution, cgroup
CPU, memory, and pid/rlimit budgets, non-dumpable processes with ptrace
denied, read-only mounts outside declared private state, and a device-node
and sysfs allowlist enforced by mount controls and the cgroup-v2 BPF device
hook — each with a negative conformance test, plus recorded owner risk
acceptance. This floor is a minimum modeled on LLP 0137's base profile, not
an exhaustive profile.
Syscall tracing alone cannot reliably see Android shared-memory property reads
or characterize Binder authority. Where ambient access could bypass the
policy, a private proxy, namespace, or broker must both enforce and log it.
Incomplete instrumentation or dropped events invalidate qualification.

Tier 3 modules remain inside the kernel trust boundary; no userspace
containment claim applies. The standing load-transaction floor, generalized
from LLP 0137's contract, is: per-root pre-load identity and necessity audit;
autoload policy sealed before first insertion; immutable module and firmware
backing; duplicate insertion is fatal; a mid-sequence failure halts to a safe
state; evidence lands in two independent sinks; firmware integrity is
verified; signature policy is qualified; and each rule has an executable
negative test, with exact requalification on any change. The complete
normative contract lives in the companion Spec; until that Spec is Accepted,
no device other than Nothing (governed by LLP 0137) may admit Tier 3 modules
under this RFC. Nothing-specific details remain governed by LLP 0137.

## Escape levels and conformance

### Product escape

On every push to `main` and every pull request, the portable product scenario
and public backend contract run with compatibility source, artifacts, services,
Android-owned runtime, and island physically absent. The current
`backend-headless` and window fixtures are a deliberately narrow initial
witness, not proof that the eventual whole system is portable.

This proves that the product can move. It does not prove that the phone can.

### Device escape

Device claims have three separate levels:

1. **Userspace escape:** the named subsystem works without Tier 4.
2. **Kernel escape:** it works without Tier 3 stock-KMI modules.
3. **Mainline escape:** it works on the upstream-oriented Tier 1 target.

Each requires physical evidence: cold start, repeated operations,
suspend/resume where relevant, crash recovery, and continued function after
the removed layer is disabled. Display handoff additionally requires sustained
output and repeated native page flips after vendor exit. A missing or failed
test leaves that debt in place; product escape implies none of these levels.

### Shared conformance

The non-vendor and compatibility implementations run the same Expose-owned
behavioral suite. It covers:

- initialization and idempotence;
- success and error semantics;
- ownership and lifetime;
- timeouts and cancellation;
- crash and recovery phases;
- unsupported capability behavior;
- event ordering; and
- any subsystem-specific product contract.

Backend-private implementation details need not match. App-visible behavior
does.

## Migration ledger

Every vendor-originated operation records three independent states:

- `understanding = opaque | observed | specified`;
- `replacement = vendor-required | native-replay | retired`; and
- `disposition = temporary | permanent`.

Each transition cites evidence. Where provenance rules permit, the broker emits
a canonical typed operation trace suitable for an Expose-owned replay test.
Shadow comparison may run a native implementation in observe-only mode and
compare decisions with the admitted backend.

The ledger is not a promise to rewrite everything. Permanent vendor-required
debt is honest only when device posture and retirement rules allow it. A newly
unexplained operation blocks promotion. Any migration percentage names its
scenario corpus and operation denominator.

## Generated report

Tooling produces one concise report per policy plus a repository summary. It
shows the product-contamination result; vector delta; declared versus
packaged, observed, and enforced entries; redlines and exceptions; last escape
and conformance evidence; artifact/KMI/stock age; migration states; support and
distribution posture; and owner, next gate, and retirement trigger. It also
shows per-dimension debt trends across the baseline chain, growth-record
renewal counts, and a coverage matrix mapping each debt-atom family to its
discovery source, enforcement point, trusted observer, evidence class, and
privacy class.

The report is generated, checked in, and never the source of truth. CI verifies
freshness. It deliberately shows the vector rather than a single score.

## Re-evaluation triggers

The policy and its authority are re-reviewed on any stock OTA, artifact hash,
vendor image, firmware, kernel, KMI, or boot-chain change; a new device,
process, HAL, service, IPC domain, or subsystem; transition to resident mode;
security advisory or unexplained crash; resource regression; support or
distribution promotion; failed escape/conformance; expired growth record;
retained-evidence deletion, irretrievability, or retention-ceiling/
maximum-age expiry; or missed migration/retirement gate.

The qualification invalidation, packaging block, deployed-device response, and
retirement semantics in the lifecycle section apply.

## Provenance, rights, and distribution

Gravity metadata must be useful without publishing proprietary material:

- repository records contain hashes, identities, clean protocol facts, and
  lawful extraction instructions, not proprietary binaries or local paths;
- decompiler output, copied code, analysis databases, and tainted prompts
  remain separate from clean implementation;
- a growth record never substitutes for execution or redistribution rights;
- Community or higher distribution needs the applicable rights/legal review;
- corresponding-source and module-license obligations apply independently to
  kernel-derived work.

The rights gate is affirmative and precedes contact. As a standing floor
generalizing LLP 0137's rule: the project-owner-signed lawful-source and
modified-environment determination — or one signed by a rights/legal
authority explicitly predelegated in an Accepted Decision — is required
before the first Expose-controlled action on any proprietary artifact:
acquisition, extraction, static analysis, closure resolution, selection,
packaging, loading, and execution alike. The only exemption is the in-situ
presence and continued use of firmware demonstrably loaded before any
Expose-controlled stage, inventoried separately; later Expose-controlled
dumping, extraction, analysis, packaging, redistribution, reloading, or
separately controlled execution of those same bytes requires the
determination; Expose-triggered firmware reset, restart, or entry-point
selection counts as separately controlled execution — only the same
artifact-specific signed determination may conclude that a named action
does not, ambiguity requires the determination, and a companion Spec may
define classification tests but can never create an exemption. The
determination names the signing authority,
modified-environment restrictions, tool and provider exposure,
evidence-handling rules, and any second-operator limitations. Evidence
produced without it cannot seed a policy, lock, observation, or baseline.
Retrospective reconciliation exists only for evidence predating this rule's
adoption, by artifact-specific Accepted record following LLP 0137's
legacy-evidence model; evidence produced after adoption without the gate
stays unusable, and the material must be lawfully reacquired and reanalyzed.
Every distribution of proprietary material requires verified redistribution
rights regardless of support-tier terminology.

This RFC adopts LLP 0118's Draft provenance classification on its own authority.
Any stricter Accepted per-device rule governs.

## Implementation boundary

This RFC schedules no work. A bounded companion Plan must first land the zone
registry, the companion Spec's schemas, zero-contamination and baseline-chain
checks, and compatibility-absent escape test; then import Nothing without
weakening LLP 0137; then add static capsule and runtime qualification tooling
before any promotion. It must respect LLP 0138's work-in-progress rules. The
lock may additionally generate a non-authoritative SPDX/CycloneDX projection
for license and corresponding-source tooling.

`./dev check` remains the only mandatory host spine; packaging invokes the same
checker against its complete manifest, and existing builders retrofit
canonical manifests before activation. Private artifacts stay local. Generated
reports and normalized qualification observations are checked in; retained raw
evidence may be private and content-addressed. Enforcement code uses concrete
references such as `@ref LLP 0142#ratchet-semantics — enforce predecessor
chain`, never an anchor placeholder.

## Alternatives considered

| Alternative | Why not |
| --- | --- |
| Architecture review alone | It misses slow transitive growth across changes. |
| One numerical gravity score | Weights are gameable; dimensions cannot offset policy authority. |
| Ban every Android-derived dependency | It would invalidate the Accepted bounded bootstrap before product learning. |
| Put a full Android container below one API | A clean API does not bound memory, power, updates, security, cross-HAL, or lifecycle gravity. |
| Editable policy with no ratchet | It is documentation, not a non-regression mechanism. |
| Promise eventual native replacement | Some hardware may remain vendor-dependent; demotion or retirement is the honest exit. |

## Consequences

Benefits: Android drift becomes an objective diff, product portability is
exercised, device debt stays honest, vendor execution yields migration
evidence, and successful shrink permanently lowers the ceiling.

Costs: policy/resolver/runtime tooling needs maintenance; dynamic behavior is
hard to observe; artifact changes require requalification; strict checks can
slow experiments; and high-impact growth still needs independent review.

The main risks are ceremonial policy, renamed leakage, a bloated first
baseline, and blocked reconnaissance. Generated/enforced evidence, non-vendor
tests, Accepted initial admission, and a non-credit discovery state address
them respectively.

## Acceptance criteria

The criteria are laddered by lifecycle state. This ladder is the RFC's own
creation; LLP 0001 requires only that a draft be ready for multi-model review
before entering `Review`.

**To enter `Review`:** a full two-model-family review request prepared under
LLP 0001. The registry, schemas, floors, transfer plan, and companion Plan
named below are deliverables of later gates; Open questions 1, 2, and 5
remain open while this document is in Review.

**Before `Accepted`:**

1. LLP 0001 review artifacts from at least two model families complete, and
   Charlie's explicit acceptance;
2. an obligation-by-obligation LLP 0137 transfer plan that meets its
   2026-08-26 close-out requirement, covering every row of the
   persistent-obligation table;
3. the owner/approval path for each growth class resolved in this RFC (the
   predelegation and second-reader rules above); each future admission
   Decision binds its named authorities before taking effect; and
4. reconciled authority notes in LLP 0002, LLP 0016, LLP 0039, LLP 0059,
   LLP 0089, LLP 0104, LLP 0118, LLP 0132 (including how its existing
   captures transition to the `analysis`-zone rules), LLP 0133, LLP 0137,
   LLP 0138, and LLP 0140.

Acceptance does not authorize a substrate. It makes these constraints
available to future per-device Decisions.

**Before `Active`,** in addition to every implementation prerequisite named
in the authority section:

1. an exact initial Android-zone/portable-membership registry contract shared
   with LLP 0140, with the initial registry classifying the existing
   analysis, target-runtime, and target-assembly entries;
2. an Accepted companion Spec carrying the v1 schemas (policy, lock,
   observation, exception, atom/comparator, evidence lattice,
   aggregate-device, baseline chain), the canonicalization and
   typed-parameterization rules, the generic Tier 3 floor, and the path-free
   Tier 3 semantic-attestation contract — the evidence-lattice schema is
   required before the first credited qualification under this RFC; a
   minimal v1 MAY defer only the aggregate-device schema until before a
   second concurrently admitted subsystem, compatibility group, or device
   exists under this RFC (LLP 0137's Nothing work does not count),
   recording the deferral in the Spec;
3. a bounded first implementation Plan that respects LLP 0138; and
4. existing builders retrofitted with canonical manifests.

No new-device or new-subsystem Tier 2–4 admission Decision may cite this
RFC's machinery before the companion Spec it depends on is Accepted.

## Open questions

1. Which exact crates and non-Rust paths are Android-clean and portable at
   version 1, beyond the current `product/**` clean floor?
2. What exact path-free semantic projection should the stock-KMI tooling sign?
3. Which dynamic-discovery mechanisms are reliable enough for Binder callbacks,
   computed `dlopen`, properties, and linker namespaces?
4. Where should resource budgets begin for a display-only resident island?
5. Does the first Accepted version fully absorb LLP 0137's persistent core, or
   does LLP 0137 remain governing until a later revision carries the complete
   Nothing-specific Tier 3 contract?
6. What is the smallest physical escape test that is meaningful for non-display
   HALs such as modem, camera, audio, or sensors?
7. What class vocabulary should the data-exposure dimension use across
   display, camera, audio, sensor, and modem content?
8. What maximum age should physical escape, conformance, and other credited
   evidence classes have at each support posture?
