# LLP 0004: Architecture Principles

**Type:** Principle
**Status:** Draft
**Systems:** OS
**Author:** Charlie Cheever / Claude
**Date:** 2026-04-08
**Revised:** 2026-07-25
**Related:** LLP 0002, LLP 0008, LLP 0009, LLP 0010, LLP 0029, LLP 0050, LLP 0051, LLP 0052, LLP 0056, LLP 0057, LLP 0141, LLP 0143, LLP 0144

> **Active-direction note (2026-07-25):** Exact's kernel and protocol are the
> primary UI foundation. Exact Native is the preferred system-UI substrate to
> investigate under Draft LLP 0144, not an accepted blanket shell mandate.
> Expo/React Native remains a separate secondary compatibility tier
> over the same framework-neutral Expose platform contracts. Hermes remains
> the engine for Exact JS/worklet profiles and a future Expo runtime; it is
> not the current renderer-host gate. Exact commit
> `fc8775a9a5abed8cbcb9a64b2d4803f8cfe8ff4f` satisfies Draft LLP 0143's prior
> source/API precondition. That Plan remains non-operative pending exact-byte
> review and owner acceptance, separately authorized acquisition/handoff and
> integration-input approval, implementation, and required host evidence.

## Summary

Core principles that guide every architectural decision in Expose. When there's a tradeoff, these principles say which side to favor.

## 1. Performance is not a feature — it's the foundation

Every layer of the stack must justify its existence in terms of latency, throughput, and resource usage. The question at every level is: **"Can we do better?"**

This means:
- **No unnecessary abstraction layers.** Each layer of indirection adds latency. If we control both sides of an interface, we should ask whether the interface needs to exist at all. A display protocol designed for app isolation between untrusted desktop applications may not be the right choice when we control the app framework and the compositor.
- **Measure everything.** No architectural decision is settled without numbers. Frame timing, touch-to-pixel latency, startup time, memory usage, battery drain — instrument from day one. If we can't measure it, we can't claim it's fast.
- **Fast paths for the common case.** The primary Exact kernel/protocol path should be as direct as possible — minimal IPC, minimal copying, minimal indirection. Secondary paths (Expo/React Native, standalone binaries, compatibility layers) may use adapters where isolation or compatibility requires them, but still inherit the public latency and correctness bars.
- **Perceived speed is first visible response plus first useful progress, not maximum residency.** Snapshots, bounded prewarm, and interaction shielding matter more than keeping the largest possible number of background apps warm.
- **Attack the dominant hot paths directly.** Feeds, text editing, wake/unlock, and camera preview/capture deserve first-class public fast paths before speculative whole-stack rewrites.
- **No JVM, no mandatory heavy runtime in the core stack.** Exact Native
  profiles carry no JS engine; which system-UI surfaces use them remains Draft
  LLP 0144 work. Exact JS/worklet profiles use Hermes, and a future
  Expo/React Native tier also uses Hermes, but no engine is imposed on
  Contract Native or other native profiles.
- **Budget every millisecond.** At 120Hz, a frame budget is 8.3ms. Know where every millisecond goes: input processing, app logic, rendering, compositing, display. If a layer takes 2ms and could take 0.5ms, that's 1.5ms we get back for everything else.

### How to apply this principle

When evaluating any architectural choice, ask:
1. Does this improve the time to first visible response or first useful progress for a real user action?
2. What latency does this add to the critical path (touch → pixel)?
3. What memory overhead does this add per-app?
4. Is there a way to do this with fewer copies, fewer context switches, fewer allocations?
5. Are we adding this layer because it genuinely helps, or because it's conventional?
6. Can we measure the difference?

When two approaches are otherwise equivalent, choose the faster one. When a "cleaner" abstraction is slower than a "messier" direct path, prefer the direct path and document why.

## 2. We control the stack — use that advantage

Expose is not a general-purpose Linux distribution. We control the kernel
configuration, the compositor, the Exact renderer host, and the
framework-neutral platform contracts; Draft LLP 0144 proposes how Exact Native
could extend that control into system UI. This is the same advantage Apple has
with iOS, and we should exploit it the same way.

This means:
- **Tight integration over clean separation when it improves performance or UX.** The Exact renderer host can use a purpose-built layer/surface protocol with compositor-owned motion rather than a generic display protocol. The compositor understands framework-neutral Expose motion descriptors rather than treating apps as opaque buffers; a future Expo/React Native host adapts to that same contract.
- **Co-design across layers.** The compositor, the rendering engine, and the app framework should be designed together, not as independent components with generic interfaces between them.
- **Optimize for our hardware.** We target specific devices. We can tune the compositor, the rendering pipeline, and the power management for the exact GPU, display, and SoC in those devices.
- **Linux desktop compatibility is not a goal.** We use Linux for the kernel and driver ecosystem, not for the desktop stack. If a Linux convention (X11, D-Bus, PulseAudio, Wayland) doesn't serve our performance or UX goals, we skip it or replace it.

## 3. Beautiful and intentional

Expose should be loved the way people love iOS. Every interaction should feel crafted — smooth animations, responsive touch, elegant transitions, the right information at the right time.

This means:
- **60fps is the floor, 120fps is the target.** Dropped frames are bugs, not acceptable degradation.
- **Animations are interruptible.** If the user touches the screen during an animation, the system responds immediately. No "wait for the animation to finish."
- **Consistency.** System-wide animation curves, timing, spacing, and typography. Not every app inventing its own motion language.
- **Design is a first-class engineering concern**, not a skin applied after the fact. The compositor, the animation system, and the rendering pipeline exist to make things beautiful. Performance serves beauty; beauty doesn't compromise performance.

## 4. Your device, your rules

Users own their devices. The OS respects that.

- **Open distribution.** Install apps from anywhere. The OS warns about risks but doesn't block.
- **Terminal access.** A real shell, not a sandboxed toy.
- **Unlockable bootloader.** With clear communication about what that means for security.
- **No dark patterns.** No nagging to use our services. No making it hard to change defaults. No "are you sure?" dialogs designed to prevent choice.
- **Source available.** MIT licensed. Read it, fork it, change it.

## 5. Secure by default, open by choice

Security and openness are not in conflict. The system is locked down by default (apps are sandboxed, capabilities are default-deny) but the user can open things up deliberately.

- **Apps are sandboxed.** Every app runs in isolation. No ambient authority.
- **Capabilities, not permissions.** Fine-grained, revocable, transparent.
- **The user is the final authority.** The OS advises; the user decides.
- **Security degrades gracefully.** A user who unlocks their bootloader or grants broad permissions gets warnings, not walls.

## 6. Native-first

The system runs native code. No virtual machine layer between apps and hardware.

- **Rust, C++, Swift, Zig are first-class.** These languages should work exceptionally well on Expose.
- **Users can execute binaries, but app integration remains explicit.** Raw binaries can run, but ordinary launcher-visible apps still need explicit package identity, sandbox, and capability contracts.
- **Exact is primary; runtime profiles remain explicit.** Exact's
  kernel/protocol is the primary app foundation. Exact Native supplies a
  no-JS profile being evaluated for system UI under Draft LLP 0144. Exact JS
  and worklet profiles run on Hermes. Expo/React Native is a separate
  secondary compatibility tier, also on Hermes when activated, not the
  substrate beneath Exact.
- **FFI is cheap.** Calling between languages (Rust ↔ C ↔ Swift) is function calls, not serialization.

## 7. Dogfood the public platform

First-party software is not exempt from platform discipline. It is the platform's first and most important customer.

- **Launcher, settings, app directory, and at least one flagship app must use the public SDK.** If Expose needs private APIs to make its own apps feel good, the platform is not ready.
- **Private hooks are a temporary bootstrapping tool, not a product strategy.** Use them only when hardware bring-up or platform incompleteness makes them unavoidable, and treat them as debt to eliminate.
- **Promote good internal APIs into public ones quickly.** If a first-party app discovers a capability the SDK needs, the answer is usually to improve the SDK, not to keep a special-case backdoor.
- **Benchmark what we actually ship.** First-party apps should be part of the performance and UX scoreboard because they are the proof that the public platform works.
- **No cheating on taste.** The system should not look polished only because first-party apps have privileged affordances third-party apps cannot access.

## 8. Agent-native by default

Agentic access is a tier-1 platform concern, equal in status to the visual UI that humans use directly. Every app, every system service, every shell surface must be operable through a structured semantic interface that agents can read, reason about, and act on.

This is not "accessibility with extra steps." It is the architectural foundation *from which* accessibility falls out as a first and most important consumer. Following the Exact project's insight (RFC 0074): **the accessibility tree is the base layer that the agent tree extends.** Screen readers, switch control, voice control, AI assistants, DevTools, and test harnesses all consume the same unified semantic substrate.

- **If an element cannot be operated by an agent, it does not exist.** An Exact or Expo component without semantic metadata is a bug, not a stylistic choice. A design that requires pixel-level interaction without a semantic alternative is an accessibility and platform failure at the same time.
- **One tree, many consumers.** The compositor maintains a single semantic tree alongside its rendering scene graph. Accessibility services project it for screen readers and switch control. Agents project it for AI-driven workflows. DevTools project it for debugging. They never drift.
- **Components that can't describe themselves to an agent probably can't describe themselves to a screen reader either.** Solving one solves both. This is the forcing function that produces good architecture.
- **AI features that enhance accessibility are default-on.** Image description, content summarization, live captions, workflow suggestions — all enabled from day one, on-device for privacy. Disabled users should not have to opt in to be treated as first-class users.
- **The OS itself is agent-navigable.** Home screen, notification shade, lock screen, settings, quick controls — every shell surface exposes a semantic interface. An agent asked "turn on dark mode" does not need a hardcoded intent handler; it navigates the settings tree like any other surface.
- **Cross-app workflows are a first-class concept.** An agent can compose workflows that span apps and system services in one session. This is something per-app platforms cannot do and is a reason to choose Expose.
- **Safety is explicit.** Privileged actions require visible user handoff. Protected surfaces remain protected. Prompt injection is treated as an adversarial input. Every agent session is auditable.

See LLP 0069 for the full treatment of agent-native operation and LLP 0023 for the mechanical substrate.
