# Reviews of LLP 0140 — OpenAI Codex family

Review artifacts per LLP 0001 / llp-super-refine. Each round section preserves the received review verbatim; orchestrator notes appear outside the verbatim body.

## Round 1 — 2026-07-22

- **Family:** OpenAI (Codex)
- **Provider/runtime:** OpenAI Codex CLI v0.145.0 (`codex exec`), model `gpt-5.6-sol`, reasoning effort `ultra`, sandbox `read-only`, approval `never`, session id `019f8d5b-7a8e-7112-bbba-3fc188e6f53f`
- **Date:** 2026-07-22
- **Revision under review:** `llp/0140-phone-first-portability-over-convergence.principle.md` at commit `8c72f5ade94eda83a02c646bc437da13faae62df`, blob `17d230753dd138788b476c660b5a2a7e0997bdfa` (clean tree)
- **Redaction:** none — the CLI ran read-only against the local repository per explicit human invocation of `/llp-super-refine`
- **Method:** fresh non-interactive `codex exec` run with the LLP 0001 standard review questions and a required structure including an explicit READY / NOT READY verdict, instructed not to read `llp/reviews/`. The reviewer was not shown the round's other review.

### Verbatim review

**Identity verification — MATCH.** `HEAD` is `8c72f5ade94eda83a02c646bc437da13faae62df`; that commit’s target blob and the working-file blob are both `17d230753dd138788b476c660b5a2a7e0997bdfa`; `git status --porcelain=v1 --untracked-files=all` returned empty, so the tree is clean.

# 1. Overall assessment

The core direction is good: Expose should remain a phone-first product, preserve a portable product layer, and validate that portability independently of phone-specific external-display hardware. Native desktop execution is a sensible architecture witness before convergence.

The defensible principle is narrower than this draft, however:

> The phone is the near-term product; the shared product core remains portable across architectures and hardware capability sets; host and VM targets validate that property; physical desktop products and phone convergence require separate decisions and neither is assumed cheap.

The draft is not ready to become binding. Its comparative-cost argument materially understates both native desktop and convergence work; several claims about current code and cited LLPs are false; some guardrails prescribe mechanisms instead of durable outcomes; and its sequencing conflicts with Accepted LLPs 0137/0138.

Authority also matters here. LLP 0016 is Active, and LLPs 0137/0138 are Accepted. LLPs 0004, 0017, 0059, 0063, and 0099 are Draft working directions. The final Principle should distinguish those categories rather than describe every architectural aspiration as already established.

# 2. Strengths

- **The intended phone-first priority is correct.** The target’s §Summary makes the phone the product and rejects desktop work as a phone milestone gate ([LLP 0140:14–18](/Users/ccheever/projects/expose/llp/0140-phone-first-portability-over-convergence.principle.md:14)). That aligns with the credible-reference-phone priority in Active LLP 0016 ([LLP 0016:45–47](/Users/ccheever/projects/expose/llp/0016-key-decisions-log.decision.md:45)) and the bounded reset in Accepted LLP 0138 ([LLP 0138:24–42](/Users/ccheever/projects/expose/llp/0138-project-convergence-reset.plan.md:24)).

- **Portability-first is a sound risk-reduction sequence.** The target correctly identifies phone DisplayPort bring-up as device-specific risk (§Definitions, [LLP 0140:20–25](/Users/ccheever/projects/expose/llp/0140-phone-first-portability-over-convergence.principle.md:20)). LLP 0099 confirms that wired DP alt-mode depends on per-device USB PHY and kernel work ([LLP 0099:220–225](/Users/ccheever/projects/expose/llp/0099-phone-as-computer.research.md:220)). A mainline-friendly host can therefore validate shared product contracts without making that phone dependency a prerequisite.

- **The mainline destination and bounded phone bootstrap exception are accurately recognized.** The target’s §Why the architecture already permits this ([LLP 0140:27–31](/Users/ccheever/projects/expose/llp/0140-phone-first-portability-over-convergence.principle.md:27)) is consistent with Active LLP 0016’s mainline direction ([LLP 0016:121–129](/Users/ccheever/projects/expose/llp/0016-key-decisions-log.decision.md:121)) and Accepted LLP 0137’s distinction between a bootstrap substrate and a portable-native destination ([LLP 0137:190–204](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:190)).

- **There is a real portable implementation seed.** The Cargo workspace contains shared scene, input, semantics, headless, and window-backend crates ([Cargo.toml:5–15](/Users/ccheever/projects/expose/Cargo.toml:5)); Ubuntu CI runs the shared gate ([check.yml:10–33](/Users/ccheever/projects/expose/.github/workflows/check.yml:10)); and current scene code supports arbitrary, overlapping surfaces rather than only maximized phone apps ([scene/src/lib.rs:123–149](/Users/ccheever/projects/expose/product/scene/src/lib.rs:123)). The target is right to value this shared seam, although `backend-window` remains a stub.

- **The lifecycle API direction is strong.** Guardrail 3 preserves declared work and OS-granted budgets rather than ambient execution ([LLP 0140:45](/Users/ccheever/projects/expose/llp/0140-phone-first-portability-over-convergence.principle.md:45)). That matches Active LLP 0016’s budgeted, declared background modes and “apps declare what; OS decides when” rule ([LLP 0016:131–159](/Users/ccheever/projects/expose/llp/0016-key-decisions-log.decision.md:131)).

- **The anti-scope is mostly right.** §Non-goals rejects becoming a conventional Linux distribution, broad hardware support, binary translation, and an early Mac commitment ([LLP 0140:50–58](/Users/ccheever/projects/expose/llp/0140-phone-first-portability-over-convergence.principle.md:50)). That fits LLP 0004’s stack-control and targeted-hardware direction ([LLP 0004:40–48](/Users/ccheever/projects/expose/llp/0004-architecture-principles.principle.md:40)) and LLP 0099’s decision to treat Linux-app compatibility as a separate question ([LLP 0099:227–242](/Users/ccheever/projects/expose/llp/0099-phone-as-computer.research.md:227)).

- **One security and app identity model is the right invariant.** Guardrail 5 is correct that desktop Expose must not become an ambiently unsandboxed fork. This aligns with LLP 0004’s sandbox/default-deny principles ([LLP 0004:60–77](/Users/ccheever/projects/expose/llp/0004-architecture-principles.principle.md:60)). The problem is its proposed escape-hatch and update mechanisms, not the shared-security goal.

# 3. Concerns

## 3.1 Authority and sequencing conflict — material

The target says all scheduling stays on the phone lane, its Draft guardrails already bind, and a physical desktop plan may begin when “D6 ships” ([LLP 0140:16](/Users/ccheever/projects/expose/llp/0140-phone-first-portability-over-convergence.principle.md:16), [41](/Users/ccheever/projects/expose/llp/0140-phone-first-portability-over-convergence.principle.md:41), [62–64](/Users/ccheever/projects/expose/llp/0140-phone-first-portability-over-convergence.principle.md:62)).

All three formulations are problematic:

- Draft means “not yet settled guidance”; Principles normally move to Active before becoming current guidance ([LLP 0000:169–180](/Users/ccheever/projects/expose/llp/0000-linked-literate-programming.explainer.md:169)).
- Accepted LLP 0138 establishes two schedule-driving streams: N-CLEAR and the protected host product slice ([LLP 0138:252–263](/Users/ccheever/projects/expose/llp/0138-project-convergence-reset.plan.md:252)).
- D6 is not shipping. Accepted LLP 0137 says even native D6 is pre-Bar-A, excludes GPU, touch, Wi-Fi, telephony, and power, and leaves host execution as the default until a successor Decision ([LLP 0137:1356–1368](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:1356)). LLP 0138 explicitly says D6 does not create a supported consumer product ([LLP 0138:630–650](/Users/ccheever/projects/expose/llp/0138-project-convergence-reset.plan.md:630)).

**Resolution criterion:** While Draft, make the binding language conditional. Define phone-first as “no new desktop product or physical-hardware lane,” while expressly preserving LLP 0138’s host workstream. Replace the D6-success trigger with LLP 0138’s recorded terminal outcome plus the required Accepted product-channel/target Decision. A physical desktop product lane should require either the reference-phone bar or an explicit owner decision that changes priorities.

## 3.2 The comparative-cost and product argument is materially overstated — material

The draft says portability “needs only a boot image,” the host-window and desktop paths are “the same door,” and convergence later becomes “mostly free” or reduces to DP bring-up and dock ergonomics ([LLP 0140:25](/Users/ccheever/projects/expose/llp/0140-phone-first-portability-over-convergence.principle.md:25), [37](/Users/ccheever/projects/expose/llp/0140-phone-first-portability-over-convergence.principle.md:37), [64](/Users/ccheever/projects/expose/llp/0140-phone-first-portability-over-convergence.principle.md:64)).

A mainline-friendly device may still require firmware and enablement and has not thereby cleared any Expose support bar ([LLP 0137:198–204](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:198)). A native desktop port also needs boot/install/recovery, direct DRM/KMS and input/session integration, networking/audio, power, secure boot, updates, and qualification. The current window backend is explicitly an empty host-window stub ([backend-window/src/lib.rs:1–16](/Users/ccheever/projects/expose/product/backend-window/src/lib.rs:1)), while LLP 0138 says the host slice need not build a display server or kernel interface ([LLP 0138:470–495](/Users/ccheever/projects/expose/llp/0138-project-convergence-reset.plan.md:470)).

Convergence likewise retains multi-display, lifecycle-transition, audio-routing, state-continuity, thermal, resolution, and app-compatibility work after windowing exists ([LLP 0099:136–179](/Users/ccheever/projects/expose/llp/0099-phone-as-computer.research.md:136), [213–225](/Users/ccheever/projects/expose/llp/0099-phone-as-computer.research.md:213)). It also does not universally require wired DP: LLP 0099 names wireless display as a higher-latency alternative ([LLP 0099:73–80](/Users/ccheever/projects/expose/llp/0099-phone-as-computer.research.md:73)).

**Resolution criterion:** Recast portability-first as a validation order, not an already-justified desktop product priority. Distinguish headless harness, host-window harness, bootable VM, native desktop session, and supported desktop product. Replace “only,” “same door,” and “mostly free” with a bounded list of what is reused and what remains independently gated.

## 3.3 Existing compositor neutrality is claimed falsely, and guardrail 2 is overbroad — material

The draft states that no single-display assumption exists and then prohibits any code path from assuming one display ([LLP 0140:33–44](/Users/ccheever/projects/expose/llp/0140-phone-first-portability-over-convergence.principle.md:33)).

In fact:

- LLP 0007 defines one global scene graph for the “entire screen” and one display framebuffer ([LLP 0007:128–159](/Users/ccheever/projects/expose/llp/0007-unified-renderer-compositor.rfc.md:128)).
- LLP 0008 specifies final composition “to screen” ([LLP 0008:77–88](/Users/ccheever/projects/expose/llp/0008-compositor-native-motion.rfc.md:77)).
- `RenderBackend::render` renders one `Scene` to one `Frame` with no output identity ([backend.rs:35–43](/Users/ccheever/projects/expose/product/scene/src/backend.rs:35)).
- Surfaces and input use one screen-coordinate space ([scene/src/lib.rs:123–135](/Users/ccheever/projects/expose/product/scene/src/lib.rs:123), [input/src/lib.rs:43–49](/Users/ccheever/projects/expose/product/input/src/lib.rs:43)).

“Never a separate shell” is also unnecessarily prescriptive. A taskbar and phone launcher may reasonably be different shell surfaces or policy modules while sharing one compositor core, app identity, session state, and security model.

The draft additionally misses a current phone-specific assumption: Expose’s text policy targets 400+ PPI displays and makes grayscale antialiasing a system-wide default ([LLP 0006:13–41](/Users/ccheever/projects/expose/llp/0006-fonts-and-text-rendering.rfc.md:13)). Generic PC monitors invalidate that premise.

**Resolution criterion:** Treat multi-output as a new requirement. Scope the guardrail to shared production/session contracts, not literally every renderer or test. Define output identity, topology/hotplug, coordinate transforms, scale/DPI, refresh/color properties, and surface assignment. Require one- and two-output fixtures before claiming support. Require one compositor/platform contract while permitting form-factor-specific shell and window-policy components.

## 3.4 App and ISA neutrality are overclaimed; the packaging and resize contracts are missing — material

§Why says the app layer is ISA- and form-factor-neutral “by construction,” while guardrail 1 treats multi-architecture packaging as nearly free ([LLP 0140:32](/Users/ccheever/projects/expose/llp/0140-phone-first-portability-over-convergence.principle.md:32), [43](/Users/ccheever/projects/expose/llp/0140-phone-first-portability-over-convergence.principle.md:43)).

The repository says otherwise:

- Expose supports native binaries and native modules, including current ARM/ARM64-oriented paths ([LLP 0002:150–185](/Users/ccheever/projects/expose/llp/0002-expose-os-architecture.rfc.md:150)).
- Compiled Hermes bytecode is a derived artifact keyed by CPU architecture and device/runtime state, not a portable install object ([LLP 0032:150–164](/Users/ccheever/projects/expose/llp/0032-derived-artifact-cache-and-aot-preparation.rfc.md:150), [LLP 0067:319–325](/Users/ccheever/projects/expose/llp/0067-system-wide-package-cache.rfc.md:319)).
- `.xpk` has not settled native ABI metadata; it remains an open question ([LLP 0009:337–345](/Users/ccheever/projects/expose/llp/0009-signed-content-addressed-app-bundles.rfc.md:337)).
- LLP 0099 calls Flexbox a favorable baseline but acknowledges hardcoded dimensions, phone navigation, and long-tail third-party compatibility ([LLP 0099:53–57](/Users/ccheever/projects/expose/llp/0099-phone-as-computer.research.md:53), [220–225](/Users/ccheever/projects/expose/llp/0099-phone-as-computer.research.md:220)).
- Full Chromium is a committed direction, not something currently shipping everywhere ([LLP 0016:77–83](/Users/ccheever/projects/expose/llp/0016-key-decisions-log.decision.md:77)).

**Resolution criterion:** Describe JS source and responsive layout primitives as portability leverage, not automatic neutrality. Define architecture-discriminated signed package objects/entrypoints and ABI selection. Add an app/window contract covering dynamic container size, scale/safe areas, min/preferred sizes, resize, multi-instance behavior, input capabilities, and a compatibility frame for phone-only apps. Add x86_64 and AArch64 build checks before calling the invariant maintained.

## 3.5 The input and runtime-context claims misstate current code and LLP 0063 — material

The target says `Key` and `PointerPhase` already cover mouse and touch ([LLP 0140:34](/Users/ccheever/projects/expose/llp/0140-phone-first-portability-over-convergence.principle.md:34)). The code explicitly says touch is “later” and contains only `Down`, `Moved`, `Up`, `x`, and `y` ([input/src/lib.rs:35–49](/Users/ccheever/projects/expose/product/input/src/lib.rs:35)). It has no pointer source, contact ID, buttons, hover, wheel, cancel, pressure, or multitouch. LLP 0099’s actual guardrail is to cleanly separate touch from mouse/keyboard ([LLP 0099:257–261](/Users/ccheever/projects/expose/llp/0099-phone-as-computer.research.md:257)).

Guardrail 6 then attributes touch-versus-pointer and battery-versus-plugged context to LLP 0063. LLP 0063 defines the activity states `Active`, `Animating`, `Attentive`, and `Dormant`; it explicitly describes that signal as a coarse power hint, not a general capability or form-factor authority ([LLP 0063:58–73](/Users/ccheever/projects/expose/llp/0063-adaptive-driver-architecture.rfc.md:58)).

The absolute compile-time ban is also too broad. Device kernels, firmware packages, compatibility islands, and backend inclusion legitimately vary at build time.

**Resolution criterion:** Call the current input API a single-pointer scaffold. Preserve modality-specific information in a richer event model and test simultaneous touch, mouse, keyboard, hover, wheel, buttons, and multitouch. Model activity, input capabilities/current modality, output topology/posture, power source, and thermal state as independent runtime facts with named owners. Scope the compile-time prohibition to app-visible product semantics above the device/backend boundary.

## 3.6 LLP 0059 does not yet justify “mostly null backends” or universal absence traits — material

The target says LLP 0059’s `device.toml` and Rust traits naturally describe a laptop or mini-PC and that a desktop package is “mostly null backends” ([LLP 0140:35](/Users/ccheever/projects/expose/llp/0140-phone-first-portability-over-convergence.principle.md:35)). Those are planned constructs, not implemented architecture. LLP 0059 sketches five phone-varying traits—modem, camera, keystore, haptics, and audio routing—and says they do not need implementations yet ([LLP 0059:248–284](/Users/ccheever/projects/expose/llp/0059-broad-device-support-strategy.plan.md:248)).

That list omits desktop-critical output/seat/input, boot/install, storage, networking, lid/battery/AC, brightness, suspend, thermal, and update integration. Requiring a speculative trait and null implementation for every future service is not necessarily cheap and can conflict with LLP 0004’s preference for measured, direct paths.

“Apps must degrade gracefully” is also too universal. A navigation app may reasonably declare GPS as required; absence should be coherent and inspectable, not force every app into a meaningful GPS-free mode.

**Resolution criterion:** Describe LLP 0059 as an intended seam. Inventory the required phone/laptop/desktop/VM services before claiming desktop completeness. Require absence semantics only at stable service/capability boundaries, allow manifests to distinguish required from optional capabilities, and do not introduce speculative abstractions solely for hypothetical desktop support.

## 3.7 Lifecycle guardrail 3 needs an authoritative definition — material

The declared-work invariant is good, but saying suspension is only a phone-on-battery policy is broader than Active LLP 0016, which currently makes suspension the default and varies declared-work budgets with battery and charging state ([LLP 0016:131–159](/Users/ccheever/projects/expose/llp/0016-key-decisions-log.decision.md:131)).

The unresolved distinction is whether “permissive desktop” means:

1. visible windows are foreground and declared background work gets larger budgets; or
2. minimized and non-visible apps receive ambient CPU, timers, and network access.

The first refines LLP 0016. The second substantively amends it and risks teaching developers patterns that fail on phones. LLP 0099 itself identifies this as the hardest convergence lifecycle question and proposes ambient minimized execution ([LLP 0099:136–149](/Users/ccheever/projects/expose/llp/0099-phone-as-computer.research.md:136)).

**Resolution criterion:** State that visible windows are foreground; non-visible apps remain suspended unless covered by a declared execution class; and power context changes budgets, not entitlement. Define explicit, user-visible execution classes for terminal jobs, servers, downloads, and similar desktop expectations. If ambient minimized execution is intended, acknowledge and reconcile the amendment to LLP 0016.

## 3.8 The security/update guardrail conflicts with Active authority and overprescribes mechanism — material

“One explicit dev-mode escape hatch” collapses distinct trust paths. Active LLP 0016 permits raw binaries through terminal, developer, and expert paths; permits self-signed apps as ordinary open distribution; and reserves developer mode for persistent development workflows ([LLP 0016:117–119](/Users/ccheever/projects/expose/llp/0016-key-decisions-log.decision.md:117), [252–270](/Users/ccheever/projects/expose/llp/0016-key-decisions-log.decision.md:252)). LLP 0045 similarly distinguishes normal openness, per-action expert overrides, and persistent developer mode ([LLP 0045:10–20](/Users/ccheever/projects/expose/llp/0045-developer-mode-and-expert-overrides.rfc.md:10)).

“A/B everywhere” turns one proposed phone topology into a universal Principle. LLP 0068 is Draft and explicitly retains classical A/B, Virtual A/B, and filesystem snapshots as different points in the design space ([LLP 0068:13–25](/Users/ccheever/projects/expose/llp/0068-ota-system-updates.rfc.md:13), [98–112](/Users/ccheever/projects/expose/llp/0068-ota-system-updates.rfc.md:98)). It also separates ordinary developer mode from bootloader/recovery authority ([LLP 0068:636–644](/Users/ccheever/projects/expose/llp/0068-ota-system-updates.rfc.md:636)).

**Resolution criterion:** Bind semantic outcomes: sandboxed app identity, capability enforcement, signed atomic activation, rollback/recovery, and honest degraded-assurance modes. Preserve normal openness, per-action expert override, narrow developer mode, and separate recovery/unlocked-boot flows. Allow the update topology to vary by boot and storage substrate.

## 3.9 “Cheap now” and “no added work” are unsupported; the Principle lacks a cost rule — material

The operative rationale is that every guardrail is cheap and adds no LLP 0138 work ([LLP 0140:18](/Users/ccheever/projects/expose/llp/0140-phone-first-portability-over-convergence.principle.md:18), [39–48](/Users/ccheever/projects/expose/llp/0140-phone-first-portability-over-convergence.principle.md:39), [58](/Users/ccheever/projects/expose/llp/0140-phone-first-portability-over-convergence.principle.md:58)). Yet multi-architecture packaging, output topology, full input modeling, absent-capability SDK behavior, lifecycle amendments, and universal update behavior are all unresolved work.

This matters because LLP 0004 favors tight integration and direct, measured fast paths when abstractions carry latency or complexity ([LLP 0004:28–48](/Users/ccheever/projects/expose/llp/0004-architecture-principles.principle.md:28)). A portability Principle needs a rule for when generality loses to phone performance, security, or schedule.

The §Sequencing details—implementing a backend, choosing hardware classes, and creating a VM image—are also Plan/Decision material rather than timeless “always/never” guidance under LLP 0000’s taxonomy ([LLP 0000:155–167](/Users/ccheever/projects/expose/llp/0000-linked-literate-programming.explainer.md:155)).

**Resolution criterion:** For each guardrail, distinguish what binds now, its current evidence, its cheap verification gate, and deferred implementation. Establish a capped portability budget and a recorded, expiring exception process when a generalization harms phone latency, power, security, binary size, or the dated milestone. Move concrete sequencing and hardware acquisition to the governing Plan/Decision.

# 4. Suggestions

- Use a three-witness portability ladder:

  1. host-process backend for fast deterministic fixtures;
  2. bootable QEMU/virtio images on x86_64 and ARM64 as the OS-level portability witness;
  3. physical PC/laptop only after an Accepted product/target Decision.

- Consider renaming the Principle to **“Phone Product, Portable Core, Convergence Later”** or **“Phone Product, Portable Core, Convergence-Neutral.”** This better separates architectural portability from authorization of a desktop SKU.

- Define a multi-axis `PlatformCapabilities` snapshot—outputs, input capabilities, power source, thermal state, posture, density—and derive a `PresentationProfile` from it. Avoid a single `phone | tablet | desktop` enum becoming the next baked-in assumption.

- Add an accessibility guardrail: no essential operation may depend exclusively on touch, hover, pointer precision, or a physical keyboard; semantic actions remain the common contract across presentation modes.

- Add compile-only AArch64 product checks alongside existing x86 Ubuntu CI. Current CI proves the host architecture, not both sides of guardrail 1.

- Add LLPs 0016, 0068, and 0138 to `Related`; also include 0007/0008 where compositor claims remain. Describe Draft versus Active/Accepted dependencies accurately.

- Replace “x86 app emulation” with “cross-ISA binary translation,” and replace the Mac “tier-3” label with “experimental/best-effort” to avoid collision with existing numeric substrate and support-tier terminology.

- Repair the separate current-state drift: `docs/current-state.md` still says no Rust code exists ([current-state.md:60–69](/Users/ccheever/projects/expose/docs/current-state.md:60)), despite the landed workspace and CI.

# 5. Open questions

1. Is desktop intended as a customer-facing product, a development target, or only an architecture witness?
2. What exactly must “one OS” share: source, kernel, image, APIs, app identity, compositor core, session state, shell, or all of these?
3. Which portability checks may gate `main` during the phone-first period, and what effort/performance budget do they receive?
4. Which Accepted post-reset Decision authorizes physical non-phone hardware, and should bare D6 ever be sufficient?
5. What are the normative app contracts for resize, minimum size, multi-instance behavior, dynamic container metrics, and phone-only compatibility?
6. Which capabilities may apps require outright, versus which must have a graceful absence path?
7. What are the owners and arbitration rules for activity, input modality, output topology, power, posture, and thermal context?
8. What execution rights do visible, occluded, minimized, terminal, and server workloads receive in each power context?
9. Which semantic update and recovery guarantees must remain constant when A/B, Virtual A/B, snapshots, or other mechanisms differ?
10. What user/customer evidence—not just engineering ease—would justify ranking a native desktop product ahead of docked-phone convergence?

# 6. Readiness verdict

**NOT READY**

The central idea is worth retaining, but unresolved material authority, factual, feasibility, cost, lifecycle, security, packaging, and output-model concerns remain. The document should be revised around the narrower “phone product, portable core” principle before it becomes Active.


### Orchestrator verification notes (round 1)

Spot-checked the review's decisive factual claims against the tree at `8c72f5a`; all verified: LLP 0007:128-140 diagrams a single "Global scene graph (entire screen)" flowing to one "Display framebuffer → Screen"; `product/scene/src/backend.rs:35-43` renders one `Scene` to one `Frame` with no output identity; LLP 0006 targets "high-DPI mobile screens" with grayscale antialiasing; LLP 0032:150-158 keys derived artifacts by device model/class; LLP 0009:345 leaves native ABI metadata an open question; LLP 0016:117-119 and :252-270 define terminal/developer/expert raw-binary paths and the three-way trust separation; LLP 0063:58-63 calls the interaction-mode signal "intentionally coarse" power policy input; LLP 0068:13-25 retains classical A/B, Virtual A/B, and snapshots as tracked alternatives; `docs/current-state.md:60-66` still said "no Rust code yet" (drift; fixed alongside revision 2); LLP 0137:1356-1362 scopes D6 as pre-Bar-A excluding GPU/touch/Wi-Fi/telephony/power. Verdict recorded: **NOT READY** (nine material concerns, §3.1–3.9). Disposition: all nine addressed in revision 2 of the document; the rename suggestion was adopted in substance (the narrower principle statement now leads the Summary) but the document number/slug was kept to avoid reference churn.

## Round 2 — 2026-07-22

- **Family:** OpenAI (Codex)
- **Provider/runtime:** OpenAI Codex CLI v0.145.0 (`codex exec`), model `gpt-5.6-sol`, reasoning effort `ultra`, sandbox `read-only`, approval `never`, session id `019f8d6e-9fdc-7511-9eb9-5f5d2c5672c1`
- **Date:** 2026-07-22
- **Revision under review:** `llp/0140-phone-first-portability-over-convergence.principle.md` at commit `6785df966f530a3d5e3f3d33fe70f6e9bf05ce5a`, blob `a4526975d60cdb0622c396c555cc22b2ca23cda4` (clean tree; revision 2)
- **Redaction:** none — the CLI ran read-only against the local repository per explicit human invocation of `/llp-super-refine`
- **Method:** as round 1, with an added note that the target is revision 2 and prior external reviews must not be reconstructed.

### Verbatim review

**Revision identity — VERIFIED.** `HEAD` and the requested commit are both `6785df966f530a3d5e3f3d33fe70f6e9bf05ce5a`; `HEAD:path` and `commit:path` both resolve to blob `a4526975d60cdb0622c396c555cc22b2ca23cda4`; `git status --short` returned no entries, confirming a clean tree. No material under `llp/reviews/` was consulted.

## 1. Overall assessment

The core idea is good: Expose should remain unequivocally phone-first while preventing the shared product layer from becoming accidentally phone-only. That direction follows directly from the Accepted reset and its host/phone portability contract. Treating native portability as the architectural priority over docked-phone convergence is also sensible.

The document is not ready to become Active, however. As a Principle, it should bind durable values and narrow guardrails. Instead, it also settles an inadequately supported product sequence—physical PC before any convergence—and mandates specific architecture such as “one session.” Several “cheap now” guardrails are broader than their enforcement or the current reset scope can sustain. LLP’s own taxonomy distinguishes Principles from Decisions and normative Specs on exactly this basis ([LLP 0000](/Users/ccheever/projects/expose/llp/0000-linked-literate-programming.explainer.md:155)).

I found no unavoidable conflict with Active LLP 0016 or Accepted LLPs 0137/0138 in the core thesis. The unresolved problems are in the operative details and factual justification.

## 2. Strengths

- **Phone-first scope is clear and authority-aware.** The Summary and first commitment explicitly preserve the two LLP 0138 lanes and add no hardware target or schedule milestone ([target §Summary](/Users/ccheever/projects/expose/llp/0140-phone-first-portability-over-convergence.principle.md:15), [target commitments](/Users/ccheever/projects/expose/llp/0140-phone-first-portability-over-convergence.principle.md:19)). That matches LLP 0138’s two-workstream limit and paused-work rules ([LLP 0138](/Users/ccheever/projects/expose/llp/0138-project-convergence-reset.plan.md:252)). The document also correctly identifies its Draft dependencies and its own nonbinding Draft status.

- **The portable product/backend boundary is the right foundation.** The target’s argument that host development and future hardware portability are the same architectural seam ([target §Why the architecture already permits this](/Users/ccheever/projects/expose/llp/0140-phone-first-portability-over-convergence.principle.md:38)) is strongly supported by Accepted LLP 0137’s requirement that product development remain substrate-independent ([LLP 0137](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:1037)) and LLP 0138’s requirement that phone and host backends implement common product interfaces and fixtures ([LLP 0138 portability contract](/Users/ccheever/projects/expose/llp/0138-project-convergence-reset.plan.md:513)).

- **The app-portability discussion avoids claiming automatic neutrality.** The target distinguishes portable source from architecture-keyed derived artifacts and explicitly registers unresolved native-module/package ABI work ([target app layer](/Users/ccheever/projects/expose/llp/0140-phone-first-portability-over-convergence.principle.md:39)). LLP 0032 does indeed require CPU architecture, device class, OS build, and graphics-stack identity in relevant artifact keys ([LLP 0032](/Users/ccheever/projects/expose/llp/0032-derived-artifact-cache-and-aot-preparation.rfc.md:150)).

- **The document is candid about several present limitations.** Its observations that `RenderBackend` lacks output identity, input is only a single-pointer scaffold, and `backend-window` is merely a seed are substantially correct ([target compositor/input discussion](/Users/ccheever/projects/expose/llp/0140-phone-first-portability-over-convergence.principle.md:40), [render interface](/Users/ccheever/projects/expose/product/scene/src/backend.rs:35), [input scaffold](/Users/ccheever/projects/expose/product/input/src/lib.rs:10), [window stub](/Users/ccheever/projects/expose/product/backend-window/src/lib.rs:1)).

- **Common security and application identity are appropriate invariants.** Preventing a desktop form factor from silently becoming an ambiently unsandboxed edition of Expose is consistent with LLP 0004’s secure-by-default/open-by-choice principle ([target G5](/Users/ccheever/projects/expose/llp/0140-phone-first-portability-over-convergence.principle.md:53), [LLP 0004](/Users/ccheever/projects/expose/llp/0004-architecture-principles.principle.md:60)). The distinction between shared semantics and form-factor-specific mechanisms is useful.

- **The witness-ladder idea is strong.** Requiring a future Accepted Decision, named owner, first user, and support tier before a physical desktop becomes a product prevents architecture demonstrations from turning into accidental commitments ([target witness ladder](/Users/ccheever/projects/expose/llp/0140-phone-first-portability-over-convergence.principle.md:83)). The warning that D6 remains pre-Bar-A accurately reflects LLP 0137 ([LLP 0137 D6 outcome](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:1356)).

## 3. Concerns

### 3.1 Physical PC before all convergence is not yet justified — material

The argument supports portable core work before expensive wired convergence, but the document makes a stronger decision: all convergence follows physical-PC qualification ([target commitments](/Users/ccheever/projects/expose/llp/0140-phone-first-portability-over-convergence.principle.md:22), [target ladder](/Users/ccheever/projects/expose/llp/0140-phone-first-portability-over-convergence.principle.md:89)). It simultaneously admits that neither route has been priced and that the first desktop user and product hypothesis are unknown ([target rationale](/Users/ccheever/projects/expose/llp/0140-phone-first-portability-over-convergence.principle.md:32), [target open question 1](/Users/ccheever/projects/expose/llp/0140-phone-first-portability-over-convergence.principle.md:107)).

LLP 0099 establishes that wired DP-alt-mode is device-specific and difficult, but it also identifies wireless display as a way to avoid that blocker at a latency cost ([LLP 0099](/Users/ccheever/projects/expose/llp/0099-phone-as-computer.research.md:220)). A bounded wireless convergence witness might be cheaper or more valuable than full PC boot/install/recovery/audio/power/update qualification.

**Resolution criterion:** Narrow the Principle to “phone first, portable core before convergence-specific hardware investment.” Leave physical-PC-versus-convergence ordering to a future Accepted Decision comparing user value, hardware readiness, driver/support cost, schedule, and maintenance. Native desktop can remain the first supported desktop product without forbidding an earlier bounded convergence experiment.

### 3.2 G2 contradicts the present interface and the “no added work” claim — material

G2 forbids every new code path from assuming one output, while output-model work and fixtures are deferred and the document says no guardrail gates phone work ([target G2](/Users/ccheever/projects/expose/llp/0140-phone-first-portability-over-convergence.principle.md:50), [target enforcement](/Users/ccheever/projects/expose/llp/0140-phone-first-portability-over-convergence.principle.md:61), [target deferred work](/Users/ccheever/projects/expose/llp/0140-phone-first-portability-over-convergence.principle.md:95)).

Today `RenderBackend::render` accepts one scene, width, and height and returns one CPU RGBA frame with no output identity ([backend contract](/Users/ccheever/projects/expose/product/scene/src/backend.rs:10)). `backend-window` is required by LLP 0138 but is still a stub committed to that interface ([window stub](/Users/ccheever/projects/expose/product/backend-window/src/lib.rs:1), [LLP 0138 Workstream C](/Users/ccheever/projects/expose/llp/0138-project-convergence-reset.plan.md:475)). Implementing it as currently specified necessarily remains single-output unless the reset absorbs new output-model work.

The owned `Vec<u8>` frame also looks like a deterministic headless-test abstraction, not a settled GPU/DRM presentation seam. The target should not treat it as proof that the eventual hardware renderer/presenter boundary is established.

**Resolution criterion:** Before activation, either introduce a minimal output-aware renderer/presenter seam or explicitly grandfather current one-output host and phone implementations. Narrow the immediate invariant to: stable product contracts must not promise that exactly one output exists. State whether `RenderBackend` is disposable/test-only and assign the full output model to a future Plan.

### 3.3 G1/G6 enforcement is broader than the boundary it claims to protect — material

The scope excludes target-specific backends and permits build-time component selection, but enforcement proposes cross-compiling the entire workspace and banning `cfg(target_arch)` throughout `product/` ([target scope and G6](/Users/ccheever/projects/expose/llp/0140-phone-first-portability-over-convergence.principle.md:47), [target G1 enforcement](/Users/ccheever/projects/expose/llp/0140-phone-first-portability-over-convergence.principle.md:61)). The workspace includes host and backend crates that may legitimately be target-specific ([Cargo workspace](/Users/ccheever/projects/expose/Cargo.toml:5)).

Semantic portability does not require the absence of ISA-specialized implementation. SIMD, atomics, ABI shims, JIT integration, and measured leaf fast paths can appropriately use target conditionals behind a portable interface. A blanket prohibition conflicts with LLP 0004’s measured-direct-path principle ([LLP 0004](/Users/ccheever/projects/expose/llp/0004-architecture-principles.principle.md:15)) and invites developers to hide specialization in dependencies rather than govern it honestly.

The proposed CI command is also incomplete: current CI installs stable Rust but does not install `aarch64-unknown-linux-gnu` ([CI workflow](/Users/ccheever/projects/expose/.github/workflows/check.yml:26)).

**Resolution criterion:** Define a named portable-core package set compiled for ARM64 and x86_64. Build target-specific backends only on supported targets. Forbid architecture-dependent product semantics and leakage through shared APIs, while allowing reviewed, measured leaf specialization with a portable fallback and common tests. Specify target installation, pinned toolchain behavior, and `--locked`.

### 3.4 “One session” and the form-factor-state rule are under-argued — material

G2 mandates one session and labels a separate desktop environment categorically wrong, while Open Question 2 says the session-sharing boundary remains unwritten ([target G2](/Users/ccheever/projects/expose/llp/0140-phone-first-portability-over-convergence.principle.md:50), [target OQ2](/Users/ccheever/projects/expose/llp/0140-phone-first-portability-over-convergence.principle.md:108)). One product, compositor architecture, app identity, and security contract do not require one live session instance. Multiple conforming instances could provide crash isolation, recovery, remote/headless use, or later seat separation without creating a second OS.

G6 also bans a `phone|desktop`-style enum while G2 requires mode-specific presentation. Hardware facts alone cannot determine intent: an external display may mirror or extend, a docked phone may remain touch-first, and a convertible or kiosk may need explicit user policy. LLP 0099’s coarse desktop flag is not a good final model, but it illustrates the missing state ([LLP 0099 app context](/Users/ccheever/projects/expose/llp/0099-phone-as-computer.research.md:116)).

**Resolution criterion:** Bind one session/application/security contract, not necessarily one session instance. Permit a derived, runtime, user-overridable `PresentationPolicy` based on independent facts and intent, while continuing to prohibit compile-time device identity and app code treating a hardware class as authority. Leave session topology to a Decision unless one instance is justified by concrete continuity, security, and performance evidence.

### 3.5 G3 cannot yet claim to refine LLP 0016 without amending it — material

“Visible windows are foreground” is undefined for partial occlusion, hidden workspaces, disconnected outputs, picture-in-picture, zero-sized/off-screen windows, lock screens, and malicious keepalive windows ([target G3](/Users/ccheever/projects/expose/llp/0140-phone-first-portability-over-convergence.principle.md:51)). It also mixes window visibility with process execution entitlement when an app may own several windows.

Active LLP 0016 defines background execution through OS-enforced suspension, declared modes, budgets, indicators, and thermal override—not visibility alone ([LLP 0016](/Users/ccheever/projects/expose/llp/0016-key-decisions-log.decision.md:131)). Draft LLP 0099 proposes continuously running minimized desktop apps, which G3 rejects, but the target does not explicitly supersede that guidance ([LLP 0099 lifecycle](/Users/ccheever/projects/expose/llp/0099-phone-as-computer.research.md:136)).

**Resolution criterion:** Define the lifecycle unit and a state table covering visible, occluded, minimized, workspace-hidden, remotely presented, and output-disconnected windows. Treat visibility as one scheduling signal, not an entitlement by itself; retain declared execution classes, OS budgets, and thermal override. Explicitly state that G3 supersedes LLP 0099’s minimized-app proposal, or acknowledge any required amendment to LLP 0016.

### 3.6 Two load-bearing cheap-now guardrails are missing — material

The target defers the app/window contract even though it recognizes resize and dynamic container metrics as real work ([target app discussion](/Users/ccheever/projects/expose/llp/0140-phone-first-portability-over-convergence.principle.md:39), [target deferred work](/Users/ccheever/projects/expose/llp/0140-phone-first-portability-over-convergence.principle.md:95)). LLP 0099 identifies dynamic per-container size rather than startup-time global screen size as specifically cheap now and expensive to retrofit ([LLP 0099 recommendation](/Users/ccheever/projects/expose/llp/0099-phone-as-computer.research.md:253)). G2’s ban on maximized-only surfaces does not constrain the app-facing API.

Likewise, G1 covers CPU ISA but omits GPU portability. LLP 0059 explicitly calls “Vulkan 1.1 core, no Adreno-specific extensions” its highest-priority cheap-now rule ([LLP 0059](/Users/ccheever/projects/expose/llp/0059-broad-device-support-strategy.plan.md:474)).

**Resolution criterion:** Add narrow invariants now:

- Apps receive runtime per-window size, density, and resize changes rather than an immutable global screen size.
- Required rendering behavior has a documented portable baseline; vendor optimizations are capability-negotiated fast paths with a conforming fallback.

These are API-shape constraints, not authorization to implement desktop UX or multi-output support during the reset.

### 3.7 Conformance and exception governance are too weak for binding guardrails — material

For G3 and G5, merely requiring later designs to cite this Principle proves traceability, not conformance ([target enforcement](/Users/ccheever/projects/expose/llp/0140-phone-first-portability-over-convergence.principle.md:63)). The cost rule allows exceptions but requires only that they be explicit and dated ([target cost rule](/Users/ccheever/projects/expose/llp/0140-phone-first-portability-over-convergence.principle.md:70)). It does not name an approving authority, affected code, evidence threshold, owner, expiry, or retirement test.

Accepted LLP 0138 has a substantially stronger exception pattern: owner, finite budget, proof signal, disproof signal, and the required outcome advanced ([LLP 0138](/Users/ccheever/projects/expose/llp/0138-project-convergence-reset.plan.md:278)).

**Resolution criterion:** Define an exception record containing guardrail, scope, measured phone harm, approving owner, date, expiry/revisit trigger, and retirement test. Give review-enforced guardrails actual decision questions and required evidence rather than a citation requirement.

### 3.8 G4 conflates hardware support, runtime availability, and distribution policy — material

A capability is not simply present or absent. It may be supported but unplugged, permission-denied, temporarily unavailable, policy-disabled, failed, or supplied through an accessory. Required-versus-optional at whole-app granularity may also be too coarse.

“Required-capability apps are simply not offered” ([target G4](/Users/ccheever/projects/expose/llp/0140-phone-first-portability-over-convergence.principle.md:52)) pre-decides behavior that Open Question 6 then calls unresolved ([target OQ6](/Users/ccheever/projects/expose/llp/0140-phone-first-portability-over-convergence.principle.md:112)). “Not offered” is also ambiguous beside LLP 0004’s commitment that users can install apps from anywhere ([LLP 0004](/Users/ccheever/projects/expose/llp/0004-architecture-principles.principle.md:60)).

**Resolution criterion:** Distinguish stable hardware support from current availability and define change notification. Separately decide store discovery/filtering, direct installation, launch blocking, and feature-limited operation. State whether capability requirements attach to a package, entry point, or optional feature.

### 3.9 The feasibility and maintenance evidence is overstated — material

The Summary says host and VM targets validate portability continuously, but no VM target exists and rung 3 explicitly defers it ([target Summary](/Users/ccheever/projects/expose/llp/0140-phone-first-portability-over-convergence.principle.md:15), [target rung 3](/Users/ccheever/projects/expose/llp/0140-phone-first-portability-over-convergence.principle.md:89)). Dual-ISA VM images require boot, rootfs, firmware, update/image tooling, emulator CI, and ongoing qualification. They avoid dedicated hardware; “near-zero maintenance” is unsupported.

The claim that LLP 0059’s seam describes laptops and VMs “as naturally as a phone” is also inaccurate. Its package structure, manifest, and traits are phone-shaped—DT overlays, panel cutouts, modem, camera, haptics, firmware, and UCM—with no boot/UEFI, seat/output, lid/AC, or multi-display model ([LLP 0059 package](/Users/ccheever/projects/expose/llp/0059-broad-device-support-strategy.plan.md:214), [LLP 0059 traits](/Users/ccheever/projects/expose/llp/0059-broad-device-support-strategy.plan.md:274)).

Finally, applying LLP 0059’s `0.1–0.2 FTE` Supported-phone estimate to PCs is not evidence of PC cost. That estimate derives from a phone activity set containing modem, carrier, compat-container, and feel work ([LLP 0059 cost model](/Users/ccheever/projects/expose/llp/0059-broad-device-support-strategy.plan.md:339)). Even a mainline-friendly target may still require firmware and device enablement ([LLP 0137](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:198)).

**Resolution criterion:** Say host CI validates portability now and VMs become continuous witnesses only after a Plan creates them. Describe VM and PC costs as hypotheses. Require the rung-4 Decision to provide a desktop-specific bill of materials, driver/firmware evidence, qualification matrix, install/update/recovery scope, and maintenance estimate. Call LLP 0059 a phone-oriented candidate seam rather than an already-general design.

### 3.10 Several factual statements need narrower wording — minor

- Current scene geometry is independently positioned, overlapping **rectangular** surfaces, not arbitrary geometry; rotation and skew remain deferred ([scene model](/Users/ccheever/projects/expose/product/scene/src/lib.rs:23)).
- Input evolution is not merely additive vocabulary. The router has no pointer identity, capture, cancel, source, buttons, axes, modifiers, physical/logical key split, repeat, or IME composition, and it re-hit-tests each event ([input router](/Users/ccheever/projects/expose/product/input/src/lib.rs:35)).
- G5 says LLP 0068 keeps update topology open, but LLP 0068 selects classical A/B for v1 while preserving later migration options ([LLP 0068](/Users/ccheever/projects/expose/llp/0068-ota-system-updates.rfc.md:25)).

**Resolution criterion:** Correct those claims: label the scene and input APIs as limited, evolving scaffolds, and state that update semantics should survive future topology changes even though Draft LLP 0068 currently chooses classical A/B for v1.

## 4. Suggestions

- Rename the durable Principle to **“Phone First, Portable Core.”** Put the physical-PC-versus-convergence ordering in a future Decision.
- Model outputs as views or viewports over a scene, not as a scalar `surface → output` assignment. Windows may straddle differently scaled outputs, be mirrored, or appear on virtual/capture outputs; output membership is naturally zero-to-many.
- Build portability fixtures from capability vectors rather than device labels: one/two outputs, high/low/fractional density, touch present/absent, pointer present/absent, battery present/absent, and hotplug transitions.
- Add pointer/device identity, capture/cancel, and coordinate provenance to the cheap-now input seam. Keep modality-specific raw events while sharing routing and semantic-action contracts.
- Define “essential operation” through a semantic-action inventory. Touch and keyboard+pointer are useful baselines, but accessibility should also anticipate screen readers, switch control, voice, and agent operation.
- Once an ARM runtime witness exists, run golden and semantic tests there. Cross-compilation catches dependency and conditional-compilation failures, not runtime or numeric divergence.
- When this Principle becomes Active, reconcile dependent Drafts. LLP 0090 still presents docked-phone desktop mode as Studio’s power mode, and LLP 0099 still contains the desktop-context flag and relaxed minimized lifecycle. Add LLP 0039 to `Related`, since it is load-bearing in the mainline rationale.

## 5. Open questions

1. What evidence could justify convergence before physical-PC qualification, and is the Principle intended to forbid even a bounded wireless witness?
2. Which Cargo packages constitute the portable product core, and who owns that list?
3. Which ISA-specific optimizations are permitted, and what fallback and measurement evidence must accompany them?
4. Is the current `RenderBackend` a test-only interface or the intended presentation contract? What output, seat, and input identities must stabilize before the host-window and phone backends grow?
5. Does “one session” mean one contract, process, seat, instance, or login?
6. What component owns presentation policy, how does user intent enter it, and how are topology/modality/power/posture transitions arbitrated?
7. What counts as visible for lifecycle purposes, and how do terminal jobs, servers, compilation, and downloads map to declared execution classes?
8. How are supported, temporarily unavailable, permission-denied, failed, and hot-plugged capabilities represented?
9. What portable GPU baseline and dynamic app-container contract bind now?
10. Who approves portability exceptions, and what automatically returns each exception to the decision agenda?
11. What desktop-specific evidence and first user would justify rung 4?
12. Is activation intended during the LLP 0138 reset window, or only after its terminal outcome?

## 6. Readiness verdict

**NOT READY**

The phone-first and portable-core direction should advance, but the document should not become binding until the unsupported PC-before-convergence ordering, G2/current-interface contradiction, enforcement scope, session and lifecycle semantics, missing cheap-now API guardrails, capability policy, and unsupported cost claims are resolved.

### Orchestrator verification notes (round 2)

Spot-checked decisive claims at `6785df9`: `.github/workflows/check.yml` installs no aarch64 target (3.3's CI-incompleteness point correct); `product/scene/src/lib.rs:23` defines axis-aligned rectangles ("arbitrary geometry" was indeed too strong, 3.10); LLP 0059:474-478 names "Vulkan 1.1 core, no Adreno-specific extensions" as the top cheap-now rule (3.6 correct); LLP 0068 selects classical A/B for v1 while preserving migrations (3.10 correct, verified round 1); LLP 0099:220-225 wireless-display alternative (3.1) verified round 1. Verdict recorded: **NOT READY** (material 3.1–3.9; minor 3.10). Disposition: all concerns addressed in revision 3 — 3.1 by narrowing commitment 2 to "portable core before convergence-specific hardware investment" and moving rung-4/5 ordering to the trigger-time Decision; 3.2–3.9 per their resolution criteria; the rename suggestion was declined again (title kept; the ordering substance was adopted instead), and the multi-instance/session-topology point was adopted into guardrail 2 and open question 2.

## Round 3 — 2026-07-22

- **Family:** OpenAI (Codex)
- **Provider/runtime:** OpenAI Codex CLI v0.145.0 (`codex exec`), model `gpt-5.6-sol`, reasoning effort `ultra`, sandbox `read-only`, approval `never`, session id `019f8d7f-9442-7070-8555-2dda7ad4cc5b`
- **Date:** 2026-07-22
- **Revision under review:** `llp/0140-phone-first-portability-over-convergence.principle.md` at commit `c558ac19ba3688317113658b4a6a2404c12e6ae4`, blob `8d7d0c5925dbdfa2d084ea0cd62e571d59bcfacf` (clean tree; revision 3)
- **Redaction:** none — the CLI ran read-only against the local repository per explicit human invocation of `/llp-super-refine`
- **Method:** as prior rounds (fresh non-interactive `codex exec`, LLP 0001 standard questions, READY/NOT READY structure, `llp/reviews/` excluded, other review not shown).

### Verbatim review

**Revision identity: VERIFIED.** `HEAD` is `c558ac19ba3688317113658b4a6a2404c12e6ae4`; the committed target blob and working-file hash are both `8d7d0c5925dbdfa2d084ea0cd62e571d59bcfacf`; `git status --porcelain=v1 --untracked-files=all` produced no entries.

# 1. Overall assessment

The central direction is good: **phone first, preserve a portable product core, and require later evidence-backed Decisions before funding either native desktop products or phone convergence**. Native portability is a sensible default hypothesis because both paths need much of the same windowing, input, lifecycle, scaling, and application work, while wired convergence adds device-specific display-output residue. The document wisely allows the trigger-time Decision to reorder native desktop and a bounded convergence experiment rather than pretending that this preference is already proved (`llp/0140-phone-first-portability-over-convergence.principle.md:15-23,86-96`; `llp/0099-phone-as-computer.research.md:203-225`).

The proposed invariants are mostly the right ones. In particular, capability absence, security/update semantic consistency, runtime context facts, and container-relative app APIs are durable boundaries worth protecting while the implementation is small.

This revision is nevertheless **not ready to become Active**. It materially overstates what current CI validates, excludes the actual shared application fixture from its portable validation boundary, leaves G2 internally nonconforming with today’s product interface while omitting per-output timing, and makes G7 a universal but presently undefined and potentially expensive phone-work obligation. Its authority and activation story is also inconsistent: it says a Draft does not bind until after the reset, while simultaneously claiming to constrain reset-window work, and it does not condition activation on LLP 0138’s permitted host-only outcome.

The proposal is not wrongheaded; its core should be preserved. It needs a tighter distinction between:

- a principle-level invariant;
- an implementation witness;
- current evidence;
- and a future Plan’s choice of mechanism and sequencing.

# 2. Strengths

- **The principal product call is well calibrated.** The target makes phone work the only near-term hardware priority, treats native desktop and convergence as separately authorized future products, and declines to price either without trigger-time evidence (`LLP 0140 §Summary and commitments`, `llp/0140-phone-first-portability-over-convergence.principle.md:13-32`). That is consistent with LLP 0138’s two-workstream limit and prohibition on additional speculative lanes (`llp/0138-project-convergence-reset.plan.md:252-279`). It also correctly says D6 is pre-Bar-A and cannot itself restart a product schedule (`llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:1356-1368`).

- **The mainline-versus-phone-bootstrap reconciliation is accurate.** The target preserves mainline Linux as the destination while recognizing GKI and pinned vendor modules as a bounded phone-lane substrate (`LLP 0140 §Why the architecture already permits this`, `llp/0140-phone-first-portability-over-convergence.principle.md:38`). That matches LLP 0137’s Accepted hierarchy and explicit statement that GKI does not make Android the base OS (`llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:275-313`).

- **The current compositor and input limitations are described unusually honestly.** The target correctly says surfaces may overlap and be independently positioned while the actual presentation boundary is still singleton-screen-shaped (`llp/0140-phone-first-portability-over-convergence.principle.md:40-41`). The scene is explicitly z-ordered and uses screen coordinates (`product/scene/src/lib.rs:123-141,238-265`), while `RenderBackend::render` accepts one scene and one width/height with no output identity (`product/scene/src/backend.rs:35-43`). Input really is a one-pointer scaffold with only `Down`, `Moved`, and `Up`, one global focus, and no device identity, buttons, axes, capture, cancel, hover, or IME (`product/input/src/lib.rs:35-55,65-111`). LLP 0007’s own architecture is likewise one global scene and framebuffer (`llp/0007-unified-renderer-compositor.rfc.md:117-139`).

- **The hardware-seam claim is appropriately qualified as intended rather than implemented.** The target accurately distinguishes LLP 0059’s proposed `device.toml` and Rust traits from the current tree (`llp/0140-phone-first-portability-over-convergence.principle.md:42`). LLP 0059 describes a phone-shaped package and trait inventory (`llp/0059-broad-device-support-strategy.plan.md:210-284`); those structures are not present in the current product workspace.

- **G3 is a strong reconciliation with Active lifecycle authority.** It preserves declared execution classes, OS-granted budgets, user-visible indicators, and thermal override while rejecting ambient execution merely because a desktop window is minimized (`LLP 0140 G3`, `llp/0140-phone-first-portability-over-convergence.principle.md:51`). This matches Active LLP 0016’s background model (`llp/0016-key-decisions-log.decision.md:131-159`) and correctly identifies LLP 0099’s minimized-app execution sketch as contrary Draft guidance (`llp/0099-phone-as-computer.research.md:136-149`).

- **G4, G5, G6, and G8 are directionally excellent.** Static absence versus dynamic unavailability, common app identity/security semantics across hardware, independent runtime facts instead of a load-bearing form-factor enum, and container-relative layout are exactly the kinds of stable boundaries that are cheap to preserve early and expensive to recover later (`llp/0140-phone-first-portability-over-convergence.principle.md:52-56`). G6 also correctly treats LLP 0063’s interaction mode as a coarse hint, not a complete form-factor or refresh-policy authority (`llp/0063-adaptive-driver-architecture.rfc.md:58-73,387-402`). G8 closely matches LLP 0099’s genuinely cheap near-term recommendations (`llp/0099-phone-as-computer.research.md:253-262`).

- **The phone-wins exception is the right answer to LLP 0004’s tension.** LLP 0004 demands measured direct paths and tuning for specific hardware (`llp/0004-architecture-principles.principle.md:15-48`). G1’s measured leaf specializations and the cost rule preserve that priority while making divergence visible (`LLP 0140 §The cost rule`, `llp/0140-phone-first-portability-over-convergence.principle.md:71-75`).

- **The non-goals are mostly disciplined.** Refusing to become a general Linux distribution, declining a broad PC hardware matrix, excluding binary translation from current scope, and requiring a separate product Decision are appropriate constraints (`llp/0140-phone-first-portability-over-convergence.principle.md:77-84`). The warning not to reuse LLP 0059’s phone maintenance estimate as a PC estimate is especially important; LLP 0059’s number is explicitly per phone support tier (`llp/0059-broad-device-support-strategy.plan.md:339-361`).

# 3. Concerns

## 3.1 Material — Activation is not conditioned on the reset’s permitted host-only outcome

The target declares the phone to be the near-term product and expects activation after the reset closes (`llp/0140-phone-first-portability-over-convergence.principle.md:15-25`). Accepted LLP 0138, however, explicitly permits a host/developer-preview-only product-channel Decision with no phone target (`llp/0138-project-convergence-reset.plan.md:630-650`). LLP 0137 likewise requires outcome 3 to select either a new physical target or explicit host-only execution (`llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:1381-1403`). The current-state authority records host-only as the dated pivot if no qualifying D6 lands (`docs/current-state.md:48-58`).

There is no present conflict because LLP 0140 remains Draft. Activating it unchanged after a host-only Decision would create one: “phone is the near-term product” would no longer describe the governing product channel.

**Resolution criterion:** Make reconciliation with the recorded LLP 0138 terminal outcome and successor product-channel/target Decision a normative activation prerequisite. State that a host-only outcome requires revising the phone-first commitment or leaving LLP 0140 Draft. Include Active LLP 0016 and the successor product-channel Decision in `§Reconciliation at activation`.

## 3.2 Material — The Draft/Active enforcement timeline and “does not gate” claim are contradictory

The authority section correctly says Draft guardrails do not bind and activation is expected after reset closure (`llp/0140-phone-first-portability-over-convergence.principle.md:25`). But G1 and G6 are labeled “mechanical, now,” the document says it constrains design during the reset, and it proposes reset-window CI work (`llp/0140-phone-first-portability-over-convergence.principle.md:62-69,100-102`). LLP 0000 defines Draft as unsettled guidance and says Principles normally move from Draft to Active (`llp/0000-linked-literate-programming.explainer.md:169-180`).

“None of these gates phone work” is also inaccurate. A lint or ARM check inserted into the mandatory root gate can block a phone-core merge even if it adds no product milestone. The current workflow fails as a unit when `./dev check` fails (`.github/workflows/check.yml:1-12,32-33`), and LLP 0138’s Accepted mandatory gate does not currently include an ARM lane or form-factor lint (`llp/0138-project-convergence-reset.plan.md:524-543`). CI runtime in minutes also says nothing about the implementation and review cost of G2 or G7.

**Resolution criterion:** Choose one authority model:

- defer G1/G6 until activation and remove “now” and reset-window binding language; or
- explicitly adopt them under LLP 0138 Workstream D’s existing CI authority, with a named owner, bounded implementation/runtime/flakiness budget, and adoption record.

Replace “none gates phone work” with the narrower truthful claim that the checks add no separate phone milestone but may reject nonconforming shared-core changes, subject to the phone-wins exception.

## 3.3 Material — Current CI does not continuously validate portability across architectures or capability sets

The Summary claims that host targets continuously validate portability across architectures and hardware capability sets, and rung 1 repeats that interpretation (`llp/0140-phone-first-portability-over-convergence.principle.md:15,43,90`). The repository has one CI job on `ubuntu-24.04`, with no architecture matrix or ARM target, running the workspace gate (`.github/workflows/check.yml:10-33`; `dev:228-242`). Current state records a deterministic headless slice and an unimplemented window stub, not multiple capability or hardware targets (`docs/current-state.md:60-70`; `product/backend-window/src/lib.rs:1-16`).

That validates deterministic execution and separation from a phone backend on one host configuration. It does not yet validate:

- another ISA;
- a second implemented backend;
- capability absence;
- multi-output;
- or VM/device portability.

G1’s proposed implementation is also inaccurate as written. The repository’s three Hetzner builders are AMD x86 machines, not native AArch64 runners (`docs/build-infrastructure.md:27-54,67-95,98-126`), and the CI workflow floats `dtolnay/rust-toolchain@stable` rather than using the “pinned toolchain” described by G1 (`.github/workflows/check.yml:26-27`); no `rust-toolchain` file exists.

**Resolution criterion:** Narrow all current-evidence claims to “the x86_64 headless slice continuously exercises deterministic product/backend separation.” State that cross-ISA evidence begins only when an ARM lane lands and capability-set evidence begins with capability fixtures or a second target. Select a real ARM execution or cross-compilation path, describe existing Hetzner machines accurately, and either pin the Rust toolchain or remove the claim that it is pinned.

## 3.4 Material — The declared portable-core boundary excludes the shared application fixture that must prove portability

The target defines the portable core as five library/backend crates and excludes `product/expose-host` (`llp/0140-phone-first-portability-over-convergence.principle.md:58-62`). But Accepted LLP 0138 requires the same **scene, input, semantic, and application fixtures** to run against host and phone backends (`llp/0138-project-convergence-reset.plan.md:513-518`). The shared scenario, application-side input behavior, semantic fixture, and integration runner live in `product/expose-host` (`product/expose-host/src/lib.rs:1-15,183-238`), and its tests own the golden contract (`product/expose-host/tests/golden.rs:1-40`).

An ARM test limited to the declared five crates would therefore omit the main integration evidence. A compile-only fallback would prove still less. There is also an unresolved golden policy: G1 disclaims cross-ISA pixel-hash equality, while the current integration test has one architecture-unqualified golden table that is always asserted (`llp/0140-phone-first-portability-over-convergence.principle.md:62`; `product/expose-host/tests/golden.rs:11-32`).

**Resolution criterion:** Define the **portable validation surface** separately from the library-core set. Include `expose-host` in cross-ISA validation or extract its scenarios and application fixtures into a target-neutral fixture crate. Specify whether deterministic headless pixels are required to be cross-ISA identical; if not, key pixel goldens by backend/ISA while retaining ISA-invariant transaction, semantic-tree, and metrics-schema assertions.

## 3.5 Material — G2 has no coherent activation state and omits per-output presentation timing

G2 applies to stable product contracts and says singleton output assumptions may not be structural, while the grandfather clause covers only single-target implementations (`llp/0140-phone-first-portability-over-convergence.principle.md:47-50`). Today’s singleton shape is not merely a backend implementation:

- the scene is explicitly documented as a product interface (`product/scene/src/lib.rs:1-8`);
- surfaces use singular screen coordinates (`product/scene/src/lib.rs:123-135`);
- the transaction format is versioned (`product/scene/src/lib.rs:137-185`);
- `RenderBackend` is the common hardware-backend boundary under the LLP 0138 portability contract (`product/scene/src/backend.rs:1-6,35-43`);
- and the window stub says that contract already binds it (`product/backend-window/src/lib.rs:9-16`).

Calling `RenderBackend` only a “test seam” does not reconcile this. G2 then defers objective fixtures until the format grows or rung 3 exists (`llp/0140-phone-first-portability-over-convergence.principle.md:63,98`). Consequently, activation would leave it unclear whether the current product interface is grandfathered, provisional, or immediately nonconforming.

G2 also selects surface-to-output membership prematurely. Straddling can be derived from workspace geometry, mirroring can be a viewport mapping, and capture/remote presentation may be better represented as sinks rather than physical outputs. A Principle should bind observable invariants before mandating that ownership boundary.

Finally, it omits the most dangerous singleton: presentation timing. LLP 0063 already publishes one `next_vsync_ns` and “the next display tick” (`llp/0063-adaptive-driver-architecture.rfc.md:78-86,404-418`). Mixed 60/120 Hz displays, VRR, asynchronous scanout, and mirrored transactions require output-scoped cadence and defined cross-output latch semantics; two disjoint surface sets alone do not test that.

**Resolution criterion:** Before activation:

1. explicitly mark Scene/transaction v1 and the current `RenderBackend` as provisional or grandfathered until a named output-model trigger, or reshape them first;
2. express G2 as implementation-neutral invariants unless explicit membership ownership and derivation are defined;
3. prohibit a single global presentation clock as a stable assumption;
4. register per-output cadence/timing, presentation feedback, transform/color capability, and cross-output transaction-latch semantics; and
5. require eventual fixtures with different refresh rates and scales, not merely two surface sets.

## 3.6 Material — G7 is a good destination but an undefined and potentially expensive immediate obligation

G7 literally requires every essential operation to work independently through touch and through keyboard-plus-pointer, while admitting that neither the essential-action inventory nor reachability fixtures exist (`llp/0140-phone-first-portability-over-convergence.principle.md:55,67`). That is not objectively reviewable. It also conflicts in scope with G4’s recognition that a modality may be absent and with the claim that no guardrail gates phone work.

Current input has keyboard and a future-touch pointer vocabulary but no touch identity, cancellation, capture, buttons, axes, modifiers, or IME (`product/input/src/lib.rs:35-55,65-111`). The semantic layer exposes only `Focus`, `Activate`, and `Dismiss`, with no general action-dispatch bridge (`product/semantics/src/lib.rs:37-53`). LLP 0138’s reset requirement is the narrower shared keyboard/pointer boundary, not complete touch/desktop parity (`llp/0138-project-convergence-reset.plan.md:475-488`).

Requiring full keyboard/pointer affordance for every phone feature before a desktop product exists could become substantial focus, navigation, shortcut, and testing work. The durable cheap invariant is semantic operability, which is strongly supported by LLP 0004 (`llp/0004-architecture-principles.principle.md:98-110`).

**Resolution criterion:** Split G7 into:

- an immediate invariant that essential operations expose modality-independent semantic actions and do not encode one input source as their only activation path; and
- end-to-end reachability requirements for each modality only when that modality is present and activated on a governed target/session.

Before claiming full G7 conformance, define an initial essential-action inventory, handling of intrinsically modality-specific operations, an exception rubric, and objective fixtures.

## 3.7 Material — The mandatory witness ladder is Plan-level mechanism embedded in a Principle

The document says witnesses are validated “in order” and effectively requires dual-ISA bootable QEMU images with virtio multi-head before a physical PC (`llp/0140-phone-first-portability-over-convergence.principle.md:86-94`). That could be more expensive and less informative than a known mini-PC, remote-presentation witness, or other future target. The text permits rungs 4 and 5 to reorder but does not permit a future Accepted Decision to skip or substitute rung 3.

LLP 0000 distinguishes a Principle’s enduring “always/never” guidance from a Plan’s implementation sequencing (`llp/0000-linked-literate-programming.explainer.md:154-167`). The Decision gates belong here; a mandatory emulator topology and order do not.

**Resolution criterion:** Recast the ladder as a default evidence menu or explicitly permit a governing Accepted Plan/Decision to skip or replace a rung when it supplies equivalent portability evidence. Retain the requirements for increasing evidence and a separate physical-product Decision; remove mandatory implementation order from the Principle.

## 3.8 Minor — Capability-mismatch “blocking” is ambiguous against open distribution

G4 leaves installer blocking among the possible responses to required-capability mismatch (`llp/0140-phone-first-portability-over-convergence.principle.md:52`). LLP 0004 says users may install apps from anywhere and the OS warns rather than blocks (`llp/0004-architecture-principles.principle.md:60-68`). Hardware incompatibility is different from source gatekeeping, but “bounded by LLP 0004” does not specify whether blocking applies to installation, activation, launch, or only the unsupported feature.

**Resolution criterion:** State separately what may happen at discovery, download, installation, activation, launch, and feature invocation. If installation itself may be refused, explain why that is compatibility enforcement rather than a distribution-source restriction.

## 3.9 Minor — Several implementation-status statements need correction or snapshot labeling

The target says cache keys “already carry” CPU architecture and device class and later says LLP 0032 “already does this” (`llp/0140-phone-first-portability-over-convergence.principle.md:39,49`). LLP 0032 is a Draft proposal; those fields occur in its prospective schema (`llp/0032-derived-artifact-cache-and-aot-preparation.rfc.md:10-12,150-163`). No Hermes artifact service or package implementation exists in the current Cargo workspace (`Cargo.toml:5-15`).

Likewise, `backend-window` does not yet implement the portable interface, and `expose-host` consumes rather than implements it (`product/backend-window/src/lib.rs:1-16`; `product/expose-host/src/lib.rs:191-227`). The target’s current code and ladder status also duplicate volatile state even though LLP 0138 makes `docs/current-state.md` the mutable program-state authority (`llp/0138-project-convergence-reset.plan.md:559-577,609-616`).

**Resolution criterion:** Change the cache statement to “Draft LLP 0032 specifies these cache-key dimensions”; describe backends as implementing and host tools as consuming the interfaces; and label all current-tree statements as an evidence snapshot at this commit/blob, referring readers to `docs/current-state.md` for live status.

# 4. Suggestions

- Consider retitling the principle **“Phone First; Preserve Portability; Convergence Evidence-Gated.”** That better reflects the actual content: portability is the architectural invariant and current default, while the eventual ordering remains a trigger-time decision.

- Use a **workspace plus presentation-target/sink model** as the leading G2 alternative. Surfaces inhabit logical workspaces; displays are viewports with independent scale, transform, color capabilities, and clocks; mirroring maps multiple targets to one viewport; capture and remote presentation are sinks. This avoids forcing physical-output membership into app scene transactions.

- Add a cheap **remote-presentation witness** between the host window and bootable-VM stages: stream a headless/windowed session to another host and return keyboard/pointer input. It can exercise output identity, resize, hotplug, input provenance, IME, and session isolation without a bootable PC image or USB-C display bring-up.

- Register input **device/source identity, seat and focus ownership, output-coordinate association, and trusted-versus-synthetic provenance**. The current router has one global focus and no source identity (`product/input/src/lib.rs:65-111`); remote sessions and agent-generated input make this security-relevant before a desktop product exists.

- Register clipboard, drag-and-drop, and cross-window data-transfer security as deferred app/window-contract work. LLP 0099 correctly identifies these as part of the desktop substrate (`llp/0099-phone-as-computer.research.md:213-240`).

- Separate portability evidence into explicit levels: cross-compilation, native cross-ISA tests, shared behavioral fixtures, backend conformance, bootable-system evidence, and physical performance/support evidence. Do not let a lower level inherit claims belonging to a higher one.

- Make the exception ledger fully inherit LLP 0138’s applicable exception fields: owner, finite time budget, proof signal, disproof signal, measured harm, expiry/revisit trigger, and retirement test (`llp/0138-project-convergence-reset.plan.md:278-279`).

- Recast cross-ISA binary translation as “no current commitment” rather than a permanent prohibition. It is correctly out of scope, but an Active Principle need not foreclose a later compatibility feature if product evidence eventually justifies it.

# 5. Open questions

1. Which exact reset outcome and successor product-channel Decision permit this Principle to become Active, and what happens to “phone first” under a host-only outcome?

2. What is the normative portable validation surface: only reusable libraries, or also the application scenario, semantic fixture, package schema, and host harness?

3. Must deterministic headless rendering be byte-identical across ARM64 and x86_64? If not, which outputs are ISA-invariant and how are pixel goldens keyed?

4. Is the output model based on explicit surface membership, workspace geometry plus viewports, or another abstraction? Who owns derived membership and prevents it from disagreeing with topology?

5. What are the required semantics for mixed-refresh outputs, VRR, mirrored presentation, cross-output transaction latching, color space/HDR, and presentation feedback?

6. What is the smallest initial essential-action inventory for G7, and when does complete touch and keyboard/pointer reachability become a product gate rather than review guidance?

7. May an Accepted future Plan substitute physical hardware or a remote-presentation target for the dual-ISA VM rung when it provides equivalent or stronger evidence?

8. Who owns the portable-core list, runtime context facts, exception approvals, and activation decision? “Owner of `product/`” is not an independently resolvable ownership mechanism in the current tree.

9. At which stage may required-capability mismatch block an app: discovery, installation, activation, launch, or feature invocation?

10. What user evidence would make native desktop more valuable than a bounded convergence experiment, rather than merely easier or more interesting for the engineering team?

# 6. Readiness verdict

**NOT READY**

The underlying principle is strong and likely worth activating after revision. Readiness requires resolving the material activation/authority conflict, correcting the current portability evidence, including the shared application fixture in cross-target validation, giving G2 an unambiguous current conformance state with per-output timing, narrowing G7 to an enforceable staged invariant, and making the witness ladder substitutable by future evidence-backed Plans.

### Orchestrator verification notes (round 3)

Spot-checked decisive claims at `c558ac1`: LLP 0138:630-650 permits a host/developer-preview-only product-channel Decision and LLP 0137:1381-1403 requires outcome 3 to select target-or-host (3.1 correct); `.github/workflows/check.yml` fails as a unit on `./dev check` (3.2's gating point correct); the shared scenario/application fixtures and golden contract live in `product/expose-host` outside the revision-3 portable-core list (3.4 correct); LLP 0063 publishes a single `next_vsync_ns` (3.5's presentation-clock singleton correct); `product/semantics` exposes only Focus/Activate/Dismiss (3.6 correct); LLP 0032 is Draft with a prospective key schema (3.9 correct). Verdict recorded: **NOT READY** (material 3.1–3.7; minor 3.8–3.9). Disposition: all concerns addressed in revision 4 per their resolution criteria — activation conditioned on the reset outcome and successor Decision; binding-timeline section replacing the "now" ambiguity and the "gates no phone work" claim; evidence claims narrowed with an explicit evidence-level taxonomy; portable validation surface defined to include the expose-host fixtures; G2 given a provisional/grandfathered conformance state, implementation-neutral membership, and per-output timing requirements; G7 staged; the ladder recast as a substitutable default evidence path with the remote-presentation witness added. The retitling suggestion was declined again (title kept; content reflects the calibration).
