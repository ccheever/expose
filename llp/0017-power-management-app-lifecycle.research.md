# LLP 0017: Power Management and App Lifecycle — Platform Comparison

**Type:** Research
**Status:** Draft
**Systems:** OS, Kernel, Runtime
**Author:** Charlie Cheever / Claude
**Date:** 2026-04-08
**Related:** LLP 0002 (open question #9), LLP 0004

## Summary

A technical comparison of how iOS, Android, and Linux mobile projects handle power management and app lifecycle. This research informs Expose's power management design.

---

## 1. iOS Power Management

iOS treats power as a system-wide budget managed by the OS, not by apps.

**CPU/GPU frequency scaling.** Apple's custom silicon (A-series, M-series) uses hardware-driven DVFS (Dynamic Voltage and Frequency Scaling) coordinated tightly with the OS scheduler. The kernel's scheduler is cluster-aware: it routes lightweight work to efficiency cores and only migrates to performance cores when sustained load demands it. The OS can transition between power states in microseconds because Apple controls both the silicon's power management unit and the scheduler. Android OEMs rely on generic Linux governors (schedutil, etc.) talking to vendor-opaque firmware, which is slower to react and less precise.

**Timer coalescing.** iOS aggressively coalesces timers. Instead of letting each app wake the CPU independently, the system groups pending timers into batches and wakes the CPU once to service them all. This reduces the number of idle-to-active transitions, which are the dominant source of power waste in mobile. A single CPU wake costs orders of magnitude more energy than doing extra work while already awake. Timer coalescing was introduced in OS X Mavericks and ported/adapted for iOS.

**App Nap.** When an app is not visible and not performing user-initiated work, iOS throttles its CPU, I/O, and timers. App Nap is automatic — apps do not opt in. The system reduces timer frequency, lowers I/O priority, and restricts CPU scheduling priority.

**Display.** The display is the single largest power consumer. iOS uses ambient light sensing to drive brightness, ProMotion (adaptive refresh rate 1Hz-120Hz) to drop refresh rate when content is static, and OLED pixel-level power management (dark content = less power). The display controller talks directly to the power management IC.

**Radio power.** iOS aggressively manages cellular and Wi-Fi radios. It batches network requests, keeps radios in low-power states between bursts, and uses the cellular modem's own power states (DRX/eDRX cycles) efficiently. The modem firmware is co-designed with iOS — Apple controls the baseband on recent devices.

**What makes iOS better at battery life.** Three things, in order of importance: (1) Vertical integration — Apple controls the silicon, the power management IC, the modem, and the OS, so power state transitions are fast and coordinated. (2) Strict background execution limits — apps cannot run arbitrary code in the background. (3) Timer coalescing and CPU wake batching — the system minimizes idle-to-active transitions.

## 2. Android Power Management

Android layers power management on top of a more complex, less controlled stack.

**Doze.** When the device is stationary, unplugged, and screen-off for an extended period, the system enters Doze mode. Doze defers network access, jobs, syncs, and alarms. Periodically the system opens a "maintenance window" where all deferred work runs at once. Doze is effective but coarse-grained — it only activates after significant idle time, not immediately.

**App Standby Buckets (Android 9+).** Apps are sorted into five buckets — Active, Working Set, Frequent, Rare, Restricted — based on recency and frequency of use. The bucket determines how often the app's jobs run, how often it can trigger alarms, and FCM message priority. This is Android's approximation of iOS's strict background limits, but it's reactive (based on observed behavior) rather than preventive.

**Wakelocks.** The original Android power mechanism and its original sin. Apps acquire wakelocks to prevent the CPU from sleeping. A single misbehaving app holding a wakelock drains the battery. Google has progressively restricted wakelock access but cannot eliminate them without breaking the API contract. iOS never exposed wakelocks to apps.

**JobScheduler / WorkManager.** The recommended way for apps to schedule background work. The system batches and defers jobs based on constraints (network, charging, idle). WorkManager (Jetpack) wraps JobScheduler with backward compatibility. These work well when apps use them, but the system cannot force apps to use them — legacy apps can still use deprecated APIs.

**Known problems.** (1) The wakelock model is fundamentally flawed — it lets apps override the OS's power decisions. (2) OEM fragmentation means power management varies wildly across Samsung, Xiaomi, Pixel, etc. Some OEMs add aggressive app killers that break legitimate background work. (3) Google Play Services itself is a major battery consumer, running persistent background services. (4) The generic Linux CPU governor + vendor firmware approach for DVFS is less efficient than iOS's integrated approach.

## 3. iOS App Lifecycle

Five states: **Not Running**, **Inactive** (transitional, e.g. during an incoming call overlay), **Active** (foreground, receiving events), **Background** (executing code but not visible), **Suspended** (in memory but not executing).

**Background execution is strictly limited.** When an app moves to background, it gets roughly 5-10 seconds to finish work (extendable to ~30 seconds via `beginBackgroundTask`). After that, the system suspends it — the process stays in memory but gets zero CPU time.

**Permitted background modes** (must be declared, reviewed by App Store):

| Mode | What it allows | Time limit |
|------|---------------|------------|
| Background Task Completion | Finish in-progress work | ~30 seconds |
| Background Fetch | Periodic data refresh | ~30 seconds per fetch, system-scheduled |
| Background Processing (BGProcessingTask) | Heavy work (ML, indexing) | Minutes, only when charging + idle |
| VoIP Push | Wake app on incoming call | Immediate, brief |
| Silent Push | Wake app to fetch new data | ~30 seconds |
| Audio | Continuous playback | Unlimited while playing |
| Recording | Continuous long-form capture | While actively recording, with persistent mic indicator and periodic re-confirmation for unusually long sessions |
| Location | Continuous GPS updates | Unlimited (significant power cost, visible indicator) |
| Bluetooth/External Accessory | Communication with hardware | Unlimited while active |

**The key design choice:** iOS defaults to suspended. Apps must justify every second of background execution. The system is the authority on when background work runs, and it factors in battery level, thermal state, and user behavior patterns.

## 4. Android App Lifecycle

Android's lifecycle is more permissive and more complex: **Created**, **Started**, **Resumed** (foreground), **Paused**, **Stopped**, **Destroyed**. But the critical difference is what happens after Stopped.

**Foreground services (the escape hatch).** Any app can start a foreground service with a persistent notification, gaining indefinite background execution. This is how music players, navigation, and fitness trackers work — but also how badly behaved apps stay alive. Android 12+ added foreground service types and Android 14+ further restricted which types are allowed, but the mechanism remains.

**Background service limits (Android 8+).** Apps targeting Android 8+ cannot start background services while in the background. They must use JobScheduler, WorkManager, or foreground services. This was a major improvement but came 9 years after Android's launch — the ecosystem had already built patterns around persistent background services.

**WorkManager.** The modern answer: declare work with constraints, let the system schedule it. Supports one-time and periodic work, chaining, constraints (network, battery, idle). Periodic work has a minimum interval of 15 minutes. This is closer to iOS's model but still more permissive.

**Process death.** Android's low-memory killer (lmkd) terminates background processes based on priority: empty > cached > service > visible > foreground. Apps must handle process death gracefully — savedInstanceState, ViewModel, persistent storage. This is more aggressive than iOS's suspension model but less predictable.

## 5. Linux Mobile Approaches

Linux phone projects (postmarketOS, Phosh/Librem 5, Plasma Mobile) face fundamental challenges that iOS and Android have solved with proprietary stacks.

**Suspend-to-idle (s2idle).** The primary sleep mechanism. The kernel freezes userspace and puts devices into low-power states. Always available, no platform-specific firmware needed. However, s2idle on phones is less power-efficient than Android's suspend because: (1) not all device drivers implement runtime PM correctly on mobile hardware, (2) the cellular modem may not have proper suspend/resume support, and (3) wakeup sources (incoming calls, notifications) are device-specific and often poorly documented.

**Suspend-to-RAM (deep).** More power-efficient but requires platform support. On Qualcomm SoCs, this depends on firmware (TrustZone/SCM calls) that is often undocumented or requires proprietary blobs. postmarketOS has working deep suspend on some devices (PinePhone with Allwinner A64 is the best-supported) but it is unreliable on Qualcomm-based phones.

**Runtime PM.** Individual devices (GPU, USB, display controller) can enter low-power states independently while the system is awake. The postmarketOS wiki documents that many drivers lack proper runtime PM on mobile hardware — GPUs and USB hubs are flagged as particular power drains. Fixes often require per-device kernel patches.

**Power profiles daemon.** GNOME's `power-profiles-daemon` provides high-level profiles (Power Saver, Balanced, Performance) over D-Bus. Phosh integrates with this. It controls CPU governors and platform-specific knobs but lacks the deep SoC-specific integration that makes iOS efficient. It is a policy layer on top of generic kernel mechanisms, not a co-designed power management system.

**State of the art.** Battery life on Linux phones is significantly worse than Android — typically measured in hours of standby, not days. The PinePhone gets roughly 8-12 hours standby with deep suspend working. Qualcomm-based devices on postmarketOS are worse. The fundamental problem is that mobile power management requires coordination between the OS, the SoC firmware, the modem firmware, and device drivers — and on Linux phones, several of these layers are missing, incomplete, or reverse-engineered.

## 6. Key Differences That Matter for Expose

**Why iOS users are happier (technically):**

1. **Background execution is opt-in and OS-controlled.** Apps don't drain battery in the background because they literally cannot run. This is the single biggest factor.

2. **No wakelock equivalent.** Apps cannot override the OS's sleep decisions. The OS decides when the CPU sleeps.

3. **Silicon-OS co-design.** Power state transitions (frequency scaling, core migration, sleep/wake) are microsecond-fast because Apple controls both sides. Generic Linux + vendor firmware is 10-100x slower at power state transitions.

4. **Fewer CPU wakes.** Timer coalescing and aggressive batching mean the CPU wakes up less often. Each wake has a fixed energy cost regardless of work done, so fewer wakes = dramatically less power.

5. **System-scheduled background work.** When background work does happen, iOS batches it (opportunistic fetches when the radio is already active, processing tasks when charging). Android's JobScheduler does this too, but less effectively because more apps bypass it.

**What Expose should take from this:**

- **Adopt iOS's model, not Android's.** Strict background execution limits. No wakelocks. OS-controlled scheduling of background work. Apps suspended by default.
- **Timer coalescing from day one.** Batch CPU wakes aggressively. This is implementable on mainline Linux (the kernel supports timer slack via `PR_SET_TIMERSLACK` and `NO_HZ_FULL`).
- **Co-design with target SoC.** Work with the specific power management firmware on Pixel/Nothing Phone hardware. Generic governors are not good enough.
- **Invest in suspend/resume reliability.** This is the biggest gap in Linux mobile. Getting s2idle and deep suspend working reliably on target hardware, with proper modem wakeup for calls/notifications, is a prerequisite for daily-driver battery life.
- **Foreground service equivalent must be constrained.** If Expose needs a mechanism for long-running background tasks (navigation, music), it should be auditable, type-restricted, and have a visible system indicator — closer to iOS's model than Android's.
