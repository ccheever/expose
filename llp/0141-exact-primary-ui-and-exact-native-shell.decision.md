# LLP 0141: Exact as Primary UI Framework; Exact Native System Shell

**Type:** Decision
**Status:** Draft
**Systems:** OS, Runtime, Graphics, Compositor, SDK, Apps, AI
**Author:** Charlie Cheever / Claude
**Date:** 2026-07-22
**Revised:** 2026-07-23 (r2 — round-1 llp-super-refine feedback applied; artifacts at
`llp/reviews/0141-exact-primary-ui-and-exact-native-shell.{fable,codex}.md`.
Substance: Expo tier architecture made explicit — RN renderer host on Expose
platform contracts, NOT on the Exact kernel; "supersedes" replaces "sharpens";
Expo gate defined (pinned versions, named canary app + synthetic capability
matrix, community-module policy); shell hosting model split into
compositor-embedded kernel instances vs separate processes, keyboard stays
LLP 0014 option 1 zero-IPC; Settings reclassified as an ordinary Exact app;
"Exact modules first" reframed atop framework-neutral Expose service
contracts with LLP 0023/0024 authority preserved (no uniquely privileged
Exact lane); agent substrate "for free" claim withdrawn; maturity gate
replaced with an evidence-class adoption ladder; renderer-host trust
contract and cross-repo portability enforcement named; motion
coverage/fallback bar added; cold-vs-warm boot claims separated; ibex
correctly characterized as a Hermes-embedding runtime; ledger extended to
LLP 0031/0073 and further 0002/0014/0036/0062 fixes.)
**Related:** LLP 0002, LLP 0004, LLP 0007, LLP 0008, LLP 0010, LLP 0014, LLP 0016, LLP 0021, LLP 0023, LLP 0024, LLP 0031, LLP 0032, LLP 0036, LLP 0062, LLP 0069, LLP 0071, LLP 0073, LLP 0137, LLP 0138, LLP 0140; Exact repo: LLP 0175, LLP 0180, LLP 0297, LLP 0328, LLP 0331, LLP 0332, LLP 0334, LLP 0380, RFC 0079, RFC 0080

> **Status note:** This records the owner's stated direction of 2026-07-22.
> Per LLP 0016 semantics, downstream planning should treat it as the current
> working direction unless and until this document changes. Formal acceptance
> (if desired) follows the LLP 0001 process. Nothing here changes the
> LLP 0137/0138 reset priorities or the 2026-08-19 window obligations.

## Summary

Three decisions, one direction:

1. **Exact is the primary UI framework for Expose apps.** Expo/React Native
   moves from primary to **secondary but first-class**. This **supersedes**
   LLP 0002's Expo-primary framework choice, resolving its "Expo/Exact"
   ambiguity in Exact's favor — most of the pre-amendment corpus was
   unambiguously Expo-primary, and the record should not undersell the
   change. The two tiers have distinct execution architectures (see
   Decision 1); what they share is Expose's framework-neutral platform
   contracts, not the Exact kernel.
2. **The OS system shell is built in Exact Native.** Shell surfaces run on
   the Exact kernel from Rust with **no JavaScript runtime in-process**,
   under the two-mode hosting model in Decision 2 (compositor-embedded
   kernel instances for input/boot-critical surfaces; separate Exact Native
   processes for the rest). The Settings app proper is an ordinary Exact
   app, not shell.
3. **Compositor-native motion (LLP 0008) is the designated no-JS motion story
   for Exact Native on Expose.** Exact's own worklet runtime is a Hermes
   instance (Exact LLP 0297), so worklet-dependent features gate off in no-JS
   profiles (Exact LLP 0331 §5.4). On Expose, motion descriptors committed to
   the compositor fill that gap, subject to the mandatory-interaction
   coverage bar in Decision 3.

## What Exact is (correcting the April record)

Early Expose LLPs (0002 §5, 0031, 0062) describe Exact as "a layout engine"
and possible Yoga successor. That description is out of date. Exact
(`~/projects/exact`) is a full application framework and runtime:

- a Rust kernel (Taffy layout — flexbox and CSS Grid), events, text cache;
- a zero-copy binary opcode protocol between app code and kernel;
- **Contract**, an indentation-based UI language whose `contract` blocks
  compile to verifier-checkable clauses against the live semantics tree
  (pre-launch: Exact's own burn-down still lists overlays, virtualized
  lists, and the notation freeze as open);
- a built-in agent API: tree inspection, annotated screenshots, hit-testing,
  structured interactions on every running app;
- framework adapters — React, Solid, Vue, Svelte are peers on the same
  host-ops layer; separately, an Expo SDK **module** adapter (Exact
  RFC 0079) hosts `expo-modules-core` native modules inside Exact apps —
  it does not render React Native UI, which Exact explicitly scopes out;
- **Exact Native** (Exact LLP 0331, Accepted 2026-07-10; delivery plan 0332;
  decision 0334): the product model for running an Exact app primarily from
  Rust, Contract as the default UI language, no per-app platform host code,
  and no JS runtime required in no-JS profiles;
- **ibex** (Exact LLP 0175/0180): Exact's JS/TS runtime layer. Ibex is not a
  JS engine — it **embeds Hermes** behind a stable host ABI, and Exact's
  public runtime surface is Hermes-only by decision.

The protocol does not know what produced the opcodes; Contract and the React
reconciler are peers. **The strategic bet is therefore the Exact kernel and
protocol as Expose's UI substrate — not Contract adoption per se.** The bet
survives even if most developers arrive via the React adapter.

## Decision 1: Exact primary, Expo secondary but first-class

**The two tiers, architecturally:**

- **Primary (Exact) tier:** apps authored in Contract, or in React/Solid/
  Vue/Svelte through Exact's adapters, executing against the Exact kernel;
  presented on Expose by the Exact renderer host (opcodes → Skia/Vulkan →
  compositor layer transactions). Expo SDK native modules are usable inside
  these apps via Exact RFC 0079's module adapter.
- **Secondary (Expo) tier:** existing Expo/React Native apps run **as React
  Native apps** — Hermes, Fabric renderer, Yoga layout — on an Expose RN
  host. Their UI does not execute on the Exact kernel. The Fabric/Yoga
  bring-up is therefore a **committed cost of this decision**, not a cost it
  avoids; its first bounded slice already exists as LLP 0138 Workstream C's
  Hermes/Fabric integration gate, which this decision re-labels as Expo-tier
  evidence and otherwise leaves untouched.

What the tiers **share** is Expose's framework-neutral platform surface:
system service contracts and the capability broker (LLP 0021), signed
`.xpk` packaging and lifecycle, the LLP 0008 compositor/motion contract,
and the semantic-tree obligations of LLP 0069/0023. Equal distribution and
capability-broker standing follows from sharing those contracts, not from
sharing a kernel.

**What "primary" means concretely:**

- System UI and built-in apps (LLP 0036) are authored in Exact (Contract),
  or Exact Native where the surface warrants it, with one or two built-ins
  deliberately shipped through the Expo tier to keep it honest.
- **Expose system APIs are framework-neutral service contracts first.** The
  canonical platform authority is the Expose service IDL/wire/capability
  contract, not any framework's API (this preserves LLP 0023's Introspection
  Service as the canonical agent surface and LLP 0024's runtime-neutrality
  rule). Exact module bindings over those contracts are authored first; the
  Expo SDK adapters bind the **same** native service implementations.
- New platform capabilities debut on the Exact binding; the Expo binding
  follows within the same release wherever feasible.

**Why:**

- **Sovereignty.** The primary UI layer of the OS should not have its roadmap
  owned by Meta. React Native's priorities will always be Meta's apps on
  iOS/Android, never Expose's compositor. Exact is ours.
- **Technical fit.** Exact's kernel emits absolute frames; the Expose Exact
  host is opcodes → Skia/Vulkan → compositor layer transactions, with no
  platform-view indirection. Note the honest scope: both tiers need a new
  host on Expose (Exact's current Android host is JVM Views, which Expose
  does not have; the Expo tier needs the Fabric/Yoga host above). The claim
  that the Exact host is the cheaper, cleaner build is a hypothesis to be
  validated by the time-boxed host vertical and comparative estimates in
  Decision 2's adoption ladder — not a settled fact.
- **Agent-native alignment.** Exact supplies strong app-local primitives —
  semantics tree, contract verification, structured agent API — that match
  the shape LLP 0069 already mandates (it borrowed the pattern from Exact
  RFC 0074). This is alignment, not a free implementation: Expose's
  Introspection Service (LLP 0023) remains the canonical, capability-brokered
  agent surface; Expose remains authoritative for observed geometry, focus,
  protected-state redaction, provenance, and authorization; Exact's agent
  API on production Expose is a brokered façade, never a bypass; and per
  LLP 0024 §Runtime neutrality, Exact apps get **no uniquely privileged
  assistant lane**. Exact tooling must emit the same signed action
  manifests and prepare/commit flows as every other runtime. For the Expo
  tier, Exact LLP 0380 (runtime-owned agent semantics for Expo/RN) is the
  designated parity bridge so agent-native quality is tracked across tiers,
  not assumed.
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
default. The standing gate, defined:

- **Corpus:** one named, real published Expo app (selected when the RN host
  first renders; recorded here by amendment) **plus** a synthetic capability
  matrix covering RN core components and the top community native modules
  (at minimum: reanimated, gesture-handler, screens, svg, async-storage).
  The real app catches ecosystem reality; the matrix localizes regressions.
- **Pinning:** the gate names supported Expo SDK / React Native versions;
  "first-class" is a versioned conformance surface with documented
  exclusions, not an unbounded promise. Community modules outside the
  supported set follow a port-on-demand policy with a public exclusion list.
- **Meaning of "runs unchanged":** the pinned app installs from its
  published bundle and passes its golden-interaction fixtures (LLP 0010
  style) on Expose with no source changes.
- **Evaluation:** continuously in CI once the RN host exists; tracked as a
  v1-class milestone before that. If the gate is missed, this decision's
  premise is impaired and it comes back for review.

## Decision 2: System shell in Exact Native

Shell processes are always-resident, boot- and wake-critical,
latency-sensitive, and have no need for the npm ecosystem — the ideal
customer for the no-JS tier. The cost model, stated precisely: a JS runtime
in a shell surface pays engine initialization and bundle parse on **cold
boot and process restart**, and a persistent JS heap in **steady-state
residency**; warm wake of a frozen resident process (LLP 0016's iOS-style
lifecycle) does not re-pay startup, so the always-resident claim is about
memory, and the startup claim is about cold paths. Both are benchmark
obligations, not assumptions. Expose's founding position is "no JVM tax";
the shell must not recreate a JS tax. This generalizes LLP 0014's keyboard
reasoning to the whole shell.

**Hosting model — two modes, per-surface:**

- **Compositor-embedded Exact kernel instances** for input- and
  boot-critical surfaces: status bar, lock screen, notification shade,
  quick settings, incoming-call UI, and the system keyboard. These are
  in-process with the compositor, preserving LLP 0014 option 1's zero-IPC
  claim for the keyboard verbatim. The embedding contract — malformed
  surface state resets the surface, never the compositor; kernel faults are
  contained per-instance; reload is surface-scoped — is part of the renderer
  host design (open question 2). "Rust processes" in the Summary means the
  compositor process plus the separate processes below; the keyboard is not
  an out-of-process producer.
- **Separate Exact Native processes** for the launcher and setup wizard —
  ordinary process isolation, capability-scoped, restartable without
  compositor involvement.
- **Not shell at all:** the Settings app proper is an ordinary Exact app
  (LLP 0036). The earlier "settings-class surfaces" phrasing meant quick
  settings and system dialogs; those are shell, the Settings app is not.

A per-surface disposition table (process boundary, residency/freeze policy,
privilege set, crash containment, boot/unlock criticality, bootstrap
substitute) belongs to the shell implementation plan that follows this
decision; producing it is an obligation this decision creates. A **minimal
recovery shell** — boot diagnostics, unlock, critical prompts, safe restart —
must exist independent of the full Exact application stack.

**Guardrails:**

- **Benchmark, don't assume.** Measured on the bench ladder with paired
  baselines in the spirit of Exact LLP 0331 §9.4: same shell surface in
  Exact Native vs. a Hermes-hosted equivalent, separated by scenario class
  (cold boot, process restart, warm resume, first interaction, steady-state
  residency), measuring PSS/private-dirty and peak heap (not RSS alone),
  time-to-first-frame, and time-to-first-input. The numbers are the
  marketing; they must exist. LLP 0138 Workstream C's Hermes/Fabric slice
  doubles as the paired baseline — no throwaway comparator needed.
- **Adoption ladder, not a date.** The shell commitment hardens on evidence
  classes, roughly Exact 0332's M1/M5/M6/M8 spread, not on M0–M2 alone
  (M0–M2 prove governance, one Apple presenter, and placement-neutral
  Hello World — necessary but nowhere near shell-grade):
  1. a **time-boxed Expose renderer-host vertical** proving text, input,
     focus, accessibility, semantic/action commits, lifecycle, and one
     LLP 0008 motion transaction — with published comparative work
     estimates for the Exact host vs. the Fabric host while both are fresh;
  2. producer-neutral presentation plus distributable **no-Hermes
     packaging** (Exact M5-class evidence);
  3. mobile text/IME, accessibility, lifecycle, and security evidence on a
     physical device (Exact M6-class);
  4. crash/recovery behavior and representative shell verticals before any
     production-shell hardening.
- **Reset discipline.** LLP 0137/0138 are *mostly* below this layer, not
  wholly: Workstream C's bounded Hermes/Fabric gate is now Expo-tier
  evidence for this decision and proceeds unchanged. No Exact
  implementation work enters the reset window without an authorized
  successor Plan; until then this decision is direction, not a bring-up
  dependency.

## Decision 3: Compositor-native motion is the no-JS motion story

Shell surfaces are the most gesture- and transition-heavy code in the OS, and
Exact's Motion system depends on a Hermes-hosted worklet runtime that no-JS
profiles exclude. Rather than building a native worklet runtime, Expose
closes the gap with the architecture it already chose: LLP 0008's
compositor-owned motion descriptors, springs, and gesture ownership. Exact
Native surfaces declare motion; the compositor executes it; no per-frame
app-side code runs at all. This makes LLP 0008 a framework-neutral contract
with Exact and Expo as co-equal clients.

**Coverage bar — fail-closed is not acceptable for essential shell
interactions.** For ordinary apps, gating off an unsupported worklet feature
(Exact LLP 0331 §5.4) is fine. For the launcher, keyboard, lock screen, and
notification shade, silently losing an interaction is not. This decision
therefore requires:

- a **versioned Exact-Motion → LLP 0008 mapping matrix** classifying each
  feature as supported / projected / degraded / rejected;
- an enumerated set of **mandatory shell interactions** that must be proven
  on the no-JS path: launcher/home gestures, task switching, shade and
  quick-settings drag, keyboard show/hide with animated hit-testing,
  lock and incoming-call transitions, gesture interruption, rotation/resize,
  behavior under app-runtime stall, and Reduce Motion;
- for every mandatory interaction the matrix cannot support: a native
  fallback, or that surface's no-JS promotion is blocked;
- **conformance fixtures** extending LLP 0010's golden interactions, in
  which the same motion descriptors committed by an Exact Native surface,
  an Exact app, and an Expo/Fabric app must produce identical compositor
  behavior — making "co-equal clients" a tested property, not a slogan.

## Open questions

1. **Execution profiles and runtime hosting for the app tier.** Three
   separate choices, previously conflated: (a) the execution profile —
   Contract Native/no-JS, Contract-on-JS, React-through-Exact, or Expo/RN;
   (b) the runtime host layer for the JS profiles — reuse ibex (which
   embeds Hermes behind Exact's host ABI) or an Expose-owned direct Hermes
   embedding; (c) the engine inside that layer — Hermes today, any V8 move
   separately gated (LLP 0062). "Hermes vs. ibex" is not an engine choice.
   Consequences flow to app bundles, AOT/HBC artifacts and cache keys
   (LLP 0032), and per-app isolation. The no-JS profile stays outside the
   engine decision entirely.
2. **The Expose Exact renderer host: ownership and trust contract.** Which
   repo owns it; how its obligations register in Exact's ledger (Exact
   LLP 0331 §13) and how Exact-side spec amendments propagate back into
   Expose planning (bidirectional). The host is a large untrusted-input
   boundary, not a small adapter: it needs protocol/feature negotiation,
   exhaustive opcode validation, shared-memory object lifetime rules,
   quotas/queue bounds/backpressure, app identity binding, per-surface crash
   containment (including the compositor-embedded mode of Decision 2),
   fuzzing, and named ABI + security-response ownership. Cross-repo Exact
   artifacts that ship in Expose images must come under LLP 0140's
   portability checks (ISA matrix, container metrics) regardless of which
   repository builds them.
3. **Motion descriptor mapping** — the matrix and mandatory-interaction
   proofs of Decision 3.
4. **Expo tier conformance details** — final canary-app selection, the
   synthetic matrix contents, supported-version cadence, and the
   community-module exclusion list (Decision 1's guardrail).
5. **Exact module bindings ↔ capability broker.** How Exact's module system
   composes with broker-issued leases, Binder-based caller identity, and
   revocation (LLP 0021, LLP 0023) so that framework bindings cannot widen
   authority — the largest new API-architecture surface this decision
   creates.
6. **Shell semantics flow.** How per-instance Exact semantics trees (both
   hosting modes) commit atomically into the compositor's authoritative
   semantic tree (LLP 0069/0071), preserving the accessibility-is-the-base-
   layer rule for shell surfaces.

## Amendment ledger

**2026-07-22 (r1):** LLP 0002 (summary, layer diagram, app paths, §5
reframed, stale "layout engine" description corrected); LLP 0016 (app
framework + system shell working-direction entries); LLP 0008 (framework-
neutral scope, Exact Native relationship section, retitled); LLP 0014
(keyboard direction note); LLP 0036 ("Dogfood the SDK" → Exact-first with
deliberate Expo-path built-ins); LLP 0062 (app-tier scope note, ibex);
LLP 0069 (Exact as app-level semantic substrate).

**2026-07-23 (r2):** LLP 0002 (§5 Expo-tier corrected to RN-host
architecture; Phase 1 launcher line labeled bootstrap); LLP 0014 (keyboard
hosting clarified as compositor-embedded, open question 2 resolved);
LLP 0016 (tier-architecture wording aligned); LLP 0036 (Home and Settings
entries moved off "Expo app" wording); LLP 0062 (ibex re-characterized as
Hermes-embedding runtime layer, not an engine candidate); LLP 0031
(direction note: stale layout-successor framing); LLP 0073 (direction note:
five-tier table's "Exact-optimized Expo" Tier 1 wording predates this
decision).
