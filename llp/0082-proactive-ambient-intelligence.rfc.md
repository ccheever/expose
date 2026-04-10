# LLP 0082: Proactive Ambient Intelligence

**Type:** RFC
**Status:** Draft
**Systems:** AI, Runtime, System Services, Compositor, Notifications, Privacy
**Author:** Charlie Cheever / Claude
**Date:** 2026-04-09
**Related:** LLP 0017, LLP 0021, LLP 0023, LLP 0024, LLP 0025, LLP 0069, LLP 0070, LLP 0072

## Summary

Exposé should support **proactive intelligence**: the device observing patterns in how it is used, reasoning about context, and offering help *before* the user asks. This is distinct from the reactive assistant (LLP 0024), which waits for a user request. Proactive intelligence is the device noticing "you always check the weather before your morning run" and surfacing the forecast at 6:55am — or noticing "you've been comparing flights for ten minutes" and offering to help.

This RFC defines what proactive intelligence is allowed to observe, how it reasons, how it surfaces suggestions, how users control it, and the privacy architecture that makes it trustworthy. The central constraint is: **all observation and reasoning happens on-device. Nothing leaves the phone without explicit user action.**

## Motivation

### The gap between reactive and proactive

LLP 0024 defines a strong reactive assistant: the user asks, the assistant does. But the most useful assistant is one that anticipates. Today's phones are passive tools — they wait for input. A phone that understands your patterns and context can save dozens of small decisions per day.

Examples of what proactive intelligence enables:

- **Routine awareness.** "You usually leave for work at 8:15. Traffic is bad today — leave by 7:50 to arrive on time." Surfaced at 7:40 as a notification.
- **Task continuation.** "You were researching restaurants for Saturday. Here are the three you bookmarked, and one has a cancellation tonight." Surfaced when the user opens the browser.
- **Context-aware suggestions.** "You're in a meeting with Daehyeon (from your calendar). His latest message in Slack mentions the Q3 roadmap — want me to pull it up?" Surfaced as a quiet suggestion when the user glances at the phone during a meeting.
- **Anomaly detection.** "Your electricity bill is 40% higher than last month." Surfaced when the user opens their banking app.
- **Predictive actions.** "You always set DND during your 1-on-1 with your manager. Want me to do that automatically?" Offered after the pattern is observed three times.

### Why existing platforms don't do this well

- **iOS** has Siri Suggestions and Shortcuts Automations, but they are shallow pattern-matching (app usage at time-of-day) with no semantic understanding. Siri cannot reason about *why* you do something or *what* you might need next.
- **Android** has Adaptive features and Google Assistant routines, but they are tightly coupled to Google's cloud services and the proactive suggestions are limited to a small set of hardcoded patterns.
- **Both** lack the semantic substrate to understand what the user is *doing* inside apps. They can see "user opened Maps at 8am" but not "user is looking at directions to the office and traffic is bad."

Exposé has three structural advantages:

1. **The semantic tree (LLP 0023/0069).** Exposé can observe *what the user is doing*, not just *which app is open*. The semantic tree provides structured, machine-readable context about the current screen.
2. **On-device AI (LLP 0025).** Reasoning can happen locally without sending behavioral data to the cloud. This is the privacy architecture that makes ambient observation acceptable.
3. **The assistant action model (LLP 0024).** When the system decides to suggest something, it has structured actions to offer — not just text suggestions, but executable plans.

### The trust problem

Proactive intelligence is the feature most likely to feel creepy if done wrong. "How does my phone know I'm about to do that?" is one step from "my phone is spying on me."

The entire design must start from trust. Every observation, every inference, every suggestion must be explainable, controllable, and local. The user must always be able to answer: "What does my phone know about me, and how can I make it forget?"

## Design

### Principles

1. **On-device only.** All observation, pattern learning, and reasoning happen on the phone. Cloud models are never used for ambient observation. Cloud inference is only invoked if the user explicitly acts on a proactive suggestion that requires it (e.g., "yes, book that restaurant" triggers a cloud-backed assistant flow via LLP 0024).

2. **Observe structure, not content.** The proactive system observes *what the user is doing* (semantic roles, screen types, app transitions, action patterns) but does not store *what the user is reading or writing* (message text, document content, browsing history). Pattern: "user checks weather app then opens running app most mornings." Not pattern: "user read an article about divorce lawyers."

3. **Suggestions, never actions.** Proactive intelligence *suggests*. It never acts autonomously. Every proactive output is a suggestion the user can accept, dismiss, or ignore. The user's explicit command (via LLP 0024) is the only path to action.

4. **Transparent and controllable.** The user can see every pattern the system has learned, every suggestion it has made, and can delete any or all of it. The system explains *why* it made a suggestion ("I noticed you usually check the weather before your run").

5. **Earnable, not presumptuous.** The system starts quiet and becomes more proactive as it learns. It does not make suggestions until a pattern is observed at least three times. Early suggestions are cautious and low-interruption. The system backs off if suggestions are dismissed.

6. **Complementary to the reactive assistant.** Proactive intelligence feeds into the LLP 0024 assistant but does not replace it. The assistant can use learned context to give better answers ("What's the weather?" → the assistant knows you're about to run and gives wind/rain info, not just temperature). But the proactive system never hijacks the assistant's attention.

### Architecture

The proactive system has four layers:

```
┌─────────────────────────────────────────────────┐
│              Suggestion Surface                  │
│  (notifications, lock screen, assistant hint,    │
│   in-context card, ambient glance)               │
└──────────────────────┬──────────────────────────┘
                       │
┌──────────────────────┴──────────────────────────┐
│              Reasoning Engine                    │
│  (on-device model, pattern → suggestion,         │
│   relevance scoring, timing decisions)           │
└──────────────────────┬──────────────────────────┘
                       │
┌──────────────────────┴──────────────────────────┐
│              Pattern Store                       │
│  (learned routines, recurring sequences,         │
│   contextual associations, preference signals)   │
└──────────────────────┬──────────────────────────┘
                       │
┌──────────────────────┴──────────────────────────┐
│              Observation Layer                   │
│  (semantic tree events, app lifecycle,           │
│   system state, time, location, sensors)         │
└─────────────────────────────────────────────────┘
```

#### Observation Layer

The observation layer collects structured signals from the device. It does **not** have direct access to the semantic tree's content — it receives anonymized event streams.

Observable signals:

- **App lifecycle events.** App launched, foregrounded, backgrounded, closed. No content — just which app and when.
- **Screen type transitions.** "User moved from a list screen to a detail screen in the travel app." Derived from route/screen identity in the semantic tree, but the actual content (which flight, which hotel) is not retained.
- **Semantic action patterns.** "User invoked a search action, then a select action, then a share action." The action types, not the parameters.
- **System state.** Time of day, day of week, location (coarse — neighborhood or city, not GPS coordinates by default), connectivity, battery, charging state, motion state (stationary, walking, driving — from accelerometer, not GPS tracking).
- **Notification interactions.** Which notification channels the user opens, dismisses, or acts on. Not the notification content.
- **Calendar metadata.** Event titles and times from the system calendar (not third-party calendar apps unless they expose state queries per LLP 0024). Used for "you have a meeting in 15 minutes" awareness.
- **Media state.** Whether music/podcast is playing, playback duration patterns. Not what is playing.

Signals the observation layer explicitly **does not collect**:

- Text typed by the user
- Message or email content
- Browsing URLs or page content
- Photo or camera content
- Clipboard contents
- Biometric data
- Precise GPS tracks (coarse location only, and only when location services are enabled)
- Voice or audio content
- Content of files the user opens

This is a hard boundary, not a default. The observation layer's code is auditable and the data it produces is inspectable in Settings.

#### Pattern Store

The pattern store holds learned behavioral patterns. Patterns are abstractions over observed events, not recordings of events.

Pattern types:

**Routines**
Recurring sequences tied to time and context. "Weekday mornings between 6:45 and 7:15, user checks weather → opens running app." Stored as: trigger conditions (time window, day pattern, location) + expected sequence (app/screen/action types) + confidence (observation count, recency).

**Contextual associations**
Relationships between context and behavior. "When connected to office Wi-Fi, user checks Slack within 5 minutes." Stored as: context predicate + associated behavior + confidence.

**Preference signals**
Implicit preferences derived from repeated choices. "User always dismisses sports notifications but opens news notifications." Stored as: category + disposition + confidence.

**Task fragments**
Incomplete multi-step tasks the user started but didn't finish. "User searched for flights to New York, viewed three options, but didn't book." Stored as: app + semantic action sequence + last interaction time + completion state. Task fragments expire after a configurable window (default: 7 days).

Pattern storage rules:

- Patterns are stored locally, encrypted at rest (same partition as LLP 0025 session state).
- Patterns never leave the device. Not in backups, not in device migration (the new device learns its own patterns). Exception: the user can explicitly export their pattern store for personal use, but this is a deliberate action, not a default.
- Patterns decay. Confidence decreases over time if the pattern is not reinforced. Patterns below a confidence threshold are pruned automatically.
- The user can view all patterns in Settings → Intelligence → Learned Patterns. Each pattern shows what was learned, when it was last reinforced, and a "Forget this" button.
- The user can clear all patterns at once ("Forget everything") or selectively by category.
- Patterns are associated with the current user profile. Multi-user devices (if supported) have separate pattern stores.

#### Reasoning Engine

The reasoning engine decides *when* and *what* to suggest. It runs on the on-device AI runtime (LLP 0025 Tier 1 model for complex reasoning, Tier 0 for lightweight pattern matching).

The engine evaluates patterns against current context continuously but at low frequency (not every frame — every few seconds when the screen is on, less often when idle). It produces **suggestion candidates**: potential proactive actions with a relevance score.

Inputs to the reasoning engine:

- Current context (time, location, active app, screen type, system state)
- Matched patterns from the pattern store
- Calendar lookahead (next 2 hours of events)
- Recent notification state (unread count, channels with activity)
- Task fragments (unfinished tasks from recent sessions)
- Suggestion history (what was recently suggested, accepted, or dismissed)

The engine applies several filters before surfacing a suggestion:

**Relevance threshold.** The suggestion must score above a minimum relevance bar. The bar is higher when the user is actively engaged (typing, scrolling, in a meeting) and lower when the user is idle (lock screen, just picked up the phone).

**Interruption budget.** The system limits how many proactive suggestions it makes per hour. Default: at most 3 suggestions per hour, at most 10 per day. These limits are configurable in Settings. A suggestion that was dismissed reduces the budget for similar suggestions (see "Backoff" below).

**Sensitivity filter.** Suggestions that would reveal sensitive context ("you were looking at medical information") are suppressed unless the device is unlocked with biometrics and no one else is nearby (as far as the system can determine). When in doubt, suppress.

**Duplicate suppression.** The same suggestion is not offered twice within a window (default: 24 hours for dismissed suggestions, 1 hour for expired-without-interaction suggestions).

**Backoff.** If the user dismisses a category of suggestions repeatedly, the system reduces frequency for that category. Three dismissals in a row → suggestions in that category are halved. Five in a row → that category is muted for a week. Ten in a row → the system asks "Should I stop suggesting this?" and the user can permanently disable the category.

#### Suggestion Surface

Proactive suggestions are surfaced through existing OS surfaces, not a new dedicated UI. The system chooses the surface based on interruption level and context:

**Lock screen glance.** Low-interruption suggestions shown on the lock screen when the user picks up the phone. "Traffic to work: 35 min (10 min longer than usual)." Disappears after the user unlocks. No notification sound or vibration. This is the primary surface for routine-based suggestions.

**Notification (Passive tier).** Suggestions surfaced as LLP 0070 Passive-tier notifications. They appear in the notification shade but do not interrupt. "You usually check the weather around now — it's 52°F and rainy." Tapping the notification can either open the relevant app or invoke an assistant action.

**In-context card.** A suggestion shown within the app the user is currently using, if the app opts in. "You've been comparing these three flights — want me to set a price alert?" Shown as a system-owned overlay card, not injected into the app's UI. The app declares support for in-context suggestions via the assistant action manifest (LLP 0024).

**Assistant hint.** When the user opens the assistant (LLP 0024), the proactive system can pre-populate suggested actions. "Good morning. You have a meeting at 9 with Sarah. Traffic is light. Your running app shows yesterday's route had construction — want an alternative?"

**Ambient display.** If the device has an always-on display, low-priority proactive information (next calendar event, current weather, step count) can appear there. This is a display concern, not an intelligence concern — the proactive system provides the data, the compositor decides how to show it.

### Proactive categories

The system ships with a set of built-in proactive categories. Each category can be independently enabled/disabled in Settings.

#### Commute and travel
- Traffic conditions for regular commutes
- Departure time suggestions based on calendar + traffic
- Transit schedule for regular routes
- Flight status for upcoming trips (from calendar events)

#### Daily routines
- Weather before outdoor activities
- Charging reminders when battery is low and a trip is upcoming
- DND suggestions before recurring meetings
- App suggestions based on time-of-day patterns

#### Task continuation
- Unfinished shopping carts, booking flows, form fills
- Research sessions that were interrupted
- Drafts that were started but not sent (if the app exposes this via state query)

#### Notifications intelligence
- Summary of accumulated notifications during DND/Focus
- Highlight of notifications from contacts the user usually responds to quickly
- Quiet suggestion to mute channels the user consistently ignores

#### Financial awareness
- Unusual charges (if banking app exposes structured data via state query)
- Bill reminders from calendar events
- Subscription renewal reminders

#### Health and wellness
- Activity reminders based on inactivity detection (accelerometer)
- Bedtime suggestions based on observed sleep patterns
- Screen time awareness (not a nag — a neutral "you've been on your phone for 2 hours" if the user has opted in)

Third-party apps can declare their own proactive categories through the assistant action manifest (LLP 0024). The proactive system can then learn patterns involving those categories and surface app-specific suggestions. This must go through the same signed-manifest, capability-reviewed pipeline as other assistant actions.

### Privacy architecture

This is the most important section of the RFC.

#### The core guarantee

**The proactive system never sends behavioral data off the device.** Not to Expo's servers, not to AI providers, not to app developers, not to analytics services. The patterns the system learns exist on the phone and nowhere else.

This guarantee must be enforced architecturally, not just by policy:

- The observation layer runs in an isolated process with no network access. It communicates with the pattern store through a narrow IPC channel that accepts only structured pattern events, not raw data.
- The pattern store is encrypted at rest using the device's hardware-backed keystore. It is not included in cloud backups.
- The reasoning engine runs in the same isolated process as the observation layer. It can read the pattern store and produce suggestion candidates, but it cannot make network requests.
- The suggestion surface is the only component that crosses the isolation boundary. It receives structured suggestion objects (title, body, action reference, relevance score) but not the underlying patterns or observations.

#### What the user sees

Settings → Intelligence shows:

- **Learned Patterns.** A browsable list of everything the system has learned. Each entry shows the pattern in plain language ("Weekday mornings: you check weather, then open Strava"), when it was last observed, and confidence level. "Forget" button per pattern and "Forget All" at the top.
- **Recent Suggestions.** History of proactive suggestions, whether they were accepted, dismissed, or expired. "Why did you suggest this?" expands to show which pattern triggered it.
- **Category Controls.** Per-category toggles (Commute, Routines, Tasks, Notifications, Financial, Health). Master toggle to disable all proactive intelligence.
- **Interruption Settings.** Max suggestions per hour/day. Quiet hours (separate from DND — "don't suggest things while I'm sleeping even if I pick up my phone").
- **Data Usage.** How much storage the pattern store uses. What signals are being observed (with explanations). No surprises.

#### Relationship to LLP 0021 capabilities

The proactive system is a privileged system service, not an app. It holds capabilities through its system role, similar to the system assistant (LLP 0024).

Required capabilities:

- `ui.observe` — to receive semantic tree events (screen type transitions, action patterns). Scoped to structural metadata only, not content.
- `system.inspect` — to observe system state (connectivity, battery, charging, motion).
- `calendar.read` — to read calendar metadata for time-aware suggestions.
- `notifications.metadata` — to observe notification interaction patterns (not content).
- `location.coarse` — neighborhood-level location for commute and context awareness. Only when location services are enabled by the user.

The proactive system does **not** hold:

- `ui.act` — it cannot perform actions. It can only suggest.
- `screen.capture` — it cannot take screenshots.
- `automation.inject` — it cannot inject input.
- Any content-reading capability beyond calendar metadata.

When a user acts on a proactive suggestion, the action is dispatched through the LLP 0024 assistant, which has its own capability model and confirmation requirements. The proactive system hands off to the assistant; it does not execute actions itself.

#### Prompt injection resilience

The observation layer processes structured semantic events, not free-text content. An app cannot inject instructions into the proactive system by displaying specific text on screen, because the observation layer does not read text content.

However, an app could theoretically manipulate its semantic metadata (screen type names, action labels) to influence pattern learning. Defenses:

- Pattern learning normalizes semantic metadata. Unusual or rapidly-changing metadata is treated as noise.
- Patterns are cross-validated across multiple observation sessions before they influence suggestions.
- The reasoning engine treats all app-sourced metadata as untrusted input (same principle as LLP 0024).

### Interaction with other systems

#### LLP 0024 (System Assistant)

The assistant is the primary action path for proactive suggestions. When the user accepts a proactive suggestion, the system constructs an assistant request from the suggestion's action reference and feeds it into the LLP 0024 planner. From that point, the normal assistant flow applies — confirmation, prepare/commit, audit trail.

The assistant can also *query* the proactive system for context enrichment. When the user says "What's my schedule today?", the assistant can ask the proactive system: "What patterns are relevant right now?" and get back "user usually leaves for work at 8:15; traffic is currently heavy." This makes the assistant's response more useful without the user having to ask for traffic specifically.

#### LLP 0025 (AI Runtime)

The proactive system uses Tier 0 models for lightweight pattern matching (routine detection, simple relevance scoring) and Tier 1 on-device models for more complex reasoning (cross-pattern analysis, natural-language suggestion generation, context summarization).

Cloud models are never used for proactive observation or reasoning. If a proactive suggestion leads to an assistant action that requires cloud inference (per LLP 0024/0025 routing), the cloud model receives only the user's explicit request, not the proactive context that triggered it.

#### LLP 0069 (Agent-Native OS)

The proactive system is another consumer of the semantic substrate, classified as a system service. It observes the semantic tree at the structural level (screen types, action types, navigation events) but does not consume element-level content. It is a lower-privilege consumer than the system assistant or accessibility services.

#### LLP 0070 (Notifications)

Proactive suggestions use the notification system for delivery when appropriate (Passive tier). The proactive system also *learns from* notification interactions (which channels the user engages with) to improve notification-related suggestions.

The notification system's AI summarization (LLP 0070) and the proactive system's notification intelligence are complementary: summarization condenses what's there; proactive intelligence predicts what matters and suggests actions.

#### LLP 0072 (System Policy Orchestration)

The proactive system should inform the policy orchestrator about predicted near-term user activity. If the proactive system predicts the user is about to start a workout (based on routine patterns), the policy orchestrator can pre-warm the GPS and health sensors rather than waiting for the app to request them. This is a performance optimization, not a privacy concern — the orchestrator receives "expect high-activity mode soon," not "user is about to go running."

### Performance and resource budget

The proactive system must be invisible in terms of battery and performance impact.

Budgets:

- **CPU.** Observation and pattern matching: < 1% average CPU over a day. Reasoning engine invocations: < 50ms each, at most every 10 seconds when screen is on, every 60 seconds when screen is off.
- **Memory.** Pattern store: < 10 MB. Observation buffer (in-memory event window): < 2 MB.
- **Battery.** Total proactive system impact: < 1% of daily battery. If the system detects it is exceeding this budget (thermal or power monitoring via LLP 0072), it reduces observation frequency.
- **Storage.** Pattern store on disk: < 50 MB including encrypted overhead.

The reasoning engine should be deferrable work — it runs when the device is idle, not when the user is actively interacting. Suggestions are pre-computed and cached; the suggestion surface just reads from the cache.

### First-run and onboarding

The proactive system is **on by default** but **quiet at first**.

- During device setup, a single screen explains: "Your phone learns your routines to offer helpful suggestions. Everything stays on this device. You can see what it learns and turn it off anytime in Settings → Intelligence."
- For the first week, the system observes but does not suggest. It is learning.
- After the first week, suggestions begin at a low rate (at most 1-2 per day). The rate increases as the system's confidence in its patterns grows.
- The first few suggestions include a "How did I know this?" link that explains the pattern. This builds trust.

### Measuring success

The proactive system's value is measured by:

- **Acceptance rate.** What fraction of suggestions does the user act on? Target: > 30% after the learning period.
- **Dismissal-to-mute ratio.** How often do users dismiss suggestions vs. muting the category entirely? High mute rates indicate a miscalibrated category.
- **Time saved.** For accepted suggestions, how much time did the user save compared to doing the task manually? Estimated from historical task completion times.
- **Retention.** Do users keep proactive intelligence enabled over time? A feature that 90% of users disable in the first month has failed.

All metrics are computed on-device. They are not telemetry — they feed back into the reasoning engine to improve suggestion quality.

## Alternatives considered

### Cloud-based behavioral learning

Rejected. Sending behavioral data to the cloud for pattern analysis would produce better models but would destroy user trust. The privacy cost is too high and the on-device capability is sufficient for the patterns that matter most (routines, context associations, task continuation). Cloud-based behavioral analysis is also what Google does with Android, and competing on Google's turf with Google's approach is not a winning strategy.

### Proactive intelligence as part of the assistant (LLP 0024)

Rejected as the primary architecture. The assistant is a reactive system with a conversation model. Proactive intelligence needs a continuous observation model that doesn't fit the assistant's session-based design. However, the two systems feed into each other — the proactive system enriches the assistant's context, and the assistant is the action path for proactive suggestions.

### Opt-in only

Rejected. An opt-in proactive system would be used by < 5% of users, defeating the purpose. The system should be on by default with strong privacy guarantees and easy controls. Users who don't want it can turn it off, but the default should be the useful one.

### Deep content analysis

Rejected for the default system. Reading message content, email text, and browsing history would enable more powerful suggestions but crosses a trust line. The observation layer's "structure, not content" principle is a hard boundary. If future work shows that users want content-aware proactive intelligence (e.g., "remind me about that email from Sarah"), it should be a separate, explicitly-opted-in mode with its own privacy disclosures.

## Implementation plan

This RFC depends on LLP 0025 (on-device AI runtime) for inference and LLP 0023 (semantic substrate) for structured observation. It should be implemented after the system assistant (LLP 0024) has a basic working version, since the assistant is the action path for proactive suggestions.

1. Build the observation layer with app lifecycle and system state signals. No semantic tree integration yet — start with simple time/app/context patterns.
2. Build the pattern store with routine detection and decay logic.
3. Build the reasoning engine with relevance scoring and interruption budgeting.
4. Add lock screen glance and Passive notification surfaces for suggestions.
5. Integrate with the semantic tree for screen type and action pattern observation.
6. Add calendar-aware suggestions (commute, meeting prep, DND).
7. Add task continuation (unfinished flows detected via semantic action sequences).
8. Build the Settings → Intelligence UI for pattern inspection and controls.
9. Add in-context card surface with app opt-in.
10. Add assistant context enrichment (proactive system feeds context to LLP 0024 planner).
11. Add third-party proactive category support via assistant action manifest.
12. Performance validation against the resource budget.

## Open questions

1. **How coarse is "coarse location"?** Neighborhood-level is vague. Should it be a fixed radius (e.g., 500m)? A named place (home, work, gym)? The user teaching the system named locations is more private and more useful than raw coordinates, but it requires an onboarding flow.

2. **Should pattern learning transfer across devices?** The current proposal says no — each device learns its own patterns. But if a user gets a new phone, losing all learned patterns is a bad experience. A middle ground: export an encrypted pattern snapshot that only restores on a device authenticated with the same biometrics. Needs design.

3. **How does proactive intelligence interact with Focus modes?** If the user is in "Work" Focus, should the system suppress personal routine suggestions? Probably yes, but the mapping between Focus modes and proactive categories needs to be explicit.

4. **What is the right backoff curve?** The current proposal (3 dismissals → halve, 5 → mute for a week, 10 → ask to disable) is a guess. Needs user research.

5. **Should the proactive system learn from the assistant's conversation history?** Currently no — the assistant's session state is purged on expiry (LLP 0025). But if the user asks the assistant "what's the weather?" every morning, the proactive system could learn that pattern from assistant invocation events (not conversation content). This is a gray area.

6. **Third-party abuse.** An app could declare proactive categories that are really just advertising ("You haven't opened our app in 3 days — come back!"). The review process needs clear rules about what constitutes a legitimate proactive category vs. a re-engagement nag.

7. **Accuracy expectations.** How wrong can the system be before users lose trust? A weather suggestion that's slightly off is fine. A suggestion that reveals the user was looking at something sensitive ("continue your medical research?") when someone else can see the screen is a trust-destroying event. The sensitivity filter needs to be conservative, but how conservative?

8. **Interaction with parental controls.** If a child's device has proactive intelligence, should parents be able to see learned patterns? This intersects with the multi-user profile question and LLP 0077 (accounts and identity).
