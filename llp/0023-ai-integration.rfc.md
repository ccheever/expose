# LLP 0023: AI Integration

**Type:** RFC
**Status:** Draft
**Systems:** AI, Runtime, SDK, System Services
**Author:** Charlie Cheever / Claude
**Date:** 2026-04-08
**Related:** LLP 0021, LLP 0007, LLP 0010

## Summary

AI is the most important thing happening in computing right now. Expose should treat it as a first-class system concern, not a bolt-on. This RFC proposes two complementary systems:

1. **Programmatic introspection for agents** — giving AI models rich, structured access to device state so they can navigate, test, and automate.
2. **A system-level intelligent assistant** — a Siri-like experience that actually works, backed by real models and deep system integration.

## Proposal 1: Agent-Friendly Introspection

AI agents (coding assistants, test harnesses, accessibility tools, automation bots) need to understand what is happening on the device. Today's mobile platforms make this unnecessarily hard — screen readers, accessibility trees, and debug bridges are afterthoughts bolted onto opaque view hierarchies.

Expose will design for agent observability from day one.

### What agents need

- **Structured UI tree** — a machine-readable representation of what is on screen, with semantic labels, not just pixel coordinates. The compositor (LLP 0007) already owns the scene graph; exposing a queryable, subscribable view of it is natural.
- **Intent vocabulary** — agents need to express actions like "tap the send button" or "scroll to the bottom of the conversation" in terms of meaning, not coordinates. This means the UI framework needs stable identifiers and semantic roles on interactive elements.
- **App state inspection** — what app is in the foreground, what text is in the focused field, what notifications are pending, what the current route/screen is. This is the kind of thing React DevTools gives you but at the OS level.
- **System state queries** — battery, connectivity, location, active permissions, running services. Agents doing end-to-end testing or automation need to check preconditions and postconditions.
- **Action execution** — injecting taps, swipes, text input, and system gestures programmatically. Android's UiAutomator / Espresso and iOS's XCUITest do this, but they're test-only. Expose could offer a unified automation API that works for both testing and agent-driven interaction.
- **Screenshot and screen recording** — fast, low-overhead capture for visual grounding. Agents increasingly use vision; make it cheap.

### Overlap with Exact

The "Exact" app concept (a native app type distinct from Expo apps) might be the right place to explore tighter agent integration. If Exact apps have a more structured, inspectable runtime, they could be naturally agent-friendly in ways that arbitrary web content is not.

### Overlap with developer tools

Most of what agents need is also what developers need. A good agent introspection API is also a good DevTools protocol. Consider designing one protocol that serves both. Chrome DevTools Protocol (CDP) is a precedent — it was designed for developer tools but became the de facto agent automation interface for the web.

### Tight feedback loops

The key insight: shorten the loop between "agent observes state" -> "agent takes action" -> "agent observes result." If each step takes 500ms and requires a screenshot round-trip, agents are slow and brittle. If each step is a fast structured query + semantic action, agents become practical for real-time use.

## Proposal 2: System-Level Intelligent Assistant

Every phone has a voice assistant. They are all bad. Expose will build one that is actually good by:

1. Using real, capable AI models instead of intent-matching pipelines
2. Giving the assistant deep system integration through the same introspection APIs from Angle 1
3. Making it easy for apps to expose actions and state to the assistant

### What it should be able to do

Natural language requests like:
- "Send a message on Twitter to Daehyeon saying we should grab coffee this week"
- "Check my calendar — what meetings do I have tomorrow night or Thursday night?"
- "Turn on do not disturb until my 3pm meeting ends"
- "Find that photo I took of the whiteboard last Tuesday"
- "Read me the last three messages in the #eng Slack channel"

This requires the assistant to:
- Understand which app to use
- Navigate to the right screen
- Fill in fields and tap buttons
- Read back results
- Handle multi-step flows (auth prompts, confirmation dialogs, etc.)

### App integration model

Apps could expose structured capabilities to the assistant:
- **Action declarations** — "this app can send messages, search photos, create events"
- **Parameter schemas** — what inputs each action takes
- **State queries** — what the app can report back

This is similar to Android's App Actions / iOS's App Intents but could be deeper. Since Expose apps are Expo/React Native, we could define a declarative API at the component/route level that the assistant can discover and invoke without screen-scraping.

### Model hosting

Where does the AI model run?

| Option | Pros | Cons |
|--------|------|------|
| **On-device only** | Privacy, offline, no cost | Limited model size, slow on mobile silicon |
| **Expo-provided cloud model** | Good default experience, controlled quality | Dependency on Expo infra, ongoing cost, privacy concerns |
| **User-chosen cloud provider** | Freedom, competition | Fragmented experience, support burden |
| **Hybrid** | Best of both — small model on-device for quick/private tasks, cloud for complex ones | Complexity, two inference stacks |

The proposed default: **Expo-provided cloud model, but trivially easy to switch providers.** It works out of the box but doesn't lock you in.

The provider-switching mechanism should be a system setting, not per-app. You pick your AI provider like you pick your search engine in a browser.

### Relation to Tuft / Openclaw / other agent platforms

Should an Expose device be a "Tuft device" or a "security-hardened Openclaw machine"? This is a strategic question about whether to adopt an existing agent runtime or build a native one.

Arguments for adopting an existing platform:
- Ecosystem and model support come for free
- Less to build and maintain

Arguments for building native:
- Deeper integration with Expose's capability model (LLP 0021)
- Can enforce Expose's security and permission model on agent actions
- Not dependent on another project's roadmap

A middle path: build the native introspection/action APIs (Angle 1), then provide adapters so that agent frameworks like Tuft, Openclaw, or others can plug in. The OS owns the capability boundary; agent runtimes are just clients.

## Security Considerations

AI + system access is a potent combination that needs careful guardrails:

- **Permission model** — the assistant should go through the same capability broker (LLP 0021) as any other app. "Send a message" requires the messaging permission. The user should see what the assistant is about to do before it does it, at least for sensitive actions.
- **Confirmation UX** — for destructive or high-stakes actions (sending money, deleting files, posting publicly), always confirm. For low-stakes actions (checking calendar, reading notifications), act immediately.
- **Prompt injection** — if the assistant reads app content (emails, messages, web pages) to answer questions, that content could contain adversarial instructions. The system needs to treat app-provided content as untrusted input to the model.
- **Audit trail** — log what the assistant does so users can review and undo. This is also valuable for debugging agent behavior.
- **Agent sandboxing** — third-party agents (not the system assistant) should run in a capability-restricted sandbox. They get only the permissions the user grants, with the same lease model as regular apps.

## Open Questions

1. **How much runs on-device vs. cloud?** On-device models are getting better fast but are still limited. What's the minimum viable on-device capability? (Probably: voice transcription, simple commands, offline fallback.)

2. **What's the assistant activation model?** Wake word? Hardware button? Always-listening? Swipe gesture? All of the above?

3. **How do third-party apps declare assistant-compatible actions?** A new API surface in the Expo SDK? An extension of the capability manifest (LLP 0009)?

4. **Should the introspection API be a system service or a debug protocol?** If it's a system service, it's always available (good for agents) but is an attack surface. If it's debug-only, agents can't use it in production.

5. **What's the right trust model for the system assistant vs. third-party agents?** The system assistant probably gets broader access by default (like how iOS gives Siri special entitlements). Third-party agents go through the normal capability broker.

6. **Voice vs. text vs. multimodal input?** The assistant should handle all three, but what's the primary interaction mode? Voice is natural on phones but awkward in public. Text is private but slow. Camera/screen input enables "what is this?" interactions.

7. **Relationship to Exact apps?** If Exact apps have a more structured runtime, they might be naturally better assistant targets. Does this create a two-tier ecosystem where Exact apps are first-class assistant citizens and Expo apps are second-class?

## Implementation Roadmap

1. Survey existing agent introspection protocols (CDP, Android Accessibility, AT-SPI, UI Automation) to identify the right abstraction level
2. Prototype a minimal introspection API on top of the compositor's scene graph
3. Define the assistant action declaration format as an extension to the Expo SDK
4. Evaluate on-device model options (Gemma, Phi, Llama variants) for basic assistant tasks
5. Define the model provider abstraction and switching UX
6. Build the system assistant as a first-party app using the introspection API — dogfood the agent APIs
