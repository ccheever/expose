# LLP 0061: iOS Source Compatibility Layer

**Type:** RFC
**Status:** Draft
**Systems:** SDK, Runtime, Compatibility, Graphics, Security
**Author:** Charlie Cheever / Codex
**Date:** 2026-04-08
**Revised:** 2026-07-25
**Related:** LLP 0002, LLP 0003, LLP 0004, LLP 0005, LLP 0009, LLP 0021, LLP 0058, LLP 0119, LLP 0141, LLP 0144

> **Direction note (2026-07-25):** UIKitCompat remains a secondary source-port
> path. Active LLP 0141 changes the primary comparison used below: Exact's
> kernel/protocol is the primary app path, while Expo/React Native is another
> secondary tier. Draft LLP 0144 proposes selected Exact Native system-UI
> surfaces but is not yet binding. Neither compatibility path may displace
> the Exact host or any separately accepted system-UI work.

## Summary

This RFC proposes an **iOS source compatibility layer** for Expose: a way for developers to recompile selected Swift and Objective-C apps for Expose as native `.xpk` apps, using a compatibility SDK that preserves familiar APIs where practical.

This is **not** a plan to run `.ipa` binaries, emulate iOS, or implement full Apple framework compatibility. It is also not a replacement for the primary Exact path. The goal is narrower and more realistic:

- Swift and Objective-C should be first-class languages on Expose
- common iOS app structure should be portable with modest changes
- a constrained UIKit-style compatibility layer should exist for apps that are worth porting
- `UIKitCompat` should be a supported secondary compatibility SDK, not Expose's primary app model
- Expose should remain Exact-first and native-first rather than turning into "iOS on Linux"; Expo/React Native stays a separate optional compatibility tier
- LLP 0119 should provide the developer-owned source workflow around this SDK

The proposed model is:

```text
iOS app source
-> Swift / Clang toolchain targeting Expose
-> Foundation / Dispatch / Objective-C runtime support
-> UIKitCompat subset and Expose platform adapters
-> native ARM64 ELF binary + assets
-> signed .xpk package
-> ordinary Expose sandbox and capability model
```

## Motivation

Expose already wants its APIs to feel familiar to iOS developers rather than alienating them. It also explicitly treats Swift as a first-class app language. But "Swift works here" and "an existing iOS app can be ported here without a rewrite" are very different claims.

There is a real middle ground between those extremes:

1. **Full iOS compatibility is not realistic.** Arbitrary iOS binaries depend on Apple-signed frameworks, proprietary runtime behavior, entitlements, private services, and an ABI contract Expose does not control.

2. **Plain Swift support is not enough.** Many existing apps have years of UIKit, Foundation, and Objective-C code that developers will not rewrite just to try a new platform.

3. **Source compatibility is a plausible leverage point.** If Expose can compile and run a meaningful subset of iOS app code, it becomes much easier for teams to port internal apps, open source apps, and simpler consumer apps.

4. **This fits Expose's positioning better than full guest compatibility.** Android compatibility exists because APKs are essential on day one. iOS compatibility does not need to solve "run the world's apps." It only needs to make porting worthwhile for developers who choose Expose.

**Why UIKit before SwiftUI?** Modern iOS development has shifted heavily toward SwiftUI, and apps written in the last few years are increasingly SwiftUI-first. However, UIKit is the right starting point for several reasons:

- the installed base of UIKit apps is vastly larger than SwiftUI-only apps
- SwiftUI's declarative model and tight coupling to Apple's runtime (Combine, property wrappers, environment, previews) make it harder to reimplement faithfully than UIKit's imperative model
- UIKit compatibility unlocks porting of apps with years of accumulated code; SwiftUI apps are newer and often smaller, making manual porting more viable
- a solid UIKit compatibility layer provides the foundation that a future SwiftUI compatibility effort would build on

SwiftUI compatibility may deserve a future RFC once UIKitCompat is proven, but it should not be the starting point.

The value proposition is therefore:

- lower the cost of porting selected iOS apps
- make Expose feel hospitable to Swift / Objective-C developers
- reuse existing app logic and UI structure where that creates real leverage
- avoid redesigning Expose around Apple's exact platform contracts

## Design

### 1. Compatibility model

Expose should support **source compatibility**, not binary compatibility.

That means:

- developers compile app source code for Expose
- the output is a normal Expose native app package
- the app runs under Expose's process model, compositor, packaging, and capability system
- unsupported APIs fail at build time or require targeted source changes

This does **not** mean:

- running `.ipa` files
- loading Apple system frameworks
- reproducing Apple's code-signing, entitlement, or App Store model
- supporting private APIs
- promising that any arbitrary iOS project will build unchanged

Compatibility apps are part of Expose's **native path**, not a containerized guest system. Architecturally they sit beside other native apps, not beside Android compatibility:

```text
Swift / Obj-C source
-> Expose compatibility SDK
-> native binary
-> Expose APIs / compositor / capability broker
-> Linux kernel
```

`UIKitCompat` is a **secondary native UI path**. It exists to make selected ports practical, not to replace Expo or turn Expose into a UIKit-shaped platform.

### 2. Support levels

Expose should publish explicit support levels rather than making a vague "UIKit compatible" claim.

| Level | Meaning | Examples |
|------|---------|----------|
| **Level 0: Language and runtime** | Swift and Objective-C code compiles and links as native Expose binaries | Foundation-heavy libraries, CLI tools, background utilities |
| **Level 1: Foundation app portability** | Common non-UI app code works with little or no change | networking, model code, persistence wrappers, business logic |
| **Level 2: Simple UIKit-style apps** | Common view-controller-based apps port with modest adaptation | forms, readers, utilities, settings-style apps |
| **Level 3: Advanced app adapters** | Selected higher-level frameworks are bridged case by case | media playback, camera wrappers, notifications, document flows |
| **Out of scope** | Expose does not try to support these as compatibility promises | IPA binaries, private APIs, Metal, full WebKit parity, App Store services |

The compatibility layer should be judged by whether it makes **selected real apps** portable, not whether it reproduces Apple framework reference docs line by line.

#### Platform planning assumption

Expose's launch-critical compatibility target is **Level 0 and Level 1**. That means strong Swift / Objective-C language support, Foundation / Dispatch portability, packaging, capability mapping, and a realistic audit + porting workflow.

Level 2 and Level 3 work is valuable, but it is **post-core-platform scope**. Broad UIKit portability, Auto Layout maturity, and richer framework adapters must not block the primary phone milestones: Expo quality, browser, telephony, camera, readiness, power, and security fundamentals.

### 3. Toolchain and runtime foundation

The base of this effort is language support, not UIKit.

#### 3.1 Swift

Expose should ship a Swift toolchain that targets the Expose runtime environment and produces ordinary native ARM64 Linux binaries.

Requirements:

- Swift language support, including Swift concurrency if practical
- Swift Package Manager as the preferred initial build system
- dynamic and static linking support appropriate for Expose packaging
- toolchain integration with `.xpk` packaging

#### 3.2 Objective-C and Objective-C++

Expose should support Clang-based Objective-C and Objective-C++ compilation for apps that still depend on UIKit-era codebases.

Requirements:

- Objective-C runtime with ARC, blocks, selectors, categories, and associated objects
- interoperability with Swift
- C and C++ interop through the existing ABI strategy from LLP 0005

The likely starting point is an existing portable Objective-C runtime such as GNUstep `libobjc2`, possibly with Expose-specific patches or a maintained fork if needed.

#### 3.3 Foundation and Dispatch

Expose should provide portable Foundation and dispatch primitives before attempting broad UI compatibility.

The preferred Foundation implementation is Apple's open-source **swift-corelibs-foundation**, which is Apache 2.0 licensed and maintained as part of the Swift project. This is preferable to GNUstep's `gnustep-base` for several reasons:

- it is the canonical non-Darwin Foundation and is what Swift on Linux already uses
- its API surface tracks Apple's modern Foundation more closely
- the Apache 2.0 license avoids the GPL/LGPL constraints of GNUstep
- it already handles the Swift-Foundation bridge that compatibility apps need

GNUstep's `libobjc2` remains the likely choice for the Objective-C runtime layer, since it is LGPL-licensed (not GPL) and is a much smaller, more contained dependency than `gnustep-base`. The combination of `libobjc2` for the ObjC runtime and swift-corelibs-foundation for Foundation avoids pulling in the full GNUstep stack.

If swift-corelibs-foundation proves insufficient for specific Objective-C-heavy codepaths, Expose may need to supplement it with targeted reimplementations rather than adopting GNUstep's Foundation wholesale.

The target outcome is:

- `String`, `Data`, collections, dates, formatting, codable, URL handling
- file and process APIs mapped onto Expose / Linux semantics where appropriate
- dispatch queues, timers, synchronization primitives
- an Expose overlay for mobile-specific services such as notifications, capabilities, storage pickers, and app lifecycle

Foundation compatibility should be good enough that most shared app logic does not need a platform-specific rewrite.

### 4. Compatibility SDK layers

The compatibility SDK should be layered so that Expose can stop at useful partial milestones.

#### 4.1 Base compatibility layer

This layer provides:

- Swift toolchain support
- Objective-C runtime support
- Foundation / Dispatch
- geometry and basic value types commonly used by UI code
- asset and bundle loading compatible with Expose packaging

This layer alone already makes many shared libraries and internal tools portable.

#### 4.1.1 Module naming

Compatibility modules should use Expose-prefixed names internally, with compatibility aliases for source-level porting convenience:

- `ExposeFoundation` — the module, with `import Foundation` supported via a compatibility shim that re-exports it
- `ExposeUIKitCompat` — the module, with `import UIKit` supported the same way
- `ExposeDispatch` — the module, with `import Dispatch` supported the same way

This approach:

- avoids legal ambiguity about shipping modules literally named after Apple frameworks
- makes it clear to developers that they are using Expose reimplementations, not Apple code
- still allows `import UIKit` in ported source files so that most code compiles without renaming imports
- lets Expose-specific extensions live naturally in the Expose-prefixed namespace

The compatibility aliases should be implemented via Swift module aliasing or umbrella headers that re-export the Expose-prefixed modules. Build tooling should flag when an app relies on APIs that exist in Apple's module but not in the Expose version.

#### 4.2 UIKitCompat

Expose should provide a **constrained UIKit-style compatibility layer**, referred to here as `UIKitCompat`.

It should prioritize the parts of UIKit that define the structure of ordinary apps:

- `UIApplication` / app entry and lifecycle shims
- `UIWindow`, `UIView`, `UIViewController`
- responder chain and event delivery
- navigation stacks and modal presentation
- common controls such as labels, buttons, image views, switches, text inputs
- scroll views and list/grid primitives
- safe areas, traits, orientation, appearance callbacks
- animation APIs for common transitions and property animations
- basic Auto Layout support via an embedded constraint solver (e.g., Cassowary)

Auto Layout is required for Level 2 portability. A large majority of UIKit apps use constraints for layout, and omitting Auto Layout would force developers to rewrite all layout code — defeating the purpose of a compatibility layer. The implementation should cover:

- `NSLayoutConstraint` creation and activation
- visual format language (optional, lower priority)
- `intrinsicContentSize`, `systemLayoutSizeFitting`, and compression/hugging priorities
- safe area layout guides

Full Auto Layout fidelity is not required. Ambiguous or unsatisfiable constraint diagnostics can be simplified. The goal is that apps using standard constraint patterns lay out correctly; apps relying on obscure Auto Layout edge cases may need adaptation.

This should be a deliberate subset, not a promise of full UIKit parity.

`UIKitCompat` should be treated as a **supported compatibility SDK for ported apps**, not as the preferred greenfield UI framework for Expose:

- teams may ship and maintain ported apps against it
- new Expose apps should normally prefer Expo or Expose-native SDKs
- new platform capabilities land in Expose-native APIs first
- `UIKitCompat` gains adapters only when they materially improve the porting story for real apps
- Expose does not commit to chasing Apple's annual SDK growth release-for-release

In other words: `UIKitCompat` is stable enough to be worth porting to, but intentionally secondary in platform priority and scope.

#### 4.3 Platform adapter layer

Where iOS APIs correspond to system services Expose already wants, the compatibility layer should adapt them onto Expose's public platform model.

Examples:

- local notifications -> Expose notification service
- camera and microphone permission flows -> Expose capability broker
- photo picking -> Expose picker-first storage / media flows
- background modes -> Expose regulated background modes
- URL opening and deep links -> Expose routing / action model

If an iOS API implies authority or lifecycle behavior that conflicts with Expose's security or runtime model, Expose wins. The compatibility shim translates where possible; it does not weaken the platform.

### 5. Rendering and compositor integration

The compatibility layer must not quietly introduce a second heavyweight UI stack that ignores Expose's compositor architecture.

The architectural choice is explicit:

- **Expo remains Expose's only primary direct-rendered fast path**
- **`UIKitCompat` apps belong to Expose's secondary non-Expo UI path**
- `UIKitCompat` uses a dedicated compatibility renderer that submits surfaces to the compositor
- the compositor retains ownership of system gestures, transitions, frame pacing, and animation deadlines

This keeps the compatibility layer aligned with LLP 0002 and LLP 0003:

- Expo keeps the optimized single-pass direct-rendering path
- compatibility apps do not force Expose to generalize that fast path around UIKit semantics
- compositor-owned transitions remain consistent
- touch and animation latency stay under system control

Whether the compatibility renderer speaks Wayland directly or a narrower internal surface protocol is an implementation detail. The important constraint is architectural: `UIKitCompat` is **not** the same thing as Expo's scene-graph fast path.

#### 5.1 Optional internal optimization

Expose may later lower selected compatibility primitives into scene-graph primitives internally when that materially improves performance or polish:

- layer flattening for common transforms and opacity
- tighter scheduling for scroll and transition animations
- selective import of compatibility-layer metadata into compositor scheduling

But this is an optimization, not the API contract. Ported apps should not rely on being part of the primary Expo fast path, and the compositor should not be designed around reproducing Core Animation internals.

#### 5.2 Core Animation semantics

Expose should not attempt a bit-perfect reimplementation of Core Animation.

Instead, it should support the subset needed for common app behavior:

- hierarchy of visual layers
- transforms, opacity, clipping, corner radius, shadows where practical
- transaction-style batched updates
- common property animations

Advanced or obscure Core Animation behavior can remain unsupported or require adaptation.

### 6. Packaging, metadata, and capabilities

Compatibility apps are ordinary Expose apps at install and runtime.

#### 6.1 Packaging

The canonical shipped artifact is an `.xpk`, not an `.ipa`.

Build tooling should:

- compile source to native binaries
- transform assets into Expose package objects
- generate an Expose package manifest
- generate an Expose capability manifest
- preserve enough source-compatible metadata to keep developer workflows sane

#### 6.2 Info.plist and asset catalogs

Expose should accept selected iOS-style metadata as **build inputs**, not as runtime law.

Examples:

- bundle identifiers can map into Expose application IDs
- usage-description strings can seed capability rationale text
- URL scheme declarations can seed app routing metadata
- asset catalogs can be transformed into Expose package assets

The authoritative runtime contract remains the Expose package and capability manifests defined by LLP 0009.

#### 6.3 Permissions and entitlements

Apple-style permissions and entitlements must map into Expose's capability system rather than being carried across unchanged.

The rules should be explicit:

- the **Expose capability manifest is authoritative**
- iOS metadata is only an input to manifest generation and validation
- usage-description strings provide rationale text; they do **not** by themselves grant authority
- the compatibility build must emit a concrete, reviewable Expose capability manifest
- if the build cannot determine a safe mapping, it must fail and require an explicit developer choice

The compatibility tool should prefer the **narrowest Expose authority model that preserves app behavior**.

Examples:

- camera usage description -> declared `camera` capability with prompt rationale
- microphone usage description -> declared `microphone` capability with prompt rationale
- photo-library access -> picker-first access by default, broad access only if explicitly declared
- background audio / VoIP modes -> Expose regulated background modes

More specifically:

- APIs that use Expose-owned pickers or chooser flows map to **brokered object access**, not broad library/database capabilities
- durable reuse of picked photos, contacts, or files across launches maps to **durable brokered access** and must be declared as such
- APIs that enumerate or directly browse the full photo library, contacts database, or similar global stores map to **broad direct-access capabilities**
- iOS background modes map only to Expose's allowlisted regulated background modes; unsupported modes are build errors, not silent no-ops
- Apple entitlements are handled by an explicit allowlist:
  - recognized entitlements map to Expose capability or routing metadata where a real equivalent exists
  - unknown, private, or Apple-service-specific entitlements are build errors

Apple private entitlements, privileged Apple-only roles, or unsupported authority models should fail validation at build time.

### 7. Developer workflow

Expose should make this feel like adding an Expose source-port target to an existing iOS repo, not like reverse engineering. LLP 0119 owns the detailed developer workflow; this RFC owns the runtime and SDK contract.

SwiftPM-only success is **not** sufficient evidence that this RFC is valuable. Most meaningful UIKit / Objective-C apps will come from Xcode-managed projects, mixed-language builds, and Apple-centric metadata.

The canonical workflow is:

1. run `expose ios doctor` in a developer-owned source repo
2. import project metadata into `.expose/ios/`
3. compile for the Expose target
4. classify build failures into structured compatibility errors
5. apply reviewable fixes or migration recipes where appropriate
6. compare behavior against the original iOS app when tests/traces are available
7. generate a signed `.xpk`
8. run the app as a normal Expose package

Later workflow improvements may include:

- broader Xcode project and asset import coverage
- generating fix-it style porting advice and patch queues
- source-port CI checks
- Mac-assisted neutral export for Xcode metadata
- compatibility test fixtures for common UIKit behaviors
- automated conversion of common metadata and asset formats

The workflow should encourage **small, explicit source adaptations** where needed. "Compiles with a few `#if os(Expose)` branches" is an acceptable success case.

The conditional compilation flag for Expose is **`os(Expose)`**. This should be registered with the Swift toolchain as a recognized platform identifier. Porting guides should use this consistently so that the ecosystem converges on a single conditional compilation pattern rather than ad-hoc workarounds.

Every milestone after the initial toolchain spike should be validated against at least one **real Xcode-origin project**, not only synthetic compatibility demos.

### 8. Compatibility versioning and maintenance

UIKitCompat targets a **fixed baseline of iOS UIKit APIs, approximately iOS 16**, as its compatibility reference. This means:

- the compatibility layer aims to support APIs that existed as of iOS 16
- APIs introduced in iOS 17+ are not compatibility targets unless they unlock significant porting value
- Apple's annual SDK additions do not create an obligation to update UIKitCompat

This baseline may be revised upward via a future RFC if the ecosystem shifts enough to warrant it. The goal is a stable target that developers can port against, not a moving target that chases Apple's release cycle.

Maintenance effort should focus on:

- fixing bugs in supported APIs
- improving performance and compositor integration
- expanding the supported API surface only when driven by real porting needs

### 9. Testing and validation strategy

The compatibility layer must be validated against real apps, not just unit tests of individual API surfaces.

Reference apps should be drawn from the kinds of projects developers actually have, not only from synthetic SwiftPM demos.

#### 9.1 Compatibility test suite

Expose should maintain a structured test suite that covers:

- API-level tests: each supported UIKit/Foundation class has tests verifying its behavior matches the documented compatibility contract
- layout tests: Auto Layout scenarios drawn from common app patterns
- lifecycle tests: app launch, backgrounding, termination, and state restoration sequences
- rendering tests: snapshot-based tests comparing UIKitCompat output against expected visual results

#### 9.2 Reference app set

Expose should define and maintain a set of **benchmark reference apps** that the compatibility layer is tested against. These should include:

- at least two open source UIKit apps of moderate complexity (e.g., a reader app, a forms/settings app)
- at least one Foundation-heavy non-UI library or tool
- at least one app that exercises navigation, scroll views, and common controls together
- at least one imported Xcode-origin project, preferably with mixed Swift / Objective-C code

The reference app set should be documented and version-pinned. Each phase exit criterion should include "reference apps at the appropriate level build and run correctly."

#### 9.3 Compatibility audit tooling

The build toolchain should include an audit mode that reports:

- which APIs the app uses
- which of those are supported, partially supported, or unsupported
- suggested adaptations for unsupported APIs

This audit should be runnable before any code changes, so developers can assess porting effort up front.

### 10. Relationship to Android compatibility

Android binary compatibility is not a current project goal but remains a possible future consideration. The iOS source compatibility layer and any future Android binary compatibility layer would be architecturally distinct — one compiles source to native binaries, the other would run guest APKs. If Android compatibility is pursued in the future, the two layers could share infrastructure in several areas:

- **Capability mapping:** both layers would need to translate guest permission models into Expose's capability broker. The mapping logic and capability manifest generation could share a common framework where practical.
- **Compositor integration:** both layers would need to integrate with Expose's compositor for window management, transitions, and system gestures.
- **Packaging tooling:** both would produce `.xpk` packages. Package manifest generation, signing, and validation tooling could be shared.
- **Platform adapters:** notification routing, URL handling, and background mode regulation would have similar shapes in both layers. Where possible, common Expose-side service interfaces could be used rather than duplicating adapter logic.

The iOS source compatibility layer should be designed and built independently, but its Expose-side infrastructure (capability mapping, packaging, platform adapters) should be general enough to be reusable if Android compatibility is pursued later.

### 11. Platform focus guardrails

The iOS compatibility layer must not absorb attention that should go to Expose's primary Expo and native SDK paths. Concrete guardrails:

- **Staffing constraint:** iOS compatibility work should not exceed 20% of total SDK engineering effort. If it approaches this threshold, scope should be cut rather than expanding the team.
- **Blocking rule:** UIKitCompat work is paused if it blocks or delays milestones on the native Expose SDK or Expo/Exact integration path.
- **Scope gate:** adding a new framework bridge (beyond Foundation, UIKit, and the platform adapters defined in this RFC) requires a separate RFC with its own justification and cost analysis.
- **Success metric:** the compatibility layer is succeeding if it makes 3–5 selected real apps portable with modest effort. It is failing if it becomes an open-ended reimplementation project with no clear stopping point.

These guardrails should be reviewed quarterly and adjusted based on actual resource consumption and porting results.

### 12. Non-goals

This RFC does **not** propose:

- running iOS binaries or IPAs
- implementing an iOS guest OS
- shipping Apple frameworks
- supporting private APIs
- full WebKit compatibility
- full Metal compatibility
- SwiftUI compatibility in the initial design
- Interface Builder, nib, or storyboard parity as a launch requirement
- reproducing iCloud, APNs, Game Center, StoreKit, HealthKit, HomeKit, or similar Apple service ecosystems

Some of these may deserve targeted future RFCs. None should be assumed by this document.

## Alternatives considered

### 1. Do nothing beyond native Swift support

This is the simplest path. Expose would support Swift as a language but provide only Expose-native APIs.

Rejected because it gives up too much of the porting leverage. A developer with an existing UIKit app still faces a rewrite, which eliminates much of the value of being "friendly to iOS developers."

### 2. Full UIKit / Apple framework reimplementation as a primary app model

This would make Expose effectively an iOS-clone runtime on Linux.

Rejected because it would distort the platform. Expose is Exact-first and
native-first; Expo/React Native is separately optional. A compatibility layer
should help bring apps over, not become the main design center of the OS.

### 3. Full binary compatibility for iOS apps

This would mean loading iOS binaries directly, or running them inside some iOS-like guest environment.

Rejected because it is not technically realistic within Expose's architecture and would depend on large amounts of Apple-controlled behavior and proprietary framework semantics. Even if parts of it were technically possible, it would be a much larger and riskier project than Expose should take on.

### 4. Web-based porting only

A pure web or React Native migration path is attractive for many apps and should remain a major strategy.

Rejected as the only answer because it does not help teams with meaningful existing Swift / Objective-C investments, especially internal tools or apps with years of UIKit structure and non-trivial shared logic.

## Implementation plan

**Planning note.** Phases 0-2 are the portability foundation the main product plan assumes. Phases 3-5 are follow-on compatibility expansion and should proceed only once core phone fundamentals are stable and the guardrails in section 11 are still being met.

### Phase 0: Feasibility spike

- get Swift building a native Expose-targeted "hello world" app
- get Objective-C and Swift interop working in one process
- validate a portable Objective-C runtime choice
- validate Foundation and dispatch support on the intended Expose target environment
- package a Foundation-only app as `.xpk`
- prove that compatibility packaging can emit a valid Expose package manifest and capability manifest

Exit criterion: a small Foundation-heavy app or utility builds and runs as an ordinary Expose package.

### Phase 1: Package and capability contract

- harden the toolchain and packaging flow
- define compatibility auditing for unsupported APIs, entitlements, and framework gaps
- define deterministic metadata-to-capability translation rules
- emit a reviewable Expose capability manifest from compatibility inputs
- validate at least one runtime permission flow and one picker-first flow end to end
- ingest enough metadata from a real Xcode-origin project to prove the workflow is not SwiftPM-only

Exit criterion: a real Xcode-origin project can be built into an `.xpk` with a correct signed package manifest and a correct, reviewable Expose capability manifest.

### Phase 2: Foundation portability

- document supported language/runtime features
- port one or two real non-UI or minimal-UI apps, including at least one Xcode-origin project
- harden shared-library, asset, and bundle-loading behavior
- validate that common shared app logic ports with modest changes

Exit criterion: shared app logic and at least one real Foundation-heavy Xcode-origin app compile with modest changes.

### Phase 3: Minimal UIKitCompat and lifecycle contract

- implement app lifecycle shims
- implement view / controller hierarchy
- implement common controls, text input, scroll views, and navigation
- implement URL opening, notification hooks, and core permission/capability broker integration needed for ordinary apps
- wire the layer model into the compatibility renderer on the secondary non-Expo UI path
- port a simple UIKit-style Xcode-origin app end to end

Exit criterion: a simple forms/settings/document-style Xcode-origin app is usable on device with correct lifecycle and permission behavior.

### Phase 4: Platform adapters and performance integration

- expand capability mappings and background-mode validation
- improve asset, plist, entitlement, and manifest translation
- ensure compositor-owned gestures and transitions still work cleanly
- benchmark startup, scroll performance, animation smoothness, and input latency
- validate developer ergonomics on at least one medium-complexity app
- decide which app classes are "good enough to support" versus "not worth it"

Exit criterion: a medium-complexity app can be ported without inventing private compatibility hacks, and compatibility apps meet an explicit performance bar without distorting Expose's compositor architecture.

### Phase 5: Targeted advanced adapters

- evaluate whether specific higher-level frameworks are worth bridging
- only add adapters that unlock real apps with reasonable implementation cost
- write follow-on RFCs for any major subsystem bridge such as web view, camera, or media capture

## Open questions

1. **Objective-C runtime fork scope.** `libobjc2` is the chosen starting point (section 3.2), but does Expose need a maintained fork to guarantee specific ARC or block semantics that compatibility apps depend on, or is upstream sufficient with targeted patches?

2. **Swift concurrency support.** Can Expose support modern Swift concurrency (structured concurrency, actors, async/await) well enough that recent apps port cleanly, or do we need compatibility caveats in the first release?

3. **Storyboard and nib support.** Are they worth supporting at all, or should Expose explicitly require code-defined UI for compatibility ports? Most modern UIKit apps use programmatic layout, but some older codebases still rely on Interface Builder artifacts.

4. **Renderer boundary.** What is the narrowest compatibility-renderer surface contract that keeps `UIKitCompat` clearly on the secondary non-Expo path while still delivering acceptable performance?

5. **Web view strategy.** Is a compatibility `WKWebView`-style adapter important enough to prioritize, and what underlying engine would it use? Many iOS apps embed web views for content display, authentication flows, or hybrid UI.
