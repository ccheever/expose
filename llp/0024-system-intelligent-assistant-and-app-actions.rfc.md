# LLP 0024: System Intelligent Assistant and App Actions

**Type:** RFC
**Status:** Draft
**Systems:** AI, SDK, System Services, UX
**Author:** Charlie Cheever / Claude / Codex
**Date:** 2026-04-08
**Revised:** 2026-07-25
**Related:** LLP 0009, LLP 0021, LLP 0023, LLP 0025, LLP 0082, LLP 0119, LLP 0141

> **Direction note (2026-07-25):** This action model is runtime-neutral, as
> the later sections already require. Exact bindings and manifests are the
> primary app-framework surface under Active LLP 0141; Expo/React Native gets
> a secondary binding to the same brokered service and gains no separate
> assistant authority. References below to an "Exact-backed Expo app" are
> historical wording, not the current tier architecture.

## Summary

Expose should ship a first-party intelligent assistant that uses real models, deep system integration, and structured app actions rather than brittle intent-matching pipelines.

This RFC defines the assistant product and the app integration model around it. The assistant should prefer direct system APIs and app-declared actions, then fall back to UI automation from LLP 0023 only when necessary and user-visible.

## Motivation

Existing phone assistants are weak for predictable reasons:

- they rely on shallow intent matching
- they lack a rich action model for third-party apps
- they often fall back to opaque hand-built integrations
- when they do automate UI, the result is slow and brittle

Expose has a chance to do better because it controls:

- the capability model
- the shell UX
- the Expo SDK surface
- the agent introspection and automation substrate

That combination makes it possible to build an assistant that can actually complete useful tasks instead of only answering questions or toggling a few system settings.

## Design

### Principles

The assistant should follow five rules:

1. **System API first**
If a request maps cleanly to a system service, use the system service directly.

2. **App action second**
If an app declares a structured capability, invoke that instead of scraping its UI.

3. **UI automation third**
Use LLP 0023 automation only as a fallback path, and keep it visible to the user.

4. **High-stakes actions require confirmation**
Reading information and low-risk state changes can often happen immediately. Sending, deleting, paying, or posting should require a clear confirmation surface.

5. **The user stays oriented**
The assistant should not feel like a hidden daemon doing mysterious things in the background.

### Task examples

The assistant should be able to handle requests like:

- "Send a message on Twitter to Daehyeon saying we should grab coffee this week"
- "Check my calendar. What meetings do I have tomorrow night or Thursday night?"
- "Turn on Do Not Disturb until my 3pm meeting ends"
- "Find that photo I took of the whiteboard last Tuesday"
- "Read me the last three messages in the #eng Slack channel"

Those requests differ in risk and execution path, but they should all flow through the same assistant surface.

### Fulfillment ladder

Every assistant request should be resolved using the narrowest reliable mechanism available.

#### 1. Direct system action

Examples:

- enable Do Not Disturb
- create or inspect a calendar event through a system calendar service
- read notifications the user has already allowed the assistant to access

#### 2. App-declared action

If an app exposes a structured action or state query, the assistant should use that.

Examples:

- send message
- search notes
- create reminder
- find photo by date or tag

#### 3. UI automation fallback

If no direct system API or app action exists, the assistant may use LLP 0023 automation:

- bring app to foreground
- navigate visibly
- fill fields
- tap controls
- read results

This fallback should be explicit and constrained. The assistant should not silently drive arbitrary background UIs without the user understanding what is happening.

#### 4. Ask a follow-up or decline

If the request is ambiguous, too risky, or unsupported, the assistant should ask for clarification or say no.

### Assistant architecture

The system should have four major pieces:

- **assistant surface**
  Text, voice, and multimodal entry points plus response UI
- **planner/executor**
  The orchestration layer that chooses tools, composes multi-step plans, and executes them (see "Multi-step plan execution" below)
- **action registry**
  Index of system actions, app actions, state queries, and entity resolvers
- **audit and confirmation service**
  Preview UI, approval flow, action history, and undo

The planner/executor is model-agnostic. LLP 0025 defines how models are chosen and where they run.

### Multi-step plan execution

Many useful requests span multiple apps or services and involve time dependencies. "Turn on Do Not Disturb until my 3pm meeting ends" requires: (1) query the calendar for the 3pm meeting's end time, (2) enable DND, (3) schedule a future action to disable DND at the meeting's end.

The planner/executor should support:

#### Plan composition

The model decomposes a request into a sequence of steps, each targeting a system API or app action. Steps can have dependencies (step 2 uses data from step 1's result) and time triggers (step 3 fires at a specific time).

A plan is a structured object:
- ordered list of steps with dependency edges
- each step references an action from the registry
- parameters may be literals or references to prior step outputs
- steps may carry a `scheduled_at` time for deferred execution

#### Confirmation granularity and prepare/commit composition

Multi-step plans should be confirmed as a unit when possible. The assistant shows the full plan: "I'll check your calendar, turn on DND, and turn it off when your 3pm meeting ends at 4:30pm. OK?" One confirmation, not three.

If individual steps within the plan have different sensitivity classes, the highest class governs the whole plan's confirmation requirement. A plan that includes a destructive step is a destructive plan.

When steps use the prepare/commit protocol, composition follows these rules:

- **Independent steps** (no data dependencies between them) can be prepared in parallel. Their PreparedActions are composed into a single confirmation surface showing all the bound effects.
- **Dependent steps** (step 2 needs step 1's output) cannot be fully prepared upfront. The confirmation surface shows the first step's PreparedAction and a description of subsequent steps with placeholder parameters: "I'll check your calendar for the 3pm meeting end time, then set DND to turn off at [that time]." The user confirms the plan's intent, and dependent steps are prepared and committed as their inputs become available.
- **Deferred steps** (scheduled for a future time) are prepared just before execution, not at plan confirmation time. The confirmation shows the intent ("turn off DND when your meeting ends at 4:30pm") but the PreparedAction is created at 4:30pm. If the prepare fails at execution time, the user gets a notification.

This means multi-step confirmation is a mix of concrete previews (for steps that can be prepared now) and intent descriptions (for steps that can't). The assistant should clearly distinguish the two in the confirmation UI.

#### Monitoring and failure handling

Active plans are tracked by the planner/executor. If a step fails:

- **Fail-fast for dependent steps**: if step 1 fails and step 2 depends on its output, step 2 is cancelled immediately.
- **Compensating actions**: if step 1 succeeded but step 2 fails, the planner checks whether step 1 is reversible and offers to undo it. Example: if DND was enabled but the calendar query to determine the end time fails, the assistant notifies the user and offers to disable DND or leave it on indefinitely.
- **User notification**: any partial failure in a multi-step plan produces a notification explaining what happened, what succeeded, and what the user needs to do (if anything).
- **Deferred step cancellation**: the user can cancel scheduled future steps at any time through the assistant history.

The audit trail records the full plan structure and per-step outcomes.

### Signed declaration model

Assistant-compatible app actions must be part of the signed app contract. They should not be discovered as ad hoc runtime behavior.

Expose should extend the package metadata model from LLP 0009 with an optional **assistant action manifest** digest for each app version. This manifest is separate from the capability manifest:

- the **capability manifest** says what powers the app may request or exercise
- the **assistant action manifest** says what tasks and state queries the app offers to the assistant

Both are signed, versioned, and inspectable.

Updates that materially expand assistant-visible high-risk behavior should be treated as contract changes. Examples:

- adding a new externally visible or destructive action
- broadening an action's parameter scope in a way that changes risk
- changing confirmation class from informational to state-changing or destructive
- adding access to a new sensitive read domain or broadening an existing state query
- changing retention/caching policy in a way that allows more assistant-side storage of user data

### App action model

Expose apps should be able to declare assistant-compatible actions through the SDK.

Each action should define:

- stable action id
- title and short description
- parameter schema
- result schema
- optional example phrases
- sensitivity / confirmation class
- required authority metadata (capability families, special roles, brokered handoff flows, and touched read/write domains)
- prepare/commit support and preview shape
- allowed execution modes (`direct`, `prepare_commit`, `visible_handoff_only`)
- availability rules

Apps may also expose:

- **state queries**
  Structured read surfaces such as "recent messages" or "next upcoming event"
- **entity resolvers**
  Helpers that turn names or phrases into app-specific objects (see "Entity resolution" below)

This should live in the app-facing SDK and signed app metadata layer, not be collapsed into the raw capability manifest. The capability manifest declares what powers the app may request. The assistant action manifest declares what tasks the app offers to the assistant.

### Authority metadata

The assistant action manifest needs to be rich enough for the planner, the capability broker, and install/update review to reason about what an action actually does.

Every action or state query should declare:

- required capability families and privileged roles
- whether the action uses direct service access, brokered object handoff, or visible in-app/UI handoff
- touched data domains, split into read vs write where relevant
- whether results may be cached by the assistant, and at what retention class
- whether background execution is allowed, or whether the target app must be visibly foregrounded

This is not decorative metadata. The assistant should use it to:

- preflight whether a request is satisfiable before starting execution
- choose the right fulfillment path
- decide whether confirmation or disclosure is needed
- surface meaningful install/update review information when an app expands its assistant-visible behavior

### State query model

State queries are not "safe by default" just because they are read-only. Many reads are more privacy-sensitive than writes.

Each state query should define:

- stable query id
- result schema
- sensitivity / disclosure class
- required authority metadata
- freshness expectations
- retention / caching policy for assistant-side storage

Suggested disclosure classes:

- **silent-read**
  Low-risk reads that can execute without extra ceremony once the assistant already has the required authority.
- **visible-read**
  Read-only, but sensitive enough that the assistant should show an inline disclosure or active-surface indication while retrieving the result.
- **confirm-read**
  Highly sensitive reads that require explicit user confirmation even though they do not mutate state.

Rules:

- sensitive reads such as messages, notes, or private workspace content should not default to `silent-read`
- assistant-side caching of query results must follow the manifest's declared retention class
- queries that require broad direct access should say so explicitly rather than looking like harmless metadata fetches
- queries that can be satisfied by narrower brokered handoff should prefer that path

Entity resolvers should follow the same discipline: declare the minimum fields they expose, the domains they read from, and whether results may be cached or learned as defaults.

### Entity resolution

When the user says "send a message to Daehyeon," the assistant must resolve "Daehyeon" to a concrete recipient in a specific app. This is one of the hardest problems in assistant design because the same name may exist in multiple apps with different identities (a Twitter handle, a phone contact, a Slack user).

The resolution model has three layers:

#### 1. System entity index

The OS maintains a lightweight cross-app entity index for common types: people, places, apps. The contacts system service is the primary source for people. Apps can contribute supplementary identities (e.g., Twitter handles, Slack usernames) through the entity resolver API, tagged with the contributing app.

When the assistant resolves "Daehyeon," the system index returns a ranked list of candidates across all contributing apps:
- Daehyeon Kim (phone contact, has phone number + email)
- @daehyeon (Twitter, contributed by Twitter app)
- Daehyeon K. (Slack workspace, contributed by Slack app)

#### 2. Context narrowing

The action type narrows the candidate set. "Send a message on Twitter" eliminates the phone contact and Slack entries. "Send a message to Daehyeon" without specifying an app requires disambiguation.

#### 3. Disambiguation

When the context doesn't narrow to a single candidate:

- **Learned defaults**: the assistant remembers the user's past choices. If the user has sent messages to Daehyeon via Twitter three times and never via Slack, Twitter becomes the default. Defaults are stored locally and decay over time if not reinforced.
- **Ask**: if no default exists or confidence is low, the assistant asks: "Daehyeon on Twitter or Slack?" This should be a quick-tap choice, not a verbose dialog.
- **Action-type defaults**: the user can set per-action-type defaults in settings (e.g., "messages always go through iMessage/SMS unless I specify otherwise").

Entity resolvers are registered as part of the app's signed assistant action manifest. The system entity index is read-only for apps — they contribute through the resolver API but cannot modify other apps' contributions. Resolver outputs should be minimal references rather than bulk user data dumps.

### Prepared actions and confirmation binding

High-stakes assistant execution needs a two-phase protocol rather than a vague "are you sure?" prompt.

Suggested lifecycle:

1. **prepare**
   The assistant resolves entities and parameters, then asks the target app or system action to prepare the effect.
2. **prepared action**
   The target returns a `PreparedAction` containing:
   - canonical effect summary
   - confirmation class
   - preview payload or summary fields
   - expiry time
   - opaque commit token
   - idempotency key or equivalent duplicate-suppression semantics
3. **confirm**
   The assistant shows the exact prepared effect to the user.
4. **commit**
   On approval, the assistant submits the opaque commit token. The target must either execute the prepared effect or fail.

This avoids two bad outcomes:

- vague confirmations that do not tell the user what will really happen
- time-of-check/time-of-use drift where the effect changes after the user approves it

Policy:

- externally visible or destructive actions must support prepare/commit to be directly executable by the assistant
- actions that cannot produce a stable prepared effect must fall back to visible in-app handoff rather than silent one-shot execution

### Runtime neutrality

The assistant integration model should not create a two-tier ecosystem where one app runtime is privileged and another is second-class.

Policy:

- Expo apps get first-class SDK support
- Exact-backed Expo apps should get the same action declaration path as other Expo apps
- native apps should be able to register the same action schema through a stable system API
- UIKitCompat/source-ported iOS apps should be able to emit assistant action manifests through the same stable native registration path
- source-port tooling from LLP 0119 may offer migration recipes from App Intents, Siri Shortcuts, or intent extensions into Expose assistant action manifests, but those generated manifests remain reviewable signed package metadata
- UI automation fallback works across runtimes through LLP 0023

That means "Exact apps" should not get a uniquely privileged assistant lane just because they are structurally easier to inspect.

### Activation and interaction modes

The assistant should support:

- voice activation
- typed requests
- context handoff from current screen, camera, or shared content

The primary system architecture should not assume one dominant mode. The same planner and action system should work for all of them.

#### Wake-word activation policy

If Expose supports wake-word activation, it should be treated as a **system-owned privileged activation path**, not as an ordinary app microphone session.

Rules:

- wake-word activation is **off by default** and requires explicit user opt-in through a dedicated system settings flow
- the capability granted is a narrow **wake-word entitlement** for the system assistant, not a general-purpose microphone permission
- on supported hardware, wake-word detection should run on the low-power audio DSP when possible rather than holding a normal main-CPU microphone session open
- the system must show a persistent user-visible indicator while wake-word activation is enabled, even when no active assistant conversation is in progress
- once wake-word fires and the main assistant interaction begins, ordinary active-capture microphone indicators and LLP 0021 session rules apply
- third-party assistants do **not** inherit wake-word access by default; allowing alternate assistants to become the default wake-word owner is a separate design decision

LLP 0026 defines how a successful wake-word trigger transitions into an `assistant` audio session. LLP 0021 defines the capability and visibility model for this special access.

### Confirmation model

Every action should carry a sensitivity class.

Suggested classes:

- **informational**
  Reading notifications, checking calendar, finding a photo
- **state-changing but reversible**
  Setting a timer, toggling Do Not Disturb
- **externally visible or destructive**
  Sending messages, posting publicly, deleting files, sending money

Rules:

- informational requests can often execute immediately
- reversible local changes may execute with lightweight confirmation or immediate execution depending on user settings
- externally visible or destructive actions always require a clear confirmation surface bound to a prepared action

### Permissions and trust

The assistant is a privileged system feature, but it should not bypass the core security model.

- The assistant should have a dedicated privileged role, approved and owned by the system.
- If wake-word activation exists, it should be modeled as a separate system-owned entitlement layered under that role, with explicit user opt-in and persistent visibility.
- Actual access to user data and services should still flow through LLP 0021 capability checks.
- When the assistant invokes an app action, the system should evaluate the assistant's authority, the target app/service authority, and the signed action declaration for that app version.
- Third-party assistants are a separate design problem and should not inherit system-assistant privileges by default.

### Prompt injection and untrusted content

If the assistant reads emails, messages, notes, or web content, that content is untrusted. The planner/executor must treat app-provided text and UI as adversarially controllable.

This implies:

- clear separation between user request and retrieved content
- explicit confirmation on risky actions
- no hidden instruction channels from app content into privileged execution

### Proactive context enrichment

The assistant does not operate in a vacuum. LLP 0082 defines a proactive ambient intelligence system that continuously learns user patterns and context on-device. When the user invokes the assistant, the proactive system can supply relevant context: "the user usually leaves for work at 8:15 and traffic is heavy today," "the user was researching flights to New York yesterday and didn't finish booking." This makes the assistant's responses more useful without the user having to provide background.

The assistant is also the **action path** for proactive suggestions. When the proactive system surfaces a suggestion ("Traffic is bad — leave 25 minutes early") and the user accepts it, the proactive system constructs an assistant request and hands off to the planner. From that point, the normal assistant flow applies — confirmation, prepare/commit, audit trail.

Apps that declare proactive categories in their assistant action manifest can participate in the proactive system's suggestion pipeline. The same signed-manifest, capability-reviewed pipeline governs proactive categories as governs other assistant actions.

### Conversation context and memory

The assistant needs some form of persistent memory to be useful beyond single-shot commands. The question is how much.

#### Session context

Within a single conversation session, the assistant should maintain full context. "Send a message to Daehyeon saying we should get coffee" followed by "actually make that lunch" should work without re-stating the recipient or app.

Sessions expire after a period of inactivity (e.g., 5 minutes of no interaction). Starting a new session starts with a clean context. The user can also explicitly end a session.

#### Learned preferences

The assistant should remember cross-session preferences that make it faster over time:

- entity disambiguation defaults ("Daehyeon" usually means Twitter, not Slack)
- action-type routing ("messages" usually means SMS unless I say otherwise)
- phrasing shortcuts ("the usual" means a specific coffee order, if the user has taught it)

These are stored locally on-device, never sent to cloud providers, and viewable/deletable by the user in settings. They are simple key-value associations, not full conversation history.

#### Cross-session action recall

The audit trail stores action metadata (app, action type, entity targets, timestamp, success/failure) but not action content (message text, file contents). When a user says "resend that message I sent Daehyeon yesterday," the assistant can:

1. Look up the audit trail: "you sent a message to @daehyeon via Twitter at 3:02pm yesterday"
2. Ask the user to provide the content again, since it wasn't retained: "What should the message say? I don't keep message contents after the session."

If the target app exposes a "recent sent items" state query, the assistant can offer to re-query: "I can check Twitter for the message I sent yesterday — want me to look it up?" This goes through the normal state query flow with the appropriate disclosure class.

The assistant should never silently reconstruct sensitive content from partial metadata. If it can't fulfill a recall request from the audit trail alone, it says so and offers alternatives.

#### What the assistant should NOT remember

- Full conversation transcripts across sessions. The assistant is not a diary.
- Sensitive content from past interactions (message contents, financial details, medical info). The assistant may remember that it sent a message to Daehyeon last Tuesday but not the message content.
- Anything the user explicitly asks it to forget.

#### Storage and privacy

All persistent assistant state (preferences, entity defaults, action history) is local-only by default. If the user switches devices, this state transfers through the device migration flow, not through a cloud sync service. Cloud providers receive only what is needed to process the current request — never the full preference store.

### Audit trail and undo

The assistant should maintain a user-visible history of:

- what it read
- what actions it attempted
- what succeeded or failed
- which app or service each action targeted

Where practical, the assistant should expose an undo affordance for recent reversible actions.

## Alternatives considered

### Pure intent-matching assistant

Rejected. Too brittle and too shallow for the kinds of multi-step tasks Expose wants to support.

### UI automation as the primary integration model

Rejected. Useful as a fallback, but too slow and fragile to be the preferred app integration path.

### Per-app custom assistant integrations only

Rejected. That recreates the current ecosystem's fragmentation and makes broad coverage impossible.

## Implementation plan

This RFC depends on LLP 0023 (introspection substrate) being at least partially implemented for the UI automation fallback path, and on LLP 0025 (AI runtime) for the planner/executor's model access.

1. Define the assistant privileged role, confirmation surfaces, and audit trail schema.
2. Add app action, state query, and authority metadata declarations to the Expo SDK, including Exact-backed Expo apps.
3. Add a stable registration API for native apps.
4. Add a source-port migration path for iOS App Intents / Siri Shortcuts where source is available, emitting reviewable assistant action manifests.
5. Build the system entity index and entity resolver pipeline.
6. Build the action registry, invocation path, and prepare/commit protocol.
7. Build the multi-step plan executor with dependency tracking, deferred scheduling, and failure handling.
8. Implement the fulfillment ladder: system APIs, app actions, then LLP 0023 fallback.
9. Build the conversation context manager, learned preferences store, and cross-session action recall.
10. Ship the first-party assistant on top of that stack and dogfood it aggressively.

## Open questions

1. Should third-party assistants ever be allowed to register as the system default, or should Expose reserve that role for the first-party assistant?

2. What is the right activation UX on phones: wake word, hardware button, swipe gesture, or a mix of all three?

3. What are the right limits on plan complexity? Should the planner be allowed to compose arbitrarily long chains of actions, or should there be a hard cap (e.g., 10 steps) to prevent runaway plans?

4. How should learned preferences interact with multiple user profiles on the same device (e.g., a shared family tablet)?
