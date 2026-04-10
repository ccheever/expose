# LLP 0103: Recovery, Factory Reset, and Device Supportability

**Type:** RFC
**Status:** Draft
**Systems:** Recovery, Updates, Security, Support, Boot
**Author:** Charlie Cheever / Codex
**Date:** 2026-04-10
**Related:** LLP 0012, LLP 0068, LLP 0080, LLP 0102, LLP 0104

## Summary

This RFC defines the supportability architecture required for Exposé to be a real phone rather than an interesting build.

The rule:

> **A phone is not ready until it can fail safely, recover predictably, and produce diagnosable evidence of what went wrong.**

That yields five launch-level commitments:

1. **Recovery is a first-class boot mode.** The device must have a signed, minimal recovery environment independent of the ordinary OS boot.
2. **Updates must be rollback-safe.** A bad OTA cannot strand the user on an unbootable device without a clear recovery path.
3. **Safe mode exists.** The user must be able to boot with third-party apps disabled to isolate crashes, boot loops, or pathological battery drain.
4. **Factory reset is complete and honest.** Local user data, keys, and account/session state are wiped in a way the user can understand.
5. **Support bundles are explicit and useful.** The device can export a redacted diagnostic bundle that materially helps debugging without casually leaking user data.

## Boot and recovery modes

### Normal boot

The standard OS path.

### Recovery mode

A minimal signed environment used for:

- installing or repairing system images
- verifying update state
- performing factory reset
- exporting diagnostics
- restoring a known-good boot target

Recovery must not depend on the main user data partition being healthy.

### Safe mode

Boot with third-party apps disabled while system apps and core services remain available.

Used for:

- isolating app-caused boot loops
- debugging battery or thermal runaway caused by installed apps
- undoing a bad app update or privilege escalation

### Rescue / host-assisted recovery

If the device cannot complete ordinary recovery on-device, there should still be a signed, documented host-assisted path using fastboot or equivalent tooling.

## OTA and rollback policy

Per LLP 0068, updates should be atomic and rollback-safe. Operationally that means:

- preserve a last-known-good boot target
- automatically fall back after repeated failed boots
- surface the failure clearly rather than looping silently
- keep recovery mode available even if both the new and old slots are unhealthy

The user-facing contract should be:

- `Update succeeded`
- `Update rolled back to last working version`
- `Device needs recovery`

Not: mysterious boot loops.

## Factory reset policy

Factory reset must:

- wipe user data partitions
- destroy locally stored credential material and derived keys
- clear linked-account sessions and cached tokens
- remove device-local diagnostic history unless the user explicitly exports it first

Factory reset does **not** automatically imply deletion of remote backups or remote account records. If remote cleanup exists, it should be a separate, clearly labeled step so the user understands the blast radius.

## Support bundles

Support bundles are user-initiated exports containing:

- build/version identifiers
- kernel / modem / GPU / camera / audio health summaries
- crash signatures and recent system failures
- update history and rollback outcomes
- battery / thermal / suspend diagnostics
- optional logs the user explicitly includes

By default they should not contain:

- message bodies
- email or document contents
- photos or media payloads
- passwords, tokens, or secrets

Support bundles are governed by LLP 0102's diagnostics policy.

## Reference-phone requirements

For LLP 0104's reference-phone bar, the following are mandatory:

- a bootable recovery path
- rollback-safe OTA behavior
- safe mode
- factory reset
- user-visible diagnostic export

Without these, the device may be an interesting prototype, but it is not supportable as a phone.

## Implementation priorities

### Phase 1: Recovery and reset foundation

- signed recovery environment
- factory reset flow
- update-state inspection from recovery
- host-assisted recovery documentation

### Phase 2: Rollback and safe mode

- automatic rollback / boot-failure detection
- safe mode boot path
- clear user-facing failure states

### Phase 3: Diagnostics and supportability

- support bundle generation
- Settings / recovery UI for export
- redaction rules aligned with LLP 0102

## Commitment tests

1. **Bad OTA is survivable.** A deliberately broken OTA build causes rollback or recovery, not an unrecoverable brick.
2. **Safe mode isolates third-party apps.** A broken user-installed app cannot permanently prevent reaching a usable system surface.
3. **Factory reset destroys local trust state.** After reset, old user data, keys, and sessions are not recoverable from the device.
4. **Recovery does not depend on healthy user data.** A corrupted user-data partition still permits recovery or reset.
5. **Support bundle is useful but redacted.** Engineers can diagnose a failure without the export containing obvious user content by default.
