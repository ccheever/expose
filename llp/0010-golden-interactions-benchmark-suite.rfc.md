# LLP 0010: Golden Interactions Benchmark Suite

**Type:** RFC
**Status:** Draft
**Systems:** Performance, Graphics, Runtime, Tooling
**Author:** Charlie Cheever / Codex
**Date:** 2026-04-08
**Revised:** 2026-04-10
**Related:** LLP 0002, LLP 0004, LLP 0008

## Summary

This RFC proposes a **golden interactions benchmark suite** for Expose: a small set of real user interactions that function as the project's public scoreboard. Instead of treating performance as a collection of abstract microbenchmarks, Expose should measure the things users actually feel:

- app launch
- list scroll
- keyboard open and close
- swipe home
- notification pull-down
- camera shutter
- suspend and resume

The suite should run on real devices, publish traces and scores, and become the standard way Expose evaluates regressions, progress, and architectural tradeoffs.

## Motivation

Expose already says performance is foundational, not decorative. That principle needs an operational definition.

Without a shared scoreboard, "performance" becomes hand-wavy:

- one person optimizes startup
- another person optimizes raw raster throughput
- another person cares about memory
- someone else tunes a benchmark no user has ever noticed

The result is local wins without a coherent product experience.

Golden interactions solve that by focusing attention on complete, observable interactions. They force Expose to optimize end-to-end behavior across input, scheduling, rendering, composition, power management, and app/runtime integration.

They also create a healthier culture:

- regressions become concrete
- architectural ideas must justify themselves against visible outcomes
- first-party apps become proving grounds, not demos
- progress can be published in a way contributors and outsiders can understand

## Design

### Principles

The benchmark suite should follow five principles:

1. **Measure interactions, not isolated subsystems**
The benchmark starts at user intent and ends at visible outcome.

2. **Run on real hardware**
Phones, not desktop simulations.

3. **Use public workloads**
The benchmark apps and flows should use the same public SDK available to third parties whenever possible.

4. **Publish traces, not just scores**
A number without a trace is too easy to fake or misunderstand.

5. **Track regressions continuously**
The suite should become a standing scoreboard, not a one-time lab exercise.

### Initial golden interactions

The initial suite should include:

1. **Cold app launch**
Tap app icon from launcher to first useful frame.

2. **Warm app launch**
Return to a recently used app from launcher or multitasker.

3. **Long-list scroll**
High-velocity and low-velocity scroll through a realistic feed or settings list.

4. **Keyboard open / close**
Tap a text field, show keyboard, begin typing, dismiss keyboard.

5. **Swipe home**
Gesture from app to home screen, including interruption behavior.

6. **Notification pull-down**
Open and close notification shade over live app content.

7. **Camera shutter**
Tap shutter to captured-frame confirmation and preview continuity.

8. **Suspend / resume**
Power button off, idle interval, wake and unlock back to usable state.

Additional interactions can be added later, but the set should remain small enough that people actually internalize it.

### Metrics

Each interaction should report a compact set of metrics:

- time to first visible response
- time to stable completion
- 95th and 99th percentile frame time during the interaction
- dropped-frame count
- input-to-visual latency where applicable
- peak memory delta where applicable
- energy estimate or proxy where feasible

Not every metric applies equally to every interaction, but every interaction should have a canonical scorecard.

### Measurement stack

Expose should measure performance using both internal and external signals.

Internal signals:

- compositor frame timestamps
- app/runtime event timestamps
- scheduling traces
- GPU timing data
- memory and power counters where available

External signals:

- high-frame-rate video capture of the device
- photodiode or other display-change timing rig for latency-sensitive interactions
- optional robotic or mechanical gesture replay for repeatability

Internal traces tell us why something happened. External observation tells us whether the user could see it. Expose should use both.

### Benchmark workloads

The suite should use a mix of:

- **shell interactions** from launcher, settings, and notification surfaces
- **reference apps** built on the public SDK
- **adversarial fixtures** designed to stress specific paths

Examples:

- a feed app with images and long lists
- a notes or chat app with text input and keyboard transitions
- a camera fixture app once camera stack work exists
- a deliberate "JS stall" test mode for motion benchmarks tied to LLP 0008

### Reference devices

The suite should define a small official device set, for example:

- one Pixel-class reference phone
- one Nothing Phone-class reference phone

Results should always be labeled by device and build. Expose should not talk about "the" score without hardware context.

### Publishing model

The benchmark suite should publish:

- latest scores
- historical trend lines
- raw traces or trace bundles
- benchmark app/source revision
- device/build identifiers

This should be a public project artifact, not an internal spreadsheet.

### Enforcement model

Not every run needs to block development, but the suite should affect decisions.

Recommended policy:

- smoke subset on developer builds where practical
- full suite on nightly reference-device runs
- release candidates require a full published run
- material regressions need an explicit written exception

The important cultural point is that a regression must be visible and owned, not silently rationalized away.

### Relationship to architecture

This suite is the project's reality check.

If Expose adopts a new compositor strategy, package format, animation model, or runtime optimization, the benchmark suite should answer:

- did the golden interactions get better?
- did they stay flat?
- did they regress?

If an ambitious subsystem cannot move the scoreboard, it should have a very strong justification for existing.

It should also function as an **investment gate** between competing performance bets:

- if LLP 0008's layer/surface compositor path materially improves the scoreboard and the remaining misses are dominated by app/runtime work, prioritize LLP 0031 / LLP 0038 style runtime and workload optimizations
- if the remaining misses still point clearly at renderer/compositor architecture after LLP 0008 has landed, that is the evidence needed to invest further in LLP 0007
- if a proposed subsystem does not materially improve the golden interactions, Expose should stop treating it as roadmap-default architecture

## Alternatives considered

### Microbenchmarks only

Rejected. Useful for diagnosis, insufficient as the project's main scoreboard.

### Ad hoc profiling during performance pushes

Rejected. It produces sporadic wins and long blind periods.

### Third-party benchmark suites

Rejected as the primary measure. They can be informative, but they rarely capture the interactions that define a mobile OS feel.

## Implementation plan

### Phase 1: Definitions and harness

- Define canonical interaction scripts
- Define the common metrics schema
- Build benchmark fixture apps on the public SDK
- Capture traces for manual runs on one reference device

### Phase 2: Automation

- Automate benchmark execution on reference devices
- Capture and store trace bundles
- Publish a simple dashboard

### Phase 3: Regression policy

- Establish target ranges and budgets
- Track trend lines by device and build
- Require explicit exceptions for regressions beyond budget
- Define decision gates for when results justify deeper renderer work versus app/runtime work

### Phase 4: Broader coverage

- Add camera shutter once camera stack exists
- Add suspend/resume power and latency detail
- Add battery-drain scenarios for longer session benchmarks

## Open questions

1. What is the minimum viable external measurement rig that gives trustworthy latency numbers without making the suite too hard to run regularly?

2. Which interactions should be considered release-blocking versus informative-only in the early stages of the project?

3. How should Expose report composite scores without obscuring the per-interaction data that actually matters?

4. When the public SDK is not yet capable of reproducing a shell interaction, what is the policy for temporary internal-only benchmark code?

5. What level of power and energy measurement is realistic on target hardware in early phases versus later daily-driver phases?
