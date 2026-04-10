# LLP 0070: Notifications

**Type:** RFC
**Status:** Draft
**Systems:** Notifications, Compositor, Push, Assistant, AI, Privacy
**Author:** Charlie Cheever / Claude
**Date:** 2026-04-09
**Related:** LLP 0002, LLP 0016, LLP 0021, LLP 0022, LLP 0024, LLP 0025, LLP 0028, LLP 0036, LLP 0045, LLP 0069, LLP 0080

## Summary

This RFC defines Exposé's notification architecture, from producer-side APIs through system routing and presentation to cross-device sync. The proposed design:

1. **Four priority tiers**: Emergency, Urgent, Normal, Passive. Plus **Active** as an orthogonal presentation mode for ongoing state (used for Live Activities).
2. **Mandatory notification channels** — apps must declare channels in their manifest and users control them per-channel.
3. **Strict default-deny with contextual prompts** — apps cannot request notification permission at first launch. Contextual, in-app prompting only.
4. **Live Activities as the primary format for ongoing state** — not a bolt-on. Delivery tracking, navigation, timers, call state, and playback state are all Live Activities, not streams of text notifications.
5. **iOS-style Focus modes with sensible defaults** — ship with Work / Personal / Sleep / Driving preconfigured, customizable if the user wants.
6. **AI summarization, smart grouping, and priority ranking are default-on**, no opt-out, running on-device via LLP 0025.
7. **Lock screen shows notifications with content hidden** until the user authenticates via biometrics — best of privacy and convenience.
8. **Split architecture**: a notification service daemon owns routing, policy, and history; the compositor owns the presentation surfaces.
9. **Full cross-device sync** through the Exposé account system (LLP 0058 Step 21), bidirectional dismiss/read/reply state.
10. **Emergency tier requires explicit approval** — like iOS Critical Alerts, restricted to medical/emergency/safety use cases.

Notifications are a consumer of the agent-native substrate (LLP 0069): every notification is a semantic node with actions, states, and accessibility properties. Agents (including the system assistant, screen readers, and voice control) can read and act on notifications through the same unified interface they use for everything else.

## Motivation

Notifications are one of the most visible and most abused parts of any mobile OS. Done well, they are the system's way of surfacing what matters at the moment it matters. Done badly, they become a firehose of interruptions that teaches users to tune them out.

The existing mobile platforms have each made different tradeoffs:

- **iOS** has good grouping, good privacy defaults, and Focus modes. It is restrained about interactivity and has been slow to add Live Activities. Critical Alerts are well-governed but rare. Apple's execution on notification UX is generally strong, though user-facing management can feel buried.
- **Android** has richer interactive notifications, mandatory channels, and deep customization. But the fragmentation across OEMs means the experience is inconsistent. Google has pulled back on some interactivity features over time as apps abused them.
- **Both** have the same problem: most apps request notification permission at first launch, and users either blanket-allow (making the firehose worse) or blanket-deny (making legitimate notifications invisible).

Exposé's opportunity:

1. **Strict producer-side discipline.** Apps cannot have notification permission by default. They must earn it in context, for specific channels, with visible rationale.
2. **Smart routing.** On-device AI summarizes, groups, and ranks notifications so the user sees what matters without seeing everything.
3. **Live Activities first.** Anything with ongoing state becomes a Live Activity, not a notification stream. "Uber is 5 minutes away" → "Uber is 3 minutes away" → "Uber is 1 minute away" should be *one* glanceable UI, not three notifications.
4. **Agent-native by default.** Notifications are semantic nodes that agents can read and act on. The system assistant can say "you have a message from Sarah — want me to read it?" and get a clean answer because it is reading the same substrate VoiceOver would.
5. **Honest about trade-offs.** Notifications that require attention interrupt; those that don't should be silent. The system enforces this classification rather than trusting each app to self-classify honestly.

## Design

### The four priority tiers

Notifications have four priority tiers that govern interruption behavior. Every notification must be classified into exactly one tier by the producing app, subject to system override.

#### Emergency

Bypasses everything — silent mode, Do Not Disturb, Focus modes, all user interruption controls. Restricted to medical, emergency services, and safety-critical use cases. Requires explicit Exposé approval (similar to iOS Critical Alerts). Abuse = immediate capability loss and developer identity warning.

Use cases:
- Severe weather alerts
- Critical health monitoring (glucose alerts, heart arrhythmia)
- Emergency contact from safety apps
- AMBER alerts, civil emergency broadcasts
- Caregiver emergency notifications

Presentation: full-screen alert on the lock screen, loud sound (overrides silent mode), heavy haptic, persistent until dismissed.

Approval process: documented criteria, review required before the `emergency_alert` capability can be declared. First-party system apps (Phone for incoming calls, clock for alarms) have implicit approval.

#### Urgent

Bypasses DND and Focus modes but respects silent mode. Time-sensitive personal communication and critical security events.

Use cases:
- Time-sensitive messages from priority contacts
- Security codes (2FA, account recovery)
- Ride-hailing service arrival notifications
- Delivery "driver is here" alerts
- Calendar reminders for imminent events
- Incoming calls from contacts

Presentation: banner + sound (respects silent mode) + haptic + persistent on lock screen. If the user is in DND, the notification is delivered but with reduced interruption (banner without sound).

#### Normal

The default tier. Respects DND, Focus modes, and silent mode. Most app notifications fall here.

Use cases:
- Messages from non-priority contacts
- Social media activity
- App updates and news
- Non-critical reminders

Presentation: banner + sound (if not silent and not DND) + notification shade + lock screen (if allowed by user setting) + badge.

#### Passive

Silent, goes to the shade only, no banner, no lock screen presence, no sound, no haptic. For information that is useful but not interruptive.

Use cases:
- Background task completion ("Photo backup finished")
- Status updates ("Connected to Wi-Fi network 'Home'")
- Low-priority app events
- Daily digest summaries

Presentation: shade entry, silent delivery, no user interruption.

#### Active (orthogonal to priority tiers)

Not a priority tier but a presentation mode. **Active** notifications represent ongoing state rather than discrete events: a call in progress, music playing, navigation running, a delivery in transit, a workout timer. These use Live Activities as their primary surface, not text notifications.

An Active presentation is not interruption-driven. It is persistent and glanceable. The user sees it when they want to check state (e.g., pulling down the shade, glancing at the lock screen, or looking at the status bar) but it does not generate repeated interruptions as state changes.

See "Live Activities as primary" below for details.

### Notification channels (mandatory)

Every app that sends notifications must declare one or more notification **channels** in its manifest. Channels are named categories within the app, each with its own user-visible label, default tier, and user-configurable state.

Example channel declaration for a delivery app:

```
notification_channels:
  - id: "order_updates"
    label: "Order status changes"
    default_tier: Normal
    description: "Your order has been placed, is being prepared, or is on the way."
  - id: "driver_arrival"
    label: "Driver arriving"
    default_tier: Urgent
    description: "Your driver is at the pickup or dropoff location."
  - id: "promotions"
    label: "Promotions and offers"
    default_tier: Normal
    description: "Discounts, new restaurants, and special offers."
```

User controls in Settings → Notifications → [App name]:
- Enable/disable the whole app (global off switch)
- Enable/disable per channel
- Override the tier per channel (downgrade or upgrade within limits — promotions cannot be upgraded to Urgent)
- Per-channel appearance settings (lock screen, badge, banner, sound)

Apps cannot create new channels at runtime — all channels are declared in the manifest. This prevents apps from sneaking new categories past the user by registering them after install.

**Why mandatory channels matter:** Without channels, users have one choice — all notifications from an app, or none. With channels, a user who loves a food delivery app but hates its marketing can disable promotions while keeping order updates. This turns "notifications from X" from a binary into a control surface.

### Strict default-deny with contextual prompting

Exposé's capability broker (LLP 0021) defaults notification permission to deny. Apps cannot change this at first launch — the system refuses to present a notification permission prompt during the first N seconds after app start.

Instead, apps must request notification permission **in context**, tied to a specific user action that makes notifications obviously useful. The prompt requires a rationale string that is shown to the user.

Example:
```
App calls: Notifications.request({
    channel: "driver_arrival",
    rationale: "Get notified when your driver is arriving so you don't have to watch the screen."
})
```

The system presents:
- The channel label and description
- The rationale
- Three options: Allow, Deny, Ask me later

The user's choice is persistent per channel and can be changed in Settings at any time.

**No manifest-declared "notifications required" shortcut.** Apps cannot force a first-launch prompt even if they declare that notifications are critical. The contextual prompt is the only path.

**Rationale strings are reviewed.** For Directory-verified apps (LLP 0020 trust tier 4), the rationale strings are reviewed during the approval process. Misleading rationales are a reason to reject or de-verify.

### Live Activities as the primary format for ongoing state

This is the biggest architectural bet in the notifications design.

iOS added Live Activities in iOS 16 as a bolt-on. They sit on the lock screen and in the Dynamic Island, show real-time information about ongoing events, and update via a special push pipeline. They have their own API, their own lifecycle, and are separate from regular notifications.

Exposé inverts this: **anything with ongoing state uses Live Activities.** Regular text notifications are for discrete events; Live Activities are for ongoing ones. No overlap.

Examples that are Live Activities (not notifications):
- A call in progress (incoming, outgoing, connected)
- Music playing (with album art and controls)
- Navigation route active
- Delivery in transit (ETA counting down)
- Uber ride tracking (driver location and ETA)
- Workout timer
- Laundry cycle remaining
- Package delivery countdown
- Sports game score (live updates)
- Flight status (boarding, in-air, delayed)
- Timer running
- Recording in progress

Examples that are regular notifications (discrete events):
- New message received
- Calendar reminder
- App update finished
- Account activity alert

Live Activities are:

- **Compositor-native.** They live in the compositor's scene graph and are updated via shared-memory (LLP 0008, LLP 0013, LLP 0063). No app process needs to wake up for an update.
- **Push-driven.** Updates arrive via the WebPush push service (LLP 0016). The app provides a layout template; the backend sends data; the compositor renders. The app can remain fully suspended.
- **Persistent.** They are displayed on the lock screen, in the notification shade, and (if hardware supports) in a Dynamic-Island-equivalent area of the status bar.
- **Interactive where appropriate.** A music Live Activity has play/pause/next controls. A call Live Activity has mute and end controls. Interactions invoke actions on the app's backend via the same semantic action dispatch (LLP 0023).
- **Agent-accessible.** Every Live Activity exposes its state and actions via the semantic substrate (LLP 0069). An agent can read "Uber ETA: 3 minutes" and act on "cancel ride" without the app running.

Why this matters: the iOS model wastes energy and interrupts the user for every status update. "Uber is 5 min" → "Uber is 4 min" → "Uber is 3 min" is three push notifications, three banner animations, three interruptions, three app wake-ups. The Exposé model is one persistent UI that updates in place, with zero extra interruptions.

Live Activities integrate with the agent-native substrate: they are nodes in the semantic tree, with a `live_activity` role and state that updates in real time. Agents can observe them the same way they observe any other UI.

### iOS-style Focus modes with sensible defaults

The system ships with four pre-configured Focus modes:

1. **Work** — allows Urgent notifications from work contacts, silences social media and games
2. **Personal** — allows Normal notifications from family/friends, silences work apps
3. **Sleep** — only Emergency tier comes through; schedules automatically based on bedtime/wake time
4. **Driving** — silences everything non-critical, works with carplay-equivalents, handsfree

Plus a fifth mode the user can customize or rename:

5. **Custom** — user-defined profile

Each mode has:
- **Allowed people** — contacts who can reach the user regardless of the mode
- **Allowed apps** — apps whose notifications bypass the mode
- **Allowed tiers** — which tiers are shown (e.g., Sleep mode might allow only Emergency)
- **Schedule** — time-based or location-based or manual activation
- **Cross-device sync** — if enabled on phone, automatically enabled on tablet (via LLP 0022)

Users can enable a mode with a single tap from Control Center equivalents, or schedule them, or let the system auto-detect based on calendar events and location.

**Why Focus modes over simple DND:** Simple DND forces users to choose "notifications or no notifications" at discrete moments. Focus modes let users express "I care about these things in this context and those things in that context" as durable profiles. The power is real, but complexity is managed by shipping good defaults so most users never have to configure.

### AI-powered features (default-on, no opt-out)

Following the AI-by-default policy established elsewhere in the project, these features are enabled by default with no opt-out toggle. They run on-device via LLP 0025 for privacy.

#### Smart summarization

When multiple notifications arrive from the same app, channel, or conversation, the system generates a concise summary rather than showing each individually.

Instead of:
- "Sarah: Hey"
- "Sarah: Are you coming to dinner tonight?"
- "Sarah: We're starting at 7"
- "Sarah: Let me know"

The user sees:
- "Sarah is asking about dinner at 7 tonight and wants a response. (4 messages)"

Tapping the summary expands to show all messages. The summary is generated locally and never sent anywhere. The user's data stays on-device.

**Privacy preservation:** the LLM used for summarization runs entirely on-device. No notification content ever leaves the device for summarization purposes. This is enforced by the AI runtime (LLP 0025) capability model — the summarization model has no network access, no file write access beyond scratch memory, and cannot exfiltrate data.

#### Priority ranking

The system learns which notifications the user actually cares about and ranks them for display. Notifications from contacts the user frequently interacts with rank higher than notifications from apps the user rarely opens. The ranking affects presentation order in the shade and which notifications get banner treatment vs. passive delivery.

Ranking is personal to the device, based on interaction history. It adapts over time. It is never shared with apps or sent anywhere.

#### Smart grouping

Related notifications from different apps get grouped when relevant: "Delivery updates" groups Uber Eats, DoorDash, and Amazon deliveries together in the shade rather than scattering them. The grouping is semantic (based on notification content and category), not per-app.

#### Content-aware action extraction

When a notification contains actionable information (a tracking number, a calendar event, a phone number, an OTP code), the system extracts it and offers appropriate actions (copy tracking number, add event, call number, copy code). The extraction is pattern-matching + light on-device ML, not full LLM inference.

#### Smart notification timing

For Passive-tier notifications that are not time-sensitive, the system batches delivery to reduce interruption count. Instead of waking the screen for each one as it arrives, the system delivers them all during a natural opportunity (next time the user unlocks the device, for example). This interacts with LLP 0017 power management and LLP 0063 adaptive driver architecture.

#### Visual distinction for AI-modified content

When the system has modified a notification (summarized, grouped, prioritized), the notification UI indicates this subtly. Users can tap to see the original content. This preserves trust — users know when they're seeing the original text vs. an AI-generated summary.

### Lock screen presentation and privacy

By default, notifications on the lock screen show:
- App icon
- Channel label ("Order status changes")
- Time
- **"You have a new notification"** — content hidden

When the user authenticates via biometrics (face or fingerprint) while on the lock screen, the notifications expand to show content. This takes < 100ms and does not require full device unlock — it is a "reveal content" gesture.

This combines privacy (a passerby cannot read your messages) with convenience (you see content just by looking at the screen).

Users can change this default per-app or globally in Settings:
- "Show content always" — less private but more immediate
- "Hide until authenticated" (default) — best of both
- "Don't show on lock screen at all" — maximum privacy

For apps that handle sensitive content (banking, health, passwords), the default is "don't show on lock screen at all" regardless of the global setting. The app can opt in to lock-screen presence, but the default is private.

### Actions and interactivity

Notifications can expose action buttons. A chat notification has "Reply" and "Mark read." An email notification has "Reply," "Archive," "Delete." A delivery notification has "Track" and "Mark delivered."

Actions are declared in the notification payload and invoked via the semantic action dispatch (LLP 0023 / LLP 0069). Inline text reply is supported — tapping "Reply" reveals a text input without launching the app.

For v1, interactivity is iOS-level (action buttons + inline text reply). More exotic things (progress bars, custom views, rich media) are deferred. Live Activities handle the rich content use case.

All actions are semantically described, so agents (including the system assistant and voice control) can invoke them by name. A user can say "reply to Sarah 'on my way'" and the assistant invokes the Reply action on the Sarah notification directly.

### Grouping and shade layout

The notification shade is organized:

1. **Active** — Live Activities currently running (music, calls, navigation, deliveries)
2. **Recent** — notifications received in the last hour, ungrouped or lightly grouped
3. **Earlier** — notifications older than an hour, aggressively grouped by app/channel
4. **Silent** — Passive-tier notifications, collapsed by default

Grouping rules:
- Single-notification groups are shown inline
- Multi-notification groups are collapsed to a summary row with an unread count
- Expand the group with a tap; collapse again with another tap
- AI-generated summaries replace the raw count when the summarization feature has a confident result

Users can pull down the shade to see notifications. They can swipe a notification to dismiss or to reveal action buttons. Long-press for management options (turn off this channel, change tier, snooze for an hour).

### Notification history

Dismissed notifications are retained for 24 hours by default in a "Recently dismissed" section of the shade. Users can recover mis-dismissed notifications and re-view them. The retention period is user-configurable.

Dismissed notifications are subject to the same privacy and encryption rules as active ones — dismissed doesn't mean unprotected.

### Cross-device sync

Through the Exposé account system (LLP 0058 Step 21) and the cross-device continuity service (LLP 0022):

- Notifications sync to all devices the user is signed into
- Dismissing on one device dismisses on all
- Reading on one device marks read on all
- Replying on one device is reflected on all
- Snoozing is bidirectional

Sync is bidirectional and happens via the push service (LLP 0016). Latency is typically < 500ms for same-network devices, longer for cross-network.

Users can disable sync per device ("don't mirror notifications to my laptop") or globally.

### Architecture: split model

Following LLP 0063's pattern (compositor is authoritative for interaction state but delegates subsystems), notifications are split:

**Notification service (Rust daemon):**
- Receives notifications from apps via Binder
- Validates against the sender's declared channels and capabilities
- Applies user policies (channel state, Focus mode, DND, per-app overrides)
- Runs on-device AI for summarization, grouping, ranking (via LLP 0025)
- Maintains history (with encryption per LLP 0066)
- Syncs cross-device via LLP 0022
- Provides the semantic tree of the current notification state via LLP 0023
- Decides what to present and on which surface (shade, banner, lock screen, Live Activity area)
- Dispatches present commands to the compositor

**Compositor (LLP 0008):**
- Receives present commands from the notification service
- Renders notification surfaces (banner, shade, lock screen) as part of its scene graph
- Handles input routing (taps, swipes, action invocations)
- Forwards user actions back to the notification service

This split means the compositor does not become the notification policy authority — it only draws what it's told. The notification service owns the complex logic. Both are Rust services.

### Push delivery

Notifications arrive from app backends via the push service (LLP 0016 / WebPush / UnifiedPush). The flow:

1. App backend sends a push payload to the Exposé push gateway, addressed to a specific device token.
2. Push gateway delivers to the device via the persistent connection maintained by the push daemon.
3. Push daemon hands the payload to the notification service.
4. Notification service decrypts the payload (end-to-end encrypted between app backend and device), validates the sender, applies policy, and decides what to do.
5. If presentation is warranted, dispatches to the compositor.

Push content is end-to-end encrypted. The push gateway sees only metadata (which device, how big). It cannot read notification content.

Local notifications (scheduled by the app, not delivered from a backend) skip the push service — they go directly from the app to the notification service.

### Emergency-tier approval process

The `emergency_alert` capability is not automatically granted. Apps that want Emergency tier must:

1. Submit an application to Exposé describing the use case
2. Provide evidence that the use case meets the criteria (medical device certification, emergency service partnership, public safety integration)
3. Wait for review (target: 2 weeks)
4. If approved, the capability is added to the app's signing identity; the app can now declare Emergency channels
5. Post-approval, usage is monitored — an app that fires Emergency tier for non-emergency content loses the capability

Criteria (starting point):
- Life-safety or severe injury risk
- Regulatory emergency notification requirement
- User-initiated opt-in to emergency alerts (e.g., AMBER alerts)
- First-party system apps (Phone, Clock alarms)

Not accepted:
- Marketing claims of "urgency"
- Time-sensitive business information
- News alerts (even breaking news — Urgent tier is appropriate)
- Game events

The criteria are deliberately strict. Abuse of Emergency tier would destroy user trust in the platform's notification system.

## Agent integration

Notifications are first-class members of the agent-native substrate (LLP 0069). Every notification is a semantic node with:

- Role: `notification`
- Label: the app name + channel
- Value: the notification text (redacted on lock screen unless authenticated)
- Actions: primary (open), secondary (dismiss, snooze, app-declared actions)
- State: unread, read, dismissed, acted-upon
- Relationships: parent group (if grouped), parent channel, parent app

Agents can:
- Read pending notifications via `ui.observe` on the notification shade surface
- Invoke actions via `ui.act`
- Ask the system assistant (LLP 0024) to summarize, respond to, or prioritize notifications

The system assistant has specific integrations:
- "Read me my notifications" — reads the semantic tree aloud with the summary, not raw text
- "Reply to Sarah 'on my way'" — targets the most recent Sarah notification with the reply action
- "Dismiss all delivery updates" — finds all notifications in the "deliveries" group and dismisses them
- "What did I miss?" — summarizes the notifications received since the user last checked

None of these require custom integration per app. They all flow through the unified substrate.

## Developer API

Apps send notifications via the Exposé notifications API:

```
import { Notifications } from '@expose/notifications';

// Request permission for a channel (contextual)
await Notifications.request({
  channel: 'order_updates',
  rationale: 'Get notified when your order status changes.',
});

// Send a notification
await Notifications.send({
  channel: 'order_updates',
  title: 'Order confirmed',
  body: 'Your order #12345 will be ready in 20 minutes.',
  tier: 'Normal', // or 'Urgent', 'Passive'
  actions: [
    { id: 'track', label: 'Track order' },
    { id: 'cancel', label: 'Cancel' },
  ],
});

// Start a Live Activity
const activity = await Notifications.liveActivity.start({
  channel: 'delivery_tracking',
  initialState: { status: 'preparing', eta: null },
  template: 'delivery-v1', // scene graph fragment declared elsewhere
});

// Update the Live Activity (typically from the backend via push)
await activity.update({ status: 'on_the_way', eta: '12 minutes' });

// End the Live Activity
await activity.end({ finalState: 'delivered' });
```

The Expo SDK wraps this with React-friendly bindings. Declarative Live Activity templates follow the same scene graph model as regular UI.

## Implementation plan

### Phase 1: Core notification service (Step 9 timeframe)

- [ ] Notification service daemon in Rust
- [ ] Channel declaration and enforcement
- [ ] Contextual permission prompts via LLP 0021 capability broker
- [ ] Basic tier classification and policy (Emergency, Urgent, Normal, Passive)
- [ ] Lock screen, shade, and banner presentation via compositor
- [ ] Integration with push service (LLP 0016) for remote delivery
- [ ] Semantic tree integration for agent/accessibility

### Phase 2: Live Activities (Step 9-10 timeframe)

- [ ] Live Activity template format (scene graph fragments)
- [ ] Live Activity lifecycle API (start, update, end)
- [ ] Push-driven updates without app wake
- [ ] Lock screen and status bar presentation surfaces
- [ ] Interactive controls in Live Activities

### Phase 3: Focus modes (Step 10-11 timeframe)

- [ ] Focus mode profile storage
- [ ] Four preconfigured profiles (Work, Personal, Sleep, Driving)
- [ ] Mode activation (manual, schedule, location, calendar)
- [ ] Control Center / Settings integration
- [ ] Cross-device mode sync via LLP 0022

### Phase 4: AI features (Step 22-23 timeframe, after AI runtime is available)

- [ ] On-device summarization via LLP 0025
- [ ] Priority ranking based on user interaction history
- [ ] Smart grouping across apps
- [ ] Content-aware action extraction
- [ ] Smart timing for Passive tier

### Phase 5: Cross-device sync (Step 22 timeframe, after identity is available)

- [ ] Notification state sync via LLP 0022
- [ ] Dismiss/read/reply bidirectional updates
- [ ] Per-device configuration

### Phase 6: Emergency tier approval process (Step 22+ timeframe)

- [ ] Approval workflow for `emergency_alert` capability
- [ ] Monitoring for Emergency tier usage
- [ ] Revocation process for abuse

### Phase 7: Polish and refinement

- [ ] Settings UI for per-app, per-channel, per-tier controls
- [ ] Notification history UI
- [ ] "What did I miss" summary for the assistant
- [ ] Accessibility audit — screen reader, switch control, voice control
- [ ] Performance: notification delivery to display latency < 100ms p95

## Open questions

1. **Grouping policy tuning.** The "group after N notifications from the same channel" threshold needs empirical tuning. Too aggressive → missed information; too conservative → noise. Start with N=3 and adjust based on real usage.

2. **AI summarization quality gate.** On-device summarization can be unreliable. What happens when the summary is bad or misleading? Fallback to raw text? Retry? User override? Need a quality floor.

3. **Live Activity template language.** The declarative template format needs its own sub-RFC. Should it be a subset of the scene graph, or a higher-level declarative format that compiles to scene graph fragments?

4. **Persistent notifications (Android-style foreground services).** Some apps (music, downloads, VPN, location tracking) have a persistent notification that cannot be dismissed while the service runs. How does this map to Live Activities? Probably replaced by Live Activities entirely, but need to think through edge cases.

5. **Rich content in notifications.** Android supports images, progress bars, inline media. Exposé defers this to Live Activities in v1. Is that right, or should some richness be in regular notifications too?

6. **Notification badges on app icons.** Standard feature on iOS and Android. Should Exposé match, or is there a better design? Badges encourage compulsive checking, but their absence surprises users coming from other platforms.

7. **Snooze duration defaults.** "Remind me later" — how long? iOS uses one-size-fits-all (until later today, tonight, tomorrow). Exposé could be smarter with AI (snooze until the user typically checks notifications from this app).

8. **Relationship to proactive intelligence (LLP 0080).** The proactive ambient intelligence system learns from notification interaction patterns (which channels the user engages with, which they dismiss) to improve notification-related suggestions. It also uses the Passive notification tier to surface proactive suggestions. The two systems are complementary: notification AI summarization condenses what's there; proactive intelligence predicts what matters and suggests actions. The boundary between "smart notification" and "proactive suggestion delivered as a notification" needs to stay clear to the user.

8. **Third-party notification channels.** What if a third-party app (not the notification source) wants to display notifications from other apps — e.g., a wearable companion app? Needs a structured "delegate display" API.

9. **Notification privacy across user profiles.** If Exposé eventually supports multiple user profiles (future LLP), how do notifications partition across profiles?

10. **Legal compliance for emergency notifications.** AMBER alerts, civil emergency broadcasts, and wireless emergency alerts have regulatory requirements in different jurisdictions. How does Exposé's Emergency tier interact with these systems?

## References

- LLP 0002: Expose OS Architecture
- LLP 0016: Key Decisions Log (push service design)
- LLP 0017: Power Management and App Lifecycle
- LLP 0021: Capability Broker and System Service Model
- LLP 0022: Cross-Device Continuity
- LLP 0023: Agent Introspection and Automation
- LLP 0024: System Intelligent Assistant
- LLP 0025: AI Model Runtime
- LLP 0028: Messaging
- LLP 0036: Built-in Apps (notification service as a foundational infrastructure piece)
- LLP 0045: Developer Mode
- LLP 0063: Adaptive Driver Architecture
- LLP 0066: Filesystem and Partition Layout (notification storage, encryption)
- LLP 0069: Exposé as an Agent-Native Operating System
- iOS Notification Framework documentation
- Android Notification Channels documentation
- WebPush (RFC 8030)
- UnifiedPush specification
