# LLP 0075: Game Engine Support Strategy

**Type:** RFC
**Status:** Draft
**Systems:** SDK, Runtime, Graphics, Audio, Distribution, Developer Experience
**Author:** Charlie Cheever / Claude
**Date:** 2026-04-09
**Revised:** 2026-04-28
**Related:** LLP 0002, LLP 0003, LLP 0009, LLP 0017, LLP 0026, LLP 0042, LLP 0046, LLP 0061, LLP 0063, LLP 0076, LLP 0119

## Summary

Games are a load-bearing category for any mobile platform. A significant majority of time spent on phones is spent in games, and a significant majority of revenue for third-party mobile apps comes from games. A mobile OS without a credible story for game developers is not a mobile OS.

This RFC defines Exposé's approach to game engine support, ordered from "easiest and smallest audience" to "hardest and largest audience":

1. **love2d (Phase 1, weeks):** A small, open-source Lua framework. The first engine Exposé supports. Proves the platform integration pattern without committing to a large engine vendor relationship.
2. **Godot (Phase 2, months):** Open-source, MIT-licensed, rapidly growing. The primary strategic bet because we control our own destiny and the community is active. Exposé will ship a first-class Godot export platform.
3. **Unity (Phase 3, partnership-dependent):** Dominant mobile game engine. Closed source, controlled by Unity Technologies. Path forward is a combination of a business partnership and an unofficial compatibility shim.
4. **Unreal (Phase 4, deferred):** Heavy, AAA-oriented, less common on mobile. Deferred until there is demonstrated demand.

Beyond the engines themselves, this RFC covers the Exposé **game platform SDK** — the set of APIs, tools, and conventions that any game engine (not just the four above) can use to integrate with Exposé cleanly. A game with developer-owned source, whether originally shipped on iOS, Android, desktop, or web, should be able to target Exposé through this SDK with bounded platform-specific code.

It also covers **game-oriented platform features** that are not engine-specific but matter for games: external controller support, screen-on-while-playing hints, haptic integration, audio ducking, low-latency input, high-refresh-rate rendering, the TestFlight-equivalent beta distribution flow, and the relationship between games and the content-addressed package store (LLP 0067).

Monetization (IAP, subscriptions, StoreKit compatibility) is large enough to deserve its own RFC — see LLP 0076.

## Motivation

### Why games matter for Exposé

Mobile games are the single largest category of time spent on phones, accounting for somewhere between 30% and 50% of total app usage depending on the demographic. They are also the largest category of app revenue by a wide margin. A platform without games is a platform that users find "charming" but not usable as their primary device.

The opportunity:

1. **Game developers already target multiple platforms.** Porting is a known quantity for them. Adding "Exposé" to their build matrix is plausible if the effort is small.
2. **Most mobile games use a small number of engines.** Unity alone probably represents over half of new mobile games shipped. Godot is growing. love2d has a small but loyal community. If we support these engines well, we support most new games.
3. **iOS game developers are an especially valuable wedge.** Per LLP 0061 and LLP 0119, Exposé can make developer-owned iOS source ports substantially easier without promising IPA execution or perfect Apple framework parity. Combining source-port tooling, StoreKit migration recipes, and first-class game engine support gives iOS game developers a credible path to Exposé with reviewable changes rather than a rewrite.
4. **Exposé's technical architecture is well-suited to games.** The compositor-native motion (LLP 0008), low-latency input (LLP 0063), adaptive driver architecture (LLP 0063), high refresh rate support (LLP 0048), and on-device performance tuning all serve game use cases directly.

### What games need from an OS

Games have specific requirements that non-game apps usually don't:

- **Low input latency.** Touch-to-pixel latency is critical for responsive gameplay. Exposé's LLP 0063 targets are aligned.
- **High sustained frame rates.** 60fps minimum, 120fps desirable. LLP 0048 covers this.
- **Audio with low latency and full control over mixing.** Games need to play sound effects in response to input with latency under ~20ms. LLP 0026's audio system must support this for a `game` session type or similar.
- **Persistent screen-on during gameplay.** The system shouldn't dim the screen while the user is playing, even if they haven't touched the screen for 30 seconds.
- **Controller support.** External gamepads via Bluetooth or USB-C.
- **Haptic feedback.** LLP 0046 provides the substrate.
- **Sensor input.** Accelerometer, gyroscope, magnetometer for motion-controlled games.
- **GPU performance.** Mesa/Turnip on Adreno 722 (per LLP 0003) needs to meet or exceed Metal-on-iOS performance for equivalent scenes.
- **Background suspend discipline.** When the user switches away, the game is paused and memory is preserved. When they return, resumption is instant. LLP 0017 covers this.
- **Storage for large assets.** A modern mobile game can be 2-5 GB of assets. The content-addressed store (LLP 0067) handles this well if we integrate properly.
- **Monetization.** IAP, subscriptions, ads. Covered by LLP 0076.
- **Stability under thermal pressure.** Games push the thermal envelope harder than any other app category. LLP 0055's thermal degradation policy applies.

All of these are addressable with Exposé's existing architectural decisions. This RFC builds on them.

## Design

### The game platform SDK

Before talking about specific engines, define the engine-agnostic **game platform SDK** that any game engine targets. This is the layer each engine's "Exposé platform" talks to.

The SDK provides:

```
┌──────────────────────────────────────────────────────────┐
│                     Game Engine                          │
│          (love2d, Godot, Unity, Unreal, custom)          │
└──────────────────────────────────────────────────────────┘
                          │
                          ▼
┌──────────────────────────────────────────────────────────┐
│                 Exposé Game Platform SDK                  │
│                                                           │
│  - Window and surface management (via compositor)         │
│  - Input: touch, keyboard, mouse, gamepad, sensors        │
│  - Rendering: Vulkan, OpenGL ES 3.2                       │
│  - Audio: low-latency PipeWire session                    │
│  - Haptics: Exposé haptic service                         │
│  - Lifecycle: pause, resume, suspend, resume-from-suspend │
│  - Storage: content-addressed assets, save games, cache   │
│  - IAP: Exposé native IAP (see LLP 0076)                  │
│  - Push: Exposé push service                              │
│  - Account: Exposé account integration                    │
│  - System: screen-on hint, performance hint, thermal hint │
└──────────────────────────────────────────────────────────┘
                          │
                          ▼
┌──────────────────────────────────────────────────────────┐
│           Exposé System Services and Kernel              │
└──────────────────────────────────────────────────────────┘
```

The SDK is implemented in Rust with C and C++ bindings so any engine can call into it regardless of its language. Each engine's "Exposé platform" is a thin layer that maps the engine's abstractions (Unity's `Application`, Godot's `OS` class, love2d's `love.*` globals) to the SDK's calls.

### Engine integration contract

Every engine that targets Exposé must meet these requirements:

1. **Build against Exposé's toolchain.** The engine produces an ARM64 ELF binary using Exposé's cross-compilation toolchain (LLP 0011).
2. **Package as .xpk.** The final build artifact is a signed .xpk file (LLP 0009) with a game-appropriate manifest.
3. **Declare capabilities.** The engine's Exposé build declares which capabilities (vibration, network, camera, microphone, location, etc.) the game uses. The capability broker (LLP 0021) enforces these at runtime.
4. **Implement lifecycle hooks.** The engine receives and correctly handles pause/resume/suspend events. Games that ignore these are rejected from the Directory (LLP 0009).
5. **Handle surface loss.** The Vulkan or OpenGL ES surface can be destroyed and recreated (e.g., on display mode changes, on Live Activity transitions). The engine must handle this correctly.
6. **Respect the interaction mode.** Games run in Active mode (LLP 0063) during gameplay. The SDK signals the compositor to lock the device into Active mode while a game is running and foregrounded.
7. **Use the Exposé audio session type.** Games request a `game` audio session (LLP 0026) which has specific ducking and mixing rules.
8. **Opt in to high refresh rate.** Games declare their target refresh rate (60, 90, 120 Hz). LLP 0048 honors the declaration subject to thermal and battery constraints.

These requirements are documented as a "Game Engine Porting Guide" that any engine team can follow.

### Engine 1: love2d

love2d is a small Lua framework built on SDL2, OpenAL, and OpenGL ES. It is the simplest engine to port and the best proof of concept for the Exposé game platform SDK.

**What exists upstream:**
- love2d is open source (zlib/libpng license), runs on Linux ARM64 today.
- It depends on SDL2 (input, window), OpenAL (audio), OpenGL ES (rendering), LuaJIT (scripting).
- All of these run on Linux ARM64.

**What needs to change:**
- **SDL2 backend.** SDL2 has a Wayland backend that talks to a Wayland compositor. Exposé's compositor (LLP 0008) has a Wayland-compatible fallback path per LLP 0002. love2d's SDL2 needs to target this.
- **OpenAL backend.** OpenAL typically uses PulseAudio or ALSA. Exposé's audio service exposes a PulseAudio-compatible interface for legacy integration, so this should mostly work. Latency may need tuning.
- **OpenGL ES driver.** Mesa's Panfrost/Turnip provides OpenGL ES 3.2 on our target hardware. No changes needed for love2d itself; the driver stack already supports it.
- **Touch input.** SDL2 has touch events; love2d exposes them via `love.touchpressed` etc. This should work through the SDL2 + compositor path.
- **Lifecycle.** love2d's `love.focus`, `love.quit`, etc. events need to be wired to Exposé's pause/resume signals. A small shim in the love2d Exposé build handles this.
- **Packaging.** A `.love` file (love2d's package format) is wrapped inside a `.xpk` file with an Exposé manifest, icon, and capability declaration. A simple CLI tool handles the conversion.

**Deliverables:**
- A patched `love-exposé` binary that runs on the Nothing Phone (4a) Pro.
- A `love2xpk` command-line tool that converts a `.love` file to a `.xpk` ready to install.
- Documentation: "Porting your love2d game to Exposé" (ideally a single page because it should be trivial).
- Two or three reference love2d games shipped in the Directory as proof of concept.

**Effort estimate:** 3-6 weeks for a focused engineer. Most of the work is on the SDL2 ↔ Exposé compositor path, which is needed for other Wayland-fallback apps anyway.

**Why start here:** love2d is too small to be a market-mover, but it is the perfect test of the game platform SDK. If we can get love2d running well, the SDK is on the right track. If we can't, we have a cheap forcing function that exposes problems before we commit to a larger engine.

### Engine 2: Godot

Godot is the strategic bet. Open source (MIT), growing rapidly, and architecturally clean enough that adding a new platform is a known operation.

**What exists upstream:**
- Godot has a `platform/` directory in its source tree where each target platform lives (Linux, macOS, iOS, Android, Web, Console platforms via partners).
- Godot already supports Linux ARM64 as a standalone target.
- Godot supports Vulkan and OpenGL ES 3.2 renderers.
- Godot has iOS and Android platforms that we can learn from — they handle the same kinds of concerns (lifecycle, input, audio, IAP, export tooling) we need for Exposé.
- Godot's build system is SCons, well-understood, supports cross-compilation.

**What needs to be built:**
- **`platform/expose/` in Godot's source tree.** A new platform directory containing the Exposé-specific integration. This mirrors `platform/ios/` and `platform/android/` structurally.
- **Rendering backend.** Godot's Vulkan renderer targets Exposé's compositor via DMA-BUF buffer sharing (LLP 0003) for zero-copy rendering. Alternatively, Godot renders to a Wayland surface as the fallback path.
- **Input integration.** Godot's `OS::get_singleton()->input` abstraction gets an Exposé implementation that translates Exposé touch events, keyboard events, gamepad events into Godot's event format.
- **Audio integration.** Godot's audio driver gets an Exposé implementation that uses a low-latency PipeWire session per LLP 0026.
- **Lifecycle.** Godot's `NOTIFICATION_APPLICATION_PAUSED`, `NOTIFICATION_APPLICATION_RESUMED`, etc. are wired to Exposé's pause/resume signals.
- **Export template.** Godot uses "export templates" — a pre-built engine binary for each target platform that games bundle against when exporting. Exposé's export template is the Godot engine built for Exposé, ready to be combined with a game's project files.
- **Export plugin.** In the Godot editor, under Project → Export, there is an "Exposé" option that produces a .xpk file.
- **Exposé-specific APIs.** Godot bindings for Exposé-native features: IAP (LLP 0076), push notifications (LLP 0016), cross-device save sync (LLP 0022), haptics (LLP 0046), the capability broker (LLP 0021).
- **Icon and splash handling.** Godot's project settings for icons, splash screens, and launch images are mapped to Exposé manifest fields.
- **Asset compression.** Godot already has per-platform texture compression. Exposé supports ASTC as the primary mobile format.

**Upstream strategy:**

We want Exposé support to land in Godot's main repository, not as an out-of-tree fork. Reasons:
- Out-of-tree forks diverge from upstream and accumulate maintenance burden
- Godot developers can use the editor's native export flow without downloading a custom build
- The Godot community can help maintain Exposé support as the engine evolves
- Exposé gets free advertising in Godot's documentation

Process:
1. Develop the `platform/expose/` in a fork
2. Engage the Godot community early — RFC on their communication channels, get feedback on the integration approach
3. Upstream the platform directory once it is working and tested
4. Provide ongoing maintenance as a first-party Exposé investment

**Deliverables:**
- `platform/expose/` in Godot's main repo
- Exposé export template published on Godot's download page alongside iOS, Android, Linux, etc.
- Documentation: "Exporting to Exposé from Godot" on Godot's official docs
- Three reference Godot games shipped in the Directory (one 2D, one 3D, one with IAP)
- Performance benchmarks comparing Godot on Exposé vs. Godot on iOS and Android

**Effort estimate:** 3-6 months for production quality. The rendering backend is the biggest chunk; input/audio/lifecycle are each a few weeks.

**Why it matters strategically:** Godot is growing fast and competing with Unity in the indie space. Exposé shipping first-class Godot support is:
- A genuine differentiator (no other phone OS has first-class Godot)
- Cheap relative to Unity (open source, upstreamable)
- Aligned with Exposé's general "open" positioning
- A recruiting tool for indie game developers who dislike Unity's business practices

### Engine 3: Unity

Unity is the dominant mobile game engine. Closed source. Controlled by Unity Technologies. This is the hardest and most important engine to support.

**The problem:** Unity's platform support list is curated by Unity. You cannot just build Unity for a new platform yourself the way you can with Godot. The process to add a platform involves:
- A business arrangement with Unity (Unity Platform Partner Program)
- Engineering collaboration (Unity ships binary updates; Exposé receives engineering support)
- Possibly royalty arrangements
- Approval of platform specifications
- Integration with Unity's cloud services, asset store, ad network

This is how Nintendo Switch, PlayStation, and Xbox have official Unity support. The Switch platform package is not something you download freely; you sign an NDA with Nintendo, get access to the Unity platform partner SDK, and ship games through a gated distribution channel.

**Three possible paths to Unity support on Exposé:**

#### Path A: Official Unity partnership

The ideal path. Pros: official support, documentation, maintenance by Unity, integration with Unity services, credibility for developers.

Cons: requires a business relationship, takes time to negotiate, probably requires Exposé to have some traction before the conversation is productive, may involve royalty commitments.

**When to pursue:** After Exposé has shipped to Phase 5-6 hardware (at least dozens of thousands of devices in the field). Unity will not negotiate seriously with a pre-launch platform.

**What we do now:** Build the relationship early. Attend Unity conferences, meet with their platform partner team, make the case that Exposé is a serious platform that will grow. Exchange information on technical requirements so that when the partnership is signed, Unity's engineers have a head start.

#### Path B: Unofficial shim via Unity's Linux Standalone build

Unity supports "Linux Standalone" as a build target. It produces a Linux ARM64 or x86_64 binary that can run on desktop Linux. It is not optimized for mobile, has no mobile lifecycle awareness, and does not integrate with mobile-specific APIs (IAP, push, etc.) — but it is a real Unity build and the binary actually runs.

The shim approach:
1. Developer builds their Unity game for Linux ARM64 Standalone
2. An Exposé command-line tool wraps the binary with a compatibility shim
3. The shim intercepts SDL, X11, PulseAudio, and OpenGL calls and routes them to Exposé's native APIs
4. The shim adds mobile lifecycle handling (pause on background, respond to Exposé events)
5. The shim provides Unity-visible Exposé APIs (IAP, push, etc.) via Unity's native plugin system
6. The wrapped binary is packaged as .xpk

**Pros:**
- Doesn't require Unity's permission
- Works with any Unity game that can target Linux Standalone
- Provides a path for early adopters before official partnership is possible

**Cons:**
- No official support from Unity; if Unity changes their Linux backend, we have to adapt
- Not all Unity features are available in the Linux build (some Unity services are iOS/Android-only)
- Performance may be suboptimal compared to a dedicated platform port
- Ongoing maintenance as Unity releases new versions
- Developers have to know about the shim process — not as seamless as "Export → Exposé" in the editor

**When to pursue:** In parallel with the partnership conversation. Ship the shim as an experimental feature, let early adopters try it, collect feedback. When Unity eventually partners, transition to the official platform and deprecate the shim.

#### Path C: Wait for Unity to add official support

If Exposé becomes popular enough, Unity will add support without us asking. This is the "build the platform first" strategy and relies entirely on market forces.

**Verdict:** Pursue Paths A and B in parallel. Path C is what happens by default if A and B don't work.

**Effort estimate:**
- Path A: 1-2 years from initial contact to shipping support, depending on Unity's willingness
- Path B: 6-12 months for a decent shim, ongoing maintenance afterward

### Engine 4: Unreal

Unreal Engine is the other AAA engine. Mobile Unreal usage is relatively niche compared to Unity — most mobile games are Unity-based, and Unreal's mobile focus has been on flagship titles like Fortnite Mobile and PUBG Mobile.

**Why deferred:**
- Mobile Unreal is a niche. Unity covers most of the mobile game market.
- Unreal is heavier than Unity; integration work is larger.
- Epic has a tense relationship with mobile platform holders (ongoing Apple/Google lawsuits). Adding Exposé to Epic's support matrix is not a priority for them.
- The Unreal Engine EULA is complex; shipping Unreal games requires Epic's approval for each title.

**What we do:**
- Document that Unreal is out of scope for v1
- Monitor demand — if multiple game developers explicitly request Unreal support, reconsider
- If Epic approaches us (unlikely but possible — they might see Exposé as a chance to stick it to Apple/Google), engage with the partnership conversation

**Effort estimate:** Same as Unity partnership, but probably not worth the investment until there is clear demand.

### Beyond the four engines: a platform SDK that any engine can use

The game platform SDK defined earlier is engine-agnostic. Any game engine — a custom indie engine, SDL-based games, raylib projects, a hobbyist's own engine — can target Exposé by calling into the SDK directly. Most won't, but the option should exist.

The SDK's C API is documented, versioned, and stable. A developer writing a custom game in Rust or C++ can:
1. Link against `libexpose-game`
2. Create a window via `expose_game_window_create()`
3. Handle input via `expose_game_input_poll()`
4. Present frames via `expose_game_vulkan_present()` or `expose_game_gles_present()`
5. Play audio via `expose_game_audio_*`
6. Use IAP via `expose_game_iap_*`
7. Build with Exposé's cross-compilation toolchain
8. Package as .xpk

This is similar to how SDL provides a cross-platform game API today. `libexpose-game` is our version of that, specific to Exposé.

**Example: a Rust game using wgpu and winit.**

Rust game developers often use `wgpu` (a Vulkan/Metal/DX12 abstraction) and `winit` (a cross-platform window library). Both have Linux backends. Making them work on Exposé requires:
- winit's Wayland backend to talk to Exposé's compositor
- wgpu's Vulkan backend to use Mesa/Turnip on Exposé
- A thin Exposé-specific shim for lifecycle, input, audio, IAP

This is an existing, well-traveled path on Linux. Exposé should "just work" for Rust games with minimal effort beyond the SDL2/Wayland integration already planned.

### Game-specific platform features

A few features that every mobile OS has to provide for games, and Exposé's specific approach:

#### External controller support

Bluetooth gamepads (Xbox controllers, PlayStation controllers, 8BitDo, etc.) are table stakes for mobile games. Exposé's Bluetooth stack (LLP 0058 Step 11) supports HID devices. The game platform SDK exposes:

- Controller discovery and pairing flow
- Input mapping (button presses, analog sticks, triggers, d-pad)
- Rumble / haptic feedback via LLP 0046
- Battery level reporting
- Multiple controllers (local multiplayer)
- Hot-plug support (controller connects or disconnects during gameplay)

Controller input is a first-class input type alongside touch, keyboard, and mouse. The capability broker does not require special permission — controller access is implicit if the game declares it.

#### Screen-on hint

Games need to prevent the screen from dimming or sleeping during gameplay. The game platform SDK provides:

```c
// Keep the screen on while this handle is held
ExposeScreenKeepAwake *handle = expose_game_screen_keep_awake();

// Later, release when done
expose_game_screen_release(handle);
```

The compositor (LLP 0063) respects this hint but overrides it in emergency scenarios (battery critical, thermal shutdown). Games that hold the hint indefinitely without user interaction are suspended by the power manager (LLP 0017) and lose the hint.

#### Performance and thermal hints

Games can provide hints about their performance needs:

```c
// Declare that this game wants sustained max performance
expose_game_perf_hint(EXPOSE_PERF_HIGH);

// Or declare a frame rate target
expose_game_perf_target_fps(120);
```

The adaptive driver architecture (LLP 0063) uses these hints to adjust CPU/GPU clocks, interrupt coalescing, and other subsystems. Under thermal pressure, the system reduces the allocated budget progressively (per LLP 0055) rather than dropping frames abruptly.

#### Audio session type

Games use a dedicated `game` audio session (LLP 0026) with specific properties:
- Low latency (under ~20ms from `play sound` to speaker output)
- Mixing with other audio (system sounds duck gently, notifications can optionally be muted during gameplay)
- Automatic pause on headphone disconnect (configurable)
- Haptic audio synchronization (game sound effects can trigger synchronized haptics)

#### Low-latency input

Games are more sensitive to input latency than any other app category. LLP 0063's Active mode (driven by the interaction mode broadcast) provides the low-latency path during gameplay. Exposé's aspiration is touch-to-pixel latency under 5ms during active gameplay, comparable to or better than iOS.

#### Haptics

LLP 0046 defines haptics as a system primitive. Games use the same API other apps use, but with a focus on quick, responsive feedback for gameplay events (button presses, impacts, victory/defeat). The haptic engine should support waveforms rich enough for haptic audio (matching iOS's Core Haptics capability).

#### Sensor input

Games often use the accelerometer and gyroscope for motion control. Exposé's sensor service (LLP 0058 Step 13) provides high-rate polling (up to 1000Hz) for games that need it. The capability broker gates access — the game declares motion-sensor usage in its manifest.

### TestFlight-equivalent beta distribution

Developers need to ship beta builds to testers before public release. Exposé's beta distribution flow builds on LLP 0009's install-from-URL model:

1. Developer uploads a beta .xpk to the Exposé beta service
2. The service generates a time-limited beta distribution URL with an access token
3. Developer shares the URL with testers (email, direct link, QR code)
4. Testers visit the URL on their Exposé device
5. The Exposé installer recognizes it as a beta install and presents a clear "Beta build" indicator
6. Testers install; the beta is clearly marked in the app drawer and in Settings
7. Crash reports from beta users flow to the developer's dashboard
8. Beta builds have a time-bounded lifetime (e.g., 30 days); after expiration, testers are prompted to update or the beta stops launching
9. Feedback can be collected via an in-app feedback button that screenshots the current state and attaches context

This is similar to TestFlight on iOS but designed for Exposé's open distribution model — no centralized review gate, just signed beta distribution through a trusted service (which the developer can self-host if they prefer).

### Games and the content-addressed store (LLP 0067)

Mobile games can be large — 1-5 GB of assets is not unusual. The content-addressed store (LLP 0067) handles this well if we integrate correctly:

- **Asset chunks as content-addressed objects.** Large assets (textures, audio, models) are split into chunks and stored by hash. Two games sharing the same assets (e.g., same licensed music track) share the storage.
- **Progressive download.** Not all assets are needed at install time. Games can declare "level 1 assets" as install-required and "level 2-N assets" as downloadable on demand. The store fetches them in the background while the user plays.
- **Shared engine code.** Unity's engine binary is ~20-30 MB. If every Unity game ships its own copy, that's wasted space. LLP 0067's shared package cache handles this — multiple Unity games share the engine binary via content addressing.
- **Updates as deltas.** When a game updates its assets, only the changed chunks are downloaded. This is how LLP 0068's OTA update mechanism already works for the OS and apps; games inherit it.

The net effect: installing a second Unity game after the first takes a fraction of the download that installing the first one did. Updates are tiny. Shared assets across games are deduplicated. This is a genuine size advantage over iOS and Android.

### Performance parity with iOS

The commitment: a game that runs at 60 fps on an iPhone 15 Pro should run at 60 fps on Exposé on equivalent hardware (Nothing Phone (4a) Pro, Pixel 10 Pro XL). If it doesn't, that's a bug, not an expected tradeoff.

What has to be true for this to hold:

- **GPU driver quality.** Mesa/Turnip on Adreno 722 must match Apple's Metal driver on equivalent workloads. LLP 0003 acknowledges this as a Phase 0 risk.
- **Shader compilation.** Shader variants are compiled at install time via LLP 0032's derived artifact cache, not at first-use. No stuttering on first render.
- **Memory management.** Game memory usage is predictable and the OS doesn't swap game memory while the game is active (LLP 0017's cgroup freezer policy).
- **Audio latency.** Under 20ms from event to sound.
- **Input latency.** Under 5ms from touch to frame in Active mode (LLP 0063).
- **Background suspend.** When the user switches away, the game is suspended cleanly and resumed instantly on return. No re-loading assets, no re-initializing state.
- **Thermal policy.** Games can sustain their target frame rate for 20-30 minutes under typical use. Under thermal pressure, degradation is graceful (LLP 0055).

These are ambitious targets that mean Exposé has to be genuinely good at GPU and system performance, not just "close enough."

## Implementation plan

### Phase 1: love2d (Step 16-17 timeframe, in parallel with Phase 1 media work)

- [ ] Build love2d for Exposé's ARM64 Linux base
- [ ] Verify SDL2 Wayland backend works with Exposé's compositor
- [ ] Audio via PipeWire compatibility layer
- [ ] Touch input routing
- [ ] Lifecycle hooks (pause/resume)
- [ ] `love2xpk` CLI tool
- [ ] Two reference love2d games shipped in the Directory
- [ ] Documentation: porting guide

**Gate:** A love2d game can be ported from a `.love` file to an `.xpk` and run on the Nothing Phone (4a) Pro with full functionality.

### Phase 2: Godot platform (Step 17-20 timeframe, parallel with other media/SDK work)

- [ ] Create `platform/expose/` in a Godot fork
- [ ] Vulkan render backend targeting Exposé's compositor via DMA-BUF
- [ ] OpenGL ES 3.2 fallback via Wayland surface
- [ ] Input integration (touch, keyboard, gamepad, sensors)
- [ ] Audio integration (PipeWire low-latency session)
- [ ] Lifecycle hooks
- [ ] Export template build pipeline
- [ ] Godot editor export plugin (Project → Export → Exposé)
- [ ] Godot → Exposé IAP binding (LLP 0076)
- [ ] Godot → Exposé push notification binding
- [ ] Godot → Exposé haptics binding
- [ ] Performance benchmarks vs. Godot on iOS/Android
- [ ] Upstream to Godot main repository
- [ ] Documentation: "Exporting to Exposé from Godot"
- [ ] Three reference Godot games (2D, 3D, IAP) shipped in the Directory

**Gate:** A Godot developer can download the Exposé export template, click Export → Exposé in the Godot editor, and get an .xpk that runs on device with acceptable performance.

### Phase 3: Game platform SDK stabilization (Step 18-22 timeframe)

- [ ] Stable C API for the game platform SDK (`libexpose-game`)
- [ ] Documentation and examples
- [ ] Reference game in Rust using wgpu + winit, validating the "any engine" path
- [ ] TestFlight-equivalent beta distribution service
- [ ] External controller pairing and HID support
- [ ] Performance and thermal hints API
- [ ] Screen-on hint API
- [ ] Shared engine code storage via content-addressed store
- [ ] Progressive asset download

### Phase 4: Unity partnership and unofficial shim (Step 22+ timeframe, ongoing)

- [ ] Initial contact with Unity Platform Partner team
- [ ] NDA and technical exchange
- [ ] In parallel: Linux Standalone shim prototype
- [ ] Shim: SDL / X11 / PulseAudio / OpenGL interception
- [ ] Shim: mobile lifecycle handling
- [ ] Shim: Unity native plugin for Exposé IAP, push, etc.
- [ ] Shim: .xpk packaging from Unity Linux build
- [ ] Test with several shipping Unity games (developer outreach required)
- [ ] Documentation: "Porting your Unity game to Exposé (experimental)"

**Gate:** A non-trivial Unity game can be ported via the shim and runs well on Exposé.

### Phase 5: Unreal (deferred indefinitely)

No specific timeline. Revisit if demand materializes.

## Open questions

1. **Unity royalty model.** If Unity wants a royalty per Exposé game sold or a per-seat license fee, how does that interact with Exposé's open distribution model? A formal partnership may involve financial commitments that the Exposé project cannot easily make.

2. **Export template distribution.** Godot export templates are typically downloaded from Godot's official servers. Will the Godot team host the Exposé template? Do we mirror it ourselves? What about updates?

3. **Shim longevity.** The Unity Linux Standalone shim is an ongoing maintenance cost. If official Unity support eventually lands, we transition off the shim. If it never does, we own the shim forever. How do we decide when to kill it?

4. **Reference games.** Shipping reference games on the Directory is important for credibility. Who makes them? Commissioned from indie developers? Ports of existing open-source games? Expose team originals?

5. **Game-specific Directory policy.** Games have their own needs around ratings (ESRB, PEGI), age verification for mature content, and content moderation. Does Exposé need a separate games Directory section, or does the general Directory handle it?

6. **Multiplayer networking.** Games need low-latency networking, matchmaking, and game server hosting. Exposé provides the networking stack (LLP 0040); do we also provide a matchmaking backend? Or rely on third-party services?

7. **Save game cloud sync.** LLP 0022 covers cross-device continuity. Do games automatically get save sync, or do they opt in? How does save sync interact with multi-device user profiles?

8. **Anti-cheat.** Competitive games need anti-cheat systems. Exposé's security model makes traditional rootkit-based anti-cheat difficult (by design). Server-side anti-cheat is the only viable path. This is a developer concern but may require Exposé to provide attestation APIs (LLP 0012).

9. **Analytics and crash reporting for games.** Games have specific needs — funnels, retention, player progression. Generic crash reporting isn't enough. Is this part of the game platform SDK or left to third-party services?

10. **Haptic audio integration.** iOS's Core Haptics supports synchronized audio + haptics via AHAP files. Should Exposé's haptic system (LLP 0046) support an equivalent, or defer to game engines to handle it themselves?

## References

- LLP 0002: Expose OS Architecture
- LLP 0003: Graphics Stack Research
- LLP 0008: Compositor-Native Motion
- LLP 0009: Signed Content-Addressed App Bundles
- LLP 0017: Power Management and App Lifecycle
- LLP 0026: Audio System and Mixing Policy
- LLP 0032: Derived Artifact Cache
- LLP 0042: Media Framework
- LLP 0046: Haptics as a System Primitive
- LLP 0048: Display Phase and Refresh Rate Policy
- LLP 0055: Thermal Degradation Policy for Interaction Quality
- LLP 0061: iOS Source Compatibility Layer (UIKitCompat)
- LLP 0063: Adaptive Driver Architecture
- LLP 0067: System-Wide Package Cache
- LLP 0068: OTA System Updates
- **LLP 0076: In-App Purchases and StoreKit Compatibility** (companion to this RFC)
- LLP 0119: Developer-Owned iOS Source Porting Strategy
- Godot source tree: https://github.com/godotengine/godot
- love2d source: https://github.com/love2d/love
- Unity Platform Partner Program (public info): https://unity.com/
- Unreal Engine EULA: https://www.unrealengine.com/eula
