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
