# Exposé

**An open mobile operating system built around Exact, for people and their agents.**

## Expose2-Astra

We're building our own kernel, drivers and system services in **Laser**,
starting with **Laser S**, for Nothing Phone and Google Pixel.
Expose2-Astra has no Linux base.
[Exact](https://github.com/expo/exact) is the UI foundation. A person
should be able to delegate one action to an agent, see what changed and
keep using the phone smoothly while the agent works.

Start with the [architecture and Laser plan](./llp/0170-expose2-astra.decision.md),
[run the ARM64 Rust baseline](./expose2-astra/README.md) or see
[current evidence](./docs/current-state.md#expose2-astra).

## Original Expose program

The Linux-based implementation remains here for hardware research,
interaction tests and comparison. The following describes that program.

Exposé is an open-source mobile OS that aims to be what Android should have
been: fast, beautiful, and truly open. [Exact](https://github.com/ccheever/exact)
is its official, primary UI foundation. Exact Native is the preferred
no-JavaScript system-UI substrate to investigate; its shell architecture is
still a Draft decision. Expo/React Native is an optional secondary
compatibility direction, supported when a release activates and proves that
claim. Exposé is designed to feel as polished and intentional as iOS while
remaining radically more open than either major platform.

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

### Built on Exact

The Exact kernel and protocol form the primary app-development foundation.
Apps can use Contract or framework adapters such as React, while Exact Native
provides a Rust-first, no-JavaScript profile being evaluated for system UI.
Per-surface placement, recovery, and motion rules remain proposed in Draft
LLP 0144. Expo/React Native remains an optional secondary runtime direction;
supported compatibility claims require their own evidence gates.
The API surface should feel familiar to iOS developers — people coming from
UIKit/SwiftUI should feel comfortable, not alienated.

## iOS source compatibility

Exposé treats Swift and Objective-C as first-class languages and provides an iOS source compatibility layer (`UIKitCompat`) that lets developers recompile selected Swift/Objective-C apps for Exposé with modest changes. The goal is not to run iOS binaries — it's to make porting worthwhile for teams with existing iOS codebases.

## Android compatibility (future consideration)

Android binary compatibility (running APKs via a containerized runtime) is not
a current project goal. It may be explored in the future if the need arises,
but the focus is on building a strong native ecosystem around Exact and iOS
source portability rather than providing a compatibility crutch.

## Security

Security is not an afterthought. The model draws heavily from iOS: strong sandboxing, explicit permissions, capability-based security. This is an area that requires deep design work and is a first-class priority.

## Target devices

Initial targets:
- **Nothing Phone**
- **Google Pixel**

Eventually: most Android devices, and possibly beyond.

## Audience (in order)

1. **Experience builders** — people creating apps through Exact, Contract, or
   Exact's framework adapters
2. **Expo/React Native developers** — an optional secondary compatibility path
3. **Enthusiasts** — people who flash custom ROMs and care about open platforms
4. **Google-frustrated phone makers** — OEMs who want an alternative
5. **Everyone** — the long-term goal is a mainstream consumer OS

## Project status

Expose is a **research and developer OS program**. See
[current state](./docs/current-state.md) for Expose2-Astra and the original
phone and host work. Design and decisions live in [llp/](./llp/).

Licensing note: Expose userland is MIT; kernel work derived from Linux remains under the kernel's GPLv2 terms.

## License

[MIT](./LICENSE)
