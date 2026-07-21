# Exposé

**A new mobile operating system.** Expo + OS + exposé.

Exposé is an open-source mobile OS that aims to be what Android should have been: fast, beautiful, and truly open. It is built around [Expo](https://expo.dev) technologies and designed to feel as polished and intentional as iOS while remaining radically more open than either major platform.

> This project is in its earliest stages — vision and architecture are actively being shaped.

## Why Exposé

The mobile OS duopoly has real problems. Android chose the JVM as its foundation and has been paying the performance tax ever since. Its "open source" story (AOSP) is half-hearted. iOS is beautifully designed but locked down in ways that don't respect device owners.

Exposé takes a different path:

### Performance without compromise
No JVM at the center of the stack. Exposé should feel *fast* — startup, scrolling, transitions, everything.

### Crafted, not just functional
People love iOS because every interaction feels considered — the right information at the right time, smooth motion, elegant defaults. Exposé aims to match or exceed that bar. The OS should feel like something people *love* to use, not just tolerate.

### Actually open source
Not AOSP-style "open source." Open like Linux. MIT licensed. Read it, fork it, change it, ship it.

### Open distribution
The distribution model is closer to macOS than to the Play Store. Download apps and run them. Warnings for risky actions, but ultimately it's your phone. We may also explore a model where apps open instantly, more like the web than traditional installs.

### Built on Expo
The Expo SDK, Expo framework, and potentially [Exact](https://github.com/nicklockwood/Exact) form the core app development platform. The API surface should feel familiar to iOS developers — people coming from UIKit/SwiftUI should feel comfortable, not alienated.

## iOS source compatibility

Exposé treats Swift and Objective-C as first-class languages and provides an iOS source compatibility layer (`UIKitCompat`) that lets developers recompile selected Swift/Objective-C apps for Exposé with modest changes. The goal is not to run iOS binaries — it's to make porting worthwhile for teams with existing iOS codebases.

## Android compatibility (future consideration)

Android binary compatibility (running APKs via a containerized runtime) is not a current project goal. It may be explored in the future if the need arises, but the focus is on building a strong native ecosystem around Expo and iOS source portability rather than providing a compatibility crutch.

## Security

Security is not an afterthought. The model draws heavily from iOS: strong sandboxing, explicit permissions, capability-based security. This is an area that requires deep design work and is a first-class priority.

## Target devices

Initial targets:
- **Nothing Phone**
- **Google Pixel**

Eventually: most Android devices, and possibly beyond.

## Audience (in order)

1. **Expo developers** — the people who already know this stack
2. **Enthusiasts** — people who flash custom ROMs and care about open platforms
3. **Google-frustrated phone makers** — OEMs who want an alternative
4. **Everyone** — the long-term goal is a mainstream consumer OS

## Project status

Expose is a **research and developer OS program**. Current work: bringing up an Expose-owned boot path and on-device shell on reference phone hardware (Nothing Phone 4a Pro, Google Pixel), and building the host-runnable Rust product slice. Live program state — milestones, blockers, and next gates — is tracked in [docs/current-state.md](./docs/current-state.md); design and decisions live in [llp/](./llp/).

Licensing note: Expose userland is MIT; kernel work derived from Linux remains under the kernel's GPLv2 terms.

## License

[MIT](./LICENSE)
