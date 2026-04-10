# LLP 0101: Cloud Services and Federation

**Type:** RFC
**Status:** Draft
**Systems:** Cloud, Identity, Push, Distribution, Backup, Updates
**Author:** Charlie Cheever / Codex
**Date:** 2026-04-10
**Related:** LLP 0002, LLP 0073, LLP 0077, LLP 0080, LLP 0083, LLP 0041, LLP 0104

## Summary

This RFC defines the boundary between **the Exposé device** and **Expose-operated cloud services**.

The core rule is simple:

> **Cloud services may be the default convenience path, but they are not the local trust root of the phone.**

That leads to five design commitments:

1. **Core phone viability is local.** Boot, unlock, telephony, camera, browser, terminal, local app install, and ordinary package trust do not depend on signing into Exposé cloud services.
2. **Expose-operated services are allowed as defaults.** Push relay, optional device identity, directory backend, model update service, hosted backup, and developer-handle namespace may all default to Expo-operated infrastructure when that materially improves usability.
3. **User choice matters where it is practical.** If a service can reasonably support self-hosting, user-selected providers, or alternative operators without breaking the product, Exposé should expose that path.
4. **Not every service needs federation in v1.** The project should be explicit about which services are portable today, which are Expo-operated defaults with no credible alternative yet, and which are future federation targets. Clarity matters more than ideological purity.
5. **A cloud outage must degrade the experience honestly, not collapse the phone.** Features that depend on cloud should fail narrowly and visibly; the phone itself must remain usable.

## Why this RFC exists

Several LLPs increasingly relied on Expo-operated infrastructure without a single document saying what that means:

- LLP 0077 made the Exposé account the default optional device identity.
- LLP 0083 assumed a directory backend, developer accounts, and listing APIs.
- LLP 0080 assumed both user-chosen and Expo-operated backup destinations.
- LLP 0041 assumed a model update channel and telemetry-gated rollout service.
- LLP 0073 assumed an Expose-operated handle namespace for web-app developers.

Those are all reasonable ideas. What was missing was the policy boundary:

- Which services are optional vs. required?
- Which are self-hostable vs. Expo-operated-only for now?
- Which are trust roots vs. convenience layers?
- How should the phone behave when a service is unavailable?

This RFC answers those questions.

## Service classes

### Class A: Device-local core

These are not cloud services at all. They are the minimum system a user owns when they own the phone.

- Boot chain, unlock, factory reset, recovery
- Telephony, SMS, cellular data, Wi-Fi, Bluetooth
- Camera, photos, local media playback
- Browser and terminal
- Local app installation from file / URL / alternative directory
- Package trust, signatures, capability enforcement
- Local-only first-party apps and local account storage

These must work with no Exposé account and no network.

### Class B: Default Expose-operated convenience services

These are default control-plane services Exposé may operate because a good default experience matters:

- Optional Exposé account
- Default push relay
- Default app directory backend
- Default AI model update service
- Hosted backup service
- Expose-provided developer-handle namespace
- Optional bundle hosting / CDN convenience services

These services are allowed to be central conveniences. They are not allowed to silently become the install trust root or a hard dependency for core phone viability.

### Class C: User-chosen or alternative providers

These are services where user choice is part of the product:

- Backup destination: USB, user cloud, or Expo cloud
- App source: Expose Directory, alternative directory, file, URL, paired-host workflow
- Third-party linked accounts
- Payment processors for apps
- Push relays where the protocol supports alternative operators
- Custom-domain developer identity for installed web apps

Where a practical alternative exists, Exposé should not artificially privilege its own operator role.

### Class D: Future federation / portability targets

Some services should become more portable over time, but Exposé should not pretend they are solved before they are:

- Cross-provider or self-hosted Exposé-account-equivalent identity
- Portable directory metadata / review exports across directory operators
- More complete push-relay portability and migration tooling
- Hosted web-app handle portability for users who start on an Expose-provided namespace

These are roadmap items, not hidden requirements.

## Per-service policy

| Service | Default | Required for core phone? | User-selected / self-hosted path | Notes |
|---|---|---|---|---|
| **Exposé account** | Expo-operated | No | Not in v1 beyond "don't sign in" | Default optional cloud identity, not a mandatory platform gate |
| **Push relay** | Expo-operated | No for core phone; yes for push-dependent features | Yes | Protocol should remain WebPush / UnifiedPush compatible |
| **App directory backend** | Expo-operated | No | Yes | Apps install from anywhere; directory is discovery, not trust root |
| **Backup storage** | USB local + optional cloud | No for bare phone viability | Yes | User-chosen storage and Expo cloud must share one encrypted format |
| **AI model update channel** | Expo-operated | No, because baseline model ships locally | Sideload trust roots possible; full alternative channel later | Local baseline model is the fallback |
| **Web-app handle namespace** | Optional `*.expose.dev` | No | Yes via custom domains | Custom-domain handles should work before the default namespace exists |
| **Bundle hosting / CDN** | Optional Expo hosting | No | Yes | Plain convenience hosting, not privileged distribution |

## Operational rules

### 1. No sign-in requirement for core device use

The following must remain true:

- a new device can finish setup without an Exposé account
- a user can install local or third-party apps without an Exposé account
- push-dependent features may be unavailable offline or without the default relay, but the phone itself remains a phone

### 2. Cloud services never replace package trust

Package authenticity and installability derive from local verification of signatures, manifests, capabilities, and user choice. The directory, account service, or hosting CDN can add trust signals, not replace the local trust model.

### 3. Outages fail narrowly

If Exposé cloud has an outage:

- push-backed notifications may delay
- directory search may fail
- cloud backup may pause
- AI model updates may pause

But:

- installed apps keep launching
- telephony keeps working
- local data stays available
- local install and expert workflows keep working

### 4. Portability should be explicit

For every cloud-backed feature, Exposé should be able to say one of:

- `Portable today`
- `User-chosen provider today`
- `Expo-operated default today, portability later`

Ambiguity is worse than a temporary central default.

## Implementation priorities

### Phase 1: Make the boundary explicit

- Keep sign-in optional in setup and Settings
- Ensure the push system does not depend on account sign-in
- Keep local installation and alternative directories first-class
- Document which services are Expo-operated defaults vs. user-chosen

### Phase 2: Expose alternative-provider paths where practical

- User-selected backup destinations
- Alternative directory support
- Push relay configuration
- Custom-domain developer identity for installed web apps

### Phase 3: Improve portability

- Better migration paths between default and alternative providers
- Optional service export/import where it materially helps users
- Federation work only where it can be honest and well-supported

## Commitment tests

1. **No-account device remains credible.** A user who skips Exposé-account sign-in can still complete setup, install apps, browse the web, make calls, send SMS, use the camera, and receive OTA updates.
2. **Directory is not a gatekeeper.** Turning off directory reachability does not prevent installing a signed app from a file or URL.
3. **Push is not account-locked.** A device can register for push without requiring the user to sign into an Exposé account.
4. **Backup formats are destination-agnostic.** A backup created for one destination can be restored from another without changing its logical format.
5. **Cloud outage degrades narrowly.** Simulated loss of Exposé cloud does not prevent local app launch, telephony, or access to existing on-device data.
