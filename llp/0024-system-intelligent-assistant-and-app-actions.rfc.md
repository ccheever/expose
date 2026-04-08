# LLP 0024: System Intelligent Assistant and App Actions

**Type:** RFC
**Status:** Draft
**Systems:** AI, SDK, System Services, UX
**Author:** Charlie Cheever / Claude / Codex
**Date:** 2026-04-08
**Related:** LLP 0009, LLP 0021, LLP 0023, LLP 0025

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
  The orchestration layer that chooses tools and executes plans
- **action registry**
  Index of system actions, app actions, and state queries
- **audit and confirmation service**
  Preview UI, approval flow, and action history

The planner/executor is model-agnostic. LLP 0025 defines how models are chosen and where they run.

### App action model

Expose apps should be able to declare assistant-compatible actions through the SDK.

Each action should define:

- stable action id
- title and short description
- parameter schema
- result schema
- optional example phrases
- sensitivity / confirmation class
- availability rules

Apps may also expose:

- **state queries**
  Structured read surfaces such as "recent messages" or "next upcoming event"
- **entity resolvers**
  Helpers that turn names or phrases into app-specific objects

This should live in the app-facing SDK and app metadata layer, not in the raw capability manifest. The capability manifest declares what powers the app may request. Assistant actions declare what tasks the app offers to the assistant.

### Runtime neutrality

The assistant integration model should not create a two-tier ecosystem where one app runtime is privileged and another is second-class.

Policy:

- Expo apps get first-class SDK support
- native apps should be able to register the same action schema through a stable system API
- UI automation fallback works across runtimes through LLP 0023

That means "Exact apps" should not get a uniquely privileged assistant lane just because they are structurally easier to inspect.

### Activation and interaction modes

The assistant should support:

- voice activation
- typed requests
- context handoff from current screen, camera, or shared content

The primary system architecture should not assume one dominant mode. The same planner and action system should work for all of them.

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
- externally visible or destructive actions always require a clear confirmation surface

### Permissions and trust

The assistant is a privileged system feature, but it should not bypass the core security model.

- The assistant should have a dedicated privileged role, approved and owned by the system.
- Actual access to user data and services should still flow through LLP 0021 capability checks.
- When the assistant invokes an app action, the system should evaluate both the assistant's authority and the target app/service authority.
- Third-party assistants are a separate design problem and should not inherit system-assistant privileges by default.

### Prompt injection and untrusted content

If the assistant reads emails, messages, notes, or web content, that content is untrusted. The planner/executor must treat app-provided text and UI as adversarially controllable.

This implies:

- clear separation between user request and retrieved content
- explicit confirmation on risky actions
- no hidden instruction channels from app content into privileged execution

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

1. Define the assistant privileged role and confirmation/audit surfaces.
2. Add app action and state-query declarations to the Expo SDK.
3. Add a stable registration API for native apps.
4. Build the action registry and invocation path.
5. Implement the fulfillment ladder: system APIs, app actions, then LLP 0023 fallback.
6. Ship the first-party assistant on top of that stack and dogfood it aggressively.

## Open questions

1. What should the ranking policy be when multiple apps expose an action that could satisfy the same request?

2. How much personalization and long-term memory should the assistant have, and where should that state live?

3. Should third-party assistants ever be allowed to register as the system default, or should Expose reserve that role for the first-party assistant?

4. What is the right activation UX on phones: wake word, hardware button, swipe gesture, or a mix of all three?
