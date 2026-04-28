# LLP 0020: App Trust, Developer Identity, and Device Attestation

**Type:** RFC
**Status:** Draft
**Systems:** Security, Distribution, Runtime
**Author:** Charlie Cheever / Codex
**Date:** 2026-04-08
**Revised:** 2026-04-28
**Related:** LLP 0002, LLP 0009, LLP 0012, LLP 0015, LLP 0016, LLP 0045, LLP 0119

## Summary

This RFC defines Expose's trust model for apps and devices. It separates three questions that other platforms often blur together:

1. **Package authenticity** — was this exact app version signed by an authorized signer for this app ID?
2. **Publisher identity** — who does that signer claim to be, and how strong is that claim?
3. **Device integrity** — what can the device truthfully attest about its hardware-backed keys, boot state, and OS identity?

Expose's model is open by default but still meaningful:

- all normal apps must be signed
- self-signed apps are allowed
- developer identity can be layered on top of signatures, but is not required
- Expose Directory verification is optional and additive, not mandatory
- privileged entitlements require stronger trust than ordinary user-data permissions
- device attestation on unlocked hardware must be truthful, not cosmetically "stock"

The core design choice is that **signing continuity, publisher identity, and device attestation are separate layers**. They inform each other, but none of them substitutes for the others.

## Motivation

Expose already has a package model in LLP 0009 and hardware security research in LLP 0012, but the trust story is not complete until the platform answers practical questions:

- what makes an update the "same app"?
- what does "verified developer" actually mean?
- what happens when a signing key is compromised?
- how does app ownership transfer?
- how open is "open distribution" in practice?
- what can a device claim about itself once the bootloader is unlocked?

Without explicit answers, the system will drift toward contradictions:

- package signatures say one thing
- directory badges say another
- hardware attestation says something else
- users and apps cannot tell which signal matters

Expose should instead be direct and mechanically consistent:

- the package signature answers continuity
- the identity layer answers "who says they built this"
- the attestation layer answers "what kind of device and boot state is this"

That keeps the platform legible to users, developers, security-sensitive apps, and future Expose components.

## Design

### 1. Trust layers

Expose defines four layers of trust information.

#### Layer A: App continuity

Every installable app version must be signed by a signer authorized for that app's `app_id`.

This answers:

- is this update cryptographically continuous with the installed app?
- has an authorized signer approved this release?

This does **not** answer:

- who the signer is in the real world
- whether the signer is reputable
- whether the device is trustworthy

#### Layer B: Publisher identity

An app signer may optionally bind itself to a verified identity:

- GitHub account
- email address
- domain
- organization identity

This answers:

- who claims responsibility for this app
- how that claim was verified

It does **not** replace the continuity model. Identity is descriptive and reputational; signing authority remains the cryptographic root of app continuity.

#### Layer C: Directory trust

The Expose Directory may add additional assertions:

- verified publisher badge
- automated malware scanning results
- policy/compliance checks
- reputation or editorial signals

This is optional and additive. It is never the root of whether an app can be installed.

#### Layer D: Device attestation

The device can attest claims about:

- hardware-backed key availability
- bootloader lock state
- verified boot state
- secure-element tier
- Expose build identity
- patch level and device model

This is about the device, not the app package. Attestation is relevant for specific high-assurance use cases, not for ordinary app installation.

### 2. App identity and signing authority

Every app has:

- a stable `app_id`
- one or more **root signing keys**
- zero or more delegated release signing keys

The **root signing key set** defines the long-term authority for the app. It is the anchor for:

- update continuity
- key rotation
- transfer of ownership
- delegated release signing

Expose should not make pure ephemeral signing the root of package continuity. Short-lived or CI-issued signing keys are fine, but they must be delegated by a long-lived root signing authority.

### 2.1 Source-port provenance and imported identifiers

Apps ported from developer-owned iOS source may carry source-port provenance from LLP 0119: original bundle identifier, source-port report digest, recipe lock digest, and compatibility profile metadata. These are useful review and developer-experience signals, but they are **not** signing authority.

Rules:

- An iOS bundle identifier may seed an Expose `app_id`, but it does not prove ownership.
- Apple signing certificates, provisioning profiles, App Store status, TestFlight status, or bundle IDs do not authorize an Expose package.
- The Expose `app_id` is owned by the Expose root signing key set and any publisher identity binding defined in this LLP.
- Directory labels may say an app is source-ported only when the developer claims that provenance or the package declares it; the label is descriptive, not a trust root.
- If a source-port provenance claim conflicts with another developer's verified identity or signing continuity, ordinary Expose app-identity and impersonation rules win.

### 3. Signing model

#### 3.1 Root signing keys

Each app declares a root signing key set in its install metadata. The simplest case is one root key. More advanced cases may use:

- multiple roots for team ownership
- threshold signing policies
- offline custody for the root and online delegated release keys

#### 3.2 Delegated release keys

Release artifacts may be signed by short-lived delegated keys authorized by the app's root key set.

This gives Expose the operational convenience of Sigstore-style CI signing without making ephemeral identity the only continuity anchor.

Delegations should be:

- signed by the root key set
- time-bounded
- scope-bounded to release signing
- recorded in a transparency log

### 4. Unsigned apps

Unsigned apps are allowed, but not through the ordinary signed-install path.

Rules:

- ordinary consumer install flows never silently execute unsigned apps
- unsigned apps outside an active developer workflow require an explicit per-app expert override
- developer mode is for persistent debug surfaces and repeated development-build workflows, not for ordinary self-signed distribution
- unsigned apps do not participate in normal update continuity
- detailed entry UX and developer-mode policy live in LLP 0045

This preserves the project's openness while keeping ordinary installs inspectable and continuity-aware.

### 5. Trust tiers

Expose should present user-visible trust tiers.

#### Tier 0: Unsigned app

- expert override or active development workflow only
- no continuity guarantees
- strongest warnings

#### Tier 1: Self-signed app

- signed
- continuity guaranteed by the app's root key
- no verified real-world identity
- installable by default

#### Tier 2: Identity-bound app

- signed
- continuity guaranteed
- signer bound to verified identity evidence
- transparency-log backed

#### Tier 3: Directory-verified app

- signed
- continuity guaranteed
- identity-bound
- Directory has verified the publisher claim and run automated safety checks

#### Tier 4: System/OEM app

- reserved for Expose platform software, OEM software, and other specially trusted platform components

These tiers affect install UX and access to privileged entitlements. They do **not** eliminate ordinary runtime permission prompts for user data and sensors.

### 6. User-data permissions vs privileged entitlements

Expose must distinguish between two classes of power:

#### Ordinary permissions

Examples:

- camera
- microphone
- photos
- contacts
- location
- notifications
- bluetooth

These remain under user control regardless of trust tier. A Directory-verified app does not get to bypass camera or microphone consent.

#### Privileged entitlements

Examples:

- keyboard replacement
- accessibility service / broad input observation
- always-on VPN
- highly privileged background execution classes
- device administration / enterprise control surfaces
- security-sensitive system integration points

These may require stronger trust signals than a plain self-signed app, or a more explicit advanced-user override.

The principle is simple: trust tier should not silently grant access to user data, but it may matter for unusually powerful system roles.

### 7. Identity binding

Expose supports optional identity binding on top of the signing root.

Supported identity claims may include:

- GitHub account
- email address
- domain control
- organization identity

The recommended implementation model is Sigstore-like:

- identity proof via OIDC or equivalent
- short-lived identity certificate
- transparency log recording

However, the identity certificate is not the app's continuity root by itself. It is an overlay proving "this signing authority is associated with this identity claim at this time."

### 8. Directory trust

The Expose Directory is not a gatekeeper and not the root of trust.

Its role is to add:

- verified publisher badge
- malware scanning
- policy validation
- editorial/reputation signals

The Directory may also publish notarization-like safety attestations, but these are optional ecosystem signals. An app remains installable without Directory involvement.

### 9. Key rotation

Key rotation is supported and expected.

Rotation rules:

1. The new root key must be authorized by the current root key set.
2. The rotation proof must be bundled with the update.
3. The rotation event must be recorded in a transparency log.
4. The OS should surface the rotation in update details.

If the app uses identity binding, continuity of the publisher identity claim can strengthen user confidence, but the cryptographic delegation is the actual authority.

### 10. Revocation

Expose needs two revocation paths:

#### 10.1 Signer revocation

Used when:

- a signing root is compromised
- a delegated release key is compromised
- a publisher should no longer be trusted under a specific identity binding

#### 10.2 Package revocation

Used when:

- a specific release is malicious
- a specific release is catastrophically broken

Revocation should be distributed through a signed revocation feed. The OS can then:

- warn
- block auto-update
- quarantine
- require explicit user override

Severity should be policy-driven. Expose should be cautious about silent remote disablement. The platform can protect users without pretending they do not own their device.

### 11. Transfer of ownership

App ownership transfer is stricter than key rotation.

Normal transfer requires:

1. explicit delegation from the current root key set to the new root key set
2. transparency-log recording
3. user-visible notice that publisher control changed

If the old signing authority is lost and no signed transfer exists, the secure default is usually a **new app ID**, not magical account recovery.

The Expose Directory may annotate project ownership changes, but it must not replace cryptographic continuity for general installs.

### 12. Install policy

Normal install flow extends LLP 0009:

1. verify package signature and signing authority
2. resolve trust tier
3. show publisher identity evidence if present
4. show Directory verification if present
5. show capability manifest
6. show privileged-entitlement requests separately from ordinary permissions
7. commit install record

Unsigned packages are a separate branch of the install flow and follow the expert-override policy defined in LLP 0045 rather than this normal signed-install sequence.

The system should make it easy for users to answer:

- who signed this?
- is this the same app as before?
- what identity claim exists, if any?
- did the Directory verify anything?
- what privileged role is this app asking for?

### 13. Device attestation

Device attestation is a separate protocol surface from app package trust.

Expose-attested claims may include:

- hardware-backed key availability: yes/no
- security tier: TEE / StrongBox-class / unknown
- bootloader lock state: locked/unlocked
- boot verification state: verified / self-signed Expose / unlocked / failed
- Expose build identity
- device model
- patch level

This should be claim-based, not a single boolean.

### 14. Attestation on unlocked hardware

Expose must be truthful.

If the device is unlocked, attestation says it is unlocked. Expose should not attempt to cosmetically impersonate stock verified state.

Unlocked devices can still provide meaningful claims:

- hardware-backed keys still exist
- the device may still be running a genuine Expose build
- the secure element or TEE may still be functioning correctly

But the attestation must not hide the fact that the bootloader is unlocked or the boot chain is not OEM-verified.

### 15. Expose attestation root

Expose may provision its own attestation root for Expose-aware services and apps.

This is useful for:

- Expose-specific security-sensitive services
- enterprise or developer workflows that intentionally trust Expose
- optional device verification flows

It is not a substitute for OEM or stock attestation, and Expose should not misrepresent it as such.

### 16. Relationship to ordinary app installation

Remote attestation must not be required for ordinary app installs.

Attestation is relevant for:

- high-assurance enterprise workflows
- anti-abuse or fraud-sensitive app features
- optional security-sensitive developer policies

It is not the root of package trust, update continuity, or open distribution.

## Alternatives considered

### Apple-style centralized notarization as the mandatory root of trust

Rejected. It conflicts with Expose's open-distribution philosophy.

### Pure self-signed model with no identity layer

Rejected as insufficient. It gives continuity but says too little about who built the app.

### Pure Sigstore-style keyless signing with no long-lived app root

Rejected as the continuity root. It is excellent operationally, but the platform still needs a stable signing authority anchor for app continuity, transfer, and delegated releases.

### Directory-only trust

Rejected. The Directory is optional ecosystem infrastructure, not the platform's root of app identity.

### Attestation-gated app execution

Rejected for ordinary installs. It would push the platform toward anti-user behavior and make unlocked/open devices second-class by design.

## Implementation plan

### Phase 1: RFC alignment and package schema extension

- Extend the package/install model from LLP 0009 with root signing authority metadata
- Define delegated signing records
- Define trust-tier presentation model
- Define privileged-entitlement classification

### Phase 2: Transparency and identity

- Define transparency log requirements
- Implement optional identity-binding certificates and verification
- Surface identity evidence in install and update UX

### Phase 3: Rotation, transfer, and revocation

- Implement root-key rotation records
- Implement ownership transfer records
- Implement signed revocation feeds and local policy handling

### Phase 4: Attestation integration

- Implement Expose device attestation claims
- Define Expose attestation root and verifier model
- Integrate claim-based attestation with hardware-backed key services from LLP 0012

## Open questions

1. Should Expose require a single root signing key, or support threshold root policies from the beginning?

2. Which privileged entitlements should require stronger trust tiers, and which should remain available with a sufficiently explicit expert override?

3. Should identity binding support only Sigstore-style OIDC flows at first, or also allow domain certificates and organization attestations in v1?

4. What is the right user-facing severity model for package and signer revocation without drifting into silent remote kill-switch behavior?

5. How much of the attestation surface should be exposed directly to third-party apps versus mediated through higher-level platform APIs?
