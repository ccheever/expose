# LLP 0023: Agent Introspection and Automation

**Type:** RFC
**Status:** Draft
**Systems:** AI, Runtime, SDK, System Services, Compositor
**Author:** Charlie Cheever / Claude / Codex
**Date:** 2026-04-08
**Revised:** 2026-04-08 (review pass: versioning, WebView bridge, action feedback, app suppression, replay, capability refinement)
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
- security flags such as `secure_text_entry`, `semantic_redacted`, `capture_redacted`, and `requires_visible_user_handoff`

Apps should be expected to supply stable identifiers and semantic roles for interactive elements through the SDK. Expose apps should get this by default from framework primitives. Native apps on the scene-graph fast path should expose the same metadata through a C/Rust API.

#### Schema versioning

The semantic tree schema is a system API that agents and DevTools will depend on. It needs an explicit versioning strategy from the start.

- The schema carries a version number. Additions (new roles, new fields) bump a minor version. Removals or semantic changes bump a major version.
- Clients declare the schema version they understand. The service returns data in that version, dropping fields the client doesn't know about.
- New node roles are always additive — an agent that doesn't recognize a role falls back to treating it as a generic container. This means the role vocabulary must be designed so that unknown roles degrade gracefully.
- Breaking changes require a deprecation window: the old version is served alongside the new one for at least one OS release cycle.

This avoids the trap where a tree schema change silently breaks every agent on the device.

### Observation APIs

The service should expose five core read surfaces.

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

#### 4. Background and off-screen state

Many useful agent tasks involve state that isn't visible on screen. The `system.inspect` capability grants access to structured queries beyond the foreground UI:

- **Notifications** — pending notifications with sender, content summary, timestamp, and available actions (reply, dismiss, open). Secure notifications (e.g. 2FA codes) expose presence but not content unless the app explicitly allows it.
- **Recent app state** — which apps are in the recents stack, their last-known route/screen, and suspended-vs-cached status.
- **Calendar, contacts, messages** — these go through their respective system service APIs and require their own capability grants (not bundled into `system.inspect`). The introspection service provides a discovery mechanism: "which services are available and what capabilities do they require?"
- **Background task status** — active downloads, transfers, media playback state.

The principle: `system.inspect` covers device and shell state. App-specific data (messages, photos, calendar) always goes through the app's own service API with its own capability grant. The introspection service doesn't become a back door around per-app permissions.

#### 5. Pixel capture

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

#### Action feedback

An action dispatch returns a request ID immediately. The service then emits a completion event for that request ID indicating one of:

- **completed** — the action was performed and any resulting UI change is reflected in the next tree diff
- **rejected** — the target node was not actionable, the app refused, or a capability check failed
- **timed-out** — the app did not acknowledge the action within a deadline (e.g. 2 seconds)

This lets agents distinguish "I tapped the button and nothing happened" from "I tapped the button and the screen changed." Without explicit completion feedback, agents fall back to polling the tree for changes and guessing — exactly the brittleness this RFC exists to eliminate.

### Privilege model and special-access roles

This interface should be enforced through explicit capability families and special-access roles in LLP 0021 terms.

The key rule: **cross-app observation and control are not ordinary runtime permissions.** They are privileged powers in the same general class as accessibility services and other special-access roles.

The three-layer model from LLP 0021 still applies:

1. a declared capability family in signed app metadata
2. approval for a special-access role
3. broker-issued runtime leases for specific observation or action sessions

Proposed capability split:

- `ui.observe`
  Read the visible semantic tree and basic shell state.
- `system.inspect`
  Read broader device and service state beyond the current foreground UI (see "Background and off-screen state" below).
- `screen.capture`
  Capture screenshots.
- `screen.record`
  Capture screen recordings. Separate from `screen.capture` because recordings are long-lived and higher-risk — a screenshot is a moment, a recording is surveillance.
- `ui.act`
  Invoke semantic actions against the foreground UI.
- `automation.inject`
  Raw coordinate injection (taps, swipes, gestures by pixel position). Much larger abuse surface than semantic actions — gated separately.
- `automation.layout`
  Read deeper layout/perf metadata (render timing, layer structure, overdraw). Useful for DevTools and performance profiling. Low security risk, but noisy — not needed by most agents.
- `automation.bridge`
  Remote debug bridge access over USB/network. Requires explicit developer-mode opt-in.
- `session.record`
  Capture structured agent session traces (tree snapshots, diffs, action events). Traces may contain sensitive UI state, so this capability is not implied by `ui.observe` — it must be granted separately.

These capability families describe *what the substrate can do*. Separate **special-access roles** decide which clients may ever receive leases for them. Example roles:

- `assistant_agent`
- `accessibility_service`
- `automation_harness`
- `automation_audit`
- `developer_debug_bridge`

Expected policy:

- ordinary apps do not receive cross-app `ui.observe` or `ui.act` as standalone first-use permissions
- approved special-access roles receive session-scoped leases, usually foreground-only and revocable
- developer tooling gets `automation.inject`, `automation.layout`, and `automation.bridge` through an explicit developer-mode flow
- accessibility services, assistants, and test harnesses use dedicated special-access approval for `ui.observe` + `ui.act`
- `session.record` is granted only to developer tooling, approved enterprise/compliance roles, or an explicit user-initiated bug-report/debug flow; it is not implied by `ui.observe`
- app-local self-inspection, where Expose chooses to allow it, is a separate API surface and not part of this privileged cross-app model
- `screen.record` requires a persistent notification (like Android's screen recording indicator) so the user always knows it's active

### Data minimization and visibility rules

The introspection service should expose **only what is necessary**.

Default rules:

- visible UI only, unless a narrower system-state API explicitly allows more
- no hidden off-screen subtree introspection by default
- secure text fields expose role and focus but not contents
- redacted or protected subtrees degrade to structural metadata only, or disappear entirely, depending on policy
- app-private state is not exposed unless surfaced through explicit semantic metadata or another approved system API

#### App-side suppression

Individual secure text fields are not enough. Apps need to suppress introspection for entire screens or subtrees — banking flows, medical records, 2FA entry, password managers.

The SDK should provide a `secureScreen` or `secureSubtree` annotation. When active:

- the subtree is collapsed to a single opaque node in the semantic tree (role: `secure_region`, no children, no text content)
- `screen.capture` and `screen.record` either black out the region or are blocked entirely, at the app's choice
- `ui.act` targeting nodes inside the secure region is rejected

This should generalize into a broader secure-surface model with three protection classes:

- **semantic redaction**
  Expose existence, role, bounds, and limited actionability, but not labels, text, values, or child structure.
- **capture redaction**
  Screenshot and screen-recording APIs blur, blank, or omit the protected region.
- **interaction guard**
  Automation may inspect structure but cannot activate sensitive controls unless the UI is visibly foregrounded and the user explicitly continues.

Examples that may need this treatment:

- password and passcode entry
- OTP codes and recovery keys
- payment and biometric confirmation sheets
- incognito/private-browsing surfaces
- medical or financial views
- camera preview or photo-library regions under stricter policy

This is the producer-side complement to the consumer-side capability gating. The capability model controls *who* can introspect; suppression controls *what* is introspectable. Both are needed.

This keeps the service useful without turning it into a universal memory inspector.

### WebView and Android-compat content

WebViews and Android-compat surfaces don't participate natively in the Expose scene graph, but agents still need to see into them — a huge fraction of real-world app content lives inside WebViews.

The approach: **bridge existing accessibility trees into the Expose semantic tree.**

- Chromium already maintains a rich accessibility tree (AXTree) for web content. The introspection service should consume the Chromium AXTree and project it as a subtree under the WebView's node in the Expose semantic tree. The mapping from ARIA roles to Expose semantic roles should be maintained as an explicit table.
- Android-compat apps expose Android's AccessibilityNodeInfo tree. The same bridging approach applies: consume the Android accessibility tree and project it into the Expose tree.
- Bridged content must preserve secure-surface semantics. If Chromium or the Android compat layer marks a region as secure, password/OTP-like, incognito/private, or otherwise protected, the bridge must project equivalent `semantic_redacted`, `capture_redacted`, and `requires_visible_user_handoff` flags into the Expose tree.
- If the source platform cannot faithfully express or preserve those protections, the bridge must fail closed by collapsing the subtree to an opaque `secure_region`. It is better to lose detail than to leak protected content through a lossy bridge.
- Bridged subtrees are marked with a `bridged: true` flag so consumers know the semantics may be slightly lossy. Agents can still navigate and act on bridged content, but latency may be higher (one extra IPC hop) and some Expose-native features (e.g. route identity) won't be available.
- Semantic actions on bridged nodes are translated back to the source platform's action vocabulary (Chromium accessibility actions, Android AccessibilityNodeInfo actions). Interaction guards on protected nodes must survive that translation; a bridged secure control cannot become directly automatable just because it crossed the bridge.

This is not perfect — bridged trees may lag by a frame, and some web content has terrible accessibility markup. But it's far better than the alternative of WebViews being opaque black boxes to agents. Over time, apps that care about agent-friendliness can migrate to native Expose UI.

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

Bridged content (WebViews, Android-compat) will be slower due to the extra IPC hop through the accessibility tree bridge. Expected overhead:

- bridged tree snapshot: add 5-15 ms on top of native snapshot time
- bridged action dispatch: add 10-20 ms on top of native action acknowledgment
- bridged diff delivery: may lag native diffs by 1-2 frames

Agents should treat `bridged: true` nodes as potentially slower and plan accordingly. The performance targets above apply to native nodes; bridged latency is best-effort but should be benchmarked separately.

These targets should be folded into LLP 0010 benchmark fixtures rather than treated as best-effort nice-to-haves.

#### Subscription fan-out and priority

When multiple clients subscribe to tree diffs simultaneously (accessibility, system assistant, third-party agent, DevTools), fan-out cost grows. The service should enforce a priority model:

1. **Accessibility** — always serviced first, never throttled
2. **System assistant** — high priority, near-realtime diffs
3. **Third-party agents** — may be throttled to a lower diff rate under contention (e.g. every other frame instead of every frame)
4. **DevTools / profiling** — best-effort, may be dropped entirely if the device is under thermal or CPU pressure

The service should also cap the total number of concurrent subscribers and reject new subscriptions with a clear error when the cap is hit, rather than silently degrading everyone.

### Agent session replay

Because the introspection service produces structured tree snapshots, diffs, and action events with request IDs and completion feedback, agent sessions are recordable with relatively little extra machinery.

An **agent session trace** captures:

- timestamped semantic tree snapshots at session start and after each action
- incremental diffs between snapshots
- action invocations with request IDs, targets, and parameters
- action completion events (completed / rejected / timed-out)
- optionally, screenshots at key moments for visual cross-reference

This trace format enables:

- **Replay** — step through an agent's session to understand what it did and why it went wrong. Essential for debugging agent behavior.
- **Test generation** — record a human or agent performing a task, then replay it as an automated test. The semantic actions and tree assertions are far more stable than coordinate-based recordings.
- **Training data** — structured observe-act-observe traces are high-quality training signal for agent models. An Expose device could (with user consent) contribute anonymized traces to improve agent capabilities over time.
- **Audit** — for sensitive agent actions, the trace is the audit log. Regulators and enterprise IT can review exactly what an agent did.

Policy for `session.record` must be strict:

- traces inherit the same redaction and protected-surface policy as live introspection; protected content must never appear unredacted in the trace
- traces are encrypted at rest and retained for a bounded window by default
- export is a separate action requiring explicit user approval or device-owner policy, not something every observing client can do silently
- developer traces, enterprise/compliance traces, and user bug-report traces may have different retention/export rules, but all must be explicit
- model-training contribution is a separate opt-in pipeline layered on top of trace capture, with additional sanitization and aggregation beyond the raw trace format

The recording overhead should still be minimal — it is mostly logging structured events that the service already produces. The service should offer a `session.record` API only to clients that hold the separate `session.record` capability. Storage and export format can start as line-delimited JSON, but the privacy policy has to be specified before treating trace export as a product feature.

No other mobile OS offers structured agent session replay. This could be a significant differentiator.

### Security considerations

This service is a powerful boundary and should be designed accordingly.

- All access goes through the capability broker and service-local lease enforcement in LLP 0021.
- The render service and introspection service must never trust app-supplied identity claims.
- Cross-app observation and control must remain special-access roles, not drift into ordinary runtime permissions.
- Structured content from apps is still untrusted input. Agents and assistants consuming it must treat it as adversarially controllable.
- Redaction and protected-surface policy must be enforced before semantic data or pixels leave the trusted rendering path.
- Trace capture and export need their own entitlement, retention rules, and explicit export controls.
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

This RFC is the foundational substrate. It has no dependencies on LLP 0024 or LLP 0025 and should be implemented first (or in parallel with 0025). LLP 0024 depends on this RFC for UI automation fallback and session trace infrastructure.

1. Define the semantic tree schema and required SDK metadata for interactive elements.
2. Add capability families and special-access flows for introspection and automation.
3. Build the Introspection Service on top of the render service and core shell services.
4. Add semantic action execution for shell surfaces and foreground apps.
5. Add remote debug bridge support on top of the same service.
6. Add benchmark fixtures and latency budgets to the golden interactions suite.

## Open questions

1. Which semantic metadata must the Expo SDK require versus infer automatically? The more the framework can infer (e.g. deriving roles from component types, labels from visible text), the less burden on app developers — but implicit inference can be wrong or unstable.

2. How much route/screen identity should be exposed without leaking too much app-private structure? Route names can reveal business logic (e.g. `/admin/billing/override`). Some level of redaction or aliasing may be needed.

3. What is the right trace format for agent session replay? Line-delimited JSON is simple but verbose. A binary format would be more compact but harder to inspect. Should the format be standardized early to enable cross-tool interoperability?

4. How should the Chromium AXTree bridge handle web content with poor or missing ARIA markup? Fall back to heuristics? Expose raw DOM structure? Mark subtrees as low-confidence?
