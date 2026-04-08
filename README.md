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

## Android compatibility

Existing Android apps should be runnable through a compatibility layer, similar in spirit to Rosetta on macOS. But native Exposé apps should be noticeably better — faster, smoother, more integrated — so that the ecosystem naturally migrates forward.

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

This project is brand new. We are in the "first hour" — defining the vision, exploring the architecture, and figuring out what the right technical foundations are. Contributions, ideas, and discussion are welcome.

## License

[MIT](./LICENSE)
