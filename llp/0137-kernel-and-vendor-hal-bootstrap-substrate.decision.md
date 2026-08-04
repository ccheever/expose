# LLP 0137: Kernel and Vendor HAL Bootstrap Substrate

**Type:** Decision
**Status:** Accepted
**Systems:** OS, Kernel, Drivers, Device Support, Stage0, Architecture, Android Compatibility, Security
**Author:** Charlie Cheever / Codex
**Date:** 2026-07-20
**Revised:** 2026-07-21
**Related:** LLP 0002, LLP 0004, LLP 0011, LLP 0016, LLP 0039, LLP 0059, LLP 0089, LLP 0091, LLP 0104, LLP 0114, LLP 0117, LLP 0118, LLP 0120, LLP 0122, LLP 0126, LLP 0133, LLP 0134, LLP 0136, LLP 0138, LLP 0142, docs/nothing-phone-4a-pro-display-path-decision.md, docs/d6-fleet/lanes/n-clear.md

> **Dated gates retired 2026-08-04.** The 2026-08-05, 2026-08-19, and
> 2026-08-26 dates in this document no longer bind anything; see
> [LLP 0154](./0154-retire-the-dated-window-machinery.decision.md). Every
> substantive requirement they were attached to survives unchanged. The dated
> clauses below are kept in their accepted form as the historical record.


> **Accepted 2026-07-21** (window day 2; 29 window days remain to the 2026-08-19
> gate). Owner approval: Charlie Cheever, by direct instruction to execute LLPs
> 0137/0138 (2026-07-21). Dual acceptance with LLP 0138 in the same change —
> activation matrix row 1 (full effect). Pins, section digests, authority
> notes, checklist confirmations, and the provenance record are in
> `llp/acceptance-records/2026-07-21-llp-0137-0138-acceptance.md` (two-step hash
> resolution per §Dated closure and pivot gate; validated by
> `scripts/validate-acceptance-pins.sh`). Acceptance after 2026-08-19 would
> have had no operational effect. Surviving carrier for this Decision's
> post-window dated obligations: LLP 0138's close-out record, failing that the
> 2026-08-19 outcome record.

## Summary

This draft separates Expose's **product architecture** from the temporary
substrate needed to bring that product up on Android-designed phones.

The proposed decision is:

1. Mainline Linux and Expose-owned hardware policy remain the destination.
2. Android common/GKI kernels and stock-KMI vendor kernel modules may be used
   as an explicit, replaceable bootstrap substrate for a named device.
3. A narrowly scoped, sandboxed vendor-compatibility island may be used when a
   specific hardware gate remains blocked after a written, finite native
   experiment budget.
4. Expose product code must target Expose-owned interfaces with a real
   non-vendor implementation runnable on host or mainline-friendly hardware and
   exercised by a shared conformance suite; Android and vendor types must not
   leak through that boundary.
5. The **compatibility-island** spike and its taxonomy require both this
   Decision and LLP 0138 `Accepted` by 2026-07-27. The **dated pivot itself is
   not island-dependent**: under full dual acceptance the 2026-08-19 gate
   allows a native or a compliant-island D6, and under this-Decision-only
   acceptance (activation matrix row 2) the native-only 2026-08-19
   outcome-recording obligation still binds. Either way, if no qualifying D6
   is recorded on 2026-08-19, product development pivots to host execution and
   Nothing becomes a research target rather than a product prerequisite. The
   activation matrix in "Dated closure and pivot gate" is authoritative for
   each acceptance combination; this summary line defers to it.

This is a bootstrap exception, not a decision to base Expose on Android or to
adopt a general Halium-shaped shadow operating system.

### Scope and document type

This Decision's **normative scope is one device and one spike**: the Nothing
Phone (4a) Pro bootstrap substrate and a single bounded display-island
experiment, both inside the 2026-08-19 window. The tier vocabulary, admission
gates, and isolation contract below are binding for that device and spike. For
any other device, subsystem, or later window the generic tier system,
isolation profile, broker architecture, authority matrix, conformance model,
and promotion rules are **explicitly non-normative reference** — they bind
nothing outside this one device and this one window, and their only normative
use here is the single authorized display spike. This Decision therefore reads
as a one-off experiment, not a standing platform-compatibility architecture.
LLP 0059 states that a general per-subsystem compatibility layer "would warrant
its own architectural RFC" and LLP 0089 makes codification conditional on
compat proving viable; this Decision agrees — promoting this
material to standing architecture requires that RFC under the LLP 0001 process
(and an explicit amendment to LLP 0059/0089). LLP 0059 (a Draft Plan) says such
a strategy would *warrant* an RFC and a dedicated implementation plan, and LLP
0089 (Draft Research) *conditions* formalization on bounded compat proving
viable — as Draft documents they recommend/call for it rather than mandating
it; **this Decision mandates the RFC as a binding successor precondition on its
own authority**, with LLP 0138 (or the per-device Decision) serving as the
dedicated implementation-plan carrier 0059 calls for. The formal
**per-device Decision** requirement is likewise this Decision's own stricter
rule, not 0059/0089's.
Reusing a vendor island elsewhere requires its own Decision. Writing that RFC is named follow-up work,
not something this Decision performs. Reviewers have repeatedly noted that this document mixes
Decision, Spec, and Plan material and exceeds LLP 0001's ~800-line split
threshold (a heuristic written for large RFCs, which this Decision applies to
itself voluntarily). Atomic *acceptance* does not require a single document — this
Decision already demands an atomic multi-document acceptance bundle across
0002/0016/0039/0059/0089/0120/0133/0138 (the full authority-note set named in
"Dated closure and pivot gate"), so a split Decision-plus-spike-plan could bind
identically. It is nonetheless kept whole for a different, honest reason:
under the acknowledged single-operator governance, one reader executing this
under deadline is better served by one coherent artifact than by three
cross-referencing ones, and the expiring spike machinery is only legible
against the persistent tier/contract vocabulary it sits in. Extracting the
persistent core (terminology, tier vocabulary, Tier 3 contract, provenance
rules) into the standing RFC is a **required, dated close-out action** —
owner: Charlie Cheever; due within the reset close-out (by the 2026-08-26
target Decision at the latest); failure disposition: **this Decision remains
`Active` and may not be `Tombstoned` until an Accepted carrier has taken every
persistent obligation**. It is not a conditional "eventually." See the
expires-versus-persists note below.

> **Authority note (2026-07-25, LLP 0142 acceptance):** The standing
> RFC this action names now exists: LLP 0142 (Accepted 2026-07-25) adopts
> the tier vocabulary, terminology, and eligibility ceilings, the island
> isolation/no-bypass/conformance floor, the update/security/replacement/
> demotion floors, and the provenance and rights floors on its own
> authority. It is **not yet the complete carrier**: the dated close-out
> action above remains open until an obligation-by-obligation transfer is
> pinned (LLP 0142's persistent-obligation table and its open question 5),
> this Decision remains governing for Nothing, and it may not be
> Tombstoned. Direction of adoption: LLP 0142 adopts on its own authority;
> this Decision's non-normativity outside Nothing is unchanged.

What expires versus persists: the spike authorization, admission gates,
activation matrix, and window machinery **expire on 2026-08-19** (surviving
only through the recorded outcome and any Accepted successor). The
terminology; the tier vocabulary **and its eligibility/promotion ceilings**;
the Tier 3 contract as applied to the Nothing device; the isolation, no-bypass,
and conformance requirements for any island that survives the window; the
update/security ownership, replacement/demotion/retirement gates, and
distribution/shipping/legal review obligations; and the provenance rules all
**persist** for as long as any Nothing Tier 2–4 substrate exists. Everything else is a non-binding default
outside this device and window until the standing RFC adopts it.

LLP 0001 says Decisions generally do not need formal multi-model review. This
document nevertheless follows the full LLP 0001 review loop (artifacts under
`llp/reviews/`), because it revises a working direction recorded in the
**Active** decisions log (LLP 0016) and articulated in LLP 0002 (Draft).

## Context

LLP 0002 and LLP 0016 currently say that Expose uses mainline Linux rather than
Android's kernel fork. LLP 0039 reinforces an upstream-oriented kernel and
warns against depending on proprietary out-of-tree modules. LLP 0059
additionally considered a GKI-style unified kernel as Expose's scale strategy,
judged it "likely wrong," and **recommends against** it in favor of
per-SoC-family kernels. Those remain good
end-state goals, and this Decision does not reinstate a unified-GKI platform
strategy: Tier 2/3 GKI use below is a per-device bootstrap exception, not a
kernel-architecture choice.

The working Nothing Phone path does not currently satisfy them. It uses a
source-built Android common kernel configured to preserve the stock KMI,
stock-KMI vendor modules, proprietary firmware, and knowledge recovered from
the vendor HAL. The display evidence in
`docs/nothing-phone-4a-pro-display-path-decision.md` shows that the stock module
closure can expose DRM/KMS and the correct RM69260 panel. A particular
fbcon/VT-enabled configuration broke stock-module symbol compatibility; that
does not prove that every more-native configuration must do so. Generic KMS
calls are accepted, but stable scanout still appears to require policy normally
supplied by Qualcomm's SDM userspace.

LLP 0133 explains why reproducing that policy has consumed so much work. It
lists three reopening triggers for runtime HAL reuse, each with qualifiers: a
hard D6 deadline **that the learning path cannot meet, where a runtime-HAL
fallback is the difference between shipping and not**; the learning workstreams
exhausting their candidate lists **without producing a working keyboard replay
on either phone family** (that trigger was written for the learning
workstreams — LLP 0128 static decompile, LLP 0129 Cynthion bus-side, LLP 0132
trace oracle — keyed on a keyboard replay);
or a clean isolation mechanism that keeps a vendor daemon **outside Expose
proper**. None of those triggers has strictly fired: the deadline in this
document is one this document itself creates, the workstreams have not
exhausted their candidate lists, and the isolation mechanism below is proposed
rather than demonstrated. Likewise, LLP 0136's later conjunctive
fallback-decision gate — source-informed SDM tests, trace-oracle replay, and a
bus-side panel or power observation, all landed — has not fired because those
investigations are incomplete (its earlier disjunctive D3 work gate is a
different, weaker condition). This Decision deliberately replaces both the
undated trigger set and the undated evidence gate with a calendar timebox,
because elapsed time and opportunity cost are now part of the decision, not
because the prior documents' conditions were met. That substitution is this
Decision's own contribution and responsibility.

That decision can no longer remain implicit. Continuing to describe the
architecture as mainline-only while relying on GKI and stock vendor modules
makes it impossible to tell which dependencies are deliberate, temporary,
shippable, or accidental.

## Terminology

### Product architecture

The Expose-owned layers that define the system's identity: compositor, input
and motion policy, semantic tree, app runtime, system services, permissions,
package and storage authority, lifecycle policy, user interface, and public
SDK.

### Bootstrap substrate

The minimum kernel, firmware, driver, and device-specific userspace needed to
make a development target boot, display, accept input, persist data, and expose
hardware through an Expose-owned interface. A bootstrap dependency is not
automatically part of the long-term or shipping architecture.

### Native backend

An open implementation owned by Expose or an upstream project that talks to
documented kernel interfaces without running a proprietary vendor daemon.
Firmware loaded by an open kernel driver does not by itself make the userspace
backend non-native, although its licensing and redistribution still need to be
tracked.

Ownership and ABI quality are separate axes. Expose-owned userspace driving a
**private, pinned vendor kernel ABI** (for example, stock-KMI `msm_drm`
properties and ioctls) counts as *Expose-native-userspace* for this Decision's
D6 taxonomy, because Expose owns the running code and its policy. It is **not**
thereby *portable-native*: that label alone cannot satisfy a Reference-tier
native requirement. A per-device promotion Decision must evaluate the ABI's
portability, maintenance, and update risk explicitly.

### Mainline-friendly target

A target that runs the Expose product slice without an Android vendor HAL or
general Android runtime and has a credible upstream or upstreamable kernel path.
It may still load redistributable firmware and need device enablement work; the
label does not claim that it has cleared Expose's Reference or Supported device
bars.

### Vendor-compatibility island

A bounded process or process group containing only the vendor components and
Android-shaped support libraries needed for one named hardware function. Every
process, library, service, configuration file, and IPC dependency is declared
in the island manifest. A shared multi-HAL runtime or new general Android
support daemon requires another Decision. The island is isolated behind an
Expose-owned backend interface and is not allowed to become the system's policy
authority.

## Options considered

### Option A: Require mainline and native policy for Nothing to remain a product target

This is architecturally clean, but it makes the Nothing product path depend on
reverse-engineering every undocumented phone-specific state machine. It does
not prevent host product work, which should proceed under every option. The
current display evidence shows that tying the product target to this work can
consume months without validating the product thesis.

### Option B: Adopt Android/GKI and vendor HALs as the platform

This is likely the fastest route to broad hardware function, but it imports an
Android-shaped runtime, update matrix, attack surface, and policy boundary. It
would turn Expose into a UI and app-platform replacement on top of a shadow
Android hardware stack. That is a legitimate architecture, but it is not the
architecture described by LLP 0002 and is not adopted here.

### Option C: Use a bounded bootstrap substrate behind portable interfaces

This retains mainline and native hardware policy as the destination while
allowing a specific Android-derived dependency to unblock a specific device.
It also permits product work to proceed on host and mainline-friendly targets
without waiting for the phone. This is the proposed decision.

### Option C-minus: Authorize native work now, defer the island apparatus

A lighter variant of Option C: accept the substrate legalization, the Tier 3
contract, the dated pivot, and the two native candidates (bus-side
observation, instrumented-stockcert oracle) now, but **do not** pre-authorize
the island-specific apparatus (Gates B0–C execution, broker stages 2–3,
authority-matrix execution) — defer it to a successor Decision written only if
the native candidates fail to localize the blocker to secure-world/firmware.
This is a real alternative and its instinct is correct: the island apparatus
is heavy and the spike is expected to convert. **This Decision adopts a
contingent form of it rather than the full standing authorization** (see the
Decision section's "Contingent island authorization"): the apparatus is
written and reviewed now, but its *execution* does not open until the native
candidates have run and returned a non-adverse result. That captures
C-minus's proportionality benefit (no vendor execution is authorized on a
blocker the cheap disproof would have killed) while keeping C's benefit (the
reviewed apparatus exists, so a favorable native result does not then wait on
a fresh multi-round Decision inside an already-short window). Pure C-minus is
rejected only in that last respect: writing the apparatus now costs review
time already largely spent, and deferring it entirely would mean a favorable
disproof result arrives with no authorized path to act on before 2026-08-19.

### Option D: Pivot away from Nothing immediately

This avoids adding a vendor island and may be the right final result. It is not
chosen immediately because the Nothing lane already has source-built boot,
Expose-owned PID 1, input, persistence, recovery, and transient display
evidence. A final bounded attempt has positive expected value **conditional on
a concrete candidate capsule existing** — the Gate A conversion date below
makes that condition self-enforcing; an unbounded attempt does not have
positive expected value either way.

## Decision

### Mainline is the destination, not a prerequisite for every bootstrap image

Expose continues to target upstream or upstreamable Linux interfaces and an
Expose-owned userland. The word "mainline" describes the desired platform
contract and migration direction. It no longer means that every development
image on an Android-designed phone must use an unmodified upstream kernel
before product-layer work may begin.

LLP 0011's recommended glibc plus systemd direction, recorded as the current
base-system decision in LLP 0016, remains unchanged. Allowing GKI or a vendor
island does not make Android the Expose base OS.

### Permitted substrate tiers

Dependencies are preferred in this order:

1. **Upstream Linux plus open userspace.** This is the target state.
2. **Device-patched or Android common/GKI Linux plus open userspace.** Allowed
   while patches are upstreamed or hardware support matures.
3. **GKI plus pinned stock-KMI kernel modules.** Allowed as a named bootstrap
   exception when no open driver closure provides the required function.
4. **A sandboxed vendor-compatibility island.** Allowed only after the
   admission gates below and only for the blocked subsystem.

Tier order ranks **Android-architecture entanglement and migration distance,
not security exposure**. Tier 3 places vendor code in kernel context, where no
userspace sandbox can contain it; its attack-surface delta can exceed that of a
single digest-pinned Tier 4 executable in a locked-down namespace. The
Supported-device Tier 3 ceiling below therefore rests on entanglement, update,
and identity grounds, and any promotion Decision must argue those grounds
explicitly rather than treating a lower tier number as lower risk.

Firmware plus an open kernel/userspace driver is a different and less invasive
dependency than a running vendor HAL. The repository must classify them
separately rather than calling both simply "blobs."

Use of tiers 2 through 4 must be declared per device and per subsystem. No
fallback becomes a global platform default merely because it works on one
phone.

The following table is an eligibility ceiling, not shipping authorization. Any
Tier 2 or Tier 3 device outside development/research requires an Accepted
per-device promotion Decision. Tier 4 always requires the vendor-island
admission gates, and public use additionally requires an Accepted per-device
distribution or shipping Decision.

| Posture | Eligibility ceiling | Additional requirement |
| --- | --- | --- |
| Development/research image | Tier 4 | Lab-only labeling, provenance, and the safety contracts below |
| Community image (distribution posture) | Tier 4 | Accepted per-device distribution Decision for any Tier above 1, including redistribution rights or user extraction, GPLv2 corresponding-source review for any distributed kernel work, the shipping review below, measured limitations, and explicit unsupported-backend disclosure |
| `support_tier_0059 = Community` | Tier 4 | Same Tier-4 ceiling and distribution requirements as the Community image posture; the two are the distribution-posture and support-tier facets of the same Community level |
| Basic (LLP 0059) | Tier 4 | Community rules apply; Basic differs in support expectation, not in substrate eligibility |
| Supported device | Tier 3 | Accepted per-device promotion Decision for any Tier above 1; Tier 3 must cover security, update, KMI, rights, and maintenance; Tier 4 is outside this ceiling and requires a Decision that explicitly revises it |
| Reference device | Tier 3 | Accepted per-device promotion Decision for any Tier above 1; critical product backends remain native, and any exception must explicitly reconcile LLP 0089; Tier 4 is outside this ceiling |

Posture labels are orthogonal axes. The rows of *this* table mix two of them:
"Development/research image" and "Community image" are **distribution/
qualification postures** (who may run the image and under what labeling),
while "Basic/Supported/Reference" are `support_tier_0059` values (LLP 0059
defines exactly Community/Basic/Supported/Reference as support tiers —
"development/research" is not one of them). The axes are: `substrate_tier`
(Tiers 1–4 above), `distribution_posture` (development/research vs. community
vs. shipping), `support_tier_0059` (Community/Basic/Supported/Reference), and
`product_bar_0104` (LLP 0104's Bars A/B/C, where Supported/commercial is the
stricter bar than Reference — and note "Reference"/"Supported" name different
things in 0059 and 0104). A device carrying labels on several axes
must satisfy the **union of their restrictions** (most restrictive wins), and
commercial `product_bar_0104` maturity inherits every reference-phone
substrate restriction. Not every combination is valid. The admissibility mapping between
`support_tier_0059` and `product_bar_0104` is:

| `support_tier_0059` (low → high) | Minimum `product_bar_0104` constraints | Notes |
| --- | --- | --- |
| Basic | below Bar A (boot + display + touch + WiFi) | lowest tier |
| Community | LLP 0059's Community suite — boot + connectivity + voice call + basic camera (0059's literal definition; it *adds* requirements beyond Bar A but is **not a superset** — Bar A separately requires touch, GPU/compositor, and persistence, so the union of both applies; Bar-A-only never suffices) | community-supported daily driver |
| Supported | Bar B plus enough Bar C | daily-driver support commitment |
| Reference | Bar B plus minimum Bar C, **native-only for critical subsystems** | 0059's highest tier; 0104 says a reference phone must be credible for daily life, and Bar A alone is explicitly insufficient |

0059's Reference is its *highest* tier (everything tuned/benchmarked), so it
never maps to Bar-A-only; Bar A is boot/render only and insufficient for any
support commitment. "Reference"/"Supported" name different things in 0059
(support tier) and 0104 (device posture — where Supported/commercial is
stricter than a reference phone); `product_bar_0104` values are A/B/C. Every
assigned axis value must satisfy its own source contract, and LLP 0089's
native-only-for-critical-subsystems rule for Reference is preserved (not
weakened to native-first). 0059/0089/0104 are pinned or amended atomically at
close-out to match.
An exception exits by reaching a more native tier or by demoting or retiring
the device from the posture that disallows it. "Temporary" does not require
pretending that every vendor dependency will eventually be rewritten.

### Stock-KMI kernel-module contract

Tier 3 code executes in kernel context and cannot be protected by a userspace
sandbox. Every Tier 3 device therefore requires:

- an exact, dependency-closed, **necessity-audited** module allowlist with no
  implicit broad autoload. "Necessity-audited" is a defined test, not a label.
  (1) Declare the function-specific **root modules** for the subsystem under
  test (for D6 display: the DSI/panel/DRM/SDE roots), each with a written
  rationale. (2) Derive the module source roots from a **boot-chain
  inventory**, not a fixed list: inspect `vendor_kernel_boot`, `vendor_boot`,
  every `*_dlkm` partition, all vendor ramdisk fragments, and
  `init_boot`/`modules.load`/`modules.dep`/`ueventd` metadata together (per LLP
  0120's Path B inventory), resolve the dependency closure across every
  discovered root, and record build identity, partition, path, and digest for
  each module. Record affirmative evidence when a potential root is absent or
  non-module-bearing. A module referenced by `modules.dep` but not found in the
  *selected* ramdisk directory is a multi-root resolution gap to resolve,
  **not** an assumed partition absence to hard-code around. (3)
  Graph reachability is necessary but not sufficient for admission: any module
  admitted as "necessary" (rather than merely dependency-closed) needs
  empirical evidence — a runtime `request_module`/autoload observation or a
  controlled leave-one-out (root or module removed, subsystem shown to fail).
  (4) Track "dependency-closed" and "empirically necessary" as distinct
  attributes; reject modules outside the closure. The **approved set is an explicit union**
  of the separately audited subsystem closures (display, and any USB/input,
  storage, and bootstrap tranches a D6 run needs) plus named Expose helper
  modules; the runtime loaded set must equal that union at the credit boundary,
  and kernel autoload is fail-closed **throughout construction, not only after
  the union loads** — otherwise a module can trigger `request_module()` while
  earlier modules initialize. The load transaction is therefore: (1) **before
  the first admitted insertion**, disable and read back automatic usermode
  module loading (empty `kernel.modprobe`), retaining only the pinned
  explicit-fd loader; (2) **whole-file preparse and canonicalize the manifest before the first
  insertion** (reject overlong or unterminated recipe lines and argument
  overflow — the current loader's fixed line buffer would otherwise pass a
  truncated option string to `finit_module`; add truncated-option fixtures),
  then load and verify the exact union by a **write-sealed memfd** (or an attested
  immutable/read-only backing inode — a same-fd hash prevents pathname
  substitution but not inode mutation between hashing and `finit_module`),
  treating `EEXIST` as **fatal on any creditable boot** (a preloaded same-name
  module from an ambient helper is not the manifest artifact, and neither
  `/sys/module/<name>` nor name-set equality can prove the loaded instance's
  bytes/arguments; the conservative rule is to reject every `EEXIST` rather
  than trust a name); (3) attest parameters and firmware; (4) set and
  read back `kernel.modules_disabled=1` (irreversible for the boot); (5)
  re-attest the union at the credit boundary. A process-local `CAP_SYS_MODULE`
  drop is *not* sufficient. On any **mid-sequence failure**, stop further
  Expose-triggered insertion, record durable evidence, and immediately reset or
  safe-halt — explicitly acknowledging that already-loaded kernel code may
  continue running (workqueues, callbacks) until reset, so "no further vendor
  execution" means no further *insertion*, with reset the only true stop. The
  negative suite must test explicit insertion, a preloaded-wrong-artifact/
  `EEXIST` case, and a real `request_module()`/autoload path **during module
  initialization** on the exact admitted kernel/config. Provide positive and
  negative fixtures. The current 170-module Nothing closure is a combined
  display/touch/GPU/etc. set (it includes, for example, `goodix_fp.ko`
  fingerprint support — display-path doc lines 116/173/198) and has not yet
  been reduced this way, so relabeling the same broad set as "audited" without
  applying this test does not satisfy the contract;
- kernel source commit, configuration, compiler, KMI symbol set, module hashes,
  and load order recorded in the build manifest — preferably machine-readable
  for LLP 0138's verification spine. **Module identity includes each module's
  exact argument string and expected effective parameters** (e.g. the
  `msm_drm.ko dsi_display0=qcom,mdss_dsi_rm69260_...` selector, whose loss
  silently selected the wrong panel — display-path doc ~line 1206), the
  relevant bootconfig/cmdline/DT selectors, and the expected readable
  `/sys/module/*/parameters/*` values; the same open fd is hashed and loaded.
  **Firmware integrity is runtime, not build-time only:** an immutable,
  manifest-bound firmware store backs every load, runtime `request_firmware()`
  requests (including late/asynchronous ones) are inventoried, and userspace
  firmware fallback is disabled or mediated. Negative tests cover missing,
  altered, late-requested, wrong-option, and wrong-effective-parameter cases;
- source, license, provenance, and redistribution classification for every
  module and firmware input;
- fail-closed behavior when the KMI, module, firmware, or stock-build identity
  differs from the reviewed manifest;
- explicit recording of kernel taint state and the additional kernel attack
  surface;
- an update and security-response owner; and
- a native-replacement, device-demotion, or device-retirement gate.

A successful load against one stock build does not authorize the same module
set against a later OTA or successor device.

**Current implementation status, owner, and precondition.** The boot path in
the repository does not yet meet this contract: the stage0 module loader logs
and counts load failures but continues boot rather than failing closed; the
initramfs build treats missing module-dependency closure as a warning (it
warns-and-skips `modules.dep` entries not found in the *selected* ramdisk
directory, e.g. `pcie-pdc.ko` and `qcom_glink_spss.ko` — which the multi-root
audit must resolve against `vendor_dlkm`/`system_dlkm` rather than assume are
absent from the device, since naïve fail-closed behavior would otherwise break
every boot until the allowlist is curated); and the source-kernel build
defaults to disabling module-signature protection even though LLP 0114's M5
result (`bootimg-stockcert-001`) proved a protected stock-certificate path.
Two clarifications on that result: preserving `CONFIG_MODULE_SIG_PROTECT`
protects exports and authenticates stock `system_dlkm` modules, but unsigned
vendor modules still load with `sig_ok=0` — for those artifacts the
digest-pinned manifest is the integrity mechanism, and under the unlocked lab
boot chain it provides **artifact consistency, not adversarial integrity**
(a module and its expected digest could be replaced together); authenticating
the manifest through a measured or signed boot artifact is deferred to any
promotion Decision. And whether
the protected path admits the full D6 display closure plus Expose's own
(non-stock-signed) helper modules is testable early in the window, before the
first Tier 3 D6 candidate run, and should be tested then.

This Decision carries the assignment itself rather than delegating it:
**owner: Charlie Cheever, with agent implementation support; dated
deliverable: validated before the first non-qualification (D6-candidate) phone
run and no later than 2026-08-05; budget: at most four person-days, mostly bench work that does not
consume attended sessions.** The minimum in-window scope is: a curated
allowlist produced by the multi-root necessity audit above (modules absent
from the selected ramdisk directory are resolved against the other partition
roots, not hard-excluded as "missing from the partition") at
manifest-build time; a defined pre-load identity tuple (kernel
source/config/compiler/KMI identity, boot slot and boot-chain identity,
module and firmware hashes, load order); manifest verification before module
loading; fail-closed abort on manifest mismatch or allowlisted-module load
failure, where "abort" means no further insertion or vendor-userspace launch (already-loaded kernel code may run until reset), followed immediately by reset or safe-halt, durable
failure evidence written before recovery action, and bounded return to
fastboot or recovery. Because a single pre-module sink can itself fail, the
contract requires **two independent durable evidence paths** (for example a
proven `pstore`/`ramoops` region plus a persistent boot-artifact error
record recoverable without loading the rejected closure); if every path fails,
the defined behavior is safe-halt to bootloader, never silent continuation.
Executable negative tests cover identity mismatch,
wrong-slot artifacts, missing dependency, load failure, read failure,
signature-policy failure, and evidence-write failure; and `MODULE_SIG_PROTECT`
preserved. **One rule governs execution rights:** the owner-signed lawful-source and
modified-environment determination is required from the **first
Expose-controlled action** on any proprietary artifact — acquisition,
extraction, static analysis, selection, packaging, Stage0 module loading, and
execution alike (Stage0's own vendor-module loading is explicitly in scope,
since Stage0 is Expose). Gate A requalification, the stockcert oracle, ordinary
Tier 3 diagnostics, and creditable runs are all covered. The determination is
made at **Gate A-0** (before Gate A analysis) and covers lawful source,
extraction and static-analysis authority, modified-environment restrictions,
permitted tool/model/provider exposure, evidence handling, and the second
operator's lawful path. Only firmware demonstrably loaded before any
Expose-controlled stage (boot ROM, bootloader, TEE/secure-world, modem/DSP
firmware the device loads before Expose runs) is out of scope and is instead
**inventoried separately** as accepted platform firmware. **Legacy evidence
already consumed** (e.g. the May composer static review, which extracted and
analyzed proprietary binaries) cannot be governed retroactively by a later
signature; the rule is prospective. Such prior artifacts require either a
retrospective, artifact-specific provenance/rights/exposure record pinned at
acceptance, or quarantine and lawful reacquisition and reanalysis after Gate
A-0. This Decision does not imply a prospective rule already governed past
work. Creditability adds the hardening and reproduction
requirements; it does not create the underlying right to execute.
`MODULE_SIG_PROTECT` may be disabled **only** for named, attended, expiring,
non-credit diagnostics; every creditable Tier 3 run preserves it. Its
guarantee is protected import/export enforcement informed by each module's
`sig_ok` classification — not `MODULE_SIG_FORCE`-style rejection of every
unsigned module — so the contract tests both protected-symbol denial and the
expected `sig_ok` classes rather than claiming blanket authentication.

The pre-module evidence sink needs its own proof, because the current
substrate is adverse: LLP 0122 records stock bootargs `console=ttynull` and
`qcom_geni_serial.con_enabled=0`, and a live serial/ACM console is not durable
unless a host is attached and capturing. The deliverable must therefore
demonstrate an early negative test in which a pre-module manifest mismatch is
retrievable *after* the recovery action through a built-in sink. To avoid
circularity, **both sinks must be operational before the module transaction
begins and must not depend on loading any module from the closure under test**
(a bootstrap-module tranche that itself needs verification/loading, and cannot
record its own admission failure, does not qualify — that option is removed).
Concretely: a `pstore`/`ramoops` region whose post-recovery retrieval was
*proven in a prior boot* (not merely registered — LLP 0122 shows registration
without retrieval), plus a second independent pre-insertion channel (e.g. a
bootloader/UART-visible marker or a predeclared non-boot-chain data-partition
record — **but note the current UFS-backed data/rootfs path does not qualify as
pre-insertion evidence**, since Nothing storage appears only after
`qcom_ice.ko`/`ufshcd-crypto-qti.ko`/`ufs-qcom.ko` load and those are not built
into the base kernel; a qualifying second sink must be genuinely
pre-transaction (a bootloader/UART or reserved-memory channel), or storage is
built into the trusted base and requalified, else Tier 3 is mechanically
**ineligible** and the pivot applies). **Qualification runs may not write
boot-chain partitions:** any persistent or raw sink must first satisfy LLP
0138 Workstream B items 1–11 and the imported LLP 0134 destructive-write
rules, and the preferred design is a proven ramoops configuration plus an
ordinary predeclared data/rootfs record — ramoops alone is not assumed, since
LLP 0122 shows prior ramoops retrieval returned zero files and one malformed
persistent path reached an EDL-only state, so post-recovery retrieval of **two
genuinely independent** sinks must be demonstrated. Naming serial/ACM and
`pstore` as candidate sinks is not the same as proving they work before the
broad closure loads; the proof is required.

**If the Tier 3 deliverable itself misses 2026-08-05** with no qualifying full
LLP 0120 D6 recorded, the default mirrors the Gate A conversion pattern: no
further Tier 3 phone run may earn D6 credit, the lab exception has already
expired, and the device window is effectively closed to creditable Tier 3 work
— the remaining window runs host-first toward outcome 3 unless a full LLP 0120
D6 under a compliant Tier 3 load lands first (display alone never preserves
credit). No owner action is needed for this default.

This contract is unconditional **in every state where this Decision is
operative** — LLP 0138's native-only mode under dual or late acceptance does
not waive it. One activation cell — this Decision not accepted, LLP 0138 accepted — is
outside this Decision's own power to bind, since an unaccepted document binds
nothing. That gap is now closed on the other side: **LLP 0138 independently
adopts this same Tier 3 fail-closed precondition** in its "Tier 3 stock-KMI
fail-closed precondition" section, on its own authority and with the same
owner and day-3 target, so no activation cell permits unhardened
kernel-context vendor-module D6 credit. LLP 0138 adopts this full
contract **by reference** (its complete text, not a summarized subset), which
is what keeps the two aligned without duplicating and drifting; the acceptance
requirements below still verify that reference is intact so no gap reopens
it rather than discovering it on 2026-08-19.

**"Implemented candidate" versus "validated deliverable," and the
qualification carve-out.** Module insertion mutates kernel state and is
write-capable, so **no Expose-side Tier 3 stock-KMI insertion runs for
D6-candidate or creditable purposes before the deliverable is validated**. But
the deliverable's *own validation* needs exact-device runs (leave-one-out
necessity, a real `request_module()` autoload-seal negative test, and
post-recovery evidence-sink proof) that host and static preflight cannot
establish. Those runs are therefore explicitly permitted as a bounded
**hardening-qualification phase**: host/static preflight first, then a tightly
bounded, attended, **temporary-boot, non-credit** exact-device qualification
run with pinned artifacts, a proven recovery path, and predeclared stop
conditions. A qualification run implements and proves the fail-closed contract;
it can never itself be a D6-candidate or creditable run, and packaging
mechanically rejects any other module-loading artifact while qualification is
incomplete. The deliverable is "validated" only once qualification passes; the
deadline reads **"before the first non-qualification (D6-candidate) phone
run," no later than 2026-08-05**. The only **no-Expose-Stage0-controlled-insertion** pre-validation device work
is the instrumented-stockcert oracle (a single explicit `runtime_mutation`
exception, below — stock Android does load `sig_ok=0` vendor modules, but not
under Expose Stage0 control) and the **stock-side** bus-side capture;
the Expose-side bus capture requires loading the stock-KMI closure and so is
insertion (it runs during the hardening-qualification fixture or after
validation, not as pre-validation work). No Expose-side stock-KMI run —
qualification or otherwise — may earn a creditable substrate outcome (1 or 2)
before validation; a full-LLP-0120 D6 always occurs
on the validated hardened substrate, so there is no "D6 with hardening
outstanding" state.

**Global phone-side safety.** Every phone-side action authorized by this
Decision — Tier 3 hardening-qualification runs, source-kernel requalification,
the bus-side observation, the stockcert oracle, any native replay, and any
Gate B0/B1 island execution — inherits **LLP 0126's host-and-serial
identification rule and LLP 0134's Claim Rules, Atomic Locks, Run Capsule
Requirements, Common Safety Rules, Destructive Write Policy, and Stop
Conditions**, not only the Gate B0 subset. Because LLP 0134's Run Capsule
Requirements delegate their base fields to LLP 0130 §Run Capsules and
`docs/run-capsule.template.yaml`, those are **pinned transitively** in the
acceptance manifest. **This Decision also independently adopts and
acceptance-pins LLP 0138 Workstream B items 1–11** (the general Stage0 runner
safety gate — parser overflow/argument-overflow rejection, fail-fast on
command failure, host-side recipe validation, risk classification,
destination/byte-range allowlists, and the bundle-manifest binding) as a hard
precondition for *every* new `runtime_mutation`, persistent-write, raw-write,
qualification, or D6-candidate phone payload — because in the 0137-accepted /
0138-not cell LLP 0138's own freeze is non-operative and LLP 0126/0134 do not
supply those parser/execution protections (the current recipe runner uses a
1024-byte line buffer, caps at 32 arguments, and continues after command
failure). This global import binds in every activation cell. Any exception
must be named explicitly and must use a dedicated, host-validated harness, not
the unrestricted recipe runner.

**Priority when deliverables collide:** LLP 0138's Stage0 safety gate and
this Tier 3 hardening outrank Gate A island prerequisites, and the host
product slice keeps its protected weekly cadence per LLP 0138. If Tier 3
hardening and Gate A cannot both land by 2026-08-05, the island slot converts
(per the Gate A conversion date) and the remaining window is spent on
outcome-1 candidates. This collision default is written here so it is not
negotiated under deadline pressure.

**No "hardening outstanding" near-miss state exists.** Earlier revisions
carried a provisional "full LLP 0120 D6 met, Tier 3 hardening outstanding"
state. Under the qualification carve-out above, the Tier 3 deliverable is
*validated before any D6-candidate run*, so a full-LLP-0120 D6 always occurs on
the already-hardened substrate — the "hardening outstanding" state is
unreachable and has been removed. The outcome record still carries three
independent fields (`llp0120_outcome`, `substrate_disposition`,
`hardening_status`) to keep D6-achievement distinct from substrate credit, but
for a native Tier 3 D6 `hardening_status` is `met` by construction.

The only residual provisional case is a reproduction tail, and it is **never
recorded as D6 achieved** while a Required LLP 0120 item is outstanding.
Non-operator reproduction is a *Required* LLP 0120 item, so if every other
Required item is met but reproduction is not yet captured on 2026-08-19, the
record is the **nonterminal** state `d6_candidate_pending_reproduction` (not
`llp0120_outcome = D6 achieved`), with a **seven-calendar-day** tail; host
execution is schedule-driving on 2026-08-19 regardless. The reproduction tail is **native-only**: a native run (Tier 1/2 or hardened
Tier 3) converts to `D6 achieved` / outcome 1 if reproduction lands within the
tail, else outcome 3. A **compliant-island** D6 gets no tail — non-operator
reproduction of an island result would require a fresh vendor-island run after
2026-08-19, when spike authority has expired (that needs an Accepted successor
Decision), so an island D6 must have reproduction complete by 2026-08-19 or it
records outcome 3. A display-only result — pixels without the rest of the LLP
0120 contract — is never D6; it is an ordinary LLP 0120 "Partial demo recorded
and intentionally descoped" (outcome 3).

### Vendor-island admission gates

Admission is staged. Each gate authorizes strictly more than the previous one,
and an earlier gate never implies a later one. This replaces a single
admission test whose conformance requirement would otherwise be circular — a
vendor implementation cannot have passed conformance before it exists. **No
vendor-island userspace executes under Expose during Gate A**: the first
vendor-island-userspace execution of any kind is authorized only by Gate B0.
Gate A's own work is static except for one carve-out — item 8's source-kernel
config-delta requalification necessarily loads stock-KMI *kernel modules* to
prove the KMI, signature path, and module closure still hold under the new
config. That is Tier 3 module execution, not vendor-island userspace: it is
governed by the Stock-KMI kernel-module contract and requires that contract's
owner-signed execution-rights determination (for modules and firmware)
**before** it runs, not merely for D6 credit. Kernel-context vendor code does
not get the looser "rights only for credit" rule that would otherwise read
into the lab exception.

**Contingent island authorization.** The gates below are written and reviewed
now, but the island's *execution* authorization is contingent, not standing.
No Gate B0 vendor execution may open until **both** native candidates
(bus-side observation and instrumented-stockcert oracle) have run and their
pre-registered result does **not** localize the missing operation to
secure-world/firmware. If it does, the island slot is cancelled outright (per
the native-candidate gate) and the apparatus never activates. This is the
adopted contingent form of Option C-minus: the reviewed machinery exists so a
favorable disproof result has an authorized path to act on before 2026-08-19,
but it stays dormant unless the cheap native disproof clears it.

**Gate A — authorization to build (static, plus the item-8 requalification
exception).** All of the following must be true before island integration work
begins. Gate A is static except that item 8's source-kernel config-delta
requalification loads stock-KMI kernel modules under the Tier 3 contract (not
vendor-island userspace); no vendor-island userspace executes in Gate A:

1. A named hardware gate blocks an active milestone.
2. Existing evidence identifies a particular vendor component or policy
   sequence likely to clear that gate, recorded as a **candidate capsule**: the
   executable, wrapper, or library entry point; its transitive ELF and `dlopen`
   dependency closure; required files, properties, services, and the IPC
   substitutions Expose must provide; the expected lower payload or kernel
   interface it drives; and the device nodes and ioctl families it needs. If no
   candidate capsule can be named, the work is **dependency reconnaissance** —
   legitimate, but it cannot receive schedule credit as a D6 path. The current
   evidence is adverse to the obvious candidate: the composer static review
   classifies `vendor.qti.hardware.display.composer-service` as a Binder front
   end above SDM/HWC without a named lower payload, so a viable capsule, if one
   exists, is more likely a smaller extracted library path — naming it is real
   work, not paperwork.
3. The native experiment budget has reached its written stop condition. For
   the single display spike authorized by this Decision, the prior body of
   native experiments recorded in LLP 0133 and the Nothing display decision is
   accepted as satisfying this condition; this is a **one-time waiver, usable
   only for this spike and never again invocable**, and the spike packet must
   enumerate the prior experiments (by run ID from
   `docs/nothing-phone-4a-pro-display-path-decision.md`) that constitute the
   satisfied budget.
4. The Expose-owned interface above the island is defined before integration.
5. The product-facing contract has a real non-vendor implementation runnable on
   host or mainline-friendly hardware, with conformance fixtures written.
   Private panel-init mechanisms below that contract do not need fake host
   implementations.
6. Success, disproof, person-day and dependency budgets, resource budgets, and
   removal criteria are defined before the spike runs.

7. A **static brokerability analysis** (no execution): the candidate's ELF and
   `dlopen` closure, the private payload schemas it needs, its DRM-open/ioctl
   expectations, and a credible interception point at which the broker can
   deny it a real DRM fd are all enumerated on paper. The *executed*
   brokerability proof (the candidate actually loading against the proxy and
   rejecting an undeclared operation) is **not** a Gate A item — it is vendor
   execution and belongs to Gate B0.
8. A **kernel-capability audit** confirming the substrate can provide the
   minimum profile below. The stock Nothing GKI config **cannot**: it has
   `CONFIG_PID_NS`, `CONFIG_CGROUP_PIDS`, and `CONFIG_CFS_BANDWIDTH` unset
   (though `CONFIG_CGROUP_BPF`, `CONFIG_NET_NS`, and `CONFIG_SECCOMP_FILTER`
   are set). Passing this item therefore requires a source-kernel config delta
   enabling the missing controls, together with requalification of the KMI,
   protected-signature behavior, the full module closure, boot behavior, and
   every isolation negative test — or Gate A is **declared failed on the
   existing substrate** and the slot converts. This item cannot be waved
   through.

**Gate A conversion date.** If Gate A has not passed by **2026-08-05**, the
island experiment slot automatically converts to native or reconnaissance work
and can no longer earn D6 credit in this window. No owner action or new
Decision is needed for that conversion; it is the default.

**Gate B0 — authorization for vendor-island-userspace execution
(reconnaissance, non-credit).** Gate B0 is the **first** gate that permits
vendor-island *userspace* to execute under Expose (the stockcert oracle's
kernel-context vendor execution is separately governed by its pre-B0
`runtime_mutation` exception), and it carries the executed brokerability
proof: the
chosen entry point loads against the proxy boundary, receives no real DRM fd,
completes one benign typed operation, and demonstrably rejects an undeclared
ioctl or property payload. **The Gate B0 benign operation must not reach the
physical display with unenforced values** — because the broker holds the real
fd and is the sole submitter, denying the island an fd is not enough on its
own. So the stage-2-before-physical-effect rule applies here too: Gate B0's
benign operation either targets a synthetic/non-physical endpoint, or, if it
reaches the device at all, runs under the same enforced value/range/ordering/
dwell/brightness/refresh/timeout/retry limits required at Gate B1/C. No
stage-1-only operation ever drives the real panel. The preferred ordering avoids even this by
collecting the initial typed trace **stock-side** (the instrumented-stockcert
oracle below, which is kernel-context vendor execution under the single bounded
pre-B0 `runtime_mutation` exception, *not* vendor-island userspace) and
building the broker policy from it first. Any Gate B0 execution requires all
of:

9. The required binaries, libraries, firmware, configuration, and kernel
   interfaces enumerated and pinned by digest.
10. **The project owner's signed affirmative execution-rights determination**:
    the lawful source of each artifact, any device or firmware license
    constraints on execution in a modified environment, and either a lawful
    path for a second operator to obtain the artifacts and reproduce the
    result or an explicit single-operator limitation on the evidence.
    Recording unresolved uncertainty does not authorize execution.
11. The minimum profile below, an exact predeclared operation envelope,
    explicit written risk acceptance by the owner, and LLP 0134's operator,
    recovery, and destructive-write safety rules. Gate B0 runs, including the
    executed brokerability proof, can never earn D6 credit.

Because the executed brokerability proof lives in Gate B0, Gate A "passes" for
conversion-date purposes once its static items (1–8) are complete; the slot
survives past 2026-08-05 only if the Gate B0 brokerability proof has also then
succeeded under B0 authority.

**Gate B1 — authorization for creditable device execution.** Additionally:

12. The mediating broker's **enforcing stage 2** is active (not merely stage 1,
    which rejects undeclared operations but defers value/range checking): every
    Gate B1 and Gate C run must enforce values, ranges, transition ordering,
    dwell, brightness, refresh, timeout, and retry limits, with the
    corresponding negative tests, **before vendor code affects the physical
    device**. Stage 1 is limited to stock-side trace compilation and tightly
    bounded Gate B0 non-credit reconnaissance.

**Gate C — authorization to count D6 success.** Additionally:

13. Both the vendor-backed and non-vendor implementations pass the shared
    conformance suite.
14. Resource use (memory, CPU), startup time, active and idle power, frame
    latency and jitter, crash and recovery behavior, and the dependency/update
    surface are measured and reported, and the budgeted quantities are within
    the predeclared budgets.

Gate C is **necessary but not sufficient** for outcome 2. Counting a
compatibility D6 also requires satisfying the pinned LLP 0120 contract in
full — its Required list and Interactive Text Input Contract (visible built-in
text, physical-keyboard echo, command execution, persistence across reboot and
power cycle, documented recovery, same-device evidence, and non-operator
reproduction) — on one device with no cross-device composition. The
non-operator reproduction requirement is why Gate B0's rights determination
must address a second operator's lawful artifact path — and, because counting
outcome 2 depends on it, a lawful second-operator artifact path is itself a
hard Gate C dependency, not only a Gate B0 one. If none exists for this
device, outcome 2 is unreachable regardless of engineering success, and the
window should be planned as outcome-1-or-3 from the start.

"Run enough Android until it works" does not pass these gates.

### Interface and isolation contract

Every admitted island must satisfy these requirements:

- Product code talks only to an Expose-owned, versioned backend interface.
- Android properties, AIDL/HIDL types, vendor Binder objects, service names,
  filesystem paths, and lifecycle assumptions terminate inside the adapter.
- A device manifest selects the backend explicitly. Absence of a declaration
  is an error, not an implicit or automatic native-to-vendor fallback.
- A per-process dependency manifest is enforced by kernel isolation controls
  and a mediating broker. Adding a new compatibility service or broadening
  privileges fails closed and requires review.
- The island receives only the device nodes, ioctls, sysfs paths, firmware,
  files, and IPC endpoints required by its manifest. Kernel controls and the
  broker enforce those grants; declaration alone is insufficient.
- Filesystems are read-only except for explicit private state; **island-visible
  sysfs is read-only, and every write-capable device or sysfs endpoint with a
  physical effect exists only in the broker's namespace**. Package data,
  user documents, credentials, and unrelated devices are unavailable.
- Network access is denied unless the hardware function requires it and the
  exception is documented.
- The process has a defined crash-to-safe-state and recovery protocol, with
  bounded CPU, memory, file-descriptor, and startup-time budgets. Independent
  restart is required only where testing proves that restart is safe; otherwise
  recovery may deliberately reset the subsystem or device.
- Calls, failures, crashes, restarts, and resource use are observable from
  Expose-owned diagnostics.
- The backend has conformance tests shared with its host/mainline/native
  implementation.
- A build can disable the island and produce a clear unsupported-backend error.

**Enforcement: broker plus minimum profile.** The base profile for any island
execution is: a dedicated unprivileged UID and GID with supplementary groups
cleared; all capability sets (including bounding and ambient) dropped;
`PR_SET_NO_NEW_PRIVS`; inherited file descriptors closed or sanitized before
exec; the process non-dumpable with ptrace denied; mount, PID, and network
namespaces; read-only mounts outside declared private state; a device-node and
sysfs-path allowlist enforced by mount controls and the cgroup-v2 BPF device
hook (`BPF_CGROUP_DEVICE`); a seccomp syscall allowlist synchronized across
all threads; and cgroup CPU, memory, and `pids.max`/rlimit budgets, each with
a negative conformance test. The broker itself runs as a separate identity,
contains no vendor code or vendor-loaded plugins, and treats every RPC input
as untrusted. That profile alone
cannot enforce the display authority matrix below: once `DRM_IOCTL_MODE_ATOMIC`
is admitted, device-node and seccomp filtering cannot validate the nested
object/property graph passed through userspace pointers, and a DRM lease
limits objects but not all operations on them. Therefore any **Gate B1 or Gate
C-creditable display run requires an operation-mediating DRM/buffer broker**
that enforces object, property, and operation allowlists, with negative tests
for forbidden modes, timing and composition operations, unrelated properties,
undeclared sysfs paths, and undeclared device access. The topology must be
**no-bypass, with exactly one topology**: the broker holds every real DRM
primary or lease fd for its entire lifetime; the island receives only typed
RPC or a synthetic/virtualized endpoint, never a real fd by direct open,
inheritance, or `SCM_RIGHTS` passing (a DRM lease fd is a real fd and is
never given to the island); "handoff" means a change of permitted operations
inside the broker, never an fd transfer; and broker death fails the island
closed. If the candidate capsule cannot operate
without holding a real DRM fd, that is recorded as a no-credit disproof, not
grounds for weakening the boundary. Execution under the profile alone is
limited to **Gate B0 non-credit reconnaissance**.

The broker is the sole kernel-facing ioctl submitter **for the island's
scanout-control / KMS / primary-node path**; the island produces only a typed,
bounded mechanism request (a state-machine IR), never a raw ioctl. This scopes
broker exclusivity to island-originated display-control operations — it does
**not** disturb ordinary per-process Mesa/render-node GPU access, which LLP
0002/0016 preserve; any system-wide DRM mediation would be a separate,
explicit amendment to those documents and is not intended here. To close time-of-check/time-of-use races, the broker **deep-copies every
nested or pointer-bearing payload into broker-owned memory under a canonical
schema before validation**, checks all nested lengths and offsets, and never
lets an island-owned pointer or mutable control structure remain kernel-visible
between validation and submission; mutation-race and nested-payload fuzz tests
are required. This userspace isolation contains **vendor userspace only** — it
does not contain Tier 3 kernel modules, which remain in the kernel TCB (see the
TCB table below). It is budgeted **outside the five-person-day spike cap**, as a
pre-Gate-B1 bounded support task under LLP 0138, and built record-first — but
"record-first" refers to *enforcement of admitted operations*, not to the
schema boundary. **Even stage 1 is default-deny at the typed-IR boundary**: an
undeclared operation, ioctl, or property is rejected in both stages; what
stage 1 defers is only the value/range checking of *admitted* operations,
which it records for stage 2 to compile into allowlists. Validation is not an
operation-name allowlist alone: because the island supplies panel-init,
power, backlight, private-property, and retry sequences, the broker validates
values, ranges, transition order, dwell time, brightness, refresh, timeout,
and retry limits, with negative tests — an opaque DCS or timing value can
wedge or stress the panel. The trace-oracle half validates the predeclared
operation graph and emits a replay recipe for Expose-owned code — containment,
evidence capture, and native migration in one component, with
native-migration value even if the island never earns credit.

The copy boundary makes final display pixels vendor-visible, so those pixels
are **sensitive**. Gate C nonetheless requires LLP 0120's visible prompt,
per-keystroke echo, and command results, so "synthetic frames only" is
reconciled by a narrow **synthetic D6 test-frame profile**: a fixed banner, a
fixed prompt, an allowlisted command set and a test token, echoed *test* input
(not arbitrary keystrokes into private surfaces), and non-sensitive results.
Arbitrary application content, lock-screen, real messages, and private
surfaces remain denied, with a negative conformance test proving they never
reach the vendor-visible buffer. Buffers are zero-initialized and zeroized on
release, and the primary/render-node, dma-buf, and fence ownership and
lifetime are specified for both resident and handoff variants (the broker owns
every real fd; the island holds none). A
brokered copy — Expose supplies a flattened raster, the broker copies it into
a vendor-visible buffer, and only fences and status cross back — is an
acceptable first design even though it costs a copy.

**Trust boundaries (TCB).** These are distinct and must not be conflated:

| Layer | What it is | Containment |
| --- | --- | --- |
| Tier 3 stock-KMI modules | Vendor code in kernel context | **In the kernel TCB — not containable by any userspace sandbox.** Governed only by the fail-closed load contract, identity pinning, and taint recording |
| Digest-pinned artifacts (unlocked lab boot) | Modules/firmware verified against the manifest | Artifact **consistency**, not adversarial integrity or authenticated boot |
| Vendor-island userspace | The compatibility process | Contained by the broker + minimum profile; holds no real DRM fd |
| Product promotion | Reference/Supported eligibility | Separate decision; a lab D6 authorizes none of it |

**Display authority matrix.** The **hypothesis** — not established fact — is
that the missing display behavior is policy normally supplied by vendor
userspace; the display record shows accepted KMS/DSI/rail/kickoff with missing
frame accounting but does not localize the cause to userspace (it asks the
next test to name a source-informed side effect). The two native candidates
must produce evidence distinguishing a vendor-userspace cause from a
kernel/DT/firmware/secure-world one before the island earns schedule credit
(this is the Gate A candidate-capsule and the secure-world cancel gate).
Assuming the hypothesis holds for design purposes, ownership is assigned
operation by operation, not by slogan:

| Operation | Owner |
| --- | --- |
| DRM master and every DRM lease fd (held by the broker for its lifetime; never given to the island) | Expose |
| Mode selection, refresh policy, app-visible timing | Expose |
| Composition of all app/system content into the final buffer | Expose |
| Presentation timing, frame identity, and page-flip scheduling | Expose, always (the broker executes Expose's already-scheduled requests) |
| Construction, validation, and **submission of every island-path DRM ioctl** (KMS/scanout-control on the primary node, including atomic commits) | Broker, always — no exception for the island path. Under the no-bypass topology the island never holds a real DRM fd and can never submit an ioctl. (Ordinary per-process Mesa render-node access is unaffected.) If the spike disproves native steady-state, a resident island may at most *propose* the bounded typed per-frame commit IR that the broker validates and submits; it does not submit, and it never chooses timing or order |
| Panel initialization, power and backlight sequencing, private panel-feature properties, vendor fence orchestration, device-specific retry ordering — expressed as typed IR, executed by the broker | Island proposes (bounded mechanism-policy); broker validates and executes |
| Crash detection, recovery decision, and subsystem reset | Expose |

The island-owned row is real, bounded hardware-specific policy, not pure
mechanism. This Decision names that plainly: it is a **limited bootstrap and
research exception to LLP 0089's broader recommendation that display remain
native (native-only for critical subsystems at Reference)**, confined to below the flattened-buffer contract and to this device
and window. It does **not** change Reference-tier eligibility: the tier table
above keeps Tier 4 outside the Reference ceiling, and outcome 2 below does not
satisfy LLP 0089's Reference posture. Any island ownership above that row —
composition, timing policy, input, app buffers, semantic state — is prohibited
and would require a Decision explicitly superseding LLP 0089.

The **one-shot initialization-and-handoff design is a hypothesis, not an
evidence-backed preference**: the vendor component would establish the missing
hardware state (panel/video kickoff arming), then exit or relinquish DRM
authority to Expose's native path, whose atomic commits are already accepted.
The recorded evidence is adverse to the naïve version — latched display state
releases when the committing DRM fd closes. Per **LLP 0120's D3 run log** (all
Clear-lane, since 0120 reuses run numbers across lanes): Clear run 104's
parent observed the state drop after its child exited (the display-path doc's
summary describes 103/104 only as all-plane pre-null pruning; the drop
observation is in LLP 0120's record), Clear runs 121 and 122 confirmed release
after fd close, and Clear run 105 is the held-open control where same-fd state
persisted. The spike must therefore predeclare a
**handoff-survival preflight** — with the broker holding the fd throughout,
does armed state survive an in-broker permission transition from vendor
operations to native commits, vendor exit, preserved frame progress, and
subsequent native page flips — as an explicit disproof criterion. If
steady-state vendor involvement proves necessary, the resident-island fallback
must be recorded explicitly because it changes the steady-state row above.
Record the **lowest privilege stage actually achieved** — reconnaissance
process, brokered resident island, transferred authority, vendor exit, native
replay — rather than treating island success as binary.

### Policy that must remain Expose-owned

The compatibility island must not own:

- SurfaceFlinger, system UI, or the application compositor;
- input routing, gestures, animation, refresh policy, or app-visible timing;
- package installation, app identity, permissions, or capability decisions;
- application lifecycle, background execution, notifications, or storage
  authority;
- lock screen, unlock, trust, or update policy; or
- a general Android application runtime.

ART, `system_server`, the Android package manager, and a broad collection of
unrelated HAL services are explicitly outside this decision. Adding any of
them requires a separate architecture decision.

### Conformance suites

Gate A item 5 and Gate C item 13 refer to two complementary suites, both owned
by **Charlie Cheever with agent implementation support**, with fixtures
required before Gate B0:

1. **Shared behavioral contract (host/`vkms` and device):** initialization
   state and idempotence, buffer and fence ownership and lifetime, timeout and
   unsupported-backend behavior, crash and recovery phases, and repeated
   handoff.
2. **Physical-device acceptance, backend-specific.** A *handoff* backend must
   show sustained physical output and repeated native page flips after island
   exit. A *resident* backend (permitted only if the spike disproves native
   steady-state) must show repeated broker-mediated flattened-buffer updates
   while the island stays within its approved operation allowlist. Both
   require durable physical evidence of visible output, path-appropriate
   retire/fence/vblank or frame-count progression, absence of underruns and
   errors, and tested crash recovery. Per LLP 0120's static SDE counter
   closure, `num_bl_frames` is a command-backlight interpolation frame count,
   not a scanout counter — use it only in a test that deliberately commands
   backlight interpolation, never as a universal pass condition; treat
   engine-state readouts as path-specific diagnostics, not invariants, since
   runtime power management may legitimately cycle them.

Pixel identity between backends is neither necessary nor sufficient; the
contract is behavioral.

### Product development must remain substrate-independent

The compositor, surface transaction protocol, input routing, semantic tree,
Hermes/Fabric integration, and system-service contracts must be runnable on a
host or mainline-friendly target, in line with LLP 0004's principles:
Expose-owned contracts define the platform. Phone backends implement those
contracts; they do not define them.

Host execution is sufficient for functional, protocol, determinism, and
failure-path tests. It is not sufficient for final latency, power, display,
camera, modem, or supportability claims. Those remain device-measured gates.

This requirement prevents a Nothing-specific vendor dependency from blocking
or silently shaping the product architecture.

### Dated closure and pivot gate

While this Decision is `Draft` or `Review`, this section authorizes no
vendor-island userspace execution and triggers no pivot by itself. The proposed
decision window begins on **2026-07-20** and ends on **2026-08-19**. Review time
consumes the window; acceptance does not reset the date, and the acceptance
note must record how many window days remain, so the outcome record can
distinguish "the spike failed" from "the spike never had time to run."

**Activation matrix.** What each acceptance combination authorizes:

The rows are **temporally exhaustive and mutually exclusive**; rows are keyed on each
document's immutable `first_accepted_at` using **half-open intervals**: on time
= `first_accepted_at < 2026-07-28T00:00:00`; in-window = `< 2026-08-20T00:00:00`;
after-window = `>= 2026-08-20T00:00:00`, all **America/Los_Angeles** (the project
owner's timezone; the half-open form avoids the fractional-final-second gap).
Read top-to-bottom; the first matching row governs. **Any acceptance of LLP
0138 after 2026-07-27 first requires a valid amendment to 0138's own
miss-the-deadline tombstone rule** (0138 §Activation); absent that amendment the
0138-only and late-dual rows below cannot validly be entered after 2026-07-27
(the state is impossible, i.e. safe, not permissive). **Activation is keyed on each document's immutable
first-acceptance timestamp, not its current status**, and is monotonic **for
obligations only** — a crucial distinction. Once a document accepted on time
activates an *obligation* (the outcome-recording, reconciliation, and pivot
obligations — e.g. 0137 accepted 2026-08-10 activates the native-only
2026-08-19 outcome obligation), a *later* acceptance of the other document
**after 2026-08-19** adds no new effect and **cannot retroactively reclassify
or erase** that obligation or the recorded outcome; the late document is simply
tombstoned. **Vendor-island execution *authority* is not monotonic and is
revocable:** it exists only while *both* documents remain current and unrevoked
(or an Accepted successor affirmatively carries it), and a supersession,
tombstoning, or a named emergency revocation of either document **immediately
stops new vendor-island execution** — while the outcome-recording and pivot
obligations still survive. Monotonicity preserves the duty to record and pivot;
it never preserves a hazardous execution permission past a safety/legal
revocation. So the mixed history "0137 on-time,
0138 after 2026-08-19" resolves as: 0137's row governs the window and outcome;
0138's late acceptance is a no-op tombstone (and vice-versa for the symmetric
history).

| 0137 | 0138 | Effect |
| --- | --- | --- |
| Accepted by 2026-07-27 | Accepted by 2026-07-27 | Full effect: Tier 2/3 rules govern the Nothing lane, the one display-island spike is admissible through the gates above, and the 2026-08-19 outcome and pivot below bind |
| Accepted ≤ 2026-08-19 | Not accepted | This Decision's tier declarations, Tier 3 contract, and terminology govern, **and the native-only 2026-08-19 outcome-recording obligation binds** (outcome 1 or outcome 3; no vendor-island execution). This prevents 0138's non-acceptance from restoring the undated drift this Decision exists to end |
| Not accepted | Accepted ≤ 2026-08-19 | LLP 0138's native-only closure rules govern; no vendor-island execution. LLP 0138 **independently adopts** the Tier 3 fail-closed precondition (its "Tier 3 stock-KMI fail-closed precondition" section), so this cell no longer allows unhardened kernel-context vendor-module D6 credit |
| Both accepted in-window (both `first_accepted_at < 2026-08-20`) but dual acceptance not complete on time (at least one `>= 2026-07-28`) | — | Row 2 semantics: the native-only 2026-08-19 outcome-recording obligation binds; **the island spike slot is forfeit** (no vendor-island execution or D6 credit); the window end does not move. Late acceptance of LLP 0138 first requires revising 0138's own miss-the-deadline tombstone rule |
| Any acceptance with `first_accepted_at >= 2026-08-20`, where no earlier on-time/in-window row already acquired an obligation | — | **No operational effect for that late acceptance** — the window has already closed; the accepted document is instead marked `Tombstoned` (moved to `llp/tombstones/`), because a bootstrap-window Decision cannot bind a window that no longer exists |
| Neither ever accepted | — | Existing Accepted and Active guidance remains authoritative; this Draft cannot make its own non-acceptance binding. If this Decision misses acceptance, mark it `Tombstoned` as deferred or rejected, mirroring LLP 0138's rule |

The dual-acceptance condition scopes **only the single display spike and the
2026-08-19 gate**. It does not pre-authorize future islands (each needs its own
Decision) and nothing here survives as a standing vendor-execution permission
after the window closes: after 2026-08-19, vendor-island execution requires an
**Accepted successor Decision** — an informal outcome record cannot extend it —
and any successor that authorizes *continued* island execution (rather than
another expressly finite, self-expiring experiment) must be accompanied by the
Accepted standing-architecture RFC (which LLP 0059/0089 conditionally
recommend and this Decision makes binding on its own authority) **plus the
per-device Decision that this Decision requires** (0059/0089, both Draft,
*recommend* explicit boundaries and measurements and condition formalization
on compat proving viable — not a formal per-device Decision; that stricter
requirement is this Decision's own).
After the 2026-08-19 outcome is recorded, this Decision itself is appended
with the outcome and then marked `Superseded` or `Tombstoned` per the
close-out, or kept `Active` only if it retains ongoing obligations that will
actually be maintained; a `Tombstoned` document is physically moved under
`llp/tombstones/` per LLP 0000. **Guard:** this Decision may not be `Superseded` or
`Tombstoned` while any Nothing Tier 2–4 substrate remains in use unless an
already-`Accepted` successor carries **every** persistent obligation
enumerated in the Scope section (tier eligibility/promotion ceilings, the Tier
3 contract, island isolation/no-bypass/conformance, update/security ownership,
replacement/retirement gates, distribution/shipping/legal review, provenance
rules, terminology, and any remaining dated close-out actions), so the
persistent core is never orphaned as "no longer current guidance."

Both this Decision and LLP 0138 rely on LLP 0120's D6 definition and terminal
outcomes, and LLP 0120 is still `Draft`. The change that accepts this Decision
must therefore either accept LLP 0120 or pin, in the acceptance note, the
exact revision being bound — by git commit (or blob hash) of
`llp/0120-fastest-path-to-d6-on-device-shell.plan.md`, not merely by its
`Revised` date — so the contract cannot drift under the documents that depend
on it. Acceptance is **mechanically gated**: the acceptance note must populate,
and a checklist item must validate, (a) the exact final LLP 0137 commit/blob
and the "Stock-KMI kernel-module contract" section heading that LLP 0138 pins,
(b) that this equals the commit actually being accepted, and (c) the exact
LLP 0120 blob. To avoid a self-referential pin (the accepted commit cannot
contain its own hash), acceptance is **two-step**: first commit the content
with a placeholder, then record the resulting commit/blob hashes in an
**annotated git tag** (or a separate acceptance-record file) that both
documents reference; the pinned section is additionally identified by a
canonical digest of its heading + body so a later edit is detectable.
Acceptance fails if any pin is absent, a named heading does not exist, or a
section digest mismatches. LLP 0134's imported safety rules are pinned the same
way (exact sections/blob) rather than as a living reference. The acceptance change must also **atomically add dated authority
notes** to LLP 0002, LLP 0016, LLP 0059, LLP 0039 (its out-of-tree-module
caution is exceptioned here), LLP 0089 (the display island is a named
departure from its display-stays-native recommendation, not an instantiation
of 0059's compat model — which explicitly excludes GPU/display/touch from
compat defaults), and — because this Decision replaces its Active trigger
posture — **LLP 0133**, stating exactly what this Decision
changes during the window, so no Active or load-bearing document silently
contradicts an Accepted one. It must further record LLP 0138's incorporation
of the Tier 3 precondition (or its denial of Tier 3 D6 credit) and LLP 0138's
mirroring of the reproduction-tail provisional state. It must also **map LLP 0138's
relative day/week schedule onto this Decision's absolute dates** (or restate
these dates as offsets from the shared acceptance anchor), so 0138's "day 7"
work cannot straddle the 2026-08-05 conversion date unnoticed; set a **hard
non-retroactive acceptance cutoff** (acceptance after 2026-08-19 has no
operational effect and the Decision is instead tombstoned); and name the
surviving carrier for this Decision's **post-window dated obligations** — the
2026-08-26 target-or-host-only Decision, the 2026-09-02 outcome-1 successor
deadline, and the seven-day reproduction tail — as LLP 0138's close-out record
(and, failing that, the 2026-08-19 outcome record itself), so a `Tombstoned`
0137 cannot orphan them. The 2026-08-19 close-out then applies one unioned
reconciliation checklist across this Decision and LLP 0138, including LLP
0091, LLP 0104, LLP 0117, and LLP 0133.

The acceptance bundle must also **pin the load-bearing external evidence into
the repository**: a small committed provenance record with the stock build and
kernel identities, the extraction procedure, the relevant Kconfig lines
(`CONFIG_PID_NS`/`CONFIG_CGROUP_PIDS`/`CONFIG_CFS_BANDWIDTH` unset;
`CONFIG_CGROUP_BPF`/`CONFIG_NET_NS`/`CONFIG_SECCOMP_FILTER`/
`CONFIG_MODULE_SIG_PROTECT` set) and their config digest, plus the display
decision's blob hash and the exact run IDs that satisfy the one-time
native-budget waiver — so the Decision's factual spine does not depend on
un-pinned local artifacts.

Because that acceptance change is heavy, it should be **pre-drafted as a
ready-to-apply diff now**, alongside a pre-registered empty 2026-08-19 outcome
record (all three branches, blank run-ID fields), converting a
deadline-pressure task into a review task.

Once the dual-acceptance condition is met, Expose-native-userspace work may
continue under this Decision, including Tier 3 stock-KMI modules subject to
the Tier 3 precondition. Absent an Expose-native-userspace D6 result, the
2026-08-19 default is the pivot outcome below.

Under the dual-accepted Decision, the extensive native display work already
recorded in LLP 0133 and the Nothing display decision satisfies the
native-budget prerequisite for one display-island spike, under the one-time
waiver written into Gate A. This is a narrow admission judgment, not a claim
that LLP 0136's conjunctive fallback-decision gate has fired. LLP 0138 owns
the remaining lane allocation, experiment count, and operator schedule so
those operational rules have one source of truth. Where the two documents
touch the same lever, this Decision's dated gates, person-day ceilings, and
priority defaults bind, and LLP 0138 allocates sessions and lanes within them.
Two native-only candidates
are prioritized ahead of island investment — the instrumented-stockcert
oracle's feasibility preflight is the **default first in-window device
step**, since its output simultaneously seeds the broker policy, the native
replay recipe, and the Gate A capsule signal — because each can cheaply
narrow or obviate the island:

- **(a) LLP 0136's bus-side panel/power observation.** No single bus
  observation is dispositive by itself: the authority matrix assigns panel
  init, power, and backlight sequencing to the island, so "frames reach the
  panel, panel stays dark" could implicate exactly those island-owned
  operations rather than disproving the island. The observation must instead
  be pre-registered as a stock-versus-Expose comparison matrix — DSI commands
  and video bursts, panel reset state, power rails, backlight, timing, and
  any secure-world boundary signal — stating in advance which result raises
  or lowers which hypothesis. A result is dispositive against the island only
  if it shows the missing operation lies outside both userspace and the
  proposed vendor mechanism (for example, secure-world-held state).
  **Scheduling note:** only the *stock-side* capture is non-insertion
  pre-validation work; the Expose display path brings up DRM by loading the
  ~170-module stock-KMI closure, so the **Expose-side capture is module
  insertion** and is not a pre-validation carve-out — it runs either during the
  full-union positive hardening-qualification fixture (with the logic-analyzer
  measurement strictly passive) or after Tier 3 validation, never as
  independent pre-validation insertion. **If either
  native candidate localizes the missing operation to TrustZone/hypervisor or
  a firmware vote that a normal-world vendor island also could not arm, the
  island slot is cancelled outright — not converted to reconnaissance — and
  the record notes that outcome 1 itself is then at risk on this device.**
  This makes the cheap disproof a hard gate on the whole spike.
- **(b) An instrumented-stockcert kernel oracle.** LLP 0114 proved both a
  protected-signing source-built kernel that boots stock Android
  (`bootimg-stockcert-001`) and an instrumentation-patch vehicle
  (`bootimg-modsigdiag-001`); combining them (kprobes/tracepoints on
  `msm_drm` ioctls, properties, and fences, booted into stock Android)
  **could** capture the real SDM display bring-up trace, routing around the
  SELinux wall that blocks userspace stock KMS dumping. This is **not** "zero
  vendor execution" — Expose builds, instruments, selects, and boots the
  kernel, and stock Android then loads `sig_ok=0` vendor modules in kernel
  context — so it is an explicit single **`runtime_mutation` exception to the
  freeze**, requiring exact stock build/partition/KMI/module identities,
  preserved stock-cert `MODULE_SIG_PROTECT`, bounded instrumentation, temporary
  boot, attended recovery and stop conditions, the Gate A-0 signed
  rights/risk determination, synthetic/no-personal-data operation, and
  permanent non-credit status. Kprobe reachability and nested atomic-argument
  capture are unproven, so this needs a bounded feasibility preflight, with
  direct DRM-path instrumentation as the fallback.

Per the stock-side/Expose-side split above, only the stock-side captures run
before the Tier 3 hardening deliverable is validated (the stockcert oracle and
the stock-side bus capture, both non-insertion); the Expose-side bus capture is
insertion and runs during the qualification fixture or after validation. The
stockcert oracle runs a project-built instrumented kernel booting *stock
Android*, which loads `sig_ok=0` vendor modules in kernel context: this is a
single explicit `runtime_mutation` exception to the freeze (not "outside" it),
governed by the conditions in candidate (b) above and the Gate A-0
execution-rights determination. The stockcert oracle is **evidence only**: a
stock-Android boot can never satisfy LLP 0120's Expose-PID-1 / no-stock-`init`
requirement, so it cannot itself be any D6 outcome. It earns outcome 1 only
indirectly — by informing a *subsequent Expose-PID-1 native replay* that then
satisfies the full LLP 0120 contract; the reproduction tail governs only the
non-operator-reproduction completeness case above.

The first island spike is capped at five person-days. That cap covers
**post-Gate-A integration and device execution only**. Everything else on the
island critical path is budgeted separately as bounded support tasks under
LLP 0138, with these ceilings: capsule reconnaissance at most two person-days;
interface definition, host implementation, and conformance fixtures at most
three person-days (bench work); the broker per the Enforcement section
(record-first stage one at most two person-days, enforcing stage two at most
three). The Gate A conversion date bounds how long prerequisite work may
continue, and the Tier 3 collision-priority rule governs what yields; if the
total exceeds remaining capacity, Gate A fails without borrowing from the
protected host workstream. The
spike is limited to one named vendor entry point — executable or library —
plus one Expose wrapper and its dependency-closed library set, and may not
add a general property,
service-manager, package, or multi-HAL daemon. If the named component cannot
run inside that budget and boundary, the spike records a disproof rather than
expanding the island implicitly. The spike packet must pre-register its
value-of-information: which observation would select resident compatibility,
native replay, or immediate pivot.

**Aggregate budget honesty.** Summing this Decision's own ceilings — Tier 3
hardening (4), capsule reconnaissance (2), interface/host/fixtures (3),
broker stages (2+3), spike (5) — the island critical path costs roughly
**nineteen person-days** before counting the source-kernel config delta and
full requalification that Gate A item 8 now requires (the stock GKI lacks the
mandated PID-namespace and cgroup controls), which alone can rival the rest.
Most of it is due by 2026-08-05, inside a window that opens
with at most nine calendar days between the latest acceptance date and the
Gate A conversion date, under a two-attended-sessions-per-week cap and a
protected host workstream. The island spike is therefore **close to
structurally foreclosed as written**: Gate A conversion is the expected path,
and the expected actual in-window device work is Tier 3 hardening plus the
two native candidates above. This is stated so the accepting authority binds
the window knowing it. Bench-only prerequisites (host implementation,
fixtures, broker stage one, manifest curation) require no new authority and
may begin before acceptance to improve those odds. Stated positively, the
**expected in-window plan of record is native**: Tier 3 hardening, the two
oracles (bus-side, stockcert), and a possible subsequent Expose-PID-1 native
replay — with the island apparatus authorized-but-contingent behind them.

**Outcome decision table (authoritative execution surface).** The prose in
this section and the activation matrix elaborate the reasoning; when recording
the 2026-08-19 outcome, this table is followed mechanically and the
pre-registered outcome record is structured as exactly these fields. Read
top-to-bottom; the first matching row governs. **Acceptance timing is resolved
first, by the activation matrix (authoritative), not by this table:** if the
activation matrix leaves this Decision inoperative (never accepted, or
0138-only), stop — record per the matrix. Only if the matrix makes the
2026-08-19 gate operative (full dual acceptance on time, or the native-only
obligation under 0137-only / late dual acceptance) do the rows below apply.

**Precedence is over the BEST qualifying result, not the first row that matches
some coexisting state.** Because an earlier incomplete attempt and a later
completed attempt can both be true at once, evaluate in this fixed order and
take the first that holds: (1) a completed native D6 → **outcome 1**; (2) else a
completed Gate-C compliant-island D6 (dual-accepted, 2nd-operator path) →
**outcome 2**; (3) else a native run meeting every Required item except
reproduction → **provisional reproduction tail**; (4) else **outcome 3**. A
completed outcome 2 may only be *upgraded* to outcome 1 (if a native D6 also
completes); it is **never downgraded to outcome 3** by a coexisting incomplete
attempt or a native reproduction tail that later lapses. Partial demonstrations,
a global other-lane D6, and island cancellation are recorded in their own
independent fields, not by overwriting the best result. The rows below are
written in this precedence order.

**Global vs Nothing-lane scope.** LLP 0120's D6 is a *project-wide* milestone —
one device on any active lane suffices, and LLP 0120's four global terminal
outcomes are recorded by LLP 0120/0138, not here. This table records only the
**Nothing lane**: the `llp0120_outcome` column below is the *Nothing-lane* D6
state (read it as `nothing_d6_state`), and this Decision's outcomes 1 and 2
require a qualifying D6 **on Nothing** specifically. If another permitted lane
(e.g. a Pixel bounded experiment) reaches D6 while Nothing does not, the global
LLP 0120 outcome is "D6 achieved (other lane)" *and* Nothing's own outcome is 3
(host pivot for the Nothing product path) — see the added row.

| Observable facts on 2026-08-19 (gate already operative per activation matrix) | `nothing_d6_state` (Nothing-lane D6) | `substrate_disposition` | `hardening_status` | Recorded outcome + obligations (global LLP 0120 outcome recorded separately by 0120/0138) |
| --- | --- | --- | --- | --- |
| Full LLP 0120 D6 met natively on Tier 1/2 (no stock-KMI) | D6 achieved | Expose-native-userspace | n/a | **Outcome 1**; `hardening_status = n/a` because no Tier 3 contract applies; pre-Bar-A, 2026-09-02 successor for bars |
| Full LLP 0120 D6 met natively on hardened Tier 3 | D6 achieved | Expose-native-userspace | met | **Outcome 1**; Nothing stays primary bootstrap; pre-Bar-A, 2026-09-02 successor for bars |
| **Completed** Gate-C compliant-island D6 (dual-accepted, Gate C passed, 2nd-operator path, reproduction done) — evaluated **before** any incomplete/native-pending row | D6 achieved | compliant-island | met | **Outcome 2** (upgradeable to outcome 1 only if a native D6 also completes; never downgraded to 3 by a coexisting incomplete state); Nothing bootstrap-only; same scheduling as outcome 3; substantive 0016/0059/0091 amendment |
| Every Required LLP 0120 item met on a **native** substrate (Tier 1/2 or hardened Tier 3) **except** non-operator reproduction, and no completed island D6 above | **`d6_candidate_pending_reproduction`** (nonterminal — NOT "D6 achieved") | Expose-native-userspace | `n/a` (Tier 1/2) or `met` (Tier 3) | **Provisional (reproduction tail, native only)**; 7-day tail → `D6 achieved`/**outcome 1** if reproduction lands, else outcome 3; host schedule-driving now |
| A Gate-C compliant island D6 with non-operator reproduction not complete by 2026-08-19, and no completed island or native D6 above | (not D6) | — | — | **Outcome 3** — the reproduction tail is native-only; island reproduction after 2026-08-19 would need a vendor-island run whose authority has expired (an Accepted successor Decision), so an *incomplete* island D6 must complete reproduction by 2026-08-19 or it is outcome 3 |
| Display works but full LLP 0120 D6 not met (and no completed D6 above) | Partial demo recorded and intentionally descoped (independent field) | none creditable | n/a | **Outcome 3**; host schedule-driving; 2026-08-26 target-or-host Decision |
| Native candidates localize blocker to secure-world/firmware | (per lane state) | island cancelled | n/a | Island cancelled outright; **Outcome 3** unless a native D6 independently lands |
| No qualifying D6 on Nothing by 2026-08-19 (and none elsewhere) | not D6 | none creditable | n/a | **Outcome 3**; host schedule-driving. Global LLP 0120 outcome (recorded by 0120/0138): all lanes hard-walled / partial / superseded |
| Global D6 achieved on **another lane**, no qualifying Nothing D6 | not D6 (Nothing) | none creditable | n/a | **Outcome 3** for the Nothing product path (host pivot for Nothing). Global LLP 0120 outcome (recorded by 0120/0138): **D6 achieved (other lane)** — this Decision makes no negative claim about that lane |

On **2026-08-19**, record exactly one outcome (elaborated below). The single
**explicit exception** to "one terminal outcome by 2026-08-19" is the
reproduction tail: it records the nonterminal `d6_candidate_pending_reproduction`
provisional state on 2026-08-19 and resolves to a terminal outcome (1 or 3, native-only) by
**2026-08-26** — the same date the outcome-3 target-or-host Decision is due, so
the two are recorded together if both apply. Host execution is schedule-driving
from 2026-08-19 regardless.

1. **Expose-native-userspace D6 succeeds.** The path may still use Tier 3 GKI
   and stock-KMI modules, provided the Tier 3 fail-closed precondition is met
   (see the reproduction tail for the one provisional case). Keep Nothing as the
   primary bootstrap device and continue managing every exception under this
   Decision. This outcome is **pre-Bar-A**: D6 excludes GPU, touch, Wi-Fi,
   telephony, power, and the other daily-driver bars, so Nothing remains
   product-schedule-driving beyond D6 only if a dated successor Decision sets
   gates for LLP 0104's Bar A, Bar B, and minimum Bar C — including modem,
   power, and camera gates informed by LLP 0091's decisive-subsystem
   findings. That successor Decision must be Accepted by **2026-09-02**;
   until it is, host-driven execution remains the default and Nothing's
   product schedule does not restart on D6 alone. Whether shipping candidacy
   survives is that Decision's question, not settled here.
2. **Compliant isolated-compatibility D6 succeeds.** Count this outcome only if
   Gate C is passed **and** the pinned LLP 0120 contract is satisfied in full
   on one device. Keep Nothing as bootstrap hardware only; this does not
   satisfy LLP 0089's Reference-tier native posture or select Nothing as
   launch hardware. Because Active LLP 0016 currently names Nothing the
   primary bring-up **and shipping** target, this outcome is a substantive
   amendment to LLP 0016 — and to LLP 0059's and LLP 0091's schedule-driving
   framing — not a clarifying note. It is likewise pre-Bar-A. Its
   product-scheduling disposition is the **same as outcome 3** unless an
   Accepted successor says otherwise: host execution schedule-driving,
   Nothing as bounded bootstrap/research hardware, and the 2026-08-26
   target-or-host-only Decision applies.
3. **Neither succeeds.** Remove Nothing from the product critical path and make
   **host execution schedule-driving immediately and unconditionally**. The
   Nothing fleet remains available as bounded research. This outcome also
   applies if vendor execution is rejected on principle after this Decision
   takes effect. Every non-success LLP 0120 label (all lanes hard-walled,
   intentional partial demo except the reproduction-tail provisional state, or LLP 0120
   superseded) maps to this outcome unless a separate accepted Decision
   explicitly supersedes the pivot.

This gate is honest about its own odds: reaching outcome 2's full bar within a
five-person-day spike, a thirty-day window shared with LLP 0138's host-slice
workstream, and a two-attended-sessions-per-week operator cap is **expected to
be difficult, and outcome 3 is the anticipated default** unless the spike
lands cleanly. That expectation is on the record so the gate cannot be read as
neutrally balanced when it is not.

Under outcome 3, by **2026-08-26** a separate Decision must either name one
mainline-friendly physical target (with an access or acquisition plan) or
explicitly confirm host-only product execution for the next phase. Physical
hardware is added only when that Decision admits it; host-first is the default
in the meantime. Nothing research is then limited to one active hypothesis and
at most two attended operator sessions per month unless a later Decision
promotes it.

Changing the gate requires a superseding Decision accepted by the project
owner; a routine revision to this Decision is insufficient. "One more probe" is
not grounds for extension.

### Replacement and shipping rules

Every non-mainline dependency needs an exit record containing:

- device and subsystem;
- exact artifact versions and digests;
- reason for admission;
- public interface and conformance suite;
- measured memory, latency, startup, power, and crash behavior where relevant;
- licensing and redistribution status;
- upstream/native replacement owner or device-demotion/retirement decision;
- the event that forces reevaluation, such as a kernel update, OTA, successor
  device, security advisory, or failed support-tier test.

A bootstrap success does not by itself authorize public redistribution or a
Supported-device claim. Shipping a vendor island requires its own review of
rights, security, update policy, power, reliability, and support cost. Public
distribution of Tier 2/3 kernel work additionally requires GPLv2
corresponding-source and module-license review, and any per-device promotion
Decision under the tier table must also satisfy LLP 0104's applicable bars.
For distribution at Community posture or above, the owner's execution-rights
determination should be supplemented by qualified legal review.

Of LLP 0118's four provenance classes (proprietary artifacts, tainted
analysis, clean protocol findings, clean implementation), the two that this
Decision's experiments touch directly are governed as follows — clean
findings and clean implementation remain separate, auditable artifacts, a
separation LLP 0118 (Draft Research) *recommends* and this Decision adopts as a
binding rule on its own authority:

- **Proprietary binaries, modules, and firmware** remain local or
  user-extracted unless documented redistribution rights permit otherwise.
- **Tainted analysis artifacts** — decompiler output, Ghidra databases, copied
  function bodies, prompts containing proprietary code — remain in local
  evidence bundles under LLP 0118 **unconditionally**; redistribution rights to
  a binary never launder analysis derived from it. Clean protocol findings and
  independently produced implementation remain separate, auditable artifacts.

None of these materials are added to the repository merely because this
Decision allows an integration experiment.

## Consequences

### Benefits

- The repository tells the truth about the substrate it is using.
- Hardware uncertainty no longer blocks the core product architecture.
- Mainline remains a migration direction rather than an all-or-nothing gate.
- Vendor reuse is constrained to replaceable device backends instead of
  spreading through the system.
- The Nothing effort gains a real stop condition.

### Costs and risks

- Expose temporarily carries two implementation worlds: portable product code
  and device-specific bootstrap code.
- Stock-KMI modules and vendor userspace create update, security, licensing,
  and redistribution obligations.
- A compatibility island can expand unless interface and admission rules are
  enforced aggressively.
- Host success can create false confidence about real-device latency, power,
  and reliability.
- Pivoting may reduce the emotional and product value of the current phone
  fleet even when it improves engineering throughput.
- Governance is concentrated: author, project owner, and accepting authority
  are currently the same person, and the multi-model review loop is the only
  independent check on this Decision. The dated gates and written defaults
  above are designed so that concentration cannot silently extend the window,
  and the 2026-08-19 outcome record — the point where motivated reasoning
  would do the most damage — additionally requires review by one named
  second reader before it is final.

## Relationship to existing LLPs

If accepted, this Decision clarifies or changes the following guidance:

- **LLP 0002 and LLP 0016:** mainline remains the product destination, while a
  named Android-derived bootstrap is permitted. LLP 0016 is `Active` and names
  Nothing as the primary target; the acceptance-time authority note and the
  outcome reconciliation below keep it truthful.
- **LLP 0011:** its glibc plus systemd userland direction is preserved.
- **LLP 0039:** pinned stock-KMI modules become an explicit bounded exception,
  not a preferred kernel architecture.
- **LLP 0059:** this Decision borrows its support-tier vocabulary (including
  Basic) and its *conditional* per-subsystem compatibility model — which 0059
  presents as a possible future approach warranting its own RFC, not adopted
  machinery — for one bounded spike. The Scope section's RFC requirement for
  any standing framework honors 0059's own condition. LLP 0059 also judged a
  GKI-style unified kernel "likely wrong" and recommends against it in favor of
  per-SoC-family kernels; Tier 2/3 GKI use here is a per-device bootstrap
  exception and does not reinstate a unified-GKI strategy.
- **LLP 0089:** its recommended native-only Reference posture is adopted here
  as the working rule. The display island is a bounded bootstrap/research
  exception to 0089's broader display-stays-native recommendation, scoped by
  the authority matrix; Reference-tier eligibility itself is unchanged. Any
  broader display ownership would require a Decision explicitly superseding
  LLP 0089.
- **LLP 0091:** a pivot outcome conditionally changes its Qualcomm-first
  schedule direction without rejecting Qualcomm as a research or later target.
  A Qualcomm mainline-friendly fallback minimizes this conflict and preserves
  the QRTR/QMI telephony thesis; the 2026-08-26 target Decision should weigh
  that explicitly.
- **LLP 0133:** its trigger-based but undated reopening posture is replaced by
  a finite native budget plus one isolated compatibility spike, with the
  substitution owned in Context above.
- **LLP 0136:** its Draft research recommendation of an undated conjunctive
  fallback-decision gate is departed from in favor of a dated opportunity-cost
  decision before every listed experiment completes; 0136's own gate table
  prescribes writing exactly this kind of Decision. Under outcome 3, LLP 0136
  must be revised into a bounded research charter or tombstoned; its launch
  thesis does not survive the pivot unmodified.
- **LLP 0120:** its D6 definition and four terminal outcomes are kept, with one
  named reinterpretation: a compliant island result satisfies D6's
  kernel/PID-1/no-stock-`init` requirements (the island is a process Expose's
  init spawns) — while still owing every other Required and Interactive Text
  Input Contract item — which LLP 0120 never contemplated. Per LLP 0138's
  disposition table, such a result is recorded as "D6 achieved, with the
  compatibility dependency stated prominently."

**Outcome reconciliation.** When the 2026-08-19 outcome is recorded, the
following must be reconciled atomically with it, as one unioned checklist with
LLP 0138's close-out list: LLP 0002 (Phase 0 Nothing-first implementation
plan), LLP 0016 (Target hardware; Active), LLP 0059 (Nothing as
schedule-driving near-term candidate), LLP 0091 (recommended attack order),
LLP 0104 (bar progression), LLP 0117 (retain-Nothing recommendation), LLP
0133 (trigger posture; receives its acceptance-time authority note per the acceptance requirements above),
and LLP 0136 (launch thesis and disposition). **Outcome 1 is substantive, not
merely clarifying:** it makes host execution schedule-driving until an Accepted
successor lands and leaves Nothing's shipping candidacy unresolved, so it must
directly amend Active LLP 0016's "primary bring-up and shipping target"
statement and define the automatic disposition if the 2026-09-02 successor
Decision is missed (default: LLP 0016's shipping-target claim is downgraded to
"bootstrap target, shipping candidacy deferred" and host execution remains
schedule-driving). Outcome 2 requires the same substantive LLP 0016 amendment
plus the LLP 0059/0091 changes; outcome 3 requires substantive revision or
supersession of the affected sections. Apart from the acceptance-time authority
notes above, those documents are not revised while this Decision remains Draft.

## Non-goals

- Selecting the final retail or successor phone.
- Adopting Android application compatibility.
- Approving a full Android container or Halium-style base.
- Authorizing redistribution of proprietary firmware, modules, or HALs.
- Claiming that host tests satisfy device performance or supportability gates.
- Stopping upstreaming, native driver work, or clean-room research.
- Establishing a standing cross-device compatibility architecture (that
  requires the RFC named in the Scope section).

## Open questions

1. **Candidate capsule:** which exact vendor executable, wrapper, or library
   entry point is the spike candidate, what lower payload is it expected to
   drive, and does its dependency closure fit the one-named-entry-point (executable or library) boundary — or
   is the closure itself evidence that this approach needs an Android-shaped
   runtime? Gate A cannot pass until this is answered; the composer-service
   front-end finding makes a smaller extracted path the more plausible shape.
2. **Blocker location:** is the missing frame-done/retire latch reachable from
   userspace at all, or held behind TrustZone/hypervisor-mediated state
   (hw-fence, Cesta SCC) that a vendor island also could not arm? The bus-side
   observation and the instrumented-stockcert oracle both bear directly on
   this.
3. **Handoff survival:** can armed panel/scanout state survive vendor-process
   exit and DRM authority transfer at all on this hardware, given the recorded
   state-release-on-fd-close behavior? Under the single broker-held-fd
   topology, does an in-broker permission transition preserve it?
4. **Buffer contract:** allocation side, formats, modifiers, ownership,
   lifetime, fence semantics, and recovery when either process dies — direct
   dmabuf grant versus the brokered copy boundary.
5. **Stockcert coverage:** does `CONFIG_MODULE_SIG_PROTECT=y` with the stock
   certificate admit the full D6 display module closure plus Expose's own
   helper modules? Testable before the window opens.
6. **Pivot target:** which mainline-friendly hardware should the 2026-08-26
   Decision name if outcome 3 fires, and which is actually acquirable in time?
   LLP 0117 already maps this space (Fairphone 5 as leading
   planned-second-device candidate, OnePlus 6T as bench-only, Sony Open
   Devices with the post-unlock camera penalty); staying Qualcomm minimizes
   the LLP 0091 conflict, and ordering hardware in parallel with the Decision
   may be cheaper than losing window days to shipping.
7. **Rights beyond redistribution:** what facts must the Gate B0 execution-
   rights determination establish about extraction, execution in a modified
   environment, and firmware license terms — and if a second operator cannot
   lawfully obtain the artifacts, is a compliant-island D6 reproducible at
   all?
8. **Community-tier budgets:** what resource and startup budgets distinguish an
   acceptable Community compatibility backend from an unacceptable one?

## Revision history

- **2026-07-21 (r23, → `Review`):** convergence. Round 20 of the `llp-super-refine`
  dual-model loop returned **READY from both** a fresh Claude Fable 5 reviewer
  and a fresh Codex gpt-5.6-sol ultra reviewer, independently, on the same
  revision (r22, `b11e8ca`); neither found a blocking or unresolved material
  defect, and the orchestrator's per-round factual checks found none. Per LLP
  0005 the Decision advances **Draft → Review**. This r23 revision applies only
  the non-blocking editorial residue both round-20 reviewers flagged (no
  semantic change): LLP 0138's summary outcome table is physically reordered
  into precedence order (completed compliant-island row above the native-pending
  row); the residual "0059/0089 mandate" wording is softened to "recommend /
  condition on"; a note above the activation matrix records that any post-
  2026-07-27 LLP 0138 acceptance first requires amending 0138's tombstone rule
  (else the 0138-only / late-dual rows are an impossible, i.e. safe, state); and
  the "non-insertion" pre-validation terminology is normalized to
  "no-Expose-Stage0-controlled insertion" across both documents. Review
  artifacts (20 rounds, 40 reviews, with provenance and orchestrator
  verification notes) are in `llp/reviews/0137-*.fable.md` and `.codex.md`.
- **2026-07-21 (r22):** revised after round 19 of dual-model review (Codex NOT
  READY with **zero blocking** — 2 material + 4 minor; Fable READY; artifacts in
  `llp/reviews/`). Material 1: the outcome decision table is redefined over the
  **best qualifying result** with explicit precedence (completed native D6 →
  outcome 1; else completed compliant-island D6 → outcome 2; else native
  reproduction tail → provisional; else outcome 3), rows reordered accordingly,
  and a completed outcome 2 may only be upgraded to outcome 1, never downgraded
  to outcome 3 by a coexisting incomplete state (mirrored in LLP 0138). Material
  2: monotonicity is scoped to **obligations only** — the outcome/reconciliation/
  pivot obligations survive later status changes, but vendor-island execution
  *authority* is revocable and exists only while both documents remain current
  and unrevoked; a supersession, tombstoning, or named emergency revocation
  immediately stops new vendor execution without erasing the outcome obligation.
  Minors: activation-matrix rows keyed on `first_accepted_at` half-open
  intervals (fixing the fractional-final-second gap and the row-4 predicate);
  the residual 0059/0089 "mandate" wording corrected with LLP 0138 named as the
  dedicated implementation-plan carrier; the crosswalk column renamed "minimum
  `product_bar_0104` constraints" and labeled as this Decision's own glue; and
  the stockcert oracle relabeled "no-Expose-Stage0-controlled-insertion" with
  LLP 0138's Workstream B carve-out clarified to waive only item 12, never
  items 1–11.
- **2026-07-21 (r21):** revised after round 18 of dual-model review (Codex NOT
  READY with **zero blocking** — 1 material + 6 minor; Fable READY; artifacts in
  `llp/reviews/`). Material: decoupled the global LLP 0120 D6 milestone (any
  lane suffices; recorded by 0120/0138) from the Nothing-lane state — the
  outcome table's `llp0120_outcome` column is scoped as `nothing_d6_state`,
  outcomes 1/2 require qualifying D6 **on Nothing**, and a "global D6 achieved
  on another lane, no qualifying Nothing D6 → Nothing outcome 3" row is added
  (mirrored in LLP 0138). Minors: broker exclusivity scoped to the island's
  scanout-control/KMS/primary-node path, preserving ordinary per-process Mesa
  render-node access (no system-wide DRM mediation, per LLP 0002/0016); the
  current UFS-backed data/rootfs sink is stated **not** to qualify as
  pre-insertion evidence (storage needs `ufs-qcom`/`qcom_ice` first), with the
  bounded alternative or a mechanical-ineligibility pivot named; the Community
  crosswalk now says the 0059 suite adds beyond Bar A but is not a superset
  (union applies) and a `support_tier_0059 = Community` ceiling row is added;
  the residual 0059/0089 "require/mandate" wording is attributed to this
  Decision's own authority; and the broad "both candidates run before the Tier 3
  deliverable" sentence is replaced with the exact stock-side/Expose-side split.
- **2026-07-21 (r20):** revised after round 17 of dual-model review (Codex NOT
  READY with **zero blocking** — 3 material + 3 minor; Fable READY; artifacts in
  `llp/reviews/`). Material fixes: (1) the bus-side candidate is reclassified —
  only the *stock-side* capture is non-insertion pre-validation work; the
  Expose-side capture requires loading the stock-KMI closure (module insertion)
  and runs during the hardening-qualification fixture or after validation, not
  as independent pre-validation (mirrored in LLP 0138); (2) the pre-module
  evidence-sink negative test no longer allows a circular bootstrap-module
  tranche — both sinks must be operational before the module transaction and
  must not depend on loading any closure module (a prior-boot-proven
  `pstore`/`ramoops` region plus a second pre-insertion channel); (3) the
  activation matrix is keyed on immutable first-acceptance timestamps and is
  monotonic, so a late second acceptance cannot retroactively erase an
  obligation an on-time acceptance activated (mixed-history cases stated).
  Minors: whole-file manifest preparse/canonicalization before the first
  insertion (reject overlong/unterminated lines and argument overflow, with
  truncated-option fixtures); island-visible sysfs is read-only with every
  write-capable physical-effect endpoint only in the broker's namespace; the
  Community crosswalk now matches LLP 0059's literal suite (boot + connectivity
  + call + basic camera) and the LLP 0118 clean-findings separation is labeled
  as this Decision's own adoption of a Draft-Research recommendation.
- **2026-07-21 (r19):** revised after round 16 of dual-model review (Codex NOT
  READY with **zero blocking** — 2 material + 3 minor; Fable READY; artifacts in
  `llp/reviews/`). Closed the last two cross-cell coherence gaps. Material 1:
  this Decision now **independently adopts and acceptance-pins LLP 0138
  Workstream B items 1–11** (the general Stage0 runner safety gate) as an
  all-cell hard precondition for every write-capable phone payload, so the
  0137-accepted/0138-not cell no longer runs qualification/mutation payloads
  without parser/fail-fast/allowlist/manifest protections (the recipe runner's
  1024-byte buffer, 32-arg cap, and continue-after-failure gaps are named).
  Material 2: the activation matrix is now temporally exhaustive and mutually
  exclusive — rows bounded to acceptance ≤ 2026-08-19, an explicit
  after-2026-08-19 no-effect/tombstone row added, and the cutoff instants
  defined in America/Los_Angeles. Minors: the reproduction-tail parentheticals
  now read "outcome 1 or 3, native-only"; the malformed two-column LLP 0138 row
  is repaired; LLP 0138's checklist states "every-`EEXIST`-fatal-on-creditable-
  boot"; the abort summary now reads "no further insertion or vendor-userspace
  launch … reset or safe-halt"; and the LLP 0059/0089 modal force is corrected
  to "warrant / condition on" with the RFC made a binding successor precondition
  on this Decision's own authority.
- **2026-07-21 (r18):** revised after round 15 of dual-model review (Codex NOT
  READY with **zero blocking** — 4 material + 2 minor coherence seams; Fable
  READY; artifacts in `llp/reviews/`). Made the reproduction tail **native-only**
  in both documents: an island reproduction after 2026-08-19 would need a
  vendor-island run whose authority has expired, so a compliant-island D6 must
  have non-operator reproduction complete by 2026-08-19 or it records outcome 3
  (the island tail row is replaced accordingly). Generalized the native
  reproduction-tail row to "Tier 1/2 or hardened Tier 3" with
  `hardening_status` = `n/a`-or-`met`, closing the Tier 1/2 pending-reproduction
  gap in both tables. Inlined the stockcert `runtime_mutation` exception's full
  safety conditions into LLP 0138 so they bind in the 0138-only cell (they were
  only in a non-operative 0137 section). Fixed the residual stockcert-
  classification contradiction: Gate B0 is now the first **vendor-island-
  userspace** execution, and the stockcert run is classified as kernel-context
  vendor execution under its bounded pre-B0 exception (the stale "no vendor
  execution under Expose at all" line is corrected). Minors: every
  creditable-boot `EEXIST` is now fatal (name/`/sys/module` cannot prove
  in-memory identity); the union is loaded from a write-sealed memfd (or attested
  immutable backing) since a same-fd hash does not freeze inode contents. Also
  applied the round-15 Fable minor: LLP 0138's success/failure criteria now
  restate the reproduction-tail exception so all three of its deadline
  statements agree.
- **2026-07-21 (r17):** revised after round 14 of dual-model review (Codex NOT
  READY with genuine subtle defects Fable's READY missed; artifacts in
  `llp/reviews/`). Fixed two blocking items: (1) the 0138-only pin mode could
  incorporate an *earlier, weaker* reviewed 0137 revision — r17 requires the
  pinned section's canonical digest to equal the complete current contract's
  (the one carrying the construction-time fail-closed load transaction), so a
  superseded contract fails acceptance; (2) Gate B0's benign typed operation
  could reach the physical display with stage-1-unenforced values — r17 extends
  the stage-2-before-physical-effect rule to Gate B0 (synthetic target, or
  enforced value/range limits; no stage-1-only operation drives the panel).
  Fixed two material coherence bugs: the reproduction-tail predicate was not
  scoped to native, so a Gate-C island result could relabel as native outcome 1
  — r17 splits the tail into native (→ outcome 1) and compliant-island (→
  outcome 2) rows in both documents, preserving `substrate_disposition`; and the
  nonterminal tail contradicted "one terminal outcome by 2026-08-19" — r17 makes
  the tail an explicit named exception (provisional on 2026-08-19, terminal by
  2026-08-26) in both documents. Minors: pinned LLP 0130 §Run Capsules +
  `docs/run-capsule.template.yaml` transitively; softened the 0059/0089 "require"
  overstatement; and corrected the LLP 0133 "USB workstreams" gloss to the
  learning workstreams (0128/0129/0132).
- **2026-07-21 (r16):** revised after round 13 of dual-model review (both
  reviewers NOT READY; artifacts in `llp/reviews/`). Both caught the same
  blocker — a stale LLP 0138 precondition paragraph that r15's string-replace
  silently missed, still recording `llp0120_outcome = D6 achieved` for the
  reproduction tail; r16 rewrites it to the nonterminal
  `d6_candidate_pending_reproduction` wording, consistent with 0138's table and
  0137. Codex found three more blocking items, all fixed: (2) the 0138-only
  pin-equality was unsatisfiable (no accepted 0137 in that cell) — r16 defines
  two pin modes (dual-acceptance equals the accepted 0137; 0138-only approves
  and pins a *reviewed* 0137 section/blob as incorporated text); (3) the Tier 3
  load transaction is now fail-closed *throughout construction* — autoload is
  disabled+read-back before the first insertion (only the pinned explicit-fd
  loader remains), `EEXIST` is rejected unless the loaded instance's identity is
  separately established, `modules_disabled=1` follows the verified union, a
  mid-sequence failure stops further insertion + records + resets while
  acknowledging already-loaded kernel code runs until reset, and the negative
  suite adds preloaded-wrong-artifact/`EEXIST` and `request_module()`-during-init
  cases; (4) Gate B1/C now unambiguously require the broker's enforcing stage 2
  (values/ranges/ordering/dwell/etc.) before vendor code affects the device,
  with stage 1 limited to stock-side compilation and Gate B0 reconnaissance.
  Materials: the evidence-sink rule forbids boot-chain writes in qualification
  (must satisfy 0138 WS-B 1–11 + 0134 destructive-write; two proven sinks, not
  assumed ramoops); the outcome-table failure row reads "No qualifying D6 on
  Nothing"; the standing-RFC extraction gets an owner/date and a
  stay-Active-until-carrier failure disposition; the 0138 checklist pins the LLP
  0126/0134 safety sections; and the per-device Decision attribution is
  corrected (0059/0089 require the RFC; the per-device Decision is this
  Decision's own stricter rule).
- **2026-07-21 (r15):** revised after round 12 of dual-model review (Codex NOT
  READY, Fable READY; artifacts in `llp/reviews/`). Fixed Codex's two blocking
  items. The reproduction tail no longer records `llp0120_outcome = D6
  achieved` while a Required LLP 0120 item (non-operator reproduction) is
  outstanding; it records the **nonterminal** `d6_candidate_pending_reproduction`
  state that converts to D6 achieved / outcome 1 only when reproduction lands,
  else outcome 3 — mirrored in both documents' outcome tables, and all stale
  "near-miss"/"hardening tail" references in current text are removed. LLP 0138
  is made a coherent standalone carrier: its "before any Expose-side insertion"
  and Workstream B blanket freeze are scoped to "non-qualification/D6-candidate/
  creditable" insertion (exempting the qualification harness + stockcert), and
  its acceptance checklist now carries the accepted-revision-equality and
  canonical section-digest pin requirement that binds in the 0138-only cell.
  Added a global phone-side safety rule pinning LLP 0126's host-serial rule and
  LLP 0134's Claim Rules/Atomic Locks/Run Capsule/Common Safety/Destructive
  Write/Stop Conditions to every phone-side action (not only Gate B0), with LLP
  0126 added to Related. Minors: the Community crosswalk row now requires Bar A
  plus connectivity/call/basic-camera (Bar-A-only never suffices); the
  per-device Decision requirement is attributed to this Decision's own stricter
  rule; the standing-RFC extraction is a required dated close-out action;
  tombstoning physically moves the document under `llp/tombstones/`; and Gate A
  is renamed to reflect the item-8 requalification exception.
- **2026-07-21 (r14):** revised after round 11 of dual-model review (Codex
  reviewed r13 NOT READY, catching real defects r13's own fixes introduced;
  Fable reviewed r13 READY; artifacts in `llp/reviews/`). Fixed the blocking
  freeze circularity: r13's categorical "no Expose-side Tier 3 insertion before
  hardening" forbade the exact-device runs the deliverable needs to validate
  itself. r14 adds a bounded, attended, temporary-boot, **non-credit
  hardening-qualification phase** (host/static preflight, then pinned-artifact
  exact-device qualification with recovery proof and stop conditions),
  distinguishes "implemented candidate" from "validated deliverable," and moves
  the deadline to "before the first non-qualification (D6-candidate) phone
  run." Removed the now-unreachable "D6 with hardening outstanding" near-miss
  state in both documents (validation always precedes any D6-candidate run, so
  a native Tier 3 D6 always has `hardening_status = met`), replacing it with a
  documentation-**completeness tail**. Reframed the stockcert oracle as an
  explicit single `runtime_mutation` exception to the freeze (dropping the
  misleading "zero vendor execution under Expose," since Expose builds/
  instruments/selects/boots the kernel that then loads `sig_ok=0` vendor
  modules). Added the Tier 1/2 native-D6 outcome row with `hardening_status =
  n/a` (mirrored in 0138). Corrected the 0059↔0104 crosswalk — 0059's Reference
  is the *highest* tier and maps to Bar B + minimum Bar C (not Bar-A-only) with
  LLP 0089's native-only-for-critical rule preserved. Added a Gate A-0
  legacy-evidence reconciliation rule (the May composer static review cannot be
  governed retroactively). Made the post-window RFC gate mechanical (a
  continued-island successor needs the standing-architecture RFC + per-device
  Decision).
- **2026-07-21 (r13):** revised after round 10 of dual-model review (both
  reviewers NOT READY, agreeing on a pre-hardening-D6 contradiction introduced
  by r12; artifacts in `llp/reviews/`). Fixed all three blocking items: the
  pre-hardening lab-exception sentence no longer says "cannot satisfy a D6
  outcome" but "cannot earn a creditable substrate outcome (1 or 2)," with
  `llp0120_outcome = D6 achieved` reachable only via the near-miss clause; the
  outcome decision table now defers acceptance-timing to the activation matrix
  (authoritative) and no longer mis-selects "inoperative" for a late
  acceptance; and the permit/prohibit conflict is resolved safely — **no
  Expose-side Tier 3 stock-KMI module insertion happens before the hardening
  deliverable lands** (module insertion is write-capable and the Workstream B
  freeze wins), so pre-hardening device work is limited to the stockcert oracle
  and passive bus-side observation, mirrored in LLP 0138. Material fixes: the
  Tier 3 identity tuple now includes each module's argument string, effective
  `/sys/module` parameters, and bootconfig/cmdline/DT selectors, plus runtime
  firmware integrity (immutable manifest-bound store, request inventory,
  mediated fallback, negative tests); the display-authority premise is stated
  as an unestablished hypothesis requiring evidence that distinguishes a
  vendor-userspace cause from kernel/DT/firmware/secure-world; the broker adds
  canonical-serialization deep-copy to close pointer/TOCTOU races, with a TCB
  table separating vendor-userspace containment from kernel-TCB Tier 3 code;
  the LLP 0059↔0104 admissibility mapping is written inline (deferral removed);
  a two-step / annotated-tag pin procedure closes the self-referential-pin
  cycle and pins LLP 0134 sections; and LLP 0138 mirrors every critical Tier 3
  invariant in Workstream B item 12 and success criteria and gains its own
  tombstone guard.
- **2026-07-21 (r12):** revised after round 9 of dual-model review (Codex
  reviewed r11 NOT READY while Fable reviewed r11 READY; artifacts in
  `llp/reviews/`). Fixed Codex's blocking technical defect: the module-autoload
  seal now requires a *global* seal (`kernel.modules_disabled=1` read-back, or
  an equivalent that disables kernel autoload and removes every loader's
  authority), since a process-local `CAP_SYS_MODULE` drop does not stop
  `request_module()` — with a negative test on a real autoload path. Material
  fixes: the Tier 3 contract pin is described as "to be pinned in the
  acceptance note" (not "already pinned"), acceptance is mechanically gated on
  populated/validated LLP 0137 commit+section and LLP 0120 blob pins in both
  documents (LLP 0138 gains its own LLP 0120 pin obligation for the 0138-only
  cell); one boundary governs pre-hardening runs — module insertion is
  write-capable, every pre-deliverable Tier 3 run is named/attended/non-credit/
  rights-and-signature-gated regardless of "existing" vs "new"; the
  execution-rights rule applies from the first Expose-controlled action
  (Stage0's own module loading included) via a new Gate A-0 determination, with
  only pre-Expose platform firmware out of scope; the persistent core and
  tombstone guard now enumerate the full post-window obligation set (tier
  eligibility/promotion, island isolation/conformance, update/security,
  replacement/retirement, distribution/shipping/legal, provenance,
  terminology). The generic tier/broker/isolation material is reframed as
  explicitly non-normative reference outside this one device+window (Codex's
  offered "narrow to one-off" alternative to a physical split; the co-reviewer
  considers the whole-document form ready, so no physical split is done
  mid-window). Minor: `Revised` date corrected to 2026-07-21; the Relationship
  section's "explicitly rejected" GKI wording changed to "recommends against";
  the abbreviated acceptance-bundle list now includes 0039/0089.
- **2026-07-21 (r11):** revised after round 8 of dual-model review (Codex
  reviewed r10 NOT READY while Fable reviewed r10 READY; artifacts in
  `llp/reviews/`). Closed Codex's two blocking cross-document defects: LLP
  0138 now adopts the Tier 3 contract by reference to an **LLP 0137 git commit
  + named section to be pinned in the acceptance note** (not the live mutable
  Draft), specifies how "this Decision"/schedule-relative language reads under
  0138 authority, and names the pinned contract as the surviving carrier if
  0137 is tombstoned; and the near-miss
  field semantics are corrected in both documents so a full-LLP-0120 run
  records `llp0120_outcome = D6 achieved` with provisionality only in
  `substrate_disposition`/`hardening_status`. Fixed the persistent DRM-authority
  contradiction: the island can never submit an ioctl — the broker constructs,
  validates, and submits every ioctl, and a resident island at most proposes
  typed per-frame IR. Added the Tier 3 deliverable to LLP 0138's Workstream B,
  Days 1–3, and Success criteria with the 2026-08-05 hard cutoff binding in
  every activation state. Refined Tier 3 mechanics: two independent durable
  evidence paths with safe-halt on total failure; the approved set as an
  explicit audited union with sealed autoload and credit-boundary re-attestation;
  and the execution-rights rule scoped to Expose-introduced artifacts after the
  Stage0 handoff, with pre-handoff platform firmware inventoried separately.
  Modeled development/research and community as distribution postures distinct
  from the 0059 support tiers. Made outcome 1 a substantive LLP 0016 amendment
  with a defined missed-successor default. Minor attributions: LLP 0059
  "recommends against" (not "rejects") unified GKI; LLP 0001's split threshold
  noted as a voluntarily-applied large-RFC heuristic.
- **2026-07-20 (r10):** revised after round 7 of dual-model review (Codex
  reviewed r8; artifacts in `llp/reviews/`). Closed the two round-7 blocking
  cross-document issues: LLP 0138 now **adopts LLP 0137's full Tier 3 contract
  by reference** (not a summarized subset), and the phrase "identical in
  substance" is replaced with the by-reference framing; and the near-miss/
  deadline state machine is made consistent across both documents — 0138's
  near-miss mirror now triggers on the *full* LLP 0120 D6 contract (not "display
  success"), 0138's terminal table gains the provisional row and the three
  outcome fields, and 0137's 2026-08-05 missed-hardening rule reads "no
  qualifying LLP 0120 D6" so display alone never preserves credit. Material
  fixes: module roots derive from a boot-chain inventory (adding
  `vendor_kernel_boot` and ramdisk fragments per LLP 0120 Path B), not a fixed
  three-partition list; `MODULE_SIG_PROTECT` is required for every creditable
  Tier 3 run and disable-able only for named non-credit diagnostics, with its
  guarantee described precisely (`sig_ok` import/export enforcement, not
  `MODULE_SIG_FORCE`); one uniform rule requires the owner-signed execution-
  rights determination before *any* proprietary module/firmware/userspace
  execution; a narrow **synthetic D6 test-frame profile** reconciles the
  sensitive-pixel rule with Gate C's LLP 0120 prompt/echo/command requirement;
  a tombstone guard prevents orphaning the persistent core while any Nothing
  Tier 2–4 substrate is in use; and the posture axes get an admissibility/
  mapping-table requirement instead of an asserted full Cartesian product.
- **2026-07-20 (r9):** revised after round 7 of dual-model review (artifacts in
  `llp/reviews/`). Both round-7 reviewers found the factual spine accurate and
  no unclosed safety gap; the remaining items were decision-quality. Addressed
  the proportionality concern by adding **Option C-minus** to Options
  considered and adopting a **contingent island authorization**: the island
  apparatus is written/reviewed now but its execution does not open until the
  two native candidates run and return a non-adverse (not secure-world/
  firmware) result, so no vendor execution is authorized on a blocker the
  cheap disproof would have killed. Added the **outcome decision table** as the
  authoritative, mechanically-followed execution surface for the 2026-08-19
  record (structured as the pre-registered outcome record's fields), reducing
  the single-operator close-out to a table lookup. Lane-qualified the fd-close
  run citations (Clear runs 104/105/121/122, since LLP 0120 reuses run numbers
  across lanes). Stated the expected native plan-of-record explicitly. Minor:
  the stockcert `MODULE_SIG_PROTECT` coverage question is flagged as a
  pre-acceptance bench item.
- **2026-07-20 (r8):** revised after round 6 of dual-model review (artifacts in
  `llp/reviews/`). Fixed the false-positive D6 semantics: the near-miss clause
  now triggers only when the full pinned LLP 0120 contract is met except the
  hardening precondition (a display-only result is an ordinary partial demo),
  records three independent fields (`llp0120_outcome`, `substrate_disposition`,
  `hardening_status`), and the stockcert oracle is evidence-only — it can never
  be a D6 outcome and earns outcome 1 only via a subsequent Expose-PID-1 native
  replay. Actually wrote the necessity-audit test that r6's history wrongly
  claimed was present: multi-root (`vendor_boot`/`vendor_dlkm`/`system_dlkm`)
  closure, graph-reachability distinguished from empirical necessity
  (leave-one-out / runtime autoload), positive+negative fixtures; and stopped
  asserting `pcie-pdc.ko`/`qcom_glink_spss.ko` partition-absence (a contested
  claim) in favor of multi-root resolution. Reconciled Gate A item 8's module
  requalification with the "no vendor code during Gate A" invariant (it is
  Tier 3 kernel-module execution under the Tier 3 contract with a
  before-execution rights determination, not vendor-island userspace). Made
  the broker the sole ioctl submitter with a typed-IR boundary that is
  default-deny in *both* stages, added value/range/order/dwell validation and
  synthetic-non-sensitive-frame + zeroization requirements, and specified
  fd/buffer/fence ownership. Renamed the posture axes unambiguously
  (`substrate_tier`/`support_tier_0059`/`product_bar_0104`, noting the table
  rows are the 0059 axis not the substrate axis) and added LLP 0039 and LLP
  0089 to the acceptance-time authority notes. Added external-evidence pinning
  (stock config lines/digest, display-decision blob, waiver run IDs) to the
  acceptance bundle. Expanded Gate C reporting to power/latency/jitter/update
  surface. In LLP 0138: reconciled the terminal-outcome prose with its table
  (native-only mode allows any native LLP 0120 outcome, not only 1/4) and added
  the host/developer-preview-only public-channel branch. Clarified the Summary
  so the dated pivot is not island-dependent and defers to the activation
  matrix.
- **2026-07-20 (r7):** revised after round 6 of dual-model review (artifacts in
  `llp/reviews/`). Closed the round-6 material safety gap substantively rather
  than by promise: **LLP 0138 now independently adopts the Tier 3 fail-closed
  precondition** (new "Tier 3 stock-KMI fail-closed precondition" section plus
  acceptance-checklist item 8 and near-miss mirror), so the 0138-only
  activation cell no longer permits unhardened kernel-context vendor-module D6
  credit; updated this Decision's activation matrix row and Tier 3 binding note
  to reflect the closed gap. Fixed the C3 coherence issue by dropping the
  incorrect "atomicity requires one document" argument and re-grounding the
  whole-document choice on single-operator cognitive load. Added the explicit
  value-of-information case for authorizing the apparatus despite the expected
  conversion (cheap disproof, reusable native tooling, closed reopening
  argument). Made an adverse secure-world/firmware localization from the two
  native candidates a hard **cancel-the-island** gate (not mere conversion),
  noting outcome 1 is then also at risk. Named a required second reader for the
  2026-08-19 outcome record, and made a lawful second-operator artifact path a
  hard Gate C dependency (not only Gate B0).
- **2026-07-20 (r6):** revised after round 5 of dual-model review (artifacts in
  `llp/reviews/`). Resolved the two round-5 blocking findings: made Gate A
  fully static (no vendor execution) and moved the executed brokerability
  proof into Gate B0 under its rights determination and profile, with the
  conversion date reading on the B0 proof; and split the display authority
  matrix so presentation timing, frame identity, and page-flip scheduling are
  always Expose's while a resident island may perform only the commit
  submission mechanism for Expose-scheduled frames, removing the
  island-owns-timing contradiction. Added the Gate A kernel-capability audit
  naming the stock GKI's missing `CONFIG_PID_NS`/`CONFIG_CGROUP_PIDS`/
  `CONFIG_CFS_BANDWIDTH` and requiring a source-kernel config delta with
  requalification (or Gate A failed on the existing substrate); made
  "necessity-audited" a defined machine-checkable test rather than a label;
  required a proven pre-module evidence sink given the adverse
  `console=ttynull` bootargs; added the Tier-3-deliverable-missed default and
  classified the stockcert-oracle and bus-side runs under the lab exception
  with a modified-environment rights determination; added acceptance-change
  items for schedule-to-absolute-date mapping, a hard non-retroactive cutoff,
  and a named carrier for post-window dated obligations, plus a pre-draft /
  pre-registered-outcome-record instruction; stated the 0137/0138 precedence
  rule; updated the aggregate-budget honesty for the config-delta
  requalification; renumbered Gate B1/C items and fixed stale "Gate B" / item-10
  / one-executable references; and added the doc-type note explaining why the
  material is kept whole for atomic acceptance.
- **2026-07-20 (r5):** revised after round 4 of dual-model review (artifacts in
  `llp/reviews/`). Split Gate B into B0 (any vendor execution: pinned digests,
  owner-signed rights determination, minimum profile, predeclared operation
  envelope, explicit risk acceptance; never creditable) and B1 (creditable:
  enforcing broker), removing the unnamed reconnaissance gap and making the
  stock-side oracle the preferred policy-seeding path; collapsed the DRM
  authority to a single no-bypass topology (broker holds every real fd for its
  lifetime; handoff is an in-broker permission transition, never an fd
  transfer or lease to the island) and updated the matrix, preflight, and open
  questions accordingly; stated that the digest manifest is artifact
  consistency, not adversarial integrity, under the unlocked lab boot chain,
  named the pre-module evidence sinks and safe-halt behavior, and required the
  rights determination for Tier 3 D6 credit; extended the minimum profile with
  privilege-drop invariants (capabilities, no_new_privs, fd sanitization,
  non-dumpable, thread-synchronized seccomp, `BPF_CGROUP_DEVICE`, vendor-free
  broker); added the Gate A brokerability proof; restricted the near-miss tail
  to native outcome 1, mapping unhardened compatibility near misses to
  outcome 3; gave outcome 1 a 2026-09-02 successor-Decision deadline with
  host-driven default and gave outcome 2 outcome-3 scheduling disposition plus
  substantive 0059/0091 reconciliation; named the three posture axes with a
  most-restrictive-wins intersection rule; sourced the run-104 fd-close
  observation to LLP 0120's D3 run log explicitly (the display-path doc's
  summary describes 103/104 only as pre-null pruning); fixed the LLP 0133
  authority-note phrasing to future tense; added the aggregate ~19-person-day
  budget statement acknowledging the spike is close to structurally
  foreclosed, with pre-acceptance bench work as the mitigation; made the
  instrumented-stockcert preflight the default first in-window device step;
  reworded the spike limit to one named entry point (executable or library)
  plus one Expose wrapper; and applied attribution fixes (LLP 0091
  decisive-subsystem framing, SDM/HWC, 0089 critical-subsystems qualifier,
  170-module "display closure" terminology, late-acceptance note on 0138's
  tombstone rule).
- **2026-07-20 (r4):** revised after round 3 of dual-model review (artifacts in
  `llp/reviews/`). Corrected the Tier 3 binding claim to what an unaccepted
  document can actually bind, naming the 0138-only gap and routing it through
  the acceptance requirements; added the pre-load identity tuple, safe-abort
  semantics, expanded negative tests, a four-person-day budget, and the
  collision-priority rule; gave the near-miss clause evidentiary teeth,
  day-seven auto-conversion, and host scheduling on 2026-08-19 regardless;
  specified the broker's no-bypass topology (broker holds all real DRM fds;
  typed RPC only; no fd passing; Gate A kernel-capability verification) and
  budgeted it outside the spike cap with record-first staging; made the
  physical conformance suite backend-specific and removed the invalid
  `num_bl_frames` invariant per LLP 0120's static SDE counter closure;
  corrected the fd-close run attribution (104, not 105); replaced the
  backwards bus-side disproof with a pre-registered stock-versus-Expose
  observation matrix; softened the instrumented-stockcert oracle to "could"
  with a feasibility preflight; added the late-dual-acceptance activation row,
  this Decision's own post-deadline and post-outcome status rules, and the
  Accepted-successor requirement for any post-window vendor execution;
  extended acceptance-time authority notes to Active LLP 0133 and the
  close-out checklist to LLPs 0104/0133; marked outcomes 1 and 2 as pre-Bar-A
  with outcome 2 as a substantive LLP 0016 amendment; added the
  orthogonal-axes posture clarification, the LLP 0104 promotion-bar sentence,
  legal-review supplement for public distribution, per-task person-day
  ceilings for island prerequisites, the sig_ok/manifest integrity
  clarification, and the four-class LLP 0118 provenance phrasing; added the
  expires-versus-persists scope statement.
- **2026-07-20 (r3):** revised after round 2 of dual-model review (artifacts in
  `llp/reviews/`). Made the Tier 3 fail-closed contract unconditional for any
  stock-KMI D6 candidate with an owner and dated deliverable carried in this
  document, a scoped in-window minimum, a necessity-audit requirement, an
  expiring non-credit lab exception, and a written near-miss clause; required
  an operation-mediating DRM/buffer broker for any creditable island run and
  demoted the namespace/seccomp profile to non-credit reconnaissance;
  downgraded one-shot handoff to a hypothesis with a handoff-survival
  preflight, citing the fd-close state-release evidence; added the Gate A
  conversion date (2026-08-05), the Gate B owner-signed execution-rights
  determination, Gate C's necessary-not-sufficient rule binding the full LLP
  0120 contract, and the conformance-suite definitions with an owner; bound
  cross-device norms as non-binding defaults pending a standing RFC; made the
  native-only closure obligation bind under 0137-only acceptance; required
  git-level pinning of LLP 0120 and atomic acceptance-time authority notes on
  LLPs 0002/0016/0059 plus a unioned close-out checklist; resolved the
  Reference-posture wording so 0089 eligibility is unchanged; clarified the
  five-person-day cap scope; named the bus-side observation and
  instrumented-stockcert oracle as prioritized native alternatives;
  pre-registered value-of-information and privilege-decay recording for the
  spike; corrected minor characterizations (LLP 0002 is Draft; LLP 0001
  wording; LLP 0136's two gates; "keyboard replay"; LLP 0059's conditional
  model); added the governance-concentration risk and window-days-remaining
  acceptance note.
- **2026-07-20 (r2):** revised after round 1 of dual-model review. Split the
  admission test into staged gates A/B/C, removing the circular conformance
  precondition; added the display authority matrix, minimum enforcement
  profile, candidate-capsule requirement, one-shot handoff preference, and
  oracle requirement; made Tier 3 fail-closed enforcement a precondition for
  D6 with current gaps named; added the activation matrix, LLP 0120 pinning
  requirement, outcome-3 host-first correction, and outcome-realism statement;
  scoped the provenance exception so tainted analysis is unconditionally
  local; reconciled LLP 0059's GKI rejection and Basic tier; restated LLP
  0133's triggers with qualifiers and owned the timebox substitution; named
  the LLP 0120 reinterpretation and the LLP 0089 bounded exception; added the
  ownership/ABI distinction, tier-order risk caveat, scope-and-document-type
  section, outcome reconciliation list, and updated open questions.
- **2026-07-20 (r1):** initial draft.
