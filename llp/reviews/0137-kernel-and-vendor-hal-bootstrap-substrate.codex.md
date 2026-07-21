# Reviews of LLP 0137 — OpenAI Codex family

Review artifacts per LLP 0001 / llp-super-refine. Each round section preserves the received review verbatim; orchestrator notes appear outside the verbatim body.

## Round 1 — 2026-07-20

- **Family:** OpenAI (Codex)
- **Provider/runtime:** OpenAI Codex CLI v0.144.6 (`codex exec`), model `gpt-5.6-sol`, reasoning effort `ultra`, sandbox `read-only`, approval `never`, session id `019f82cd-b34d-79b1-a82c-0703a37573d7`
- **Date:** 2026-07-20
- **Revision under review:** `llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md` as of 2026-07-20 (initial draft, untracked in git; Date 2026-07-20, no Revised field)
- **Redaction:** none — the CLI ran read-only against the local repository; the review prompt contained no secrets and the repository was exposed to the provider as-is per explicit human invocation of `/llp-super-refine`
- **Method:** fresh non-interactive `codex exec` run with the LLP 0001 standard review questions and a required structure including an explicit READY / NOT READY verdict. The reviewer was not shown any other round-1 review.

### Verbatim review

1. **Overall assessment**

LLP 0137 makes the right strategic correction: it separates Expose’s intended product architecture from the temporary substrate needed to learn from difficult phone hardware. That is more honest and useful than either pretending the present Qualcomm GKI path is mainline Linux or allowing an Android compatibility environment to expand without an explicit boundary. The stock-KMI tier, time-bounded experiment, host-independent product work, and mandatory pivot are all good ideas.

Its account of the existing evidence is largely accurate. The stock-KMI kernel materially improved the display path; atomic KMS commits still did not yield stable scanout; vendor SDM remains a plausible hypothesis rather than a demonstrated solution; and LLP 0136’s proposed evidence gate has not fired. The document is strongest when it treats that uncertainty explicitly and uses opportunity cost—not technical certainty—to justify a bounded experiment.

The proposal is nevertheless not ready for acceptance. The vendor-island admission test is circular, and the central distinction between Expose-owned policy and vendor-executed mechanism does not assign the operations that the display evidence says are missing. There is also no credible candidate capsule, no implemented fail-closed Tier 3 path, and no complete activation or supersession model. I would preserve the direction, but either split the immediate Nothing-phone decision from a general compatibility-island RFC or substantially tighten LLP 0137 before acceptance.

2. **Strengths**

- The document correctly distinguishes the architectural destination from the bootstrap substrate. Its statement that mainline remains the destination while stock-KMI is a bounded exception aligns with [LLP 0002, “Kernel: Linux”](/Users/ccheever/projects/expose/llp/0002-expose-os-architecture.rfc.md:55), [LLP 0016, “Kernel foundation”](/Users/ccheever/projects/expose/llp/0016-key-decisions-log.decision.md:108), and [LLP 0039, “Recommendation”](/Users/ccheever/projects/expose/llp/0039-kernel-strategy-for-expose-os.research.md). It does not falsely relabel Android common kernel source as upstream Linux.

- The evidence is calibrated well. [LLP 0137, “Context”](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:36) accurately reflects [LLP 0122, “D1a” and “D1b”](/Users/ccheever/projects/expose/llp/0122-d6-transition-and-bring-up-plan.plan.md:240): the console-enabled build loaded 166 of 170 modules, while the stock-KMI configuration loaded all 170 and exposed the MSM DRM/SDE/DSI path. It also correctly reflects the [display-path decision’s “Decision” and “Console substrate” sections](/Users/ccheever/projects/expose/docs/nothing-phone-4a-pro-display-path-decision.md): corrected panel discovery and accepted atomic commits did not establish stable visible scanout.

- The stock-KMI contract is one of the document’s best contributions. [LLP 0137, “Stock-KMI kernel-module contract”](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:195) requires exact kernel, configuration, compiler, KMI, module, firmware, ordering, provenance, ownership, and exit metadata. That directly addresses the licensing, reproducibility, and proprietary-module risks identified in [LLP 0039, “Licensing implications”](/Users/ccheever/projects/expose/llp/0039-kernel-strategy-for-expose-os.research.md:132).

- The backend boundary is directionally sound. A versioned interface, explicit device manifest, non-vendor implementation, shared conformance suite, and explicit unsupported errors extend the declarative manifests and hardware traits in [LLP 0059, “Declarative device backend manifest” and “Hardware abstraction traits”](/Users/ccheever/projects/expose/llp/0059-device-compatibility-strategy.rfc.md:239) and the parity rules in [LLP 0089, “Recommended boundary”](/Users/ccheever/projects/expose/llp/0089-native-versus-compatibility-codecs-and-hals.research.md:156).

- The anti-creep rules are appropriately strong. [LLP 0137, “Policy that must remain Expose-owned”](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:279) forbids SurfaceFlinger, Android system UI, the application compositor, and a general Android runtime. Its support-tier restrictions and separate distribution decisions are consistent with LLP 0089’s tier-sensitive posture and [LLP 0104’s distinction between bring-up and a credible Reference phone](/Users/ccheever/projects/expose/llp/0104-reference-phone-exit-criteria.decision.md:26).

- The dated closure is valuable. [LLP 0137, “Dated closure and pivot gate”](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:308) and [LLP 0138, “Workstream A” and “Schedule”](/Users/ccheever/projects/expose/llp/0138-project-convergence-reset.plan.md) place a hard ceiling on phone work while keeping product execution host-driven. LLP 0138 also preserves the serial, destructive-write, attended-operation, and stop-condition safeguards in [LLP 0134](/Users/ccheever/projects/expose/llp/0134-device-fleet-operations-and-safety.plan.md).

- LLP 0137 does not equate D6 with launch readiness. That preserves LLP 0104’s higher support bar and avoids claiming that one display/input milestone proves telephony, power, camera, suspend, or operational supportability.

3. **Concerns**

1. **Blocking — The vendor-island admission test is circular.**

   [LLP 0137, “Vendor-island admission test”](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:218) says an island “may be built only” once both vendor and non-vendor implementations pass the shared conformance suite. The vendor implementation cannot pass before it has been built. The dated outcome repeats the problem by requiring conformance to be “already satisfied and measured” before the spike can succeed.

   **Resolution criterion:** Split admission into three gates:

   - authorization to implement/package an adapter, requiring the interface, host implementation, fixtures, preliminary manifest, and budget;
   - authorization for first device execution, requiring exact artifact closure, enforced isolation, provenance, recovery, and safety controls;
   - authorization to count D6 success, requiring both implementations to pass conformance and all device/resource measurements.

2. **Blocking — The policy/mechanism boundary does not establish who owns the display.**

   [LLP 0137, “Context”](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:45) says the missing behavior appears to be Qualcomm SDM policy. Its interface contract then says Expose chooses mode, refresh, composition, and timing while the island performs only mechanism. But [LLP 0133, “What the HAL actually is” and “What ‘the dance’ actually means”](/Users/ccheever/projects/expose/llp/0133-display-hal-static-analysis-and-device-bootstrap.plan.md:44) identifies the unresolved work as atomic-commit shape, private panel features, fence requests, conditional reads, ordering, and timing. Those responsibilities straddle the proposed distinction.

   A flattened final buffer proves only that application composition remains outside the island. It does not establish who owns DRM master or a lease, atomic state, modesets, page-flip timing, vblank, fences, refresh transitions, backlight/power sequencing, or crash recovery. These are precisely the display responsibilities that [LLP 0089, “What must stay native” and “What should not be compat-owned”](/Users/ccheever/projects/expose/llp/0089-native-versus-compatibility-codecs-and-hals.research.md:50) intends to protect.

   **Resolution criterion:** Add an authority matrix and state-machine API assigning every operation above. If the island must own bounded hardware-specific policy—such as property selection, retry ordering, fence orchestration, or panel sequencing—say so explicitly, constrain it, and acknowledge a limited bootstrap exception to LLP 0089 rather than claiming that all display policy remains native.

3. **Material — There is no credible named compatibility capsule or containment design.**

   LLP 0137’s first open question still asks which Qualcomm components are required. Meanwhile, [LLP 0133, “Why we don’t just run the vendor HAL”](/Users/ccheever/projects/expose/llp/0133-display-hal-static-analysis-and-device-bootstrap.plan.md:145) explains that the HAL normally expects init, service managers, properties, Binder, bionic, SELinux context, uevent handling, and many libraries. Repository analysis also finds that the composer service is a Binder front end registering several services and delegating to lower payloads, not a self-contained display engine ([composer static run record](/Users/ccheever/projects/expose/docs/d6-fleet/runs/20260504T112424Z-n-silver-gralloc-qos-composer-static.md:63)).

   LLP 0137 nevertheless caps the experiment at one hardware-specific executable plus libraries, forbids general service/property managers, and provides no candidate-specific account of DRM master, dma-buf handles, fences, ioctls, or recovery. Restricting an opaque process to `/dev/dri/card0` would not by itself be meaningful least privilege.

   **Resolution criterion:** Before the route receives schedule credit, add a candidate capsule naming the executable, wrapper, or library entry point; transitive ELF and `dlopen` dependencies; required files, properties, services and IPC substitutions; expected lower payload; device nodes and ioctls; and a demonstrated startup/handshake without prohibited infrastructure. Add a containment specification covering UID, namespaces, read-only mounts, cgroups, seccomp/LSM or an ioctl broker, DRM authority, buffer/fence transfer, crash reset, and negative tests. If no candidate exists, classify the slot as dependency reconnaissance that cannot satisfy D6.

4. **Material — The Tier 3 contract is not implemented or explicitly scheduled.**

   The current boot path does not meet LLP 0137’s fail-closed requirements:

   - [`expose-init.c`](/Users/ccheever/projects/expose/src/phase0/nothing-builtin-init/expose-init.c:2635) retries and counts module failures but continues boot; the loader has no failure result that can reject the substrate.
   - [`build-nothing-phone-builtin-initramfs-boot-probe.sh`](/Users/ccheever/projects/expose/scripts/build-nothing-phone-builtin-initramfs-boot-probe.sh:910) records hashes, but missing module dependencies are warnings rather than fatal closure failures.
   - [`build-nothing-phone-source-kernel-boot-probe.sh`](/Users/ccheever/projects/expose/scripts/build-nothing-phone-source-kernel-boot-probe.sh:312) defaults to disabling module-signature protection, even though [LLP 0114, “M5”](/Users/ccheever/projects/expose/llp/0114-stock-module-loading-and-signing.research.md) records a successful protected stock-certificate path.
   - [LLP 0122, “Silver stock boot control”](/Users/ccheever/projects/expose/llp/0122-d6-transition-and-bring-up-plan.plan.md:529) records an adjacent-build system/kernel combination rather than proving an exact coherent artifact tuple.

   LLP 0138 does not give fail-closed substrate enforcement a distinct dated deliverable, even though both native and island outcomes may depend on Tier 3.

   **Resolution criterion:** Make Tier 3 compliance a precondition for either D6 success. Pin a coherent boot/vendor-boot/dtbo/vendor_dlkm/system_dlkm/firmware tuple or an explicitly validated compatibility matrix; authenticate and verify the manifest before module loading; abort the supported path on any mismatch, omission, or load failure; preserve module-signature protection or document a narrowly approved exception; and assign this work an owner and deadline in LLP 0138.

5. **Material — The document type is too narrow for the architecture being standardized.**

   LLP 0137 is a Decision, but it establishes reusable substrate tiers, a general vendor-island admission test, an isolation contract, support ceilings, and rules for future islands. [LLP 0001, “Applicability”](/Users/ccheever/projects/expose/llp/0001-rfc-process.guide.md) treats Decisions primarily as records of settled knowledge rather than substitutes for architectural RFCs. More specifically, [LLP 0059, “Open Questions”](/Users/ccheever/projects/expose/llp/0059-device-compatibility-strategy.rfc.md:502), [LLP 0089, “Long-term actions”](/Users/ccheever/projects/expose/llp/0089-native-versus-compatibility-codecs-and-hals.research.md:240), and [LLP 0118, §7.2](/Users/ccheever/projects/expose/llp/0118-proprietary-vendor-runtime-boundary.research.md:338) all describe subsystem-level vendor compatibility as architecture requiring its own treatment. LLP 0133 permits a Decision or RFC, but that supports a narrow device exception more readily than the general framework now present.

   **Resolution criterion:** Either split the work—use a Decision for the Nothing-specific Tier 3 exception, dates, experiment, and pivot, with a separate RFC for general Tier 4 architecture—or retype LLP 0137 as an RFC and run its lifecycle. If it remains a Decision, explicitly limit its normative scope to this device and this spike.

6. **Material — Activation authority and the normative D6 dependency are ambiguous.**

   General Tier 2–4 permissions appear earlier in LLP 0137, while the dated section requires dual acceptance of LLPs 0137 and 0138 for “a vendor-island spike.” It is unclear what acceptance of LLP 0137 alone authorizes, whether the dual condition applies only to this display experiment or every future island, and what remains authorized after August 19.

   In addition, LLPs 0137 and 0138 treat [LLP 0120’s D6 contract](/Users/ccheever/projects/expose/llp/0120-nothing-phone-4a-pro-d6-bring-up-contract.plan.md:35) as fixed and authoritative, but LLP 0120 remains Draft. The contract can therefore change without the acceptance bar being placed on the documents that depend on it.

   **Resolution criterion:** Add a status matrix covering 0137 accepted/not accepted, 0138 accepted/not accepted, and post-deadline behavior. State separately what authorizes Tier 2/3 work, this Tier 4 spike, future islands, and the pivot. Concurrently accept or pin LLP 0120, or reproduce its normative D6 definition and terminal outcomes in an accepted document with explicit precedence.

7. **Material — The outcome-based supersession map is incomplete and internally inconsistent.**

   Outcomes 2 and 3 affect more than the documents named in LLP 0137’s relationship section:

   - [LLP 0002, “Implementation plan”](/Users/ccheever/projects/expose/llp/0002-expose-os-architecture.rfc.md:264) assumes a Nothing-first Phase 0.
   - Active [LLP 0016, “Target hardware”](/Users/ccheever/projects/expose/llp/0016-key-decisions-log.decision.md:28) makes Nothing the primary bring-up and shipping target.
   - [LLP 0059, “Near-Term Candidate Reality Check”](/Users/ccheever/projects/expose/llp/0059-device-compatibility-strategy.rfc.md:354) calls it schedule-driving.
   - [LLP 0091, “Recommended Attack Order”](/Users/ccheever/projects/expose/llp/0091-phone-first-roadmap.research.md:236) begins by winning that Qualcomm phone deeply.
   - [LLP 0117, “Recommendation”](/Users/ccheever/projects/expose/llp/0117-nothing-phone-launch-target.research.md:149) recommends retaining Nothing as primary.
   - [LLP 0136, “Current thesis”](/Users/ccheever/projects/expose/llp/0136-launch-device-and-display-strategy.research.md:31) makes the Nothing-family strategy launch-driving, not merely a display-evidence gate.

   LLP 0137 understates these conflicts. Outcome 3 also says execution moves immediately to host plus a mainline-friendly physical target, while the later target Decision may choose host-only execution.

   **Resolution criterion:** Add an outcome-by-outcome precedence table naming the affected sections of 0002, 0016, 0059, 0091, 0117, and 0136, and require atomic reconciliation when an outcome fires. Make host execution the unconditional immediate pivot; add physical hardware only after the subsequent Decision admits it.

8. **Material — “Native backend” conflates ownership with ABI quality.**

   LLP 0137 defines native backends as Expose implementations using documented kernel interfaces, but the current Expose-owned display work uses stock-KMI modules plus private Qualcomm properties and ioctls. LLP 0120 records examples including private panel-feature properties, `DisplayEarlyWakeUp`, `NotifyExpectedPresent`, and `vm_request_state`; the display-path decision also relies on statically recovered vendor sequencing. LLP 0137 nevertheless calls the possible result “Expose-native-userspace D6.”

   That label could allow Expose-authored private-ABI code to satisfy a future native-only Reference requirement without an explicit decision about its actual portability and maintenance risk.

   **Resolution criterion:** Replace the single ladder with orthogonal classifications: userspace ownership, kernel substrate, ABI status, privilege/isolation, redistribution status, and support posture. Define whether Expose-owned code over a private pinned ABI counts as “native,” and prohibit that label alone from satisfying Reference eligibility.

9. **Material — The provenance rule weakens LLP 0118.**

   [LLP 0137, “Replacement and shipping rules”](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:376) groups proprietary binaries, firmware, and tainted decompiler output together as local or user-extracted “unless documented redistribution rights permit otherwise.” Grammatically, that exception applies to tainted analysis as well.

   [LLP 0118, “Artifact provenance rules”](/Users/ccheever/projects/expose/llp/0118-proprietary-vendor-runtime-boundary.research.md:182) is stricter: pseudocode, Ghidra databases, copied functions, screenshots, and prompts containing decompiler material stay in local evidence bundles; clean protocol findings and independently produced implementation are separate artifacts. Permission to redistribute a binary does not remove implementation-contamination concerns.

   **Resolution criterion:** Apply the redistribution-rights exception only to binaries and firmware. Require tainted analysis to remain local and isolated under LLP 0118, with auditable separation between evidence, clean protocol notes, and implementation.

10. **Minor — Several source relationships are overstated.**

   LLP 0137 calls LLP 0133’s posture “indefinite,” although LLP 0133 supplies concrete reopen triggers; it is trigger-based but undated. It calls LLP 0136’s recommendation a “hard wall,” although LLP 0136 is Draft Research proposing a gate for writing a Decision. It also calls LLP 0089’s Reference posture a requirement, although LLP 0089 labels it plausible policy in a Draft Research document.

   **Resolution criterion:** Use the sources’ actual authority levels: “trigger-based but undated” for LLP 0133, “departure from the research recommendation” for LLP 0136, and “recommended native-only posture” for LLP 0089 unless LLP 0137 explicitly adopts that posture normatively.

4. **Suggestions**

- Represent substrate state in a machine-readable, multi-axis manifest. Generate the SBOM, allowed devices, read-only mounts, library closure, sandbox policy, expected hashes, and support label from it, and have CI reject undocumented drift.

- Make conformance trace-based. Compare versioned state transitions, error semantics, buffer/fence ownership, recovery behavior, and unsupported-operation responses across host, native-device, and vendor-island implementations; pixel identity is neither necessary nor sufficient.

- Consider a brokered copy boundary for the first D6 experiment: Expose supplies a flattened raster, a narrow broker copies it into a vendor-allocated linear buffer, and only fences/status cross back. This is slower but avoids exposing vendor handle metadata or unrestricted dma-buf authority while the interface is still being learned.

- Explore a one-shot initialization-and-handoff design. A vendor component might initialize the panel and establish a known hardware state, then exit or relinquish DRM authority to the native compositor for steady-state operation. Even a negative result would clarify whether the missing behavior is initialization-only or permanently coupled to vendor commit policy.

- Use any vendor execution as an oracle for replacement: record a normalized stream of atomic properties, fence transitions, state changes, and recovery actions. Each successful island run should reduce the remaining native uncertainty rather than merely perpetuate the dependency.

- Add an explicit Basic eligibility row or map Basic to Community rules; LLP 0059 currently defines Basic, while LLP 0137’s table omits it. Public Tier 3 use should also require explicit GPLv2 corresponding-source/source-offer and module-license review.

- Add a short native-budget appendix listing the experiments already attempted, hypotheses closed, remaining high-value experiments, and person-time consumed. That would make the opportunity-cost waiver of LLP 0136’s evidence recommendation independently reviewable.

5. **Open questions**

- What exact executable, library entry point, or custom harness is the candidate island, and what concrete lower-level operation is expected to produce visible scanout?

- Who owns DRM master or leases, modesets, atomic property selection, page flips, vblank, fences, refresh changes, power/backlight sequencing, and crash recovery?

- Can the island operate through a brokered capability protocol, or does it require raw access to the DRM node and private ioctls? What threat model is being accepted in the latter case?

- What is the complete buffer contract: allocation side, formats, modifiers, colorspace, ownership, lifetime, fences, copy behavior, and recovery after either process dies?

- What exact coherent stock artifact tuple will be supported, and who will implement and validate fail-closed identity checking before the deadline?

- Which acceptance and date combinations authorize this spike, future islands, Tier 3 public use, and the target pivot?

- Does Expose-owned code using private Qualcomm ABI count as native for D6, Supported, or Reference eligibility?

- What is the clean legal and operational path by which another operator obtains the proprietary artifacts and reproduces the result?

- If Nothing fails, is host-only execution the default until a physical target passes admission, and what evidence must a replacement target provide?

6. **Readiness verdict**

VERDICT: NOT READY

The proposal has a strong strategic core and mostly accurate source analysis, but its central exception is not yet executable as written. The circular admission rule and undefined display-policy ownership are blocking; the unnamed vendor candidate, incomplete containment model, unenforced Tier 3 contract, governance ambiguity, taxonomy, supersession, and provenance gaps are material. Accepting it now could authorize either an impossible gate or a privileged vendor path without a defensible boundary.

### Orchestrator verification notes (round 1)

Spot-checks performed by the orchestrating session against the repository, independent of the reviewer:

- **File links in the review body frequently use incorrect filenames** (e.g. `0039-kernel-strategy-for-expose-os.research.md`, `0089-native-versus-compatibility-codecs-and-hals.research.md`, `0122-d6-transition-and-bring-up-plan.plan.md`, `0133-display-hal-static-analysis-and-device-bootstrap.plan.md`). The real files are `0039-kernel-foundation-rationale.research.md`, `0089-android-compat-fallback-boundaries.research.md`, `0122-nothing-phone-4a-pro-initial-stock-findings.research.md`, `0133-vendor-hal-and-learning-the-dance.explainer.md`, etc. However, the quoted content, section names, and substance were checked against the real documents and match; the errors are in the link slugs, not the claims.
- Circularity claim (blocking concern 1): LLP 0137's admission test item 5 does textually require both implementations to "pass a shared conformance suite" as a precondition for the island being "built"; the dated closure separately requires conformance "already satisfied and measured." Confirmed circular as written. ✔
- `src/phase0/nothing-builtin-init/expose-init.c` (module loader around line 2635): failures are logged and counted, `-1` returned, multi-pass loading continues; no fail-closed abort path. ✔
- `scripts/build-nothing-phone-source-kernel-boot-probe.sh:312`: `DISABLE_MODULE_SIG_PROTECT="${DISABLE_MODULE_SIG_PROTECT:-1}"` — defaults to disabling module-signature protection. ✔
- LLP 0114 M5 (line ~531): `bootimg-stockcert-001` satisfied M5 "without disabling protected module signing." ✔
- LLP 0059 defines a **Basic** support tier (line 320) that LLP 0137's eligibility table omits. ✔
- LLP 0016 is `Status: Active`; LLP 0120 is `Status: Draft`. The claim that 0137/0138 treat a Draft document (0120) as fixed and authoritative is correct. ✔
- `docs/d6-fleet/runs/20260504T112424Z-n-silver-gralloc-qos-composer-static.md` exists and its Static Findings support the composer-as-Binder-front-end characterization. ✔
- LLP 0118 §"Artifact provenance rules" (lines ~182–214) confirms the stricter local-evidence-bundle rules for tainted analysis that concern 9 says LLP 0137's phrasing weakens. ✔

No decisive factual claim in the review was found to be incorrect; the incorrect link slugs are noted above and do not change any concern's validity.


## Round 2 — 2026-07-20

- **Family:** OpenAI (Codex)
- **Provider/runtime:** OpenAI Codex CLI v0.144.6 (`codex exec`), model `gpt-5.6-sol`, reasoning effort `ultra`, sandbox `read-only`, approval `never`, session id `019f82e3-36a7-75d2-8508-9f62bd54cd0e` (fresh session, not resumed from round 1)
- **Date:** 2026-07-20
- **Revision under review:** `llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md` r2 (Revised 2026-07-20, revision history entry "2026-07-20 (r2)")
- **Redaction:** none — read-only CLI against the local repository, per explicit human invocation of `/llp-super-refine`
- **Method:** same brief as round 1 plus an explicit independence rule forbidding reading `llp/reviews/0137-*`; the reviewer states it did not inspect prior artifacts. Not shown the round-2 Fable review.

### Verbatim review

1. **Overall assessment**

The core architectural idea is good: separate Expose’s product architecture from a temporary device-enablement substrate, keep policy above an Expose-owned boundary, constrain proprietary dependencies, and impose a credible stop date on the Nothing lane. A bounded compatibility experiment followed by a default host-first pivot is more honest than either pretending the current stock-KMI path is mainline or allowing reverse-engineering to remain schedule-driving indefinitely.

The current document is nevertheless not ready for acceptance. Its strongest provisions—fail-closed Tier 3 loading, staged island gates, conformance, isolation, and automatic pivot—are undermined by missing operational prerequisites. There is no identified vendor capsule, no enforceable operation-level DRM boundary, no defined display conformance contract, and no owner or dated deliverable for several tasks LLP 0137 expressly delegates to LLP 0138. Current evidence also contradicts the naïve version of the preferred one-shot handoff.

Most historical claims were verified and are accurate: the mainline direction in LLPs 0002/0016, LLP 0039’s warning about proprietary out-of-tree modules, LLP 0059’s rejection of unified GKI, the Nothing hardware findings in LLP 0122, LLP 0133’s unopened HAL triggers, LLP 0136’s unpassed fallback-decision gate, and the display evidence. The implementation-gap paragraph is also accurate. A few governance and status characterizations need correction. I did not inspect any prior `llp/reviews/0137-*` artifact.

2. **Strengths**

- The document tells the truth about the present substrate. It correctly distinguishes mainline as the destination from the Android-common/GKI kernel, stock-KMI modules, firmware, and HAL-derived knowledge actually being used today (LLP 0137 §§“Context,” “Mainline is the destination, not a prerequisite for every bootstrap image”; LLP 0002 §“Kernel: Linux”; LLP 0016 §“Current project direction”; LLP 0039 §“Out-of-tree proprietary kernel modules are a bad fit”).

- Its treatment of prior evidence is unusually disciplined. It explicitly acknowledges that neither LLP 0133’s reopening triggers nor LLP 0136’s conjunctive fallback-decision gate has fired, and owns the substitution of a calendar and opportunity-cost judgment (LLP 0137 §“Context”; LLP 0133 §“Why we don’t just run the vendor HAL”; LLP 0136 §“Decision gates that improve the odds”).

- The product/substrate distinction is strong. Explicit backend selection, prevention of Android type leakage, real non-vendor implementations, and keeping application and lifecycle policy Expose-owned are consistent with LLP 0004 and LLP 0089 (LLP 0137 §§“Terminology,” “Interface and isolation contract,” “Policy that must remain Expose-owned,” “Product development must remain substrate-independent”; LLP 0089 §§“What must stay native,” “Recommended boundary”).

- The staged Gate A/B/C model is materially better than a single circular admission test. It separates reconnaissance, device execution, and creditable success, and demands dependency closure, negative isolation tests, conformance, and resource measurement (LLP 0137 §“Vendor-island admission gates”).

- The display summary is well supported. LLP 0122 and `docs/nothing-phone-4a-pro-display-path-decision.md` confirm that stock-compatible KMI exposes the correct RM69260 DRM/KMS surface, fbcon-related configuration broke module compatibility, atomic operations are accepted, and sustained visible scanout remains blocked below generic KMS (LLP 0137 §“Context”; LLP 0122 §§“D1a Display Module Inventory Snapshot,” “D1b Display Module Closure Probe Snapshot,” “D3 DRM/KMS Renderer Snapshot”; display decision §§“Decision,” “Console Substrate”).

- The pivot is explicit and difficult to evade casually. LLP 0137 records that outcome 3 is expected, makes host execution immediate, and requires a superseding Decision to move the gate (LLP 0137 §“Dated closure and pivot gate”; LLP 0138 §§“Work-in-progress limit,” “Workstream C: Build a host-runnable product slice”).

- The provenance and shipping rules correctly preserve LLP 0118’s distinction between proprietary artifacts, tainted analysis, clean protocol findings, and independent implementation (LLP 0137 §“Replacement and shipping rules”; LLP 0118 §3.5 “Artifact provenance rules”).

3. **Concerns**

- **Material — The document’s type and normative scope do not match.** LLP 0137 §“Scope and document type” calls this a one-device, one-spike Decision, but §§“Permitted substrate tiers,” “Interface and isolation contract,” and “Replacement and shipping rules” establish reusable rules for Community, Basic, Supported, and Reference devices and for “every admitted island.” LLP 0059 §“Per-Subsystem Compat Bridge Architecture” says this architecture warrants its own RFC and implementation plan. LLP 0001 §§“Summary” and “Applicability to other LLP types” likewise distinguish implementation designs from Decisions that generally record existing knowledge.

  **Resolution criterion:** either split the work into a standing bootstrap-substrate RFC plus a short Nothing-specific Decision/timebox, or remove every cross-device and standing-platform norm from 0137 and bind its rules solely to the named Nothing experiment. The former is preferable.

- **Blocking — The Tier 3 contract is mandatory in prose but optional in execution.** LLP 0137 §“Stock-KMI kernel-module contract” says every Tier 3 device requires an exact allowlist and fail-closed identity verification, then admits that the current path violates those requirements and makes remediation only a precondition for recording D6. The implementation claims are correct: [expose-init.c](/Users/ccheever/projects/expose/src/phase0/nothing-builtin-init/expose-init.c:2635) counts module failures and continues; [the initramfs builder](/Users/ccheever/projects/expose/scripts/build-nothing-phone-builtin-initramfs-boot-probe.sh:973) warns and skips missing dependencies; and [the source-kernel builder](/Users/ccheever/projects/expose/scripts/build-nothing-phone-source-kernel-boot-probe.sh:312) defaults to disabling signature protection. LLP 0138 §§“Activation, ownership, and capacity” and “Workstream B” do not assign the owner and date that LLP 0137 explicitly requires. Worse, LLP 0138 permits native-only D6 and continued Tier 3 work when 0137 is not activated. The current 170-module closure is also a combined display/touch/GPU set containing unrelated surfaces such as fingerprint support, not yet a necessity-audited display closure (LLP 0122 §“D1a Display Module Inventory Snapshot”).

  **Resolution criterion:** make the Tier 3 contract unconditional for any D6 candidate using stock-KMI modules, regardless of which LLP activation combination applies. Assign an accountable owner and date in LLP 0138; produce a necessity-audited module graph and coherent boot/vendor-boot/DTBO/module/firmware tuple; and add executable negative tests for identity mismatch, missing dependency, load failure, and signature-policy failure. If non-credit diagnostic runs may continue before then, define that narrow, expiring lab exception explicitly.

- **Blocking — No feasible candidate capsule has been identified, and current evidence undercuts the obvious candidate.** Gate A requires an exact executable, wrapper, or library entry point and its full service/property/ELF/`dlopen`/IPC/device closure, while LLP 0137 §“Open questions” leaves precisely that object unknown. LLP 0133 §“Why we don’t just run the vendor HAL” and LLP 0118 §7.2 explain why the HAL is normally an Android-shaped system rather than one binary. The repository’s composer static review classifies `vendor.qti.hardware.display.composer-service` as a Binder front end above SDM/HWC and closes it as an immediate probe absent a concrete lower payload (`docs/d6-fleet/runs/20260504T112424Z-n-silver-gralloc-qos-composer-static.md` §§“Static Findings,” “Decision”). That does not substantiate the claim in §“Options considered” that the five-day branch presently has positive expected value.

  Current handoff evidence is also adverse. The display decision records that state persists while the committing process retains the same DRM fd, but connector/CRTC/plane state releases and RM engines turn off after that fd closes (display decision §“Decision,” Clear 105, idle-PC 121, and mode-transition 122 updates). No tested DRM-fd transfer, lease handoff, or equivalent mechanism exists.

  **Resolution criterion:** before acceptance, either attach a Gate A-quality candidate capsule with a concrete lower effect and dependency closure, or redefine the branch as reconnaissance with an automatic immediate pivot if no capsule is found by a fixed early date. Present one-shot handoff as a hypothesis, not a preferred evidence-backed design, until a preflight proves live-fd or equivalent authority transfer, vendor exit, preserved frame progress, and subsequent native page flips.

- **Blocking — The brokerless minimum profile cannot enforce the authority matrix.** LLP 0137 §“Interface and isolation contract” requires enforcement of declared ioctl families and reserves modes, composition, timing, and normally steady-state commits to Expose. Yet §“Minimum enforcement profile” allows the first island to use device-node controls and seccomp without an ioctl broker. Once `DRM_IOCTL_MODE_ATOMIC` is admitted, those controls cannot validate the nested object/property graph referenced through userspace pointers. A DRM lease can limit objects, but not all policy operations on those objects. I found no repository implementation demonstrating the promised sandbox or equivalent operation-level enforcement.

  **Resolution criterion:** require an operation-mediating DRM/buffer broker for every Gate B/C-creditable display run. It must enforce object/property/operation allowlists and include negative tests for forbidden modes, timing, composition, unrelated properties, undeclared sysfs paths, and device access. A brokerless execution may count only as non-credit reconnaissance.

- **Material — The conformance requirement has neither content nor an owner.** Gate A requires fixtures and Gate C requires both implementations to pass, but LLP 0137 §“Open questions” admits the suite and owner are unknown. LLP 0138 §“Portability contract” covers scene/input/semantic fixtures, not panel initialization, handoff, buffer and fence ownership, crash phases, or recovery. LLP 0137 correctly says private panel mechanics do not need a fake host implementation, but it never identifies the observable behavior that must be common.

  **Resolution criterion:** define and assign ownership for two complementary suites: a shared host/`vkms` behavioral contract covering initialization state, idempotence, buffer/fence ownership, timeouts, unsupported-backend behavior, crash recovery, and repeated handoff; and a physical-device acceptance suite covering panel progress, visible output, authority boundaries, and post-handoff native page flips. Add dated completion before Gate B or C, as appropriate.

- **Material — Gate C is ambiguous about the rest of D6.** LLP 0137 calls Gate C “authorization to count D6 success” and outcome 2 repeats its island conditions. Its LLP 0120 reconciliation then explains “D6’s letter” using only the Expose-built kernel, Expose PID 1, and absence of stock `/init`. LLP 0120 §§“Required” and “Interactive Text Input Contract” require substantially more: built-in visible text, physical-keyboard echo, command execution, persistence through reboot and physical power cycle, documented recovery, same-device evidence, and non-operator reproduction. LLP 0134 §“Summary” explicitly says lane management cannot split or weaken that contract.

  **Resolution criterion:** state that Gate C is necessary but not sufficient. Outcome 2 must satisfy every item in the pinned LLP 0120 §“Required” and §“Interactive Text Input Contract” on one device, plus Gates A–C. Non-operator reproduction must also have a lawful artifact-acquisition path.

- **Material — The Reference posture is internally contradictory.** The tier table says Tier 4 is outside the Reference ceiling, and outcome 2 says island-backed D6 does not satisfy LLP 0089’s Reference posture. Yet §§“Display authority matrix” and “Relationship to existing LLPs” call the island a bounded exception to that same Reference posture.

  **Resolution criterion:** say the spike is a bootstrap/research exception to LLP 0089’s broader recommendation that display remain native, while leaving Reference eligibility unchanged. If an actual Reference-tier exception is intended, the tier table and promotion criteria must be redesigned explicitly.

- **Material — Gate B records legal uncertainty instead of resolving it.** Gate B requires provenance and redistribution implications to be “recorded,” while §“Open questions” still asks whether extraction and execution are permissible and how another operator can lawfully reproduce the result. LLP 0118’s provenance taxonomy does not itself establish extraction, execution, or license rights.

  **Resolution criterion:** require an affirmative, owner-signed execution-rights determination before Gate B. It must identify the lawful artifact source, any device/firmware-license constraints, and either a lawful reproduction path or an explicit single-operator limitation. Recording unresolved uncertainty must not authorize execution.

- **Material — LLP 0138 does not yet make the schedule executable.** It supplies high-level ownership and a three-experiment/two-session budget, but no technical owner or latest-start date for capsule reconnaissance, sandboxing, the adapter, conformance, rights review, Gate B, or Gate C. At most 24 calendar days remain after the latest acceptance date, while the same plan also carries Stage0 hardening, CI, the host slice, Hermes/Fabric work, state repair, licensing cleanup, and another Accepted product-channel Decision (LLP 0138 §§“Activation, ownership, and capacity,” “Workstream A,” “Schedule,” “Success criteria”). Its outcome table also allows “Plan superseded” without explicitly preserving LLP 0137 outcome 3’s unconditional host pivot.

  **Resolution criterion:** add a capacity/person-day table, technical owners, Gate A/B/C latest-start dates, and a shedding order. Gate A failure must automatically turn the island slot into reconnaissance or native work without D6 credit. State that every non-success LLP 0120 label still triggers LLP 0137 outcome 3 unless a separate Decision explicitly supersedes it.

- **Material — Acceptance would temporarily leave conflicting sources of truth.** The activation matrix says an Accepted 0137 governs tier declarations even without 0138, but §“Outcome reconciliation” delays changes to LLPs 0002, 0016, and 0059 until August 19. LLP 0016 is Active and still names Nothing as the primary bring-up and shipping target; LLP 0059 describes compatibility as an unadopted future architecture requiring its own RFC.

  **Resolution criterion:** acceptance must atomically add dated authority notes to LLPs 0002, 0016, and 0059 identifying exactly what 0137 changes during the window. The August 19 update should then record the final outcome. Use one unioned close-out checklist across LLPs 0137 and 0138, including LLPs 0091 and 0117.

- **Minor — Several process statements should be made exact.** LLP 0001 does not literally “exempt” Decisions; it says they generally do not need formal review. LLP 0002 is Draft, not an “Accepted-direction RFC”; the direction is more accurately a current working direction coordinated by Active LLP 0016. LLP 0136 has an earlier disjunctive D3 work gate and a later conjunctive fallback-decision gate; 0137 should name the latter. Finally, an “exact revision” of Draft LLP 0120 is not immutable when identified only by its `Revised` date.

  **Resolution criterion:** correct those descriptions, move 0137 to `Review` while formal review is underway, and pin LLP 0120 by Git blob/commit plus the relevant section-content hash if it is not accepted atomically.

4. **Suggestions**

- Make the required DRM broker double as a trace oracle: expose a virtualized endpoint, validate a predeclared operation graph, record every attempted property/fence transition, and emit a declarative replay recipe for Expose-owned code. This combines containment, evidence collection, and native migration.

- Introduce monotonic privilege decay as a measured outcome: reconnaissance process → brokered resident island → transferred live fd or bounded lease → vendor exit → native replay. Record the lowest-privilege stage actually achieved instead of treating “island success” as binary.

- Generate enforcement from one machine-readable capsule manifest containing ELF and `dlopen` closure, hashes, properties/services, devices, ioctl operations, resource budgets, rights classification, and exit criteria. CI should reject divergence between the manifest, sandbox, package, and evidence bundle.

- Rename substrate “tiers” to “classes” or “substrate levels.” The repository already uses tiers for device support and camera capability, and LLP 0120 deliberately renamed an earlier milestone to avoid this collision.

- Pre-register the spike’s value-of-information: state which observation would choose resident compatibility, native replay, or immediate pivot. That would make the five-day budget an evidence purchase rather than merely elapsed effort.

5. **Open questions**

- What exact executable or callable library entry point is the capsule, and what concrete lower RM69260 payload is it expected to generate?

- Does that entry point fit the one-executable/no-service-manager boundary, or is the dependency closure already evidence that this approach requires an Android-shaped runtime?

- Is the missing frame-progress state reachable from normal userspace, or controlled by TrustZone, the hypervisor, hardware-fence infrastructure, or another component the island cannot reproduce?

- Can a live DRM fd, bounded lease, framebuffer, dma-buf, and fence set be transferred without destroying the vendor-established state? What native commit proves handoff?

- What precise observable display-backend contract can both host/`vkms` and physical implementations satisfy, and who owns it?

- What is the smallest necessity-audited stock-KMI module closure, and who owns its update and security response?

- Are extraction, execution, and non-operator reproduction permitted for every required proprietary artifact?

- Who owns each Gate A/B/C deliverable, and what work is dropped if those gates miss their latest-start dates?

- If only a resident island works, is its security, maintenance, power, and update cost still worth keeping Nothing on any product path?

- Which mainline-friendly target is actually accessible by August 26 if the anticipated pivot occurs?

6. **Readiness verdict**

VERDICT: NOT READY

The proposal has a strong strategic core and largely accurate factual grounding, but unresolved safety, feasibility, coherence, and execution concerns remain. In particular, the current Tier 3 path violates its proposed contract without an assigned remediation plan; no viable vendor capsule or handoff has been demonstrated; the brokerless profile cannot enforce the stated DRM authority boundary; and conformance, rights, and Gate ownership remain undefined. Retyping or splitting the standing architecture, making Tier 3 hardening unconditional, requiring the broker, and turning LLP 0138 into a dated owner-level execution plan would put the proposal on a credible path to readiness.

### Orchestrator verification notes (round 2)

Spot-checks by the orchestrating session:

- LLP 0120 contains `### Required` (line 37) and `### Interactive Text Input Contract` (line 53); the concern that Gate C / outcome 2 quotes only the kernel/PID-1/no-stock-init "letter" while 0120 requires much more is confirmed against 0120's actual contract. ✔
- LLP 0136 line 271 records the earlier **disjunctive** D3 work gate ("gated on one of three things landing"), distinct from the later conjunctive fallback-decision gate at its gate table — the minor concern about naming the correct gate is confirmed. ✔
- LLP 0122's D1a module inventory includes non-display surfaces (e.g. `goodix_fp` fingerprint), supporting the claim that the 170-module closure is a combined, not necessity-audited display, set. ✔
- The code claims (expose-init.c continue-on-failure, initramfs warn-and-skip, `DISABLE_MODULE_SIG_PROTECT` default 1) were already verified in earlier rounds and remain true. ✔
- Display-evidence claims about DRM state releasing after the committing fd closes (runs 105/121/122) match LLP 0120's run records (e.g. run 121: "after the DRM fd closed connector/CRTC/plane state released"). ✔
- LLP 0134's characterization ("lane management cannot split or weaken that contract") is a paraphrase; 0134 line 980 requires that D6 evidence "meets the LLP 0120 contract" with sacrificial-lane evidence only supporting, and both 0137/0138 already state "no cross-device composition." Substantially confirmed. ✔
- The composer static run record (`20260504T112424Z-n-silver-gralloc-qos-composer-static.md`) does classify the composer service as a Binder front end and closes it as an immediate probe absent a concrete lower payload — the adverse-evidence claim about the obvious capsule candidate is confirmed. ✔

No decisive factual claim in the round-2 review was found to be incorrect.


## Round 3 — 2026-07-20

- **Family:** OpenAI (Codex)
- **Provider/runtime:** OpenAI Codex CLI v0.144.6 (`codex exec`), model `gpt-5.6-sol`, reasoning effort `ultra`, sandbox `read-only`, approval `never`, session id `019f82f5-09d4-7841-a774-b5bdcdac789b` (fresh session)
- **Date:** 2026-07-20
- **Revision under review:** `llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md` r3 (Revised 2026-07-20, revision history entry "2026-07-20 (r3)")
- **Redaction:** none — read-only CLI against the local repository, per explicit human invocation of `/llp-super-refine`
- **Method:** same brief as prior rounds plus the independence rule forbidding `llp/reviews/0137-*`; the reviewer states it did not consult prior artifacts. Not shown the round-3 Fable review.

### Verbatim review

1. **Overall assessment**

The proposal’s central idea is sound: Expose should distinguish its long-term platform architecture from the substrate temporarily needed to bootstrap hostile phone hardware. A mainline-oriented kernel and Expose-owned userland can remain the destination while a specific device uses GKI, pinned stock-KMI modules, or one narrowly contained vendor component. Making that exception explicit is much better than either pretending the dependencies do not exist or silently allowing Android conventions to define the platform.

LLP 0137 also gets most of its source-document characterization right. LLPs 0002, 0016, 0039, 0059, 0089, and 0091 support the stated mainline/native direction; LLP 0120 does not prohibit vendor userspace, so a compliant island can literally meet its D6 definition; LLPs 0122 and the display-path decision support the stock-KMI and RM69260 evidence; and the document candidly acknowledges that neither LLP 0133’s reopening triggers nor LLP 0136’s conjunctive fallback gate has fired.

However, r3 is not yet a good executable plan. It combines an architectural proposal, security specification, conformance standard, experiment plan, and cross-document state machine. Several load-bearing rules are consequently contradictory or technically wrong. Most seriously, the Tier 3 fail-closed condition does not bind every activation state it claims to cover. The DRM broker permits an apparent direct-fd bypass, the physical display suite contains an invalid mandatory counter and cannot accommodate the permitted resident-island fallback, the bus-side disproof is logically backwards, and the August terminal states do not compose coherently with LLP 0138.

I would preserve the architectural thesis and most of the admission gates, but substantially revise and probably split the document before accepting it. This assessment is based on the complete r3 document and the requested governing material; I did not consult any prior `llp/reviews/0137-*` artifact.

2. **Strengths**

- The product/substrate distinction is clear and strategically correct. “Mainline is the destination, not a prerequisite for every bootstrap image” preserves LLP 0002’s Linux and Expose-owned layer model and LLP 0016’s mainline foundation without confusing a development kernel with the product API (§Mainline is the destination; LLP 0002 §Layer model and §Kernel: Linux; LLP 0016 §Kernel foundation).

- The treatment of earlier strategy documents is accurate and unusually candid. LLP 0137 correctly makes stock-KMI modules an explicit exception to LLP 0039, does not revive LLP 0059’s rejected unified-GKI strategy, labels the display island as a departure from LLP 0089 rather than pretending it was already authorized, and conditionally changes—not disproves—LLP 0091’s Qualcomm-first scheduling recommendation (§Relationship to existing LLPs; LLP 0039 §Out-of-tree proprietary kernel modules are a bad fit; LLP 0059 §Kernel strategy; LLP 0089 §What should not be compat-owned and §Recommended boundary; LLP 0091 §Recommended Attack Order).

- The distinction between architectural entanglement and security exposure is excellent. Recognizing that Tier 3 kernel code can be more dangerous than a tightly bounded Tier 4 process prevents the tier number from becoming a false security ranking (§Permitted substrate tiers).

- The current Tier 3 implementation assessment is factually grounded. LLP 0122 documents the 170-module combined closure, inclusion of unrelated functionality such as fingerprint support, the 166/170 fbcon result, and the 170/170 stock-KMI result (LLP 0122 §§D1a–D1b). The current loader does aggregate failures without aborting in [expose-init.c](/Users/ccheever/projects/expose/src/phase0/nothing-builtin-init/expose-init.c:2635), and the builder warns and skips missing dependency entries in [build-nothing-phone-builtin-initramfs-boot-probe.sh](/Users/ccheever/projects/expose/scripts/build-nothing-phone-builtin-initramfs-boot-probe.sh:941). LLP 0137 is right to deny D6 credit until this is hardened (§Stock-KMI kernel-module contract).

- The vendor-island gates are strong. Requiring a named candidate capsule and lower payload, a defined Expose interface, a real non-vendor implementation, fixtures, explicit resource and person-day budgets, artifact digests, rights review, and negative enforcement tests prevents “run enough Android until it works” from becoming an architecture (§Vendor-island admission gates).

- The policy boundary is good. Composition, modes, refresh policy, app timing, input, application lifecycle, package policy, identity, and trust remain Expose-owned; Android system services and a general Android runtime are expressly excluded (§Display authority matrix; §Policy that must remain Expose-owned; LLP 0089 §§What must stay native and What should not be compat-owned).

- The D6 bar is not diluted. The document carries forward visible built-in text, real keyboard echo, command execution, persistence, recovery, same-device evidence, and non-operator reproduction rather than calling a dark-screen HAL experiment success (§Vendor-island admission gates, Gate C; LLP 0120 §Required and §Interactive Text Input Contract).

- The provenance and physical-device safety posture is substantially correct. It separates proprietary runtime artifacts from tainted analysis and clean implementation, and imports LLP 0134’s serial, recovery, attended-operation, destructive-write, and stop-condition rules (§Replacement and shipping rules; LLP 0118 §3.5; LLP 0134 §§Claim Rules, Common Safety Rules, Destructive Write Policy, and Stop Conditions).

- The document is honest about opportunity cost. It says the prior triggers did not fire, assumes outcome 3 is the likely result, preserves host progress, and does not present an unlikely five-day island success as equally probable (§Context; §Dated closure and pivot gate; LLP 0133 §Why we don’t just run the vendor HAL; LLP 0136 §Decision gates that improve the odds).

3. **Concerns**

1. **Blocking — Tier 3 safety does not actually bind every activation state.**

   **Evidence:** LLP 0137 says its Tier 3 hardening is unconditional “under every activation combination” (§Stock-KMI kernel-module contract). But its activation matrix includes `0137 Not accepted / 0138 Accepted`, where LLP 0138 governs. LLP 0138 expressly permits native work using Tier 3 stock-KMI modules while LLP 0137 is non-operative (§Activation, ownership, and capacity; §Governing documents and precedence), yet LLP 0138 does not independently adopt the manifest, identity, fail-closed loading, signature-policy, or negative-test requirements. An unaccepted document cannot bind that path. Thus an LLP 0138-only native D6 can receive credit using the loader LLP 0137 itself correctly identifies as fail-open.

   The contract is also incomplete about what “stock-build identity” means and what an abort must do. Current list-open and module-load failures ultimately allow execution to continue, and stale `modules.dep` edges are skipped. The document does not specify whether failure stops all subsequent modules and vendor code, how evidence survives, or whether the device returns automatically to recovery or bootloader.

   **Resolution criterion:** LLP 0138 must either independently incorporate the complete Tier 3 precondition or prohibit Tier 3 D6 credit whenever LLP 0137 is not accepted. Define an exact pre-load identity tuple—including kernel source/config/compiler/KMI, slot and boot-chain identity, relevant partition or vbmeta identity, module and firmware hashes, and load order—and a safe terminal path: no further module or vendor execution, durable failure evidence, then bounded recovery. Exercise that path with malformed/missing manifests, wrong-slot artifacts, stale dependencies, load failures, read failures, signature-policy failures, and evidence-write failures before any D6 credit.

2. **Material — the DRM broker’s no-bypass topology is unspecified and conflicts with the authority matrix.**

   **Evidence:** LLP 0137 correctly observes that seccomp and device-node filtering cannot validate the nested object/property graph behind an atomic DRM ioctl and that a lease restricts objects, not operations (§Interface and isolation contract, Enforcement). But the authority matrix allows Expose to grant “a bounded DRM lease to the island.” If the opaque process receives the real DRM or lease fd, it can issue operations on those objects without passing through a userspace broker. It could also receive such an fd by inheritance or `SCM_RIGHTS`.

   This is not merely theoretical: Linux DRM leases confer control over leased objects rather than an operation/property allowlist; seccomp sees syscall metadata and raw arguments but cannot dereference the pointed-to atomic graph; and cgroup v2 device filtering requires the corresponding BPF device hook. ([Linux DRM UAPI documentation](https://docs.kernel.org/gpu/drm-uapi.html), [Linux seccomp documentation](https://docs.kernel.org/userspace-api/seccomp_filter.html), [Linux cgroup v2 documentation](https://docs.kernel.org/admin-guide/cgroup-v2.html).)

   **Resolution criterion:** Specify that the broker exclusively owns every real DRM primary or lease fd. The island may receive only typed RPC or a synthetic/virtualized endpoint. Direct open, inherited fds, fd passing, undeclared ioctls, forbidden object/property combinations, forbidden modes, and broker death must all fail closed. Gate A must verify the required namespace, seccomp, cgroup-BPF, DRM, and fd-control capabilities on the actual GKI. If the candidate capsule cannot operate without a real DRM fd, record that as a no-credit disproof rather than weakening the boundary.

3. **Material — the mandatory physical acceptance suite is technically unsound and internally incompatible with an allowed backend.**

   **Evidence:** LLP 0137 requires `num_bl_frames` to become and remain nonzero, engines to remain on, and post-handoff native page flips (§Conformance suites). LLP 0120’s later source decode establishes that `num_bl_frames` is a command-backlight interpolation frame count, not a retired-frame or scanout counter (§D3, “static SDE counter/readout closure”). A valid backend that does not invoke backlight interpolation may therefore leave it at zero. Likewise, continuously-on engine state is a useful current diagnostic, but the corpus does not establish it as a universal invariant under runtime power management or self-refresh.

   There is also an internal contradiction: LLP 0137 allows a resident island if the spike disproves native steady-state commits (§Display authority matrix and the one-shot handoff discussion), but every Gate C path ostensibly requires post-handoff native page flips. A resident backend can never satisfy that test.

   **Resolution criterion:** Replace the universal checklist with backend-specific suites. A handoff backend must show sustained physical output and repeated native flips after island exit. A resident backend must show repeated broker-mediated flattened-buffer updates while the island remains confined to its approved operations. Both should require durable physical evidence, path-appropriate retire/fence/vblank or frame progression, absence of underruns/errors, and tested crash recovery. Use `num_bl_frames` only in a test that deliberately commands backlight interpolation; treat engine state as path-specific diagnostic evidence.

4. **Material — the proposed bus-side disproof is logically backwards.**

   **Evidence:** LLP 0137 says that “frames reach the panel, panel stays dark” would disprove the island hypothesis (§Dated closure and pivot gate). LLP 0133 says bus-side observation removes ambiguity below the kernel but cannot reveal state inside the phone (§Bus-side observation), and LLP 0136 treats bus-side evidence as one input to a later conjunctive decision gate, not a dispositive test (§D6-blockers; §Decision gates that improve the odds). More importantly, LLP 0137’s own authority matrix assigns panel initialization, power, backlight sequencing, and private panel-feature policy to the island. Pixel traffic reaching a dark panel could localize the problem toward precisely those island-owned operations.

   **Resolution criterion:** Replace the binary claim with a preregistered stock-versus-Expose observation matrix covering DSI commands and video bursts, reset state, rails, backlight, timing, and any secure/hypervisor boundary. State which result raises or lowers each hypothesis. No single bus observation should be called dispositive unless it proves the missing operation is outside both userspace and the proposed vendor mechanism.

5. **Material — LLPs 0137 and 0138 do not define one coherent terminal state machine.**

   **Evidence:** LLP 0137 promises exactly one of three outcomes on August 19 and says Nothing remains schedule-driving only through that date (§Summary; §Dated closure). Its near-miss clause creates an additional provisional state lasting until August 26. LLP 0138 has no matching state and says a partial result is not substrate success (§Terminal outcome).

   Additional contradictions remain:

   - LLP 0137 says dual acceptance scopes the August 19 gate, but its `0137 Accepted / 0138 Not accepted` row independently binds that gate.
   - It has no row for acceptance after July 27 or for both documents becoming accepted too late to provide the promised runway.
   - LLP 0138 says that without dual acceptance only D6 achieved or plan superseded is eligible, then its table permits hard-walled and partial-demo outcomes in native-only mode (§Terminal outcome).
   - LLP 0138 calls Draft LLP 0120 authoritative but does not pin its revision in the accepted-alone path (§Governing documents and precedence).

   **Resolution criterion:** Put one exhaustive state table in both documents, covering acceptance timestamps, operative documents, permitted substrates, exact LLP 0120 disposition, LLP 0137 outcome, host scheduling status, close-out date, and resulting document status. Either remove the near-miss extension or formalize it in both documents while making host execution schedule-driving on August 19 regardless. Pin the exact LLP 0120 revision in every accepted activation path.

6. **Material — cross-document authority and close-out are incomplete.**

   **Evidence:** LLP 0137 explicitly replaces Active LLP 0133’s trigger posture even though none of its triggers fired (§Context; LLP 0133 §Why we don’t just run the vendor HAL). Yet the acceptance-time authority notes cover only LLPs 0002, 0016, and 0059, and the outcome reconciliation list omits LLP 0133 (§Dated closure; §Outcome reconciliation). An Accepted LLP 0137 could therefore coexist with an Active direct contradiction.

   Outcome 2 also says Nothing becomes bootstrap-only and is not launch hardware, while LLP 0016 calls it the primary bring-up and shipping target (§Dated closure; LLP 0016 §Target hardware). LLP 0137 says outcomes 1 and 2 need only “clarifying notes”; outcome 2 is a substantive reversal. Finally, LLP 0137 does not define its own status after a missed acceptance deadline or after August 19 and permits later vendor execution under “whatever outcome record” exists, without establishing that record’s authority (§Dated closure; LLP 0000 §Living documents).

   **Resolution criterion:** Atomically add an explicit supersession/authority note to LLP 0133 when accepting LLP 0137. Outcome 2 must substantively amend or supersede LLP 0016’s shipping-target statement; outcome 1 must state whether shipping candidacy survives. Define LLP 0137’s status after late/non-acceptance and after each terminal outcome. No informal outcome record should extend vendor execution—only an Accepted successor authority may do that.

7. **Material — the advertised five-person-day spike excludes substantial unbudgeted critical-path work.**

   **Evidence:** Before Gate A, the project must identify a viable capsule and lower payload, close its dependency graph, define an interface, implement a host backend, and write conformance fixtures. Tier 3 hardening must land by August 5. Before device execution it also needs a no-bypass broker. LLP 0137 says the five-person-day cap covers only post-Gate-A integration and that prerequisites are “budgeted separately” under LLP 0138 (§Vendor-island admission gates; §Dated closure). LLP 0138 assigns neither named person-day ceilings nor explicit experiment capacity to those prerequisite tasks (§Workstream A; §Schedule). A calendar conversion date is not a labor budget.

   **Resolution criterion:** Add named owners, estimates, person-day ceilings, dependencies, experiment-slot accounting, and schedule priority for capsule reconnaissance, interface work, host implementation, fixtures, Tier 3 hardening, broker implementation, and device execution. State whether the broker is inside the five-day cap. Present the complete cost, not only the final integration slice; if it cannot fit the remaining capacity, Gate A should fail without borrowing from the protected host workstream.

8. **Material — the device-posture taxonomy is contradictory, and success lacks a dated technical gate beyond D6.**

   **Evidence:** LLP 0059 treats Reference as the highest experience/maintenance tier and Supported as lower (§Device Compatibility Tiers). LLP 0104 says Supported/commercial is stricter than Reference (§Definitions). LLP 0137 assigns separate Supported and Reference ceilings but does not resolve their ordering, intersection, or relationship to LLP 0104 (§Permitted substrate tiers).

   D6 is also explicitly pre-Bar-A: LLP 0120 excludes GPU, touch, Wi-Fi, telephony, power, and other daily-driver requirements (§Explicit non-goals), while LLP 0104 Bar A requires touch, GPU/compositor, Wi-Fi, and normal-development persistence. LLP 0091 then identifies modem/VoLTE, power, and camera as existential phone gates. Outcome 1 merely keeps Nothing as the primary bootstrap device and continues managing exceptions, with no next dated technical stop gate. LLP 0138’s product-posture Decision addresses audience and support organization, but does not itself close these hardware feasibility bars (§Workstream F).

   **Resolution criterion:** Replace the ambiguous ladder with orthogonal axes: substrate entanglement, product maturity, and support/commercial commitment; a device carrying multiple labels must satisfy their intersection. Add LLP 0104 to the explicit reconciliation set. State that outcomes 1 and 2 remain pre-Bar-A, and require a dated successor Decision for Bar A, Bar B, and minimum Bar C—including modem, power, and camera stop conditions—before Nothing remains product-schedule-driving.

9. **Material — the document’s type and normative scope do not match its content.**

   **Evidence:** LLP 0000 defines an RFC as a proposed design, a Spec as normative requirements, a Decision as a settled choice, and a Plan as execution and timing (§Types and statuses). LLP 0137 is an unsettled Draft asking the owner to accept a new architecture, contains extensive must/must-not security contracts, and embeds a dated implementation plan. Its claimed scope is one device and one window, yet its tier table, “every Tier 3 device” language, and replacement/shipping rules read as general architecture (§Scope and document type; §§Permitted substrate tiers, Stock-KMI contract, Replacement and shipping rules). What expires on August 19 versus what survives is consequently unclear. LLP 0001 also recommends decomposition once independently reviewable material exceeds roughly 800 lines (§Large RFCs).

   **Resolution criterion:** Prefer splitting this into an RFC for the product/bootstrap distinction, a Spec for Tier 3 and vendor-island security/conformance, and a Plan for the Nothing timebox and outcomes, followed by a short Decision recording the owner’s settled choice. At minimum, retype it as an RFC and state exactly which normative clauses expire, persist, or become non-binding defaults after the window.

10. **Minor — several factual statements need narrower wording or corrected citations.**

   **Evidence and resolution criteria:**

   - The instrumented-stockcert paragraph says combining the two mechanisms “would capture” the real SDM trace. LLP 0114 proves a protected source-kernel boot and an instrumentation patch vehicle, but not adequate kprobe/tracepoint reachability or nested atomic argument capture; LLP 0120 says stock tracing is gated (§Pre-Sprint Actions, Path B Preparation). Change “would” to “could” and add a bounded feasibility preflight, with direct DRM-path instrumentation as the fallback.

   - The handoff paragraph cites runs 105, 121, and 122 for state release after fd close. LLP 0120 §D3 records run 104 as the parent-observed post-child-exit drop; run 105 is the held-open control. Replace 105 with 104 or describe 105 accurately.

   - LLP 0137 describes “two distinct classes, per LLP 0118,” but LLP 0118 defines four provenance buckets (§3.5). Say these are two relevant buckets and retain explicit clean-findings and clean-implementation categories.

   - LLP 0114’s stockcert result preserved protected exports for the stock `system_dlkm` path while vendor modules still reported `sig_ok=0`. Clarify that preserving `CONFIG_MODULE_SIG_PROTECT` is not authentication of every vendor module; the digest-pinned manifest is the integrity authority for unsigned artifacts.

4. **Suggestions**

- Encode acceptance dates, substrates, terminal dispositions, document statuses, and successor authority in a small machine-readable state model. Generate the LLP 0137 and 0138 tables from it and validate every state in CI.

- Define the broker interface as a capability-typed operation schema. Generate the host fake, broker validation, trace decoder, replay harness, and negative tests from the same schema. This would make the interface—not opaque DRM behavior—the executable source of truth.

- Measure migration by reduction in vendor-controlled operations. A resident broker that initially permits ten typed operations and later permits three is making visible progress even before the island disappears.

- Generate the Tier 3 module closure from boot traces plus dependency metadata, then use delta debugging to remove unrelated modules. Record the smallest closure per subsystem rather than inheriting the current 170-module union.

- Add systematic death tests: terminate the island, broker, compositor, or client at every buffer/fence/panel transition and assert the declared safe state. This is likely to expose more boundary defects than steady-state success tests.

- Begin fallback-device acquisition in parallel with the Decision. LLP 0117’s practical constraints mean waiting until August 26 to begin procurement could turn shipping delay into another hidden extension.

- For public distribution, supplement the owner’s execution-rights determination with qualified legal review. That is unnecessary for every lab probe but appropriate before relying on extraction or redistribution at Community or higher posture.

5. **Open questions**

- What exact executable or library entry point is the candidate capsule, what lower payload does it drive, and does its transitive closure fit the one-component boundary?

- Can that candidate run without ever receiving a real DRM primary or lease fd?

- Does the actual Nothing GKI expose every required namespace, seccomp, cgroup-BPF-device, DRM, fd-transfer-control, and observability mechanism?

- What exact tuple proves stock-build identity under the unlocked boot chain, and what recovery state follows an identity or evidence failure?

- Which backend-specific observables prove physical scanout without relying on `num_bl_frames`, synthetic framework vsync, or permanently-on engines?

- What stock-versus-Expose bus, rail, reset, and backlight observations would actually distinguish missing vendor policy from a lower secure-world or hardware failure?

- What is the total labor budget for reconnaissance, Tier 3 hardening, interface and host work, fixtures, broker work, integration, and attended runs?

- On August 19, does a near-miss make host execution schedule-driving immediately, or does Nothing remain critical until August 26?

- What happens if either document is accepted after July 27, and what authority exists if the acceptance window is too short to execute the promised experiment?

- Are Reference and Supported mutually exclusive ranks, intersecting labels, or separate maturity and support axes?

- Under outcome 1, is Nothing still a shipping candidate, and what exact dated evidence determines progression to Bar A, Bar B, and minimum Bar C?

- Which exact LLP 0120 and LLP 0138 revisions will be jointly pinned, and how will the conflict with Active LLP 0133 be removed at acceptance time?

- Can a second operator lawfully obtain every proprietary artifact needed for outcome 2, or is that outcome presently impossible regardless of technical success?

- Does the protected stock-certificate configuration admit the complete curated D6 closure and Expose helper modules, and what authenticates any remaining `sig_ok=0` modules?

6. **Readiness verdict**

VERDICT: NOT READY

The architectural direction is promising and should survive revision, but r3 has an unresolved blocking safety gap and multiple material correctness, enforcement, evidence, scheduling, and governance defects. It should not be accepted until Tier 3 is fail-closed in every operative activation state, the DRM topology is demonstrably no-bypass, the display and bus-side decision rules are corrected, and LLPs 0137/0138 share one budgeted and authoritative terminal state machine.

### Orchestrator verification notes (round 3)

Spot-checks by the orchestrating session:

- **`num_bl_frames` claim confirmed:** LLP 0120 line 720 (N-SILVER static SDE counter/readout closure, 2026-05-04): "`num_bl_frames` ... is used as a command-backlight interpolation frame count, not incremented as a retired-frame counter." The r3 conformance suite's universal `num_bl_frames > 0` requirement was indeed technically unsound. ✔
- **Run 104 vs 105 attribution confirmed:** LLP 0120 line 624: run `104`'s "parent later observed the state drop after the child exited"; run `105` "moved the real target commit into the foreground process on the same DRM fd" and held state latched — r3's citation of 105 for fd-close release was wrong; 104 is the correct run. ✔
- LLP 0104 line 38: Supported/commercial "is a stricter bar than 'reference phone'" — the taxonomy-ordering concern is grounded. ✔
- LLP 0120 has an "Explicit non-goals" section excluding daily-driver subsystems, supporting the pre-Bar-A framing. ✔
- LLP 0118 §3.5 defines four provenance buckets (user-supplied/local-only blobs; tainted analysis artifacts; clean protocol findings; clean implementation) — r3's "two distinct classes" phrasing was under-inclusive. ✔
- The Tier 3 activation-gap claim (an unaccepted 0137 cannot bind the `0137 Not accepted / 0138 Accepted` path, and 0138 does not independently adopt the fail-closed contract) is confirmed by inspection of both documents. ✔
- DRM lease semantics (objects, not operations), seccomp's inability to dereference the atomic ioctl's pointed-to graph, and cgroup-v2 device control via BPF hook are consistent with kernel documentation as cited. Not re-verified against external docs; consistent with the orchestrator's knowledge and uncontested.

No decisive factual claim in the round-3 review was found to be incorrect; two of its corrections (num_bl_frames, run 105→104) identify genuine errors introduced in r3 that must be fixed.


## Round 4 — 2026-07-20

- **Family:** OpenAI (Codex)
- **Provider/runtime:** OpenAI Codex CLI v0.144.6 (`codex exec`), model `gpt-5.6-sol`, reasoning effort `ultra`, sandbox `read-only`, approval `never`, session id `019f830c-a14c-78c1-abd4-1eb21c06b115` (fresh session)
- **Date:** 2026-07-20
- **Revision under review:** `llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md` r4 (Revised 2026-07-20, revision history entry "2026-07-20 (r4)"; committed as `7220bd7` after this review was launched)
- **Redaction:** none — read-only CLI against the local repository, per explicit human invocation of `/llp-super-refine`
- **Method:** same brief as prior rounds plus the independence rule forbidding `llp/reviews/0137-*`; the reviewer states it did not consult prior artifacts. Not shown the round-4 Fable review.

### Verbatim review

1. **Overall assessment**

The core proposal is good. Expose should distinguish its product architecture from a temporary device substrate, permit narrowly named GKI/stock-KMI exceptions, keep vendor behavior behind Expose-owned interfaces, and stop allowing Nothing-specific bring-up uncertainty to block host product work indefinitely. The bounded deadline and automatic pivot are much healthier than either pretending the current path is mainline-native or quietly growing a Halium-like shadow platform.

LLP 0137 is unusually candid about its evidence. It acknowledges that the earlier HAL triggers have not fired, the obvious composer service is not yet a viable capsule, the current Tier 3 loader is non-conforming, one-shot handoff is only a hypothesis, and outcome 3 is the expected default. Its characterizations of the governing documents and display evidence are mostly accurate.

The present revision is nevertheless not ready for acceptance. Its normative execution model contains two blocking contradictions: Gate B cannot both authorize the first vendor execution and depend on an unenforced vendor execution to construct its broker policy; and the island cannot simultaneously be forbidden from receiving any real DRM fd while being offered leases, fd transfer, or inheritance. There are also material gaps in Tier 3 integrity, lifecycle authority, product disposition, sandbox hardening, and posture terminology. I would retain the proposal’s direction but revise the operative contract before accepting it. I reviewed the complete r4 and the requested source documents and implementation evidence without consulting any prior `0137-*` review artifact.

2. **Strengths**

- The architecture/substrate distinction is the right abstraction. The one-device, one-spike scope and requirement for a later RFC prevent a Nothing-specific exception from silently becoming platform architecture ([LLP 0137 §Summary and §Scope](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:11)). This is consistent with the mainline destination in [LLP 0002 §Kernel](/Users/ccheever/projects/expose/llp/0002-expose-os-architecture.rfc.md:55), the caution around proprietary modules in [LLP 0039 §Out-of-tree proprietary kernel modules](/Users/ccheever/projects/expose/llp/0039-kernel-foundation-rationale.research.md:171), and the RFC requirement for a standing compatibility architecture in [LLP 0059 §Summary](/Users/ccheever/projects/expose/llp/0059-broad-device-support-strategy.plan.md:11).

- The document owns its departure from prior guidance rather than claiming that prior triggers fired. Its account of LLP 0133’s conditional HAL reopening and LLP 0136’s disjunctive work gate versus conjunctive fallback-decision gate is accurate ([LLP 0137 §Context](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:88), [LLP 0133 §Trigger conditions](/Users/ccheever/projects/expose/llp/0133-vendor-hal-and-learning-the-dance.explainer.md:145), [LLP 0136 §D3 gate](/Users/ccheever/projects/expose/llp/0136-most-plausible-nothing-phone-launch-attempt.research.md:260)).

- The hardware evidence is represented carefully. The stock-KMI 170-module success, fbcon-induced KMI breakage, corrected RM69260 path, accepted-but-non-scanning KMS commits, and same-fd lifetime evidence all match the display record ([display-path decision §D1b](/Users/ccheever/projects/expose/docs/nothing-phone-4a-pro-display-path-decision.md:150), [§Correct panel path](/Users/ccheever/projects/expose/docs/nothing-phone-4a-pro-display-path-decision.md:734), [§Console substrate](/Users/ccheever/projects/expose/docs/nothing-phone-4a-pro-display-path-decision.md:1340)). Gate A also correctly rejects the full composer service as an established capsule because the static evidence identifies it as a Binder front end above SDM, not the lower payload ([composer static findings](/Users/ccheever/projects/expose/docs/d6-fleet/runs/20260504T112424Z-n-silver-gralloc-qos-composer-static.md:63)).

- The staged gates contain several strong controls: a named capsule, predefined Expose interface, real non-vendor implementation, shared conformance fixtures, explicit budgets, affirmative rights determination, and no D6 credit for reconnaissance ([LLP 0137 §Vendor-island admission gates](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:359)). Binding Gate C to the complete pinned LLP 0120 contract—not merely visible pixels—is especially important ([LLP 0137 §Gate C](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:419), [LLP 0120 §Required](/Users/ccheever/projects/expose/llp/0120-fastest-path-to-d6-on-device-shell.plan.md:35)).

- The deadline, protected host work, explicit default outcome, and “no one more probe” rule form a sound opportunity-cost boundary ([LLP 0137 §Dated closure](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:602), [LLP 0138 §Outcomes required](/Users/ccheever/projects/expose/llp/0138-project-convergence-reset.plan.md:124)). The document does not falsely present the compatibility branch as likely.

- The current implementation assessment is accurate. The loader accumulates failures and continues ([`load_stage0_vendor_modules`](/Users/ccheever/projects/expose/src/phase0/nothing-builtin-init/expose-init.c:2635)); the builder skips missing dependency entries with warnings ([initramfs builder](/Users/ccheever/projects/expose/scripts/build-nothing-phone-builtin-initramfs-boot-probe.sh:973)); and module-signature protection defaults off ([source-kernel builder](/Users/ccheever/projects/expose/scripts/build-nothing-phone-source-kernel-boot-probe.sh:44)). Naming those facts as preconditions rather than concealing them is a substantial strength.

- The provenance and safety boundaries correctly defer to LLP 0118’s separation of proprietary, tainted-analysis, protocol, and clean-implementation artifacts and LLP 0134’s attended-operation discipline ([LLP 0137 §Replacement and shipping rules](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:751), [LLP 0118 §Provenance classes](/Users/ccheever/projects/expose/llp/0118-ai-assisted-vendor-blob-reverse-engineering.research.md:182), [LLP 0134 §Common execution rules](/Users/ccheever/projects/expose/llp/0134-six-phone-d6-fleet-coordination.plan.md:556)).

3. **Concerns**

### Gate B has a circular first-execution rule

**Severity: blocking.**

**Evidence.** Gate B is expressly “authorization for first device execution” and requires the enforcing broker, minimum profile, and affirmative rights determination to exist first ([LLP 0137 §Gate B](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:404)). But the enforcement section permits profile-only vendor execution for non-credit reconnaissance, and the broker plan begins with an unenforced pass-through trace oracle whose recording is used to construct stage-two enforcement ([LLP 0137 §Enforcement](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:466)). That either requires the execution Gate B forbids or silently creates a pre-Gate-B exception to both enforcement and rights review. The proposed stockcert oracle could break the circle, but it is currently only an unproven optional experiment ([LLP 0137 §Instrumented-stockcert oracle](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:673)).

**Resolution criteria.** Establish one coherent ordering. Preferably, collect the initial typed trace under stock Android/stockcert and construct the enforced policy before any Expose-side vendor execution. Alternatively, define an explicit Gate B0 for reconnaissance execution that still requires pinned artifact closure, affirmative execution rights, attended safety, an exact operation envelope, and explicit risk acceptance; then reserve Gate B1 for enforced execution. No vendor execution should exist in an unnamed gap between Gates A and B.

### The DRM authority topology contradicts itself

**Severity: blocking.**

**Evidence.** The no-bypass rule says the broker exclusively owns every real DRM primary or lease fd and the island receives only typed RPC or a synthetic endpoint—never a real fd through open, inheritance, or `SCM_RIGHTS` ([LLP 0137 §Enforcement](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:475)). The authority matrix nevertheless permits a bounded DRM lease “to the island,” and the handoff preflight proposes live-fd transfer, bounded lease, or fd inheritance through the broker ([LLP 0137 §Display authority matrix and handoff](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:504)). A DRM lease is a real fd, and transfer/inheritance are precisely what the no-bypass rule prohibits. The recorded fd-lifetime behavior makes this a load-bearing choice, not editorial wording.

**Resolution criteria.** Select one topology. The safer coherent version is: the broker retains the real DRM fd for its entire lifetime; both vendor and native code use typed RPC; and “handoff” is a change of permitted operations inside the broker, never an fd transfer. Delete lease-to-island and inheritance alternatives. If the chosen capsule cannot operate without a real DRM fd, apply the document’s existing no-credit disproof rule.

### The Tier 3 integrity and safe-abort contract is incomplete

**Severity: material.**

**Evidence.** The document correctly acknowledges that Tier 3 can be more dangerous than Tier 4 because it executes in kernel context ([LLP 0137 §Permitted substrate tiers](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:212)). It nevertheless calls a digest manifest the “integrity authority” without authenticating that manifest or its verifier ([LLP 0137 §Stock-KMI contract](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:286)). A module and its expected digest can otherwise be replaced together; this proves artifact consistency, not adversarial integrity. That distinction matters against LLP 0002’s verified-boot direction ([LLP 0002 §Security model](/Users/ccheever/projects/expose/llp/0002-expose-os-architecture.rfc.md:209)), although LLP 0120 correctly allows a lab D6 under unlocked/AVB-bypassed conditions.

The required safe abort also promises durable evidence before recovery and a negative test for evidence-write failure without identifying a pre-module durable sink or what happens when every sink fails. Current Stage0 loads modules before later storage discovery and control-plane work ([Stage0 call order](/Users/ccheever/projects/expose/src/phase0/nothing-builtin-init/expose-init.c:7493)). Finally, Tier 3 requires only rights “classification,” whereas less-privileged Tier 4 requires an affirmative owner-signed modified-environment execution determination.

**Resolution criteria.** Either authenticate the manifest through a measured/signed boot artifact with version and rollback binding, or explicitly call it a lab artifact-consistency mechanism and defer security promotion. Name the pre-module evidence sink, redundant fallback, and safe-halt behavior when evidence cannot be persisted. Require the Gate B execution-rights determination, adapted for modules and firmware, before any Tier 3 run earns D6 credit.

### The isolation baseline omits important privilege-drop invariants

**Severity: material.**

**Evidence.** The base profile names UID, namespaces, mounts, device/sysfs filtering, seccomp, and CPU/memory limits ([LLP 0137 §Enforcement](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:466)). It does not normatively require clearing supplementary groups and all capability sets, setting `no_new_privs`, sanitizing inherited fds, disabling ptrace/core dumps, limiting process/fd counts, synchronizing seccomp across threads, or keeping all vendor code out of the privileged broker. Those omissions are significant for a proprietary process handling hostile nested payloads and contradict the intended default-deny posture of [LLP 0002 §Security model](/Users/ccheever/projects/expose/llp/0002-expose-os-architecture.rfc.md:209).

**Resolution criteria.** Add a normative launcher sequence and negative conformance tests covering fd closure, group/capability clearing, bounding and ambient sets, uid/gid transition, `PR_SET_NO_NEW_PRIVS`, non-dumpability, ptrace denial, `pids.max`, rlimits, thread-synchronized seccomp, and a separate broker identity. State explicitly that no vendor code or vendor-loaded plugin executes inside the broker and that every RPC input is untrusted.

### Broker feasibility is not established before committing the schedule budget

**Severity: material.**

**Evidence.** Gate A admits that no candidate capsule or lower payload has been identified and that the obvious composer service is only a high-level front end ([LLP 0137 §Gate A](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:366)). The broker must semantically validate nested DRM atomic object/property graphs, vendor-private payloads, buffers, and fences, yet it receives only a two-day trace stage and three-day enforcement stage ([LLP 0137 §Broker staging](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:490)). No such broker currently exists. Including Tier 3 hardening, capsule discovery, interface/conformance work, broker work, and integration, the explicit ceilings total nineteen person-days alongside LLP 0138’s protected host and safety work.

Uncertainty is acceptable in a bounded experiment. The material problem is that Gate A verifies kernel facilities but not the decisive assumption that the actual capsule can run through a typed proxy without a real DRM fd.

**Resolution criteria.** Add a Gate A brokerability proof: the chosen entry point must load against a proxy boundary, receive no real DRM fd, complete one benign typed operation, and demonstrably reject an undeclared ioctl/property payload. Enumerate the exact private payload schemas and fd/fence ownership rules. If that proof does not exist by the cutoff, convert the slot immediately rather than spending the stage-two budget. Add a dated critical path and named parallel owners for the latest permissible acceptance date.

### The post-window lifecycle is internally inconsistent

**Severity: material.**

**Evidence.** The near-miss clause allows a pre-August-19 compatibility demonstration with Tier 3 hardening outstanding to convert to outcome 2 after revalidation during a seven-day tail ([LLP 0137 §Near-miss clause](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:343)). But spike authority expires August 19, and any later vendor-island execution requires an Accepted successor Decision ([LLP 0137 §Activation and expiry](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:611)). A compatibility D6 cannot credibly be revalidated under the hardened substrate without another vendor execution.

The document also says the Nothing Tier 3 contract persists while that substrate exists, while permitting LLP 0137 to be tombstoned or superseded at close-out. Outcome 1 even says continuing exceptions remain managed under this Decision ([LLP 0137 §Outcome 1](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:703)).

**Resolution criteria.** Restrict the seven-day tail to documentation-only closure and native outcome 1, map an unhardened compatibility near miss to outcome 3, or require an Accepted successor Decision before any outcome-2 revalidation execution. Add a persistence table. Prohibit tombstoning while Tier 2/3 remains live unless an Accepted successor imports every continuing integrity, rights, promotion, update, exit-record, and retirement obligation.

### Outcomes 1 and 2 do not fully determine the next product schedule

**Severity: material.**

**Evidence.** Outcome 1 requires a “dated successor Decision” for Bar A/B/C but gives no deadline or default while that document is absent. Outcome 2 demotes Nothing to bootstrap-only and says it is not launch hardware, but—unlike outcome 3—does not name the schedule-driving product lane or require the August 26 target/host Decision ([LLP 0137 §Outcomes](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:703)).

That ambiguity conflicts with existing documents that make Nothing the primary or schedule-driving target: [LLP 0016 §Target hardware](/Users/ccheever/projects/expose/llp/0016-key-decisions-log.decision.md:28), [LLP 0059 §Near-term candidate reality check](/Users/ccheever/projects/expose/llp/0059-broad-device-support-strategy.plan.md:354), and [LLP 0091 §Recommended attack order](/Users/ccheever/projects/expose/llp/0091-hardware-reality-and-device-priorities.research.md:236). It also undercuts LLP 0104’s rule that schedule-driving work advance one primary toward Bar B plus minimum Bar C ([LLP 0104 §Sequencing implication](/Users/ccheever/projects/expose/llp/0104-reference-phone-exit-criteria.spec.md:133)). The reconciliation list treats outcome 2 as substantively changing only LLP 0016, although it also changes LLP 0059 and LLP 0091.

**Resolution criteria.** Give outcome 1 a fixed deadline for its successor Decision and make host-driven execution the default until acceptance. State that outcome 2 is a hardware/research success but has the same product-scheduling disposition as outcome 3 unless an Accepted successor says otherwise: host schedule-driving, Nothing bounded bootstrap/research, and a dated physical-target-or-host-only Decision. Require substantive outcome-2 reconciliation of LLPs 0016, 0059, and 0091.

### The posture table does not resolve conflicting “Reference” and “Supported” vocabularies

**Severity: material.**

**Evidence.** LLP 0137 uses bare “Supported device” and “Reference device” rows, then calls product maturity and support commitment orthogonal axes ([LLP 0137 §Permitted substrate tiers](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:246)). But LLP 0059 places Reference above Supported in one support ladder ([LLP 0059 §Device compatibility tiers](/Users/ccheever/projects/expose/llp/0059-broad-device-support-strategy.plan.md:311)), LLP 0089 follows the same ordering for native-backend policy ([LLP 0089 §Fallback is tier-sensitive](/Users/ccheever/projects/expose/llp/0089-android-compat-fallback-boundaries.research.md:182), while LLP 0104 defines Supported/commercial as stricter than reference phone ([LLP 0104 §Definitions](/Users/ccheever/projects/expose/llp/0104-reference-phone-exit-criteria.spec.md:26)). Merely saying “orthogonal” does not determine which restriction applies at their intersections.

**Resolution criteria.** Give each axis unique names—such as `product_maturity`, `support_commitment`, and `substrate_class`—and define explicit intersection and inheritance rules. State whether commercial maturity inherits every reference-phone substrate restriction, then reconcile LLPs 0059, 0089, and 0104 atomically.

4. **Suggestions**

- Split the durable substrate policy from the dated experiment plan. A small persistent Decision plus a Nothing-specific execution Plan would make expiry, tombstoning, and continuing obligations much easier to reason about.

- Make the stockcert oracle the default first step, not merely an optional candidate. Compile its typed SDM-to-DRM transcript into both an enforcing broker policy and an Expose-native replay recipe. That creates a useful “privilege-decay ladder”: stock oracle → vendor library behind typed proxy → native replay → portable-native implementation.

- Extend Gate C’s measurement packet to cover display latency, steady-state and transition power, and projected update/maintenance burden. LLP 0089 asks for those measurements before classifying a compatibility backend, even if D6 itself remains a functional rather than shipping bar.

- Generate dependency closure from static ELF dependencies plus observed `dlopen`, then compare it to a reviewed allowlist. This should automatically reject Android-shaped closures before integration work begins.

- Replace “one vendor executable” in the spike limit with “one named vendor entry point, executable or library, plus one Expose wrapper”; Gate A correctly recognizes that the evidence-preferred capsule may be a library.

- Name the actual cgroup-v2 device mechanism, likely `BPF_CGROUP_DEVICE`, instead of relying on the ambiguous phrase “cgroup device controls.”

- Correct minor temporal wording: the stockcert check is no longer “before the window opens”; require it before the first creditable Tier 3 run. Clarify that the “both accepted after July 27” row cannot mean late acceptance of LLP 0138 without first revising LLP 0138’s tombstoning rule.

5. **Open questions**

- What exact executable or library is the candidate capsule, what lower SDM payload does it invoke, and can it function without receiving a real DRM fd?

- Can stockcert instrumentation capture complete atomic property payloads, buffers, fences, and ordering well enough to seed a typed broker policy before Expose-side vendor execution?

- Which vendor-private DRM structures must cross the boundary, and can each be represented as a bounded typed message without pointer aliasing, TOCTOU, or uncontrolled fd provenance?

- What authenticates the Tier 3 manifest, and what exact protection is claimed for unlocked laboratory images versus promoted or distributed images?

- Which pre-module channel stores failure evidence, and what is the safe terminal behavior if storage, pstore, and host reporting are all unavailable?

- What lawful extraction and modified-environment execution path is available to a second operator for both stock modules and the proposed vendor capsule?

- Can display state survive a broker-owned-fd policy transition from vendor initialization to native commits, or does the hardware require permanent vendor participation?

- Who owns each critical-path task at the latest possible acceptance date, and which tasks can genuinely proceed in parallel without consuming attended phone sessions or the protected host workstream?

- If outcome 2 occurs, what becomes schedule-driving the next morning? If outcome 1 occurs, by what fixed date must the Bar A/B/C successor Decision be accepted?

- Which names and inheritance rules will replace the conflicting Reference/Supported terminology across LLPs 0059, 0089, 0104, and 0137?

6. **Readiness verdict**

VERDICT: NOT READY

The bounded-bootstrap thesis is sound and the evidence work is strong, but the current draft does not yet define a coherent safe execution path: Gate B is circular, the DRM-fd topology is contradictory, and several persistent security and outcome obligations are under-specified. Those are material correctness, feasibility, safety, and decision-quality issues rather than optional polish.

### Orchestrator verification notes (round 4)

Spot-checks by the orchestrating session:

- **Blocking 1 (Gate B circularity) confirmed by inspection:** r4's Gate B is titled "authorization for first device execution" while the Enforcement section separately permits profile-only "non-credit reconnaissance" execution and a record-first broker whose stage-one recording presupposes execution — the reconnaissance path indeed sits in an unnamed gap with no rights-determination requirement attached. A genuine r4-introduced incoherence. ✔
- **Blocking 2 (DRM topology contradiction) confirmed by inspection:** the authority matrix row permits "granting a bounded DRM lease to the island" and the handoff preflight lists "live-fd transfer, bounded lease, or fd inheritance through the broker," both of which contradict the no-bypass rule that the island "never" receives a real fd (a DRM lease fd is a real fd). ✔
- The Tier 3 manifest-authentication point is correct: r4 calls the digest-pinned manifest "the integrity authority" without authenticating the manifest or verifier; under the unlocked boot chain this is artifact consistency, not adversarial integrity. ✔
- The near-miss/outcome-2 lifecycle contradiction is real: revalidating a compatibility result during the seven-day tail would require vendor execution after spike authority expires on 2026-08-19. ✔
- Cross-document citations sampled (LLP 0104 §Definitions "stricter bar"; LLP 0059 tier ladder; LLP 0091 attack order; LLP 0120 Required; composer static findings) match earlier rounds' verification. ✔
- Note: this review's Strengths section cites `build-nothing-phone-source-kernel-boot-probe.sh:44` for the sig-protect default; the actual default assignment is at line 312 (line 44 is help text). The substance is correct.

No decisive factual claim in the round-4 review was found to be incorrect; the two blocking findings identify genuine incoherences introduced in r4's own new machinery.


## Round 5 — 2026-07-20

- **Family:** OpenAI (Codex)
- **Provider/runtime:** OpenAI Codex CLI v0.144.6 (`codex exec`), model `gpt-5.6-sol`, reasoning effort `ultra`, sandbox `read-only`, approval `never`, session id `019f8321-6941-7c22-90e6-8d8f11654dd5` (fresh session)
- **Date:** 2026-07-20
- **Revision under review:** `llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md` r5, commit `575e6f8`
- **Redaction:** none — read-only CLI against the local repository, per explicit human invocation of `/llp-super-refine`
- **Method:** same brief as prior rounds plus the independence rule forbidding `llp/reviews/0137-*`; the reviewer states it did not consult prior artifacts. Not shown the round-5 Fable review.

### Verbatim review

1. **Overall assessment**

The proposal’s central idea is good: separate Expose’s portable product architecture from a temporary device-enablement substrate, permit exceptions only behind explicit boundaries, and stop letting the Nothing display investigation block host product work indefinitely. LLP 0137 is unusually candid about the security risk of stock kernel modules, the uncertainty of the vendor-island path, and the likelihood that the dated gate will cause a pivot.

Its factual account of the repository is also largely reliable. I verified the mainline commitments, prior compatibility guidance, hardware evidence, HAL triggers, D6 contract, module-loading behavior, module-signing experiments, and device-priority claims against the cited documents and code. I did not consult any prior `llp/reviews/0137-*` artifact.

It is not ready for acceptance, however. Gate A requires vendor execution that Gate B0 forbids; the display authority matrix assigns page-flip scheduling both to the island and to Expose; and the actual Nothing kernel lacks several controls the mandatory sandbox profile assumes. The companion-plan and acceptance semantics also remain internally inconsistent. The safe fallback to a pivot limits operational harm, but it does not cure these design contradictions.

2. **Strengths**

- The distinction between product architecture and bootstrap substrate is clear and useful. Mainline remains the destination without requiring every development image to be mainline-first. This accurately identifies the change from LLP 0002 and LLP 0016 while preserving LLP 0039’s upstream preference rather than pretending current GKI use already satisfies it. (LLP 0137 §§“Summary,” “Mainline is the destination, not a prerequisite for every bootstrap image”; LLP 0002 §“1. Kernel: Linux”; LLP 0016 §“Kernel foundation: mainline Linux”; LLP 0039 §§“Out-of-tree proprietary kernel modules are a bad fit,” “Recommendation.”)

- The tier model correctly separates Android entanglement from security exposure. Explicitly acknowledging that Tier 3 kernel code may be riskier than one tightly confined Tier 4 process is an important correction to simplistic tier numbering. (LLP 0137 §“Permitted substrate tiers.”)

- The Stock-KMI contract tells the truth about current implementation gaps. The loader counts failures and continues in [expose-init.c](/Users/ccheever/projects/expose/src/phase0/nothing-builtin-init/expose-init.c:2635); the initramfs builder warns and skips absent dependency entries in [build-nothing-phone-builtin-initramfs-boot-probe.sh](/Users/ccheever/projects/expose/scripts/build-nothing-phone-builtin-initramfs-boot-probe.sh:974); and the source-kernel builder defaults to disabling module-signature protection in [build-nothing-phone-source-kernel-boot-probe.sh](/Users/ccheever/projects/expose/scripts/build-nothing-phone-source-kernel-boot-probe.sh:44). LLP 0114 §“M5: Controlled Kernel Delta” also supports the document’s nuanced account of `sig_ok=1` for stock `system_dlkm` modules, `sig_ok=0` for unsigned vendor modules, and the limits of digest pinning under an unlocked boot chain.

- The underlying display evidence is represented accurately. The 170-module set is a broad display/touch/GPU-and-more closure, the fbcon/VT configuration broke module compatibility, stock-KMI loading reached 170/170 and exposed the RM69260 DRM/KMS path, and accepted atomic commits still have not produced stable scanout. The fd-lifetime claims about runs 104, 105, 121, and 122 and the correction that `num_bl_frames` is not a general scanout counter are also supported. (LLP 0122 §§“D1a Display Module Inventory Snapshot,” “D1b Display Module Closure Probe Snapshot,” “D3 DRM/KMS Renderer Snapshot”; LLP 0120 §“D3. Display Up”; display-path document §§“Decision,” “Console Substrate.”)

- The no-bypass broker topology is strong in principle. Keeping every real DRM fd in a vendor-free broker, rejecting DRM lease handoff as inadequate isolation, and requiring typed RPC plus negative tests correctly recognizes that device cgroups and seccomp cannot inspect an atomic ioctl’s nested object/property graph. (LLP 0137 §“Interface and isolation contract”; LLP 0089 §§“What must stay native,” “What should not be compat-owned.”)

- Gate C correctly requires the full LLP 0120 D6 contract on one device, including visible text, physical-keyboard interaction, persistence, recovery, and non-operator reproduction. It does not let host conformance or a transient panel signal masquerade as D6. (LLP 0137 §§“Vendor-island admission gates,” “Conformance suites”; LLP 0120 §§“Required,” “Interactive Text Input Contract.”)

- The date and capacity accounting are refreshingly honest. LLP 0137 states that the island path is close to structurally foreclosed, protects host progress, and makes outcome 3 the expected default. This aligns with LLP 0138’s work-in-progress limit and attended-session cap. (LLP 0137 §“Dated closure and pivot gate”; LLP 0138 §§“Activation, ownership, and capacity,” “Work-in-progress limit,” “Workstream A: Close or pivot D6.”)

- The provenance and shipping boundary is responsible. Local proprietary artifacts, tainted analysis, clean findings, and clean implementation remain distinct, and a lab result is not treated as redistribution or Supported-device authority. (LLP 0137 §“Replacement and shipping rules”; LLP 0118 §“3.5 Artifact provenance rules.”)

3. **Concerns**

- **Blocking — Gate A and Gate B0 are mutually unsatisfiable.** Gate A requires the actual chosen vendor entry point to load against the proxy, complete a typed operation, and reject an undeclared operation. Gate B0 is then defined as authorization for *any* Expose-side vendor execution and says no vendor code executes in the gaps between cumulative gates. The required Gate A proof is therefore prohibited until after Gate A has passed. It is also integration work despite Gate A being required before integration begins. (LLP 0137 §“Vendor-island admission gates,” especially Gate A’s brokerability proof and Gate B0.)

  **Resolution criterion:** Reorder the sequence into: static capsule/interface/budget gate; rights and minimum-profile authorization; non-credit execution of the real candidate for brokerability proof; fully enforcing broker; D6 conformance. A mock-only proof may remain before execution authority, but it cannot substitute for proving the actual capsule.

- **Blocking — Display scheduling ownership contradicts the policy boundary.** The authority matrix lets the island own “steady-state atomic commits and page-flip scheduling” if native steady-state is disproved. The same section says any island ownership of timing requires another Decision, and §“Policy that must remain Expose-owned” forbids island ownership of refresh policy and app-visible timing. LLP 0089 likewise reserves display ownership and timing policy for native Expose. Page-flip scheduling cannot simultaneously be island-owned and Expose-owned. (LLP 0137 §§“Interface and isolation contract,” “Policy that must remain Expose-owned”; LLP 0089 §§“What must stay native,” “What should not be compat-owned,” “Recommended boundary.”)

  **Resolution criterion:** Establish one invariant: Expose chooses frame identity, presentation timing, and scheduling; the broker validates and executes those requests; the island may supply only bounded panel/power/private-property sequencing. If a candidate must control timing or scheduling, classify that as no-credit disproof or require a successor Decision.

- **Material — The current Nothing kernel cannot provide the mandatory profile as written.** Gate A requires verifying the actual GKI controls, while the minimum profile mandates a PID namespace, `pids.max`, and cgroup CPU budgets. The stock configuration captured during LLP 0114 has `CONFIG_PID_NS` unset, `CONFIG_CGROUP_PIDS` unset, and `CONFIG_CFS_BANDWIDTH` unset. It does have `CONFIG_CGROUP_BPF`, `CONFIG_NET_NS`, and `CONFIG_SECCOMP_FILTER`, so this is a specific partial mismatch, not a blanket absence of sandbox support. ([stock.config](/Users/ccheever/expose-build/firmware/nothing-4a-pro/kernel-build-audit/20260427T234425Z-stock-config-compare/stock.config:193), lines 193, 196, 204, 212, 213, and 726; LLP 0114 §“M4: Kernel Printk Marker Probe”; LLP 0137 §“Interface and isolation contract.”)

  **Resolution criterion:** Either declare Gate A already failed on the existing substrate, define justified equivalent controls, or add an explicit source-kernel configuration delta with budgeted requalification of KMI, signatures, the full module closure, boot behavior, and every isolation negative test.

- **Material — The activation and companion-plan contract is not coherent yet.** LLP 0137 acknowledges that an 0138-only path can use Tier 3 without the fail-closed contract and promises to repair that during acceptance. Separately, LLP 0138 §“Terminal outcome” says a non-dual-acceptance path may use only D6-achieved or superseded outcomes, while its immediately following table also permits hard-walled and intentional-partial outcomes. LLP 0137’s Summary makes the August 19 pivot appear dual-acceptance-dependent, but its activation matrix makes 0137-only acceptance bind a native-only deadline. The late-acceptance row also depends on revising 0138’s mandatory tombstone rule and provides no sensible rule for acceptance after August 19. (LLP 0137 §§“Summary,” “Stock-KMI kernel-module contract,” “Dated closure and pivot gate”; LLP 0138 §§“Activation, ownership, and capacity,” “Outcomes required by 2026-08-19,” “Terminal outcome.”)

  **Resolution criterion:** Prepare and review the literal atomic acceptance diff. It must import or deny Tier 3 credit in 0138, reconcile the terminal-outcome prose and table, make the Summary match 0137-only behavior, establish a hard non-retroactive acceptance cutoff, and pin the exact LLP 0120 revision.

- **Material — There is no concrete candidate for the architecture being authorized.** LLP 0137 admits that no executable, library entry point, lower payload, dependency closure, or real-fd behavior is known. The cited composer analysis establishes only that `vendor.qti.hardware.display.composer-service` is a Binder front end and explicitly rejects treating its names as a lower display-start payload. Nothing yet shows that a smaller SDM entry point can operate without a real DRM fd, Binder/service-manager/property machinery, or a much broader Android-shaped runtime. (LLP 0137 Gate A and Open question 1; `docs/d6-fleet/runs/20260504T112424Z-n-silver-gralloc-qos-composer-static.md` §§“Static Findings,” “Decision”; LLP 0133 §§“The stack on a phone,” “The SDM example.”)

  **Resolution criterion:** Before acceptance, provide a static candidate-capsule packet naming the exact symbol or executable, ELF/`dlopen` closure, buffer/fence ABI, DRM-open/ioctl behavior, Android service substitutions, and credible no-real-fd interception point. Otherwise remove compatibility D6 as an in-window delivery outcome and make candidate discovery separate non-credit research.

- **Material — The schedule describes a reliable abandonment protocol, not a credible compatibility delivery plan.** The work is serially dependent—candidate, schema, proxy, brokerability, enforcement, device integration—and totals about nineteen person-days, most due by August 5. There may be only nine calendar days after acceptance, the same owner also carries Stage0, CI, and host work, and attended phone time is capped. The document itself expects Gate A conversion. (LLP 0137 §“Dated closure and pivot gate,” especially “Aggregate budget honesty”; LLP 0138 §§“Activation, ownership, and capacity,” “Work-in-progress limit.”)

  **Resolution criterion:** Either add a dependency schedule with completed pre-acceptance artifacts, named parallel implementers, elapsed-time estimates, and latest-start dates, or explicitly recast this as a native-or-pivot Decision with only an opportunistic non-credit island reconnaissance slot.

- **Material — “Necessity-audited” is not an acceptance test.** The Tier 3 contract requires a necessity-audited allowlist but does not define whether necessity is established by `modules.dep`/`modules.softdep`, DT supplier links, runtime `request_module` observations, per-module removal trials, or another rule. The current 170-module set includes unrelated fingerprint and other recovery content, so an owner could relabel essentially the same broad set as audited without violating any stated test. (LLP 0137 §“Stock-KMI kernel-module contract”; LLP 0122 §§“D1a Display Module Inventory Snapshot,” “D1b Display Module Closure Probe Snapshot”; LLP 0120 §“D1. Display Path Decision.”)

  **Resolution criterion:** Define machine-checkable roots and closure rules, module options, firmware edges, expected signer/`sig_ok` class, treatment of dynamic autoload, evidence required for non-graph modules, per-subsystem attribution, and rejection of unlisted modules. Distinguish “dependency-closed” from “empirically necessary.”

- **Material — The required pre-module evidence path is unproved and current evidence is adverse.** The Tier 3 contract requires durable failure evidence before recovery and names serial/ACM and possibly pstore as pre-module sinks. LLP 0122 records `console=ttynull` and `qcom_geni_serial.con_enabled=0`; the display-path document’s successful Silver ACM path used a 178-entry closure containing the 170 display modules plus USB dependencies, while numerous runs had no UDC/ACM path. A manifest mismatch occurs before those broad modules may safely load. A live console is also not durable unless a host is present and capturing it. (LLP 0137 §“Stock-KMI kernel-module contract”; LLP 0122 §“Stock Bootargs Clues”; display-path document §“Silver/Linux No-Handoff Cross-Check.”)

  **Resolution criterion:** Demonstrate an early negative test in which a pre-module mismatch is retrieved after the recovery action through a built-in sink. Otherwise define a minimal separately verified bootstrap-module tranche or a persistent boot artifact/error record that can be recovered without loading the rejected closure.

- **Material — The preferred stockcert oracle conflicts with both sequencing and the unresolved rights model.** Tier 3 hardening is due before the first reset-window phone run, with only existing diagnostic artifacts temporarily exempted. The proposed combined stockcert-plus-instrumentation oracle does not yet exist, yet it is named as the default first in-window device step. It also executes proprietary stock/vendor userspace on a project-built instrumented kernel. Calling that “stock-side” distinguishes its architecture from an Expose island but does not itself settle modified-environment execution rights. Open question 7 confirms that the rights standard remains unresolved. (LLP 0137 §§“Stock-KMI kernel-module contract,” “Vendor-island admission gates,” “Dated closure and pivot gate,” Open question 7; LLP 0118 §“3.5 Artifact provenance rules.”)

  **Resolution criterion:** State whether the oracle runs before or after Tier 3 hardening. If it is exempt, define one narrow signed/digest-pinned exemption with recovery and evidence requirements. Apply an affirmative modified-environment execution-rights review to it even if its isolation profile differs from an Expose-side island.

- **Material — The document combines independently reviewable Decision, Spec, RFC, and Plan material.** LLP 0000 distinguishes a proposed design from a settled Decision and from normative specifications. LLP 0137 is 1,096 lines containing a pivot choice, module-security specification, compatibility architecture, and dated implementation plan. LLP 0001 recommends splitting documents over roughly 800 lines when subtopics have independent review or implementation timelines; Tier 3 hardening, island architecture, and the pivot plainly do. LLP 0059 also says a designed per-subsystem compatibility strategy warrants an architectural RFC and implementation plan. (LLP 0137 §“Scope and document type”; LLP 0000 §“Types and statuses”; LLP 0001 §§“Large RFCs,” “Applicability to other LLP types”; LLP 0059 §§“Summary,” “Per-Subsystem Compat Bridge Architecture,” “Open Questions.”)

  **Resolution criterion:** Split this into a short substrate/pivot Decision, a scoped pilot RFC or Spec for the security and broker boundary, and an execution Plan; alternatively, explicitly amend LLP 0059 and explain why all three parts must be accepted and revised atomically.

- **Minor — Several gate references are stale after renumbering.** §“Conformance suites” says “Gate C item 10,” but conformance is item 11; item 10 is the Gate B1 broker. “Fixtures required before Gate B” is ambiguous now that B0 and B1 differ. Open question 1 says “one-executable boundary,” while the operative budget permits an executable *or library* plus a wrapper. (LLP 0137 §§“Vendor-island admission gates,” “Conformance suites,” “Dated closure and pivot gate,” Open question 1.)

  **Resolution criterion:** Change item 10 to item 11, name B0 or B1 explicitly, and use the same capsule-boundary wording throughout.

4. **Suggestions**

- Make the stock oracle produce a normalized, versioned display-transaction IR: copied atomic property graphs, normalized object IDs, fence transitions, DSI/panel events, and explicit phase boundaries. Differentially minimize stock-versus-Expose traces, review the resulting sequence, and execute it through an open broker. This could turn vendor code into a learning oracle rather than a runtime dependency.

- Test the broker first against a deliberately malicious mock island that attempts direct device opens, fd inheritance, `SCM_RIGHTS`, unexpected properties, phase rollback, resource exhaustion, and broker-death races. This validates the boundary independently of proprietary-capsule availability.

- Make the transaction protocol monotonic: initialization-only operations become impossible after handoff, and every authority transition is explicit and logged. This would sharpen the resident-versus-handoff distinction.

- Add an explicit lab-versus-promotion threat model. State which attackers are out of scope for D6, then name authenticated manifests, verified boot, rollback protection, vulnerability response, and update guarantees as later promotion requirements.

- Cite the exact composer static record and extracted stock configuration directly in LLP 0137 rather than referring generically to a “composer static review” or deferring kernel-feature discovery to Gate A.

5. **Open questions**

- Is the real decision to test a vendor island fairly, or to enforce a pivot while preserving a small upside option?

- What exact executable or library symbol can operate without receiving a real DRM fd, and what substitutes for its Binder, property, gralloc, and service dependencies?

- In resident mode, who chooses presentation time and page-flip order, and who merely performs an already-authorized operation?

- Can a source-kernel configuration enabling the missing namespace and cgroup controls retain the stock KMI, protected-signature behavior, and full required display closure?

- What exact algorithm and evidence establish that each Tier 3 module and firmware artifact is necessary?

- Which built-in sink can durably report a pre-module failure and still support bounded recovery?

- What legal basis covers extraction, static analysis, execution on a modified kernel, second-operator reproduction, and eventual redistribution as separate activities?

- Which prerequisites are already complete before acceptance, and what is the actual serial critical path to August 5?

- What is the hard cutoff after which accepting LLP 0137 has no retroactive operational effect?

- Is Tier 3 an explicitly sunsetted bootstrap posture, or an acceptable long-term Reference/Supported substrate when no upstream replacement appears?

6. **Readiness verdict**

VERDICT: NOT READY

The proposal is directionally strong and its repository-level factual claims are unusually well supported, but two core contracts are internally contradictory, the current kernel does not meet the mandatory isolation profile, and the Tier 3, companion-plan, rights, evidence-sink, and activation semantics remain materially unresolved. Fixing those issues—preferably through a smaller Decision plus separately reviewable security specification and execution plan—would leave a credible native-or-pivot strategy with a safely bounded compatibility research option.

### Orchestrator verification notes (round 5)

Spot-checks by the orchestrating session:

- **Kernel-config finding confirmed exactly** against `~/expose-build/firmware/nothing-4a-pro/kernel-build-audit/20260427T234425Z-stock-config-compare/stock.config`: `CONFIG_CFS_BANDWIDTH` (line 193), `CONFIG_CGROUP_PIDS` (line 196), and `CONFIG_PID_NS` (line 212) are all "not set"; `CONFIG_CGROUP_BPF=y` (204), `CONFIG_NET_NS=y` (213), and `CONFIG_SECCOMP_FILTER=y` (726) are set. The stock GKI config therefore cannot provide the PID namespace, `pids.max`, and CFS-bandwidth budgets the minimum profile mandates — a strong material finding that must be resolved (source-kernel config delta with requalification, or Gate A declared failed on the existing substrate). ✔
- **Blocking 1 (Gate A brokerability proof vs. Gate B0)** matches the round-5 Fable C1 independently; confirmed by inspection of r5. ✔
- **Blocking 2 (page-flip scheduling assigned to both island and Expose)** confirmed: the authority-matrix steady-state row allows island ownership "if the spike disproves native steady-state," while "Policy that must remain Expose-owned" forbids island ownership of app-visible timing and LLP 0089 reserves timing for native. A genuine internal contradiction. ✔
- Composer static record: "binder front end above SDM/HWC," no named lower payload — the no-concrete-candidate finding is accurate. ✔
- Stale gate references (item 10 vs 11; "Gate B"; "one-executable boundary") confirmed, matching the round-5 Fable C3. ✔
- Pre-module evidence sink adversity: LLP 0122 records `console=ttynull` / `qcom_geni_serial.con_enabled=0` in stock bootargs, so a durable pre-module sink is not currently proven — a legitimate material concern. ✔ (Not independently re-verified line-by-line this round; consistent with prior rounds' console findings.)

No decisive factual claim in the round-5 review was found to be incorrect; the kernel-config and page-flip findings are the most consequential and both check out.


## Round 6 — 2026-07-20

- **Family:** OpenAI (Codex)
- **Provider/runtime:** OpenAI Codex CLI v0.144.6 (`codex exec`), model `gpt-5.6-sol`, reasoning effort `ultra`, sandbox `read-only`, approval `never`, session id `019f8335-2cb4-79c3-88f4-cd8ba4f00085` (fresh session)
- **Date:** 2026-07-20
- **Revision under review:** `llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md` r6, commit `332b358`
- **Redaction:** none — read-only CLI against the local repository, per explicit human invocation of `/llp-super-refine`
- **Method:** same brief as prior rounds plus the independence rule forbidding `llp/reviews/0137-*`; the reviewer states it did not consult prior artifacts. Not shown the round-6 Fable review.

### Verbatim review

1. **Overall assessment**

This review is pinned to LLP 0137 r6 at commit `332b358` and does not rely on prior `llp/reviews/0137-*` artifacts.

The central proposal is good. Expose should distinguish its product architecture from the substrate currently making the Nothing phone boot, and it should stop describing an actually GKI/stock-module-dependent path as mainline-only. A device-scoped Tier-3 exception, portable Expose-owned interfaces, host-independent product work, and a hard Nothing stop date are a coherent strategic direction.

Most historical and technical claims check out. LLPs 0002, 0016, 0039, and 0059 do establish the mainline/per-SoC direction; the display evidence supports working stock-KMI DRM/KMS without stable scanout; LLPs 0133 and 0136 have not reached their stated fallback triggers; and the current Stage0 implementation really is fail-open around module loading and dependency packaging.

The reviewed revision is nevertheless not ready for acceptance. Its companion-plan state machine is unresolved, the principal Tier-3 safety predicate is undefined, and the provisional outcome language can misclassify display or stock-Android evidence as D6. The compatibility-island design also has unresolved broker-authority, legal-authority, data-flow, and feasibility problems. I would preserve the strategic decision but narrow the immediate execution plan to Tier-3 hardening, native/oracle work, host progress, and the dated pivot; authorize the island only after a complete static dossier exists.

2. **Strengths**

- The architecture/substrate distinction is exactly the right conceptual move. Mainline remains the destination without pretending every bootstrap image already satisfies it. This accurately changes—rather than mischaracterizes—the existing direction. (LLP 0137 §§Summary, Context, Mainline is the destination; LLP 0002 §1. Kernel: Linux; LLP 0016 §Kernel foundation: mainline Linux; LLP 0039 §Recommendation; LLP 0059 §Kernel strategy: per-SoC-family, not unified.)

- The display diagnosis is careful and evidence-backed. The document correctly distinguishes “DRM/KMS accepts and latches state” from stable physical scanout, correctly treats the fbcon result as one KMI-breaking configuration rather than a universal impossibility proof, and correctly identifies the 170-module set as a broad display/touch/GPU/etc. closure rather than a minimal display closure. (LLP 0137 §Context; LLP 0122 §§D1b Display Module Closure Probe Snapshot, D3 DRM/KMS Renderer Snapshot; display-path decision §§Decision, Silver/Linux D1b Module-Closure Probes, Console Substrate.)

- The proposal owns its departure from earlier triggers. LLP 0133’s reopening conditions and LLP 0136’s conjunctive gate have not fired; LLP 0137 candidly substitutes an opportunity-cost deadline rather than claiming otherwise. (LLP 0137 §Context; LLP 0133 §Why we don’t just run the vendor HAL; LLP 0136 §Decision gates that improve the odds.)

- The treatment of Tier 3 is unusually honest. It explicitly observes that kernel-context vendor code may be more dangerous than a tightly confined userspace executable, so tier number is not used as a proxy for security. The identity, update, provenance, failure, and exit requirements are directionally strong. (LLP 0137 §§Permitted substrate tiers, Stock-KMI kernel-module contract.)

- The current implementation assessment is accurate. `load_stage0_vendor_modules()` records failures and continues; the initramfs builder warns and skips missing dependency entries; and source-kernel probe tooling defaults to disabling module-signature protection despite LLP 0114’s stock-certificate result. (LLP 0137 §Stock-KMI kernel-module contract; `src/phase0/nothing-builtin-init/expose-init.c`; `scripts/build-nothing-phone-builtin-initramfs-boot-probe.sh`; LLP 0114 §M5: Controlled Kernel Delta.)

- Requiring a non-vendor implementation and shared behavioral fixtures before compatibility integration is excellent. It protects the product interface from becoming a transcription of the vendor ABI and substantially implements LLP 0089’s recommended boundary. (LLP 0137 §§Vendor-island admission gates, Conformance suites, Product development must remain substrate-independent; LLP 0089 §§Recommended boundary, How to solve it in practice.)

- The stop-loss language is unusually candid. The document totals approximately nineteen person-days before unbudgeted kernel requalification, says the island is close to structurally foreclosed, and records outcome 3 as the expected default. That is much better than disguising a low-probability path as a balanced plan. (LLP 0137 §§Aggregate budget honesty, Dated closure and pivot gate.)

- Other important cross-document characterizations are sound: Qualcomm-first and the modem/power/camera risks from LLP 0091, D6 being pre-Bar-A under LLP 0104, the fallback-device summaries from LLP 0117, and the separation of proprietary, tainted, clean-finding, and clean-implementation artifacts from LLP 0118. (LLP 0091 §§What Is Truly Existential Right Now, Recommended Attack Order; LLP 0104 §§Definitions, Required for Bar A; LLP 0117 §Recommendation; LLP 0118 §3.5 Artifact provenance rules.)

3. **Concerns**

1. **[blocking] The acceptance and activation state machine is not closed.**

   LLP 0137 acknowledges that an accepted LLP 0138 without LLP 0137 would permit Tier-3 native work without the new fail-closed contract, then delegates resolution to a future acceptance-time patch. At `332b358`, that patch is absent: LLP 0138 still permits native work “including Tier 3 stock-KMI modules” and allows native D6 without independently imposing the hardening precondition. Its terminal-outcome prose also says that without dual acceptance only LLP 0120 outcomes 1 or 4 are eligible, while the immediately following table permits outcomes 2, 3, or 4.

   LLP 0137 itself adds another ambiguity: its Summary makes the dated pivot dual-acceptance-dependent, while its activation matrix makes 0137-only acceptance bind a native-only deadline. That standalone row delegates lane allocation and operator scheduling to an unaccepted LLP 0138, leaving Active LLP 0134’s six-lane operating model in force. LLP 0138’s phone-only public-channel choices also omit the host-only/developer-preview outcome that LLP 0137’s pivot can require. (LLP 0137 §§Stock-KMI kernel-module contract, Dated closure and pivot gate; LLP 0138 §§Activation, ownership, and capacity, Outcomes required by 2026-08-19, Workstream A, Workstream F; LLP 0134 §Summary.)

   **Resolution criteria:** Land and review the complete atomic acceptance bundle before acceptance. It must contain one normative transition table covering every 0137/0138 acceptance combination, Tier-3 eligibility, LLP 0120 outcome, provisional state, and automatic conversion. Either require co-acceptance or make every standalone cell operationally self-contained. Add the missing host product-channel branch, absolute dates, LLP 0120 blob pin, authority notes, and post-window obligation carrier. Mechanically refuse acceptance when any element is absent.

2. **[blocking] The mandatory Tier-3 “necessity audit” is undefined.**

   “Necessity-audited” appears as a required property but has no operative definition. The r6 revision history nevertheless claims it was made a defined machine-checkable test. This is not cosmetic: the current closure is knowingly broad, while the loader and packager remain fail-open. Reviewers and implementers cannot determine whether the central kernel-context admission gate passed. (LLP 0137 §§Stock-KMI kernel-module contract, Revision history; LLP 0122 §D1b Display Module Closure Probe Snapshot.)

   **Resolution criteria:** Define either a precise `root-and-closure audit` or a genuinely stronger necessity test. At minimum, declare subsystem-specific root modules, give every root a rationale, derive the complete dependency graph across all source partitions, reject missing or unaccounted modules, require the runtime loaded set to equal the approved closure, and add positive and negative fixtures. If “necessity” is retained, specify controlled leave-one-root/module-out evidence; graph reachability alone does not prove runtime necessity.

3. **[blocking] The D6 and provisional-outcome semantics permit false positives.**

   The near-miss clause starts from “a genuine display success” and records “D6 technically demonstrated.” Display success is only one part of LLP 0120: D6 also requires Expose PID 1 without stock `/init`, keyboard echo, commands, persistent state across reboot and power cycle, recovery documentation, same-device evidence, and non-operator reproduction. Calling the result LLP 0120’s “intentionally descoped partial demo” is also wrong in both directions: display alone may be a partial demo, but a run satisfying all LLP 0120 requirements is D6 under LLP 0120 even if LLP 0137 separately denies substrate credit.

   Similarly, the stockcert oracle is explicitly a stock-Android boot and correctly described as non-credit, but the next sentence says a native display success “achieved this way” can convert to outcome 1 after hardening. A stock-Android oracle can never satisfy the Expose-PID1/no-stock-init requirement. (LLP 0137 §§Stock-KMI kernel-module contract, Dated closure and pivot gate; LLP 0120 §§Required, Interactive Text Input Contract, Done When.)

   **Resolution criteria:** Trigger the provisional state only when the pinned LLP 0120 contract was satisfied in full except for LLP 0137’s additional hardening precondition. Treat the stockcert run as evidence only; only a subsequent Expose-PID1 native replay may earn outcome 1. Record three independent fields—`llp0120_outcome`, `substrate_disposition`, and `hardening_status`—instead of overloading one label.

4. **[material] The stated module-source diagnosis is factually wrong.**

   LLP 0137 says `pcie-pdc.ko` and `qcom_glink_spss.ko` are absent “from the partition” and proposes excluding the known missing set. In the retained B4.1 OTA extraction, both exist under `vendor_dlkm`, appear in `modules.load`, and have `modules.dep` entries. They appear to be missing only from the selected vendor-ramdisk `VENDOR_MODULES_DIR`. The problem is incomplete multi-root resolution, not partition absence. Hard-coding their exclusion before the necessity audit could hide a real dependency. (LLP 0137 §Stock-KMI kernel-module contract; `scripts/build-nothing-phone-builtin-initramfs-boot-probe.sh`; `docs/nothing-phone-usb-host-static-findings.md`.)

   **Resolution criteria:** Model `vendor_boot`, `vendor_dlkm`, and `system_dlkm` as explicit source roots. Record build identity, partition, path, and digest for every module; resolve closure across all roots; and exclude modules only through the defined audit. Correct both the Decision and the misleading script comment.

5. **[material] Gate A’s execution and rights boundaries contradict their own ordering.**

   Gate A is called “entirely static and paper work,” and B0 is called the first vendor execution “of any kind.” Yet Gate A item 8 requires dynamic source-kernel, module-closure, boot, and isolation requalification, which executes proprietary kernel modules. The Tier-3 deliverable is due before the first reset-window phone run, while the document separately schedules a newly combined stockcert oracle and bus-side candidate before that deliverable under an exception nominally limited to “existing diagnostic artifacts.”

   Rights are also asymmetric: vendor userspace and the stockcert oracle require an affirmative modified-environment determination before execution, while Tier-3 modules and firmware require it only for D6 credit and may continue executing under the lab exception. Kernel-context vendor code should not receive the looser rule. (LLP 0137 §§Stock-KMI kernel-module contract, Vendor-island admission gates, Dated closure and pivot gate; LLP 0039 §§Licensing Implications Of Linux, Out-of-tree proprietary kernel modules are a bad fit.)

   **Resolution criteria:** Add an explicit authority matrix for Expose-native code, proprietary kernel modules/firmware, stock-Android oracle execution, and vendor-island userspace. Define B0 as the first vendor-island-userspace execution, enumerate any pre-hardening artifacts by hash and permitted delta, and require the appropriate rights determination before every new vendor-code execution.

6. **[material] The broker contract is internally inconsistent and underspecifies its sensitive inputs and physical outputs.**

   The no-bypass rule says the broker alone holds every real DRM fd and the island receives only typed RPC or a synthetic endpoint. The authority matrix nevertheless says a resident island may perform atomic-commit submission. Gate B0 requires rejecting an undeclared ioctl/property payload, while broker stage 1 is described as pass-through logging with “no enforcement.” Those statements do not define one implementable call path.

   The copy boundary also makes final display pixels vendor-visible without classifying them as sensitive. A resident island could observe prompts, messages, lock-screen content, or stale buffer contents. Conversely, allowing the island to supply panel-init, power, backlight, private-property, and retry sequences needs value and state validation, not merely an operation-name allowlist; arbitrary opaque DCS or brightness/timing values can wedge or potentially stress the panel. The primary/render-node, dma-buf, and fence map is also not reconciled with the direct Linux/Mesa model. (LLP 0137 §§Interface and isolation contract, Display authority matrix; LLP 0002 §2. Graphics and compositor; LLP 0016 §GPU access model; LLP 0089 §§What must stay native, What should not be compat-owned.)

   **Resolution criteria:** Make the broker the sole kernel-facing ioctl submitter. Define the island as producing only a typed, bounded mechanism request or state-machine IR. Make stage 1 default-deny at that schema boundary even if admitted operations are merely recorded. Specify ownership and lifetime for primary/render fds, buffers, dma-bufs, and fences. Restrict the spike to synthetic/non-sensitive frames; require zero-initialization and zeroization; and validate values, ranges, transition order, dwell, brightness, refresh, timeout, and retry limits with negative tests.

7. **[material] Cross-document reconciliation and the three-axis taxonomy are incomplete.**

   LLP 0059 supports manifests and hypothetical per-subsystem compatibility, but its concrete model assumes native rendering/input and compat modem/camera; its porting scaffold explicitly excludes GPU/display/touch from compatibility defaults. The display island is therefore a deliberate departure from 0059’s subsystem choice, not merely an instantiation of it. LLP 0039 is directly exceptioned but is absent from the acceptance-time authority-note list. LLP 0089 is named as an exception, but it should be included in the same acceptance reconciliation.

   The “three axes” table is also misdrawn: it calls the table `substrate_class`, although Tier 1–4 are the substrate classes and the table rows are mostly LLP 0059 support tiers. Reference/Supported also mean different things in LLPs 0059 and 0104. (LLP 0137 §§Permitted substrate tiers, Relationship to existing LLPs; LLP 0059 §§Summary, Per-Subsystem Compat Bridge Architecture, Structured device porting workflow, Device Compatibility Tiers; LLP 0039 §Recommendation; LLP 0089 §Recommended boundary; LLP 0104 §Definitions.)

   **Resolution criteria:** Explicitly record the display-specific departure in 0059, 0089, and 0039 authority notes. Rename the dimensions unambiguously—for example, `substrate_tier`, `support_tier_0059`, and `product_bar_0104`—and provide a mechanical Cartesian eligibility matrix rather than a single overloaded Posture table.

8. **[material] Outcome 2 is not currently a credible in-window execution plan.**

   No candidate capsule is named, and the obvious composer service is supported by static evidence only as a Binder front end above the still-unidentified lower SDM payload. The Decision then budgets roughly nineteen person-days before the unbudgeted source-config/KMI requalification, with at most nine calendar days between latest acceptance and Gate A conversion, a protected host workstream, at most two attended sessions per week, and only three display experiments. The document admits this is close to structurally foreclosed but still presents outcome 2 as a live branch. (LLP 0137 §§Option D, Vendor-island admission gates, Open questions, Aggregate budget honesty; LLP 0138 §§Activation, ownership, and capacity, Workstream A.)

   **Resolution criteria:** Either complete the static capsule/broker/config dossier before acceptance and publish a run ledger proving the work fits, or remove the island from this window and move it to a separately accepted successor experiment. The ledger must classify stockcert, bus-side, qualification, negative-test, and island runs against both experiment and attended-session caps. If outcome 2 remains live, Gate C should explicitly report memory, CPU, startup, active/idle power, frame latency/jitter, crash recovery, and dependency/update surface.

9. **[material] Load-bearing evidence is not pinned into the decision record.**

   I verified the Gate A Kconfig claim against the retained B4.1 stock config: `CONFIG_PID_NS`, `CONFIG_CGROUP_PIDS`, and `CONFIG_CFS_BANDWIDTH` are unset, while `CONFIG_CGROUP_BPF`, `CONFIG_NET_NS`, `CONFIG_SECCOMP_FILTER`, and `CONFIG_MODULE_SIG_PROTECT` are set. The claim is true, but the evidence is an external local artifact rather than a repository-pinned record. Likewise, the one-time native-budget waiver depends on a large living Draft display document without pinning its blob or exact qualifying runs. (LLP 0137 §§Vendor-island admission gates, Dated closure and pivot gate; display-path decision §§Decision, Console Substrate.)

   **Resolution criteria:** Commit a small provenance record containing the stock build and kernel identities, extraction procedure, relevant config lines, and config digest. Pin the display-decision blob and enumerate the exact run IDs satisfying the one-time waiver in the acceptance bundle.

4. **Suggestions**

The following are non-blocking improvements once the concerns above are resolved:

- Split the document into an umbrella Decision, a persistent Tier-3 Spec, and a device/window-specific island Experiment Plan. Enforce all-or-none acceptance through explicit dependencies and one acceptance commit. The activation matrix already demonstrates that these components have different operative timelines; one 1,199-line file is not the only way to prevent partial acceptance. (LLP 0001 §Large RFCs.)

- Make the broker’s interface a small declarative display-transition IR. A stock-side trace compiler can emit that IR, the broker can validate and replay it, and a native implementation can progressively replace vendor-produced transitions.

- Apply hardware-in-the-loop delta debugging to the stock trace: remove or coalesce operations until the minimal successful panel transition remains. This could turn the stock stack into a sequence oracle rather than a permanent runtime dependency.

- Generate the 0137 outcome record, 0138 terminal outcome, current-state update, authority notes, and successor deadlines from one machine-readable transition record. That would prevent the prose state machines from drifting again.

- Use separate terms for “LLP 0120 behavior achieved,” “substrate admitted for project credit,” and “device eligible for promotion.” Calling all three “D6 success” obscures independent decisions.

5. **Open questions**

1. What exact executable or library entry point is the candidate capsule, and what is its complete ELF, `dlopen`, IPC, file, property, and device dependency closure?

2. Can that candidate operate without a real DRM fd? If not, is there a realistic library-level interception point, or would the proposed proxy require a virtual DRM implementation larger than the spike?

3. What operation is actually missing between accepted KMS state and sustained scanout, and is it reachable from ordinary userspace rather than TrustZone, hypervisor, or hw-fence state?

4. Which modules are function-specific roots, which source partition supplies each module, and what empirical standard makes a root “necessary”?

5. Can the required namespace/cgroup configuration delta preserve the stock KMI and protected-module path, and what proven pre-module evidence sink survives a rejection?

6. What exact pixel, buffer, dma-buf, fence, and crash-recovery contract applies to resident and handoff variants?

7. What legal facts authorize extraction and modified-environment execution of each module, firmware image, and userspace component, and can a second operator lawfully obtain them?

8. Does the project truly intend to fund a viable island attempt in this window, or is Gate A meant to provide a fast, documented failure before a native-only pivot?

9. If outcome 3 fires, which acquirable mainline-friendly target and which host/developer artifact become schedule-driving, and who owns their acceptance decisions?

10. Can a Tier-3 display kernel stack ever qualify for the intended Reference meaning, or must such a device remain bootstrap/research until an open or portable driver path exists?

6. **Readiness verdict**

VERDICT: NOT READY

The architectural direction is sound, evidence-aware, and worth preserving, but r6 has unresolved blocking defects in its acceptance state machine, Tier-3 admission predicate, and D6 outcome semantics. The broker, execution authority, module provenance, cross-document reconciliation, and in-window feasibility also retain material gaps. These are acceptance-quality issues, not optional polish.

### Orchestrator verification notes (round 6)

Spot-checks and disposition (this review ran against r6; r7 had already partly addressed its blocking-1 before this landed, and r8 addresses the rest):

- **Blocking 3 (false-positive D6 semantics) is correct and important.** r6's near-miss clause said "genuine display success" → "D6 technically demonstrated," but LLP 0120 D6 requires the full contract (Expose PID 1, keyboard echo, commands, persistence, recovery, non-operator reproduction), and the stockcert oracle boots *stock Android* so it can never satisfy Expose-PID-1. r8 fixes both: the provisional state triggers only when the full pinned LLP 0120 contract is met except the hardening precondition, and a stockcert run is evidence only — outcome 1 requires a subsequent Expose-PID-1 native replay. ✔
- **Material 4 (`pcie-pdc.ko`/`qcom_glink_spss.ko`):** the reviewer says both exist in `vendor_dlkm` in the retained B4.1 OTA and are missing only from the selected vendor-ramdisk dir, so it is incomplete multi-root resolution, not partition absence. This is an out-of-repo claim the orchestrator could not fully verify (no `docs/` artifact confirms it; the build script comment asserts the opposite). r8 takes the defensively-correct path regardless: it stops asserting partition-absence and routes the exclusion through a multi-root (`vendor_boot`/`vendor_dlkm`/`system_dlkm`) necessity audit. ⚠→ addressed
- **Material 5 (Gate A item 8 executes modules vs "entirely static"):** correct — the source-kernel config-delta requalification loads stock-KMI modules (kernel-context execution). r8 narrows the "no vendor code executes during Gate A" invariant to *vendor-island userspace* and classifies item-8 requalification as Tier 3 module execution governed by the Tier 3 contract and its rights determination *before* execution. ✔
- **Blocking 2 (necessity-audit):** r6 did add a definition, but the reviewer wants graph-reachability distinguished from runtime necessity for all roots; r8 strengthens the test accordingly. ✔
- **Blocking 1 residuals (0138 terminal-outcome prose vs table; Summary vs activation matrix; host-only public channel):** addressed in r8 and in LLP 0138. ✔
- **Kernel-config Kconfig claim re-verified by the reviewer** against the retained stock config (PID_NS/CGROUP_PIDS/CFS_BANDWIDTH unset; CGROUP_BPF/NET_NS/SECCOMP_FILTER/MODULE_SIG_PROTECT set) — matches the orchestrator's round-5 verification. ✔
- Materials 6/7/9 (broker stage-1 default-deny + value validation + sensitive frames; 0039/0089 authority notes + axis naming; provenance pinning) are all legitimate; addressed in r8.

No decisive factual claim was found incorrect except the contested Material 4, which r8 sidesteps by not asserting the disputed fact.


## Round 7 — 2026-07-20

- **Family:** OpenAI (Codex)
- **Provider/runtime:** OpenAI Codex CLI v0.144.6 (`codex exec`), model `gpt-5.6-sol`, reasoning effort `ultra`, sandbox `read-only`, approval `never`, session id `019f8353-8799-7920-9ac1-98a43c4f9527` (fresh session)
- **Date:** 2026-07-20
- **Revision under review:** `llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md` r8, commit `7977222` (with co-revised LLP 0138). Fable round 7 had already advanced 0137 to r9 when this landed; its findings are folded into r10.
- **Redaction:** none — read-only CLI against the local repository, per explicit human invocation of `/llp-super-refine`
- **Method:** same brief as prior rounds plus the independence rule forbidding `llp/reviews/0137-*` and an explicit instruction to verify LLP 0138's independent Tier 3 adoption; the reviewer states it did not consult prior artifacts. Not shown the round-7 Fable review.

### Verbatim review

1. **Overall assessment**

The core proposal is a good idea. Separating Expose’s product architecture from a temporary device-enablement substrate is the right abstraction, and the preference ordering—mainline/native first, stock-KMI as a named exception, vendor userspace only behind an explicit boundary—is materially better than either pretending mainline support already exists or quietly growing an Android-shaped base system. The portable interface, host implementation, conformance-suite requirement, and dated pivot are particularly sound.

The implementation and historical claims are mostly accurate. I verified the current fail-open module loader, warn-and-skip dependency packaging, default disabling of module-signature protection, the 170-module mixed closure, the fbcon/KMI failure, and the accepted-but-not-visible DRM path. I also verified the required special point: LLP 0138 really does contain an independently adopted Tier 3 fail-closed section and repeats it in its acceptance checklist. However, that section is not equivalent to LLP 0137’s contract, and 0138’s near-miss language directly contradicts LLP 0137 and LLP 0120.

Consequently, r8 is not yet a coherent or acceptance-ready plan. The best near-term shape is effectively Option C-minus: land Tier 3 hardening, run the two native evidence candidates, preserve host-driven product progress, and pivot on schedule. Keep the island architecture as a pre-reviewed contingent path, but activate it only after a concrete capsule, lawful reproduction path, complete brokerability analysis, and capacity-backed schedule exist.

2. **Strengths**

- The architectural separation is clear and principled. [0137 § Summary](</Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:11>) keeps mainline Linux and Expose-owned policy as the destination while allowing a replaceable bootstrap substrate. This is a defensible, explicitly bounded exception to [LLP 0002 § Kernel: Linux](</Users/ccheever/projects/expose/llp/0002-expose-os-architecture.rfc.md:55>), [LLP 0016 § Kernel foundation](</Users/ccheever/projects/expose/llp/0016-key-decisions-log.decision.md:108>), and [LLP 0039 § Out-of-tree proprietary kernel modules](</Users/ccheever/projects/expose/llp/0039-kernel-foundation-rationale.research.md:171>), rather than an implicit reversal.

- The tier discussion avoids the dangerous assumption that a lower-numbered tier is necessarily safer. [0137 § Permitted substrate tiers](</Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:249>) correctly observes that Tier 3 places proprietary code in kernel context and can have a larger attack-surface delta than one tightly confined userspace executable.

- The Tier 3 contract is unusually concrete. Its identity tuple, empirical necessity audit, exact loaded-set requirement, negative fixtures, durable pre-module evidence, OTA invalidation, and explicit exit owner are strong requirements. Its diagnosis of current code is correct: [`load_stage0_vendor_modules()`](</Users/ccheever/projects/expose/src/phase0/nothing-builtin-init/expose-init.c:2635>) records failures but cannot propagate them, the [initramfs builder warns and skips missing modules](</Users/ccheever/projects/expose/scripts/build-nothing-phone-builtin-initramfs-boot-probe.sh:951>), and the [source-kernel builder disables `MODULE_SIG_PROTECT` by default](</Users/ccheever/projects/expose/scripts/build-nothing-phone-source-kernel-boot-probe.sh:312>).

- The vendor-island admission sequence is thoughtfully fail-closed. [0137 § Vendor-island admission gates](</Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:472>) separates static analysis, non-credit execution, creditable execution, and outcome credit. The no-real-DRM-fd topology, typed state-machine IR, value/range/order/dwell enforcement, negative tests, and broker-death behavior in [§ Interface and isolation contract](</Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:615>) address the important fact that seccomp and device-node filtering cannot inspect nested atomic DRM payloads.

- The proposal is appropriately skeptical of its own hypotheses. It acknowledges that DRM state releases on fd close, treats one-shot handoff as unproven, makes secure-world localization cancel the island, and treats the stockcert path as evidence rather than D6. That matches the actual display record, including the broad 170-module closure and fbcon/KMI result in [the display decision § Evidence](</Users/ccheever/projects/expose/docs/nothing-phone-4a-pro-display-path-decision.md:99>).

- The distinction between LLP 0133’s earlier fallback triggers and LLP 0136’s later conjunctive decision gate is accurate. Compare [LLP 0133 § Why we don’t just run the vendor HAL](</Users/ccheever/projects/expose/llp/0133-vendor-hal-and-learning-the-dance.explainer.md:145>) with [LLP 0136 § Decision gates](</Users/ccheever/projects/expose/llp/0136-most-plausible-nothing-phone-launch-attempt.research.md:693>). LLP 0137 clearly owns its substituted, time-bounded decision.

- The dated closure and shipping boundaries are valuable. [0137 § Dated closure and pivot gate](</Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:807>) resists open-ended probing, while [§ Replacement and shipping rules](</Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:1055>) correctly separates laboratory execution, redistribution, provenance, promotion, and supported-device claims.

3. **Concerns**

- **Blocking — LLP 0138’s independent adoption exists, but it does not independently carry the contract that LLP 0137 says it does.**

  **Evidence:** [0138 § Tier 3 stock-KMI fail-closed precondition](</Users/ccheever/projects/expose/llp/0138-project-convergence-reset.plan.md:52>) does contain a real independent gate, and [its acceptance checklist](</Users/ccheever/projects/expose/llp/0138-project-convergence-reset.plan.md:643>) confirms that it binds in native-only mode. That closes the most obvious activation hole. But it leaves “necessity-audited” undefined and omits 0137’s detailed multi-root and empirical-necessity mechanics, source/license/provenance classification, taint and attack-surface record, execution-rights determination, update/security owner, and replacement/demotion/retirement gate. This conflicts with 0137’s claim that the clauses are “identical in substance” in [§ Stock-KMI kernel-module contract](</Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:414>). In the 0138-only activation cell, an operator could therefore label the existing broad closure “necessity-audited” without satisfying 0137’s defined test.

  **Resolution criterion:** Make the 0138-only contract self-contained by incorporating every load-bearing Tier 3 obligation, or move the common contract into a separately Accepted Spec that both documents normatively adopt. If only the immediate fail-closed subset is meant to match, say that precisely and remove “identical in substance.”

- **Blocking — the cross-document near-miss and deadline state machine is contradictory.**

  **Evidence:** [0137’s near-miss clause](</Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:439>) correctly requires full LLP 0120 D6 and says display-only is outcome 3. [LLP 0120 § Done When](</Users/ccheever/projects/expose/llp/0120-fastest-path-to-d6-on-device-shell.plan.md:997>) likewise says a partial result is not D6. In contrast, [0138’s Tier 3 clause](</Users/ccheever/projects/expose/llp/0138-project-convergence-reset.plan.md:73>) triggers on merely “native display success,” calls it both a partial demo and “D6 technically demonstrated,” and claims this mirrors 0137. Its [terminal-outcome table](</Users/ccheever/projects/expose/llp/0138-project-convergence-reset.plan.md:248>) contains no provisional row, despite 0137 saying it does. LLP 0137 also reintroduces the display-only threshold in its August 5 missed-hardening rule: “with no display success” and “unless a native display success” in [§ Stock-KMI contract](</Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:406>).

  **Resolution criterion:** Use one state machine in both documents: only full LLP 0120 D6 may enter the seven-day provisional state; display-only remains LLP 0120 partial/outcome 3. Add the three fields—`llp0120_outcome`, `substrate_disposition`, and `hardening_status`—and the provisional row to 0138’s authoritative table. Rewrite the August 5 rule so mere display success never preserves credit.

- **Material — the supposedly exhaustive module-source root set is incomplete.**

  **Evidence:** [0137 § Stock-KMI contract](</Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:312>) defines “all module source partitions” as `vendor_boot`, `vendor_dlkm`, and `system_dlkm`. But [LLP 0120 § Path B Preparation](</Users/ccheever/projects/expose/llp/0120-fastest-path-to-d6-on-device-shell.plan.md:217>) explicitly requires inspecting `vendor_kernel_boot` as well. The existing false “not packaged” comment about `pcie-pdc.ko` and `qcom_glink_spss.ko` illustrates why fixed-root assumptions are dangerous: both files exist in the extracted `vendor_dlkm` material.

  **Resolution criterion:** Derive module roots from a boot-chain inventory rather than a fixed three-item list. Explicitly inspect `vendor_kernel_boot`, all vendor ramdisk fragments, every discovered `*_dlkm` partition, and relevant `init_boot`/load metadata; record affirmative evidence when a potential root is absent or non-module-bearing.

- **Material — a written exception is too weak for disabling module-signature protection on a creditable Tier 3 run.**

  **Evidence:** Both [0137](</Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:372>) and [0138](</Users/ccheever/projects/expose/llp/0138-project-convergence-reset.plan.md:52>) allow `CONFIG_MODULE_SIG_PROTECT` to be disabled through a narrow written exception without confining that exception to non-credit diagnostics. Yet [LLP 0114’s M5 evidence](</Users/ccheever/projects/expose/llp/0114-nothing-phone-temporary-boot-probe-cross-machine-plan.plan.md:471>) demonstrates that the stock-certificate path boots successfully with protection preserved. `MODULE_SIG_PROTECT` is also protected-import/export enforcement informed by signature status, not strict `MODULE_SIG_FORCE`-style rejection of every unsigned module; “authenticates stock modules” risks overstating the protection.

  **Resolution criterion:** Require `MODULE_SIG_PROTECT` for every creditable Tier 3 run. Permit disabling it only for named, attended, expiring, non-credit diagnostics. Describe its actual guarantee precisely and test both protected-symbol denial and the expected `sig_ok` classifications.

- **Material — the privacy rule makes outcome 2 literally unable to satisfy D6.**

  **Evidence:** [0137 § Interface and isolation contract](</Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:693>) permits only synthetic frames and explicitly prohibits prompts or messages. But [Gate C](</Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:591>) requires the full LLP 0120 contract, whose [Interactive Text Input Contract](</Users/ccheever/projects/expose/llp/0120-fastest-path-to-d6-on-device-shell.plan.md:53>) requires a visible prompt, per-keystroke echo, status text, commands, and results.

  **Resolution criterion:** Either remove compatibility outcome 2, or define a narrow “synthetic D6 test-frame profile” allowing only a fixed banner, fixed prompt, allowlisted commands/token, echoed test input, and non-sensitive results. Require arbitrary application/private content to remain denied and add a negative conformance test for it.

- **Material — execution-rights authorization is not uniform across Tier 3 diagnostics.**

  **Evidence:** The Tier 3 deliverable requires an owner-signed rights determination only “additionally” for D6 credit, while [Gate A’s requalification](</Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:480>) requires it before module execution and the [stockcert oracle](</Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:929>) requires it before its diagnostic run. The general expiring lab exception does not say whether ordinary proprietary-module diagnostics require the same authorization.

  **Resolution criterion:** State one rule: the owner-signed lawful-source and modified-environment execution determination is required before any proprietary module, firmware, or userspace artifact executes. Creditability adds hardening and reproduction requirements; it does not create the underlying right to execute.

- **Material — the persistent policy has neither a guaranteed carrier nor a stable taxonomy.**

  **Evidence:** [0137 § Scope and document type](</Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:42>) says the Tier 3 and provenance rules persist while the substrate exists. Yet [§ Dated closure](</Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:826>) permits 0137 to be superseded or tombstoned without requiring an already-Accepted successor to carry that persistent core; LLP 0000 defines Tombstoned as [no longer current guidance](</Users/ccheever/projects/expose/llp/0000-linked-literate-programming.explainer.md:169>). The policy also normatively imports mutable Draft documents—LLPs 0059, 0089, and 0104. Its claim that the 0059 support tiers and 0104 product bars form a mechanical full Cartesian product is doubtful: both classifications encode daily-driver maturity, feature completeness, maintenance, and supportability.

  **Resolution criterion:** Atomically accept a durable substrate-contract Spec, or prohibit superseding/tombstoning 0137 while any Nothing Tier 2–4 substrate remains unless an already-Accepted successor carries every persistent obligation. Pin or accept imported definitions and provide an admissibility/mapping table for 0059 tiers versus 0104 bars rather than asserting unrestricted Cartesian combinations.

- **Material — the island branch is not currently an executable, capacity-backed plan.**

  **Evidence:** Gate A still lacks a named capsule and lower payload. The repository’s composer analysis classifies the obvious service as a Binder front end without a concrete lower operation in [the static closure record](</Users/ccheever/projects/expose/docs/d6-fleet/runs/20260504T112424Z-n-silver-gralloc-qos-composer-static.md:63>), and no broker implementation exists. LLP 0137 itself totals approximately nineteen person-days before the required kernel-config/KMI requalification, with most prerequisites due inside nine calendar days, two attended sessions per week, and a protected host workstream; it therefore calls the path “close to structurally foreclosed” in [§ Dated closure](</Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:944>).

  **Resolution criterion:** Either make Option C-minus the actual window decision—Tier 3 hardening, native oracles, replay, and host pivot—and defer island execution to a successor Decision, or supply before acceptance a named capsule, dependency closure, interception point, lawful second-operator path, resource-loaded schedule, and evidence that Gate A can fit without borrowing protected capacity.

- **Material — the acceptance-time factual spine required by the proposal is not present at commit `7977222`.**

  **Evidence:** [0137 § Dated closure](</Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:866>) requires committed stock identity, extraction procedure, Kconfig lines and digest, display-decision blob, waiver run IDs, a pre-drafted acceptance diff, and an empty outcome record. Those artifacts are not in the repository. I independently verified the Kconfig facts against the local stock-config artifact with SHA-256 `f21f8de739dc13dd5af6fda290ab62322968836af5133f4cb32c02c1a4f6ff18`, but another reviewer cannot reproduce that verification from the commit.

  **Resolution criterion:** Land the provenance record, exact evidence pins, ready-to-review authority-note diff, and schema-valid blank outcome record before acceptance or in the same atomic acceptance change, then re-run the clause and evidence audit.

4. **Suggestions**

- Split the persistent tier/manifest/isolation contract into a Spec and keep the expiring experiment schedule in a short Decision or Plan. The current fused form is maintainable only for the window; splitting is non-blocking once atomic precedence is explicit.

- Define JSON Schemas for the Tier 3 manifest, island manifest, evidence record, and outcome record. CI should validate the activation/outcome state machine and reject ambiguous or impossible combinations.

- Turn the broker into a trace-to-policy compiler: capture typed stock-side operations, compile the observed state machine into a default-deny policy, replay it deterministically through Expose-owned code, and fuzz forbidden transitions. This preserves native-migration value even if the island never executes.

- Investigate a clean-room `libdrm` shim translating vendor-library calls into typed broker RPC as the interception point. Static evidence suggests this may fit `libsdmdal`/`libsdedrm`, but direct `ioctl` users in the closure must be treated as explicit disproofs rather than silently bypassing it.

- Pre-assign LLP 0138’s three experiment slots among stockcert, bus observation, native replay, and the possible island. Currently four possible activities compete for three slots.

- Name the second reader required by the acceptance process, rather than leaving “one named second reader” as an unfilled role.

- Fix the stale build-script comment claiming the two cross-root modules are not packaged, and add a regression fixture proving cross-root dependency resolution.

5. **Open questions**

1. What exact executable or library is the candidate capsule, what lower payload does it generate, and where can every DRM open/ioctl be intercepted without giving it a real fd?

2. Is there a lawful artifact path for the required second operator? If not, should outcome 2 be removed now as unreachable?

3. What is the complete module-bearing boot-chain inventory for this device, including `vendor_kernel_boot` and ramdisk fragments?

4. Can the required namespace/cgroup config delta preserve stock KMI, protected-symbol behavior, and the complete curated module closure?

5. Which pre-module evidence sink is demonstrably durable before the rejected module closure loads?

6. Which three experiments occupy LLP 0138’s fixed budget, and which activity is dropped if the stockcert or bus preflight consumes a slot?

7. Can stockcert instrumentation reliably capture nested atomic DRM payloads and user-pointer data, or only ioctl numbers and return paths?

8. What is the canonical mapping between LLP 0059 support tiers and LLP 0104 product bars, and which combinations are invalid?

9. Who owns the persistent successor contract, and what exact acceptance invariant prevents it from being orphaned when 0137 closes?

10. What provisional mainline-friendly target is actually accessible if the August 19 pivot fires?

6. **Readiness verdict**

VERDICT: NOT READY

The proposal’s core architecture is sound, and LLP 0138 does explicitly adopt a Tier 3 fail-closed precondition, but the documents do not yet form one coherent safety and outcome contract. The incomplete 0138-only contract, contradictory near-miss semantics, omitted module root, signature-protection waiver, impossible privacy/D6 combination, unstable persistent carrier, and unexecutable island schedule are unresolved material concerns. These are correctable without abandoning the main idea, but they must be resolved before acceptance.

### Orchestrator verification notes (round 7)

Spot-checks and disposition (r10 addresses these):

- **Blocking 1 ("identical in substance" overstated):** correct — LLP 0138's adopted clause was a summarized subset, not 0137's full multi-root/provenance/rights/retirement contract. r10 has LLP 0138 adopt 0137's full Tier 3 contract **by reference** and drops the "identical in substance" phrasing. ✔
- **Blocking 2 (cross-document near-miss contradiction):** correct — 0138's near-miss mirror triggered on "native display success" and said "D6 technically demonstrated," contradicting 0137's corrected full-LLP-0120 requirement; 0138's terminal table lacked the provisional row; and 0137's Aug-5 rule still said "no display success." r10 fixes all three: 0138's mirror requires full LLP 0120 D6, adds the provisional row and three fields, and 0137's Aug-5 rule now reads "no qualifying LLP 0120 D6." ✔
- **Material 3 (module root set incomplete):** confirmed against LLP 0120 (lines 219/379/458 list `vendor_kernel_boot` plus ramdisk fragments as roots). r10 derives roots from a boot-chain inventory rather than a fixed three-item list. ✔
- **Material 4 (SIG_PROTECT waiver too weak):** correct — r10 requires `MODULE_SIG_PROTECT` for every creditable Tier 3 run, permits disabling only for named non-credit diagnostics, and states the guarantee precisely (protected import/export enforcement informed by `sig_ok`, not `MODULE_SIG_FORCE`-style rejection). ✔
- **Material 5 (synthetic-frames vs. LLP 0120 text contract):** a real contradiction introduced in r8 — Gate C requires LLP 0120's visible prompt / keystroke echo / commands, which the synthetic-non-sensitive-frame rule forbade. r10 defines a narrow "synthetic D6 test-frame profile" (fixed banner, fixed prompt, allowlisted commands/token, echoed test input, non-sensitive results) with arbitrary app/private content still denied and a negative test. ✔
- **Material 6 (rights determination not uniform):** r10 states one rule — owner-signed rights determination before ANY proprietary module/firmware/userspace execution; creditability adds hardening+reproduction only. ✔
- **Material 7 (persistent carrier + taxonomy):** r10 prohibits superseding/tombstoning 0137 while any Nothing Tier 2–4 substrate remains unless an Accepted successor carries every persistent obligation, and replaces the "full Cartesian" claim with a mapping-table requirement. ✔
- **Material 8 (island not capacity-backed):** the reviewer's recommended resolution ("make Option C-minus the actual window decision") is what r9's contingent island authorization implements. ✔
- **Material 9 (acceptance-time factual spine not committed):** these (provenance record, blob pins, pre-drafted acceptance diff, blank outcome record) are acceptance-bundle deliverables the Decision already assigns to acceptance time; the document remains in Draft/Review, so they are correctly pending. r10 keeps them as explicit acceptance requirements. The reviewer independently re-verified the Kconfig facts (stock-config SHA-256 `f21f8de7…`), matching the orchestrator's earlier verification.

No decisive factual claim was found incorrect; the contested `pcie-pdc`/`qcom_glink_spss` point is handled by r8's multi-root reframing, which r10 extends to the full boot-chain inventory.


## Round 8 — 2026-07-20

- **Family:** OpenAI (Codex)
- **Provider/runtime:** OpenAI Codex CLI v0.144.6 (`codex exec`), model `gpt-5.6-sol`, reasoning effort `ultra`, sandbox `read-only`, approval `never`, session id `019f836a-60e9-7841-a1b6-ac7bd9885223` (fresh session)
- **Date:** 2026-07-20
- **Revision under review:** `llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md` r10, commit `dd06baa` (with co-revised LLP 0138)
- **Redaction:** none — read-only CLI against the local repository, per explicit human invocation of `/llp-super-refine`
- **Method:** same brief as prior rounds plus the independence rule and an instruction to verify 0137↔0138 consistency; the reviewer states it did not consult prior artifacts. Not shown the round-8 Fable review.
- **Verdict:** NOT READY (the round-8 Fable review independently returned READY on the same revision; the two disagreed, so r10 did not converge and r11 addresses Codex's findings)

### Verbatim review

1. **Overall assessment**

The strategic core is sound. Treating mainline Linux as the destination while permitting tightly bounded bootstrap substrates is more pragmatic than either abandoning the Nothing hardware immediately or quietly turning Android/GKI into the permanent platform. The native-first budget, host-product decoupling, explicit pivot dates, and refusal to let a vendor island own product policy are all good decisions.

LLP 0137 is also unusually honest about the evidence. Its display, KMI, signature-policy, and kernel-configuration claims check out against the referenced documents and current code. In particular, the current loader really is fail-open, dependency expansion really does warn-and-skip missing modules, runtime module-manifest verification is absent, and the relevant build scripts default to disabling `MODULE_SIG_PROTECT`. The document acknowledges rather than conceals these defects.

The native/Tier 3/pivot portion is substantially stronger than the island plan. The latter has no concrete candidate capsule, is admitted to require roughly nineteen person-days plus an unbudgeted kernel requalification inside a much smaller window, and contains an authority contradiction around who submits DRM ioctls. I would simplify the decision toward its own Option C-minus: accept the native hardening and dated pivot now, while deferring vendor execution until a static candidate and brokerability packet exist.

Most importantly, LLP 0138 does textually and explicitly adopt the Tier 3 fail-closed precondition on its own authority. That required adoption is present. It is not, however, stable or semantically coherent: it imports a mutable Draft by reference and contradicts LLP 0137 and LLP 0120 about the near-miss state. Those are blocking defects in the very dependency intended to close the fail-closed activation gap.

2. **Strengths**

- The proposal correctly separates product architecture from bootstrap substrate and keeps mainline Linux as the destination. This is a defensible, explicitly bounded departure from LLP 0002 §“Kernel: Linux,” LLP 0016 §“Kernel foundation: mainline Linux,” and LLP 0039 §“Out-of-tree proprietary kernel modules are a bad fit,” rather than an accidental platform rewrite. (LLP 0137 §§“Scope and document type,” “Mainline is the destination, not a prerequisite for every bootstrap image.”)

- The evidence synthesis is accurate. The 170-module set is indeed a broad display/touch/GPU/etc. closure containing `goodix_fp.ko`; fbcon/VT configuration broke KMI for four modules while the stock-KMI configuration loaded the full set; accepted KMS commits did not produce scanout; and the DRM-fd lifetime and `num_bl_frames` interpretations match the display record and LLP 0120. (LLP 0137 §§“Context,” “Stock-KMI kernel-module contract,” “Interface and isolation contract”; display decision §§“Silver/Linux D1b Module-Closure Probes,” “Silver/Linux DRM Smoke Renderer”; LLP 0120 §“D3. Display Up.”)

- The Tier 3 contract recognizes the right hazards: multi-root boot-chain inventory, necessity rather than mere dependency closure, exact identity tuples, preserved signature protection, negative tests, provenance, durable failure evidence, and explicit maintenance ownership. Its statement that the current implementation does not comply is correct. In [`expose-init.c`](/Users/ccheever/projects/expose/src/phase0/nothing-builtin-init/expose-init.c:2635), module failures are counted but do not abort the subsequent boot path; the initramfs builder warns and skips missing dependency entries; and both relevant builders default `DISABLE_MODULE_SIG_PROTECT=1`. (LLP 0137 §“Stock-KMI kernel-module contract.”)

- The vendor-island security model is directionally strong: no real DRM fd in vendor code, typed bounded IR, separate broker identity, default-deny operations, source/configuration provenance, synthetic non-sensitive D6 frames, and Expose ownership of composition, timing, frame identity, recovery, and policy. This meaningfully respects LLP 0089 §§“What must stay native” and “What should not be compat-owned,” even while declaring a bounded exception. (LLP 0137 §§“Vendor-island admission gates,” “Interface and isolation contract,” “Policy that must remain Expose-owned.”)

- The proposal does not launder reverse-engineered or vendor artifacts into unexplained project assets. Its provenance and execution-rights requirements are consistent with LLP 0118 §“Artifact provenance rules,” and its operator/recovery controls align with LLP 0134’s safety posture. (LLP 0137 §§“Stock-KMI kernel-module contract,” “Vendor-island admission gates,” “Replacement and shipping rules.”)

- The outcome machinery is unusually disciplined. The absolute dates, automatic conversion, three independent outcome fields, seven-day near-miss tail, and “one more probe” prohibition are all good defenses against endless hardware investigation. LLP 0137’s own near-miss table correctly distinguishes `llp0120_outcome = D6 achieved` from an outstanding hardening obligation. (LLP 0137 §“Dated closure and pivot gate”; LLP 0120 §“Done When.”)

- The document is candid that LLP 0133’s runtime reopening trigger and LLP 0136’s conjunctive decision gate have not fired, and that it is substituting an opportunity-cost deadline. That is a legitimate Decision, provided it is described exactly as such. (LLP 0137 §“Context”; LLP 0133’s trigger discussion; LLP 0136’s fallback-decision gate.)

- The product-facing host implementation and shared conformance suite keep product development from waiting for phone hardware and reflect the useful part of LLP 0059’s Treble analysis. (LLP 0137 §§“Conformance suites,” “Product development must remain substrate-independent”; LLP 0059 §“Lessons from Android Treble.”)

3. **Concerns**

- **Blocking — LLP 0138’s independent Tier 3 adoption is present but not durable.** LLP 0137’s 0138-only activation cell depends on LLP 0138 independently carrying the complete Tier 3 contract. LLP 0138 §“Tier 3 stock-KMI fail-closed precondition” does say exactly that, but it imports “LLP 0137’s full … contract” without a commit, blob hash, anchor, or bounded section range. In that activation cell LLP 0137 remains unaccepted and may be revised or tombstoned. The imported text is also partly self-referential: it says “in every state where this Decision is operative” and explains how LLP 0138 closes LLP 0137’s gap. LLP 0137 itself recognizes this class of defect when it requires the Draft LLP 0120 contract to be pinned by blob.  
  **Resolution criterion:** Extract the technical Tier 3 contract into a self-contained normative Spec accepted or pinned atomically with both documents. Alternatively, pin the exact 0137 blob and exact section boundaries in LLP 0138, define how “this Decision” and schedule-relative language are substituted under LLP 0138 authority, and name that pinned contract as the surviving carrier if LLP 0137 is tombstoned.

- **Blocking — LLP 0138 contradicts the governing near-miss semantics.** LLP 0138 §“Tier 3 stock-KMI fail-closed precondition” first says an unhardened Tier 3 run “cannot satisfy any LLP 0120 terminal outcome,” then defines a near miss whose prerequisite is that the full LLP 0120 D6 contract has been satisfied. Its §“Terminal outcome” table labels the LLP 0120 result itself “Provisional” until hardening lands. LLP 0120 §“Done When” makes D6 one of its terminal outcomes, while LLP 0137 correctly records `llp0120_outcome = D6 achieved`, `substrate_disposition = Expose-native-userspace`, and `hardening_status = outstanding`.  
  **Resolution criterion:** Amend LLP 0138 to say that the run may establish LLP 0120 D6, but cannot earn final substrate/outcome-1 credit until Tier 3 hardening and revalidation finish. Its terminal table must record `D6 achieved` in the LLP 0120 field and place provisionality solely in the aggregate disposition/hardening fields.

- **Material — the Tier 3 deadline and lab-exception rules are not operationally aligned across activation states.** LLP 0137 §“Stock-KMI kernel-module contract” specifies completion before the first reset-window run and no later than 2026-08-05, with the diagnostic exception expiring on that date. LLP 0138 calls day 3 a target but says the 2026-08-05 date governs only if LLP 0137 is also accepted. Tier 3 hardening is then absent from LLP 0138 §“Workstream B,” §“Days 1–3,” and §“Success criteria.” LLP 0138’s local exception also says only “attended, non-credit,” omitting the named/expiring requirement, prior execution-rights determination, and signature-policy limits.  
  **Resolution criterion:** State one rule for every LLP 0138 activation state: day 3 is the target, 2026-08-05 is the hard cutoff and exception expiry, and no run is authorized merely because it is attended and non-credit. Add the complete Tier 3 deliverable, owner, four-person-day ceiling, negative-test evidence, and failure consequence to Workstream B, Days 1–3, and Success criteria.

- **Material — the DRM broker topology contradicts the authority matrix.** LLP 0137 §“Interface and isolation contract” says the broker holds every real DRM fd and is the sole kernel-facing ioctl submitter; vendor code can emit only typed IR. The subsequent display authority matrix nevertheless says a resident island may perform the steady-state atomic-commit “submission mechanism.” A real atomic submission is a DRM ioctl, which the island cannot perform under the declared no-bypass topology.  
  **Resolution criterion:** State unambiguously that the island may only propose bounded typed state-machine operations. The broker alone constructs, validates, and submits every ioctl. Add conformance tests proving vendor processes cannot open, inherit, receive through `SCM_RIGHTS`, or issue ioctls on a real DRM fd.

- **Material — the Tier 3 contract has unresolved mechanical edge cases.** First, “abort” requires durable evidence before recovery and the negative suite must test evidence-write failure, but only one proven pre-module sink is required. If that sink fails, both requirements cannot be met. Second, “runtime loaded set equals approved closure” lacks set and lifetime semantics: D6 can require audited display, USB/input, storage, a bootstrap tranche, and Expose helper modules, while later kernel autoload could change the set after its initial verification. Third, the rule requiring a signed determination before *any* proprietary firmware executes is literally broader than Expose-controlled loading and can include unavoidable pre-Stage0 bootloader, secure-world, or device firmware.  
  **Resolution criterion:** Define fallback behavior when every durable sink fails, or require two independent evidence paths. Define the approved set as an explicit union of separately audited subsystem closures, bootstrap modules, and project helpers, with built-ins and phase transitions specified. Seal subsequent loading or prove it unavailable, remove unnecessary `CAP_SYS_MODULE`, and attest the set again at the credit boundary. Scope the execution-rights rule to artifacts introduced, selected, loaded, or launched by Expose after a named handoff, while inventorying unavoidable pre-handoff firmware separately.

- **Material — the posture taxonomy is internally incorrect and its normative mapping is deferred.** LLP 0137 §“Permitted substrate tiers” says all rows in its table are the `support_tier_0059` axis, but one row is “Development/research image.” LLP 0059 §“Device Compatibility Tiers” defines only Reference, Supported, Community, and Basic. LLP 0137 also postpones the admissibility mapping between those tiers and LLP 0104’s product bars until the acceptance change. That leaves invalid combinations and promotion rules unresolved in the Decision being reviewed.  
  **Resolution criterion:** Model development/research as a separate distribution or qualification posture, and include the completed LLP 0059-to-LLP 0104 admissibility table in the document before acceptance.

- **Material — several changes require substantive source-document amendments, not only authority or “clarifying” notes.** A persistent Tier 3 path changes LLP 0002’s direct-mainline Phase 0 plan, LLP 0016 §“Kernel foundation,” and LLP 0039’s proprietary-module posture. Outcome 1 also makes host execution schedule-driving until a successor is accepted and leaves shipping candidacy unresolved, whereas Active LLP 0016 §“Target hardware” still names Nothing the primary bring-up and shipping target. LLP 0137 itself calls outcome 1 “clarifying” in §“Outcome reconciliation,” despite its §“Dated closure and pivot gate” imposing a substantive scheduling change.  
  **Resolution criterion:** The acceptance diff must directly amend the affected source sections, not merely add vague precedence notes. Outcome 1 must update LLP 0016’s hardware/shipping statement and define the automatic disposition if the 2026-09-02 successor is missed. The persistent Tier 3 carrier must remain operative whenever the substrate remains in use.

- **Material — the island branch is not presently a credible execution plan.** Gate A requires a named capsule, complete dependency closure, credible DRM interception point, host implementation, fixtures, rights path, and a requalified source-kernel configuration. No candidate capsule or brokerability packet exists at this revision, and the obvious composer service is already recorded as an adverse Binder front end without a named lower payload. LLP 0137 §“Dated closure and pivot gate” then totals approximately nineteen person-days plus kernel requalification, mostly before 2026-08-05, under a protected host cadence and two attended sessions per week; it accurately calls the branch “close to structurally foreclosed.”  
  **Resolution criterion:** Prefer Option C-minus: accept Tier 3 hardening, the two native oracles, host work, and the pivot now; authorize vendor execution only in a successor Decision after a candidate capsule and no-real-fd brokerability analysis exist. If the island remains in 0137, require those artifacts and a credible staffed critical path before acceptance, not merely before Gate A closes.

- **Material — the acceptance evidence bundle does not yet exist in the reviewed commit.** The stock Kconfig assertions are factually correct—the inspected config digest is `f21f8de739dc13dd5af6fda290ab62322968836af5133f4cb32c02c1a4f6ff18`—but that config is outside the repository. The exact display runs, stock build identity, and pinned LLP 0120 blob also remain prospective acceptance-time work. LLP 0137 §“Dated closure and pivot gate” correctly demands these artifacts, but until they land its factual spine is not reproducible from `dd06baa`.  
  **Resolution criterion:** Commit the provenance record, extraction method, complete minimum-profile Kconfig audit and digest, display-document blob and exact waiver run IDs, and pinned LLP 0120 blob as part of a reviewed acceptance bundle.

- **Minor — a few attributions are overstated.** LLP 0059 §“Kernel strategy” says a unified GKI is “likely wrong” and recommends per-SoC kernels; it does not formally “reject” GKI. Its GPU/display/touch statement is a proposed scaffold example, while LLP 0089 provides the stronger policy boundary. LLP 0001’s approximately 800-line split guidance is written for large RFCs, not Decisions.  
  **Resolution criterion:** Change “rejected” to “recommends against,” attribute the display boundary primarily to LLP 0089, and say 0137 is voluntarily applying LLP 0001’s large-RFC heuristic.

4. **Suggestions**

- Convert the Tier 3 contract into a machine-readable “substrate lease”: device/build identity, subsystem closures, hashes, owner, allowed claims, signature state, expiry, and replacement gate. Verification should emit a simple eligible/ineligible result from that lease.

- Generate the activation matrix and three-field outcome table from one small state-machine definition so LLP 0137, LLP 0138, and the eventual outcome record cannot drift independently.

- Turn the stock-side trace oracle into a versioned declarative display IR. Fuzz and model-check the broker interpreter on host/vkms, then replay the same IR through native code. This may eliminate the need to execute vendor display userspace under Expose at all.

- After the semantic repairs, split the document into a short Decision, a Tier 3 security Spec, a vendor-island isolation Spec, and a dated execution Plan. LLP 0137 currently mixes all four roles, which makes cross-document ownership harder to reason about.

- Rename Gate A from “static only” to “no vendor-island userspace; Tier 3 requalification permitted,” because item 8 intentionally executes stock-KMI kernel modules.

- Remove the stale builder comment claiming `pcie-pdc.ko` and `qcom_glink_spss.ko` are not packaged; they are absent from the selected vendor ramdisk root but present in `vendor_dlkm`, exactly demonstrating why the multi-root correction is necessary.

5. **Open questions**

- What exact immutable document or blob is the canonical Tier 3 contract in the LLP 0138-only activation state?

- Is day 3 merely a target and 2026-08-05 the universal hard cutoff, or are different cutoffs intended for different activation cells?

- What is the exact set algebra for display, input, storage, bootstrap, and project-owned modules, and how is module loading sealed for the duration of a creditable run?

- What happens when the pre-module evidence sink itself fails? Is there an independent fallback capable of surviving recovery?

- What exact executable or library entry point is the candidate island capsule, and what evidence suggests it contains the missing mechanism rather than merely calling another unavailable layer?

- Can that candidate function while never possessing a real DRM fd? If “resident submission” is required, what does it mean other than an ioctl submitted by the broker?

- Where is the execution-rights boundary relative to boot ROM, bootloader, TEE, modem/DSP firmware, stock kernel modules, and Expose-launched vendor userspace?

- Can the required namespace/cgroup configuration delta preserve KMI, protected-symbol behavior, the full audited module union, and recovery evidence within the stated budget?

- What are the valid mappings among substrate tier, LLP 0059 support tier, LLP 0104 product bar, and development/distribution posture?

- Given the admitted critical-path budget, what concrete evidence justifies retaining vendor-execution authority in this Decision instead of selecting Option C-minus now?

- If the 2026-09-02 successor Decision is absent, what automatic status should LLP 0016 and Nothing’s shipping candidacy acquire?

6. **Readiness verdict**

VERDICT: NOT READY

The underlying direction is good, and LLP 0138 does contain the requested independent Tier 3 adoption. However, that adoption is mutable and self-referential, and LLP 0138 contradicts the governing D6/near-miss semantics. The DRM authority conflict, deadline and plan gaps, unresolved Tier 3 failure semantics, taxonomy defect, substantive reconciliation needs, missing acceptance evidence, and currently non-credible island critical path add material concerns. The two blocking cross-document defects must be repaired before acceptance; the material issues need either concrete resolution or a simplification to Option C-minus.

### Orchestrator verification notes (round 8)

Both blocking findings are in the LLP 0138 text edited during r10 and are legitimate; r11 fixes them:

- **Blocking 1 (mutable by-reference import):** correct — "adopts LLP 0137's full contract by reference" imports a Draft without a commit/blob/anchor pin, exactly the drift hazard the documents otherwise avoid by blob-pinning LLP 0120. r11 pins the reference to LLP 0137's committed blob and named section, defines how "this Decision"/schedule-relative language is read under 0138 authority, and names the pinned contract as the surviving carrier if 0137 is tombstoned. ✔
- **Blocking 2 (near-miss field semantics):** correct — 0138 said an unhardened run "cannot satisfy any LLP 0120 terminal outcome" yet defined a near-miss requiring full LLP 0120 D6, and its table labeled the LLP 0120 result "Provisional." Per LLP 0120, D6-achieved *is* the `llp0120_outcome`; provisionality belongs in `substrate_disposition`/`hardening_status`. r11 records `llp0120_outcome = D6 achieved` with credit pending hardening in the other two fields. ✔
- **Material (DRM broker vs authority matrix):** correct and a genuine correctness bug that survived since round 4 — "a resident island may perform the submission mechanism" contradicts the no-bypass rule that only the broker submits ioctls. r11 removes island submission entirely: the island proposes typed IR only; the broker constructs, validates, and submits every ioctl, with conformance tests that vendor code can never hold/inherit/receive a real DRM fd. ✔
- **Material (taxonomy):** correct — the "Development/research image" row is not a 0059 support tier (0059 defines only Reference/Supported/Community/Basic). r11 models dev/research as a separate distribution/qualification posture. ✔
- **Material (substantive amendments):** correct — outcome 1's host-schedule-driving effect is a substantive change to Active LLP 0016, not a "clarifying note." r11 reclassifies it and defines the automatic disposition if the 2026-09-02 successor is missed. ✔
- **Material (Tier 3 edge cases: sink-failure fallback, loaded-set union + autoload sealing, execution-rights scope vs pre-Stage0 firmware):** addressed in r11. ✔
- **Minor (attributions):** "rejected GKI" → "recommends against"; display boundary attributed to LLP 0089; LLP 0001 split noted as a voluntarily-applied large-RFC heuristic. r11 applies these. ✔
- **Material (island not credible / acceptance bundle not committed):** recurring; the contingent-authorization structure is the standing answer to the first, and the acceptance-evidence bundle is acceptance-time work the Decision already assigns. Kconfig re-verified by the reviewer (digest `f21f8de7…`). 
- Codex round 8 disagreed with Fable round 8 (which found the same revision READY); under LLP 0005 the loop continues until both independently mark the *same* revision ready, so r11 + a fresh round follow.


## Round 9 — 2026-07-21

- **Family:** OpenAI (Codex)
- **Provider/runtime:** OpenAI Codex CLI v0.144.6 (`codex exec`), model `gpt-5.6-sol`, reasoning effort `ultra`, sandbox `read-only`, approval `never`, session id `019f837c-8a29-7212-b18a-01a2e15f7169` (fresh session)
- **Date:** 2026-07-21
- **Revision under review:** `llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md` r11, commit `fce79fd` (with co-revised LLP 0138)
- **Redaction:** none — read-only CLI against the local repository, per explicit human invocation of `/llp-super-refine`
- **Method:** same brief as prior rounds plus the independence rule and the three-fix consistency check; the reviewer states it did not consult prior artifacts. Not shown the round-9 Fable review.
- **Verdict:** NOT READY (the round-9 Fable review independently returned READY on the same revision; the two disagreed again, so r11 did not converge and r12 addresses Codex's findings)

### Verbatim review

1. **Overall assessment**

The core architectural judgment is sound: Expose should separate its product architecture from a temporary, device-specific bootstrap substrate. A named GKI/stock-KMI exception is more honest and manageable than pretending the current Nothing path is mainline-native, while a narrow vendor island is preferable to silently importing Android as the platform. The insistence on Expose-owned interfaces, a non-vendor implementation, conformance tests, and a dated pivot is particularly good.

The factual foundation is unusually careful. The document accurately describes the stock-module closure, KMI failure under the fbcon configuration, accepted-but-dark DRM commits, `MODULE_SIG_PROTECT` limitations, current fail-open loader behavior, the adverse console/pstore situation, the `num_bl_frames` correction, and the fd-close handoff evidence. It also correctly says the LLP 0133 and LLP 0136 fallback triggers have not fired and explicitly takes responsibility for replacing them with a calendar gate.

I also verified the special LLP 0138 dependency. LLP 0138 really does independently adopt LLP 0137’s full Tier 3 contract in §“Tier 3 stock-KMI fail-closed precondition,” repeats it in Workstream B item 12 and the Days 1–3 schedule, and includes it in the acceptance checklist. Thus the substantive precondition exists in the 0138-only activation cell. However, its promised immutable pin has not yet been instantiated, and its transitive LLP 0120 pin is missing.

The proposal is therefore directionally good but not acceptance-ready. The most serious defect is technical: one named mechanism for sealing the approved module set does not actually seal kernel autoload. There are also material ambiguities in pre-hardening execution authority, provenance gating, persistence, and capacity. My preferred revision would adopt Option C-minus more fully: accept the honest Tier 3 exception, hardening, native oracles, host path, and dated pivot now, while holding vendor-island execution behind a short successor Decision triggered only by a real capsule and favorable oracle evidence. I did not inspect any prior `llp/reviews/0137-*` artifact.

2. **Strengths**

- The product/substrate distinction is clear and consistent with the project’s existing direction. LLP 0137 §“Mainline is the destination, not a prerequisite for every bootstrap image” preserves LLP 0002 §“Kernel: Linux,” LLP 0016 §“Kernel foundation: mainline Linux,” and LLP 0039 §“Recommendation,” while honestly declaring a bounded exception.

- The document accurately represents previous guidance instead of claiming that earlier gates have fired. LLP 0137 §“Context” matches LLP 0133 §“Why we don’t just run the vendor HAL” and LLP 0136 §“Decision gates that improve the odds”: the qualified triggers remain unmet, and the calendar substitution is a new decision.

- The Tier 3 contract is substantially stronger than the current implementation. LLP 0137 §“Stock-KMI kernel-module contract” requires multi-root inventory, empirical necessity evidence, identity pinning, negative tests, durable failure evidence, and fail-closed behavior. That is justified by LLP 0122 §§“Stock Boot Bundle Findings,” “D1b Display Module Closure Probe Snapshot,” and “Stock Bootargs Clues,” and by LLP 0114’s stock-certificate/module-signature findings. Inspection of the loader and build scripts confirms LLP 0137’s admission that the current path continues after module failures, warning-skips unresolved dependencies, and defaults to disabling `MODULE_SIG_PROTECT`.

- The display evidence is carefully qualified. LLP 0137 §“Context,” §“Conformance suites,” and the handoff discussion under §“Interface and isolation contract” agree with LLP 0120 §§“D1. Display Path Decision” and “D3. Display Up,” LLP 0122 §“D3 DRM/KMS Renderer Snapshot,” and the display decision §§“Evidence” and “Console Substrate.” In particular, it does not turn accepted atomic commits into a claim of sustained visible scanout, correctly treats fd-close release as adverse evidence, and correctly rejects `num_bl_frames` as a generic scanout counter.

- The no-bypass display boundary is well designed. LLP 0137 §“Interface and isolation contract” makes the broker the only DRM-fd and ioctl holder, restricts the island to typed mechanism IR, assigns timing/composition/product policy to Expose, and treats inability to operate without a real DRM fd as disproof. This is a meaningful reconciliation with LLP 0089 §§“What must stay native” and “What should not be compat-owned.”

- The plan has real stop conditions. LLP 0137 §“Dated closure and pivot gate” defines activation states, hard dates, terminal outcomes, successor obligations, and a no-“one more probe” rule. It also candidly states that outcome 3 is expected and keeps host product development schedule-driving, consistent with LLP 0138 §§“Workstream A,” “Workstream C,” and “Outcomes required by 2026-08-19.”

- LLP 0138’s independent safety adoption is substantive, not cosmetic. Its §“Tier 3 stock-KMI fail-closed precondition (independently adopted),” Workstream B item 12, schedule, and acceptance checklist all carry the contract under LLP 0138’s own authority even if LLP 0137 is not accepted.

3. **Concerns**

1. **The proposed module-set seal is technically insufficient.**

   **Severity: blocking**

   **Evidence:** LLP 0137 §“Stock-KMI kernel-module contract” requires the runtime module set to equal the audited union and says subsequent autoload may be sealed by “drop `CAP_SYS_MODULE` / disable further module loading … or prove autoload cannot fire.” Dropping the capability from the Stage0 loader is not, by itself, a global autoload seal. The kernel can service `request_module()` through its configured userspace helper. Upstream documents separate the `kernel.modprobe` control, whose empty value disables automatic requests, from irreversible `kernel.modules_disabled=1`, which prevents further loading and unloading ([Linux kernel sysctl documentation](https://docs.kernel.org/admin-guide/sysctl/kernel.html#modprobe)). This breaks a load-bearing Tier 3 invariant, not merely an implementation detail.

   **Resolution criteria:** Remove wording that treats a process-local capability drop as sufficient. Require a globally verifiable seal after loading and re-attesting the approved union—preferably set and read back `kernel.modules_disabled=1`—and negative-test both explicit insertion and a real `request_module()` path. If an alternative is used, it must separately disable kernel autoload, eliminate every explicit loader’s authority, and prove both properties. The same test must run on the exact admitted kernel/configuration.

2. **LLP 0138 adopts the contract, but its immutable reference chain is not closed.**

   **Severity: material**

   **Evidence:** LLP 0138 §“Tier 3 stock-KMI fail-closed precondition” says it binds the LLP 0137 section at a commit to be named later in the acceptance note. No hash is currently present, and LLP 0138 §“Acceptance checklist” requires confirming the precondition but does not explicitly require populating or validating that hash. LLP 0137 §“Revision history” r11 nevertheless describes the contract as already pinned. Moreover, LLP 0138’s near-miss clause invokes the “full pinned LLP 0120 D6 contract,” but 0138 has no LLP 0120 pin of its own. LLP 0137 §“Dated closure and pivot gate” supplies such a pin only in LLP 0137’s acceptance bundle, which cannot govern the 0138-only activation cell.

   **Resolution criteria:** Add mandatory acceptance-note and checklist fields for the exact final LLP 0137 commit or blob hash, the named section, and the exact accepted-or-pinned LLP 0120 blob. Validate them mechanically before either document becomes `Accepted`. State that acceptance fails if a pin is absent or the named heading does not exist. Correct r11’s “already pinned” claim to “pin required at acceptance” until that has actually happened.

3. **Pre-hardening phone execution has contradictory scopes.**

   **Severity: material**

   **Evidence:** LLP 0137 §“Stock-KMI kernel-module contract” assigns the hardening deliverable “before the first reset-window phone run,” but later permits existing diagnostic artifacts before the deliverable and §“Dated closure and pivot gate” says both native candidates run before hardening. LLP 0138 §“Workstream B” freezes only “new write-capable phone payloads,” which can be read as permitting existing payloads and leaves “write-capable” ambiguous for code that mutates kernel state without writing persistent storage.

   **Resolution criteria:** Replace these statements with one state machine shared by both documents. It must define whether the true boundary is the first phone run, first Tier 3 run, or first creditable run; enumerate every pre-hardening exception by artifact/purpose; define whether module insertion is write-capable; cap and date the exceptions; and specify the required rights, signature policy, recovery posture, and evidence labeling. No execution should depend on whether a payload happens to be “existing” rather than new.

4. **The execution/provenance gate starts too late.**

   **Severity: material**

   **Evidence:** LLP 0137 §“Stock-KMI kernel-module contract” requires an owner-signed determination before proprietary artifacts are introduced, selected, loaded, or launched “after the Stage0 handoff.” Yet current Stage0 itself loads vendor modules, so that phrasing can exclude the exact privileged activity the rule is intended to govern. Separately, §“Vendor-island admission gates” Gate A requires static analysis of proprietary ELF and `dlopen` closures, schemas, properties, and interception points, while the signed lawful-source determination first appears at Gate B0 item 10 and is framed primarily as execution authority. LLP 0118 §“Artifact provenance rules” controls where tainted analysis goes, but does not itself establish lawful extraction, reverse-engineering, or model-provider disclosure authority.

   **Resolution criteria:** Apply the rights rule from the first Expose-controlled action, including acquisition, extraction, selection, analysis, packaging, Stage0 loading, and execution. Exclude only firmware demonstrably loaded before any Expose-controlled stage by ROM/bootloader/secure-world machinery. Add a Gate A-0 determination covering lawful source, extraction and static-analysis authority, modified-environment restrictions, permitted tool/model/provider exposure, evidence handling, and the second operator’s lawful path.

5. **The document has already designed the architecture that it says belongs in a future RFC.**

   **Severity: material**

   **Evidence:** LLP 0137 §“Scope and document type” acknowledges that it combines Decision, Spec, and Plan material and exceeds LLP 0001’s large-document heuristic, but retains a generic tier system, isolation profile, broker architecture, authority matrix, conformance model, promotion rules, and persistent Tier 3 contract. LLP 0059 §“Summary” says a per-subsystem compatibility strategy warrants its own architectural RFC and implementation plan “if and when the compat layer itself is designed.” LLP 0089 §“How to solve it in practice” calls for a bounded prototype followed by a real RFC if viable, while LLP 0001 §“Large RFCs” favors splitting independently useful subtopics.

   **Resolution criteria:** Either split the persistent architecture into an RFC now, with a concise Nothing-specific Decision and execution Plan, or narrow 0137 to a genuinely one-off experiment by removing the reusable platform rules and explicitly amending LLP 0059/0089 to authorize that exception. Atomic acceptance can still bind multiple documents; single-reader convenience is not enough to leave long-lived architecture fused to an expiring experiment.

6. **Important obligations are omitted from the persistent core and successor guard.**

   **Severity: material**

   **Evidence:** LLP 0137 §“Scope and document type” says only terminology, tier vocabulary, the Nothing Tier 3 contract, and provenance rules persist. Its close-out guard similarly names only Tier 3, provenance, and terminology. That excludes the eligibility and promotion ceilings in §“Permitted substrate tiers,” conformance and no-bypass requirements for any surviving island, and the update, replacement, distribution, shipping, and legal obligations in §“Replacement and shipping rules.” Those requirements remain necessary if a Tier 2–4 substrate survives the window. LLP 0059 §“Device Compatibility Tiers,” LLP 0089 §“Fallback is tier-sensitive,” LLP 0104’s Bar A/B/C requirements, and LLP 0118 §“Artifact provenance rules” all make these continuing obligations substantive.

   **Resolution criteria:** Enumerate every post-window obligation in the persistent core and require an accepted successor to carry the full set: tier eligibility/promotion, isolation and conformance for any live island, update/security ownership, artifact and rights controls, replacement/demotion/retirement gates, distribution/shipping review, and remaining dated close-out actions. Tombstoning must be mechanically prohibited until that complete successor exists.

7. **The island path is not capacity-credible as an operative success path.**

   **Severity: material**

   **Evidence:** LLP 0137 §“Dated closure and pivot gate” totals roughly nineteen person-days before the source-kernel configuration delta and full requalification, with most prerequisites due by August 5. It then admits that the island is “close to structurally foreclosed.” LLP 0138 §“Activation, ownership, and capacity” gives the same person responsibility for acceptance, phone operation, host work, Stage0 safety, and Tier 3 hardening; §“Workstream B” adds eleven other safety items; and §“Days 1–3” expects both the runner gate and Tier 3 deliverable almost immediately. The two-session-per-week cap further constrains validation.

   **Resolution criteria:** Either adopt Option C-minus fully and remove island execution from the current success surface, or provide a dependency-ordered schedule showing which prerequisites already exist, separate accountable owners, available person-days, attended-session allocation, and a feasible critical path through Gate C. Without that evidence, the island should be described as future research rather than a plausible current-window outcome.

8. **Several definite but minor text/corpus defects remain.**

   **Severity: minor**

   **Evidence:** The header says `Revised: 2026-07-20`, while §“Revision history” records r11 on 2026-07-21. §“Relationship to existing LLPs” still says LLP 0059 “explicitly rejected” unified GKI, although LLP 0059 §“Kernel strategy: per-SoC-family, not unified” says it is “likely wrong” and recommends per-SoC kernels; r11’s history claims this wording was corrected. The scope’s abbreviated atomic-bundle list omits LLP 0039 and LLP 0089 even though §“Dated closure and pivot gate” later makes them mandatory. The LLP 0118 provenance classes are substantively preserved but not named exactly.

   **Resolution criteria:** Correct the revised date, change “explicitly rejected” to “recommended against,” make the acceptance-bundle enumeration consistent, and use LLP 0118’s exact bucket names or explicitly label the terms as paraphrases.

4. **Suggestions**

- Make Option C-minus the actual near-term decision: Tier 3 hardening, the two native oracles, a native replay, host progress, and the dated pivot proceed now; vendor execution requires a short successor Decision after a viable capsule and non-adverse oracle result exist.

- Create a machine-readable authority manifest—not just a module manifest—with document/blob pins, activation cell, gate status, rights signatures, deadlines, artifact hashes, and allowed execution class. Packaging and the runner should reject an artifact whose authority record is incomplete or expired. This would turn the prose state machine into an enforceable capability escrow.

- Extend closure enforcement to firmware. Record allowed firmware names and search roots, verify immutable content before module execution, and negative-test undeclared or late asynchronous `request_firmware()` requests.

- Build most Tier 3 negative tests in a host/QEMU test harness, including bad identity, missing dependency, autoload after sealing, failed evidence writes, and recovery-state transitions. Reserve scarce device sessions for KMI, boot-chain identity, and durable-sink validation.

- Require the second reader before Gate B0 and before accepting the rights determination, not only at the August 19 outcome. The concentrated governance described in LLP 0137 §“Costs and risks” matters most before proprietary privileged execution.

- During close-out, repair the fallback-device corpus: LLP 0117 incorrectly calls the Nothing SoC “SD 7s Gen 3,” whereas LLP 0122 identifies Snapdragon 7 Gen 4, and LLP 0059’s fallback ordering differs from LLP 0117’s later recommendation. The August 26 target decision needs one current candidate table rather than inherited conflicting snapshots.

5. **Open questions**

- What exact executable or library is the candidate display capsule, and can it perform any useful operation without receiving a real DRM fd? If not, Gate A should fail immediately.

- Which global module-sealing mechanism works on the exact admitted Nothing kernel, and can it be demonstrated against both explicit insertion and a kernel-generated module request?

- What are the complete runtime firmware requests for the admitted module union, including late or asynchronous requests?

- Can enabling `CONFIG_PID_NS`, `CONFIG_CGROUP_PIDS`, and `CONFIG_CFS_BANDWIDTH` preserve the stock KMI, full module closure, signature behavior, boot behavior, and isolation tests? The current config claim appears correct, but the required requalification is not yet evidence.

- What two genuinely independent durable pre-module evidence sinks are available? Existing evidence shows pstore configuration and ramoops registration, not successful post-recovery retrieval.

- What lawful path permits extraction, static analysis, modified-environment execution, model/tool exposure, and independent reproduction of each proprietary artifact?

- Which prerequisites are already complete enough to make the August 5 schedule credible, and who besides the single project owner can own them?

- What exact final LLP 0137 and LLP 0120 blobs will LLP 0138 bind in its independent activation mode, and what automated check prevents acceptance without those pins?

- If the stockcert oracle or bus observation localizes the missing action to secure-world or firmware, what native experiment—if any—still has sufficient expected value before the pivot?

- Which eligibility, conformance, legal, update, and retirement obligations must survive after August 19 for each possible Tier 2–4 residue?

6. **Readiness verdict**

VERDICT: NOT READY

The strategic proposal is good and most of its factual spine is accurate, including LLP 0138’s substantive independent adoption of the Tier 3 precondition. It is not ready because the module-autoload seal presently permits an insufficient mechanism, the cross-document pins are incomplete, and material execution-authority, provenance, persistence, governance, and feasibility ambiguities remain. These are resolvable without abandoning the core product/substrate distinction, but they must be corrected before acceptance.

### Orchestrator verification notes (round 9)

- **Blocking (module-autoload seal insufficient):** a correct and valuable technical catch. Dropping `CAP_SYS_MODULE` from the Stage0 loader does not stop the kernel servicing `request_module()` via its usermode helper. r12 requires a *global* seal — set and read back `kernel.modules_disabled=1` (irreversible) after loading and re-attesting the union — and negative-tests both explicit insertion and a real `request_module()` path. ✔
- **Material (pins not instantiated / 0120 pin missing for 0138-only cell / r11 "already pinned" overstates):** correct. r12 corrects the revision-history wording to "pin required at acceptance," adds an independent LLP 0120 pin obligation for the 0138-only cell, and adds mechanical pin-validation fields to both documents' acceptance checklists (exact 0137 commit + section heading + 0120 blob, acceptance fails if absent). ✔
- **Material (pre-hardening execution scope contradictions; "new write-capable" ambiguity; is module insertion write-capable):** correct. r12 defines one boundary in both docs — module insertion mutates kernel state and is treated as write-capable; every pre-hardening Tier 3 run is named, attended, non-credit, rights-and-signature-gated, regardless of whether the artifact is "existing" or "new." ✔
- **Material (provenance/execution gate starts too late — "after Stage0 handoff" excludes Stage0's own module loading):** correct. r12 scopes the rights rule to the *first Expose-controlled action* (acquisition, extraction, selection, analysis, packaging, Stage0 loading, execution), excluding only pre-Expose ROM/bootloader/secure-world firmware, and adds a Gate A-0 lawful-source/extraction/analysis/second-operator determination. ✔
- **Material (persistent core + successor guard omit obligations):** correct. r12 enumerates the full post-window obligation set (tier eligibility/promotion, island isolation/conformance, update/security ownership, artifact/rights controls, replacement/retirement, distribution/shipping/legal) and prohibits tombstoning until an Accepted successor carries all of it. ✔
- **Material (document still contains the reusable architecture it says belongs in an RFC) and (island not capacity-credible):** the recurring structural/proportionality disagreement. Fable (rounds 8–9) accepts the whole-document form given the explicit non-binding-outside-scope framing and the contingent authorization; Codex prefers a physical split or narrowing. r12 takes Codex's offered alternative — sharpening the generic tier/broker/isolation material to **explicitly non-normative reference outside this one device+window**, its only normative use here being the single spike — rather than a physical split mid-window (which risks new seams and which the co-reviewer considers unnecessary). This is a documented, reasoned partial-acceptance per LLP 0005.
- **Minor:** header `Revised:` date, "explicitly rejected"→"recommends against" residue in the Relationship section, scope bundle list omitting 0039/0089 — all fixed in r12. The LLP 0117 "SD 7s Gen 3" vs LLP 0122 "Snapdragon 7 Gen 4" SoC-name conflict is a corpus defect outside 0137, noted for close-out.

No decisive factual claim was found incorrect; the autoload-seal and pin-chain findings are the most consequential and both are addressed.


## Round 10 — 2026-07-21

- **Family:** OpenAI (Codex)
- **Provider/runtime:** OpenAI Codex CLI v0.144.6 (`codex exec`), model `gpt-5.6-sol`, reasoning effort `ultra`, sandbox `read-only`, approval `never`, session id `019f838f-b8df-7810-8924-fe6ef05ebfc6` (fresh session)
- **Date:** 2026-07-21
- **Revision under review:** `llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md` r12, commit `b4fa695` (with co-revised LLP 0138)
- **Redaction:** none — read-only CLI against the local repository, per explicit human invocation of `/llp-super-refine`
- **Method:** same brief as prior rounds plus the independence rule; the reviewer states it did not consult prior artifacts. Not shown the round-10 Fable review.
- **Verdict:** NOT READY (Fable round 10 independently returned NOT READY on the same revision, agreeing on the pre-hardening-D6 contradiction; r13 addresses both reviews)

### Verbatim review

1. **Overall assessment**

LLP 0137 contains a sound strategic decision: Expose should tell the truth about its current Android-derived bootstrap substrate, preserve mainline Linux and Expose-owned policy as the destination, prevent phone bring-up from defining the product architecture, and impose a real stop date. The Tier 2/3 legalization, host-first product path, and dated pivot are good ideas. Its underlying factual survey is unusually careful; most claims about the governing LLPs and current code are accurate.

I also verified the special safety dependency: [LLP 0138 independently adopts the full pinned Tier 3 contract](/Users/ccheever/projects/expose/llp/0138-project-convergence-reset.plan.md:52), on its own authority, even if 0137 is not accepted. That adoption is genuinely present. It is not yet operative because 0138 remains Draft and its pins are unpopulated, which is intentional.

The proposal is nevertheless not ready. Three direct contradictions affect executable authority and outcome classification: late acceptance has two incompatible meanings, pre-hardening D6 is simultaneously impossible and achieved, and Tier 3 diagnostics are simultaneously permitted and prohibited by 0138’s write-capable-payload freeze. The Tier 3 identity contract also omits module parameters and does not adequately define runtime firmware integrity. The island branch rests on a hypothesis not yet established by the display evidence and has no named candidate capsule, while its acceptance machinery defers substantive decisions to an unseen acceptance diff.

I would adopt a narrower version of Option C-minus now: legalize Tier 2/3 bootstrap use, land a standalone Tier 3 Spec, preserve the native candidates and dated pivot, and defer vendor-island execution authority until a concrete candidate capsule and static brokerability packet exist. That preserves the valuable decision without pre-authorizing a complex branch that the document itself considers structurally unlikely.

2. **Strengths**

- **It resolves a real architectural fiction without abandoning the destination.** The distinction between product architecture and bootstrap substrate is strong, and the tier order explicitly measures Android entanglement rather than pretending it measures security. This is consistent with [LLP 0002 §Kernel: Linux](/Users/ccheever/projects/expose/llp/0002-expose-os-architecture.rfc.md:55), [LLP 0016 §Kernel foundation](/Users/ccheever/projects/expose/llp/0016-key-decisions-log.decision.md:108), [LLP 0039 §Out-of-tree proprietary kernel modules](/Users/ccheever/projects/expose/llp/0039-kernel-foundation-rationale.research.md:171), and [LLP 0059 §Kernel strategy](/Users/ccheever/projects/expose/llp/0059-broad-device-support-strategy.plan.md:277). The exception is presented honestly as per-device bootstrap debt, not as a reinstated unified-GKI architecture.

- **The evidence base is generally accurate.** LLP 0137 correctly reproduces the full D6 requirements and four terminal outcomes from [LLP 0120 §§Required and Done When](/Users/ccheever/projects/expose/llp/0120-fastest-path-to-d6-on-device-shell.plan.md:37). The 170-module combined closure, inclusion of `goodix_fp.ko`, fbcon/KMI failure, corrected RM69260 selector, and DRM-fd lifetime evidence are supported by [the display-path record](/Users/ccheever/projects/expose/docs/nothing-phone-4a-pro-display-path-decision.md:96) and [LLP 0122 §D1b](/Users/ccheever/projects/expose/llp/0122-nothing-phone-4a-pro-initial-stock-findings.research.md:263). The protected stock-certificate path and mixed `sig_ok` behavior are supported by [LLP 0114’s stockcert result](/Users/ccheever/projects/expose/llp/0114-nothing-phone-temporary-boot-probe-cross-machine-plan.plan.md:528).

- **The proposed Tier 3 contract has an excellent core.** Its multi-root necessity audit, separation of dependency closure from empirical necessity, exact loaded-union requirement, global autoload seal, real `request_module()` negative test, two independent durable evidence paths, and safe-halt fallback are strong requirements ([0137 §Stock-KMI kernel-module contract](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:326)). The document also accurately discloses that the current loader and build path do not yet comply.

- **LLP 0138 really does close the activation-cell safety gap.** Its independent adoption covers the pinned full section, retains it if 0137 is revised or tombstoned, and applies the August 5 cutoff in the 0138-only state ([0138 §Tier 3 precondition](/Users/ccheever/projects/expose/llp/0138-project-convergence-reset.plan.md:52)). This satisfies the specific cross-document safety dependency in principle.

- **The vendor-island boundary is thoughtfully restrictive.** The Expose-owned interface, explicit backend selection, no real DRM fd in the island, sole kernel-facing broker, typed state-machine IR, default-deny operations, bounded policy, flattened-buffer profile, and shared conformance tests are materially better than a vague “sandbox the HAL” proposal ([0137 §§Interface and isolation contract; Conformance suites](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:678)). The limited exception to [LLP 0089’s native display boundary](/Users/ccheever/projects/expose/llp/0089-android-compat-fallback-boundaries.research.md:50) is disclosed rather than hidden.

- **The opportunity-cost and governance honesty are unusually good.** LLP 0137 says explicitly that earlier 0133/0136 triggers have not fired, that this document is substituting a calendar decision, that the island path costs roughly nineteen person-days plus requalification, and that it is close to structurally foreclosed. Its shipping, source, provenance, and tainted-analysis rules correctly track [LLP 0118 §Artifact provenance rules](/Users/ccheever/projects/expose/llp/0118-ai-assisted-vendor-blob-reverse-engineering.research.md:182). Its descriptions of [LLP 0117’s candidate ranking](/Users/ccheever/projects/expose/llp/0117-alternative-reference-device-candidates.research.md:149), [LLP 0133’s reopening triggers](/Users/ccheever/projects/expose/llp/0133-vendor-hal-and-learning-the-dance.explainer.md:145), and [LLP 0136’s evidence gates](/Users/ccheever/projects/expose/llp/0136-most-plausible-nothing-phone-launch-attempt.research.md:693) are accurate.

3. **Concerns**

1. **Severity: blocking — the authoritative acceptance state machine contradicts the activation matrix.**

   **Evidence:** In [0137 §Dated closure and pivot gate](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:876), the activation matrix says 0137-only acceptance and late acceptance impose a native-only August 19 outcome obligation. But the top-priority row of the authoritative outcome table says that if neither document was accepted by July 27, the Decision is inoperative. If 0137 is accepted on July 28, both conditions are true, and the mandated top-to-bottom evaluation selects “inoperative” instead of the matrix’s native-only outcome.

   **Resolution criteria:** Replace the prose and overlapping rows with one exhaustive truth table covering on-time, late, single-document, dual, never-accepted, and post-August-19 states. Add a mechanical validator or table-driven test proving that every combination selects exactly one authorization and one outcome.

2. **Severity: blocking — pre-hardening D6 has two incompatible definitions.**

   **Evidence:** The Tier 3 section says pre-hardening runs “can never satisfy a D6 outcome” ([0137 lines 483–490](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:483)). The near-miss clause then says a run satisfying every LLP 0120 requirement is D6 and records `llp0120_outcome = D6 achieved`, withholding only substrate credit ([0137 §Near-miss clause](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:502)). [LLP 0138’s adopted rule](/Users/ccheever/projects/expose/llp/0138-project-convergence-reset.plan.md:79) agrees with the latter, as does LLP 0120 itself.

   **Resolution criteria:** Change every “cannot satisfy D6” statement to “cannot earn final substrate/outcome-1 credit.” Define the three fields once, state that a complete unhardened run may establish LLP 0120 D6 only under the narrow near-miss clause, and require complete hardened revalidation—including non-operator reproduction—before outcome 1.

3. **Severity: blocking — LLP 0138 both permits and prohibits pre-hardening Tier 3 runs.**

   **Evidence:** LLP 0138 permits named, attended, non-credit Tier 3 diagnostics before hardening ([0138 lines 69–77](/Users/ccheever/projects/expose/llp/0138-project-convergence-reset.plan.md:69)). Its Workstream B then says no new write-capable phone payload may run until all minimum changes are implemented and tested ([0138 §Workstream B](/Users/ccheever/projects/expose/llp/0138-project-convergence-reset.plan.md:308)), including item 12’s Tier 3 deliverable. LLP 0137 explicitly classifies module insertion as write-capable. The current loader still retries, counts failures, and continues ([expose-init.c](/Users/ccheever/projects/expose/src/phase0/nothing-builtin-init/expose-init.c:2635)); “non-credit” constrains claims, not kernel or device risk.

   **Resolution criteria:** Choose one rule explicitly. My preference is to allow the stock-Android stockcert oracle but prohibit Expose Stage0 Tier 3 insertion until a minimal manifest check, same-fd hash/load verification, and load-failure abort exist. If an exception remains, enumerate its exact module set, artifact digests, run count, expiry, recovery posture, and authorization path in both documents.

4. **Severity: material — the Tier 3 identity contract omits load-bearing module parameters and runtime firmware integrity.**

   **Evidence:** The manifest tuple includes module hashes and load order but not each module’s exact argument string or expected effective parameter state ([0137 lines 368–374 and 414–427](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:368)). This omission is consequential: [the display evidence](/Users/ccheever/projects/expose/docs/nothing-phone-4a-pro-display-path-decision.md:1206) shows that losing `msm_drm.ko dsi_display0=...rm69260...:` left the parameter blank and selected the wrong panel. The loader deliberately parses and supplies that string to `finit_module()` ([expose-init.c](/Users/ccheever/projects/expose/src/phase0/nothing-builtin-init/expose-init.c:2546)).

   Firmware is hashed in the proposed tuple, but the contract does not define how to attest bytes actually delivered by late or asynchronous `request_firmware()`, seal their source, or handle userspace fallback. Current firmware hashes are build-time records only ([build script](/Users/ccheever/projects/expose/scripts/build-nothing-phone-builtin-initramfs-boot-probe.sh:1126)).

   **Resolution criteria:** Make source root/path, exact module bytes, full argument string, relevant bootconfig/cmdline/DT selectors, and expected readable `/sys/module/*/parameters/*` values part of identity. Hash and load the same open fd. Use an immutable, manifest-bound firmware store; inventory runtime requests; disable or mediate fallback; and add missing, altered, late-requested, wrong-option, and wrong-effective-parameter negative tests.

5. **Severity: material — LLP 0138’s adoption is real but its operational summaries and lifecycle can narrow or orphan it.**

   **Evidence:** The full-section adoption is normative, but Workstream B item 12 summarizes only one evidence sink and omits the exact loaded-union re-attestation, global autoload seal, real autoload negative, second independent durable sink, and safe-halt rule ([0138 lines 348–355](/Users/ccheever/projects/expose/llp/0138-project-convergence-reset.plan.md:348)). The concrete success criteria do not expressly restate Tier 3 hardening ([0138 §Success criteria](/Users/ccheever/projects/expose/llp/0138-project-convergence-reset.plan.md:586)). Finally, 0138 may be tombstoned at close-out without expressly requiring an already-Accepted successor, even though it may be the only contract carrier in the 0138-only activation state ([0138 §Document reconciliation](/Users/ccheever/projects/expose/llp/0138-project-convergence-reset.plan.md:658)).

   **Resolution criteria:** Mirror every critical Tier 3 invariant in Workstream B and the success/close-out checklists, expressly “including without limitation” the pinned section. Add a guard forbidding 0138’s supersession or tombstoning while Tier 2–4 remains in use unless an already-Accepted successor carries the full contract and remaining dated obligations.

6. **Severity: material — the vendor-island causal premise is stronger than the evidence.**

   **Evidence:** The authority matrix says “the evidence says” the missing behavior is policy normally supplied by vendor userspace ([0137 §Display authority matrix](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:772)). The display record establishes accepted KMS, DSI, rail, and kickoff behavior with missing scanout/frame accounting, but it does not localize the cause to userspace; it explicitly asks the next test to name a source- or stock-informed side effect ([display decision §Console Substrate](/Users/ccheever/projects/expose/docs/nothing-phone-4a-pro-display-path-decision.md:1340)). Gate A itself concedes that there is no candidate capsule and that the obvious composer service is an adverse candidate. The static record classifies that service as a Binder front end without a lower RM69260 payload ([composer static record](/Users/ccheever/projects/expose/docs/d6-fleet/runs/20260504T112424Z-n-silver-gralloc-qos-composer-static.md:63)).

   The repository also has no implementation of the proposed DRM broker, isolation launcher, or associated conformance suite. LLP 0137 budgets approximately nineteen person-days plus unbudgeted kernel requalification inside at most nine calendar days and calls the branch structurally near-foreclosed.

   **Resolution criteria:** Describe vendor-userspace policy as a hypothesis. Before granting island schedule credit or execution authority, require a named candidate entry point, dependency closure, specific userspace-produced kernel payload, and evidence that distinguishes it from a kernel, DT, firmware, or secure-world cause. Prefer moving Gates B0–C to a successor Decision after that packet exists.

7. **Severity: material — the acceptance mechanism defers substantive decisions and has an underspecified pinning cycle.**

   **Evidence:** The admissibility mapping between LLP 0059 support tiers and LLP 0104 product bars is deferred to the acceptance change ([0137 §Permitted substrate tiers](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:302)). The authority notes, schedule reconciliation, external Kconfig evidence, surviving obligation carrier, and outcome record are also deferred. These affect the decision’s meaning and cannot be treated as clerical acceptance metadata.

   The pin requirement says the final 0137 commit/blob must equal the revision being accepted, while 0138 expects that revision’s identifier in its acceptance note ([0137 lines 912–955](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:912)). Without specifying an external annotated tag, canonical section digest, or two-step acceptance procedure, this can become self-referential. Gate B0 also imports an unpinned living LLP 0134 safety contract whose rules are spread across Claim Rules, Run Capsule Requirements, Common Safety Rules, Destructive Write Policy, and Stop Conditions.

   **Resolution criteria:** Check in the complete acceptance appendix before another readiness review: actual 0059↔0104 mapping, exact authority-note text, external-evidence provenance record, and outcome schema. Define a mechanically testable two-step or external-digest pin procedure. Pin exact LLP 0134 sections/blob or restate their invariants. Formalize Gate A-0 as a checklist and specify how already acquired or analyzed artifacts are requalified.

8. **Severity: material — the broker contract does not close pointer/shared-memory TOCTOU.**

   **Evidence:** The broker correctly becomes the sole ioctl submitter and accepts only typed IR, but [0137’s broker section](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:738) does not explicitly require canonical serialization and deep-copying of nested or pointer-bearing payloads into broker-owned memory. A compromised island could otherwise race shared payload data between validation and kernel copying. The strong userspace isolation language should also not be mistaken for containment of Tier 3 modules, which remain kernel TCB.

   **Resolution criteria:** Require canonical schemas, broker-owned deep copies, checked nested lengths and offsets, and a rule that no island-owned pointer or mutable control structure can be kernel-visible. Add mutation-race and nested-payload fuzz tests. Include a threat-model table stating that the broker contains vendor userspace only and cannot contain compromised Tier 3 kernel code.

4. **Suggestions**

- Split the document along its actual lifetimes: a short bootstrap-strategy Decision, a persistent machine-testable Tier 3 Spec, and an expiring device-spike Plan. This follows [LLP 0001’s large-document guidance](/Users/ccheever/projects/expose/llp/0001-rfc-process.guide.md:122) and would make contradictory duplicated state much less likely.

- Make the instrumented stockcert oracle the primary compatibility strategy. Treat stock Android as a “trace compiler”: capture its kernel-facing display sequence, normalize it into the same typed state-machine IR proposed for the broker, and replay that IR through Expose-owned code. Authorize a resident vendor island only if bounded trace replay is demonstrably insufficient.

- Store the acceptance matrix and outcome transition system in machine-readable data and generate the Markdown tables from it. Exhaustively test dates, status combinations, near-miss expiry, and successor-carrier rules.

- Publish a versioned Tier 3 manifest schema with positive and negative fixtures. This would make 0138’s promised verification spine concrete and prevent prose-only interpretations of “identity tuple.”

- Add a concise TCB and trust-goals table distinguishing artifact consistency, authenticated boot, kernel-module trust, vendor-userspace containment, and product promotion. The document already understands these distinctions; a table would prevent readers from conflating them.

- Add `@ref LLP 0137#stock-kmi-kernel-module-contract` to the loader and build code when implementation begins, and validate that reference during future changes.

5. **Open questions**

- Is the intended near-term decision actually pure Option C-minus: Tier 2/3, native candidates, and pivot now; island execution only after a successor Decision?

- What exact observation would distinguish vendor-userspace policy from kernel, DT, firmware, hypervisor, or secure-world state? What specific kernel-facing payload is the candidate expected to generate?

- What is the exact candidate capsule, including entry point, complete dependency closure, Android service/property substitutions, and credible interception point before any real DRM fd reaches vendor code?

- Which Tier 3 operations, if any, are permitted before full hardening, and what minimal integrity/failure-abort subset must precede them?

- Can `MODULE_SIG_PROTECT=y` admit the complete D6 closure and required Expose helper modules, and which modules remain unauthenticated despite protected-symbol enforcement?

- What two evidence sinks are demonstrably available before the broad closure loads, and how does each behave when the other sink or the recovery action fails?

- What exact support-tier/product-bar combinations are admissible? In particular, how do LLP 0059’s Reference/Supported labels map to LLP 0104’s reference-phone and Supported/commercial definitions?

- What evidence standard makes the owner’s modified-environment rights determination sufficient, when must qualified legal review occur, and can a second operator lawfully obtain the same artifacts?

- What artifact remains the authoritative carrier of the Tier 3 contract and dated tail obligations after either 0137 or 0138 closes?

6. **Readiness verdict**

VERDICT: NOT READY

The core direction is good and most source attributions are accurate, including LLP 0138’s independent adoption of the Tier 3 precondition. However, the contradictory acceptance, D6, and write-freeze rules are blocking, while module-parameter identity, runtime firmware integrity, island causality, acceptance-pin mechanics, and obligation-carrier continuity remain material correctness, safety, and feasibility concerns. A narrowed Option C-minus decision plus a complete Tier 3 Spec could become ready substantially sooner than the current combined document.

### Orchestrator verification notes (round 10)

Both reviewers independently caught the pre-hardening-D6 contradiction (Codex Blocking 2 = Fable C1), a regression from r12's pre-hardening-boundary edit. r13 addresses all three Codex blocking items and the material ones:

- **Blocking 1 (acceptance table vs activation matrix on late acceptance):** correct — the outcome table's first row keyed on "Neither Accepted by 2026-07-27 → inoperative" wrongly captures a 0137-accepted-July-28 case that the activation matrix routes to native-only. r13 rekeys the row to "Neither ever Accepted," adds the late-acceptance row to the table, and cross-references the activation matrix as authoritative for acceptance-timing. ✔
- **Blocking 2 (pre-hardening D6 two definitions):** the shared regression. r13 rewords "cannot satisfy a D6 outcome" to "cannot earn a creditable substrate outcome (1 or 2)" and sweeps bare "D6 outcome" uses; a full-LLP-0120 unhardened run establishes `llp0120_outcome = D6 achieved` only under the near-miss clause with credit withheld. ✔
- **Blocking 3 (0138 permits and prohibits pre-hardening Tier 3 runs):** correct and safety-relevant — declaring module insertion write-capable (r12) collided with the Workstream B freeze. r13 resolves it the safe way: **no Expose-side Tier 3 stock-KMI module insertion before the hardening deliverable lands.** Pre-hardening device work is limited to the stockcert oracle (stock Android, no Expose insertion) and bus-side observation (passive), neither of which inserts modules under Expose; the freeze is absolute for Expose-side insertion. ✔
- **Material 4 (identity omits module parameters + firmware runtime integrity):** correct and well-evidenced (losing the `msm_drm.ko dsi_display0=…rm69260…` arg selected the wrong panel — display-path doc line ~1206). r13 adds exact module argument strings, expected `/sys/module/*/parameters/*` values, and bootconfig/cmdline/DT selectors to the identity tuple, plus an immutable manifest-bound firmware store with runtime-request inventory, mediated fallback, and negative tests. ✔
- **Material 5 (0138 summaries can narrow/orphan the adoption):** r13 mirrors the critical Tier 3 invariants in 0138 Workstream B item 12 and success criteria ("including without limitation" the pinned section) and adds a 0138 tombstone guard. ✔
- **Material 6 (island causal premise overstated):** r13 changes "the evidence says the missing behavior is vendor-userspace policy" to an explicit hypothesis, with the requirement to distinguish it from kernel/DT/firmware/secure-world causes. ✔
- **Material 7 (acceptance defers substantive decisions; pin cycle self-referential):** r13 writes the LLP 0059↔0104 admissibility mapping inline (removing the deferral) and specifies a two-step / external-digest pin procedure; the remaining acceptance-appendix artifacts stay acceptance-time work the Decision names. ✔ (partial — the full appendix is acceptance-time)
- **Material 8 (broker TOCTOU):** correct security refinement. r13 requires canonical serialization + broker-owned deep copies of nested/pointer-bearing payloads, checked lengths/offsets, no island pointer kernel-visible, mutation-race/nested fuzz tests, and a TCB table distinguishing vendor-userspace containment from kernel-TCB Tier 3 code. ✔
- The recurring split suggestion remains the standing judgment difference (Fable accepts the non-normative-reference whole-document form; Codex prefers a physical split); documented, not mechanically accepted.

No decisive factual claim was found incorrect; the two reviewers' agreement on the D6-field regression is the strongest convergence signal so far, and r13 closes it plus the remaining contradictions.


## Round 11 — 2026-07-21

- **Family:** OpenAI (Codex)
- **Provider/runtime:** OpenAI Codex CLI v0.144.6 (`codex exec`), model `gpt-5.6-sol`, reasoning effort `ultra`, sandbox `read-only`, approval `never`, session id `019f83a2-54b8-7870-b2fd-aac31f506b57` (fresh session)
- **Date:** 2026-07-21
- **Revision under review:** `llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md` r13, commit `07413c1` (with co-revised LLP 0138)
- **Redaction:** none — read-only CLI against the local repository, per explicit human invocation of `/llp-super-refine`
- **Method:** same brief as prior rounds plus the independence rule and the four-property consistency check; the reviewer states it did not consult prior artifacts. Not shown the round-11 Fable review.
- **Verdict:** NOT READY (Fable round 11 independently returned READY on the same revision; the two disagreed, and several Codex findings are genuine defects introduced by r13's own fixes, so r14 addresses them)

### Verbatim review

1. **Overall assessment**

The strategic core is good. LLP 0137 correctly separates the long-term destination—mainline/upstreamable Linux and Expose-owned userspace—from the pragmatic substrate needed to stop hardware bring-up from blocking product work. The tiered model, host-runnable product interfaces, explicit timebox, and automatic pivot are substantially better than either pretending the current stock-KMI dependency is native or silently drifting into a Halium-shaped platform.

I specifically verified the requested safety dependency: LLP 0138 really does independently adopt the complete pinned Tier 3 contract under its own authority, retains it if 0137 is revised or tombstoned, repeats it in its required outcomes and Workstream B, and makes the pin an acceptance condition ([LLP 0138 §Tier 3 precondition](/Users/ccheever/projects/expose/llp/0138-project-convergence-reset.plan.md:52), [§Outcomes](/Users/ccheever/projects/expose/llp/0138-project-convergence-reset.plan.md:176), [§Workstream B](/Users/ccheever/projects/expose/llp/0138-project-convergence-reset.plan.md:315), [§Acceptance checklist](/Users/ccheever/projects/expose/llp/0138-project-convergence-reset.plan.md:694)). That load-bearing claim in 0137 is correct.

The proposal is nevertheless not ready. Its most important safety gate is circular: exact-device tests are part of the Tier 3 deliverable, but every run capable of performing those tests is forbidden until the tested deliverable has already landed. There are also material contradictions in the stockcert exception, near-miss state, authoritative outcome table, and LLP 0059/0104 maturity mapping. Finally, the island branch is knowingly close to impossible within its schedule and starts without a candidate capsule. I would accept a narrower Option C-minus now—Tier 3 hardening, native oracles, host work, and the dated pivot—and defer vendor-island authorization until evidence identifies an actual brokerable component.

I reviewed the exact 07413c1 revision and did not consult any prior `0137-*` review artifact.

2. **Strengths**

- The document is candid about architectural debt. It calls GKI and stock-KMI modules bootstrap exceptions rather than redefining them as the destination ([LLP 0137 §Mainline is the destination](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:248)). That accurately describes the mainline direction in [LLP 0002 §Kernel](/Users/ccheever/projects/expose/llp/0002-expose-os-architecture.rfc.md:55), [LLP 0016 §Kernel foundation](/Users/ccheever/projects/expose/llp/0016-key-decisions-log.decision.md:108), the proprietary-module caution in [LLP 0039](/Users/ccheever/projects/expose/llp/0039-kernel-foundation-rationale.research.md:171), and LLP 0059’s rejection of a unified-GKI strategy ([LLP 0059 §Kernel strategy](/Users/ccheever/projects/expose/llp/0059-broad-device-support-strategy.plan.md:277)).

- The Tier 3 contract is unusually concrete. It distinguishes graph closure from empirical necessity, inventories every boot-chain root, includes module arguments and effective parameters in identity, requires runtime firmware integrity, globally seals autoload, preserves `MODULE_SIG_PROTECT`, and demands durable failure evidence ([LLP 0137 §Stock-KMI contract](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:332)). Its diagnosis of the current implementation is accurate: the loader aggregates failures and continues ([expose-init.c](/Users/ccheever/projects/expose/src/phase0/nothing-builtin-init/expose-init.c:2635)), dependency packaging warns and skips missing files ([build-nothing-phone-builtin-initramfs-boot-probe.sh](/Users/ccheever/projects/expose/scripts/build-nothing-phone-builtin-initramfs-boot-probe.sh:941)), and the source-kernel builder disables signature protection by default ([build-nothing-phone-source-kernel-boot-probe.sh](/Users/ccheever/projects/expose/scripts/build-nothing-phone-source-kernel-boot-probe.sh:44)).

- The factual display spine checks out. The 170-module closure is broad and includes display, touch, GPU, and fingerprint material; fbcon/VT broke KMI compatibility while the stock-compatible configuration loaded 170/170 ([LLP 0122 §D1 inventory and closure](/Users/ccheever/projects/expose/llp/0122-nothing-phone-4a-pro-initial-stock-findings.research.md:240), [display decision §Evidence](/Users/ccheever/projects/expose/docs/nothing-phone-4a-pro-display-path-decision.md:99)). The module-parameter panel-selection problem and the absence of stable scanout are also accurately represented.

- The userspace island boundary is strong. A separate broker owns every real DRM fd; the island submits only typed IR; nested payloads are deep-copied before validation; no-bypass and mutation-race tests are explicit; sensitive pixels are constrained; and kernel modules are correctly kept in a different TCB ([LLP 0137 §Interface and isolation](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:707)). This faithfully strengthens LLP 0089’s explicit-interface, native-policy, and behavioral-parity principles ([LLP 0089 §Recommended boundary](/Users/ccheever/projects/expose/llp/0089-android-compat-fallback-boundaries.research.md:156)).

- The proposal is falsifiable. Candidate-capsule identification, brokerability, secure-world localization, fd-handoff survival, lawful reproduction, and conformance are gates with explicit disproof outcomes rather than invitations to enlarge the runtime ([LLP 0137 §Vendor-island admission gates](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:564)). The handoff concern is grounded in the actual Clear runs showing state release on fd close and retention while the same fd remains open ([LLP 0120 D3 evidence](/Users/ccheever/projects/expose/llp/0120-fastest-path-to-d6-on-device-shell.plan.md:624)).

- It preserves the meaning of D6 and subsequent product bars. Stockcert is evidence-only, display-only is not D6, and even a full D6 remains pre-Bar-A because D6 excludes touch, GPU, Wi-Fi, modem, camera, and daily-driver behavior ([LLP 0120 §Required](/Users/ccheever/projects/expose/llp/0120-fastest-path-to-d6-on-device-shell.plan.md:37), [§Non-goals](/Users/ccheever/projects/expose/llp/0120-fastest-path-to-d6-on-device-shell.plan.md:93), [LLP 0104 §Bar A](/Users/ccheever/projects/expose/llp/0104-reference-phone-exit-criteria.spec.md:40)).

- Its account of earlier guidance is generally fair. LLP 0133’s runtime-HAL triggers have not fired ([LLP 0133 §Why we do not just run the HAL](/Users/ccheever/projects/expose/llp/0133-vendor-hal-and-learning-the-dance.explainer.md:145)), and LLP 0136 really does specify a later conjunctive fallback-decision gate ([LLP 0136 §Decision gates](/Users/ccheever/projects/expose/llp/0136-most-plausible-nothing-phone-launch-attempt.research.md:693)). LLP 0137 openly replaces that posture with a calendar-bound opportunity-cost decision rather than claiming the old gate was satisfied.

3. **Concerns**

- **Blocking — The Tier 3 hardening precondition cannot be qualified under its own freeze.**

  **Evidence:** The contract requires exact-device empirical necessity evidence, controlled leave-one-out or runtime-autoload observations, and a real `request_module()` negative test on the admitted kernel ([LLP 0137](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:337)). It also requires recovery-time proof of the pre-module evidence sinks ([LLP 0137](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:466)). The deliverable is due before the first reset-window phone run ([LLP 0137](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:422)), while r13 then categorically forbids every Expose-side Tier 3 insertion until the deliverable lands ([LLP 0137](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:512)). LLP 0138 independently repeats the prohibition until the changes are implemented and tested ([LLP 0138](/Users/ccheever/projects/expose/llp/0138-project-convergence-reset.plan.md:74), [Workstream B item 12](/Users/ccheever/projects/expose/llp/0138-project-convergence-reset.plan.md:355)). Host tests cannot prove phone-specific autoload behavior, module closure, or post-recovery persistence.

  **Resolution criteria:** Define an explicit hardening-qualification phase: host/static preflight first, followed by a tightly bounded, attended, temporary-boot, non-credit exact-device qualification run with pinned artifacts, recovery proof, and stop conditions. Distinguish “implemented candidate” from “validated deliverable,” and change “before the first reset-window phone run” to “before the first non-qualification or D6-candidate run.” Alternatively, prohibit Tier 3 for the window and pivot. Packaging should mechanically reject all other module-loading artifacts while qualification is incomplete.

- **Material — The stockcert exception relies on the wrong risk boundary.**

  **Evidence:** Both documents exempt the instrumented-stockcert oracle because stock Android, rather than Expose Stage0, performs module insertion ([LLP 0137](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:512), [LLP 0138](/Users/ccheever/projects/expose/llp/0138-project-convergence-reset.plan.md:74)). But the project builds, instruments, selects, and boots the kernel. LLP 0114 records that `bootimg-stockcert-001` then loaded 89 signed `system_dlkm` modules and additional unsigned vendor modules with `sig_ok=0` ([LLP 0114](/Users/ccheever/projects/expose/llp/0114-nothing-phone-temporary-boot-probe-cross-machine-plan.plan.md:528)). The risk is kernel-context vendor execution, not which userspace issued `finit_module`; 0137 itself correctly places those modules in the kernel TCB and defines selection, packaging, and execution as Expose-controlled actions ([LLP 0137](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:334), [execution-rights rule](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:444)). “Zero vendor execution under Expose” is therefore misleading.

  **Resolution criteria:** Prefer deferring stockcert until hardening. If retained, describe it as an explicit single `runtime_mutation` exception to the freeze, not as outside it. Require exact stock build/partition/KMI/module identities, preserved stock-cert protection, bounded instrumentation, temporary boot, attended recovery and stop conditions, signed rights/risk determination, synthetic/no-personal-data operation, and permanent non-credit status.

- **Material — The near-miss state is unreachable and directly contradicts LLP 0138.**

  **Evidence:** LLP 0137 preserves “full D6, Tier 3 hardening outstanding” as a provisional outcome ([near-miss clause](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:531), [authoritative table](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:1135)). Yet the freeze bars every pre-hardening Expose-side Tier 3 insertion, while stockcert and passive observation cannot establish D6. LLP 0138 makes the contradiction textual: it says no pre-hardening Expose-side stock-KMI run may satisfy any LLP 0120 outcome, then immediately says such a run establishes `D6 achieved` ([LLP 0138 lines 74–100](/Users/ccheever/projects/expose/llp/0138-project-convergence-reset.plan.md:74)).

  **Resolution criteria:** Delete the near-miss row and seven-day tail while the categorical freeze remains. If a qualification run is intentionally allowed to double as D6—which I do not recommend—define that authority explicitly and reconcile both documents’ no-outcome language.

- **Material — The authoritative outcome table omits Tier 1 and Tier 2 native D6.**

  **Evidence:** Tiers 1 and 2 are expressly permitted native substrates and do not require the Tier 3 contract ([LLP 0137 §Permitted tiers](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:260)). But the mechanical outcome table recognizes native D6 only when Tier 3 hardening is `met` or `outstanding` ([LLP 0137 table](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:1135)). A Tier 1/2 result with `hardening_status = n/a` matches neither success row.

  **Resolution criteria:** Change the first row to “Tier 3 hardening met or not applicable,” formally define `n/a`, and mirror that state in LLP 0138’s three-field schema and terminal table.

- **Material — The LLP 0059/0104 crosswalk reverses the source maturity contracts.**

  **Evidence:** LLP 0137 maps `support_tier_0059 = Supported` to Bar B plus minimum C, but maps the higher `Reference` tier to only Bar A ([LLP 0137 crosswalk](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:318)). LLP 0059 defines Reference as its highest tier—everything tuned and benchmarked—and Supported as the next tier down ([LLP 0059 §Device Compatibility Tiers](/Users/ccheever/projects/expose/llp/0059-broad-device-support-strategy.plan.md:311)). LLP 0104 says a reference phone must be credible for daily life and targets Bar B plus enough Bar C; Bar A is only boot/render and explicitly insufficient ([LLP 0104](/Users/ccheever/projects/expose/llp/0104-reference-phone-exit-criteria.spec.md:10)). The note that “Supported/commercial is stricter than Reference” describes LLP 0104’s device postures, not a value of the `product_bar_0104` axis, whose values are A/B/C. Line 323 also weakens LLP 0089’s Reference rule from native-only for critical subsystems to merely native-first ([LLP 0089](/Users/ccheever/projects/expose/llp/0089-android-compat-fallback-boundaries.research.md:182)).

  **Resolution criteria:** Remove the crosswalk and require every assigned axis value to satisfy its own source contract, or adopt a monotone mapping through explicit source-document amendments. At minimum, no 0059 Reference device may be Bar-A-only, and the table must preserve LLP 0089’s native-only Reference rule.

- **Material — Gate A-0’s “first action” requirement is temporally impossible for evidence already used.**

  **Evidence:** The rights rule requires an owner-signed determination from the first acquisition, extraction, static analysis, selection, packaging, or execution action and before Gate A analysis ([LLP 0137](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:444)). Yet Gate A relies on an already completed composer static review ([LLP 0137](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:605)). The May record identifies extracted proprietary binaries and hashes and derives the composer/SDM structure ([static run record](/Users/ccheever/projects/expose/docs/d6-fleet/runs/20260504T112424Z-n-silver-gralloc-qos-composer-static.md:18), [findings](/Users/ccheever/projects/expose/docs/d6-fleet/runs/20260504T112424Z-n-silver-gralloc-qos-composer-static.md:63)). A July signature cannot retrospectively occur before those actions.

  **Resolution criteria:** Add an explicit legacy-evidence reconciliation rule: either a retrospective, artifact-specific provenance/rights/exposure record is allowed and pinned at acceptance, or the prior evidence is quarantined and the artifacts are lawfully reacquired and reanalyzed after Gate A-0. Do not imply that a prospective rule has already governed past work.

- **Material — The vendor-island branch is not a credible in-window execution plan.**

  **Evidence:** Gate A cannot yet name a candidate capsule and says the obvious composer service is only a Binder front end ([LLP 0137 Gate A](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:593)). The document then totals approximately nineteen person-days before the required kernel-config delta and requalification, with at most nine calendar days and one protected parallel workstream, and calls the island “close to structurally foreclosed” ([LLP 0137 §Aggregate budget honesty](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:1104)). Fail-closed conversion makes this safe, but it does not make it a good implementation plan; the acceptance and broker-design effort competes with the native work that the document says is actually expected.

  **Resolution criteria:** Adopt Option C-minus for this window: approve the tier vocabulary, Tier 3 work, native oracles, host independence, and pivot, but leave island execution unauthorized until a stock trace identifies a concrete lower payload and static analysis establishes brokerability. Otherwise provide a credible capacity increase, schedule, candidate capsule, and pre-Gate-A prototype before acceptance.

- **Minor — The post-window RFC gate is not mechanical enough.**

  **Evidence:** The Scope section correctly says standing compatibility architecture requires an RFC ([LLP 0137 §Scope](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:42)); LLP 0059 and LLP 0089 say the same ([LLP 0059](/Users/ccheever/projects/expose/llp/0059-broad-device-support-strategy.plan.md:13), [LLP 0089](/Users/ccheever/projects/expose/llp/0089-android-compat-fallback-boundaries.research.md:240)). Later, however, post-window vendor execution is conditioned only on an Accepted successor Decision ([LLP 0137 §Dated closure](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:947)).

  **Resolution criteria:** State explicitly that any successor authorizing continued island execution must be accompanied by an Accepted standing architecture RFC and the per-device Decision, unless it is another expressly finite experiment with its own expiry.

4. **Suggestions**

- After fixing the logic, split the persistent Tier 3/security contract, the one-off display experiment, and the reset schedule. LLP 0001’s large-document guidance exists precisely for independently implementable material ([LLP 0001 §Large RFCs](/Users/ccheever/projects/expose/llp/0001-rfc-process.guide.md:122)). A compact execution state machine should be the operator-facing artifact.

- Make the outcome system a typed tuple with machine-validated enums rather than prose crosswalks: substrate tier, distribution posture, support tier, product bar, D6 outcome, and hardening state. Generate the human table from that schema and reject impossible combinations.

- Land the acceptance bundle before status change: exact 0137/0120/0134 pins, canonical section digests, the stock-config provenance record, and the preregistered outcome file. I verified the stock Kconfig claim and digest, but the required provenance record is not yet committed.

- Strengthen LLP 0118’s clean-room boundary: broker schemas and native replay code should be derived from repository-safe protocol notes and traces, with exposure logs and an independent review, rather than directly from tainted decompiler output ([LLP 0118 §Artifact provenance rules](/Users/ccheever/projects/expose/llp/0118-ai-assisted-vendor-blob-reverse-engineering.research.md:182)).

- Add suspend/resume and wake-cycle behavior as a hard successor/promotion gate for any persistent island. It need not block D6, but both LLP 0059 and LLP 0091 identify suspend/power behavior as existential for a phone.

- Call bus observation and stockcert “oracles,” not “native candidates.” Neither can itself produce a native D6.

- Merge the 2026-08-19 product-channel decision and the 2026-08-26 target-or-host decision into one preregistered conditional decision record. Two overlapping decisions one week apart create unnecessary conflict risk.

- Extend broker-negative tests to cover `/proc/*/fd`, `pidfd_getfd`, `SCM_RIGHTS`, inherited descriptors, `io_uring`, BPF, broker restart, and authority reaping after island death.

5. **Open questions**

- What exact qualification run will prove the Tier 3 deliverable on hardware without violating the freeze?

- Is stockcert valuable enough to justify an explicit runtime-mutation exception, and exactly which stock/vendor modules will it execute?

- What is the actual candidate capsule and lower payload? Can it operate through typed IR without ever holding a real DRM fd?

- Can the broker-held-fd topology preserve armed panel state across vendor exit and subsequent native page flips, or is resident vendor participation unavoidable?

- What lawful-source and modified-environment facts exist for the already extracted artifacts, model/tool exposure, and a second operator’s reproduction path?

- Which subset of the Tier 3 contract can realistically be implemented and proven in four person-days? What evidence supports that estimate?

- Which fallback device is physically available and genuinely mainline-friendly now? LLP 0117 identifies candidates, but not an admitted and acquired product successor.

- What exact condition requires the standing compatibility RFC, and must it precede any post-window vendor execution?

- If the native path reaches D6 on Tier 1 or Tier 2, what exact outcome tuple is recorded?

- If no brokerable lower component is found, is the intended result immediate pivot, dependency reconnaissance, or a future broader Android-runtime proposal?

6. **Readiness verdict**

VERDICT: NOT READY

The core direction and most factual claims are strong, and LLP 0138 does independently adopt the Tier 3 precondition as required. However, the hardening gate currently prohibits the exact-device runs needed to validate itself; stockcert is an under-specified exception to that same risk boundary; the near-miss and native-outcome tables contain material state-machine defects; the LLP 0059/0104 mapping is wrong; and Gate A-0 cannot literally govern evidence already consumed. Those are unresolved correctness, feasibility, safety, and decision-quality concerns, not optional polish.

### Orchestrator verification notes (round 11)

Several findings are real defects introduced by r13's own edits; Fable round 11 missed them and Codex is correct on the merits. r14 fixes them:

- **Blocking (freeze circularity):** correct and important — r13's categorical "no Expose-side Tier 3 insertion before hardening" forbids the exact-device runs the hardening deliverable itself needs to validate (leave-one-out, real `request_module()` negative test, recovery-sink proof). r14 adds an explicit **hardening-qualification phase**: host/static preflight first, then a bounded, attended, temporary-boot, **non-credit** exact-device qualification run with pinned artifacts, recovery proof, and stop conditions is permitted (it is the deliverable's own validation, never a creditable run); "before the first reset-window phone run" becomes "before the first non-qualification/D6-candidate run." Distinguishes "implemented candidate" from "validated deliverable." ✔
- **Material (stockcert risk boundary):** correct — "zero vendor execution under Expose" is misleading since Expose builds/instruments/selects/boots the kernel and stock then loads `sig_ok=0` vendor modules in kernel context. r14 reframes stockcert as an explicit single `runtime_mutation` exception to the freeze with exact stock identities, preserved stock-cert protection, bounded instrumentation, temporary boot, attended recovery/stop conditions, signed rights, synthetic data, and permanent non-credit status. ✔
- **Material (near-miss unreachable + 0138 contradiction):** correct consequence of the freeze — with hardening preceding every Tier 3 D6-candidate run, a "D6 with hardening outstanding" state cannot arise. r14 removes the hardening-outstanding provisional state and its table row from both documents and fixes 0138's contradictory "no outcome / establishes D6" sentences. ✔
- **Material (outcome table omits Tier 1/2 native D6):** correct — Tiers 1/2 need no Tier 3 contract, so `hardening_status = n/a`, which matched no success row. r14 adds the Tier 1/2 native-D6 row, defines `n/a`, and mirrors it in 0138. ✔
- **Material (0059/0104 crosswalk reversed):** correct and a real r13 error — 0059's Reference is the *highest* tier and 0104 says a reference phone targets Bar B + minimum Bar C (Bar A is insufficient), so mapping Reference→Bar-A-only was backwards, and the crosswalk weakened 0089's native-only-for-critical to native-first. r14 corrects the mapping (Reference ≥ Bar B + min Bar C) and restores 0089's native-only Reference rule. ✔
- **Material (Gate A-0 retroactivity):** correct — the composer static review predates any July rights signature, so "determination before the first action" cannot literally govern already-consumed evidence. r14 adds a legacy-evidence reconciliation rule (retrospective artifact-specific provenance/rights record pinned at acceptance, or quarantine + lawful reacquisition). ✔
- **Material (island not credible in-window) / Minor (post-window RFC gate):** the standing C-minus/split disagreement; r14 adds that any successor authorizing continued island execution must carry the standing architecture RFC + per-device Decision (unless another finite experiment). The contingent-authorization form remains the answer to capacity.
- The stock-config provenance record and pre-registered outcome file remain acceptance-time deliverables the documents already require.

No decisive factual claim was found incorrect; the freeze-circularity, near-miss-unreachability, and crosswalk-reversal are the consequential catches and all are fixed in r14.


## Round 12 — 2026-07-21

- **Family:** OpenAI (Codex)
- **Provider/runtime:** OpenAI Codex CLI v0.144.6 (`codex exec`), model `gpt-5.6-sol`, reasoning effort `ultra`, sandbox `read-only`, approval `never`, session id `019f83b6-ab51-75f2-bd1e-a44aaaaaaac3` (fresh session)
- **Date:** 2026-07-21
- **Revision under review:** `llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md` r14, commit `e5d848f` (with co-revised LLP 0138)
- **Redaction:** none — read-only CLI against the local repository, per explicit human invocation of `/llp-super-refine`
- **Method:** same brief plus the independence rule and five-property consistency check; the reviewer states it did not consult prior artifacts. Not shown the round-12 Fable review.
- **Verdict:** NOT READY (Fable round 12 independently returned READY on r14; the two disagreed. Codex's Blocking 1 is a genuine correctness bug Fable rated only minor — recording D6-achieved before a Required LLP 0120 item is complete — so r15 addresses it)

### Verbatim review

1. **Overall assessment** — The proposal has strong architectural instincts. It keeps mainline Linux and Expose-native hardware policy as the destination, treats stock-KMI modules honestly as kernel-TCB code, and makes any vendor-userspace exception narrow, brokered, device-specific, non-shipping, and time-limited. Its characterization of the existing architecture and device evidence is largely accurate: LLPs 0002/0016 prefer mainline, LLP 0039 warns about proprietary out-of-tree modules, LLP 0059 rejects unified GKI as the general strategy, LLP 0089 keeps critical display policy native for Reference devices, and the Nothing display record really does show successful DRM/KMS activity without stable scanout.

The implementation-gap claims also check out. Stage0 counts module failures and continues; the builder warns and skips missing dependency entries; the source-kernel scripts default to disabling `CONFIG_MODULE_SIG_PROTECT`. The cited stock configuration and stockcert results are credible, although the load-bearing Kconfig evidence is not yet committed in the repository.

The proposal is nevertheless not ready for acceptance. Its authoritative outcome table creates a false-positive D6 state; LLP 0138’s independent Tier 3 adoption contains mutually inconsistent execution rules and an under-specified pin; physical-run safety is not imported consistently; and the island branch is admitted before a candidate exists despite being nearly structurally impossible within the stated capacity. I would adopt a smaller Option C-minus decision now—Tier 3 legalization, native oracles, and dated pivot—and defer Expose-side vendor execution until a candidate capsule and feasible isolation packet exist. I did not consult any prior `llp/reviews/0137-*` artifact.

2. **Strengths** —

- The architectural departure is explicit rather than disguised. LLP 0137 accurately distinguishes the project’s mainline destination from its temporary Android-common/GKI substrate and correctly identifies the necessary amendments to LLPs 0002, 0016, 0039, 0059, and 0089 (§Context; §Relationship to prior LLPs).

- The substrate tiers separate upstream code, Android-common kernels, stock-KMI modules, and vendor-userspace islands instead of treating “Android compatibility” as one undifferentiated mechanism (§Permitted substrate tiers). The promotion ceilings and distribution restrictions are directionally sound.

- The Tier 3 contract is unusually candid about its limits. It requires exact identities, a necessity-audited dependency closure, global autoload sealing, failure evidence, firmware integrity, update ownership, and executable negative tests; it also states clearly that digest pinning under an unlocked boot chain gives consistency rather than adversarial integrity (§Stock-KMI kernel-module contract; §Trust boundaries).

- The island design has a real no-bypass boundary. The island never receives a DRM primary or lease fd; the broker is the sole ioctl submitter; pointer-bearing payloads are canonicalized and deep-copied; and undeclared operations fail closed (§Interface and isolation contract). This respects the substance of LLP 0089 better than a generic libhybris-style runtime would.

- Gate C correctly says an island result is insufficient without the complete pinned LLP 0120 contract, including same-device evidence and lawful non-operator reproduction (§Vendor-island admission gates). That is the correct standard, even though the later outcome table contradicts it.

- The proposal is honest about uncertainty. It calls vendor-userspace causation a hypothesis, recognizes that the obvious composer service is only a front end, makes secure-world localization cancel the island, and predeclares handoff survival as a disproof criterion (§Display authority matrix; §Dated closure and pivot gate).

- LLP 0138 does actually contain an independent normative adoption of the Tier 3 contract. It appears in §Tier 3 stock-KMI fail-closed precondition and is repeated in the required outcomes, Workstream B, close-out guard, and acceptance checklist. The problem is the consistency and pinning of that adoption, not its absence.

3. **Concerns** —

1. **Blocking — the “completeness tail” falsely records an incomplete result as D6.**

   **Evidence:** LLP 0137 says that a run lacking “one documentation item (e.g. the non-operator reproduction run)” records `llp0120_outcome = D6 achieved` (§Stock-KMI kernel-module contract, lines 555–564; §Outcome decision table, lines 1147–1153). LLP 0138 mirrors this in §Tier 3 stock-KMI fail-closed precondition and its substrate-disposition table.

   LLP 0120 makes documentation and non-operator reproduction mandatory D6 conditions (§What D6 Does And Does Not Mean / Required, items 8–9). Its §D6 task says completion occurs only when the documentation, video, build/recovery artifacts, and independent repeat exist; §Done When distinguishes actual D6 from an explicitly non-D6 partial result. LLP 0134 §Summary likewise says attended discovery never removes final non-operator reproduction. LLP 0137 itself agrees in §Gate C.

   Stale references also remain to a “near-miss clause” and “hardening tail” after r14 says that state was removed (§Dated closure, lines 998–1006, 1089–1094, 1159–1161).

   **Resolution criterion:** Never set `llp0120_outcome = D6 achieved` until every pinned LLP 0120 requirement is complete. Use a separate nonterminal field such as `integrated_demo_observed` or `d6_candidate_pending_reproduction`, with outcome 3 applying at the deadline. Remove every stale near-miss reference. If the project genuinely wants a provisional milestone, amend LLP 0120 explicitly and ensure it remains labeled not-D6.

2. **Blocking — LLP 0138 is not yet a coherent standalone carrier of the Tier 3 precondition.**

   **Evidence:** LLP 0138 lines 74–83 and Workstream B item 12 expressly permit bounded, attended, non-credit hardening-qualification insertion before validation. But §Outcomes required, item 3, says the full contract must be met before **any** Expose-side stock-KMI insertion. The Workstream B preamble also freezes every new write-capable payload until all twelve items are implemented and tested, circularly catching the exact-device qualification needed to test item 12.

   Its acceptance checklist verifies only that an exact LLP 0137 commit/blob and the named heading exist. It does not require equality with the reviewed/final revision or validate the section digest. Multiple historical 0137 revisions contain the same heading with different bodies. LLP 0137’s stronger equality-and-digest requirement does not bind in the safety-critical 0138-only activation cell (§Dated closure and pivot gate, lines 970–987; LLP 0138 §Acceptance checklist).

   **Resolution criterion:** Change “any insertion” to “any non-qualification, D6-candidate, or creditable insertion”; make the Workstream B preamble explicitly exempt only the named qualification harness and stockcert oracle after host/static preflight; and copy the accepted-revision equality, canonical section-digest algorithm, expected digest, and validator requirement into LLP 0138 itself. Prefer extracting the contract into a standalone normative Spec pinned identically by both documents.

3. **Material — physical-run safety is imported only for Gate B0, not globally.**

   **Evidence:** LLP 0137 Gate B0 explicitly imports LLP 0134’s operator, recovery, and destructive-write rules. Tier 3 qualification, source-kernel requalification, bus observation, stockcert execution, and native replay specify attendance and recovery in prose but do not explicitly inherit LLP 0134’s claim rules, atomic locks, capsule requirements, stop conditions, or LLP 0126’s host and serial discipline. This matters in the 0137-accepted/0138-not-accepted activation cell, where LLP 0138’s global import does not apply.

   LLP 0126 §First Rule requires identifying both host and serial before phone operations. LLP 0134 §§Claim Rules, Atomic Locks, Run Capsule Requirements, Common Safety Rules, Destructive Write Policy, and Stop Conditions are the existing operational safety substrate.

   **Resolution criterion:** Add one global normative rule covering every phone-side action under LLP 0137, explicitly pinning LLP 0126 and the named LLP 0134 safety sections. Enumerate any exceptions. Add LLP 0126 to `Related` and the acceptance manifest.

4. **Material — the island branch is not a credible executable option within this window.**

   **Evidence:** Gate A requires a named candidate capsule, lower payload, dependency closure, and credible interception point; Open Question 1 admits no such candidate exists. The composer static evidence supports the adverse conclusion that `vendor.qti.hardware.display.composer-service` is a Binder front end, not a known RM69260-start payload.

   LLP 0137 totals roughly nineteen person-days before the source-kernel namespace/cgroup delta and full KMI requalification, with at most nine calendar days before conversion, two attended sessions per week, and a protected host workstream (§Aggregate budget honesty). LLP 0138 simultaneously assigns Charlie the phone, safety, host, and decision responsibilities and schedules full Tier 3 hardening by day 3. The proposal itself calls the island “close to structurally foreclosed.”

   The stock Kconfig assertion appears correct in the available local artifact, but no committed provenance/config record currently lets a reviewer validate the six load-bearing options from commit `e5d848f`. LLP 0137 already acknowledges this missing acceptance artifact (§Dated closure and pivot gate, lines 1012–1020).

   **Resolution criterion:** Either select pure C-minus for this window, or require before acceptance: the candidate capsule, brokerability analysis, committed Kconfig provenance, source-kernel build result, requalification plan, named parallel owners, attended-session allocation, and a resource-loaded critical path showing that the dates can be met. With the current fixed dates and ownership, C-minus is the credible choice.

5. **Material — the document is the wrong-sized authority unit.**

   **Evidence:** LLP 0137 acknowledges that it combines Decision, Spec, and Plan material and exceeds 1,700 lines (§Scope and non-goals). Its permanent tier/security obligations, temporary experiment authorization, and dated pivot have different lifetimes. LLP 0000 §Types and statuses distinguishes proposals, normative Specs, settled Decisions, and execution Plans; LLP 0001 §Large RFCs recommends decomposition around independently reviewable and maintainable topics.

   The current duplication has already produced functional drift: stale near-miss references, a conflicting 0138 mirror, and unequal pin rules.

   **Resolution criterion:** Split this into a short umbrella Decision, a persistent Tier 3/isolation Spec, and an expiring spike Plan. Bind them with one machine-readable atomic acceptance record. If the monolith is retained, normative duplicated clauses must be generated from a single schema and exhaustively checked for contradictory activation states.

6. **Minor — the 0059/0104 crosswalk is too lossy for a purported admissibility map.**

   **Evidence:** LLP 0137 maps 0059 Community to minimum Bar A (§Permitted substrate tiers). LLP 0059 §Device Compatibility Tiers requires calls, basic camera, connectivity, and a functional daily-driver posture for Community, while LLPs 0091/0104 define Bar A as boot/render only and explicitly not a phone. LLP 0137’s “union of restrictions” caveat prevents an actual waiver, but the scalar map remains easy to misapply.

   **Resolution criterion:** Keep these as independent capability predicates, or express Community as `Bar A + connectivity + call + basic camera + maintainer/test obligations`. State mechanically that Bar-A-only never satisfies Community.

7. **Minor — several authority and lifecycle statements need correction.**

   **Evidence:** LLP 0137 says LLPs 0059/0089 require a per-device Decision; they require explicit boundaries, measurements, and a standing RFC, but the formal per-device Decision is 0137’s stricter rule (§Dated closure). §Scope categorically promises extraction into a standing RFC, while close-out later makes that conditional. Tombstone instructions do not explicitly move the document under `llp/tombstones/` as LLP 0000 requires. “Gate A — authorization to build (static only)” is misleading because item 8 permits exact-device source-kernel requalification.

   **Resolution criterion:** Attribute the per-device Decision requirement to LLP 0137; reconcile the standing-RFC rule; require the physical tombstone move; and rename Gate A to describe its qualification exception accurately.

4. **Suggestions** —

- Encode the activation matrix and outcome table as machine-readable state, then model-check invariants such as `D6 achieved ⇒ all LLP 0120 requirements`, `Tier3 credit ⇒ prior validation`, and `vendor execution ⇒ dual acceptance + date + Gates A/B0/B1`. A small property-based checker or Alloy/TLA+ model would likely have caught the current contradictions.

- Create a content-addressed “substrate attestation capsule” containing document blobs and section digests, kernel/config/compiler identities, module and firmware manifests, rights record, safety imports, artifact purpose, and gate state. Packaging should consume the capsule rather than prose labels.

- Use the stockcert oracle primarily to synthesize a native, typed display state machine: collect differential traces across mode, brightness, and power transitions; reduce them into conformance fixtures; replay the minimal validated sequence natively. The broker/schema tooling remains valuable even if vendor userspace never executes under Expose.

- Enforce the synthetic-D6 privacy boundary structurally with a dedicated build mode and fixed test-frame producer, so arbitrary application or personal surfaces cannot enter a vendor-visible buffer.

- Rename `hardening_status` to `stock_kmi_contract_status`. The current contract limits variability and attack surface but does not make kernel-context proprietary code “hardened” in the ordinary security sense.

5. **Open questions** —

1. What exact executable or library entry point is the island candidate, what lower RM69260 operation does it produce, and where can its DRM/open/ioctl expectations be intercepted without giving it a real fd?
2. Can the required namespace/cgroup config delta preserve KMI, stock certificate behavior, and the complete display/module closure?
3. What measured work breakdown supports four person-days for Tier 3 hardening and the day-3 target, given the currently absent verifier, autoload seal, firmware inventory, two-sink proof, and negative-test harness?
4. Which exact artifact license or device terms authorize extraction, modified-environment execution, model/tool exposure, and lawful acquisition by a second operator?
5. Is a resident display island ever an acceptable post-window architecture, or is its only legitimate output a trace and native replay?
6. Which mainline-friendly physical fallback is actually obtainable and accessible by the day-7 gate?
7. What single machine-readable state vocabulary will distinguish qualification, candidate, pending reproduction, D6 achieved, substrate credit, and expiry without relabeling ambiguity?
8. What are the two genuinely independent pre-module evidence sinks, and how are both tested without relying on the rejected module closure?

6. **Readiness verdict** —

VERDICT: NOT READY

The proposal has a defensible strategic direction and unusually thoughtful fail-closed machinery, but its authoritative D6 semantics are wrong, LLP 0138’s independent safety carrier is internally contradictory and insufficiently pinned, and the vendor-island branch lacks both a candidate and a credible schedule. Those are unresolved correctness, safety, feasibility, and decision-quality concerns—not optional polish.

### Orchestrator verification notes (round 12)

Codex's blocking items are genuine; Fable rated the first only minor (C3), but on the strict LLP 0120 reading Codex is right. r15 fixes them:

- **Blocking 1 (completeness tail falsely records D6):** correct — non-operator reproduction is a *Required* LLP 0120 item, so recording `llp0120_outcome = D6 achieved` while it is pending is a false record. r15 changes the tail to a **nonterminal** `d6_candidate_pending_reproduction` state (never `D6 achieved`) that converts to D6 achieved/outcome 1 only when reproduction lands within 7 days, else outcome 3; stale "near-miss"/"hardening tail" references are removed. ✔
- **Blocking 2 (0138 not a coherent standalone carrier):** correct on both sub-points — (a) 0138's "before any Expose-side insertion" and the Workstream B blanket freeze circularly caught the qualification runs needed to test item 12; r15 scopes both to "non-qualification/D6-candidate/creditable" insertion and exempts the named qualification harness + stockcert. (b) 0138's acceptance checklist only checked commit+heading existence, not accepted-revision equality or a section digest; r15 copies 0137's equality + canonical section-digest requirement into 0138. ✔
- **Material 3 (physical-run safety only at Gate B0):** correct — qualification/requalification/bus/stockcert/replay runs did not globally inherit LLP 0134's claim rules/atomic locks/stop conditions or LLP 0126's host-serial discipline, which matters in the 0137-accepted/0138-not cell. r15 adds one global rule pinning LLP 0126 + the named LLP 0134 sections to every phone-side action under this Decision, and adds LLP 0126 to Related. ✔
- **Material 4/5 (island credibility / document size):** the standing C-minus and split disagreements; the contingent-authorization form and non-normative-reference framing remain the answers, documented.
- **Minor 6 (Community crosswalk):** correct — 0059 Community requires calls/basic-camera/connectivity, so Bar-A-only never satisfies it. r15 expresses Community as Bar A + connectivity + call + basic camera. ✔
- **Minor 7 (authority/lifecycle):** r15 attributes the per-device Decision requirement to this Decision (0137's stricter rule), reconciles the standing-RFC promise, requires the physical `llp/tombstones/` move, and renames Gate A to reflect the item-8 requalification exception. ✔

No decisive factual claim was found incorrect; the completeness-tail false-D6 and the 0138 qualification-freeze circularity are the consequential catches, both fixed in r15.


## Round 13 — 2026-07-21

- **Family:** OpenAI (Codex)
- **Provider/runtime:** OpenAI Codex CLI v0.144.6 (`codex exec`), model `gpt-5.6-sol`, reasoning effort `ultra`, sandbox `read-only`, approval `never`, session id `019f83ca-0b48-78f1-89d9-6f17a2b4fb33` (fresh session)
- **Date:** 2026-07-21
- **Revision under review:** `llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md` r15, commit `cf45da1` (with co-revised LLP 0138)
- **Redaction:** none — read-only CLI against the local repository, per explicit human invocation of `/llp-super-refine`
- **Method:** same brief plus the independence rule and five-property consistency check; the reviewer states it did not consult prior artifacts. Not shown the round-13 Fable review.
- **Verdict:** NOT READY (Fable round 13 also NOT READY on r15, agreeing on the 0138 reproduction-tail prose contradiction; Codex found three additional blocking items, one a logic bug r15 introduced)

### Verbatim review

1. **Overall assessment**

The core proposal is a good idea: it legalizes the project’s actual bootstrap dependencies without redefining Android/GKI as Expose’s product architecture, places proprietary kernel code honestly inside the kernel TCB, protects host-product progress, and creates a dated path to stop investing in Nothing if the lane does not converge. Its descriptions of the governing LLPs, current display evidence, stockcert results, and implementation gaps are overwhelmingly accurate.

The plan is also unusually candid about uncertainty. It does not claim that vendor userspace owns the missing display behavior, that a one-shot handoff will work, or that the island path is likely to fit the window. As a controlled pivot mechanism, this is substantially better than continued implicit exception-making.

However, r15 is not ready for acceptance. There are unresolved safety errors in the Tier 3 load transaction and broker gates, plus two contradictions in LLP 0138 that break the activation matrix on which 0137 relies. I verified that LLP 0138 really does independently adopt the Tier 3 fail-closed precondition; the problem is not missing adoption. The problem is that its standalone acceptance rule is unsatisfiable and its reproduction-tail prose contradicts both LLP 0137 and its own table.

2. **Strengths**

- The architecture/bootstrap distinction is clear and useful. LLP 0137 preserves mainline/upstreamable Linux and Expose-owned policy as the destination while explicitly treating GKI, stock-KMI modules, and any vendor island as bounded device substrates. That accurately reconciles LLP 0002 §“1. Kernel: Linux,” LLP 0016 §§“Kernel foundation” and “Base system,” LLP 0039 §§“Out-of-tree proprietary kernel modules” and “Recommendation,” and LLP 0059 §“Kernel Strategy: Per-SoC-Family” (LLP 0137 §§“Context,” “Mainline is the destination,” and “Product development must remain substrate-independent”).

- It characterizes prior compatibility policy accurately. LLP 0059 does say a per-subsystem compatibility strategy needs its own RFC and plan; LLP 0089 keeps display/compositor policy native and Reference critical subsystems native-only. LLP 0137 correctly calls the proposed panel-policy island a temporary departure rather than pretending it was already authorized (LLP 0137 §§“Scope and document type,” “Permitted substrate tiers,” and “Display authority matrix”; LLP 0059 §§“Summary” and “Per-Subsystem Compat Bridge Architecture”; LLP 0089 §§“What must stay native” and “Recommended boundary”).

- The Tier 3 threat model is strong. The proposal correctly distinguishes kernel-TCB code, manifest consistency under an unlocked boot chain, and userspace containment. Its stockcert characterization also checks out: LLP 0114 §“M5: Controlled Kernel Delta” records that the extracted stock certificate restored `sig_ok=1` for signed `system_dlkm` modules while unsigned vendor modules remained `sig_ok=0`; 0137 does not overclaim blanket module authentication (LLP 0137 §§“Stock-KMI kernel-module contract” and “Trust boundaries”).

- The current implementation audit is factual. Stage0 counts failures but continues loading in [expose-init.c](/Users/ccheever/projects/expose/src/phase0/nothing-builtin-init/expose-init.c:2627); the initramfs builder warns and skips unresolved entries in [build-nothing-phone-builtin-initramfs-boot-probe.sh](/Users/ccheever/projects/expose/scripts/build-nothing-phone-builtin-initramfs-boot-probe.sh:974); and the source-kernel builder defaults to disabling `MODULE_SIG_PROTECT` in [build-nothing-phone-source-kernel-boot-probe.sh](/Users/ccheever/projects/expose/scripts/build-nothing-phone-source-kernel-boot-probe.sh:44). LLP 0137 accurately treats all three as work to fix, not completed controls.

- The stock configuration premise is factually correct. The local extracted `stock.config` has SHA-256 `f21f8de739dc13dd5af6fda290ab62322968836af5133f4cb32c02c1a4f6ff18` and confirms `PID_NS`, `CGROUP_PIDS`, and `CFS_BANDWIDTH` are unset while `CGROUP_BPF`, `NET_NS`, `SECCOMP_FILTER`, and `MODULE_SIG_PROTECT` are set. Gate A therefore correctly requires a source-kernel configuration change and full requalification.

- The evidence discipline is excellent. The display document supports the broad 170-module closure, the `msm_drm` panel-selector issue, corrected RM69260 KMS progress, and the lack of stable scanout. LLP 0120’s D3 log supports the fd-lifetime claims: run 104 loses state after child exit, run 105 is the held-fd control, and runs 121/122 release state after close. LLP 0137 correctly treats one-shot handoff as a hypothesis with an explicit disproof test rather than an assumed architecture (LLP 0137 §§“Interface and isolation contract” and “Conformance suites”; display decision §§“Decision” and “Console Substrate”; LLP 0120 §“D3. Display Up”).

- The dated pivot is valuable. LLP 0137 accurately distinguishes LLP 0133’s qualified reopening triggers from LLP 0136’s later conjunctive fallback-decision gate, acknowledges neither has fired, and takes responsibility for replacing them with a calendar decision. The automatic conversion and host-schedule defaults are appropriately fail-closed (LLP 0137 §§“Context,” “Vendor-island admission gates,” and “Dated closure and pivot gate”; LLP 0133 §“Why we don’t just run the vendor HAL”; LLP 0136 §“Decision gates that improve the odds”).

- LLP 0138’s independent adoption is substantive. Its §§“Activation, ownership, and capacity,” “Tier 3 stock-KMI fail-closed precondition,” “Outcomes required,” and Workstream B item 12 independently carry the full pinned contract, qualification carve-out, same owner, day-3 target, and 2026-08-05 cutoff.

3. **Concerns**

1. **Blocking — LLP 0138 still has mutually incompatible reproduction-tail states.**

   Evidence: LLP 0120 §“Required” makes non-operator reproduction a Required D6 item. LLP 0137 §“Stock-KMI kernel-module contract” and its §“Outcome decision table” therefore correctly use the nonterminal `d6_candidate_pending_reproduction`, explicitly not `D6 achieved`. LLP 0138 §“Tier 3 stock-KMI fail-closed precondition” instead says missing reproduction can record `llp0120_outcome = D6 achieved`, and falsely says this mirrors 0137. LLP 0138’s own §“Terminal outcome” table uses the corrected nonterminal state, while §§“Outcomes required,” “Terminal outcome,” and “Success criteria” still require a terminal outcome by August 19. LLP 0137’s r15 Revision history also incorrectly says all stale text was removed.

   Resolution criterion: define one authoritative state machine and reconcile every occurrence in both documents. Prefer leaving `llp0120_outcome` unset while a separate `d6_completion_state = candidate_pending_reproduction` is active. LLP 0138 must explicitly allow that provisional state through August 26, keep host work schedule-driving from August 19, and convert it only to D6/outcome 1 or outcome 3. A validator must reject “D6 achieved” whenever any pinned LLP 0120 Required item is missing.

2. **Blocking — the 0138-only activation cell cannot satisfy its own acceptance checklist.**

   Evidence: LLP 0137 §“Dated closure and pivot gate” relies on 0138’s independent adoption when 0137 is not accepted. LLP 0138 §“Acceptance checklist” permits native-only acceptance with LLP 0137 non-operative, but then requires the pin to equal “the LLP 0137 revision actually accepted” and says that equality applies even in the 0138-only cell. No 0137 revision is accepted in that cell.

   Resolution criterion: specify two mechanically distinct modes:

   - Dual acceptance: the pin must equal the accepted LLP 0137 revision.
   - 0138-only: the 0138 acceptance record must explicitly approve and pin a reviewed 0137 section/blob as incorporated text while leaving the rest of 0137 non-operative.

   A cleaner resolution is to extract the Tier 3 contract into an independently accepted normative document that both LLPs pin.

3. **Blocking — the Tier 3 load transaction is not fail-closed during construction or partial failure.**

   Evidence: LLP 0137 §“Stock-KMI kernel-module contract” seals autoload only after the approved union has loaded. A module can trigger `request_module()` while earlier modules initialize. The current loader additionally treats `EEXIST` as success in [expose-init.c](/Users/ccheever/projects/expose/src/phase0/nothing-builtin-init/expose-init.c:2617), even though an ambient helper could have loaded a same-name, non-manifest instance; name-set equality cannot establish the in-memory artifact’s identity. The same section defines partial-load abort as “no further … vendor execution,” which is impossible once earlier modules have initialized and started workqueues or callbacks.

   Resolution criterion: before the first admitted insertion, disable and read back automatic usermode-module loading while retaining only the pinned explicit-fd loader. Reject `EEXIST` unless the already-loaded instance has separately established identity. Load and verify the exact union, attest parameters and firmware, then set and read back irreversible `kernel.modules_disabled=1`. Add negative tests for preloaded wrong-artifact/EEXIST and `request_module()` during module initialization. On any mid-sequence failure, stop further Expose-triggered insertion, record evidence, and immediately reset or safe-halt; explicitly acknowledge that already-loaded kernel code may continue until reset.

4. **Blocking — Gate B1 and Gate C do not unambiguously require broker stage 2.**

   Evidence: LLP 0137 §“Vendor-island admission gates” lets Gate B1 authorize creditable execution once the broker rejects an undeclared operation. In §“Interface and isolation contract,” broker stage 1 already does that but deliberately defers value/range checking for admitted operations. The same section acknowledges that opaque DCS/timing values, transition ordering, dwell time, brightness, refresh, timeout, and retry choices can wedge or stress the panel. Gate C adds conformance and measurement but never explicitly says stage 2 must be active.

   Resolution criterion: state that stage 1 is limited to stock-side compilation and tightly bounded Gate B0 non-credit reconnaissance. Every Gate B1 or Gate C run must use stage 2 with enforced values, ranges, ordering, dwell, brightness, refresh, timeout, and retry limits, plus the corresponding negative tests, before vendor code can affect the physical device.

5. **Material — the mechanical acceptance bundle is neither completely defined nor present.**

   Evidence: LLP 0137 §“Dated closure and pivot gate” requires a two-step tag or acceptance record, exact blobs, canonical section digests, validators, provenance evidence, and exact LLP 0134 safety pins. No canonical serialization algorithm, schema, validator, fixtures, or pre-drafted acceptance record exists at `cf45da1`. The stock Kconfig facts are verifiable locally, but the promised committed provenance record is absent. In 0138-only mode, LLP 0138’s checklist pins 0137 and 0120 but not the relevant LLP 0126 host/serial rule or the exact LLP 0134 safety sections that 0137 requires pinned.

   Resolution criterion: before either status changes to Accepted, land a checked-in acceptance-manifest schema, exact section-extraction/digest algorithm, validator, fixtures for every activation cell, committed stock-config provenance, and exact LLP 0126/0134 section pins. Test missing pins, wrong blobs, renamed headings, digest mismatches, and both dual and 0138-only authority modes.

6. **Material — the second durable evidence sink is underspecified at a dangerous boundary.**

   Evidence: LLP 0137 §“Stock-KMI kernel-module contract” suggests `pstore` plus a “persistent boot-artifact error record.” LLP 0122 §§“Stock Bootargs Clues” and “Canonical Linux Stock-Kernel Probe Runner” show that ramoops is registered but previous attempts retrieved zero files. LLP 0122 §“init_boot Flash Failure Mode” also records a malformed persistent path reaching EDL-only state. Meanwhile LLP 0138 Workstream B freezes write-capable payloads until its general write-safety controls land, except for hardening qualification. “Persistent boot-artifact error record” could therefore be misread as permission for an early boot-chain write under the exception.

   Resolution criterion: state that qualification may not write boot-chain partitions. Any persistent/raw sink must first satisfy LLP 0138 Workstream B items 1–11 and the imported LLP 0134 destructive-write rules. Name the exact two sinks and prove post-recovery retrieval; prefer a proven ramoops configuration plus an ordinary predeclared data/rootfs record.

7. **Material — the selected island path is not presently an executable plan.**

   Evidence: LLP 0137 §“Aggregate budget honesty” calculates roughly nineteen person-days before the source-kernel isolation delta and full requalification, which it says may rival the rest. Most work must fit within at most nine calendar days, two attended sessions per week, and a protected host workstream. Gate A still lacks a named candidate capsule, and the composer evidence is adverse. The document itself concludes that the island path is “close to structurally foreclosed.”

   Resolution criterion: either adopt pure Option C-minus for this window—Tier 3 hardening, the two native candidates, native replay, and a successor Decision only if they justify an island—or provide a dependency-ordered critical path with named parallel owners and actual capacity showing how Gate A/B0 can fit without borrowing from host work or weakening the cutoff.

8. **Material — the authoritative close-out surface still contains execution defects.**

   Evidence: the mechanically authoritative outcome table says “Nothing qualifying D6 by 2026-08-19” in the failure row; it must mean “No qualifying D6 on Nothing.” Separately, §“Scope and document type” makes standing-RFC extraction a required dated close-out action, but no authoritative outcome row or LLP 0138 close-out item gives it an explicit owner, delivery action, or failure disposition.

   Resolution criterion: correct the table row, add the RFC extraction to every applicable close-out path with owner and due date, and state that 0137 remains Active until an Accepted carrier has taken every persistent obligation.

9. **Minor — one source attribution remains wrong.**

   Evidence: §“Scope and document type” correctly says the per-device Decision requirement is 0137’s own stricter rule. Later, §“Dated closure and pivot gate” says it is a Decision “that LLP 0059/0089 require.” Those documents require explicit boundaries, measurements, and a standing RFC, not a formal per-device Decision.

   Resolution criterion: change the later sentence to distinguish the standing RFC required by LLP 0059/0089 from the per-device Decision required by LLP 0137.

4. **Suggestions**

- Extract the Tier 3 contract, acceptance manifest, and outcome state machine into a small normative Spec. Generate or validate the duplicated 0137/0138 tables from one machine-readable source. The current drift demonstrates the maintenance cost of keeping them manually synchronized.

- Turn module admission into an explicit two-phase transaction: preseal ambient autoload, hash-and-load each open fd, verify effective parameters immediately, finalize the exact union, irreversibly disable modules, then attest `/proc/modules`, taint, and firmware state.

- Preserve two trust roots in the source kernel: the extracted stock certificate for signed stock modules and an Expose build certificate for signed helper modules. Alternatively, build the minimal Expose helpers into the kernel.

- Include `modules.alias`, `modules.softdep`, and `modules.blocklist` in the named multi-root inventory. The current builder already copies them, and they affect implicit roots and ordering.

- Split “experience reference” from “architecture reference.” Nothing could remain a golden interaction/benchmark device while explicitly not being the reference implementation of the kernel/device boundary. Alternatively, cap architecture-Reference at Tier 2 and permit Tier 3 only through Supported promotion.

- Rename the `distribution_posture = community` value to avoid collision with LLP 0059’s `Community` support tier.

5. **Open questions**

- What exact executable or library entry point is the candidate capsule, and can its dependency closure operate without ever receiving a real DRM fd?

- Can automatic module loading be disabled before the first explicit insertion on the exact kernel, and how will an `EEXIST` instance be authenticated?

- What are the two durable pre-module evidence sinks, and can both be retrieved after recovery without a persistent boot-chain write?

- Is there real parallel capacity for the nineteen-person-day island path plus kernel requalification, or should the window formally select pure C-minus now?

- In the 0138-only cell, what precise authority act approves the incorporated 0137 text without accepting the rest of 0137?

- Can a second operator lawfully obtain every proprietary artifact needed for an outcome-2 reproduction?

- Which pre-registered stockcert-oracle or bus-observation result distinguishes normal-world vendor policy from a TrustZone, hypervisor, firmware-vote, or kernel/DT blocker?

- Should Reference status mean “best product experience,” “architectural exemplar,” or two separately recorded labels?

6. **Readiness verdict**

VERDICT: NOT READY

The proposal’s direction is sound and most factual claims check out, including LLP 0138’s genuine independent Tier 3 adoption. Readiness is blocked by the contradictory reproduction state, the impossible 0138-only pin rule, the pre-seal autoload/`EEXIST` and partial-load gaps, and the failure to require stage-2 broker enforcement for creditable execution. The acceptance machinery, safety pins, evidence sinks, and island schedule also need material clarification before this can safely become operative.

### Orchestrator verification notes (round 13)

Both reviewers caught the 0138 reproduction-tail prose contradiction; Codex added three more blocking items, all genuine. r16 fixes them:

- **Blocking 1 (0138 reproduction-tail contradiction):** same as Fable's C1 — r15's string-replace silently missed the 0138 precondition paragraph (line-break mismatch), leaving stale "completeness tail … `D6 achieved`" prose contradicting 0138's own table and 0137. r16 rewrites the paragraph to the nonterminal `d6_candidate_pending_reproduction` wording. ✔
- **Blocking 2 (0138-only cell cannot satisfy pin-equality):** a real logic bug r15 introduced — "the pin must equal the LLP 0137 revision *actually accepted*" is unsatisfiable in the 0138-only cell where no 0137 is accepted. r16 defines two modes: dual acceptance (pin = accepted 0137) vs 0138-only (the 0138 acceptance record approves and pins a *reviewed* 0137 section/blob as incorporated text, 0137 otherwise non-operative). ✔
- **Blocking 3 (Tier 3 load not fail-closed during construction):** correct — autoload was sealed only *after* the union loads, but a module can `request_module()` during earlier init, and the loader treats `EEXIST` as success (expose-init.c:2617) though name-set equality can't establish artifact identity. r16 requires disabling+reading-back automatic usermode loading *before* the first admitted insertion (retaining only the pinned explicit-fd loader), rejecting `EEXIST` unless identity is separately established, then `modules_disabled=1` after the verified union, negative tests for preloaded-wrong-artifact/`EEXIST` and `request_module()` during init, and a mid-sequence-failure rule that stops further Expose insertion + records + resets/safe-halts while explicitly acknowledging already-loaded kernel code may continue until reset. ✔
- **Blocking 4 (Gate B1/C don't require broker stage 2):** correct — stage 1 already rejects undeclared operations but defers value/range checks, so Gate B1/C could authorize creditable execution without the enforcement that prevents panel-wedging. r16 states stage 1 is limited to stock-side compilation + Gate B0 non-credit reconnaissance, and every Gate B1/C run must use stage 2 with enforced values/ranges/ordering/dwell/brightness/refresh/timeout/retry limits + negative tests before vendor code affects the device. ✔
- **Material 6 (second evidence sink dangerous boundary):** correct — r16 states qualification may not write boot-chain partitions; any persistent/raw sink must first satisfy LLP 0138 Workstream B items 1–11 and the imported LLP 0134 destructive-write rules; prefer a proven ramoops config + an ordinary predeclared data/rootfs record with proven post-recovery retrieval. ✔
- **Material 8 (close-out surface defects):** r16 fixes the outcome-table failure-row wording ("No qualifying D6 on Nothing") and gives the standing-RFC extraction an owner/date and failure disposition, keeping 0137 Active until an Accepted carrier takes every persistent obligation. ✔
- **Material 5 (acceptance bundle not present) / Material 7 (island credibility):** the acceptance schema/validator/provenance are acceptance-time deliverables the document already requires (this refine moves Draft→Review, not Accepted); r16 adds the LLP 0126/0134 section pins to 0138's checklist. Island credibility remains the standing C-minus/contingent-authorization discussion.
- **Minor 9 (per-device attribution):** r16 fixes the second sentence to distinguish the standing RFC (0059/0089) from the per-device Decision (0137's own rule).

No decisive factual claim was found incorrect; the pin-equality logic bug, the load-transaction fail-closed gap, and the Gate B1/C stage-2 requirement are the consequential new catches, all fixed in r16.


## Round 14 — 2026-07-21

- **Family:** OpenAI (Codex)
- **Provider/runtime:** OpenAI Codex CLI v0.144.6 (`codex exec`), model `gpt-5.6-sol`, reasoning effort `ultra`, sandbox `read-only`, approval `never`, session id `019f83dc-149a-7202-9e8a-600dc45a0ef4` (fresh session)
- **Date:** 2026-07-21
- **Revision under review:** `llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md` r16, commit `41df392` (with co-revised LLP 0138)
- **Redaction:** none — read-only CLI against the local repository, per explicit human invocation of `/llp-super-refine`
- **Method:** same brief plus the independence rule, five-property consistency check, and the LLP 0005 readiness calibration (READY = no unresolved *material* defect; acceptance-time deliverables and reasonably-rejected structural preferences are not material blockers). Not shown the round-14 Fable review.
- **Verdict:** NOT READY (Fable round 14 independently returned READY on r16; the two disagreed. Codex's findings are genuine subtle defects Fable missed, so r17 addresses them)

### Verbatim review

1. **Overall assessment**

The central decision is sound and necessary. Expose is already using Android common/GKI kernels and stock-KMI modules on Nothing; treating mainline Linux as an immediate prerequisite would misdescribe reality and keep product work hostage to undocumented hardware policy. A per-device bootstrap exception behind Expose-owned interfaces is preferable both to pretending the dependency does not exist and to quietly adopting an Android-shaped hardware platform.

The factual spine is unusually strong. LLP 0137 accurately characterizes the named architecture, kernel, device-strategy, D6, provenance, and display documents. Its implementation-gap claims also match the current loader and build scripts. Crucially, LLP 0138 really does independently adopt the Tier 3 fail-closed contract in its §“Tier 3 stock-KMI fail-closed precondition,” Workstream B item 12, success criteria, close-out guard, and acceptance checklist.

The document’s length and mixed Decision/Spec/Plan character are not themselves readiness defects. The one-window scope, acknowledged budget, atomic acceptance bundle, and required post-window extraction make keeping it whole defensible. However, r16 still has several localized but material safety and state-machine defects. These do not require changing the strategic direction, but they do prevent acceptance as written.

2. **Strengths**

- **It separates product identity from temporary hardware substrate cleanly.** LLP 0137 §“Scope and document type,” §“Mainline is the destination,” and §“Product development must remain substrate-independent” preserve the architecture in [LLP 0002 §Kernel: Linux](/Users/ccheever/projects/expose/llp/0002-expose-os-architecture.rfc.md:55), [LLP 0016 §Kernel foundation](/Users/ccheever/projects/expose/llp/0016-key-decisions-log.decision.md:108), and [LLP 0039 §Recommendation](/Users/ccheever/projects/expose/llp/0039-kernel-foundation-rationale.research.md:202), while honestly creating a bounded exception.

- **The Tier 3 treatment is technically candid.** LLP 0137 §“Permitted substrate tiers” explicitly says tier order measures entanglement, not security, and §“Stock-KMI kernel-module contract” recognizes that vendor kernel code is inside the kernel TCB. The necessity audit, exact identity tuple, runtime firmware controls, construction-time autoload seal, negative tests, evidence sinks, reset-on-partial-failure, and promotion ceilings are appropriate safeguards.

- **The current implementation diagnosis is accurate.** [`load_one_stage0_module()`](/Users/ccheever/projects/expose/src/phase0/nothing-builtin-init/expose-init.c:2536) accepts unidentified `EEXIST`, while [`load_stage0_vendor_modules()`](/Users/ccheever/projects/expose/src/phase0/nothing-builtin-init/expose-init.c:2635) records failures and continues. The initramfs builder warns and skips unresolved dependency entries rather than failing closed. The source-kernel builder defaults to disabling `MODULE_SIG_PROTECT`. LLP 0114 §“M5: Controlled Kernel Delta” supports the stock-certificate and `sig_ok` distinctions.

- **The display evidence is represented without overclaiming.** The [display decision §Decision](/Users/ccheever/projects/expose/docs/nothing-phone-4a-pro-display-path-decision.md:7) supports the 170-module combined closure, required RM69260 module argument, accepted DRM/KMS/DSI behavior, and lack of stable scanout. LLP 0137 correctly treats the vendor-userspace explanation and one-shot handoff as hypotheses, not established facts.

- **The vendor boundary is materially stronger than a conventional HAL container.** LLP 0137 §“Interface and isolation contract,” §“Display authority matrix,” and §“Policy that must remain Expose-owned” keep composition, timing, input, permissions, lifecycle, package authority, and every real DRM fd outside the island. This is an honest, named exception to [LLP 0089 §What must stay native](/Users/ccheever/projects/expose/llp/0089-android-compat-fallback-boundaries.research.md:50), not an attempt to redefine that guidance silently.

- **The plan is unusually honest about schedule and expected outcome.** §“Aggregate budget honesty” admits that the island path is close to structurally foreclosed, makes native work the expected plan, preserves host progress, and defaults to a real pivot. The outcome-1 successor gate also prevents D6—correctly below Bar A under [LLP 0120 §Required](/Users/ccheever/projects/expose/llp/0120-fastest-path-to-d6-on-device-shell.plan.md:37)—from being mistaken for phone viability under LLPs 0091 and 0104.

- **Promotion, provenance, and distribution are kept separate from lab success.** §“Replacement and shipping rules” preserves LLP 0118’s clean/tainted boundary and requires separate security, maintenance, rights, source-compliance, and legal decisions before public distribution.

3. **Concerns**

- **Blocking — LLP 0138’s 0138-only pin mode can incorporate a known-weaker historical Tier 3 contract.** LLP 0138 §“Acceptance checklist,” item 9, permits the 0138-only acceptance record to pin merely “a reviewed LLP 0137 commit.” LLP 0137’s own §“Revision history” shows that multiple reviewed revisions were still NOT READY. In particular, r16 added pre-first-insertion autoload disable/read-back, unidentified-`EEXIST` rejection, reset after partial loading, and a `request_module()`-during-initialization negative test. LLP 0138’s summaries do not reproduce all those details, so pinning an earlier reviewed revision would satisfy the literal checklist while reopening the safety hole.

  **Resolution criterion:** In 0138-only mode, require commit `41df392` or a later exact revision reviewed and cleared in the same acceptance round. The validator must also assert a mandatory invariant set covering pre-first-insertion autoload disable/read-back, pinned explicit-fd loading, rejection of unidentified `EEXIST`, reset/safe-halt after partial failure, post-union `modules_disabled`, and the during-initialization autoload negative test.

- **Blocking — Gate B0 does not clearly prevent stage-1 vendor values from reaching physical hardware.** [LLP 0137 §Vendor-island admission gates](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:603) lets Gate B0 complete one “benign typed operation.” But §“Interface and isolation contract” says stage 1 validates operation names while deferring values, ranges, transition order, dwell, brightness, timing, and retries—the same section warns that opaque values can wedge or stress the panel. Denying the island a DRM fd is insufficient because the broker may hold the real fd and is the sole ioctl submitter. The stage-2-before-physical-effect rule is expressly attached to Gate B1/C, not B0.

  **Resolution criterion:** State that Gate B0/stage 1 is synthetic-sink-only: the broker may not open or hold a real DRM/render/lease/device endpoint, writable sysfs endpoint, or submit any hardware-mutating request for the island. Any panel, power, mode, timing, reset, DMA, backlight, or scanout effect requires enforcing stage 2 and Gate B1. Add a negative test proving zero physical opens, ioctls, and sysfs writes during B0. Alternatively, require stage 2 for every physical operation regardless of gate.

- **Material — the reproduction-tail predicate can relabel an island result as native outcome 1.** In §“Stock-KMI kernel-module contract” and the authoritative §“Outcome decision table,” the tail matches whenever every LLP 0120 Required item except reproduction is met “on the hardened substrate.” That predicate is not restricted to a native backend. A Gate-C-capable island can also run over hardened Tier 3 and be missing only actual reproduction. Because the table is evaluated top-to-bottom, that state matches the tail row and is assigned `substrate_disposition = Expose-native-userspace`, later converting to outcome 1 rather than outcome 2. LLP 0138 mirrors the same unscoped predicate.

  **Resolution criterion:** Add an explicit native Tier 1/2/3 or `substrate_disposition = Expose-native-userspace` predicate everywhere the tail appears. Specify that an island missing reproduction either records outcome 3 immediately or enters a separately named `compliant_island_pending_reproduction` state that can convert only to outcome 2 and retains outcome 2’s bootstrap-only/host-schedule disposition.

- **Material — the nonterminal tail contradicts the required terminal close-out.** LLP 0138’s Summary, §“Outcomes required by 2026-08-19,” §“Terminal outcome,” and §“Success criteria” require one terminal LLP 0120 result by August 19. Yet both documents deliberately record `d6_candidate_pending_reproduction` as nonterminal for another seven days. LLP 0137 likewise says “On 2026-08-19, record exactly one outcome” immediately after its nonterminal row. If the tail expires on August 26, outcome 3 also becomes known on the same date its target-or-host Decision is already due.

  **Resolution criterion:** Either remove the tail and record outcome 3 on August 19, or define it as the sole explicit exception: the reset remains provisionally open, a terminal result is mandatory by August 26, every “terminal by August 19” statement is updated, and the August 26 follow-up Decision is either prepared in parallel or moved relative to the tail’s close.

- **Minor — the supposedly pinned run-capsule safety bundle has an unpinned transitive dependency.** LLP 0137 imports and pins LLP 0134 §“Run Capsule Requirements,” but that section delegates its base fields to [LLP 0130 §Run Capsules](/Users/ccheever/projects/expose/llp/0130-pre-cynthion-d4-work-queue.plan.md:125) and `docs/run-capsule.template.yaml`. Those are not pinned.

  **Resolution criterion:** Pin the LLP 0130 section and template, or restate the complete minimum capsule fields inside the pinned LLP 0134/0137 contract.

- **Minor — LLP 0137 slightly overstates the normative force of LLPs 0059 and 0089.** §“Scope and document type” says those Draft documents “require” the standing RFC, boundaries, and measurements. [LLP 0059 §Summary](/Users/ccheever/projects/expose/llp/0059-broad-device-support-strategy.plan.md:11) says a possible future strategy “would warrant” an RFC; LLP 0089 makes codification conditional on compat proving viable.

  **Resolution criterion:** Say those documents “recommend or condition future adoption on” those steps, and that LLP 0137 now adopts them as requirements for this experiment and any successor.

4. **Suggestions**

- Define the activation/outcome logic as a machine-readable finite-state automaton keyed by acceptance cell, backend kind, Tier 3 status, Gate C, LLP 0120 requirement bits, and reproduction status. Generate both documents’ tables and test every state for exactly one legal transition.

- Make Gate B0 a true shadow-broker phase: replay stock traces against a deterministic virtual DRM fixture, compile typed IR and stage-2 policy, and permit no hardware access. This turns the brokerability proof into useful native-replay tooling even when the island never activates.

- Prefer a committed acceptance-record file over an annotated tag alone. It should define canonical digest rules, exact blobs/sections, authority-note checks, source-evidence digests, and the acceptance mode in one inspectable artifact.

- Keep the document whole through this acceptance cycle. Splitting it now would add coordination risk without solving the material defects. Perform the already-required extraction of the persistent tier/Tier-3 core into the standing RFC during close-out.

- Use LLP 0118’s exact bucket names—“user-supplied/local-only blobs,” “tainted analysis artifacts,” “protocol findings,” and “clean implementation”—before layering LLP 0137’s stronger no-laundering rule on top.

- For future promotion Decisions, score substrate entanglement and security exposure as separate axes. LLP 0137 already recognizes that Tier 3 can be more dangerous than a constrained Tier 4 process; making that comparison explicit would improve promotion quality.

5. **Open questions**

1. What exact executable or library is the candidate capsule, and what concrete lower SDM payload—not merely Binder/front-end behavior—is it expected to produce?
2. Can the two native candidates distinguish vendor-userspace policy from kernel/DT/firmware/secure-world state early enough to cancel the island before substantial investment?
3. Does Gate B0 need any physical effect at all? If it does, how can enforcing stage 2 be completed before that first effect?
4. Can the source-kernel namespace/cgroup config delta, full KMI requalification, curated module union, two evidence sinks, and negative suite realistically be validated by August 5?
5. Does the stock-certificate path admit the full D6 closure plus every Expose helper module while preserving the expected `sig_ok` classes?
6. Is the reproduction tail native-only, and what exact scheduling obligations apply while it is pending?
7. Can a second operator lawfully acquire and execute every required artifact? If not, should outcome 2 be declared unreachable at acceptance rather than discovered during Gate C?
8. Which fallback device is actually obtainable, unlockable, and supportable in the relevant window—not merely attractive in older research?
9. Which Accepted successor will carry every persistent Tier 2–4 obligation after the experiment expires?

6. **Readiness verdict**

VERDICT: NOT READY

The proposal’s core direction is good, its factual basis is strong, and LLP 0138 does independently adopt the Tier 3 precondition. However, the underconstrained 0138-only pin can select a weaker historical safety contract, Gate B0 can be read to permit physical effects without value-level enforcement, and the reproduction-tail state machine can misclassify an island result while violating the required terminal close-out. These are genuine safety and correctness defects, not optional polish or acceptance-time artifact work. A targeted revision addressing them should be close to ready without reopening the overall architecture.

### Orchestrator verification notes (round 14)

Codex's findings are genuine (not manufactured, not merely structural-preference); Fable rated r16 READY but missed them. r17 fixes them:

- **Blocking (0138-only pin can incorporate a weaker historical contract):** correct — "pin a reviewed LLP 0137 commit" is too loose; earlier reviewed revisions lacked r16's construction-time fail-closed load transaction. r17 requires the 0138-only pin to be the specific 0137 revision whose Tier 3 section canonical digest equals the one this Plan's acceptance record fixes as the complete current contract — not any earlier reviewed commit. ✔
- **Blocking (Gate B0 stage-1 values can reach hardware):** correct — Gate B0's "one benign typed operation" defers value/range checks (stage 1), and the stage-2-before-physical-effect rule was attached only to B1/C. r17 extends it: **any** operation that reaches the physical device — including Gate B0's brokerability proof — must be non-physical/synthetic OR run under stage-2 value enforcement. ✔
- **Material (reproduction-tail predicate can relabel an island result as native outcome 1):** correct — the tail predicate ("all Required except reproduction, on hardened substrate") wasn't scoped to native, so a Gate-C island could match and get `substrate_disposition = Expose-native-userspace` → outcome 1. r17 scopes the native tail to native backends and adds a separate island-pending-reproduction row → outcome 2 pending, in both documents' tables. ✔
- **Material (nonterminal tail vs required terminal close-out):** correct — 0138 requires one terminal LLP 0120 result by 2026-08-19 while the tail is nonterminal for 7 more days. r17 makes the reproduction tail an explicit, named exception in both documents' "outcomes required"/"terminal outcome"/"success criteria" (provisional on 2026-08-19, terminal by 2026-08-26) and notes the 2026-08-26 coincidence with the target-or-host Decision. ✔
- **Minor (unpinned transitive run-capsule dependency):** r17 also pins LLP 0130 §Run Capsules + `docs/run-capsule.template.yaml`. ✔
- **Minor (0059/0089 "require" overstates):** r17 softens to "would warrant"/"call for," matching 0059's "would warrant" and 0089's conditional. ✔

No decisive factual claim was found incorrect; the pin-weaker-revision hole, the Gate B0 physical-effect gap, and the island-relabel predicate are the consequential catches, all fixed in r17.


## Round 15 — 2026-07-21

- **Family:** OpenAI (Codex)
- **Provider/runtime:** OpenAI Codex CLI v0.144.6 (`codex exec`), model `gpt-5.6-sol`, reasoning effort `ultra`, sandbox `read-only`, approval `never`, session id `019f83eb-3530-7330-a847-2c1edea6714b` (fresh session)
- **Date:** 2026-07-21
- **Revision under review:** `llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md` r17, commit `8be64f0` (with co-revised LLP 0138)
- **Redaction:** none — read-only CLI against the local repository, per explicit human invocation of `/llp-super-refine`
- **Method:** same brief plus the independence rule, five-property consistency check, and the LLP 0005 readiness calibration. Not shown the round-15 Fable review.
- **Verdict:** NOT READY — **zero blocking** this round (4 material + 2 minor). Fable round 15 returned READY on r17; the material seams are genuine but narrow, so r18 closes them.

### Verbatim review

1. **Overall assessment**

I reviewed the complete 1,845-line r17 revision at commit `8be64f0`, the requested governing documents, relevant implementation code, and the external kernel-config evidence. I did not consult any prior `llp/reviews/0137-*` artifact.

The proposal is fundamentally a good idea. Its strongest decision is separating Expose’s portable product architecture from a temporary device-enablement substrate. Mainline and native policy remain the destination; Nothing-specific GKI, stock-KMI modules, and any vendor island become explicit, measurable, expiring exceptions. The host-first parallel work and automatic pivot make this substantially better than continuing open-ended phone archaeology.

The referenced-document characterizations are generally accurate, and the implementation diagnosis is evidence-backed. The design is also commendably honest that the proposed island is probably structurally foreclosed by its own safety gates and schedule. I do not object to the document’s size or to acceptance-time schemas, validators, pins, and provenance records remaining deliverables.

However, r17 still has four material authority/state-machine defects. They are narrow and repairable, but they affect which executions are lawful under the Decision and how preferred native outcomes are recorded. That prevents readiness today.

2. **Strengths**

- The architectural departure is explicit and correctly sourced. LLP 0002 and Active LLP 0016 select mainline rather than an Android kernel; LLP 0039 disfavors proprietary out-of-tree modules; LLP 0059 rejects unified GKI as the scaling strategy; and LLP 0089 keeps critical display ownership native. LLP 0137 presents Tier 3 and Tier 4 as bounded exceptions to those positions, with atomic authority notes, rather than pretending existing guidance already authorizes them. ([LLP 0137 §Context](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:98), [LLP 0002 §1. Kernel: Linux](/Users/ccheever/projects/expose/llp/0002-expose-os-architecture.rfc.md:55), [LLP 0039 §Out-of-tree proprietary kernel modules are a bad fit](/Users/ccheever/projects/expose/llp/0039-kernel-foundation-rationale.research.md:171), [LLP 0059 §Kernel strategy](/Users/ccheever/projects/expose/llp/0059-broad-device-support-strategy.plan.md:277), [LLP 0089 §What must stay native](/Users/ccheever/projects/expose/llp/0089-android-compat-fallback-boundaries.research.md:50))

- The Tier 3 contract is unusually strong. It addresses multi-root closure, empirical necessity, construction-time autoload sealing, pinned-fd loading, unidentified `EEXIST`, parameters, firmware, irreversible module sealing, dual durable evidence sinks, and negative tests. The current-gap diagnosis is correct: Stage0 currently accepts `EEXIST` and continues after failures, the builder warns and skips missing dependency entries, and the kernel builder defaults to disabling `MODULE_SIG_PROTECT`. ([LLP 0137 §Stock-KMI kernel-module contract](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:347), [current module loader](/Users/ccheever/projects/expose/src/phase0/nothing-builtin-init/expose-init.c:2604), [dependency builder](/Users/ccheever/projects/expose/scripts/build-nothing-phone-builtin-initramfs-boot-probe.sh:941), [kernel builder](/Users/ccheever/projects/expose/scripts/build-nothing-phone-source-kernel-boot-probe.sh:44))

- The stock-kernel capability claim is factually supported: the extracted config has `PID_NS`, `CGROUP_PIDS`, and `CFS_BANDWIDTH` unset, while `CGROUP_BPF`, `NET_NS`, `SECCOMP_FILTER`, and `MODULE_SIG_PROTECT` are set. LLP 0137 correctly treats the committed provenance record as an acceptance deliverable rather than implying it already exists. ([stock config](/Users/ccheever/expose-build/firmware/nothing-4a-pro/kernel-build-audit/20260427T234425Z-stock-config-compare/stock.config:193), [LLP 0137 acceptance evidence requirement](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:1073))

- The island boundary is appropriately uncompromising: no real DRM fd reaches vendor code, the broker is the sole ioctl submitter, pointer-bearing payloads are deep-copied into canonical broker-owned representations, stage 2 enforces values and transition policy before physical effects, and Tier 3 kernel code is correctly acknowledged as outside userspace containment. ([LLP 0137 §Interface and isolation contract](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:767))

- The document does not overclaim the display evidence. The display record proves correct-panel DRM/KMS availability, accepted commits, and missing stable scanout, but not that the missing operation resides in userspace. LLP 0137 therefore makes the bus observation and stockcert oracle hard disproof gates and cancels the island if the result localizes to secure world or inaccessible firmware. ([display-path §Decision](/Users/ccheever/projects/expose/docs/nothing-phone-4a-pro-display-path-decision.md:7), [LLP 0137 display authority matrix](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:877))

- LLP 0138 really does independently adopt the core Tier 3 fail-closed contract. It preserves the August 5 cutoff, requires a current complete section digest, rejects weaker historical revisions, and carries the obligation in the 0138-only activation cell. That specific dependency is present, not merely asserted by 0137. ([LLP 0138 §Tier 3 stock-KMI fail-closed precondition](/Users/ccheever/projects/expose/llp/0138-project-convergence-reset.plan.md:52), [LLP 0138 acceptance checklist](/Users/ccheever/projects/expose/llp/0138-project-convergence-reset.plan.md:714))

- D6 is kept distinct from product readiness. Gate C still owes the complete LLP 0120 contract on one device, and every success remains pre-Bar-A under LLP 0104. That prevents “display works” from becoming a false device or shipping claim. ([LLP 0120 §Required](/Users/ccheever/projects/expose/llp/0120-fastest-path-to-d6-on-device-shell.plan.md:37), [LLP 0104 §Required for Bar A](/Users/ccheever/projects/expose/llp/0104-reference-phone-exit-criteria.spec.md:40), [LLP 0137 §Dated closure and pivot gate](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:988))

3. **Concerns**

1. **Material — the compliant-island reproduction tail lacks execution authority.**

   LLP 0137 says the spike authorization and window machinery expire on August 19, and more explicitly says that any vendor-island execution after that date requires an Accepted successor Decision. Yet its provisional outcome permits an already Gate-C-compliant island to complete non-operator reproduction through August 26 and convert to outcome 2. LLP 0138 mirrors that branch. LLP 0120 requires the non-operator actually to repeat the physical demo; this is not merely a paperwork tail. Naming a surviving carrier for the obligation does not itself authorize the required execution. ([LLP 0137 §Scope and document type](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:82), [LLP 0137 post-window prohibition](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:1007), [LLP 0137 reproduction tail](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:595), [LLP 0138 mirrored tail](/Users/ccheever/projects/expose/llp/0138-project-convergence-reset.plan.md:91), [LLP 0120 §D6 On-Device Shell Demo](/Users/ccheever/projects/expose/llp/0120-fastest-path-to-d6-on-device-shell.plan.md:817))

   **Resolution criterion:** do one of the following in both 0137 and 0138:

   - narrowly authorize exactly one predeclared non-operator rerun through August 26 for an already Gate-C-passed candidate, using identical pinned artifacts, no integration changes, all existing safety/isolation controls, and automatic expiry;
   - make the tail native-only and require island reproduction by August 19; or
   - require an Accepted successor Decision by August 19 as an explicit island-tail predicate.

2. **Material — the authoritative outcome tables omit the Tier 1/2 native pending-reproduction state.**

   Both documents admit completed Tier 1/2 native D6 with `hardening_status = n/a`. Their only native pending-reproduction row, however, requires a “hardened native substrate” and hardcodes `hardening_status = met`, which is specifically the Tier 3 value. The prose says the tail applies to a native result generally, but the mechanically authoritative table has no row for a Tier 1/2 candidate missing only reproduction. That preferred-substrate case can therefore fall into the wrong terminal disposition. ([LLP 0137 authoritative table](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:1197), [LLP 0138 terminal table](/Users/ccheever/projects/expose/llp/0138-project-convergence-reset.plan.md:311))

   **Resolution criterion:** add a Tier 1/2 pending-reproduction row with `hardening_status = n/a`, or generalize the native row to “Tier 1/2 or hardened Tier 3” with a mechanically defined conditional `n/a`/`met` value. Make the same change in 0137, 0138, and the outcome-record schema.

3. **Material — the 0138-only stockcert exception does not carry its complete safety contract.**

   In 0138-only mode, the acceptance record incorporates only 0137’s “Stock-KMI kernel-module contract” section and explicitly leaves the rest of 0137 non-operative. That incorporated section authorizes the instrumented-stockcert `runtime_mutation` exception “per LLP 0137,” but the exception’s complete conditions—exact stock/KMI/module identities, preserved stock-certificate protection, bounded instrumentation, attended temporary boot, recovery and stops, synthetic/no-personal-data operation, and permanent non-credit status—live later in 0137 under native candidate (b), outside the incorporated section. Thus the core Tier 3 adoption is real, but this pre-validation exception has a dangling, non-operative safety reference in precisely the activation cell meant to be independent. ([LLP 0138 independent adoption](/Users/ccheever/projects/expose/llp/0138-project-convergence-reset.plan.md:52), [LLP 0138 incorporation mode](/Users/ccheever/projects/expose/llp/0138-project-convergence-reset.plan.md:729), [LLP 0137 native candidate (b)](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:1125))

   **Resolution criterion:** inline those conditions into the incorporated Tier 3 section or 0138, or separately pin and canonically digest the candidate-(b) paragraph as incorporated text. Otherwise disallow the stockcert exception in the 0138-only cell.

4. **Material — the stockcert oracle’s execution classification contradicts itself.**

   Gate B0 says the stock-side oracle “involves no vendor execution under Expose at all,” and Gate B0 is described as the first authorization for any vendor execution. The later, more precise account correctly says the oracle is not zero vendor execution: Expose builds, instruments, selects, and boots the kernel, after which stock Android loads `sig_ok=0` vendor modules in kernel context. It is therefore an explicit pre-B0 `runtime_mutation` exception. The revision history even says the misleading zero-execution wording was removed, but this occurrence remains. ([LLP 0137 §Vendor-island admission gates](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:697), [stale stock-side statement](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:710), [correct oracle classification](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:1131), [revision-history claim](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:1548))

   **Resolution criterion:** consistently define Gate B0 as the first **vendor-island-userspace** execution under Expose, while classifying the earlier stockcert run as kernel-context vendor execution under the single bounded exception. Update the Gate B0 heading, first-execution claims, option rationale, and stale sentence.

5. **Minor — the `EEXIST` identity escape hatch is underspecified.**

   The contract allows `EEXIST` only when loaded-instance identity is “separately established,” but it does not define evidence capable of proving the bytes and option string of an already loaded module. `/sys/module/<name>` cannot do that, and the current implementation accepts `EEXIST` based only on the name. ([LLP 0137 §Stock-KMI contract](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:377), [current implementation](/Users/ccheever/projects/expose/src/phase0/nothing-builtin-init/expose-init.c:2617))

   **Resolution criterion:** either make every creditable-boot `EEXIST` fatal, or define an authenticated same-boot loader receipt binding kernel identity, module digest, arguments, effective parameters, and load event. This is non-blocking because the conservative implementation can simply reject all `EEXIST`.

6. **Minor — hashing and loading the same fd does not alone freeze its contents.**

   A same-fd flow prevents pathname substitution but not mutation of the underlying inode by another writer between hashing and `finit_module`. The declared unlocked-lab threat model makes this non-material for the spike, but the text currently implies a stronger guarantee.

   **Resolution criterion:** hash and load a write-sealed memfd, or require and attest immutable/read-only backing for the opened module inode.

4. **Suggestions**

- Generate the activation matrix, dated gates, and outcome tables from one machine-readable state graph, then exhaustively enumerate every acceptance/tier/reproduction combination in CI. A small model checker would likely have caught both material table defects.

- Promote the stock-oracle → typed IR → stage-2 policy → native replay path into a named “trace compiler” deliverable. The same canonical artifact should drive broker enforcement, differential replay, and eventual clean native implementation. That maximizes useful output even when the island never runs.

- Pin or inline LLP 0138 Workstream B items 1–11 for the 0137-only cell, because 0137’s evidence-sink rule normatively depends on them even when 0138 is not Accepted.

- Define “independent durable sinks” by failure domain and require independent fault injection. Two records backed by the same storage controller, module tranche, or recovery path should not qualify as independent.

- Make qualified legal review mandatory before public redistribution of proprietary Tier 3 or Tier 4 artifacts. The owner’s determination is reasonable for bounded local research, but public distribution raises the GPL, firmware-license, and modified-environment issues identified by LLPs 0039, 0059, and 0118.

- Use LLP 0104’s exact “minimum Bar C” terminology instead of “enough Bar C” in the posture crosswalk.

- Land the Kconfig provenance record and acceptance validator before acceptance, as 0137 already requires. Their present absence is an acceptance-time deliverable, not a readiness defect.

5. **Open questions**

1. Will the August 19–26 reproduction tail be native-only, narrowly execution-authorized for an existing Gate-C island, or conditional on a successor Decision?
2. Is the stockcert oracle permitted in the 0138-only cell, and if so, what exact incorporated text governs it?
3. What exact executable or library is the candidate capsule, and what lower payload does it actually drive?
4. Can either native candidate distinguish a userspace omission from TrustZone, hypervisor, firmware, or hardware-fence state strongly enough to decide the island gate?
5. Can the required source-kernel config delta preserve KMI compatibility, protected-symbol behavior, and the complete D6 module closure?
6. Can the single broker-held DRM-fd topology preserve armed display state across an in-broker permission transition, given the observed fd-close state release?
7. What exact failure domains and recovery tests will prove the two durable pre-module sinks are independent?
8. Who is the second operator, and can that person lawfully obtain the exact artifacts and reproduce the path?
9. Which fallback device is both genuinely mainline-friendly and acquirable? LLP 0117 supplies candidates, not qualification.
10. What measured resource, startup, power, and maintenance budgets distinguish an acceptable Community backend from a failed spike?

6. **Readiness verdict**

VERDICT: NOT READY

The underlying strategy is strong, evidence-based, and likely worth adopting after revision. The verdict is not based on document length, structural preference, or unfinished acceptance-time artifacts. It follows from four unresolved material defects: an unauthorized post-window island execution branch, an omitted preferred native outcome state, an incompletely incorporated safety exception in 0138-only mode, and contradictory classification of the stockcert oracle. These are narrow fixes, but they alter execution authority and outcome semantics and therefore must be resolved before acceptance.

### Orchestrator verification notes (round 15)

Zero blocking — the loop is converging. The four material seams are genuine (several from r17's own island-tail additions plus a residual r14 stockcert line); r18 fixes them:

- **Material 1 (compliant-island reproduction tail lacks execution authority):** correct — non-operator reproduction of an island D6 would require a vendor-island run after 2026-08-19, when spike authority has expired. Per Codex's own preferred option, r18 makes the reproduction tail **native-only** and requires island non-operator reproduction complete by 2026-08-19 (else outcome 3); the island tail row is removed from both documents. ✔
- **Material 2 (tables omit Tier 1/2 native pending-reproduction):** correct — the native tail row hardcoded `hardening_status = met` (Tier 3), leaving a Tier 1/2 native candidate missing only reproduction unmatched. r18 generalizes the native tail row to "Tier 1/2 or hardened Tier 3" with `hardening_status` = `n/a`-or-`met` in both documents. ✔
- **Material 3 (0138-only stockcert exception's safety conditions not carried):** correct — the stockcert `runtime_mutation` conditions live in 0137's native-candidate-(b) paragraph, outside the incorporated Stock-KMI section, so they are non-operative in the 0138-only cell. r18 inlines the stockcert conditions into 0138's Tier 3 precondition. ✔
- **Material 4 (stockcert classification contradiction):** correct — a residual Gate B0 line still said the oracle "involves no vendor execution under Expose at all," contradicting the r14 reframe. r18 redefines Gate B0 as the first **vendor-island-userspace** execution and classifies the stockcert run as kernel-context vendor execution under the single bounded pre-B0 exception, fixing the stale sentence. ✔
- **Minor 5 (`EEXIST` identity):** r18 takes the conservative option — every creditable-boot `EEXIST` is fatal. ✔
- **Minor 6 (fd-content freeze):** r18 requires hashing+loading a write-sealed memfd (or attested immutable backing) rather than implying a same-fd hash freezes inode contents. ✔

No decisive factual claim was found incorrect; all six items are localized coherence/safety refinements, all fixed in r18. This is the first Codex round with no blocking finding.


## Round 16 — 2026-07-21

- **Family:** OpenAI (Codex)
- **Provider/runtime:** OpenAI Codex CLI v0.144.6 (`codex exec`), model `gpt-5.6-sol`, reasoning effort `ultra`, sandbox `read-only`, approval `never`, session id `019f83fb-2aa7-7461-8487-f4e04f6630ef` (fresh session)
- **Date:** 2026-07-21
- **Revision under review:** `llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md` r18, commit `1f679be` (with co-revised LLP 0138)
- **Redaction:** none — read-only CLI against the local repository, per explicit human invocation of `/llp-super-refine`
- **Method:** same brief plus the independence rule, three-property consistency check, and the LLP 0005 readiness calibration. Not shown the round-16 Fable review.
- **Verdict:** NOT READY — **zero blocking** (2 material + 3 minor). Fable round 16 returned READY on r18; both agree there is no blocking defect. r19 closes the remaining cross-cell coherence items.

### Verbatim review

1. **Overall assessment**

LLP 0137 is a strong proposal built around the right architectural distinction: Expose owns the product-facing interfaces and policy, while device-specific bootstrap mechanisms remain explicit, bounded, measurable dependencies. Its compatibility island is not a disguised Android runtime; it is a contingent, expiring experiment behind demanding admission, containment, conformance, and retirement gates. The document is also refreshingly candid that the island is close to structurally foreclosed and that the likely execution path is Tier-3 hardening plus native investigation.

The source audit is unusually sound. I found no material misrepresentation of LLPs 0002, 0016, 0039, 0059, 0089, 0091, 0104, 0117, 0118, 0120, 0122, 0133, 0134, or 0136, nor of the display record or current implementation. In particular, LLP 0138 really does independently adopt the complete pinned Tier-3 fail-closed contract, including qualification and stockcert exceptions, owner/deadline, canonical digest, and successor-carrier guard. The document’s factual admissions about the current loader, module-signature default, dependency skipping, 170-module closure, module-selector failure, pstore limitations, and D6 evidence are accurate.

Two bounded but material authority/state-machine defects remain. First, the 0137-only activation cell can drive and credit new native phone work without independently carrying LLP 0138’s general Stage0 safety freeze. Second, the authoritative activation matrix does not partition post-August-19 acceptance consistently with the later non-retroactive cutoff. Neither requires redesigning the proposal, but both must be corrected before acceptance.

2. **Strengths**

- The architectural exception is explicit rather than rhetorical. [LLP 0137 §Context](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:98) accurately preserves the mainline destination in [LLP 0002 §Kernel](/Users/ccheever/projects/expose/llp/0002-expose-os-architecture.rfc.md:55) and [LLP 0016 §Kernel foundation](/Users/ccheever/projects/expose/llp/0016-key-decisions-log.decision.md:108), while taking [LLP 0039’s out-of-tree-module warning](/Users/ccheever/projects/expose/llp/0039-kernel-foundation-rationale.research.md:171) seriously.

- The proposal cleanly separates substrate tier, security posture, product support tier, and product bar. [LLP 0137 §Decision](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:255) avoids falsely treating Tier 3 as either “native enough” or inherently less secure merely because it is numerically below Tier 4. Its crosswalk is consistent with [LLP 0059’s device tiers](/Users/ccheever/projects/expose/llp/0059-broad-device-support-strategy.plan.md:311) and [LLP 0104’s product bars](/Users/ccheever/projects/expose/llp/0104-reference-phone-exit-criteria.spec.md:26).

- The Tier-3 contract is appropriately strict about code entering the kernel TCB. [LLP 0137 §Stock-KMI kernel-module contract](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:347) requires a multi-root necessity audit, autoload suppression before first insertion, immutable load inputs, fatal `EEXIST`, parameter and firmware attestation, irreversible global sealing, negative tests, and immediate reset or safe-halt after partial failure. It does not pretend userspace isolation can contain a vendor module.

- The current implementation status is reported honestly. The loader currently treats `EEXIST` as success and continues after failures in [expose-init.c](/Users/ccheever/projects/expose/src/phase0/nothing-builtin-init/expose-init.c:2617); the builder warns and skips missing dependencies in [build-nothing-phone-builtin-initramfs-boot-probe.sh](/Users/ccheever/projects/expose/scripts/build-nothing-phone-builtin-initramfs-boot-probe.sh:973); and module-signature protection defaults off in the same build path at [line 492](/Users/ccheever/projects/expose/scripts/build-nothing-phone-builtin-initramfs-boot-probe.sh:492). LLP 0137 correctly treats all three as unfinished hardening.

- The island gates have meaningful disproof value. [LLP 0137 §Vendor-island admission gates](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:614) cancels the island if native candidates localize the blocker to secure-world or firmware, requires static and executed brokerability proofs, and denies credit if the candidate needs a real DRM fd.

- The no-bypass design is credible for a research experiment. [LLP 0137 §Interface and isolation contract](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:776) makes the broker the sole real-fd holder and ioctl submitter, requires typed deep-copied requests, separates stage-one observation from stage-two enforcement, and constrains vendor-visible pixels to synthetic D6 content.

- D6 is not diluted. LLP 0137 preserves the full [LLP 0120 Required and interactive-input contract](/Users/ccheever/projects/expose/llp/0120-fastest-path-to-d6-on-device-shell.plan.md:35), including same-device evidence and non-operator reproduction. Display-only success remains an intentionally descoped partial outcome.

- The evidence citations are faithful. The 170-module closure, inclusion of `goodix_fp.ko`, stock-KMI success, and fbcon/KMI failure are supported by the [display decision](/Users/ccheever/projects/expose/docs/nothing-phone-4a-pro-display-path-decision.md:107) and [LLP 0122](/Users/ccheever/projects/expose/llp/0122-nothing-phone-4a-pro-initial-stock-findings.research.md:240). The `msm_drm` parameter-loss example and fd-lifetime interpretation are also correctly qualified.

- LLP 0138’s independent safety adoption is genuinely present. [LLP 0138 §Tier 3 stock-KMI fail-closed precondition](/Users/ccheever/projects/expose/llp/0138-project-convergence-reset.plan.md:52) incorporates the complete pinned contract on its own authority, and its [acceptance checklist](/Users/ccheever/projects/expose/llp/0138-project-convergence-reset.plan.md:725) requires the correct pin mode and canonical section digest.

3. **Concerns**

1. **Material — The 0137-only activation cell lacks an operative general Stage0 safety gate.**

   Evidence: LLP 0138 explicitly says its Draft is non-operative in [§Activation](/Users/ccheever/projects/expose/llp/0138-project-convergence-reset.plan.md:30). Its blanket freeze and parser, fail-fast, host-validation, risk-classification, range-allowlist, and manifest protections live in [Workstream B items 1–11](/Users/ccheever/projects/expose/llp/0138-project-convergence-reset.plan.md:338).

   Nevertheless, [LLP 0137’s activation matrix](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:1006) makes the native-only outcome obligation operative when 0137 is accepted and 0138 is not. Its explicit all-cell safety import covers LLP 0126 and selected LLP 0134 sections, not LLP 0138 Workstream B. Saying the 0138 gate “outranks” other work in [§Priority](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:580) does not independently adopt or acceptance-pin a section that remains non-operative on its own authority.

   This is a concrete current hazard. The payload runner uses a 1,024-byte `fgets` buffer without rejecting an overlong physical line, silently caps tokenization at 32 arguments, and continues after command failure in [expose-tool.c](/Users/ccheever/projects/expose/src/phase0/nothing-builtin-init/payload/expose-tool.c:20211) and [its main loop](/Users/ccheever/projects/expose/src/phase0/nothing-builtin-init/payload/expose-tool.c:20535). LLP 0134’s claims, capsules, locks, and destructive-write rules do not provide these parser or execution protections.

   **Resolution criteria:** Either independently incorporate and acceptance-pin LLP 0138 Workstream B items 1–11 in LLP 0137 as a hard precondition for every new `runtime_mutation`, persistent-write, raw-write, or D6-candidate phone payload in the 0137-only cell; or make that cell outcome-recording-only from already-qualified evidence and forbid new write-capable phone execution until an Accepted safety carrier exists. Any qualification exception should use a dedicated, host-validated harness rather than the unrestricted recipe runner.

2. **Material — The authoritative activation matrix does not consistently cover acceptance after the hard cutoff.**

   Evidence: The matrix is declared authoritative at [LLP 0137 lines 1006–1015](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:1006). Its `0137 Accepted / 0138 Not accepted` row has no acceptance-date bound and therefore also matches an August 20 acceptance. Later, [lines 1071–1073](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:1071) say acceptance after August 19 has no operational effect and requires tombstoning. The outcome algorithm then instructs operators to resolve timing through the authoritative matrix first.

   **Resolution criteria:** Make the matrix temporally exhaustive and mutually exclusive: bound the 0137-only and late-dual rows to acceptance no later than August 19; add an explicit after-August-19 row with no operational effect and mandatory tombstoning; define the cutoff timestamp and timezone; and mirror those cases in LLP 0138 and the acceptance validator.

3. **Minor — Stale reproduction-tail text still mentions outcome 2.**

   Evidence: [LLP 0137’s tail rule](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:598) and authoritative [outcome table](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:1206) correctly make the tail native-only, permitting outcome 1 or 3. The following paragraph still says “1/2 or 3” at [line 1231](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:1228). LLP 0138 repeats the stale parenthetical at [lines 190–196](/Users/ccheever/projects/expose/llp/0138-project-convergence-reset.plan.md:190), and its island/no-reproduction row at [line 325](/Users/ccheever/projects/expose/llp/0138-project-convergence-reset.plan.md:320) is malformed for the two-column table.

   This is minor because the explicitly authoritative table, expiration rule, and no-island-tail rule are unambiguous.

   **Resolution criteria:** Change both parentheticals to “outcome 1 or 3,” repair LLP 0138’s row as a valid two-cell row, and call the island state a candidate missing a Required item rather than a D6.

4. **Minor — Two contract summaries lag the precise Tier-3 rule.**

   Evidence: The precise contract makes every `EEXIST` fatal on a creditable boot at [LLP 0137 lines 380–397](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:380), but LLP 0138’s acceptance checklist still says “unidentified-`EEXIST` rejection” at [line 755](/Users/ccheever/projects/expose/llp/0138-project-convergence-reset.plan.md:742), suggesting that some identified cases remain acceptable. The canonical digest still pins the stronger rule, so this does not reopen the contract.

   Separately, the precise transaction acknowledges that already-loaded kernel code can execute until reset and defines the immediate restriction as no further insertion. The shorter deliverable summary says abort means “no further module or vendor execution” at [LLP 0137 lines 451–469](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:451), which is physically stronger than the system can guarantee after a partial load.

   **Resolution criteria:** State “every `EEXIST` is fatal on a creditable boot” in LLP 0138, and change the abort summary to “no further insertion or vendor-userspace launch, followed immediately by reset or safe-halt.”

5. **Minor — LLP 0137 slightly overstates the modal force of LLPs 0059 and 0089.**

   Evidence: [LLP 0137 §Scope](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:42) and its post-window rule say LLPs 0059/0089 “require” a standing RFC. [LLP 0059](/Users/ccheever/projects/expose/llp/0059-broad-device-support-strategy.plan.md:13) says such a strategy warrants an RFC, while [LLP 0089](/Users/ccheever/projects/expose/llp/0089-android-compat-fallback-boundaries.research.md:191) recommends formalization if bounded compatibility proves viable. Both support the substance, but as Draft Plan/Research documents they do not themselves impose an Accepted normative mandate.

   **Resolution criteria:** Say those documents “call for” or “condition standing adoption on” an RFC, then state explicitly that LLP 0137 makes it a binding successor precondition on its own authority.

4. **Suggestions**

- Define the activation matrix, deadlines, provisional states, and outcomes once in a small machine-readable state model, then generate or validate both LLPs’ tables from it.

- Implement Tier-3 loading as a dedicated early-boot verifier transaction rather than another general recipe command: parse the whole manifest before insertion, load only write-sealed artifacts, emit a durable receipt, seal global loading, and then hand off.

- Reject overlong module-manifest entries before insertion. The current module reader also uses a fixed 192-byte `fgets` buffer without detecting a split line in [expose-init.c](/Users/ccheever/projects/expose/src/phase0/nothing-builtin-init/expose-init.c:2657). That is especially risky where a truncated module selector can silently select the wrong panel.

- Repeat the B0-by-August-5 requirement directly in the Gate A conversion paragraph. The later clarification is coherent, but an operator reading only the conversion paragraph could incorrectly conclude that static Gate A completion preserves the slot.

- Treat the broker’s typed IR as a protocol-mining artifact: automatically minimize successful vendor traces, produce replay candidates, and require every newly admitted operation to state the native replacement hypothesis it advances. That would make even a non-credit island result pay down the native path.

- Pin the exact composer-static evidence note and the verified stock-config digest directly in the acceptance provenance record. Their factual claims are supportable today but still depend on external local evidence.

5. **Open questions**

- What exact executable implements Tier-3 qualification before the general Stage0 safety gate lands, and how is it prevented from exposing the same parser and mutation hazards?

- Can two genuinely independent pre-module evidence sinks be demonstrated on this device before the broad closure loads, including successful post-recovery retrieval when one sink fails?

- Can enabling `PID_NS`, `CGROUP_PIDS`, and `CFS_BANDWIDTH` preserve KMI compatibility, the stock-cert protected-export path, the complete required module closure, and boot behavior by August 5?

- Can any useful candidate capsule operate without receiving a real DRM, render-node, dma-buf, fence, or equivalent kernel-facing fd? If not, the proposal correctly treats that as disproof, but this should be tested as early as possible.

- Can stockcert instrumentation canonicalize nested atomic payloads and ordering deeply enough to build the broker policy, or will direct DRM-path instrumentation be required?

- Can the 170-module set be reduced into separately necessity-audited display, USB/input, storage, and bootstrap closures while the real during-initialization `request_module()` negative test passes?

- What exact portability and maintenance evidence allows a Tier-3 device to satisfy a future Reference-native critical-backend requirement?

- Can the execution-rights determination and a lawful second-operator artifact-acquisition path be established before B0 and Gate C?

- If Nothing remains a Tier-3 research target after close-out, which already-Accepted successor will carry the persistent contract immediately when LLP 0137 or 0138 is tombstoned?

6. **Readiness verdict**

VERDICT: NOT READY

The proposal is architecturally sound, factually careful, and close to acceptance; missing acceptance-time schemas, validators, and provenance records are not the reason for this verdict. The unresolved material defects are the 0137-only Stage0 safety-authority gap and the contradictory post-cutoff activation state. Once those are repaired—and the minor duplicated-state wording is synchronized—I see no remaining material reason to reject the underlying decision.

### Orchestrator verification notes (round 16)

Second consecutive Codex round with no blocking finding; all five items genuine, r19 fixes them:

- **Material 1 (0137-only cell lacks the general Stage0 safety gate):** correct and symmetric to the 0138-only Tier 3 gap closed earlier — in the 0137-accepted/0138-not cell, LLP 0138 Workstream B items 1–11 (parser/fail-fast/range-allowlist/manifest) are non-operative, and the payload runner has real gaps (1024-byte `fgets`, 32-arg cap, continue-after-failure). r19 has LLP 0137 independently **acceptance-pin LLP 0138 Workstream B items 1–11** as a hard precondition for every write-capable phone payload in every cell, added to the all-cell safety import. ✔
- **Material 2 (activation matrix not temporally exhaustive):** correct — the "0137 Accepted / 0138 Not accepted" row had no date bound and would match a post-2026-08-19 acceptance that lines elsewhere say has no effect. r19 bounds the 0137-only and late-dual rows to acceptance ≤ 2026-08-19, adds an explicit after-2026-08-19 row (no operational effect, mandatory tombstone), and defines the cutoff timestamp/timezone. ✔
- **Minor 3 (stale "1/2 or 3" + malformed 0138 row):** r19 changes the reproduction-tail parentheticals to "outcome 1 or 3" (the tail is native-only), repairs the malformed two-column 0138 row (also the Fable round-16 cosmetic finding), and calls the island/no-reproduction state a candidate missing a Required item, not a D6. ✔
- **Minor 4 (contract summaries lag):** r19 states "every `EEXIST` is fatal on a creditable boot" in LLP 0138's checklist and changes the abort summary to "no further insertion or vendor-userspace launch, then reset/safe-halt" (matching the honest acknowledgment that already-loaded kernel code runs until reset). ✔
- **Minor 5 (0059/0089 modal force):** r19 changes "require" to "call for / condition standing adoption on" and states LLP 0137 makes the RFC a binding successor precondition on its own authority. ✔

No decisive factual claim was found incorrect; the two material items are the last substantive cross-cell coherence gaps.


## Round 17 — 2026-07-21

- **Family:** OpenAI (Codex)
- **Provider/runtime:** OpenAI Codex CLI v0.144.6 (`codex exec`), model `gpt-5.6-sol`, reasoning effort `ultra`, sandbox `read-only`, approval `never`, session id `019f8409-861b-77d1-98ba-936b03a23ec5` (fresh session)
- **Date:** 2026-07-21
- **Revision under review:** `llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md` r19, commit `fd08530` (with co-revised LLP 0138)
- **Redaction:** none — read-only CLI against the local repository, per explicit human invocation of `/llp-super-refine`
- **Method:** same brief plus the independence rule, five-property consistency check, and the LLP 0005 readiness calibration. Not shown the round-17 Fable review.
- **Verdict:** NOT READY — **zero blocking** (3 material + 3 minor). Fable round 17 returned READY on r19; the material items are genuine but narrow coherence/design refinements, fixed in r20.

### Verbatim review

1. **Overall assessment**

This is a strong and strategically sensible proposal. It stops pretending that the current Nothing path is mainline-native, distinguishes temporary bootstrap substrates from end-state architecture, and places unusually concrete containment, provenance, promotion, and retirement conditions around both stock-KMI modules and a vendor-userspace island. Its central idea—permit a tightly bounded exception without laundering that exception into permanent architecture—is sound.

The factual and documentary spine is generally reliable. LLP 0137 accurately characterizes the mainline direction in LLPs 0002/0016/0039, the per-SoC recommendation in LLP 0059, LLP 0089’s native display boundary, the untriggered reopening conditions in LLP 0133, the later conjunctive gate in LLP 0136, the current Nothing display evidence, and the unsafe behavior of the existing Stage0 loader. The required LLP 0138 dependency also passes: LLP 0138 genuinely and independently adopts the complete pinned Tier 3 contract for the 0138-only activation cell, preserves it across later changes to 0137, and applies the August 5 cutoff in all operative states.

I nevertheless find three unresolved material defects. First, the proposed bus observation is simultaneously classified as non-insertion work and scheduled as a pre-hardening stock-versus-Expose experiment, even though its Expose half requires the stock-KMI module closure. Second, the allowed “minimal bootstrap-module tranche” for recording a pre-module manifest failure is circular under the document’s own no-insertion-after-failure rule. Third, the activation matrix is not temporally exhaustive over mixed early/late acceptance histories and can retroactively erase an earlier document’s obligations. These are localized and readily repairable; they do not require splitting the document or completing all acceptance-time schemas and validators. I reviewed revision r19 at `fd08530` and did not read any prior `llp/reviews/0137-*` artifact.

2. **Strengths**

- The proposal is candid about its architectural departure. It preserves mainline/upstream as the end state while explicitly identifying Tier 2/3 GKI use as a per-device bootstrap exception, consistent with the actual positions in [LLP 0002 § Kernel](/Users/ccheever/projects/expose/llp/0002-expose-os-architecture.rfc.md:55), [LLP 0016 § Kernel foundation](/Users/ccheever/projects/expose/llp/0016-key-decisions-log.decision.md:108), [LLP 0039 § Out-of-tree proprietary modules](/Users/ccheever/projects/expose/llp/0039-kernel-foundation-rationale.research.md:171), and [LLP 0059 § Kernel strategy](/Users/ccheever/projects/expose/llp/0059-broad-device-support-strategy.plan.md:277). The distinction between substrate tier, support tier, product bar, and distribution posture is especially useful ([LLP 0137 § Tier model](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:273)).

- The Tier 3 contract is substantially better than a generic “pin the blobs” rule. Its necessity-audited multi-root closure, construction-time autoload seal, immutable-fd loading, fatal treatment of `EEXIST`, parameter and firmware attestation, mid-sequence reset/safe-halt behavior, negative tests, rights determination, update ownership, and replacement gate form a credible safety model ([LLP 0137 § Stock-KMI kernel-module contract](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:351)). It correctly admits that the unlocked manifest provides consistency rather than adversarial integrity.

- The contract is grounded in the real implementation rather than an imagined clean slate. The current loader does accept `EEXIST`, continues after failures, and uses a bounded line buffer; the build scripts warn and skip missing dependencies and default to disabling `MODULE_SIG_PROTECT` ([module loader](/Users/ccheever/projects/expose/src/phase0/nothing-builtin-init/expose-init.c:2536), [module closure builder](/Users/ccheever/projects/expose/scripts/build-nothing-phone-builtin-initramfs-boot-probe.sh:951), [source-kernel builder](/Users/ccheever/projects/expose/scripts/build-nothing-phone-source-kernel-boot-probe.sh:306)). LLP 0137 names these as deficiencies rather than treating previous successful boots as proof of safety.

- The vendor-island boundary is appropriately stronger than ordinary process sandboxing. The island never receives a real DRM fd; the Expose-owned broker is the sole ioctl submitter; pointer-bearing payloads are deep-copied into a canonical schema; typed IR is default-deny; and physical-effect validation covers values, ordering, dwell times, retries, and panel limits ([LLP 0137 § Interface and isolation contract](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:790)). That is a defensible finite exception to LLP 0089’s native-display posture, and the document properly preserves native-only eligibility for the Reference tier ([LLP 0089 §§ Native boundary and tier posture](/Users/ccheever/projects/expose/llp/0089-android-compat-fallback-boundaries.research.md:50)).

- Its treatment of uncertainty is disciplined. The document does not promote “vendor userspace policy is missing” from hypothesis to fact, and it prioritizes two cheaper discriminating experiments before island work. That restraint matches the actual display evidence: the correct RM69260 surface and accepted KMS/DSI operations exist, but sustained physical scanout has not been demonstrated ([Nothing display-path decision](/Users/ccheever/projects/expose/docs/nothing-phone-4a-pro-display-path-decision.md:9)). LLP 0137 also accurately distinguishes LLP 0133’s untriggered reopening conditions from LLP 0136’s disjunctive work gate and conjunctive fallback-decision gate ([LLP 0133 § When to reopen](/Users/ccheever/projects/expose/llp/0133-vendor-hal-and-learning-the-dance.explainer.md:145), [LLP 0136 § Decision gates](/Users/ccheever/projects/expose/llp/0136-most-plausible-nothing-phone-launch-attempt.research.md:693)).

- The staged gates are strong. Gate A requires a concrete capsule and static brokerability; B0 permits only bounded reconnaissance; B1 requires enforcement before physical effects; and Gate C requires conformance plus the complete one-device LLP 0120 D6 contract, including lawful non-operator reproduction ([LLP 0137 § Vendor-island gates](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:628), [LLP 0120 § Required](/Users/ccheever/projects/expose/llp/0120-fastest-path-to-d6-on-device-shell.plan.md:37)). It does not redefine “pixels appeared” as D6.

- The independent LLP 0138 adoption is real, not merely asserted by LLP 0137. LLP 0138 adopts the complete pinned contract on its own authority, carries it in the 0138-only cell, preserves the hard cutoff, and defines a two-mode pin validator that rejects an older weakened section ([LLP 0138 § Tier 3 precondition](/Users/ccheever/projects/expose/llp/0138-project-convergence-reset.plan.md:52), [§ Workstream B](/Users/ccheever/projects/expose/llp/0138-project-convergence-reset.plan.md:338), [§ Acceptance checklist](/Users/ccheever/projects/expose/llp/0138-project-convergence-reset.plan.md:725)). The user-specified all-cell safety dependency is therefore substantively present.

- The timebox is honest about opportunity cost. The island path is likely foreclosed by its prerequisites, and the document says so; it does not quietly steal time from the safer native and host paths. Missing the hardening or Gate A deadlines leads to a safe native-only/outcome-3 disposition rather than relaxed gates ([LLP 0137 § Budget honesty](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:1186)).

3. **Concerns**

- **Material — The bus-side experiment conflicts with the pre-hardening insertion rule.**

  **Evidence:** The qualification carve-out permits pre-validation Expose-side insertion only when it is part of hardening qualification, and says packaging must reject every other module-loading artifact. It then labels the stockcert oracle and passive bus observation as the only “non-insertion” pre-validation work ([LLP 0137 § Qualification carve-out](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:547)). But candidate (a) requires a new stock-versus-Expose comparison, and the plan says both candidates run before the Tier 3 deliverable under the narrow lab exception ([LLP 0137 § Two native-only candidates](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:1131)). The actual Expose display path obtains DRM by loading the 170-module stock-KMI closure ([LLP 0136 § Current evidence baseline](/Users/ccheever/projects/expose/llp/0136-most-plausible-nothing-phone-launch-attempt.research.md:169), [LLP 0122 § Display module inventory](/Users/ccheever/projects/expose/llp/0122-nothing-phone-4a-pro-initial-stock-findings.research.md:240)). The logic analyzer may be passive, but the observed Expose boot is not non-insertion. LLP 0138 repeats the same classification, so independent adoption does not cure it.

  **Resolution criterion:** Specify that the stock-side capture may run early, but the Expose-side capture must occur either during the full-union positive hardening-qualification fixture—with the measurement strictly passive—or after Tier 3 validation. Alternatively, name a second pre-validation insertion exception and give it the stockcert exception’s complete identity, rights, signature, Stage0-safety, temporary-boot, recovery, no-write, stop-condition, and permanent-non-credit constraints. The first option is safer.

- **Material — The pre-module failure-evidence design contains a circular allowed path.**

  **Evidence:** The contract requires manifest verification before any module insertion, forbids further insertion after a mismatch or load failure, and requires two durable evidence paths before reset/safe-halt ([LLP 0137 § Current implementation status, owner, and precondition](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:432)). Its mandatory early negative test nevertheless allows retrieval through “a separately verified minimal bootstrap-module tranche” that reaches a console or pstore ([LLP 0137 § Pre-module evidence sink](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:506)). If the global manifest check fails before the first admitted insertion, that tranche cannot then be loaded. If loaded first, it needs a distinct earlier verification and load transaction and still cannot record a failure in its own admission. The current phone makes this consequential: stock console output is disabled, prior ramoops retrieval returned zero files, and one malformed persistent boot path reached EDL-only recovery ([LLP 0122 § Stock-kernel config](/Users/ccheever/projects/expose/llp/0122-nothing-phone-4a-pro-initial-stock-findings.research.md:168), [§ ramoops result](/Users/ccheever/projects/expose/llp/0122-nothing-phone-4a-pro-initial-stock-findings.research.md:680), [§ init_boot failure](/Users/ccheever/projects/expose/llp/0122-nothing-phone-4a-pro-initial-stock-findings.research.md:424)).

  **Resolution criterion:** Require two independently proven sinks that are operational before the module transaction begins, and remove the bootstrap-module option. If a bootstrap tranche is retained, define it as a separate earlier trust domain with its own exact manifest, immutable load transaction, comparison domain, failure sink, and negative tests—including how failure of that tranche itself is recorded. The recursive burden must terminate in two genuinely pre-insertion mechanisms.

- **Material — The activation matrix is not exhaustive over mixed early/late acceptance histories.**

  **Evidence:** The matrix says its rows are temporally exhaustive, mutually exclusive, and evaluated top-to-bottom ([LLP 0137 § Dated closure and pivot gate](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:1011)). Consider LLP 0137 accepted on August 10: row 2 activates its native-only August 19 outcome obligation. If LLP 0138 is then accepted on August 20, row 2 no longer matches because 0138 is now accepted, while row 5—“either or both accepted after August 19”—does match and says there is no operational effect and the accepted document is tombstoned. That can erase or contradict the already-activated obligation and LLP 0137’s later persistent-obligation guard. The symmetric 0138-first history has the same problem. Separately, the 0138-only row allows acceptance through August 19 without repeating that LLP 0138 presently requires tombstoning if it misses July 27 ([LLP 0138 § Activation](/Users/ccheever/projects/expose/llp/0138-project-convergence-reset.plan.md:30)).

  **Resolution criterion:** Define activation from immutable first-acceptance timestamps, not current status alone. Add explicit mixed-history cases: an on-time document retains the obligations it activated; a second document accepted after August 19 has no new effect and cannot retroactively reclassify or erase the earlier outcome. State whether the 0138-only row ends July 27 or requires an accepted revision of 0138’s tombstone rule. Add executable test vectors for every timestamp combination.

- **Minor — Whole-manifest parsing is implied but should be explicit.**

  **Evidence:** The present loader uses `char line[192]` and does not reject an `fgets` record that lacks a terminating newline before passing the truncated options to `finit_module` ([loader loop](/Users/ccheever/projects/expose/src/phase0/nothing-builtin-init/expose-init.c:2657)). A long option can therefore affect module initialization before post-load attestation. LLP 0137 already requires pre-load manifest verification, exact argument strings, effective-parameter checks, and wrong-option fixtures, so the existing code plainly cannot satisfy the proposed contract.

  **Resolution criterion:** Make whole-file preparse and canonicalization explicit: reject overlong or unterminated entries and argument overflow before the first insertion, and add truncated-option fixtures. This is implementation hardening already entailed by the contract, not independently a readiness blocker.

- **Minor — Island-visible sysfs authority could be stated more sharply.**

  **Evidence:** The isolation section permits declared sysfs paths and device nodes, while the authority matrix and typed IR assign panel-init, power, backlight, values, ordering, and dwell-time enforcement to the broker ([LLP 0137 § Interface and isolation contract](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:790)). The read-only filesystem rule implies the intended answer, but a declared write-capable sysfs endpoint could otherwise bypass the typed policy.

  **Resolution criterion:** State directly that island-visible sysfs is read-only and that every write-capable device/sysfs endpoint capable of physical effects exists only in the broker’s namespace.

- **Minor — Two source attributions should be presented as LLP 0137’s own strengthening.**

  **Evidence:** LLP 0137 maps Community support to “Bar A plus connectivity, voice call, and basic camera,” while LLP 0059 literally defines its Community suite as “Boot + connectivity + call + basic camera” ([LLP 0137 § Posture crosswalk](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:315), [LLP 0059 § Device compatibility tiers](/Users/ccheever/projects/expose/llp/0059-broad-device-support-strategy.plan.md:311)). The stricter union is sensible, but it is new policy. Likewise, LLP 0137 says LLP 0118 “already requires” clean findings/implementation separation; LLP 0118 is Draft Research whose provenance section recommends that boundary rather than presently governing it ([LLP 0118 § Artifact provenance rules](/Users/ccheever/projects/expose/llp/0118-ai-assisted-vendor-blob-reverse-engineering.research.md:182)).

  **Resolution criterion:** Label both rules as independently adopted or strengthened by LLP 0137. No substantive policy change is needed.

4. **Suggestions**

- Represent both the module-load transaction and the activation matrix as small executable state machines. Generate fixtures from them, including every acceptance-time pair and every failure point between manifest verification, each insertion, attestation, evidence persistence, and reset. That would make future prose revisions mechanically checkable.

- Produce one canonical KMI lockfile containing kernel source/config/compiler identity, ABI symbol CRCs, installed stock build and slot, boot-container origin, each module’s partition/path/hash/internal name/options/signer class, firmware requests, and expected effective parameters. Keep source-build identity separate from the live installed build rather than collapsing them into one “stock identity.”

- Reduce the 170-module closure with dependency-graph-guided group testing or delta debugging seeded by stock `request_module` traces. This should need substantially fewer device boots than serial leave-one-out testing while preserving empirical necessity evidence.

- Treat the broker policy as a transcript compiler: convert a stock trace into typed IR, compile that into stage-2 enforcement, and differential-test native replay, island replay, and rejected mutations against the same trace model. This would create value even if the island never earns credit.

- At close-out, mechanically extract the persistent tier/isolation/security obligations into the successor RFC or Decision and validate completeness before tombstoning 0137. The current guard is good; an obligation checklist generated from the Scope list would make it reliable.

- Ensure the acceptance bundle really includes the promised stock `.config` and provenance pin supporting Gate A’s namespace/cgroup claims. Its absence now is not a blocker under the stated acceptance-time rule, but the claim should not advance on an unpinned local artifact.

5. **Open questions**

- Which two concrete evidence sinks can operate and survive recovery before any stock-KMI insertion on this exact phone? What negative test proves each sink independently?

- Will the Expose half of the bus comparison be piggybacked on hardening qualification, delayed until validation, or authorized as a separate exception?

- Can the needed PID namespace, cgroup-pids, and bandwidth-control configuration be enabled while preserving the exact stock KMI and protected-signature path? What is the requalification cost if not?

- What is the smallest vendor capsule that static analysis shows can function without a real DRM fd, raw Binder authority, or uncontrolled sysfs writes? If none exists, will Gate A fail immediately?

- Is four person-days genuinely sufficient for the multi-root closure, immutable loader, firmware inventory, signature/parameter fixtures, and two durable sinks? If not, is the team explicitly prepared to choose native-only outcome 3 rather than relaxing the deadline?

- Who is the lawful second operator for Gate C, and what artifact-extraction and execution path can that operator reproduce without inheriting local proprietary evidence?

- Which accepted successor will own Tier 3 security response, OTA requalification, and the persistent isolation obligations after the spike window? The present guard prevents orphaning, but the likely carrier should be named before close-out.

6. **Readiness verdict**

VERDICT: NOT READY

The core proposal is good and most of its factual, architectural, and cross-document claims survive scrutiny—including LLP 0138’s independent all-cell Tier 3 adoption. However, the pre-hardening bus-run contradiction, the circular bootstrap-module evidence option, and the mixed-timestamp activation ambiguity are unresolved material safety or decision-quality defects. All three are localized prose/contract repairs; once corrected and rechecked, the document could be READY without waiting for optional polish, splitting the document, or pre-building every acceptance-time schema and validator.

### Orchestrator verification notes (round 17)

Third consecutive Codex round with no blocking finding; all six items genuine, r20 fixes them:

- **Material 1 (bus-side candidate mislabeled non-insertion):** correct and subtle — candidate (a)'s Expose-side capture requires loading the 170-module stock-KMI closure to bring up DRM, so it is not "non-insertion." r20 takes Codex's safer option: only the *stock-side* capture runs early (non-insertion); the Expose-side capture occurs during the full-union positive hardening-qualification fixture (strictly passive measurement) or after Tier 3 validation. Mirrored in LLP 0138. ✔
- **Material 2 (evidence-sink circularity):** correct — the "minimal bootstrap-module tranche" path is circular (can't load after a pre-insertion manifest failure; if loaded first it needs its own verification and can't record its own admission failure). r20 requires **two independently-proven sinks operational before the module transaction begins** (needing no module load — e.g. a proven `pstore`/`ramoops` region validated in a prior boot plus a bootloader/UART-visible marker) and removes the bootstrap-module option. ✔
- **Material 3 (activation matrix mixed-history):** correct (Fable flagged the same seam as minor) — evaluating by *current status* lets a late second acceptance (Row 5) erase an obligation an on-time first acceptance activated (Row 2). r20 defines activation from **immutable first-acceptance timestamps**: an on-time document retains the obligations it activated; a document accepted after 2026-08-19 has no new effect and cannot retroactively reclassify or erase the earlier outcome; adds the mixed-history cases explicitly. ✔
- **Minor 4 (whole-manifest preparse explicit):** r20 states whole-file preparse/canonicalization — reject overlong/unterminated entries and argument overflow before the first insertion, with truncated-option fixtures. ✔
- **Minor 5 (island sysfs read-only):** r20 states island-visible sysfs is read-only and every write-capable device/sysfs endpoint with physical effect exists only in the broker's namespace. ✔
- **Minor 6 (attributions):** r20 fixes the Community crosswalk to match LLP 0059's literal "Boot + connectivity + call + basic camera" (not a stricter "plus") and labels the 0118 clean-findings separation as adopted/strengthened by this Decision (0118 being Draft Research that recommends, not governs). ✔

No decisive factual claim was found incorrect; the bus-side classification and the evidence-sink circularity are the most consequential and both are real design fixes.


## Round 18 — 2026-07-21

- **Family:** OpenAI (Codex)
- **Provider/runtime:** OpenAI Codex CLI v0.144.6 (`codex exec`), model `gpt-5.6-sol`, reasoning effort `ultra`, sandbox `read-only`, approval `never`, session id `019f8419-721a-70c3-8c82-3bf25d55ea78` (fresh session)
- **Date:** 2026-07-21
- **Revision under review:** `llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md` r20, commit `7e36ccd` (with co-revised LLP 0138)
- **Redaction:** none — read-only CLI against the local repository, per explicit human invocation of `/llp-super-refine`
- **Method:** same brief plus the independence rule, four-property consistency check, and the LLP 0005 readiness calibration. Not shown the round-18 Fable review.
- **Verdict:** NOT READY — **zero blocking** (1 material + 6 minor). Fable round 18 returned READY on r20; the single material is a genuine schema-coherence gap, fixed in r21.

### Verbatim review

1. **Overall assessment**

This is fundamentally a good proposal and a strong plan. LLP 0137 turns an increasingly implicit Android-derived dependency into an explicit, finite, auditable bootstrap exception while preserving mainline Linux and native Expose policy as the destination. Its most important achievement is separating product architecture from bootstrap substrate: success with stock-KMI modules or a vendor island does not silently redefine Expose’s platform.

The proposal is unusually honest about feasibility. The island path is intentionally difficult, probably close to foreclosed, and subordinate to Tier 3 hardening, two native investigations, host-product work, and a dated pivot. That is appropriate: the island is an evidence-producing escape hatch, not a schedule promise. The referenced claims are generally accurate. The mainline position matches LLP 0002, LLP 0016, and LLP 0039; the GKI caveat matches LLP 0059; the compatibility boundary matches LLP 0089; the display and module facts match LLP 0122 and the display-path decision; and the current loader shortcomings match the code.

I also verified the special safety dependency: LLP 0138 independently adopts the complete Tier 3 fail-closed contract under its own authority, including in native-only mode, and requires exact commit, section, and canonical-digest validation at acceptance. Missing acceptance-time pins, schemas, validators, and provenance records are therefore not readiness defects by themselves.

One material correctness issue remains. LLP 0137’s authoritative outcome schema conflates LLP 0120’s global, any-device D6 outcome with the Nothing-specific outcome governed by LLP 0137. A valid multi-device state cannot be represented without producing a false result or the wrong Nothing pivot. That is narrow to repair, but it affects the decision’s authoritative execution surface, so I cannot call the current revision ready.

2. **Strengths**

- The architectural exception is explicit and bounded. LLP 0137 §“Scope and document type” and §“Mainline is the destination, not a prerequisite for every bootstrap image” preserve the positions in LLP 0002 §“Kernel: Linux,” LLP 0016 §“Kernel foundation,” and LLP 0039 §“Out-of-tree proprietary kernel modules.” It also accurately treats per-device GKI as an exception to LLP 0059 §“Kernel strategy: per-SoC-family, not unified,” rather than reviving a unified-GKI strategy.

- The Tier 3 contract is exceptionally strong. LLP 0137 §“Stock-KMI kernel-module contract” defines multi-root inventory, necessity-audited closures, full-union construction, pre-insertion autoload disablement, whole-file parsing, same-fd hashing/loading, fatal `EEXIST`, parameter and firmware attestation, irreversible module sealing, safe-halt on partial failure, and exact negative tests. Its implementation-status account is accurate: the current [loader](/Users/ccheever/projects/expose/src/phase0/nothing-builtin-init/expose-init.c:2617) accepts `EEXIST` and continues after failures, while the current build scripts warn-and-skip missing closure entries and default diagnostic source builds toward disabling `MODULE_SIG_PROTECT`.

- LLP 0138 really does provide the required independent safety carrier. LLP 0138 §“Tier 3 stock-KMI fail-closed precondition (independently adopted)” expressly adopts the contract even when LLP 0137 is never accepted; §“Workstream B” repeats the operative requirement; and §“Acceptance checklist” requires the current complete contract, its canonical digest, the mode-correct 0137 pin, LLP 0120, LLP 0126, and LLP 0134 pins. This closes the dangerous 0138-only activation cell.

- The vendor-island containment model is appropriately distrustful. LLP 0137 §“Vendor-island admission gates” and §“Interface and isolation contract” keep vendor userspace behind typed IR, a vendor-free broker, deep-copy validation, temporal/value constraints, no real DRM fd, no bypass, crash containment, shared conformance, and strict product-policy exclusions. This is consistent with LLP 0089 §“Recommended boundary,” while openly naming the display exception.

- The document distinguishes evidence from conclusions. The display-path decision supports the accepted-KMS/no-stable-scanout record, the 170-module closure, fbcon/KMI incompatibility, and the SDM-policy hypothesis. LLP 0137 correctly calls vendor-userspace causation a hypothesis, treats `num_bl_frames` as path-specific rather than universal proof, and accurately distinguishes runs 104/105/121/122 in its handoff analysis.

- The deadline and pivot mechanics are substantive. LLP 0137 §“Dated closure and pivot gate,” combined with LLP 0138 §“Work-in-progress limit” and §“Workstream A,” prevents review from resetting the clock, prevents a partial display result from preserving the lane indefinitely, and keeps host-product work schedule-driving.

- Provenance, promotion, and supportability are not afterthoughts. LLP 0137 §“Replacement and shipping rules” correctly adopts LLP 0118 §“Artifact provenance rules,” keeps D6 below LLP 0104’s Bar A, and requires explicit promotion, distribution, update, security, rights, and replacement decisions.

- The document is candid about changing prior posture. It does not falsely claim LLP 0133’s reopening triggers or LLP 0136’s later conjunctive decision gate fired. Instead, §“Context” and §“Relationship to existing LLPs” record a deliberate opportunity-cost substitution and require reconciliation.

3. **Concerns**

- **Material — the outcome schema conflates global LLP 0120 state with Nothing-specific state.**

  Evidence: LLP 0120 §“Summary” says the plan succeeds when at least one device reaches D6, and §“Done When” defines its four outcomes over all active lanes. LLP 0137, however, is explicitly limited to the Nothing Phone in §“Scope and document type.” Its authoritative table in §“Dated closure and pivot gate” uses one `llp0120_outcome` field: the early rows say “Full LLP 0120 D6 met” without qualifying the device, while the final row says “No qualifying D6 on Nothing” and assigns a global outcome such as all lanes hard-walled, partial, or superseded. LLP 0138 §“Motivation” itself notes that LLP 0120 requires only one complete device and retains bounded experiments on other lanes.

  A reachable state—Pixel or another permitted device reaches D6 while Nothing does not—cannot be represented correctly. Treating the success row globally would incorrectly preserve Nothing; treating the final row as Nothing-specific would falsely report global LLP 0120 failure.

  Resolution criteria: split the record into at least `llp0120_global_outcome`, `d6_device_or_lane`, `nothing_d6_state`, `nothing_substrate_disposition`, and the applicable `hardening_status`. Make outcomes 1 and 2 explicitly require qualifying D6 on Nothing. Add a row for “global D6 achieved elsewhere; no qualifying Nothing D6,” state its product/pivot obligations, and mirror the same distinction in LLP 0138’s terminal table and acceptance schema.

- **Minor — broker DRM authority is broader in wording than its likely intended scope.**

  Evidence: LLP 0002 §“Graphics and compositor” and LLP 0016 §“GPU access model: standard Linux/Mesa in v1” preserve normal per-process Mesa/DRM render-node access and reject a general service-mediated GPU submission model. LLP 0137 §“Interface and isolation contract” calls the broker the “sole kernel-facing ioctl submitter,” while its authority matrix assigns “every DRM ioctl” to the broker “always—no exception.” The no-bypass context strongly suggests this means the island-facing display-control/KMS path, not every application and compositor render-node ioctl, but the absolute language is unqualified.

  Resolution criteria: explicitly distinguish render-plane access from scanout-control authority. Preserve ordinary per-process Mesa/render-node access; state whether compositor KMS requests are brokered; and scope broker exclusivity to island-originated operations and the designated primary-node/KMS path. If system-wide DRM mediation is intended, identify it as a deliberate amendment to LLP 0002 and LLP 0016.

- **Minor, with high execution impact — the preferred second pre-module evidence sink is not currently demonstrated.**

  Evidence: LLP 0137 §“Stock-KMI kernel-module contract” correctly requires two independent sinks operational before any closure module is inserted and suggests ramoops plus an ordinary data/rootfs record. LLP 0114’s storage record shows that current Nothing storage appears only after `qcom_ice.ko`, `ufshcd-crypto-qti.ko`, and `ufs-qcom.ko` load; the stock config does not build Qualcomm UFS into the base kernel. That existing data/rootfs path therefore cannot qualify as pre-transaction evidence.

  The safety result remains fail-closed, so this does not make acceptance unsafe. It does make Tier 3 more likely to become ineligible than the “preferred design” wording suggests.

  Resolution criteria: state explicitly that the current UFS-backed data/rootfs path does not qualify. Name the bounded plan to build and requalify storage into the trusted base, prove a genuinely independent bootloader/UART/reserved-memory channel, or mechanically record Tier 3 as ineligible and take the prescribed pivot.

- **Minor — the support-tier crosswalk contains an inaccurate set relationship and an omitted row.**

  Evidence: LLP 0137 §“Permitted substrate tiers” says LLP 0059’s Community suite “exceeds Bar A.” It adds voice and basic camera, but LLP 0059’s literal Community row does not enumerate all LLP 0104 Bar A requirements such as touch, GPU/compositor, and persistence; the two sets are orthogonal rather than one being a superset. The eligibility-ceiling table also distinguishes `Community image` as a distribution posture but omits `support_tier_0059 = Community`.

  Resolution criteria: say the Community suite adds requirements beyond Bar A but is not its superset, with the union rule applying. Add an explicit Community support-tier row or a formal mapping that gives it a substrate ceiling and distribution requirements.

- **Minor — LLP 0059 and LLP 0089 are described as mandating more than they actually mandate.**

  Evidence: LLP 0137 §“Scope and document type” accurately says those Draft documents conditionally recommend that a standing compatibility framework receive an RFC. Later, §“Dated closure and pivot gate” calls it an RFC that LLP 0059/0089 “require” and says they “mandate” it. Their actual text says such a framework “would warrant” or “would need” an RFC if pursued.

  Resolution criteria: attribute the binding requirement to LLP 0137 itself, “consistent with LLP 0059/0089’s conditional recommendations.”

- **Minor — one candidate-ordering sentence weakens the otherwise precise insertion rule.**

  Evidence: the detailed candidate description says only the stock-side bus capture is pre-insertion; the Expose-side bus capture loads the stock-KMI closure and therefore runs during hardening qualification or after validation. LLP 0138 repeats that distinction. LLP 0137 later says broadly that “both candidates run before the Tier 3 hardening deliverable would otherwise gate device work.”

  Resolution criteria: replace that sentence with the exact stock-side/Expose-side split. The detailed rule and safety priority already prevent an unsafe interpretation.

- **Minor — the activation table should encode its mixed-timestamp cases more mechanically.**

  Evidence: the prose before the table correctly says obligations are monotonic and a late second acceptance cannot erase an earlier on-time obligation. The table’s “Both accepted, after 2026-07-27” and “Either or both accepted after 2026-08-19” rows are less exact and can be misread in mixed histories.

  Resolution criteria: express the predicates directly: full dual effect when both timestamps are at or before July 27; native-only late dual when both are at or before August 19 and at least one is after July 27; and each post-August-19 acceptance is individually a no-op while any obligation created by the other document’s earlier acceptance persists.

4. **Suggestions**

- Model activation, global D6, Nothing D6, substrate, hardening, and promotion as independent state machines, then generate the prose table from a checked schema. Add table-driven tests for every timestamp permutation and every global/Nothing outcome combination. This would have caught the material defect above.

- Use one signed manifest as the source for the module loader, firmware policy, broker IR allowlist, conformance fixtures, and outcome evidence. That makes “what was admitted” mechanically identical across construction, execution, and review.

- Extend the broker from an allowlist into a formally specified transition system. Property-based tests can then generate illegal value, order, dwell, retry, and nested-payload mutations against the same model used by the trace-oracle compiler.

- Pre-run the complete acceptance validator before changing status: exact blobs, section digests, authority notes, schedule mapping, external-evidence provenance, and the empty outcome record. The document already requires this; making the dry run an explicit acceptance artifact would reduce deadline risk.

- Give Gate A-0 a short rights-decision rubric: artifact source, extraction basis, internal execution basis, second-operator path, redistribution status, counsel-escalation triggers, and signer. That would make the signed determination reproducible rather than merely affirmative.

- Keep LLP 0137 whole. Despite its length, its safety, activation, island, and pivot rules are tightly coupled; splitting them would create more cross-document activation risk than it removes. Extract generated schemas and operational checklists, not the governing decision logic.

5. **Open questions**

1. What is the intended result when global LLP 0120 D6 succeeds on a non-Nothing device but Nothing fails—especially for host scheduling, the August 26 target decision, and LLP 0016 reconciliation?

2. Does broker exclusivity cover only island-originated KMS/display-control operations, all primary-node KMS operations, or every DRM ioctl system-wide?

3. What can serve as the second genuinely independent pre-module durable sink on the current Nothing kernel, and can it be implemented without invalidating KMI or consuming the entire window?

4. Can the protected stock-cert kernel load the reduced full D6 closure plus any Expose helper modules while preserving `MODULE_SIG_PROTECT`, or will helper-module signing/configuration require another kernel qualification?

5. What exact lower vendor payload is the island candidate expected to execute? The composer-service static result identifies a Binder front end, not a bounded lower mechanism; Gate A should remain closed until this is concrete.

6. What bus/trace observation is strong enough to localize the blocker to secure-world or firmware and cancel the island, rather than merely showing that panel sequencing differs?

7. Is there a lawful, reproducible second-operator artifact path for the candidate vendor payload, and what fact triggers specialist legal review rather than owner-only determination?

8. If outcome 1 occurs, which mainline-friendly fallback target and which Bar A/B/C successor gates keep Nothing from returning to an undated primary-target posture?

6. **Readiness verdict**

VERDICT: NOT READY

One unresolved material correctness issue remains: the authoritative outcome model cannot distinguish global LLP 0120 success from Nothing-specific success, so a valid multi-device result can produce the wrong terminal record and pivot. The required repair is narrow and does not call for redesigning the proposal. The Tier 3 safety contract, LLP 0138’s independent adoption, isolation model, provenance rules, and fail-closed defaults otherwise support acceptance; after the global/Nothing state split is added and mirrored in LLP 0138, the remaining concerns are non-blocking clarifications.

### Orchestrator verification notes (round 18)

Fourth consecutive Codex round with no blocking finding; all items genuine, r21 fixes them:

- **Material (outcome schema conflates global LLP 0120 vs Nothing-specific state):** correct — LLP 0120's D6 is a project-wide milestone (one device suffices, four outcomes over all lanes), but this Decision is Nothing-specific and uses one `llp0120_outcome` field, so "another lane reaches D6, Nothing does not" cannot be represented. r21 decouples them: the outcome record distinguishes the **global** LLP 0120 outcome (owned by LLP 0120/0138) from the **Nothing-lane** D6 state and substrate disposition; outcomes 1/2 require qualifying D6 **on Nothing** specifically; and a "global D6 achieved elsewhere / no qualifying Nothing D6" case is added (Nothing takes the host pivot while the global LLP 0120 outcome is D6-achieved). Mirrored in LLP 0138. ✔
- **Minor (broker DRM authority too broad):** correct — "sole kernel-facing ioctl submitter / every DRM ioctl always" reads as system-wide DRM mediation, contradicting LLP 0002/0016's per-process Mesa render-node model. r21 scopes broker exclusivity to island-originated operations and the scanout-control/KMS/primary-node path, preserving ordinary per-process render-node access. ✔
- **Minor (UFS storage sink not demonstrated):** correct and high-impact — the "preferred" data/rootfs sink needs `qcom_ice`/`ufshcd-crypto-qti`/`ufs-qcom` loaded first (not in base kernel), so it is not pre-insertion evidence. r21 states the UFS-backed path does not qualify, names the bounded alternative (build storage into the trusted base, or prove a bootloader/UART/reserved-memory channel), else Tier 3 is mechanically ineligible → pivot. ✔
- **Minor (crosswalk set relationship + omitted Community row):** r21 says the 0059 Community suite *adds* requirements beyond Bar A but is not its superset (orthogonal; union rule applies) and adds the `support_tier_0059 = Community` ceiling row. ✔
- **Minor (0059/0089 mandate residual):** r21 fixes the Dated-closure "require/mandate" instance to attribute the binding requirement to this Decision, consistent with 0059/0089's conditional recommendations. ✔
- **Minor (candidate-ordering sentence):** r21 replaces the broad "both candidates run before the Tier 3 deliverable" with the exact stock-side/Expose-side split. ✔
- **Minor (activation table mechanical predicates):** r21 expresses the row predicates directly in timestamp terms. ✔

No decisive factual claim was found incorrect; the material outcome-schema decoupling is the consequential fix.


## Round 19 — 2026-07-21

- **Family:** OpenAI (Codex)
- **Provider/runtime:** OpenAI Codex CLI v0.144.6 (`codex exec`), model `gpt-5.6-sol`, reasoning effort `ultra`, sandbox `read-only`, approval `never`, session id `019f8429-f0d7-7923-8c08-76c7972a09b9` (fresh session)
- **Date:** 2026-07-21
- **Revision under review:** `llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md` r21, commit `87ea222` (with co-revised LLP 0138)
- **Redaction:** none — read-only CLI against the local repository, per explicit human invocation of `/llp-super-refine`
- **Method:** same brief plus the independence rule, four-property consistency check, and the LLP 0005 readiness calibration. Not shown the round-19 Fable review.
- **Verdict:** NOT READY — **zero blocking** (2 material + 4 minor). Fable round 19 returned READY on r21; both Codex materials are genuine coherence/safety interactions, fixed in r22.

### Verbatim review

1. **Overall assessment**

LLP 0137 is a strong proposal with the right architectural instinct: preserve Expose’s native, mainline-oriented product model while allowing narrowly bounded evidence-gathering and bootstrap substrates. It does not disguise stock-KMI modules as safe userspace compatibility, and it does not let a vendor island silently become the platform. The fail-closed Tier 3 contract, broker boundary, dated expiry, substrate-independent product requirement, and automatic host pivot form a credible plan.

Its factual spine is unusually solid. The mainline conflicts described from LLP 0002, 0016, and 0039 are real; the compatibility and support postures attributed to LLP 0059, 0089, 0091, and 0104 are substantially accurate; and the device evidence agrees with LLP 0114, 0120, 0122, 0133, 0134, 0136, and the Nothing display decision. The current implementation gaps it names also exist in the code. Most importantly, LLP 0138 really does independently adopt the complete pinned Tier 3 contract, including its fail-closed validation, two independent evidence sinks, autoload sealing, signature protection, and acceptance-time digest checks.

The plan is also honest about feasibility: roughly nineteen person-days of prerequisites do not fit comfortably into the available window, so native investigation and likely conversion are explicitly the plan of record. That makes failure informative rather than open-ended. However, I found a material defect in the authoritative outcome state machine and a material ambiguity in revocation of vendor-execution authority. Both are narrow textual problems, but they govern consequential decisions and must be fixed before acceptance. I did not inspect any prior `llp/reviews/0137-*` material.

2. **Strengths**

- The proposal clearly distinguishes a temporary substrate from product architecture. The compositor, surface protocol, input routing, and system-service contracts remain host-runnable and Expose-owned, while device backends remain replaceable (§“Product development must remain substrate-independent”). This is consistent with LLP 0002 §Kernel, LLP 0016 §Kernel foundation, and LLP 0089 §§What must stay native / Recommended boundary.

- The Tier 3 contract correctly treats vendor kernel modules as kernel-TCB code, not as something meaningfully sandboxed. Whole-manifest preparse, pre-load identity verification, global autoload shutdown, fatal `EEXIST`, parameter and firmware attestation, sealed-memory loading, two independent pre-insertion evidence sinks, negative testing, and reset after partial-load failure constitute a serious fail-closed transaction (§“Stock-KMI kernel-module contract”).

- LLP 0138’s independent adoption is genuine. Its §“Tier 3 stock-KMI fail-closed precondition (independently adopted)” makes the pinned 0137 section normative even when 0137 is not accepted, preserves it as a surviving carrier, denies D6 credit before validation, and repeats the full technical deliverable in Workstream B. Its §“Acceptance checklist” rejects missing, stale, or weaker pins. The special cross-activation safety dependency therefore holds.

- The vendor-island boundary is appropriately hostile. The island receives no real DRM scanout-control fd; the broker retains privileged resources; pointer-bearing inputs are deep-copied into typed IR; both stages are default-deny; and enforcement must exist before physical effects (§§“Interface and isolation contract,” “Display authority matrix,” and “Vendor-island admission gates”). A capsule that fundamentally requires the real fd becomes disproof rather than justification for weakening the boundary.

- The proposal accurately distinguishes evidence from qualification. Stock Android under an instrumented kernel cannot become Expose-PID-1 D6; display pixels without the rest of LLP 0120 remain a partial demo; Gate C is necessary but not sufficient for outcome 2; and non-operator reproduction remains Required under LLP 0120 §§Required and Done When.

- The hardware claims are well grounded. LLP 0122 and the Nothing display decision support the 170-module closure, `goodix_fp.ko` inclusion, fbcon/KMI failures, panel-selector behavior, empty recovered pstore evidence, and same-fd display-state lifetime observations. LLP 0114 §M5 supports the stock-certificate kernel path and preserved `CONFIG_MODULE_SIG_PROTECT`; its Stage0 evidence also supports the conclusion that current UFS storage is unavailable before `qcom_ice`, `ufshcd-crypto-qti`, and `ufs-qcom` are loaded.

- The implementation-gap claims check out. The recipe runner has a 1,024-byte line buffer, `argv[32]`, and accumulates failures while continuing ([expose-tool.c](/Users/ccheever/projects/expose/src/phase0/nothing-builtin-init/payload/expose-tool.c:20211)). The module loader records failures and continues ([expose-init.c](/Users/ccheever/projects/expose/src/phase0/nothing-builtin-init/expose-init.c:2536)). The builder warns and skips missing dependency entries such as `pcie-pdc.ko` and `qcom_glink_spss.ko` ([build-nothing-phone-builtin-initramfs-boot-probe.sh](/Users/ccheever/projects/expose/scripts/build-nothing-phone-builtin-initramfs-boot-probe.sh:974)), and the source-kernel builder defaults to disabling `MODULE_SIG_PROTECT` ([build-nothing-phone-source-kernel-boot-probe.sh](/Users/ccheever/projects/expose/scripts/build-nothing-phone-source-kernel-boot-probe.sh:44)).

- The governance and economic honesty are strong. LLP 0133’s earlier reopening triggers have not strictly fired, and LLP 0136’s fallback-decision gate is conjunctive; 0137 admits that it is making an explicit opportunity-cost override rather than claiming those gates passed (§Context). Its §“Aggregate budget honesty” and §“Dated closure and pivot gate” then constrain that override with hard dates and non-discretionary defaults.

3. **Concerns**

1. **Material — the authoritative outcome table can discard a completed qualifying success.**

   Concrete evidence: §“Outcome decision table” instructs the recorder to take the first matching row. The row for an island attempt missing reproduction precedes the row for a fully reproduced compliant-island D6. An earlier incomplete attempt and a later completed attempt can both exist, making both predicates true and selecting outcome 3 instead of outcome 2. Separately, a native run awaiting only reproduction can coexist with an already-complete island D6; the earlier native-pending row starts a tail that can later resolve to outcome 3, again erasing the completed island result. That contradicts §“Compliant isolated-compatibility D6 succeeds,” LLP 0120 §§Required and Done When, and LLP 0138’s substrate-disposition table, which treats a fully compliant island D6 as achieved.

   Resolution criterion: define the table over the best qualifying result or make precedence explicit: completed native D6 → outcome 1; otherwise completed compliant-island D6 → outcome 2; otherwise native pending reproduction → provisional; otherwise outcome 3. If outcome 2 coexists with a native reproduction tail, record outcome 2 immediately and allow only an upgrade to outcome 1—never a downgrade to outcome 3. Record partial demonstrations, global-other-lane D6, and island cancellation in independent fields. Add fixtures for all coexistence cases.

2. **Material — first-acceptance monotonicity can be read as making vendor-execution authority irrevocable.**

   Concrete evidence: §“Dated closure and pivot gate” says activation is keyed to immutable first-acceptance timestamps, “not its current status,” and is monotonic. The full-effect matrix row activates both outcome obligations and vendor-island execution permission. LLP 0000 §§Living documents and Types and statuses, however, define Superseded and Tombstoned documents as no longer current guidance. If a newly discovered safety or legal problem causes either governing document to be superseded or tombstoned during the window, the current language permits an unsafe reading in which the original island authorization survives because first acceptance controls. The nearby examples discuss preserving outcome obligations, not hazardous execution permissions.

   Resolution criterion: explicitly separate monotonic obligations from revocable authority. Outcome, reconciliation, and pivot obligations should survive later status changes; vendor-island execution authority should exist only while both documents remain current and unrevoked, or an Accepted successor affirmatively carries the permission. Supersession, tombstoning, or a named emergency revocation must immediately stop new vendor execution without erasing the outcome-recording obligation.

3. **Minor — the activation matrix is not literally exhaustive and mutually exclusive as written.**

   Concrete evidence: a history with one document accepted before July 27 and the other between July 27 and August 19 is only ambiguously covered by “Both accepted, after 2026-07-27.” A document accepted on time followed by the other after August 19 literally satisfies the late row when evaluated later, although the prose correctly says the earlier obligation remains. Cutoffs at `23:59:59` also omit fractional portions of the final second (§“Dated closure and pivot gate”).

   Resolution criterion: define rows using each document’s `first_accepted_at` and half-open intervals. State row 4 as “both accepted by August 19, but dual acceptance was not complete by July 27,” and make the post-August-19 row apply only when neither earlier row acquired an on-time obligation.

4. **Minor — one cross-document attribution still overstates what Draft sources require.**

   Concrete evidence: §“Dated closure and pivot gate” says LLP 0059/0089 “mandate” explicit boundaries, measurements, and the RFC. LLP 0059 §Summary says a future compatibility strategy “would warrant” its own architectural RFC and dedicated implementation plan; LLP 0089 §Recommended boundary is a Draft recommendation. Earlier 0137 text correctly says this Decision makes the requirements binding on its own authority. LLP 0137 also does not clearly identify which successor artifact fulfills 0059’s recommended dedicated implementation plan.

   Resolution criterion: replace “0059/0089 mandate” with “0059/0089 recommend/call for, and this Decision mandates.” Identify the per-device Decision, LLP 0138, or another named artifact as the dedicated implementation-plan carrier.

5. **Minor — the support-tier crosswalk should identify its own normative additions more precisely.**

   Concrete evidence: §“Permitted substrate tiers” says Community is not a superset of Bar A. More precisely, LLP 0059’s enumerated Community test-suite cell is not textually a superset; LLP 0059 §Device Compatibility Tiers also describes Community more broadly as core features working and as a promotion from Basic. The 0059-to-0104 crosswalk is useful conservative glue, but it is newly established by 0137 rather than supplied by either source. The `product_bar_0104` axis is described as A/B/C while the mapping table uses composite constraints such as “below Bar A” and “Bar B plus minimum Bar C.”

   Resolution criterion: qualify the statement to the enumerated Community suite, label the crosswalk as established by this Decision, and either define explicit composite schema values or rename the column to “minimum 0104 constraints.”

6. **Minor — two safety labels permit broader readings than the intended mechanics.**

   Concrete evidence: 0137 calls the stockcert oracle “non-insertion” pre-validation work while later correctly acknowledging that stock Android loads `sig_ok=0` vendor modules in kernel context and classifying the run as `runtime_mutation` (§§“Implemented candidate versus validated deliverable” and “Dated closure and pivot gate”). LLP 0138 §Workstream B grammatically exempts qualification and stockcert runs from “these minimum changes,” although the pinned 0137 contract requires Workstream B items 1–11 before qualification or runtime mutation. The full-contract cross-reference resolves the intended ordering, but operators should not need to harmonize these clauses under pressure.

   Resolution criterion: rename stockcert as “no Expose-Stage0-controlled insertion” rather than non-insertion. In 0138, state that the carve-out waives only prior validation of Tier 3 item 12, never items 1–11, unless 0137’s separately named dedicated-harness exception is explicitly invoked. Use “two independent durable evidence sinks” consistently rather than the singular summary wording.

4. **Suggestions**

- Implement the outcome logic as a small machine-readable reducer with exhaustive generated truth-table tests. Independent inputs should include native completeness, island completeness, reproduction state, global-other-lane D6, island cancellation, acceptance timestamps, and current authorization state.

- Prototype a reserved-memory reboot capsule independent of ramoops, carrying a CRC, boot counter, transaction phase, and failure code readable from recovery or the bootloader. This appears to be the strongest candidate for the second pre-insertion sink.

- Prioritize building QCOM ICE and UFS support into the trusted source-kernel base. If feasible, this could both remove modules from the Tier 3 union and make a storage-backed pre-transaction sink genuinely available.

- Qualify the loader transaction first with synthetic modules and injected failures: ambient autoload, deliberate `EEXIST`, truncated options, late firmware requests, invalid manifest entries, and loss of either evidence sink. Use the real vendor closure only as the final exact-device layer.

- Generate the acceptance manifest and crosswalk schema from validated structured data. This would make section digests, authority-note coverage, enum consistency, and deadline mapping mechanically checkable without changing the document’s keep-whole structure.

5. **Open questions**

- What exact precedence should apply when completed native, completed island, and native-pending-reproduction results coexist?

- What is the explicit emergency-revocation mechanism for vendor-island authority, and who may invoke it?

- Which second evidence sink can be proven independent and recoverable before any current UFS-dependent module insertion?

- Does preserved stock-certificate `MODULE_SIG_PROTECT` admit the entire necessity-audited closure plus every required Expose helper, or will helpers require a different trust/signing design?

- Can a source kernel add the required PID namespace, cgroup, and potentially built-in UFS controls while preserving the exact stock display/KMI behavior needed for the experiment?

- Is there any bounded SDM/HWC entry point that can operate without receiving the real DRM fd? If not, Gate B0 should fail immediately rather than consume the spike budget.

- Is there a lawful, reproducible artifact path for a genuinely independent second operator? Without one, outcome 2 remains unreachable regardless of engineering success.

- Given the actual acceptance date and operator-session cap, which prerequisites can still finish by August 5 without borrowing from the protected host workstream?

6. **Readiness verdict**

VERDICT: NOT READY

The architecture, factual basis, Tier 3 safety contract, and independently adopted LLP 0138 precondition are strong. This verdict is not based on document length, future schemas, acceptance-time provenance records, or structural preferences. It follows from two current normative defects: the first-match outcome table can convert an already-valid outcome 2 into outcome 3, and execution-authority monotonicity is ambiguous in an unsafe direction after supersession or tombstoning. Both are narrow and readily correctable, but they affect decision correctness and physical-device execution authority, so acceptance should wait for their resolution.

### Orchestrator verification notes (round 19)

Fifth consecutive Codex round with no blocking finding; both materials genuine, r22 fixes them:

- **Material 1 (outcome table can discard a completed qualifying success):** correct and a real logic bug in the first-match ordering — coexisting states (an earlier incomplete island attempt + a later completed compliant-island D6; or a native reproduction tail + an already-complete island D6) could select outcome 3 and erase a completed outcome 2. r22 redefines the table over the **best qualifying result** with explicit precedence: completed native D6 → outcome 1; else completed compliant-island D6 → outcome 2; else native pending reproduction → provisional; else outcome 3 — and states a completed outcome 2 may only upgrade to outcome 1, never downgrade to outcome 3. Partial demo / global-other-lane / island-cancellation are independent fields. ✔
- **Material 2 (monotonicity makes vendor-execution authority irrevocable):** correct and safety-relevant — the r20 "monotonic, keyed on immutable first-acceptance" wording could preserve vendor-island *execution authority* even after a safety/legal supersession. r22 separates **monotonic obligations** (outcome/reconciliation/pivot survive later status changes) from **revocable authority** (vendor-island execution exists only while both documents remain current and unrevoked; supersession, tombstoning, or a named emergency revocation immediately stops new vendor execution without erasing the outcome-recording obligation). ✔
- **Minor 3 (matrix not literally exhaustive):** r22 restates the rows using each document's `first_accepted_at` with half-open intervals and fixes the row-4 predicate and the fractional-final-second gap. ✔
- **Minor 4 (0059/0089 "mandate" residual):** r22 changes it to "recommend/call for, and this Decision mandates," and names LLP 0138 / the per-device Decision as the dedicated-implementation-plan carrier. ✔
- **Minor 5 (crosswalk normative additions):** r22 qualifies the statement to 0059's enumerated Community suite, labels the crosswalk as established by this Decision, and renames the column to "minimum 0104 constraints." ✔
- **Minor 6 (safety labels broader readings):** r22 renames the stockcert oracle "no Expose-Stage0-controlled insertion" (not "non-insertion"), clarifies in 0138 that the Workstream B carve-out waives only prior validation of item 12 (never items 1–11), and uses "two independent durable evidence sinks" consistently. ✔

No decisive factual claim was found incorrect; the outcome-table precedence bug and the obligation-vs-authority separation are the consequential fixes.


## Round 20 — 2026-07-21 (CONVERGENCE)

- **Family:** OpenAI (Codex)
- **Provider/runtime:** OpenAI Codex CLI v0.144.6 (`codex exec`), model `gpt-5.6-sol`, reasoning effort `ultra`, sandbox `read-only`, approval `never`, session id `019f8439-e9e3-7422-9ff7-e5583c0e3153` (fresh session)
- **Date:** 2026-07-21
- **Revision under review:** `llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md` r22, commit `b11e8ca` (with co-revised LLP 0138)
- **Redaction:** none — read-only CLI against the local repository, per explicit human invocation of `/llp-super-refine`
- **Method:** same brief plus the independence rule, four-property consistency check, and the LLP 0005 readiness calibration. Not shown the round-20 Fable review.
- **Verdict:** **READY** — three minor/non-blocking residual items only.

### Verbatim review

1. **Overall assessment**

This is a good proposal and, despite its size, a coherent decision. I reviewed the committed r22 text at `b11e8ca` in full and independently, without consulting any `llp/reviews/0137-*` artifact. I found no unresolved material correctness, coherence, feasibility, safety, or decision-quality defect.

The central move is sound: tell the truth about the Android-derived bootstrap substrate without allowing that substrate to define Expose’s product architecture. The proposal preserves the mainline destination, makes GKI and stock-KMI modules named exceptions, confines vendor userspace to one expiring experiment, and requires explicit successor authority for anything persistent. That accurately reconciles the mainline direction in LLP 0002/0016, LLP 0039’s proprietary-module caution, LLP 0059’s rejection of unified GKI as the scale strategy, and LLP 0089’s native-display preference.

The island path is elaborate and probably infeasible inside the available window—the document itself estimates roughly nineteen person-days plus source-kernel requalification and calls it “close to structurally foreclosed.” That would be wrongheaded if presented as the likely execution plan. It is not: the stated plan of record is Tier 3 hardening, the two native evidence candidates, and likely outcome 3. The island machinery is a contingent, pre-reviewed option if the cheap evidence clears it. Its failure converts automatically rather than inviting deadline bargaining.

Most importantly, the cross-document Tier 3 safety dependency is real. LLP 0138 independently adopts the complete pinned Stock-KMI contract, retains the August 5 cutoff and no-credit-before-validation rule, and requires a canonical digest and validator. The dangerous 0138-only activation cell therefore does not permit unhardened vendor modules.

2. **Strengths**

- The architecture/substrate distinction is unusually clear. [LLP 0137 §Summary and §Scope and document type](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:11) keeps the one-device exception separate from standing architecture and requires a future RFC before reuse. This agrees with [LLP 0059’s conditional compat model](/Users/ccheever/projects/expose/llp/0059-broad-device-support-strategy.plan.md:161), [LLP 0089’s native ownership boundary](/Users/ccheever/projects/expose/llp/0089-android-compat-fallback-boundaries.research.md:50), and the mainline direction in [LLP 0002](/Users/ccheever/projects/expose/llp/0002-expose-os-architecture.rfc.md:55), [LLP 0016](/Users/ccheever/projects/expose/llp/0016-key-decisions-log.decision.md:108), and [LLP 0039](/Users/ccheever/projects/expose/llp/0039-kernel-foundation-rationale.research.md:171).

- The Tier 3 contract addresses the actual failure modes rather than merely requiring hashes. It covers multi-root dependency discovery, empirical necessity, pre-first-insertion autoload sealing, whole-file manifest parsing, immutable same-fd loading, fatal `EEXIST`, effective parameters, runtime firmware requests, irreversible module sealing, mid-sequence reset/safe-halt, and two independent pre-module evidence paths. See [LLP 0137 §Stock-KMI kernel-module contract](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:354) and its [evidence-sink requirements](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:513).

- The document is candid about current implementation gaps, and those claims check out. The loader currently accepts `EEXIST`, retries, counts failures, and proceeds in [expose-init.c](/Users/ccheever/projects/expose/src/phase0/nothing-builtin-init/expose-init.c:2578); missing dependencies warn and skip in [build-nothing-phone-builtin-initramfs-boot-probe.sh](/Users/ccheever/projects/expose/scripts/build-nothing-phone-builtin-initramfs-boot-probe.sh:941); and the runner has the described line, argument, and continue-after-failure behavior in [expose-tool.c](/Users/ccheever/projects/expose/src/phase0/nothing-builtin-init/payload/expose-tool.c:20113). Thus the hardening work closes real defects rather than hypothetical ones.

- LLP 0138’s independent adoption is substantive. Its [Tier 3 precondition](/Users/ccheever/projects/expose/llp/0138-project-convergence-reset.plan.md:52), [Workstream B](/Users/ccheever/projects/expose/llp/0138-project-convergence-reset.plan.md:345), and [acceptance checklist](/Users/ccheever/projects/expose/llp/0138-project-convergence-reset.plan.md:734) carry the full contract, cutoff, qualification carve-out, two-sink requirement, autoload test, firmware integrity, exact pin, canonical digest, and validator. This satisfies the load-bearing claim in [LLP 0137](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:552).

- The userspace isolation design has an intelligible trust boundary. The broker contains no vendor code, owns every real DRM fd, accepts only typed IR, deep-copies pointer-bearing payloads, mediates values and ordering, and treats inability to operate without a real DRM fd as disproof. See [§Vendor-island admission gates](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:651), [§Enforcement](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:844), and [§Display authority matrix](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:929). It also correctly states that none of this contains Tier 3 kernel code.

- The display claims are properly bounded. The repository evidence supports the 170-module closure, fbcon/KMI break, successful stock-KMI DRM initialization, and module-parameter-dependent RM69260 selection in the [display-path decision](/Users/ccheever/projects/expose/docs/nothing-phone-4a-pro-display-path-decision.md:107). LLP 0137 does not overclaim userspace causation; it calls that a hypothesis and cancels the island if the native candidates localize the blocker to secure-world or firmware.

- The dated outcome machinery is strong. [§Dated closure and pivot gate](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:1040) distinguishes persistent obligations from revocable execution authority, while the [authoritative outcome table](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:1284) uses best-result precedence, separates global D6 from the Nothing-lane result, and prevents an incomplete attempt from downgrading a completed one.

- Rights, provenance, shipping, and support-tier promotion remain separate gates. The handling of LLP 0118’s four artifact classes is accurate, and the Decision adopts a stricter binding rule without misrepresenting the Draft research document. See [§Replacement and shipping rules](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:1392) and [LLP 0118 §Artifact provenance rules](/Users/ccheever/projects/expose/llp/0118-ai-assisted-vendor-blob-reverse-engineering.research.md:182).

3. **Concerns**

No blocking or material concerns remain.

- **Severity: minor — the 0138-only late-acceptance row is inconsistent with 0138’s tombstone rule.** LLP 0137’s activation matrix permits “0138 accepted ≤ 2026-08-19” when 0137 is not accepted, and only the late-dual row says 0138’s deadline must first be revised. But [LLP 0138 requires tombstoning if it is not accepted by July 27](/Users/ccheever/projects/expose/llp/0138-project-convergence-reset.plan.md:42). Therefore an unamended 0138 cannot validly enter the 0138-only row after that date. This is safe—the state is impossible rather than permissive—but contradicts the matrix’s claim to be exhaustive. **Resolution criterion:** state once above the matrix that any post-July-27 acceptance of 0138 requires a prior valid amendment to its tombstone deadline, and apply that condition to both the 0138-only and late-dual rows.

- **Severity: minor — one sentence overstates LLP 0059/0089’s authority.** [LLP 0137 §Dated closure](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:1084) says “0059/0089 mandate explicit boundaries, measurements, and the RFC.” Both are Draft and use conditional or recommendatory language: [LLP 0059](/Users/ccheever/projects/expose/llp/0059-broad-device-support-strategy.plan.md:161) describes a possible future approach, while [LLP 0089](/Users/ccheever/projects/expose/llp/0089-android-compat-fallback-boundaries.research.md:191) recommends measurement and formalization if compat proves viable. LLP 0137’s own Scope section characterizes this correctly. **Resolution criterion:** replace “mandate” with “recommend and condition formalization on,” while retaining that LLP 0137 makes the RFC and per-device Decision binding on its own authority.

- **Severity: minor — “non-insertion” terminology is not fully normalized across 0137 and 0138.** LLP 0137 precisely defines the exception as [“no-Expose-Stage0-controlled insertion”](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:566), because stockcert still boots stock Android and stock Android inserts vendor modules. Later shorthand calls stockcert and stock-side work simply “non-insertion,” and [LLP 0138 uses the same shorthand](/Users/ccheever/projects/expose/llp/0138-project-convergence-reset.plan.md:80). LLP 0138’s outcome list also calls qualification and stockcert the “only pre-validation device runs,” omitting the separately permitted passive stock-side bus capture. The operative `runtime_mutation`, safety, and credit rules remain unambiguous, so this is not a safety hole. **Resolution criterion:** consistently distinguish (a) passive stock-side capture, (b) stock-controlled insertion during stockcert, and (c) Expose-controlled qualification insertion; replace bare “non-insertion” with the precise Stage0-qualified term and repair the “only runs” enumeration.

4. **Suggestions**

- Define a machine-readable acceptance record now, including `first_accepted_at`, timezone, status transitions, document/blob hashes, section digests, authority notes, and surviving-obligation carriers. LLP 0000/0001 do not define `first_accepted_at`, yet the activation matrix depends on its immutability.

- Turn the Tier 3 manifest into a single content-addressed “proof-carrying substrate capsule” consumed by the builder, loader, negative-test generator, and evidence validator. That would make module identities, parameters, firmware, policy, sink identities, rights record, and test results derive from one object rather than several coordinated files.

- Add two defense-in-depth details to that capsule: declare and verify the permissible pre-transaction loaded-module base set, and specify the memfd sealing protocol exactly (`F_SEAL_WRITE`, `F_SEAL_GROW`, `F_SEAL_SHRINK`, `F_SEAL_SEAL`, no writable mappings, seals applied before hashing). Final re-attestation should explicitly cover effective parameters and observed firmware requests as well as the module set.

- Encode the activation matrix, gate transitions, and outcome precedence as a small executable state model with property tests: no island authority without dual timely acceptance, no Tier 3 credit before validation, completed D6 never downgraded, and every state reaches a dated terminal or provisional result. This would likely have caught the late-0138 row seam automatically.

- Generate a short operator-facing order-of-operations page from the authoritative document: safety gate → rights gate → Tier 3 qualification → native candidates → island cancellation or B0 → outcome. Keeping LLP 0137 whole is defensible, but a generated execution view would reduce operational mistakes without creating another authority source.

- Tighten the reset freeze wording to say that no write-capable payload execution—whether the recipe is newly created or pre-existing—may use the unrestricted runner before Workstream B items 1–11 pass.

- Name the August 19 second reader in the acceptance bundle rather than waiting until close-out pressure. The document correctly requires one but does not yet identify that person.

5. **Open questions**

- What are the two genuinely independent, durable pre-insertion evidence sinks on Nothing? Existing ramoops retrieval and UFS timing are adverse; if this remains unanswered, Tier 3 is mechanically ineligible.

- Does the stockcert path admit the complete audited D6 closure plus required Expose helper modules while preserving `MODULE_SIG_PROTECT`, and what exact `sig_ok` classes are expected?

- Can the required PID-namespace and cgroup config delta preserve KMI, protected-symbol behavior, module closure, and boot stability? This may be the practical Gate A killer.

- What exact executable or library is the candidate capsule, what lower payload does it drive, and can it load and perform a typed operation without ever receiving a real DRM fd?

- Do the stockcert trace and bus-side comparison localize the missing display operation to normal-world userspace, or to TrustZone, hypervisor, firmware, or another mechanism the island cannot control?

- Can broker-held-fd state survive vendor exit and a permission transition into native commits, or is steady-state resident vendor participation required? If resident participation is required, does its measured cost remain within the predeclared budget?

- Can a second operator lawfully acquire and execute the exact artifacts? If not, outcome 2 is unreachable regardless of engineering success and should be treated as such immediately.

- If outcome 3 remains the expected result, which mainline-friendly target is actually obtainable by August 26, and who is authorized to make that acquisition decision?

6. **Readiness verdict**

VERDICT: READY

No unresolved material concern remains. The proposal’s load-bearing factual claims match the referenced LLPs, display evidence, and current implementation; LLP 0138 genuinely and independently carries the complete Tier 3 fail-closed precondition; and unresolved technical feasibility fails closed into ineligibility or the dated host pivot rather than creating unsafe credit. The remaining issues are minor authority/terminology repairs and non-blocking implementation precision.

### Orchestrator verification notes (round 20 — convergence)

- **CONVERGENCE REACHED on r22 (`b11e8ca`).** Both fresh reviewers — Claude Fable 5 (round 20) and Codex gpt-5.6-sol ultra (round 20) — independently marked the **same revision** READY. Both round-19 Codex materials (outcome-table precedence, obligations-vs-authority) verified fixed; no new material or blocking finding from either reviewer.
- Codex's three residual concerns are all explicitly minor/non-blocking and overlap Fable's residue: (a) the 0138 late-acceptance/tombstone-row exhaustiveness note (the state is impossible, i.e. safe, not permissive); (b) one lingering 0059/0089 "mandate" sentence (the Scope section already states it correctly); (c) "non-insertion" terminology normalization vs the precise "no-Expose-Stage0-controlled insertion." Plus Fable's 0138 table physical-reorder. These non-blocking editorial items were applied at the Draft→Review transition (they change no semantics — both reviewers marked the semantics ready).
- Per LLP 0005 the converged Draft was advanced to `Review`; no further status change is authorized by `/llp-super-refine`.
