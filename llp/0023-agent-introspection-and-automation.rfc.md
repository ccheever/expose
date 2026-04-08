# LLP 0023: Agent Introspection and Automation

**Type:** RFC
**Status:** Draft
**Systems:** AI, Runtime, SDK, System Services, Compositor
**Author:** Charlie Cheever / Claude / Codex
**Date:** 2026-04-08
**Revised:** 2026-04-08
**Related:** LLP 0007, LLP 0010, LLP 0021, LLP 0024, LLP 0025

## Summary

Expose should provide a low-latency, capability-gated introspection and automation substrate for agents, developer tools, accessibility services, and test harnesses.

This RFC defines that substrate. It covers how software observes device state, receives structured UI snapshots and updates, invokes semantic actions, and captures pixels when necessary. It does **not** define the system assistant UX or the AI model/runtime strategy. Those are split into LLP 0024 and LLP 0025.

## Motivation

Current platforms make serious automation much harder than it should be:

- developer tools talk to one protocol
- accessibility services talk to another
- test frameworks inject raw taps and swipes
- AI agents fall back to screenshots and guesswork

The result is brittle tooling with poor latency and weak semantics.

Expose has a structural advantage: the compositor already owns a machine-readable scene graph for visible UI (LLP 0007). Instead of treating that as an internal implementation detail, Expose should turn it into a first-class system interface with explicit capability boundaries.

This matters for more than AI:

- a good agent interface is also a good DevTools protocol
- accessibility needs many of the same semantics
- benchmark automation needs a stable system API, not one-off harnesses
- first-party shell features will benefit from structured cross-app introspection

## Design

### Goals

The introspection system should:

1. expose **semantic UI state**, not just pixels
2. support **observe -> act -> observe** loops with tight latency
3. work for agents, DevTools, accessibility, and test automation through one core substrate
4. enforce access through the capability broker defined in LLP 0021
5. make the common path **semantic actions**, not coordinate injection

### Non-goals

This RFC does not define:

- the natural-language assistant experience
- app-declared assistant actions and fulfillment policy
- model hosting, provider routing, or cloud-vs-local inference choices
- arbitrary background surveillance of every app on the device

### Core architecture

Expose should provide an **Introspection Service** as a system service.

The service aggregates:

- visible UI structure from the render service / scene graph pipeline
- semantic metadata supplied by apps alongside scene graph updates
- shell state from system services such as notifications, focus, foreground app, connectivity, and permissions

The service is the canonical read/write surface for structured automation.

Transport model:

- **Binder service** for on-device consumers
- **remote debug bridge** layered on top for developer tooling

This resolves the "system service or debug protocol?" question by making the debug protocol an adapter on top of the real system service rather than a separate implementation.

### Semantic tree

The primary data model is a **semantic tree** derived from the visible UI.

Each node should carry fields such as:

- stable node id within the current UI session
- app identity and route/screen identity
- semantic role such as `button`, `text_field`, `list`, `image`, `toggle`
- user-visible label and accessibility label
- value and state where relevant
- bounds and visibility
- available actions
- focus state, enabled/disabled state, selected state
- security flags such as `secure_text_entry`

Apps should be expected to supply stable identifiers and semantic roles for interactive elements through the SDK. Expose apps should get this by default from framework primitives. Native apps on the scene-graph fast path should expose the same metadata through a C/Rust API.

### Observation APIs

The service should expose four core read surfaces.

#### 1. UI snapshot

Return the semantic tree for the visible UI, including shell surfaces such as:

- launcher
- notification shade
- keyboard
- system dialogs

#### 2. UI subscriptions

Allow a client to subscribe to incremental updates:

- node inserted / removed
- bounds or state changed
- focus changed
- visible text changed
- route changed

This should be diff-oriented rather than "poll the entire screen every time."

#### 3. System state queries

Expose structured queries for state that agents and test harnesses routinely need:

- foreground app
- focused field
- pending notifications
- connectivity
- battery state
- active permissions and grants
- running shell modes such as Do Not Disturb

#### 4. Pixel capture

Expose screenshot and optional screen-recording APIs for visual grounding and debugging. Pixels are a fallback and cross-check, not the primary interface.

### Action APIs

The action model should be **semantic-first**.

Supported operations should include:

- invoke node primary action
- focus node
- set text in focused or targeted text field
- scroll container by semantic direction or to boundary
- navigate back / home / app switcher
- open shell surfaces such as notifications or quick settings

The system should prefer actions that name a node or semantic target. Raw coordinate injection should exist only behind a stronger privileged capability for debug/test scenarios.

That separation matters:

- semantic actions are more stable
- semantic actions compose better with accessibility
- raw pointer injection is a much larger abuse surface

### Capability model

This interface should be enforced through explicit capability families and special-access roles in LLP 0021 terms.

Proposed capability split:

- `ui.observe`
  Read the visible semantic tree and basic shell state.
- `system.inspect`
  Read broader device and service state beyond the current foreground UI.
- `screen.capture`
  Capture screenshots or screen recordings.
- `ui.act`
  Invoke semantic actions against the foreground UI.
- `automation.debug`
  Raw coordinate injection, remote bridge access, deeper layout/perf metadata.

Expected policy:

- ordinary apps do not get these by default
- developer tooling gets `automation.debug` only through an explicit debug/developer flow
- accessibility services and test harnesses use dedicated special-access approval
- third-party agents get tightly scoped grants, typically foreground-only

### Data minimization and visibility rules

The introspection service should expose **only what is necessary**.

Default rules:

- visible UI only, unless a narrower system-state API explicitly allows more
- no hidden off-screen subtree introspection by default
- secure text fields expose role and focus but not contents
- app-private state is not exposed unless surfaced through explicit semantic metadata or another approved system API

This keeps the service useful without turning it into a universal memory inspector.

### Relationship to DevTools and accessibility

Expose should not build three separate trees for DevTools, accessibility, and agents.

Instead:

- one canonical semantic tree
- multiple filtered views over that tree
- optional extra metadata by role

Examples:

- DevTools may get layout timing, diff stats, or render metadata with stronger privileges
- accessibility may get a constrained projection tuned for assistive interaction
- agents may get semantic roles, values, actions, and limited system-state context

### Performance budgets

This system only matters if it is fast enough to use interactively.

Initial targets:

- visible-tree snapshot p95 under 10 ms
- subscribed diffs delivered within one frame of scene-graph commit
- semantic action dispatch acknowledgment under 8 ms
- full-screen screenshot capture under 50 ms, with faster downscaled capture available
- a local observe -> act -> observe loop should usually complete well under 100 ms

These targets should be folded into LLP 0010 benchmark fixtures rather than treated as best-effort nice-to-haves.

### Security considerations

This service is a powerful boundary and should be designed accordingly.

- All access goes through the capability broker and service-local lease enforcement in LLP 0021.
- The render service and introspection service must never trust app-supplied identity claims.
- Structured content from apps is still untrusted input. Agents and assistants consuming it must treat it as adversarially controllable.
- Remote debugging must be explicitly opt-in and revocable.
- Audit logs should record which client observed or acted on which app and when.

## Alternatives considered

### Separate protocols for agents, DevTools, and accessibility

Rejected. It duplicates implementation effort and guarantees semantic drift between the three most important automation consumers.

### Pixel-only automation

Rejected. Screenshots and coordinate taps are too slow and too brittle to be the primary system interface.

### Debug-only interface

Rejected. A debug-only surface cannot support real product features such as a system assistant or user-approved third-party agents.

## Implementation plan

1. Define the semantic tree schema and required SDK metadata for interactive elements.
2. Add capability families and special-access flows for introspection and automation.
3. Build the Introspection Service on top of the render service and core shell services.
4. Add semantic action execution for shell surfaces and foreground apps.
5. Add remote debug bridge support on top of the same service.
6. Add benchmark fixtures and latency budgets to the golden interactions suite.

## Open questions

1. How should WebView or Android-compat content project semantics into the tree when they do not participate natively in the scene-graph fast path?

2. Which semantic metadata must the Expo SDK require versus infer automatically?

3. How much route/screen identity should be exposed without leaking too much app-private structure?

4. Should screen recording be part of `screen.capture`, or should it require a stronger long-lived grant than screenshots?
