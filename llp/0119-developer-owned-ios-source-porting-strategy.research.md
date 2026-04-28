# LLP 0119: Developer-Owned iOS Source Porting Strategy

**Type:** Research
**Status:** Draft
**Systems:** SDK, Runtime, Compatibility, Distribution, Security, Developer Experience
**Author:** Charlie Cheever / Codex
**Date:** 2026-04-28
**Revised:** 2026-04-28
**Related:** LLP 0002, LLP 0009, LLP 0020, LLP 0021, LLP 0024, LLP 0058, LLP 0061, LLP 0073, LLP 0075, LLP 0076, LLP 0083, LLP 0089, LLP 0090, LLP 0101, LLP 0104

## Summary

This research note reframes maximal iOS compatibility around the strongest plausible path:

> If a developer owns the source code to an iOS app, Expose should feel like an additional build target, test lane, and packaging destination for that repo.

The core product is not an IPA runner. It is a source-porting workflow:

```text
iOS source repo
-> expose ios doctor
-> expose ios import
-> expose ios build
-> expose ios fix / recipe apply
-> expose ios test --compare-ios
-> expose package
-> signed .xpk
```

This shifts the compatibility problem from "emulate Apple's platform well enough to run arbitrary binaries" to "make the cheapest possible path from an existing iOS codebase to a native Expose package."

The practical bet:

- developers can make small, reviewable source changes
- build failures can become structured migration tasks
- project metadata can be translated into Expose package and capability manifests
- reusable migration recipes can compound across apps
- popular iOS libraries can be ported once and unlock many apps
- behavioral comparison against the original iOS app can catch regressions without cloning iOS exactly

LLP 0061 remains the normative design for the compatibility runtime and SDK. This document focuses on the developer experience and surrounding machinery that make source compatibility valuable.

## Motivation

Source ownership changes everything.

An arbitrary `.ipa` asks Expose to reproduce an Apple-controlled binary, ABI, framework, entitlement, signing, DRM, and service environment. A developer-owned source repo asks a much better question: how much of this app can be rebuilt against Expose with targeted adaptation?

That path is more plausible because the developer can:

- compile against Expose headers/modules instead of Apple binaries
- add `#if os(Expose)` conditionals where needed
- replace unsupported APIs intentionally
- accept capability-manifest changes
- run tests on both iOS and Expose
- keep the Expose port as a small patch stack over the main app
- ship a normal signed `.xpk` under Expose's package and trust model

The developer-facing promise should therefore be:

> Bring your iOS project. Expose will tell you what works, what needs adaptation, and give you a buildable path to a native Expose app.

That is materially different from:

> Bring any IPA. Expose will run it.

The first is a credible developer platform. The second is not.

## Baseline From LLP 0061

LLP 0061 defines source compatibility:

- Swift and Objective-C compile for Expose as native binaries
- Foundation, Dispatch, Objective-C runtime support, and UIKitCompat provide familiar APIs
- compatibility apps package as `.xpk`, not `.ipa`
- iOS metadata maps into Expose package and capability manifests
- unsupported APIs fail during build or audit
- private APIs, Apple frameworks, full Metal, Apple services, and arbitrary IPA execution are out of scope

This document does not relax those constraints. It adds a source-first developer workflow around them.

## Core Principle

Expose should optimize for **developer-owned source portability**, not **consumer-owned binary execution**.

Consequences:

- Xcode projects, SwiftPM packages, CocoaPods layouts, build settings, assets, entitlements, and test targets matter more than IPA loading.
- Compiler diagnostics are a primary compatibility interface.
- The best compatibility audit is often a real build attempt plus structured classification of every failure.
- The system should produce reviewable patches, not magical runtime behavior.
- CI integration matters as much as local CLI ergonomics.
- Artifact analysis is useful only when it helps source owners port and validate their own apps.

## Golden Developer Workflow

The target workflow should be command-line first, with IDE and CI integrations layered on top.

```bash
cd MyIOSApp

expose ios doctor
expose ios import --scheme MyApp
expose ios build
expose ios fix --interactive
expose ios test --compare-ios
expose package --sign
```

### `expose ios doctor`

`doctor` answers: "What kind of iOS app is this, and how far is it from an Expose build?"

It should inspect:

- `.xcodeproj` / `.xcworkspace`
- schemes, targets, build configurations, and build settings
- SwiftPM, CocoaPods, Carthage, and vendored dependency layout
- Swift, Objective-C, Objective-C++, C, and C++ source presence
- Info.plist values
- entitlements
- privacy usage descriptions
- asset catalogs, storyboards, nibs, localization bundles, fonts
- app extensions, widgets, notification extensions, test targets
- linked frameworks and embedded binary frameworks
- generated source phases and build scripts

Output:

- likely compatibility profile
- required Expose SDK/runtime packs
- build blockers
- unsupported framework families
- candidate capability mappings
- auxiliary target treatment
- estimated source-change effort
- whether Mac-assisted export is required

### `expose ios import`

`import` creates the Expose-side project metadata.

Outputs should live under a clear directory such as `.expose/ios/`:

```text
.expose/ios/
  expose-ios-project.json
  expose-package.manifest.json
  expose-capabilities.draft.json
  target-map.json
  asset-conversion.json
  extension-plan.json
  recipes.lock
```

The import step should be deterministic and reviewable. Generated files should be small enough to understand in code review.

### `expose ios build`

`build` compiles the app for Expose using the compatibility SDK.

The build should classify failures into structured categories:

- unsupported Apple framework (public)
- private Apple framework link (audit failure: private-framework class)
- supported framework, missing API
- private API call against a public framework (audit failure: private-API class) — distinct from the previous because it requires symbol/selector analysis rather than load-command inspection
- API intentionally unavailable for security/policy reasons
- capability manifest missing or too broad
- dependency unavailable on Expose
- binary-only dependency
- resource conversion failure
- extension target unsupported
- compiler/toolchain issue
- likely UIKitCompat bug

The key developer experience is that failure is actionable. A raw compiler error should be wrapped with a compatibility explanation where possible.

### `expose ios fix`

`fix` applies only reviewable changes.

Safe mechanical fix-its:

- add `#if os(Expose)` guards
- add or update Expose compatibility imports
- add generated package/capability manifest entries
- convert safe resources and localization bundles
- disable unsupported optional auxiliary targets in the Expose build

Behavior-changing migrations require explicit approval:

- StoreKit to Expose IAP
- APNs to Expose push
- photo-library enumeration to picker-first access
- CloudKit/iCloud to app-owned sync or unsupported state
- `WKWebView` storage/process changes
- background mode changes

The tool should maintain a patch queue rather than permanently hiding generated edits.

### `expose ios test --compare-ios`

`test --compare-ios` runs the original iOS app and the Expose port through comparable smoke tests, XCTest/UI tests where available, or generated navigation/permission flows.

The goal is not pixel-perfect visual parity. The goal is to catch:

- missing screens
- broken navigation
- layout collapse
- wrong permission prompts
- accidental broad data access
- lost background behavior
- broken authentication or web flows
- startup and lifecycle regressions

### `expose package`

The final artifact is a normal signed `.xpk` package:

- Expose application ID
- Expose signing identity
- package manifest
- capability manifest
- compatibility profile requirements
- adapter/runtime pack requirements
- optional assistant action manifest

The iOS bundle ID may seed the Expose application ID, but ownership follows LLP 0020 and LLP 0009. Apple signing identity, provisioning profiles, and App Store status are inputs to import only; they are not authority on Expose.

## Source Tree Contract

Expose should encourage a clean source-tree convention.

Suggested layout:

```text
MyApp/
  MyApp.xcworkspace
  Sources/
  Tests/
  .expose/
    ios/
      expose-ios-project.json
      expose-package.manifest.json
      expose-capabilities.draft.json
      recipes.lock
      patches/
      traces/
```

The `.expose/ios/` directory is the Expose port state. It should be safe to commit.

Guidelines:

- generated state is deterministic
- source patches are explicit
- capability changes are visible in review
- recipes are locked by digest and version
- test traces are private by default
- binary artifacts are not committed

The best port is a small source delta over the original iOS app, not a forked app.

## Mac-Assisted Neutral Export

Some project facts are easiest or only safe to discover on the developer's Mac, where Xcode, installed SDKs, code generators, and signing state already live.

Expose should provide a Mac-side exporter:

```bash
expose ios export --scheme MyApp --output .expose/ios/export.json
```

The exporter may invoke local Xcode tooling to read:

- schemes and target graph
- resolved build settings
- generated source locations
- asset catalog structure
- dependency resolution
- local test plan metadata

The export must not copy:

- Apple SDK headers
- Apple system frameworks
- signing private keys
- provisioning secrets
- source code unless the developer explicitly opts into cloud build

The neutral export lets Expose build/import tooling work without redistributing Apple tooling or requiring cloud access to the developer's repo.

## Build Target Strategy

Expose should aim to feel like a platform target, but the first implementation can be CLI-driven.

Possible stages:

1. **External CLI target:** `expose ios build` builds outside Xcode using exported project metadata.
2. **Xcode run script integration:** Xcode can invoke the Expose build for local validation.
3. **SwiftPM plugin / command plugin:** package-oriented projects get first-class commands.
4. **CI action:** GitHub Actions or other CI can run Expose port checks on every PR.
5. **Future IDE integration:** Xcode destination-like integration is desirable but not required for early success.

The source compatibility flag remains `os(Expose)` from LLP 0061. The toolchain should also expose a stable target triple and SDK identity once those are defined.

## Compiler-Driven Compatibility

Expose should treat compiler and linker failures as structured product data.

Every failed build should produce:

- a normalized error code
- source location
- API or framework family
- capability implication if any
- known recipe if one exists
- whether the failure is app-specific, dependency-specific, or platform-missing
- whether this should become an Expose SDK bug

Example:

```text
EXPOSE-IOS-API-0421
Framework: Photos
Symbol: PHPhotoLibrary.authorizationStatus(for:)
Status: supported via picker-first migration, not direct library enumeration
Recipe: recipe.photo-library-to-picker-first@0.4.1
Manifest impact: selected-photos durable brokered access if reuse is needed
```

This turns "compatibility" from a vague score into a backlog generator.

## Patch Queue Model

Expose should avoid creating an unmaintainable fork of every iOS app.

Porting changes should be represented as a patch queue:

```text
.expose/ios/patches/
  0001-add-os-expose-conditionals.patch
  0002-map-notifications-to-expose.patch
  0003-replace-photo-library-enumeration.patch
```

The developer can either:

- apply patches permanently into the app repo
- keep them as an Expose-only patch stack
- upstream them to shared libraries
- reject them and make manual changes

Every generated patch should record:

- generator/tool version
- recipe digest
- behavior category: mechanical, semantic, risky
- manifest changes
- tests expected

## Porting Recipes

A migration recipe is a versioned, content-addressed transformation that helps adapt known iOS patterns to Expose.

Examples:

```text
recipe.apns-to-expose-push@0.2.0
recipe.photo-library-to-picker-first@0.4.1
recipe.storekit-to-expose-iap@1.2.0
recipe.wkwebview-basic-storage@0.1.0
```

Recipes should behave like software artifacts:

- signed by an author or organization
- content-addressed
- versioned with compatibility constraints
- scoped to API families, dependency versions, or app-genome patterns
- shipped with before/after examples
- shipped with tests or differential-trace expectations
- labeled as mechanical, semantic, or risky
- reviewable before application

Recipes are not trusted code by default. They are suggestions with provenance and tests. Directory review may consider recipes used during porting, but recipes never bypass package, capability, or safety review.

## Library-First Strategy

Many iOS apps share the same dependencies. Expose should port high-leverage libraries and SDKs before one-off app code where possible.

The compatibility corpus should identify:

- popular Swift packages used by many apps
- common CocoaPods/Carthage dependencies
- analytics, auth, networking, image loading, database, crash reporting, and payment SDKs
- binary-only dependencies that block many ports
- dependencies that can be replaced by Expose-native equivalents

Outcomes:

- upstream patches to open-source libraries
- Expose compatibility overlays
- replacement adapters
- recipes for common dependency migrations
- explicit unsupported lists for binary-only or policy-conflicting SDKs

This is one of the highest-leverage effects of source ownership: port a dependency once, unblock many apps.

## Per-App Mini SDK

For early ports, Expose can generate a per-app compatibility surface:

```text
.expose/ios/generated-compat/
  MissingUIKitShims.swift
  MissingFoundationShims.swift
  CapabilityAdapters.swift
```

This is a staging area, not the final platform. It lets Expose:

- unblock a partner app quickly
- see exactly which APIs are missing
- avoid pretending a shim is globally correct too early
- graduate proven shims into UIKitCompat/FoundationCompat later

Rules:

- per-app shims must be visible in source review
- shims cannot grant authority silently
- shims must carry tests before promotion into shared compatibility SDKs
- generated shims are app-owned code unless explicitly upstreamed

## App Twin Scaffold

When a project cannot build yet, `expose ios import` should still be able to generate an **app twin**: a skeletal Expose project that preserves the app's structure without claiming the port is complete.

An app twin may include:

- app identity and manifest skeleton
- capability manifest draft
- navigation skeleton
- placeholder screens named after discovered view controllers, SwiftUI views, storyboards, or routes
- converted icons, colors, localization shells, and safe assets
- extension-target stubs or omission records
- TODO markers tied to unsupported frameworks and recipes
- smoke tests for launch, navigation placeholders, and capability prompts

This is useful because it turns "unsupported" into a concrete work plan.

## Extension and Auxiliary Target Taxonomy

Real iOS apps often contain multiple executable targets. The importer should classify each target separately.

Possible outcomes:

- **main app:** candidate for Foundation/UIKit rebuild
- **share extension:** candidate for Expose share/action integration
- **widget/live activity:** candidate for Expose glanceable surface or unsupported
- **notification service/content extension:** candidate for notification adapter or unsupported
- **watch/tv/car targets:** unsupported unless a separate Expose surface exists
- **intent/shortcut extension:** candidate for assistant action manifest conversion
- **keyboard extension:** separate security review; likely unsupported initially
- **network/content blocker extension:** separate capability and browser-policy review
- **test target:** useful for differential validation, not packaged

The compatibility score should include target-level results. A main app that ports cleanly but has unsupported widgets should be labeled "main app portable, auxiliary targets require replacement or omission," not simply "unsupported."

## Differential Validation And iOS Flight Recorder

The strongest validation path uses the original iOS app as the behavioral reference.

Expose should support an **iOS flight recorder** that runs on a developer's Mac against Simulator or a developer-controlled device, then records semantic traces:

- app launch and termination events
- scene/lifecycle transitions
- view-controller or route transitions where observable
- accessibility tree snapshots
- layout bounds and scroll position summaries
- permission prompts and user-mediated picker flows
- selected network endpoint classes, not full payloads
- storage and keychain access classes, not secret values
- background-mode transitions

Expose then runs the rebuilt app and compares:

```text
iOS simulator/device run
-> semantic trace

Expose compatibility run
-> semantic trace

diff
-> expected divergences
-> regressions
-> missing adapter behavior
```

The goal is not pixel perfection. It is to catch meaningful behavioral regressions while respecting proprietary UI and user data.

Traces are developer-owned artifacts. They follow the same privacy and retention rules as audits.

### Developers Without iOS Access

Differential validation is a developer-controlled optional step. Many ports — especially open source app ports, third-party ports, and ports done by developers who left the iOS toolchain behind — will not have an active iOS Simulator or device on hand. The harness must not block a port simply because the developer cannot run iOS.

For those cases, Expose should support:

- **shared reference traces**: app maintainers willing to share traces under the same privacy rules as audits can publish them so downstream porters can diff against them
- **Expose-hosted CI on Mac hardware**, available as an opt-in service for differential runs against developer-supplied reference builds
- **a no-baseline mode** that runs only the Expose-side smoke tests and labels the result with a strictly weaker confidence than a baselined run

The result label should be different in each case so downstream consumers (CI gates, directory review) can tell whether a port had a real iOS baseline behind it.

## Source Port CI

Expose should become a CI lane.

Example PR comment:

```text
Expose iOS Port Check

Build: failed
Profile: ios-uikit-basic
New blockers: 2
  - AVAudioSession background mode requires adapter RFC
  - New use of PHPhotoLibrary direct enumeration requires recipe.photo-library-to-picker-first
Patch queue: still applies
Capability diff: broadens selected-photos to all-photos
```

This gives teams a way to keep the Expose port healthy as the iOS app evolves.

CI should support:

- build-only checks
- recipe drift checks
- capability manifest diffs
- adapter/profile compatibility checks
- trace comparison on scheduled builds
- `.xpk` packaging for release branches

## Build Service And Sealed Builds

Developers should not have to upload source to Expose cloud to use the platform.

Supported modes:

- **local-only:** all import, build, test, and package work runs on developer machines
- **CI-owned:** the developer runs Expose tools in their own CI
- **Expose cloud build:** optional convenience service with explicit source access
- **sealed partner build room:** optional high-trust environment for commercial partners where outputs are reports, patches, traces, and `.xpk` candidates, with strict access controls

The default should be local or developer-CI. Cloud is convenience, not a requirement.

## Compatibility Profiles

Expose should define named profiles so developers know what target they are building against:

- `ios-foundation-compat`: non-UI shared app logic
- `ios-uikit-basic`: lifecycle, views, controls, navigation, Auto Layout subset
- `ios-uikit-media`: selected media playback/capture adapters
- `ios-uikit-web`: selected web view adapter
- `ios-swiftui-subset`: future source-level SwiftUI subset, if adopted

Profile declaration needs to become a package contract before profiles are advertised as stable. A future LLP 0009 extension should define fields such as:

- compatibility profile ID
- profile semantic version
- profile runtime-pack digest
- minimum Expose OS version
- import/audit tool version and report digest
- required framework adapter set
- required capability mappings
- whether the profile is stable, preview, or experimental

This makes compatibility reproducible. An app should not silently change behavior because a global UIKitCompat or adapter pack changed underneath it.

### Conformance Tests

Several gates throughout this document depend on conformance tests: the Adapter Roadmap, Compatibility Profiles, and the phase exit criteria. Conformance test infrastructure is itself a prerequisite that this document does not specify in detail. The provisional shape:

- Conformance suites live under `tests/ios-compat/<profile>/` in the Expose source tree.
- Tests are authored against UIKitCompat or adapter headers and run on Expose hardware and CI.
- Each profile (`ios-foundation-compat`, `ios-uikit-basic`, etc.) has a named conformance suite. A profile becomes directory-visible only after its suite passes on at least one supported reference device.
- Adapter conformance tests are required before an adapter can advertise itself in a profile beyond `preview`.
- Suite versions are content-addressed and surface in the package profile declaration so a passing run can be tied to a specific suite version.

A separate LLP should formalize the conformance harness, suite versioning, result publication, and how conformance interacts with package profile declarations. Until that LLP exists, profile claims must be considered preview-only and the directory must not advertise them as stable.

## App Genome

Expose should explore an **app genome** model: a compact, privacy-preserving fingerprint of a source repo's compatibility shape.

An app genome is not a copy of source, assets, symbols, or proprietary behavior. It is a structured summary:

- framework and API-family usage
- entitlement and capability families
- UI architecture shape
- target graph
- dependency categories
- media, web, maps, commerce, auth, sync, and background-mode patterns
- adapter and recipe candidates
- observed blockers and confidence levels

The value is clustering. When a new app is imported, Expose can compare its genome to previously successful ports:

```text
This app resembles 12 prior successful source ports:
  - 7 used ios-uikit-basic
  - 5 required the wkwebview-basic adapter
  - 4 used recipe.storekit-to-expose-iap
Likely effort: medium
Most predictive blocker: CloudKit private database usage
```

Genome data must be opt-in, aggregated for public use, and impossible to reverse into a specific proprietary app.

## Adapter Heat Map And Portability Bounties

Expose should use source-port data to build an adapter heat map.

The heat map answers:

- which unsupported API families block the most source ports
- which blockers affect high-value app categories
- which adapters have the best apps-unblocked-per-engineering-week ratio
- which adapters create the most security, privacy, or policy risk
- which recipes or shims already reduce the need for a full adapter

Once the directory and developer ecosystem exist, Expose can attach portability bounties to high-leverage blockers:

- implement a framework adapter
- write conformance tests
- contribute a migration recipe
- port a reference app
- reduce a blocker from "unsupported" to "requires explicit migration"

Bounties should be tied to source-port outcomes, not subjective API importance.

## Framework Adapter Roadmap

Maximal source portability depends on framework adapters. The key is to adapt intent, not clone Apple services.

The table separates **priority** (when to start) from **ship gate** (what process is needed before the adapter can be advertised in a stable profile claim). Ship gate values are an enumerated set:

- **In LLP 0061** — adapter ships as part of the LLP 0061 source-compat layer
- **Conformance** — ships once adapter conformance tests pass; no new RFC needed
- **Adapter RFC** — requires a separate adapter RFC before shipping
- **Existing-LLP revision** — depends on a revision of an already-accepted LLP (e.g. LLP 0076)
- **Prohibited** — build/import failure; not shipped at any tier

| Apple-facing API family | Expose mapping | Priority | Ship gate |
|-------------------------|----------------|----------|-----------|
| Foundation, Dispatch | Expose Foundation/Dispatch compatibility | Required | In LLP 0061 |
| UIKit | UIKitCompat on secondary UI path | Required for UI ports | In LLP 0061 |
| CoreGraphics geometry/value types | Reimplemented compatibility types over Expose renderer | Required | In LLP 0061 |
| CoreAnimation subset | Layer tree, transactions, common animations | Required for UIKit | In LLP 0061 + Conformance |
| Photos pickers | Expose media picker and durable brokered handles | High | Conformance |
| UserNotifications | Expose notification service | High | Conformance |
| AVAudioSession / AVFoundation playback | Expose media/audio services | High (playback only) | Conformance for playback; Adapter RFC if capture or background modes are included |
| CoreLocation | Expose location capability and broker | High | Conformance for foreground; Adapter RFC for background |
| WKWebView | Expose web view adapter with explicit process, storage, cookie, auth, and privacy semantics | High | Adapter RFC |
| StoreKit | Expose IAP from LLP 0076, not Apple commerce | Phase-blocking for Phase 5 (see below) | Existing-LLP revision (LLP 0076) |
| AuthenticationServices | Expose account/auth provider adapters | Medium | Adapter RFC |
| Contacts/EventKit | Picker-first brokered access; broad access only by manifest | Medium | Conformance for picker; Adapter RFC for broad access |
| CoreBluetooth/NFC | Expose hardware capability adapters | Medium | Adapter RFC |
| MapKit | MapLibre/OSM-style adapter where behavior is acceptable | Medium | Adapter RFC |
| CloudKit/iCloud | No exact compatibility; migration recipes only | Low | No transparent adapter |
| HealthKit/HomeKit/CarPlay | Separate domain proposals only | Low | Separate RFCs per domain |
| Metal | No full compatibility; source migration to Vulkan/Skia/game engines | Low | No binary shader compatibility promise |
| Private frameworks | Prohibited | None | Prohibited (build/import failure: private-framework class) |
| Private APIs in public frameworks | Prohibited | None | Prohibited (build/import failure: private-API class) |

Adapters should have separate RFCs once they cross a meaningful subsystem boundary. The threshold is lower for `WKWebView`, AVFoundation, StoreKit, and maps because each can distort platform policy if handled casually.

## SwiftUI Source Compatibility

LLP 0061 correctly starts with UIKit. Source ownership makes SwiftUI more interesting, but still risky.

The likely viable approach is a source-level SwiftUI subset:

- support common declarative view syntax where it can lower into UIKitCompat or Expose-native primitives
- support state, bindings, environment values, navigation, lists, forms, sheets, and simple animations first
- reject or require adaptation for advanced layout, custom rendering, platform-specific modifiers, previews, and Apple-service integrations
- provide fix-it guidance for unsupported modifiers

Each SwiftUI profile must choose one rendering boundary:

- lower into Expose-native UI primitives, if those primitives exist and are the intended native path
- lower into UIKitCompat-backed primitives on the secondary compatibility UI path

The default early research assumption is UIKitCompat-backed lowering so SwiftUI inherits the existing secondary-path constraints from LLP 0061.

The single-rendering-boundary rule is enforced, not merely advised:

- `expose ios doctor` and `expose ios build` flag direct `import UIKit` (or other UIKitCompat imports) inside an app declaring the `ios-swiftui-subset` profile.
- UIKit may be reached only through a documented embed surface (for example, a `UIKitEmbed` shim view) whose contract is part of the profile.
- Apps that need free-form UIKit + SwiftUI mixing cannot ship on the SwiftUI subset profile; they must declare a different profile defined by a future RFC that names the scheduling, rendering, accessibility, and lifecycle contract.

This is restrictive on purpose: a profile that admits both lowering paths without a contract is a profile we cannot ship without surprising developers.

## Artifact Intelligence As Supporting Tool

Artifact analysis still has value, but it is no longer the center of this strategy.

Use cases:

- a developer has source plus a recent app archive and wants an import sanity check
- a team wants to compare what shipped to iOS with what Expose is building
- a partner wants to estimate porting effort before granting source access
- directory review wants to compare an `.xpk` with the developer's declared iOS-origin app

The analyzer should be local-first and rights-gated. It must not become a service for random downloaded IPAs.

Allowed inputs:

- source tree
- Xcode project export
- app archive owned by the developer
- unencrypted IPA owned by the developer
- build logs and test traces provided by the developer

Non-goals:

- FairPlay decryption
- DRM bypass
- copied Apple system framework analysis
- private entitlement authority
- App Store IPA execution

### Takedown And Revocation

If a rights-holder identifies content embedded in an analyzer report, app genome, or differential trace that the uploader did not own, Expose must:

- revoke the corresponding report or trace
- remove the contribution and any genome cluster traces derived from it
- retain only a content digest of revoked artifacts for revocation lookup, not the underlying material

A "rights to analyze" attestation that turns out to be wrong should be treated as a takedown trigger, not a defense. The local-first default reduces the surface for this, but the rule applies any time Expose-hosted services touched the artifact.

## Binary Compatibility Research Lane

Binary compatibility is not a product promise. It is at most a narrow lab for developer-owned, unencrypted binaries.

No Mach-O loader, dyld shim, or binary execution runtime should ship in developer or user builds until a follow-on RFC is accepted. That RFC must include:

- legal review of allowed inputs and distribution constraints
- a threat model for loading foreign binaries
- sandbox and syscall policy
- explicit resource cap and timebox
- success and shutdown criteria
- statement that binary support remains outside directory/listing claims unless separately approved

The expected outcome is that source rebuild remains the useful path.

## Security And Capability Rules

Maximal source portability must still obey Expose security.

Rules:

- Expose capability manifests are authoritative at install and runtime.
- iOS entitlements are inputs to translation, not authority.
- Unknown, private, or Apple-service-specific entitlements fail import or build.
- Apple usage-description strings may seed rationale text but never grant access.
- Picker-style iOS APIs should map to brokered object access by default.
- Durable reuse of picked data must be declared as durable brokered access.
- Full-library access maps to broad direct-access capabilities only with explicit manifest declaration.
- Background modes map only to Expose regulated background modes.
- StoreKit maps to Expose IAP only when product semantics are compatible.
- Push notification APIs map to Expose push/notification infrastructure, not APNs identity.

The compatibility layer should prefer a visible build failure over silent authority expansion.

## Distribution Model

iOS-origin apps that reach users should still be ordinary Expose packages:

- canonical artifact: `.xpk`
- identity: Expose application ID and signing identity
- trust: Expose package signatures, developer identity, and capability manifests
- distribution: directory, URL, file, or third-party directory under LLP 0009 and LLP 0083
- updates: Expose package updates, not Apple update channels

The Expose build should be reproducible from the source tree plus `.expose/ios/` state where possible.

## Product Language

Expose should avoid saying:

- "runs iOS apps"
- "upload any IPA"
- "bring your App Store IPA"
- "iOS compatible"
- "App Store apps work"

Better claims:

- "build your iOS source for Expose"
- "add Expose as a source-port target"
- "run an Expose port check in CI"
- "turn Xcode project metadata into Expose manifests"
- "rebuild Swift and Objective-C apps for Expose"
- "run selected UIKit-style apps through UIKitCompat"
- "convert iOS metadata into reviewable Expose capabilities"

## Measurements

Compatibility should be measured by developer outcomes, not API counts.

Useful metrics:

- time from source repo to first `expose ios doctor` report
- time from source repo to first Expose build attempt
- time from source repo to first successful `.xpk`
- number of generated patches
- number of manual patches
- lines of `#if os(Expose)` code
- source rebuild success rate by profile
- Xcode-origin import success rate
- SwiftPM/CocoaPods dependency resolution success rate
- top unsupported framework blockers by app count
- library ports that unlock multiple apps
- app-genome clusters with successful ports
- recipes applied successfully
- app twins generated and converted into working ports
- differential traces passing across iOS and Expose runs
- CI lanes passing on active source repos
- capability manifest diffs caught before release
- runtime crash rate for compatibility apps
- launch time, scroll latency, animation smoothness, and memory overhead by profile

The leading indicator is not "UIKit API coverage." It is "real source repos reaching a usable `.xpk` with bounded effort."

## Phased Plan

### Phase 0: Source Doctor

- build `expose ios doctor`
- parse Xcode projects/workspaces, SwiftPM, CocoaPods, Info.plist, entitlements, assets, and target graphs
- classify dependencies and auxiliary targets
- generate compatibility reports and app genomes

Exit criterion: real iOS repos receive accurate, actionable porting reports without uploading source.

### Phase 1: Import And Manifest Generation

- support Mac-assisted neutral export
- generate `.expose/ios/` state
- generate Expose package and capability manifest drafts
- generate extension plans and target maps
- generate app twin scaffolds when full import is blocked

Exit criterion: a real Xcode-origin project imports into a reviewable Expose port state.

### Phase 2: Build To First Failure

- wire Swift/Objective-C toolchains and LLP 0061 compatibility SDKs into `expose ios build`
- classify compiler/linker failures
- map failures to recipes, adapters, or SDK bugs
- support patch queue generation

Exit criterion: multiple real projects reach structured build failures that developers can act on.

### Phase 3: First Green Source Ports

- harden Foundation/Dispatch rebuilds
- support mixed Swift/Objective-C projects
- validate `.xpk` packaging
- run first differential traces

Exit criterion: at least one real Foundation-heavy iOS app builds and runs as a signed `.xpk`.

### Phase 4: UIKit Source Ports

- harden UIKitCompat lifecycle, views/controllers, controls, navigation, text input, scroll views, Auto Layout subset, and CoreAnimation subset
- port simple forms, reader, settings, and document apps
- run source-port CI checks

Exit criterion: simple UIKit apps are usable on device with correct lifecycle, layout, and capabilities.

### Phase 5: High-Leverage Dependencies And Adapters

- prioritize libraries and adapters by apps unblocked
- port common dependencies
- maintain adapter heat map
- seed portability bounties
- publish conformance tests before directory-visible profile claims

**StoreKit is a phase-blocking item for monetized consumer apps.** Phase 5 cannot honestly ship the "high-leverage adapters" milestone for that population until LLP 0076 commits to a compatible-flows set. The likely shape: a small named set of compatible flows (one-time purchase, simple auto-renewing subscription) ships as `Conformance`-gated under LLP 0076; everything else (family sharing, intro pricing, promotional offers, refund and restore semantics) surfaces as a build blocker with a recipe-based migration path and explicit user-facing copy guidance for behavior changes. Until LLP 0076 makes that decision, doctor/build reports must label StoreKit-heavy apps as "pending LLP 0076" rather than estimating effort.

Exit criterion: medium-complexity apps port without private per-app hacks.

### Phase 6: SwiftUI And Advanced Source Migration

- prototype a bounded SwiftUI subset
- expand recipe registry
- explore shim synthesis from differential traces
- decide whether SwiftUI subset profile is worth supporting

Exit criterion: a decision document either accepts a bounded SwiftUI subset or explicitly declines it.

### Phase 7: Binary Lab, If Still Worth It

- only after source-port workflow proves value
- require a separate accepted RFC
- test only developer-owned, unencrypted, legally usable binaries
- document exact blockers and whether binary work beats source rebuild for any class of app

Exit criterion: a research report decides whether binary execution has enough value to continue. The default expectation is that it remains non-product research.

## Non-Goals

This strategy does not propose:

- arbitrary App Store IPA execution
- cloud upload of third-party IPAs without explicit rights to analyze them
- FairPlay decryption or DRM bypass
- copied Apple system frameworks
- private API or private entitlement support
- exact iOS sandbox reproduction
- exact App Store, APNs, iCloud, CloudKit, Game Center, HealthKit, HomeKit, or CarPlay compatibility
- running iOS as a guest OS
- making UIKitCompat or SwiftUICompat the primary Expose app model

## Open Questions

1. **Xcode integration depth.** How far should Expose go toward IDE integration versus keeping the workflow CLI/CI first?

2. **Mac-assisted export.** What project facts can be exported without copying Apple SDK material or leaking proprietary source?

3. **Patch queue ownership.** Should generated patches live as committed files, generated overlays, or a separate branch/stack model?

4. **Recipe governance.** Who can publish migration recipes, how are they reviewed, and when can the directory trust a recipe-derived port? Registry design (publishing rules, signing, recipe-trust-vs-package-trust separation, abuse handling, revocation) is deferred to a future LLP. This document establishes only the demand and the artifact shape.

5. **Library strategy.** Which dependency categories should Expose port first: auth, networking, media, analytics, persistence, web, payments, or UI utilities?

6. **Web view engine.** Should `WKWebView` compatibility use an Expose browser engine process, a WebKit port, or a Chromium-derived embedding?

7. **StoreKit mapping.** How much of StoreKit can map cleanly onto LLP 0076 without misleading developers about Apple account, receipt, refund, and family-sharing semantics? This is now framed in Phase 5 as a phase-blocking item against an LLP 0076 revision, but the specific compatible-flows set is unresolved.

8. **SwiftUI subset.** Is a source-level SwiftUI subset worth the maintenance cost, or should SwiftUI apps be migrated through app-twin and recipe paths?

9. **Differential traces.** Which traces are useful enough to standardize without leaking proprietary UI, user data, or business logic?

10. **Binary lab value.** Is there any app class where Mach-O binary loading materially beats source rebuild, once legal and framework constraints are applied?
