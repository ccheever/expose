# LLP 0141: Exact as Primary UI Framework; Exact Native System Shell

**Type:** Decision
**Status:** Draft
**Systems:** OS, Runtime, Graphics, Compositor, SDK, Apps, AI
**Author:** Charlie Cheever / Claude
**Date:** 2026-07-22
**Related:** LLP 0002, LLP 0004, LLP 0007, LLP 0008, LLP 0014, LLP 0016, LLP 0023, LLP 0024, LLP 0031, LLP 0036, LLP 0062, LLP 0069, LLP 0073, LLP 0137, LLP 0138, LLP 0140; Exact repo: LLP 0328, LLP 0331, LLP 0332, LLP 0334, RFC 0079, RFC 0080

> **Status note:** This records the owner's stated direction of 2026-07-22.
> Per LLP 0016 semantics, downstream planning should treat it as the current
> working direction unless and until this document changes. Formal acceptance
> (if desired) follows the LLP 0001 process. Nothing here changes the
> LLP 0137/0138 reset priorities or the 2026-08-19 window obligations.

## Summary

Three decisions, one direction:

1. **Exact is the primary UI framework for Expose apps.** Expo/React Native
   moves from primary to **secondary but first-class**, served through Exact's
   adapter layer on the same kernel and protocol. This sharpens — rather than
   reverses — LLP 0002's existing "Expo/Exact should be strengthened as the
   primary app path" language by resolving the ambiguity in Exact's favor.
2. **The OS system shell is built in Exact Native.** Shell surfaces (status
   bar, lock screen, launcher, notification shade, quick settings, system
   keyboard, setup wizard, settings-class surfaces) run as Rust processes on
   the Exact kernel with **no JavaScript runtime in-process**.
3. **Compositor-native motion (LLP 0008) is the designated no-JS motion story
   for Exact Native on Expose.** Exact's own worklet runtime is a Hermes
   instance (Exact LLP 0297), so worklet-dependent features gate off in no-JS
   profiles (Exact LLP 0331 §5.4). On Expose, motion descriptors committed to
   the compositor fill that gap for supported transitions and gestures.

## What Exact is (correcting the April record)

Early Expose LLPs (0002 §5, 0031, 0062) describe Exact as "a layout engine"
and possible Yoga successor. That description is out of date. Exact
(`~/projects/exact`) is a full application framework and runtime:

- a Rust kernel (Taffy layout — flexbox and CSS Grid), events, text cache;
- a zero-copy binary opcode protocol between app code and kernel;
- **Contract**, an indentation-based UI language whose `contract` blocks
  compile to verifier-checkable clauses against the live semantics tree;
- a built-in agent API: tree inspection, annotated screenshots, hit-testing,
  structured interactions on every running app;
- framework adapters — React, Solid, Vue, Svelte are peers on the same
  host-ops layer, plus an Expo SDK adapter (Exact RFC 0079);
- **Exact Native** (Exact LLP 0331, Accepted 2026-07-10; delivery plan 0332;
  decision 0334): the product model for running an Exact app primarily from
  Rust, Contract as the default UI language, no per-app platform host code,
  and no JS runtime required in no-JS profiles.

The protocol does not know what produced the opcodes; Contract and the React
reconciler are peers. **The strategic bet is therefore the Exact kernel and
protocol as Expose's UI substrate — not Contract adoption per se.** The bet
survives even if most developers arrive via the React adapter.

## Decision 1: Exact primary, Expo secondary but first-class

**What "primary" means concretely:**

- System UI, the keyboard, and built-in apps (LLP 0036) are authored in
  Exact (Contract), or Exact Native where the surface warrants it.
- Expose system APIs are designed as **Exact modules first**; the Expo SDK
  adapter layers on top of the same native implementations (this refines the
  LLP 0016 "Expo SDK: adapters for Expose" direction — the adapters now sit
  atop Exact module surfaces rather than being the primary binding).
- New platform capabilities debut on the Exact surface; the Expo adapter
  follows within the same release wherever feasible.
- Exact and Expo apps produce ordinary signed `.xpk` packages with equal
  distribution, lifecycle, and capability-broker standing.

**Why:**

- **Sovereignty.** The primary UI layer of the OS should not have its roadmap
  owned by Meta. React Native's priorities will always be Meta's apps on
  iOS/Android, never Expose's compositor. Exact is ours.
- **Technical fit.** Exact's kernel emits absolute frames; an Expose host is
  opcodes → Skia/Vulkan → compositor layer transactions, with no platform-view
  indirection. Both frameworks need a new renderer host on Expose anyway
  (Exact's current Android host is JVM Views, which Expose does not have;
  RN would need a Fabric/Yoga bring-up). Exact's port is the cheaper and
  cleaner of the two.
- **Agent-native coherence.** Expose's agent commitments (LLP 0023, 0024,
  0069) get their app-level substrate for free: Exact's semantics tree,
  contract verification, and agent API are the same shape LLP 0069 already
  mandates, borrowed from Exact RFC 0074 in the first place.
- **The AI-authoring thesis.** The expected marginal Expose developer is an
  agent, not a human learning a framework. Contract is designed for that:
  machine-checkable contracts, a compiler and verifier loop that lets an
  agent prove its change, prompt-as-test (Exact RFC 0015), and a paved-path
  capabilities guide written for agent consumption. The ecosystem moat
  ("millions know React") matters less when authorship is delegated — and the
  React adapter keeps that moat available anyway. The honest pitch is "AI
  writes it, you can verify it," not "nobody has to learn anything."

**Guardrail — the Expo tier must stay genuinely good.** LLP 0002's viability
argument leaned on the existing Expo ecosystem, and demoted tiers rot by
default. Standing gate: **a real published Expo app runs on Expose through the
adapter with no code changes**, tracked as a v1-class milestone. If the Expo
tier misses that bar, this decision's premise is impaired and it comes back
for review.

## Decision 2: System shell in Exact Native

Shell processes are always-resident, boot- and wake-critical,
latency-sensitive, and have no need for the npm ecosystem — the ideal
customer for the no-JS tier. Every Hermes instance in the shell would be
engine init plus bundle parse on the boot/wake path and a persistent heap
forever after, multiplied across surfaces. Expose's founding position is "no
JVM tax"; the shell must not recreate a JS tax. This is the generalization of
LLP 0014's keyboard reasoning to the whole shell, and it aligns with
LLP 0002 §4's process-model claims (startup as fast as `exec()`, minimal
per-process overhead) for the surfaces users hit first.

**Consequences:**

- The system keyboard remains a privileged compositor surface (LLP 0014
  architecture option 1); its implementation is Rust on the Exact kernel with
  no JS runtime in the input path.
- LLP 0036's compositor surfaces (lock screen, notification shade, quick
  settings, recent apps, incoming call) are Exact Native surfaces.
- LLP 0062's engine question is scoped down: it governs the **app tier
  only**. Shell processes have no JS engine at all.

**Guardrails:**

- **Benchmark, don't assume.** Memory and boot claims are measured on the
  bench ladder: same shell surface in Exact Native vs. a Hermes-hosted
  equivalent, RSS and time-to-first-frame, paired baselines in the spirit of
  Exact LLP 0331 §9.4. The numbers are the marketing; they must exist.
- **Maturity gating.** Exact Native is off Exact's 2026 critical path with
  M0–M2 as the near-term commitments (Exact LLP 0332). Expose's shell
  commitment hardens as that evidence lands; until then this is direction,
  not a bring-up dependency. The LLP 0137/0138 reset work is below this
  layer and unaffected.

## Decision 3: Compositor-native motion is the no-JS motion story

Shell surfaces are the most gesture- and transition-heavy code in the OS, and
Exact's Motion system depends on a Hermes-hosted worklet runtime that no-JS
profiles exclude. Rather than building a native worklet runtime, Expose
closes the gap with the architecture it already chose: LLP 0008's
compositor-owned motion descriptors, springs, and gesture ownership. Exact
Native surfaces declare motion; the compositor executes it; no per-frame
app-side code runs at all. This makes LLP 0008 a framework-neutral contract
with Exact and Expo as co-equal clients, and it means the shell's motion
quality does not depend on any language runtime staying healthy.

Design work this implies: mapping Exact's motion descriptor surface onto the
LLP 0008 transaction model, and deciding which Exact Motion features remain
matrix-gated on Expose (anything genuinely requiring per-frame app logic).

## Open questions

1. **JS runtime for the Exact app tier on Expose.** Hermes per-app is the
   standing decision (LLP 0016); Exact's own JS/TS runtime is `ibex`, and its
   Android host today bridges Hermes. Whether Exact-on-Expose apps run
   Contract/React on Hermes or on ibex touches app bundles, AOT preparation
   (LLP 0032), and per-app isolation. Owner: LLP 0062 successor decision.
   This must be decided deliberately, not by drift.
2. **Who owns the Expose renderer host for Exact** — which repo carries the
   opcodes → compositor presenter, and how its obligations register in
   Exact's ledger (Exact LLP 0331 §13).
3. **Motion descriptor mapping** (Decision 3 design work above).
4. **Expo adapter completeness bar** — which SDK modules constitute the
   "runs unchanged" gate, and how regressions are caught continuously.

## Amendment ledger (2026-07-22)

This decision is captured in the following documents, updated together:

- LLP 0002 — summary, layer diagram, app paths, §5 reframed (Exact primary,
  Expo secondary), stale "layout engine" description corrected.
- LLP 0016 — new working-direction entries: app framework and system shell.
- LLP 0008 — scope note: Exact and Expo are co-equal motion clients; no-JS
  role for Exact Native recorded.
- LLP 0014 — keyboard implementation direction: Exact Native.
- LLP 0036 — "Dogfood the SDK" principle updated: built-ins default to Exact.
- LLP 0062 — scope corrected: app tier only; stale Exact description fixed;
  ibex added to the engine question.
- LLP 0069 — noted that Exact's contracts/semantics tree is the designated
  app-level substrate for the unified semantic tree.
