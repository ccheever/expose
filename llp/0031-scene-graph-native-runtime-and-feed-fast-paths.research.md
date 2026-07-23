# LLP 0031: Scene-Graph-Native Runtime and Feed Fast Paths

**Type:** Research
**Status:** Draft
**Systems:** Runtime, SDK, Compositor, Performance
**Author:** Charlie Cheever / Codex
**Date:** 2026-04-08
**Revised:** 2026-07-23
**Related:** LLP 0002, LLP 0007, LLP 0008, LLP 0010, LLP 0029, LLP 0030, LLP 0038, LLP 0141

> **Direction note (2026-07-23, LLP 0141):** This document's framing predates
> LLP 0141 and is stale in two ways: it describes Exact as "a successor to
> Yoga" (Exact is a full application framework whose Rust kernel is now
> Expose's primary UI substrate), and it assumes an Expo-primary app model
> (Expo is now the secondary tier, running Fabric/Yoga on an Expose RN
> host). The research itself — retained scene-graph fast paths for
> feed-class workloads — remains relevant, and largely describes properties
> the Exact kernel's opcode/absolute-frames pipeline provides by
> construction. Read it as prior art for the primary tier and as a
> performance direction for the Expo tier's Fabric host.

## Summary

This research document examines a more radical performance direction for Expose:

> Keep the Expo developer experience, but move much more of the actual UI runtime to a retained, scene-graph-native model optimized for the workloads that dominate phone feel.

The current architectural direction already removes major renderer/compositor overhead, but it still leaves a substantial app-side pipeline:

- React reconciliation
- Fabric shadow tree updates
- layout via Yoga or a successor such as Exact
- translation into positioned view trees or scene graph fragments

That pipeline may remain the limiting factor for the interactions Expose cares about most, especially:

- long-list scroll
- keyboard-driven editing
- warm resume
- app launch to first useful frame
- shared-element and sheet transitions under load

This document does not argue that Expose should immediately rewrite React Native. It argues that Expose should study where a deeper retained-mode runtime or a set of hot-path native primitives would buy far more perceived speed than a renderer-only rewrite, without casually turning Expose into an incompatible Expo fork.

## Why this matters

LLP 0007 focuses on the render-service side of the world. That is necessary. But if the app-side commit pipeline remains expensive, Expose can still end up with:

- a perfect compositor waiting on late app commits
- smooth shell motion over content that updates too slowly
- feed scrolling limited by layout churn, text remeasurement, and image decode
- warm resume that still has to rebuild too much state before it feels live

In other words:

> A faster compositor does not automatically imply a faster app runtime.

If Expose is willing to do significant rewrite work, the highest upside may come from attacking the hottest app-side workloads directly.

## The current likely bottleneck

LLP 0007's architectural diagram still includes:

- React component tree
- reconciliation
- Fabric shadow tree
- layout
- positioned view tree
- scene graph submission

That path is cleaner than Android's traditional stack, but it still contains substantial per-update work. It especially risks hurting the exact interactions LLP 0010 elevates:

- long-list scroll
- keyboard open and typing
- warm app launch
- suspend / resume

Phone UI performance is heavily dominated by a small number of recurring structures:

- feeds and lists
- text-heavy forms
- images in repeated cells
- sheets, modals, and navigation stacks
- toolbars, tab bars, and keyboards

Those structures are often more regular than the general React programming model suggests. That regularity is where Expose may be able to win.

## Research question

How much of Expose's visible UI should continue to flow through a general React Native commit path, and how much should become a retained-mode fast path with stronger platform semantics?

## Guardrails

This research should be constrained by three guardrails.

### 1. Preserve the Expo contract where possible

LLP 0002 says Expo is the primary app path and that Expo developers should be able to target Expose with minimal or zero changes. That means the default success case should still be:

- ordinary Expo apps run correctly on Expose
- performance improvements apply automatically where possible
- Expose-specific APIs are additive, not the only route to acceptable baseline quality

If a proposed fast path requires every serious app to be rewritten around Expose-only primitives, that is not "just an optimization." It is a platform fork and should be treated as such.

### 2. Public fast paths, not private cheats

If Expose introduces high-value primitives such as `Feed` or `NavigationStack`, they must be:

- public
- documented
- benchmarked
- available to third parties on the same terms as first-party apps

First-party dogfooding is good. First-party privilege masquerading as platform progress is not.

### 3. Semantic compatibility before speed

A retained fast path only counts as a win if it preserves the behavioral invariants app authors rely on. Performance cannot be evaluated in isolation from semantics.

## Candidate directions

### Direction A: Retained nodes beneath the React model

Keep the React programming model, but make the native runtime much more retained.

Possible properties:

- stable native node identities survive ordinary rerenders
- updates become small property diffs rather than subtree rebuilds
- text runs, image resources, and repeated cell geometry are cached aggressively
- layout re-executes only for truly affected subtrees

This is the least disruptive direction. It preserves the existing mental model while changing the runtime underneath it.

### Direction B: First-class hot-path primitives

Introduce a set of public Expose-native primitives for the highest-value workloads.

Examples:

- `Feed`
- `VirtualList`
- `MessageList`
- `RichTextBlock`
- `Sheet`
- `NavigationStack`

These would not be private first-party cheats. They would be public SDK features with semantics strong enough that the system can optimize them deeply.

These primitives should be understood in two portability tiers:

- **Tier 1: portable accelerated primitives** — APIs that either already fit the mainstream Expo mental model or can degrade cleanly to conventional implementations on other targets
- **Tier 2: Expose-specific extensions** — APIs that expose stronger Expose semantics and therefore require a fallback strategy or a deliberate platform check

Expose should prefer Tier 1 wherever the payoff is sufficient. Tier 2 should exist only where the performance gain is large and the fallback story is still acceptable.

Possible benefits:

- built-in cell recycling
- compositor-owned fling physics
- scroll-linked prefetch windows
- layout and text caching tuned for repeated cells
- tighter handoff between list state and render-service snapshots

This could move the scoreboard a great deal without rewriting the entire runtime.

### Direction C: Dual-path runtime

Use a hybrid model:

- ordinary UI continues through the standard Expo / Fabric path
- selected screens or components opt into a scene-graph-native retained path

This is architecturally messier, but it may be the most realistic migration path.

If Expose takes this direction, the main risk is not just implementation complexity. It is semantic drift between the conventional path and the retained fast path. That drift must be measured and constrained explicitly.

Likely first users:

- launcher
- settings
- messaging
- browser chrome
- keyboard

### Direction D: Deeper runtime rewrite

The most radical option is to redesign the Expose app runtime around a retained scene graph from the start, with React as a higher-level authoring model rather than the structure that owns the hot path.

This could allow:

- persistent scene graph nodes as the source of truth
- more direct incremental layout
- tighter integration with LLP 0007's render service
- route snapshots and readiness state that are native to the runtime

It would also be the highest-risk option by far.

## Hot workloads worth targeting first

### 1. Feed and list scroll

This is probably the most important workload on a phone after launch and text input.

Fast-path opportunities:

- persistent recycled cell pools
- premeasured text and line-break caches
- image decode and upload budgets tied to scroll velocity
- viewport-aware data and asset prefetch
- compositor-owned fling and overscroll motion
- partial commit rules that avoid rebuilding unaffected cells

### 2. Keyboard-driven editing

Text input quality is destroyed by layout churn and repeated text work.

Fast-path opportunities:

- stable text editor node identities
- incremental relayout around the caret rather than broad subtree invalidation
- keyboard geometry and edit transactions treated as deadline-carrying updates
- shaped-text and line-break caches preserved across focus changes

### 3. Launch and warm resume

A retained runtime could make LLP 0029 substantially more powerful:

- route skeletons derived from the real runtime structure
- snapshots that are close to the real retained tree
- smaller diffs from snapshot state to live state
- lower first-useful-frame cost because fewer nodes need reconstitution

### 4. Shared-element and navigation transitions

If stable scene graph identities survive normal UI evolution, transition choreography becomes much cheaper and more reliable.

## Building blocks

### Stable identities everywhere

The runtime should preserve stable identities for:

- visible nodes
- list cells
- text blocks
- image resources
- route roots

This reduces churn and improves both transition quality and cache hit rates.

The hard part is defining identity in a way that improves native retention without violating React-level expectations about mount, unmount, and state ownership.

### Partial invalidation

The runtime should understand that many updates affect only:

- one cell in a list
- one text field
- one route header
- one image becoming available

Rebuilding the world on each such change is the wrong model for a mobile OS chasing iOS-like feel.

### Cached text preparation

LLP 0003 already points toward Pretext-style two-phase text thinking. A retained runtime could lean into that:

- expensive prepare once
- cheap layout many times
- preserve shaped runs and line-break decisions aggressively

This matters enormously for feeds, chat, settings, and forms.

### Image pipeline tied to scroll physics

The runtime should know:

- current velocity
- likely next viewport
- decode budget for the next few frames
- which images are worth uploading now versus later

This is difficult to do well from ordinary userland app code. It is easier if the platform owns the primitive.

### Compositor ownership of motion, runtime ownership of structure

The ideal boundary may be:

- compositor owns motion, interpolation, frame pacing, and gesture arbitration
- retained runtime owns stable structure, partial invalidation, and fast commits

That is a much better division than "apps fully rerender, compositor fully composes."

## Behavioral invariants experiments must preserve

Any prototype in this space should define and test the semantic invariants it intends to preserve.

At minimum:

- mount and unmount behavior remain coherent and predictable
- refs and imperative handles still track the right native entities
- focus behavior and focus restoration remain correct
- accessibility tree structure and traversal order remain correct
- event ordering stays consistent enough that app logic does not observe surprising reorderings
- list recycling does not leak stale state across items
- partial invalidation does not suppress effects or updates that app code expects to occur

Some invariants may need to be relaxed for an Expose-specific fast path, but if so the document should say so explicitly. Silent semantic divergence is the failure mode to avoid.

## Risks

### Ecosystem divergence

The more Expose changes the runtime, the more it risks becoming "Expo in name, custom platform in practice."

### Complexity

A dual-path or retained-path runtime could become extremely hard to debug if the model is not coherent.

### Framework maintenance burden

If Expose forks too much from the mainstream React Native and Expo evolution, it inherits long-term maintenance costs.

### Private-cheat temptation

The launcher and first-party apps will be the obvious first adopters. That is fine only if the resulting primitives become public quickly, per LLP 0004.

## Comparison criteria

Any serious experiment in this space should be evaluated against LLP 0010 interactions, especially:

- cold app launch
- warm app launch
- long-list scroll
- keyboard open and typing
- swipe home with live content changes

Key metrics:

- commit cost per frame
- p95 and p99 scroll frame time
- first useful frame time
- memory overhead of retained structures
- code complexity and API complexity
- semantic parity and correctness regressions versus the conventional path
- portability cost: how much app code changes to access the win

## Research program

### Experiment 1: Feed primitive

Build a public `Feed` primitive with:

- recycler
- text caches
- scroll-linked image pipeline
- compositor-owned fling hooks

Compare against a conventional Expo list implementation for both performance and semantics. In particular:

- state isolation between recycled cells
- focus behavior
- accessibility ordering
- code portability across Expose and non-Expose targets

### Experiment 2: Retained route shell

Prototype one flagship app screen where route shell structure is retained and only content regions diff. Measure not just frame time but also whether route lifecycle semantics stay understandable to app code.

### Experiment 3: Snapshot-to-live handoff

Test whether a retained runtime materially improves LLP 0029 handoff quality and resume latency.

### Experiment 4: Exact integration

Evaluate whether a more incremental layout engine such as Exact materially changes the tradeoff space or whether the bigger win still requires a more retained runtime model.

## Preliminary conclusion

The most plausible near-to-medium-term direction is:

1. do **not** start with a full runtime rewrite
2. aggressively pursue public hot-path primitives for feeds, text, navigation, and sheets
3. make the runtime beneath those primitives more retained and identity-stable
4. prefer primitives that accelerate existing Expo mental models or have clean fallbacks on other targets
5. use benchmark and semantic-parity results to decide whether a deeper scene-graph-native runtime is justified

If Expose ever does a large rewrite here, it should be because the golden interactions make the case, not because the architecture sounds elegant in the abstract.

## Open questions

1. How much scoreboard gain can Expose get from public hot-path primitives before it needs a deeper runtime rewrite?

2. Which workload should be the proving ground: launcher, messaging, settings, or a benchmark fixture feed app?

3. Is the main app-side bottleneck reconciliation, layout, text preparation, image decode, or some interaction of all four?

4. How much of this can Exact realistically solve by itself, and how much requires a stronger retained-mode architecture?

5. What is the smallest public SDK surface that delivers real fast-path wins without fragmenting the programming model?
