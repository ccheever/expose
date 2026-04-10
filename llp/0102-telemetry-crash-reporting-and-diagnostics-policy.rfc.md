# LLP 0102: Telemetry, Crash Reporting, and Diagnostics Policy

**Type:** RFC
**Status:** Draft
**Systems:** Privacy, Diagnostics, Updates, AI, Distribution, Support
**Author:** Charlie Cheever / Codex
**Date:** 2026-04-10
**Related:** LLP 0041, LLP 0076, LLP 0083, LLP 0103

## Summary

This RFC defines what Exposé is allowed to collect for reliability, crash reporting, staged rollouts, and developer analytics.

The central rule:

> **Observability is required; uploading observability is not.**

That yields six commitments:

1. **Local diagnostics are always available.** The device may collect logs, traces, crash signatures, battery statistics, and update results locally so the system can function and the user can troubleshoot it.
2. **Stable-channel upload is explicit opt-in.** Uploading diagnostics or crash reports from a stable release requires clear user consent.
3. **Preview channels can require more data.** Dogfood, beta, preview, or canary channels may require higher diagnostic participation as a condition of joining that channel.
4. **No cross-app tracking.** Exposé does not create a durable advertising-style identifier that follows users across apps for analytics.
5. **Developer analytics are separately governed.** Apps may offer analytics, but they must respect the same consent rules and cannot tunnel around system privacy policy.
6. **Support bundles are on-demand and redacted.** Manual support exports are explicit user actions, never silent background uploads.

## Data classes

### Class 1: Local-only operational data

Collected locally so the device can run and be diagnosable:

- crash logs and crash signatures
- boot / recovery / OTA result logs
- battery, thermal, memory-pressure, and suspend diagnostics
- performance traces and interaction timing
- per-app resource accounting needed for Settings and system policy

This data may exist on-device without upload consent. It is part of running a debuggable operating system.

### Class 2: Consented system diagnostics upload

Uploaded only if the user opts in or joins a preview channel that requires it:

- crash signatures and symbolicated stacks
- update success/failure and rollback outcomes
- aggregated latency, OOM, thermal, and reliability metrics
- staged-rollout quality signals for OTA and AI model updates

This data must exclude user content by default. If content is ever needed for a specific bug report, it belongs in a one-time support bundle, not in ambient telemetry.

### Class 3: App developer analytics

App-level analytics are optional and narrower than the mobile industry norm:

- launches, active users, retention, crash rate, and declared custom events
- no system-provided cross-app identifier
- no cross-app behavioral graph
- global user control in Settings, with room for per-app tightening later

If Exposé offers first-party analytics or crash tooling to developers, that service inherits this policy. Third-party SDKs are not exempt from platform privacy rules.

### Class 4: On-demand support bundles

Explicit exports used for support or bug filing:

- selected logs and crash traces
- version/build information
- device state summaries
- optional attachments the user explicitly includes

Support bundles must be previewable before upload and redacted by default.

## Consent model

### Stable channel

Setup and Settings should offer a clear diagnostics choice:

- `Share diagnostics to help improve Exposé`
- `Don't share`

No dark patterns. No "recommended" wording that implies the device is degraded if the user declines.

### Preview / dogfood / beta channels

These channels may require:

- system crash upload
- staged-rollout diagnostics
- more aggressive update and model experimentation

The contract must be explicit: higher-risk channels exchange stability for faster fixes and require better telemetry.

## Rollout policy

OTA and AI rollout systems must assume diagnostic participation is partial.

That means:

- canary and preview cohorts are the primary source of rollout confidence
- stable-channel rollout gates only use opted-in diagnostics
- if opted-in data is insufficient, Exposé slows rollout rather than silently broadening collection

This is slower than pretending universal telemetry exists, but it is honest.

## Identifiers and retention

### Identifiers

- Use rotating or scoped identifiers for system diagnostics upload
- Do not expose a durable cross-app analytics identifier as a system primitive
- Keep developer analytics scoped to the app that collected it

### Retention

Baseline guidance:

- raw crash / diagnostics events: short retention
- aggregated reliability metrics: longer retention
- support bundles: retained only for the active support case unless the user consents otherwise

Exact numbers can be implementation-tuned, but short retention and clear deletion rules are the default stance.

## Redaction rules

The system should strip or avoid:

- message bodies
- email contents
- photo/video contents
- document contents
- passwords, tokens, cookies, and secrets
- typed text buffers unless the user explicitly includes them in a support export

If the redactor is unsure, it should err on the side of omission.

## Implementation priorities

### Phase 1: System diagnostics policy

- Settings UI for diagnostics and crash-report consent
- Local storage model for reliability data
- Upload schemas for system crash and rollout metrics
- Redaction pipeline

### Phase 2: Rollout integration

- OTA rollout metrics under this policy
- AI model rollout metrics under this policy
- Preview-channel policy enforcement

### Phase 3: Developer-facing services

- First-party crash reporting, if Exposé offers it
- First-party analytics, if Exposé offers it
- Documentation for third-party SDK compliance

## Commitment tests

1. **Stable upload is opt-in.** A stable-channel device with diagnostics disabled does not upload crash or telemetry data.
2. **Local observability still works.** With upload disabled, the user can still inspect local logs, crash records, battery usage, and update history.
3. **Rollouts respect consent.** OTA and AI staged rollout systems use only the diagnostics they are allowed to use.
4. **No cross-app tracking ID exists by default.** The system does not provide developers with an advertising-style global user identifier.
5. **Support bundles are explicit.** The user can review what a support bundle contains before it leaves the device.
