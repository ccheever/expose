# LLP 0072: System Policy Orchestration

**Type:** RFC
**Status:** Draft
**Systems:** Compositor, Scheduling, Power Management, Thermal, App Lifecycle
**Author:** Charlie Cheever / Codex
**Date:** 2026-04-09
**Revised:** 2026-04-10
**Related:** LLP 0017, LLP 0030, LLP 0048, LLP 0055, LLP 0063

## Summary

This RFC proposes a dedicated **System Policy Orchestrator** that arbitrates between Exposé's overlapping power/latency policy inputs: app lifecycle (LLP 0017), per-interaction QoS (LLP 0030), display timing policy (LLP 0048), thermal policy (LLP 0055), and the compositor's coarse interaction-mode signal (LLP 0063).

The goal is not to replace those LLPs. Each one still owns its own local policy domain. The orchestrator exists because those domains now overlap in real ways, and "everyone makes their own independent decision" is no longer coherent enough.

## Motivation

By LLP 0063, Exposé has at least five systems that can all try to influence the same underlying knobs:

- CPU frequency and idle-state bias
- scheduling priority and deadline policy
- display refresh-rate preferences
- timer slack and batching aggressiveness
- background throttling and preemption behavior

Those systems do not conflict all the time, but when they do, the failure mode is bad:

- the display policy wants lower refresh while direct manipulation wants low latency
- thermal policy wants to throttle while QoS wants a short deadline
- app lifecycle wants to suspend background work while a system service is still on a critical user-visible path
- interaction mode says "Attentive" while video cadence policy still requires stable playback timing

Leaving that as five separate open questions guarantees drift and contradiction across the LLP corpus. This is now big enough to deserve its own owner.

## Design

### Ownership model

Each contributing LLP keeps ownership of its own **input model**:

- LLP 0017 owns app lifecycle state and background eligibility
- LLP 0030 owns per-interaction QoS classes and deadlines
- LLP 0048 owns content-class-driven display timing rules
- LLP 0055 owns thermal safety limits and throttling policy
- LLP 0063 owns system-wide interaction mode as a coarse power/coalescing signal and low-level wait-strategy hints

This RFC owns only the **arbitration layer** between those inputs.

### Core rule

The orchestrator should evaluate policy in this order:

1. **Safety limits** first. Thermal and hardware-protection limits cap what the system is allowed to do.
2. **Hard user-visible correctness constraints** next. For example, video cadence requirements and direct-manipulation timing floors cannot be violated just because a lower-priority subsystem wants to save power.
3. **Latency-sensitive interaction policy** next. LLP 0030 QoS classes and deadlines decide who is on the critical path; interaction mode only biases how aggressively to spend the remaining budget.
4. **Background efficiency policy** last. Lifecycle throttling, batch windows, and speculative work use whatever slack remains.

In other words: safety constrains correctness, correctness constrains latency policy, latency policy constrains background work.

### Inputs

The orchestrator consumes structured inputs, not ad hoc booleans:

- current interaction mode from LLP 0063
- active content classes and display timing constraints from LLP 0048
- active QoS classes / deadlines from LLP 0030
- thermal envelope and throttle stage from LLP 0055
- per-process lifecycle state from LLP 0017

Each input should be explicit about whether it is:

- a hard constraint
- a preferred target
- a hint

That distinction matters more than the raw value.

### Outputs

The orchestrator publishes a small set of system-level decisions:

- CPU / scheduler policy tier
- display timing budget envelope
- coalescing / batching aggressiveness
- background-work allowance tier
- "promotion" and "downshift" decisions with hysteresis

Those outputs should be observable by the compositor, scheduler-facing services, and system daemons without each consumer having to re-derive global state independently.

### Relationship to LLP 0063 and LLP 0048

Two boundaries matter immediately:

1. **Interaction mode is not the master policy for refresh rate.** LLP 0048 still owns refresh-rate choice; interaction mode is only one input into that policy.
2. **Interaction mode is not the master policy for scheduler deadlines.** LLP 0030 still owns deadline propagation, admission, and critical-path promotion; interaction mode only influences coalescing, wake strategy, and power bias.
3. **Content class is not the master policy for system-wide coalescing.** LLP 0063 still owns the interaction-mode signal that many subsystems use for wake-latency tuning.

The orchestrator composes these without collapsing them into a single axis.

### Initial implementation shape

V1 does not need a giant new daemon with a complex policy DSL. The initial implementation can live inside the compositor-adjacent system control plane so long as:

- it has a clearly owned API
- other subsystems treat it as the arbiter rather than bypassing it
- its decisions are logged and inspectable

If that proves too coupled, the API boundary should allow it to move into a dedicated privileged service later without rewriting the policy model.

## Implementation plan

### Phase 1: Define the input and output schema

- [ ] Enumerate the policy inputs from LLP 0017, LLP 0030, LLP 0048, LLP 0055, and LLP 0063
- [ ] Label each input as hard constraint, target, or hint
- [ ] Define the orchestrator output surface and logging format

### Phase 2: Resolve the known conflicts

- [ ] Specify direct-manipulation vs. thermal-throttle behavior
- [ ] Specify video cadence vs. idle downshift behavior
- [ ] Specify lifecycle throttling exceptions for user-visible critical paths
- [ ] Specify how interaction mode influences scheduler / coalescing policy without overriding LLP 0030 deadlines or LLP 0048 display policy

### Phase 3: Wire it into the runtime

- [ ] Add a compositor-adjacent orchestrator implementation
- [ ] Route refresh-rate, scheduler-tier, and batching decisions through it
- [ ] Add tracing so benchmark runs can explain why a policy decision happened

## Open questions

1. **How formal should the policy model be?** A rules engine may be enough in v1, but a more declarative model might be easier to audit later.
2. **Who owns the implementation process boundary?** Compositor-adjacent service first seems pragmatic, but a dedicated privileged service may age better.
3. **How much policy should apps be allowed to observe?** Enough for debugging and profiling is useful; too much exposes system heuristics and may invite gaming.
