# LLP 0141: Exact as Primary UI Framework; Exact Native System Shell

**Type:** Decision
**Status:** Draft
**Systems:** OS, Runtime, Graphics, Compositor, SDK, Apps, AI
**Author:** Charlie Cheever / Claude
**Date:** 2026-07-22
**Revised:** 2026-07-23 (r3 — round-2 llp-super-refine feedback applied; artifacts at
`llp/reviews/0141-exact-primary-ui-and-exact-native-shell.{fable,codex}.md`.
Substance: compositor-embedding demoted to a keyboard-only provisional
default with a fault taxonomy replacing the per-instance containment
promise (reconciled with Exact 0331 §5.5 panic=abort; IME engine libraries
and adversarial-content surfaces barred from the compositor process;
recovery shell required outside the Exact renderer failure domain);
Workstream C re-scoped to "seeds the substrate" with comparator
construction assigned to the shell plan, plus one permanently dual-built
surface; Decision 1 given its own falsification/review triggers and three
independently gated evidence programs with precommitted outcomes;
React-through-Exact allowed for built-ins where Contract is incomplete;
Exact RFC 0079 adapter re-stated as Draft/partial with its own promotion
gate; LLP 0380 re-stated as Review/externally-gated with an Expose-owned
parity floor; Motion/Hermes dependency corrected (declarative context is
Rust, zero JS per frame; only custom worklets need Hermes); agent-API
claim qualified for no-JS profiles; LLP 0140 portability obligation made
conditional on its activation with an interim integration contract;
corpus residue fixed in 0002 (direction note, Motivation, Flutter
alternative, module-surface wording), 0008 (out-of-scope and alternatives),
0014 (IME isolation), 0016, 0036, 0069 (adapter-layer wording, stale open
question).)
(r2, 2026-07-23 — round-1 feedback: Expo tier made explicit as RN host on
platform contracts, not the Exact kernel; "supersedes" replaces "sharpens";
Expo gate defined; two-mode shell hosting; Settings reclassified; service
contracts made framework-neutral with LLP 0023/0024 authority preserved;
"for free" withdrawn; evidence-class adoption ladder; renderer-host trust
contract; motion coverage bar; cold/warm separated; ibex corrected.)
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
2. **The OS system shell is built in Exact Native** — Rust on the Exact
   kernel, no JavaScript runtime in shell surfaces — under the hosting
   model in Decision 2: separate Exact Native processes by default, with
   compositor-embedding a provisional, per-surface promotion that only the
   keyboard currently has a case for. The Settings app proper is an
   ordinary Exact app, not shell.
3. **Compositor-native motion (LLP 0008) is the designated no-JS motion story
   for Exact Native on Expose.** Exact's declarative motion context already
   runs in Rust with zero JavaScript per frame (Exact LLP 0297); what no-JS
   profiles lose is only the custom-worklet escape hatch, which is a Hermes
   instance (Exact LLP 0331 §5.4). On Expose, compositor-owned motion
   descriptors carry the declarative case and the coverage bar in Decision 3
   governs everything else.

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
- an agent API — tree inspection, annotated screenshots, hit-testing,
  structured interactions — on every running app in JS-hosted profiles;
  the agent server is JS-hosted today, so native semantics/witness export
  for no-JS profiles is open work (Exact LLP 0328/0332) and is part of this
  decision's renderer-host promotion gate;
- framework adapters — React, Solid, Vue, Svelte are peers on the same
  host-ops layer. Separately, Exact RFC 0079 proposes an Expo SDK
  **module** adapter (hosting `expo-modules-core` native modules inside
  Exact apps). That RFC is **Draft and partially implemented** — the
  shipped artifact is an API-compatibility shim covering roughly ten
  `expo-*` packages plus function/view-module spikes, not proven
  `expo-modules-core` hosting — and it does not render React Native UI,
  which Exact scopes out;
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
survives even if most developers arrive via the React adapter. Consistent
with that, built-in apps may ship React-through-Exact where Contract lacks a
needed capability; Contract dogfooding is the preferred default, not a
requirement of this decision.

## Decision 1: Exact primary, Expo secondary but first-class

**The two tiers, architecturally:**

- **Primary (Exact) tier:** apps authored in Contract, or in React/Solid/
  Vue/Svelte through Exact's adapters, executing against the Exact kernel;
  presented on Expose by the Exact renderer host (opcodes → Skia/Vulkan →
  compositor layer transactions). Expo SDK native modules inside these apps
  are the RFC 0079 adapter's job — see its promotion gate below; until that
  gate passes, Exact-tier apps use Expose's own module bindings.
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

- System UI and built-in apps (LLP 0036) are authored in Exact (Contract by
  preference, React-through-Exact where Contract is incomplete), or Exact
  Native where the surface warrants it, with one or two built-ins
  deliberately shipped through the Expo tier (Expose RN host) to keep it
  honest.
- **Expose system APIs are framework-neutral service contracts first.** The
  canonical platform authority is the Expose service IDL/wire/capability
  contract, not any framework's API (this preserves LLP 0023's Introspection
  Service as the canonical agent surface and LLP 0024's runtime-neutrality
  rule). Exact module bindings over those contracts are authored first; the
  Expo SDK adapters bind the **same** native service implementations.
- New platform capabilities debut on the Exact binding; the Expo binding
  follows within the same release wherever feasible, with exceptions
  recorded (capability, reason, owner, expiry) rather than accumulating
  silently.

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
  Decision 2's evidence programs — not a settled fact.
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
  tier, semantic/agent parity is an **Expose-owned obligation of the RN
  host** (its LLP 0069/0023 duties bind with or without upstream help);
  Exact LLP 0380 — currently in Review, and advancing only if a named Expo
  authority approves it — is candidate design input for that bridge, not a
  dependency.
- **The AI-authoring thesis.** The expected marginal Expose developer is an
  agent, not a human learning a framework. Contract is designed for that:
  machine-checkable contracts, a compiler and verifier loop that lets an
  agent prove its change, prompt-as-test (Exact RFC 0015), and a paved-path
  capabilities guide written for agent consumption. The ecosystem moat
  ("millions know React") matters less when authorship is delegated — and the
  React adapter keeps that moat available anyway. The honest pitch is "AI
  writes it, you can verify it," not "nobody has to learn anything." This
  thesis is itself measured, not assumed: evidence program 1 below includes
  blind agent change/repair tasks with verifier-accuracy scoring.

**Guardrail — the Expo tier must stay genuinely good.** LLP 0002's viability
argument leaned on the existing Expo ecosystem, and demoted tiers rot by
default. The standing gate, defined:

- **Corpus:** one named, real published Expo app (selected when the RN host
  first renders; recorded here by amendment) **plus** a synthetic capability
  matrix covering RN core components and the top community native modules
  (at minimum: reanimated, gesture-handler, screens, svg, async-storage).
  The real app catches ecosystem reality; the matrix localizes regressions
  and doubles as the RN host's conformance suite.
- **Pinning:** the gate names supported Expo SDK / React Native versions;
  "first-class" is a versioned conformance surface with documented
  exclusions, not an unbounded promise. Community modules outside the
  supported set follow a port-on-demand policy with a public exclusion list.
- **Meaning of "runs unchanged":** the pinned app installs from its
  published bundle (a named artifact at a named version — the gate pins a
  bundle, not a moving OTA stream; re-pinning cadence is open question 4)
  and passes its golden-interaction fixtures (LLP 0010 style, authored and
  maintained by the Expo-tier owner, not the third-party developer) on
  Expose with no source changes.
- **Evaluation:** continuously in CI once the RN host exists; tracked as a
  v1-class milestone before that. If the gate is missed, this decision's
  premise is impaired and it comes back for review.

**Gate — the RFC 0079 module adapter earns its place separately.** Before
Decision 1 treats Expo SDK modules inside Exact apps as available, the
adapter needs its own promotion evidence: a pinned `expo-modules-core`
version, a named supported-module set, real host evidence on at least one
mobile platform, view-module coverage beyond the current spike, upstream
upgrade tests, and proof that the adapter cannot widen broker-issued
authority. This gate is distinct from the Expo-tier canary gate above.

**Review triggers — what reopens Decision 1 itself.** Symmetric to the Expo
gate, any of the following brings the Exact-primary designation back for
owner review rather than letting it harden by default:

- the time-boxed renderer-host vertical's published comparative estimates
  decisively favor the Fabric host;
- evidence program 1 (below) fails its pass bars — representative-app
  viability or agent-authoring results — with the precommitted fallback
  being React-through-Exact for affected built-ins or reopening the
  designation;
- Exact's Contract burn-down or M5/M6-class evidence (no-Hermes packaging;
  mobile IME/accessibility/lifecycle) has not landed by the horizon the
  successor Plan sets when it schedules shell work.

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

**Hosting model.** The default for every shell surface is a **separate
Exact Native process** — ordinary process isolation, capability-scoped,
restartable without compositor involvement. **Compositor-embedding is a
per-surface promotion, not a default**, and currently only the keyboard has
an earned case for it (LLP 0014's zero-IPC touch-delivery rationale).

The fault model must be stated honestly, because Exact's accepted embedded
contract works against casual embedding: under Exact LLP 0331 §5.5, a Rust
panic or abort in embedded placement terminates the containing process, and
release builds compile with `panic = "abort"`. A logical instance reset can
contain **recoverable protocol/state errors** (malformed transactions,
contract violations — surface-scoped reset); it cannot contain
**process-fatal faults** (panic/abort, memory corruption, OOM, deadlock,
native-library failure). Embedding a surface therefore imports its fault
domain into the compositor. Consequently:

- a surface is promoted to compositor-embedded only via the per-surface
  disposition table, with a measured latency justification (the way the
  keyboard earned it in LLP 0014) **and** fault-injection evidence
  (malformed input, panic/abort, memory fault, exhaustion, hang) showing
  the residual in-compositor code is a minimal audited microhost — with
  bounded compositor restart accepted and tested for what remains;
- **untrusted-content decoding and third-party native libraries never run
  in the compositor process.** This includes LLP 0014's CJK IME engines
  (libpinyin, Rime, Mozc/libkkc, libhangul), which run in an isolated,
  restartable IME service even if the keyboard's render/input surface is
  embedded, and notification/call surfaces' handling of adversarial
  strings, images, and actions;
- the **minimal recovery shell** — boot diagnostics, unlock, critical
  prompts, safe restart — must sit **outside the Exact renderer and kernel
  failure domain entirely** (its own trusted computing base), not merely
  outside the full application stack. It is also a strong candidate for
  the first Exact Native production vertical: small, boot-critical, no-JS
  by construction.

The **per-surface disposition table** (process boundary, residency/freeze
policy, privilege set, crash containment, boot/unlock criticality, latency
budget and justification, bootstrap substitute) is an obligation this
decision creates, owned by the shell implementation plan that follows it.
Its scope includes the surfaces named here (status bar, lock screen,
notification shade, quick settings, incoming call, keyboard, launcher,
setup wizard) **and** the system surfaces this document has not assigned:
task switcher, share sheet, permission and biometric prompts, emergency UI,
secure attention, and volume/power UI (LLP 0036 §System Surfaces). The
Settings app proper is an ordinary Exact app, not shell.

**Guardrails:**

- **Benchmark, don't assume.** Measured on the bench ladder with paired
  baselines in the spirit of Exact LLP 0331 §9.4: same shell surface in
  Exact Native vs. a Hermes-hosted equivalent, separated by scenario class
  (cold boot, process restart, warm resume, first interaction, steady-state
  residency), measuring PSS/private-dirty and peak heap (not RSS alone),
  compositor-attributed memory for any embedded instance, time-to-first-
  frame, time-to-first-input, and binary/flash size, with energy per task
  tracked where the bench supports it. The numbers are the marketing; they
  must exist. LLP 0138 Workstream C **seeds the Hermes/Fabric substrate**
  these baselines need; it does not supply the comparators themselves —
  building the Hermes-hosted twins is scoped work owned by the shell
  implementation plan. One surface (quick settings is the candidate) stays
  **permanently dual-built** as the living paired benchmark.
- **Evidence programs, independently gated.** Promotion runs on three
  separate programs, each with an owner, timebox, behavioral and
  quantitative pass bars, a matched comparator wherever a performance claim
  is made, and precommitted outcomes (proceed / React-through-Exact for
  affected built-ins / keep the surface isolated or Hermes-hosted / reopen
  the relevant decision):
  1. **Exact app-tier viability:** representative ordinary apps (forms, a
     virtualized feed, media, navigation, IME interaction, background
     service calls) plus blind agent change/repair tasks scoring verifier
     accuracy — this is where the AI-authoring thesis is measured;
  2. **Shell and recovery viability:** the time-boxed Expose renderer-host
     vertical (text, input, focus, accessibility, semantic/action commits
     into the Introspection Service, lifecycle, one LLP 0008 motion
     transaction — rendering the same Hello-World-class surface through the
     RN host in the same session for one immediate paired data point),
     then no-Hermes packaging (Exact M5-class), mobile IME/accessibility/
     lifecycle/security evidence on a physical device (M6-class), and
     crash/recovery behavior including the fault-injection suite above;
  3. **Expo-tier conformance:** the standing gate and synthetic matrix of
     Decision 1, running continuously.
- **Reset discipline.** LLP 0137/0138 are *mostly* below this layer, not
  wholly: Workstream C's bounded Hermes/Fabric gate is now Expo-tier
  evidence for this decision and proceeds unchanged. No Exact
  implementation work enters the reset window without an authorized
  successor Plan; until then this decision is direction, not a bring-up
  dependency.
- **Cross-repo integration.** Once LLP 0140 (currently in Review) activates,
  Exact artifacts shipped in Expose images come under its portability
  checks (ISA matrix, container metrics) regardless of which repository
  builds them. Until then, the successor Plan defines the interim
  integration contract: pinned Exact commit and kernel/protocol versions,
  renderer-host ABI, runtime profile, reproducible-build provenance, a
  security-response owner, and the CI job that blocks incompatible Exact
  artifacts from entering an Expose image.

## Decision 3: Compositor-native motion is the no-JS motion story

Shell surfaces are the most gesture- and transition-heavy code in the OS.
The dependency picture, stated precisely (Exact LLP 0297): Exact's
**declarative motion context — transitions, recognizers, drivers, bindings,
constraint fast paths — runs in Rust with zero JavaScript per frame.** Only
the **custom-worklet escape hatch** is a Hermes instance, and that is what
no-JS profiles gate off (Exact LLP 0331 §5.4). So the gap this decision
closes is narrower than "motion needs JS": Expose must carry the
declarative case natively and decide what happens to genuinely worklet-only
behavior. LLP 0008's compositor-owned motion descriptors, springs, and
gesture ownership do the former; Exact Native surfaces declare motion, the
compositor executes it, and no per-frame app-side code runs. This makes
LLP 0008 a framework-neutral contract with Exact and Expo as co-equal
clients.

**Coverage bar — fail-closed is not acceptable for essential shell
interactions.** For ordinary apps, gating off an unsupported worklet feature
is fine. For the launcher, keyboard, lock screen, and notification shade,
silently losing an interaction is not. This decision therefore requires:

- a **versioned Exact-Motion → LLP 0008 mapping matrix** that first
  separates declarative-native features (expected to map directly) from
  genuinely worklet-only features, classifying each as supported /
  projected / degraded / rejected;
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
   embedding — including whether the Expo tier's Hermes is OS-provided or
   app-bundled, and whether that answer differs from the Exact tier's;
   (c) the engine inside that layer — Hermes today, any V8 move separately
   gated (LLP 0062). "Hermes vs. ibex" is not an engine choice.
   Consequences flow to app bundles, AOT/HBC artifacts and cache keys
   (LLP 0032), and per-app isolation. The no-JS profile stays outside the
   engine decision entirely.
2. **The Expose Exact renderer host: ownership and trust contract.** Which
   repo owns it; how its obligations register in Exact's ledger (Exact
   LLP 0331 §13) and how Exact-side spec amendments propagate back into
   Expose planning (bidirectional); the Exact version-pinning and
   release-train contract for Expose images (ABI cadence, security-fix
   propagation, who arbitrates when Exact product milestones conflict with
   Expose shell needs). The host is a large untrusted-input boundary, not a
   small adapter: it needs protocol/feature negotiation, exhaustive opcode
   validation, shared-memory object lifetime rules, quotas/queue bounds/
   backpressure, app identity binding, per-surface crash containment
   consistent with Decision 2's fault taxonomy, fuzzing, and named ABI +
   security-response ownership. Native no-JS export of semantics and
   witnesses into the Introspection Service is part of this host's
   promotion gate.
3. **Motion descriptor mapping** — the matrix and mandatory-interaction
   proofs of Decision 3.
4. **Expo tier conformance details** — final canary-app selection and
   bundle re-pinning cadence against the app's own OTA updates, the
   synthetic matrix contents, supported-version cadence and maximum lag,
   the community-module exclusion list, fixture ownership (Expose-side),
   and the recurring staffing/security budget for maintaining two renderer
   hosts — including what happens when RN/Expo release cadence exceeds it.
5. **Exact module bindings ↔ capability broker.** How Exact's module system
   composes with broker-issued leases, Binder-based caller identity, and
   revocation (LLP 0021, LLP 0023) so that framework bindings cannot widen
   authority — across both in-process and IPC placements — the largest new
   API-architecture surface this decision creates.
6. **Shell semantics flow.** How per-instance Exact semantics trees (both
   hosting modes) commit atomically into the compositor's authoritative
   semantic tree (LLP 0069/0071), preserving the accessibility-is-the-base-
   layer rule for shell surfaces.
7. **Public positioning.** When and how the Expo-secondary framing is
   communicated, sequenced against LLP 0138's product-channel Decision —
   the ecosystem LLP 0002's viability argument leaned on is the audience
   most sensitive to this change.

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
hosting clarified, open question 2 resolved); LLP 0016 (tier-architecture
wording aligned); LLP 0036 (Home and Settings entries moved off "Expo app"
wording); LLP 0062 (ibex re-characterized); LLP 0031 (direction note);
LLP 0073 (direction note).

**2026-07-23 (r3):** LLP 0002 (direction note's residual "same kernel"
claim fixed; Motivation and Flutter-alternative passages marked superseded;
§5 module-surface wording made framework-neutral); LLP 0008 (out-of-scope
"non-Expo apps" line and "privileged path" alternative reconciled with
framework-neutral scope); LLP 0014 (IME engines relocated to an isolated
service under the r3 fault model; direction note updated); LLP 0016 (Expo
SDK adapter entry rewired to framework-neutral service contracts); LLP 0036
(Principle 3 "through the adapter" → "through the Expo tier"); LLP 0069
(direction note's "same adapter layer" wording corrected to the RN host's
own semantic producer; stale Exact-integration open question updated).
