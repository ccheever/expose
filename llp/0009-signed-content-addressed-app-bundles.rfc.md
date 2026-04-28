# LLP 0009: Signed Content-Addressed App Bundles

**Type:** RFC
**Status:** Draft
**Systems:** Distribution, Security, Runtime, SDK
**Author:** Charlie Cheever / Codex
**Date:** 2026-04-08
**Revised:** 2026-04-28
**Related:** LLP 0002, LLP 0004, LLP 0119

## Summary

This RFC proposes Expose's application package format: **signed, content-addressed app bundles** that can be installed from a file or a URL, cached locally, updated atomically, and inspected before execution.

The model is intentionally hybrid:

- **OCI-like** in that packages are built from immutable addressed objects
- **Nix-like** in that the local store is content-addressed and deduplicated
- **PWA-like** in that a URL is a first-class transport and update source

The key rule is: **a URL is transport, not trust**. Trust comes from signatures, explicit capabilities, and the local install record, not from where a package was fetched.

## Motivation

Expose wants open distribution without collapsing into opaque side-loading. The current architectural direction already wants all of these at once:

- install from anywhere
- clear security boundaries
- OTA-style updates
- web-like instant loading
- strong app identity
- user-visible capabilities

Those goals are hard to reconcile if the package model is an afterthought. APK-style monoliths are simple, but they do not naturally support content-addressed caching, transport-agnostic trust, or lazy fetching. Web apps are easy to load from URLs, but the trust and capability models are too loose for a native-first mobile OS.

Expose should instead make packaging part of the platform's identity. The package format should make the following things true:

- apps are inspectable before execution
- installs are reproducible
- updates are atomic and rollback-friendly
- the same package can be installed from disk or over the network
- capabilities are declared as part of the package contract
- cached content is shared across app versions when bytes are identical

## Design

### Package identity

Each app has two distinct identifiers:

1. **Application ID**
A stable reverse-DNS-style identifier such as `dev.example.notes`.

2. **Signing identity**
One or more public keys authorized to sign releases for that application ID.

The application ID names the app. The signing key proves who is allowed to publish it.

The OS install record binds these together. A package that claims to be `dev.example.notes` but is signed by an unknown key is either a new app asking for trust or an attempted impersonation.

### Object model

The package format is built from immutable objects addressed by cryptographic digest.

Object types:

- **blob**
Opaque content bytes: JS bundles, ELF binaries, assets, icons, fonts, native modules, manifests

- **tree**
A mapping from paths to object digests and metadata

- **package manifest**
The root metadata object for an installable app version

- **capability manifest**
The declared capability contract for the app version

- **assistant action manifest**
Optional declared assistant-invokable actions and state queries for the app version

- **signature envelope**
Detached signatures over the package manifest digest

The package manifest is the root object a user installs. It points to everything else by digest.

### Local store

Expose maintains a local content-addressed store for package objects.

Conceptually:

- objects are immutable
- identical bytes are stored once
- installed app versions point at store objects by digest
- writable app data lives elsewhere, in the app sandbox

This gives Expose:

- deduplication across versions and apps
- safe rollback to previous versions
- safe lazy fetching
- reproducible installation state

Apps do not mutate their own package contents. Updating an app means installing a new manifest that points at a new immutable object graph.

### Transport model

Apps can be installed in two ways:

1. **From file**
A local bundle file containing the package manifest, signature envelope, and optionally embedded blobs.

2. **From URL**
A remote package manifest URL or app URL that resolves to a signed package manifest plus fetchable blobs.

The same package identity and trust model applies in both cases. A URL is just where Expose obtains bytes.

### Bundle format

Expose should define a portable bundle file format, tentatively `.xpk`, as a convenient transport envelope for offline sharing.

An `.xpk` file contains:

- package manifest
- capability manifest
- optional assistant action manifest
- signature envelope
- enough referenced blobs to install offline, or a declaration that some blobs remain remote

The envelope is for transport convenience only. Once installed, its contents are unpacked into the content-addressed store and treated exactly like URL-fetched objects.

### Package manifest

The package manifest declares:

- application ID
- display name
- version string
- build/revision identifier
- target runtime requirements
- entrypoints
- icon and metadata digests
- referenced object digests
- capability manifest digest
- optional assistant action manifest digest
- optional compatibility profile requirements
- optional source-port provenance digest
- optional update channel metadata

It should be intentionally small and inspectable.

### Compatibility and source-port metadata

Some apps are built through compatibility profiles rather than a single greenfield native SDK path. For example, an iOS-origin source port from LLP 0119 may require `ios-foundation-compat`, `ios-uikit-basic`, specific adapter packs, and a locked migration recipe set.

The package manifest should therefore support optional compatibility metadata:

- compatibility profile ID and semantic version
- compatibility runtime-pack digest
- adapter pack IDs and digests
- toolchain identity and target triple
- source-port import/audit report digest
- recipe lock digest
- minimum Expose OS version
- whether the profile is stable, preview, or experimental

This metadata is descriptive and enforceable. The package manager can reject an install if required runtime packs or adapters are unavailable, and the Directory can display source-port provenance without implying that Expose runs Apple binaries.

### Capability manifest

Every installable app version includes a capability manifest.

It declares:

- static capabilities requested by the app
- rationale strings for user-visible capabilities
- execution class
- data access classes
- background behavior declarations
- device feature access declarations

Examples:

- camera
- microphone
- selected-photos access that remains reusable across launches
- network client
- background refresh
- push receipt handling
- local file import/export with durable bookmarks or reusable handles
- bluetooth access

The capability manifest is signed as part of the app version. An update that broadens requested capabilities is a visible contract change and must trigger renewed user consent.

One-shot broker-owned flows do not need to appear here. For example, invoking a system photo picker, contact picker, import panel, export panel, or share sheet for a transient user-mediated handoff does not by itself require manifest declaration. Durable or reusable brokered access does.

### Assistant action manifest

Apps may also include a signed **assistant action manifest** declaring the actions and state queries they expose to the system assistant, as defined in LLP 0024.

This is separate from the capability manifest:

- the capability manifest says what powers the app may request
- the assistant action manifest says what assistant-visible tasks the app offers

The assistant action manifest should also carry the metadata needed to reason about those tasks:

- required capability families and privileged roles
- touched read/write domains
- sensitivity and disclosure classes
- retention/caching policy for assistant-side storage
- whether execution is direct, prepare/commit, or visible handoff only
- whether background execution is allowed or visible foreground presence is required

Because the assistant action manifest is digest-pinned from the package manifest, updates that add or materially broaden high-risk assistant actions are visible contract changes rather than hidden runtime behavior.

An update that materially broadens the assistant action manifest must trigger renewed review before the broadened assistant-visible behavior becomes effective. Visibility in update UI is not enough on its own; the broader contract must not silently activate.

### Install flow

Install flow should be explicit and inspectable:

1. Fetch or open the package manifest
2. Verify signatures
3. Resolve application ID and signer identity
4. Display requested capabilities, execution model, any high-risk assistant action categories, any newly declared sensitive assistant read domains, and any material assistant-contract changes in disclosure, caching/retention, execution/handoff mode, or foreground/background execution visibility
5. Fetch any missing blobs into the local store
6. Create or update the install record atomically
7. Launch only after the install record commits

If network fetching is interrupted, partially fetched blobs may remain cached, but no half-installed app version becomes active.

### Update model

Updates are new signed package manifests.

An app may have:

- a pinned exact manifest digest
- a signed update channel such as `stable` or `beta`
- a user-approved update source URL

Channels themselves should be signed and point to package manifest digests, not mutable unauthenticated files. This keeps the update model content-addressed and rollback-friendly.

### URL-first loading

Expose wants a web-like model where an app can be loaded from a URL on first use. This RFC supports that, but only within the package model above.

Rules:

- no unsigned code execution just because it came from a URL
- first launch from URL still resolves to a signed package manifest
- capability review happens before privileged execution
- fetched content is cached in the store
- subsequent launches may be offline if required objects are present

This gives Expose the "apps from links" experience without adopting the web's trust model.

### Runtime model

The package format should support multiple app payload types:

- Expo / Hermes app bundles
- native binaries
- hybrid apps with JS plus native modules

The format does not care whether the payload is JS or native code. It cares that the payload is addressed, signed, declared, and sandboxed.

### Security properties

This model gives Expose several strong defaults:

- immutable installed code
- explicit capability contracts
- atomic updates
- rollback support
- transport-independent trust
- easy forensic inspection of what was installed and signed

It also helps align open distribution with user comprehension. Users can ask:

- who signed this?
- what does it want?
- where did it come from?
- what changed in this update?

Those should be first-class OS questions.

## Alternatives considered

### APK-style monolithic packages

Rejected as the primary model. They are workable, but they do not naturally provide a shared content-addressed store or URL-first installation semantics.

### Mandatory app store distribution

Rejected. It conflicts with Expose's "your device, your rules" philosophy.

### PWA / web-origin trust model

Rejected for native apps. The convenience is appealing, but origin-based trust and web permission semantics are the wrong foundation for a native-first OS.

### Raw OCI images

Rejected as-is. OCI is directionally useful but too container-centric and too awkward as a user-facing mobile app format.

## Implementation plan

### Phase 1: Spec and installer core

- Define the package manifest and capability manifest schemas
- Define signature envelope format
- Implement local content-addressed store
- Implement install records and atomic activation

### Phase 2: File and URL installs

- Implement `.xpk` transport envelope
- Implement package install from disk
- Implement manifest-first install from URL
- Surface signer identity and capability review in the install UI

### Phase 3: Updates and rollback

- Signed update channels
- Atomic app updates
- Rollback to previous manifests
- Capability-diff review on update

### Phase 4: Ecosystem integration

- Packaging tools for Expo and native apps
- App directory support
- Caching, prefetching, and optional delta transport

## Open questions

1. What is the right signing key lifecycle for individual developers, teams, and rotated keys without making identity unusably complicated?

2. Should the store address whole-file blobs only, or use chunked addressing to improve large-asset deduplication and delta fetches?

3. How should Expose handle app transfers where a project changes maintainers and therefore changes signing keys?

4. What runtime ABI metadata needs to be embedded so native modules can be verified as compatible before launch?

5. Should Expose support a lightweight "run once from URL" mode, or should every execution path always create a normal install record first?
