# LLP 0141: Exact as Primary UI Framework

**Type:** Decision
**Status:** Active
**Systems:** OS, Runtime, Graphics, Compositor, SDK, Apps, AI
**Author:** Charlie Cheever / Claude
**Date:** 2026-07-22
**Revised:** 2026-07-25 (r7 — record exact-blob owner acceptance of LLP 0143;
integration-input admission, implementation, and host evidence remain; no
renderer maturity claim changed.)
(r3, 2026-07-23 — round-2 llp-super-refine feedback applied; artifacts at
`llp/reviews/0141-exact-primary-ui-and-exact-native-shell.{fable,codex}.md`.
Substance: compositor-embedding demoted to a keyboard-only provisional
default with a fault taxonomy replacing the per-instance containment
promise (reconciled with Exact 0331 §5.5 panic=abort; IME engine libraries
and adversarial-content surfaces barred from the compositor process;
recovery shell required outside the Exact renderer failure domain);
Workstream C re-scoped to "seeds the substrate" with comparator
construction assigned to the shell plan, plus one then-required permanently
dual-built surface (removed by r4); Decision 1 given its own
falsification/review triggers and three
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
**Related:** LLP 0002, LLP 0004, LLP 0007, LLP 0008, LLP 0010, LLP 0014, LLP 0016, LLP 0021, LLP 0023, LLP 0024, LLP 0031, LLP 0032, LLP 0036, LLP 0062, LLP 0069, LLP 0071, LLP 0073, LLP 0137, LLP 0138, LLP 0140, LLP 0143, LLP 0144; Exact repo: LLP 0175, LLP 0180, LLP 0297, LLP 0328, LLP 0331, LLP 0332, LLP 0333, LLP 0334, LLP 0380, RFC 0079, RFC 0080

> **Activated 2026-07-25.** Charlie Cheever gave the direct owner instruction:
> “Exact is going to be the official way to make stuff for Expose.
> Expo/React Native will be a secondary option. … I want to make Exact primary
> and the focus here. Exact Native will be useful in building the operating
> system.” He then explicitly authorized updating the LLP corpus so that this
> direction permeates the project. This activates the owner-settled strategic
> decision recorded here: Exact is Expose's official and primary UI/app
> framework; Expo/React Native is an optional secondary compatibility tier;
> core Expose/Exact releases do not wait on an Expo implementation.
>
> The owner's statement that Exact Native will be useful establishes it as
> the preferred OS-UI substrate to investigate, but it does **not** accept the
> prior Draft's blanket shell mandate, process-placement choices, recovery
> topology, or compositor-motion mapping. Those proposals moved to Draft
> LLP 0144. The unfinished renderer host is separately evidence-gated; Draft
> LLP 0143 is non-operative. Exact commit
> `fc8775a9a5abed8cbcb9a64b2d4803f8cfe8ff4f` now satisfies its prior
> public-API precondition, but the amended Plan, integration inputs, and host
> evidence still require their own review/admission and owner acceptance.

## Summary

One active strategic decision:

1. **Exact is the official and primary UI framework for Expose apps.**
   Expo/React Native
   moves from primary to a **secondary, first-class compatibility tier when
   a release elects to support and claim it**. This **supersedes**
   LLP 0002's Expo-primary framework choice, resolving its "Expo/Exact"
   ambiguity in Exact's favor — most of the pre-amendment corpus was
   unambiguously Expo-primary, and the record should not undersell the
   change. The two tiers have distinct execution architectures (see
   Decision 1); what they share is Expose's framework-neutral platform
   contracts, not the Exact kernel. Core Expose and Exact releases are
   independently releasable and do not wait for Expo conformance.
The proposed Exact Native system-UI, containment, recovery, and motion design
is deliberately outside this Active decision. Draft LLP 0144 owns it.

## Activation settles direction, not maturity

`Active` means new planning and implementation use Exact as the primary UI/app
substrate and do not make Expo/React Native a core-release prerequisite.
Production promotion is still earned capability by capability. Activation
does not claim that the Expose renderer host, Exact Native system UI, an Expo
host, or any Exact milestone is complete. Each release states the evidence
class it has actually achieved and fails closed on unsupported features.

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

## Decision: Exact primary, Expo optional secondary compatibility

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
  bring-up becomes a committed cost only for a release that activates and
  claims the Expo compatibility tier. It is not on the critical path for
  core Expose/Exact releases. LLP 0138 Workstream C's bounded Hermes/Fabric
  gate is frozen Expo-tier research evidence with its Outcome 2 recorded in
  that Plan's 2026-07-25 addendum.

What the tiers **share** is Expose's framework-neutral platform surface:
system service contracts and the capability broker (LLP 0021), signed
`.xpk` packaging and lifecycle, the LLP 0008 compositor/motion contract,
and the semantic-tree obligations of LLP 0069/0023. Equal distribution and
capability-broker standing follows from sharing those contracts, not from
sharing a kernel.

**What "primary" means concretely:**

- Ordinary built-in apps (LLP 0036) are authored in Exact (Contract by
  preference, React-through-Exact where Contract is incomplete). Exact Native
  is the preferred system-UI substrate to investigate, but its surface and
  placement rules remain Draft LLP 0144 proposals. A built-in Expo canary is
  required only for a release that activates and claims Expo compatibility;
  there is no unconditional dual-build obligation.
- **Expose system APIs are framework-neutral service contracts first.** The
  canonical platform authority is the Expose service IDL/wire/capability
  contract, not any framework's API (this preserves LLP 0023's Introspection
  Service as the canonical agent surface and LLP 0024's runtime-neutrality
  rule). Exact module bindings over those contracts are authored first; the
  Expo SDK adapters bind the **same** native service implementations.
- New platform capabilities debut on the Exact binding. An activated Expo
  compatibility profile publishes its own versioned capability matrix,
  exclusions, owner, and update cadence; it does not hold the core release
  until parity is available.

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
  validated by a time-boxed host vertical, not a settled fact. Accepted LLP
  0143 records the first bounded vertical. Its pin-local streaming API,
  independent reviews, owner acceptance, and operational grants are now
  present; exact-byte integration-input admission, implementation, and host
  evidence remain.
- **Agent-native alignment.** Exact supplies strong app-local primitives —
  semantics tree and contract verification — that match
  the shape LLP 0069 already mandates (it borrowed the pattern from Exact
  RFC 0074). This is alignment, not a free implementation: Expose's
  Introspection Service (LLP 0023) remains the canonical, capability-brokered
  agent surface; Expose remains authoritative for observed geometry, focus,
  protected-state redaction, provenance, and authorization; Exact's agent
  API on production Expose is a brokered façade, never a bypass; and per
  LLP 0024 §Runtime neutrality, Exact apps get **no uniquely privileged
  assistant lane**. Exact tooling must emit the same signed action
  manifests and prepare/commit flows as every other runtime. Exact's current
  structured agent server is JS-hosted; native no-JS semantics/witness export
  remains an evidence-gated integration requirement, not a feature inherited
  automatically. For the Expo tier, semantic/agent parity is an
  **Expose-owned obligation of the RN host** (its LLP 0069/0023 duties bind
  with or without upstream help);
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
  thesis is measured rather than assumed; a successor evidence plan must
  include blind agent change/repair tasks with verifier-accuracy scoring.

**Conditional guardrail — an Expo compatibility claim must be real.** LLP
0002's viability argument leaned on the existing Expo ecosystem, and
unmaintained compatibility claims rot by default. Therefore any release,
image, or public support statement that claims Expo compatibility activates
this gate:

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
- **Evaluation:** continuously in CI for every release train that activates
  the Expo tier. If the gate is missed, that release loses or narrows its
  Expo compatibility claim. The miss does not block a core Expose/Exact
  release and does not by itself reopen the Exact-primary designation.

**Gate — the RFC 0079 module adapter earns its place separately.** Before
Decision 1 treats Expo SDK modules inside Exact apps as available, the
adapter needs its own promotion evidence: a pinned `expo-modules-core`
version, a named supported-module set, real host evidence on at least one
mobile platform, view-module coverage beyond the current spike, upstream
upgrade tests, and proof that the adapter cannot widen broker-issued
authority. This gate is distinct from the Expo-tier canary gate above.

**Review triggers — what reopens Decision 1 itself.** Any of the following
brings the Exact-primary designation back for owner review rather than
letting it harden by default:

- the time-boxed renderer-host vertical cannot meet its precommitted
  functional, security, or absolute resource bars;
- a successor representative-app or agent-authoring evidence plan fails its
  precommitted viability/verifier bars, with the fallback being
  React-through-Exact for affected built-ins or reopening the designation;
- Exact's Contract burn-down or mobile app-host
  accessibility/lifecycle/security evidence has not landed by the horizon a
  successor product Plan sets.

## Exact Native system-UI follow-on

The owner has identified Exact Native as useful for building the operating
system, but has not accepted a blanket system-shell architecture. Draft
LLP 0144 now owns the proposed no-JS surface set, separate-process default,
keyboard-only embedding hypothesis, independent recovery boundary, motion
mapping, and per-surface promotion evidence. Those proposals are not normative
content of this Active Exact-primary decision.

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
   consistent with the applicable host Plan and Draft LLP 0144's proposed
   fault taxonomy, fuzzing, and named ABI +
   security-response ownership. Native no-JS export of semantics and
   witnesses into the Introspection Service is part of this host's
   promotion gate.
3. **Conditional Expo tier conformance details** — if a release elects to
   claim Expo compatibility: final canary-app selection and
   bundle re-pinning cadence against the app's own OTA updates, the
   synthetic matrix contents, supported-version cadence and maximum lag,
   the community-module exclusion list, fixture ownership (Expose-side),
   and the recurring staffing/security budget for the RN host — including
   what happens when RN/Expo release cadence exceeds it. These choices do
   not gate a core Expose/Exact release.
4. **Exact module bindings ↔ capability broker.** How Exact's module system
   composes with broker-issued leases, Binder-based caller identity, and
   revocation (LLP 0021, LLP 0023) so that framework bindings cannot widen
   authority — across both in-process and IPC placements — the largest new
   API-architecture surface this decision creates.
5. **Public positioning.** When and how any activated Expo compatibility
   profile is communicated, sequenced against LLP 0138's product-channel
   Decision — without implying that core Expose/Exact releases inherit its
   schedule.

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

**2026-07-25 (r4, activation):** Charlie Cheever activated the Exact-primary,
Expo-secondary direction with the direct owner instruction quoted in the
status note and explicitly authorized its corpus reconciliation. This made
core Expose/Exact releases independent of Expo conformance and made all Expo
support obligations claim-conditional.

**2026-07-25 (r5, scope correction):** The Active decision was narrowed to
the owner-settled Exact-primary / optional-Expo rule. The prior Draft's Exact
Native blanket shell mandate, process placement, recovery topology, and
motion requirements moved to new Draft LLP 0144 rather than being attributed
to the owner's more limited “will be useful” statement. LLP 0143 remains a
separate non-operative evidence Plan.

**2026-07-25 (r6, source/API reconciliation):** Exact commit
`fc8775a9a5abed8cbcb9a64b2d4803f8cfe8ff4f` landed the public streaming
session/action façade that LLP 0143 previously lacked. This removes that
source/API precondition only; Draft LLP 0143 still needs reviewed exact bytes,
owner acceptance, approved integration inputs, implementation, and host
evidence. The Active Exact-primary decision is otherwise unchanged.

**2026-07-25 (r7, LLP 0143 acceptance):** Charlie Cheever accepted exact
pre-acceptance blob `c0417a5ddb810bebbb71c2f82393273fde3f7535` after
independent Codex- and Fable-family `READY` verdicts and separately authorized
the bounded acquisition and `expo-build-1000` handoff. LLP 0143 is now
`Accepted`; exact-byte integration-input approval, implementation, and host
evidence remain.
