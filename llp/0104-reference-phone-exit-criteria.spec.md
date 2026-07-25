# LLP 0104: Reference Phone Exit Criteria

**Type:** Spec
**Status:** Draft
**Systems:** Product, Hardware, Telephony, Power Management, Accessibility, Updates
**Author:** Charlie Cheever / Codex
**Date:** 2026-04-10
**Revised:** 2026-07-25
**Related:** LLP 0058, LLP 0059, LLP 0069, LLP 0071, LLP 0091, LLP 0101, LLP 0103, LLP 0137, LLP 0141, LLP 0142

> **Authority note (2026-07-25, LLP 0142 acceptance):** The bars in
> this Spec are capability bars; how a backend may be implemented is
> governed by LLP 0142 (Accepted) and, for the Nothing lane, LLP 0137
> (Accepted). Reference critical backends — the Bar A display/GPU path and
> Bar B telephony, power, and camera — must be native-only: a Tier 4 vendor
> island cannot satisfy them. Supported eligibility excludes Tier 4.
> Substrate tier, distribution posture, LLP 0059 support tier, and this
> Spec's product bar are orthogonal; the union of restrictions applies, and
> any Android-derived substrate is disclosed under documented limitations
> and the installation/firmware path.

## Summary

This spec defines what it means for Exposé to have a **credible reference phone**.

It translates LLP 0091's three bars into a schedule-driving product contract:

- **Bar A:** boot and render
- **Bar B:** real phone viability
- **Bar C:** supported-product viability

For the current program, the target is:

> **Clear Bar B on one primary device, plus enough of Bar C to make honest support claims, before expansion programs become launch blockers.**

This spec exists to stop the repo from treating every interesting platform idea as part of the first-shipping-phone bar.

## Definitions

### Bring-up device

A device that boots, renders, and is useful for engineering.

### Reference phone

A device that a project member can credibly use as their main phone for ordinary daily life, with documented limitations.

### Supported / commercial device

A device for which the project is prepared to make stronger claims about maintenance, carrier expectations, and operational support. This is a stricter bar than "reference phone."

## Required for Bar A: Boot and render

The primary device must have:

- bootloader unlock and reproducible bring-up path
- booting kernel and userspace
- display
- touch
- GPU / compositor path
- Wi-Fi
- enough storage and persistence for normal development

Bar A is necessary. It is not sufficient.

## Required for Bar B: Real phone viability

The primary device must have the following working at a standard a serious user would recognize as "a phone":

### Telephony and connectivity

- voice calls
- SMS
- cellular data
- VoLTE on the primary target path
- wake for incoming calls, alarms, and notifications
- honest emergency-call story

### Power and reliability

- reliable suspend / resume
- acceptable standby battery life
- thermal behavior that does not routinely collapse interactivity
- timer / wake behavior consistent with ordinary phone use

### Everyday user surfaces

- lock screen
- home screen / app launcher
- Settings
- browser
- camera with minimally credible preview/capture experience
- notifications
- keyboard
- OTA updates

### App platform

- installable signed apps
- updates for installed apps
- capability prompts and revocation
- the primary Exact app path needed to run serious apps, including the
  admitted renderer host and framework-neutral system-service bindings

Expo/React Native compatibility is optional for the first reference-phone
milestone. If a release claims it, LLP 0141's separate conformance gate
applies; absence of that claim does not block Bar B.

### Accessibility baseline

Because LLP 0069 / LLP 0071 make accessibility foundational, Bar B includes:

- semantic correctness for core shell surfaces
- dynamic type / text scaling baseline
- contrast accommodations baseline
- screen-reader-capable traversal of the shell and first-party critical paths

This is a baseline, not the full end-state accessibility roadmap. But it must be real.

## Required for minimum Bar C: honest supportability

The reference phone is not a full commercial claim, but it still needs enough supportability to be honest:

- documented installation / firmware path
- documented known limitations
- recovery mode
- rollback-safe OTA behavior
- factory reset
- safe mode
- support bundle export
- identified maintainer ownership for the primary device

Without these, the project may have a dogfood build, but not a supportable reference phone.

## Explicit non-blockers for the first reference phone

The following are valuable, but they do **not** block the first reference-phone milestone:

- Level 2+ UIKitCompat ambition beyond LLP 0061's Level 0/1 scope
- deep Chromium compositor/input fusion for installed web apps
- Expose-provided developer-handle namespace and other hosted web-app conveniences
- promoted secondary-device support
- on-device development tooling
- broad AI assistant features beyond what accessibility / supportability directly require
- first-party messaging / video-calling suite
- Expo-operated cloud backup

They may ship before, at, or after the reference-phone milestone. They are not allowed to silently redefine it.

## Sequencing implication

For planning purposes, anything that does not move the primary device toward Bar B plus minimum Bar C is a **parallel expansion track**, not the critical path.

That means LLP 0058 should be interpreted as:

- schedule-driving spine: primary-device bring-up, app platform, phone subsystems, browser, camera, packaging, tuning, supportability
- expansion programs: broader compatibility, richer cloud services, second device, deep AI, advanced developer experience

## Commitment tests

1. **Main-phone test.** A project maintainer can use the primary device as their only phone for ordinary daily life for at least a full day, with limitations documented rather than hand-waved.
2. **No-surprise supportability test.** A bad OTA, misbehaving third-party app, or boot issue has a documented recovery path.
3. **Truthful-claim test.** The project's public claims about support, carrier behavior, and device status match what the device actually does.
4. **Scope-discipline test.** A launch slip cannot be justified solely by non-blocking programs from the list above.
