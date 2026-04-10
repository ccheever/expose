# LLP 0098: Universal Undo — System-Wide Reversibility as an OS Primitive

**Type:** Research
**Status:** Draft
**Systems:** Compositor, Semantic Tree, IPC, Storage, Apps
**Author:** Charlie Cheever / Claude
**Date:** 2026-04-10
**Related:** LLP 0002, LLP 0004, LLP 0007, LLP 0023, LLP 0033, LLP 0069, LLP 0085

## Summary

This document explores whether Exposé could offer a **system-wide undo stack** — a single, consistent mechanism that lets users reverse their most recent actions regardless of which app or system surface they were interacting with. Dismissed a notification? Undo. Deleted a photo? Undo. Sent a message? Undo. Closed a tab? Undo. Changed a setting? Undo.

**This is a thought experiment, not a commitment.** The purpose is to understand how hard this would be, what architectural prerequisites exist, and whether it's worth pursuing. The honest answer is: the simple version is tractable; the fully general version is one of the hardest problems in systems design.

## Why this matters

Undo is arguably the single most impactful UX feature in the history of computing. On desktop, Ctrl+Z is so deeply internalized that users expect it everywhere. On mobile, undo is fragmented and unreliable:

- iOS has "shake to undo" (widely disliked) and per-app undo (inconsistent).
- Android has no system undo at all. Individual apps may or may not support it.
- Both platforms offer no way to undo system-level actions: dismissing a notification, removing an app from recents, toggling a setting, granting a permission.

The result is that mobile users live in constant low-grade anxiety about irreversible actions. "Did I mean to dismiss that?" "I shouldn't have deleted that." This anxiety makes users slower and more cautious than they need to be.

A phone where everything is undoable would feel fundamentally safer and more fluid. Users would explore more, act faster, and trust their device more.

## The spectrum of difficulty

### Tier 1: System-action undo (feasible, high value)

These are actions the OS itself performs. Exposé controls the implementation, so adding undo is a design choice, not an integration problem.

| Action | Undo mechanism | Difficulty |
|--------|---------------|------------|
| Dismiss notification | Keep in buffer, restore to shade | Easy |
| Clear all notifications | Same, batch | Easy |
| Remove app from recents | Keep in recents list, un-hide | Easy |
| Toggle a quick setting | Reverse the toggle | Easy |
| Delete a contact | Soft-delete with grace period | Easy |
| Delete a photo | Trash with 30-day retention (standard) | Easy |
| Change a system setting | Store previous value, revert | Easy |
| Clipboard overwrite | Keep previous clipboard entry in a short stack | Easy |
| Uninstall an app | Keep package in store briefly | Medium |
| Dismiss an alarm | Tricky — time-sensitive, cannot truly "undo" | Hard |

Note: **"Undo permission grant" is intentionally omitted.** If you granted camera access and the app already captured a photo, "undoing" the grant doesn't undo the capture. Revoking a permission is already available in Settings; calling it "undo" would be misleading. Permissions are decisions, not actions — they belong in Settings, not the undo stack.

Clipboard operations deserve a callout: overwriting the clipboard is one of the most common "I wish I could undo that" moments on mobile. Keeping a short clipboard history (3-5 entries, LLP 0085) is trivially cheap and high-value.

All of these are individually straightforward. The system-level undo stack is the mechanism that unifies them: a chronological log of reversible system actions, accessible via a consistent gesture (e.g., two-finger swipe left, or a persistent undo button in the navigation bar).

**Effort estimate:** Moderate. Each system action needs an undo handler. The undo stack itself is a simple data structure. The gesture/UI is design work. This tier could ship as a feature.

### Tier 2: First-party app undo (feasible with discipline)

Exposé's built-in apps (Messages, Camera, Photos, Settings, etc.) are under our control. We can mandate that every destructive or state-changing action in a first-party app is reversible and registers with the system undo stack.

| Action | Undo mechanism | Difficulty |
|--------|---------------|------------|
| Send a message | **Deferred send** — hold for N seconds before transmitting (like Gmail's "undo send") | Medium |
| Delete a message | Soft-delete | Easy |
| Edit a message | Store previous version | Easy |
| Move a photo to album | Reverse the move | Easy |
| Apply a photo edit | Store original | Easy (standard) |
| Archive an email | Reverse the archive | Easy |
| Mark as read | Reverse | Easy |

**An important distinction:** "Undo send" is not truly undo — it is *deferred commit*. Gmail's "undo send" works because the email hasn't been sent yet; a countdown runs, and "undo" cancels the pending send. Exposé Messages should use the same pattern: a brief hold window (5-10 seconds) before the message is transmitted. Once the message has been delivered to the recipient's device, reversal requires server-side cooperation (delete-for-everyone, as in LLP 0028). The undo stack should present both patterns — deferred commit and server-side reversal — but be honest about which one is happening. "Cancel send" (within the window) is reliable. "Delete for everyone" (after delivery) is best-effort.

This requires a convention: every first-party app registers undoable actions with the system undo service, which provides the UI and the gesture. The app provides the reversal logic.

**Effort estimate:** Moderate. The convention is simple. The discipline of making every action undoable is the hard part — it requires thinking about reversibility during development of every feature. But this is a good discipline to have regardless.

### Tier 3: Third-party app undo (hard, requires ecosystem buy-in)

Third-party apps would need to:
1. Register undoable actions with the system undo service.
2. Provide a reversal callback.
3. Handle the case where undo is invoked after the app has moved to background or been suspended.

This is an SDK feature: `Expose.Undo.register({ description: "Deleted note", reverse: () => restoreNote(id) })`. The system shows the undo option; the app provides the logic.

**Challenges:**
- **Adoption.** Third-party developers must opt in. Undo is only universal if most apps participate.
- **Reliability.** The app's undo callback must work correctly even after process suspension. This means the undo registration must be serializable (persist across suspend/resume), not just an in-memory callback.
- **Scope.** Some actions are genuinely irreversible (sending a tweet, posting a comment, completing a purchase). The system must distinguish "undoable" from "not undoable" and not pretend otherwise.
- **Timing.** Undo makes most sense within a short window (5-30 seconds). The system needs a TTL on undo entries.
- **Server-side state.** If an app sends data to a server, undo requires either delayed sending or a server-side reversal API. The OS cannot undo what it doesn't control.

**Effort estimate:** High, and success depends on ecosystem adoption. This is a long-term play.

### Tier 4: Deep undo / time-travel (research-grade)

The fully general version: a continuous recording of device state that lets users scrub backward in time, inspect what they were doing, and selectively reverse actions. Think of it as Time Machine for your phone.

This requires:
- **Continuous state snapshots.** Efficient copy-on-write storage of app state over time.
- **Causality tracking.** Understanding which state changes caused which other changes, so you can undo one without undoing everything after it.
- **Storage budget.** Continuous snapshots consume storage. Even with deduplication, this is non-trivial on a phone.
- **Privacy.** A detailed history of everything the user did is a privacy liability if the device is compromised.

This is genuinely hard and probably not worth pursuing in v1 or v2. But it's worth noting that Exposé's content-addressed store and semantic tree are better foundations for this than any existing mobile OS has. If we ever want to go here, the architecture supports it.

## Architectural prerequisites Exposé already has

1. **Semantic tree / introspection service (LLP 0023, 0069).** The system already has a structured understanding of what's on screen and what actions are available. This is the foundation for knowing *what* the user just did.

2. **Compositor-native motion (LLP 0008).** The compositor owns transitions. An undo animation (reversing the dismiss, restoring the notification) can be smooth and compositor-native.

3. **Capability-based permissions (LLP 0021).** Permission grants are already structured data. Making them undoable is a matter of storing the previous state.

4. **Content-addressed store (LLP 0009, 0067).** App packages persist in the store after "uninstall" until garbage-collected. Undo-uninstall is nearly free.

5. **App suspension model (LLP 0017).** Apps are suspended, not killed. An undone action can often be communicated to a still-in-memory app process.

## What we'd need to build

1. **System undo service.** A lightweight service that maintains a bounded, chronological stack of undoable actions. Each entry has: timestamp, source (app or system), human-readable description, TTL, and a reversal mechanism (inline for system actions, IPC callback for app actions).

2. **Undo gesture / UI.** A consistent, discoverable way to invoke undo. The gesture must be chosen in coordination with the system gesture model (LLP 0033), which already reserves edge swipes and multi-finger gestures for system navigation. Options:
   - A persistent "undo" affordance in the navigation bar (always visible, grayed when stack is empty). Safest — no gesture conflicts, always discoverable. Costs navigation bar space.
   - Toast-style "Undo" button that appears briefly after destructive actions (like Android Snackbar, but system-level). Familiar, low-friction, but not truly "universal" — only appears when the system detects a destructive action.
   - A combination: toast after destructive actions (primary path) + a navigation-bar or pull-down entry for the full undo history (power-user path).
   - Two-finger swipe from left edge is appealing but likely conflicts with Tier A system gestures (LLP 0033) and app-level pan/zoom. Avoid claiming scarce gesture real estate for this.

3. **SDK API for third-party apps.** `Expose.Undo.register()` and `Expose.Undo.revoke()`. Must be serializable for persistence across suspension.

4. **Undo history viewer (selective undo).** A system UI accessible from the notification shade or via long-press on the undo toast. Shows recent undoable actions with their source and timestamp, and allows selective undo of *any* entry — not just the most recent. This is important because the stack model breaks for cross-app undo: dismiss a Slack notification, then delete a photo, then realize you wanted that notification back. Pure stack undo would require undoing the photo delete first. Selective undo lets the user undo the notification dismiss directly without touching the photo delete. Selective undo is harder to implement correctly (later actions may depend on earlier ones), but for Tier 1 system actions, most are independent — dismissing a notification and deleting a photo have no causal relationship. The system should allow selective undo for independent actions and warn when actions have dependencies.

## Recommendation

**Tier 1 (system-action undo) is a no-brainer.** It's relatively easy, high value, and entirely under our control. Every system action should be designed with reversibility in mind from the start. This is a design principle, not a feature — bake it into the way we build system surfaces.

**Tier 2 (first-party app undo) is strongly recommended.** It requires discipline but makes our apps feel meaningfully safer than the competition. "I can always undo" is a powerful brand promise.

**Tier 3 (third-party SDK) should be designed now and shipped when the ecosystem is ready.** Define the API, implement it in first-party apps as proof of concept, and offer it to third parties as a differentiator.

**Tier 4 (time-travel) is a research question.** Fascinating, but not actionable in the near term. File it under "things the architecture doesn't preclude."

## Open questions

1. **What's the right gesture?** Two-finger swipe is discoverable but conflicts with some app gestures. A navigation-bar button is always visible but consumes space. The toast/snackbar approach is familiar but not truly "universal" — it only appears after the system knows an action was destructive.

2. **How long should undo entries persist?** 30 seconds? 5 minutes? Until the next action? This probably varies by action type — dismissing a notification has a shorter useful undo window than deleting a photo.

3. **Should undo be audible/haptic?** A distinctive "undo" sound or haptic could reinforce the feeling of safety. Or it could be annoying. Needs user testing.

4. **How does undo interact with undo?** If you undo an undo, that's redo. Should the system support redo? Probably yes, but with a simpler interaction model than desktop undo/redo.
