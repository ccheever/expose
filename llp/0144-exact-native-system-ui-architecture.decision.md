# LLP 0144: Exact Native System UI Architecture

**Type:** Decision
**Status:** Draft
**Systems:** OS, Runtime, Graphics, Compositor, Input, Accessibility, Security
**Author:** Charlie Cheever / Codex
**Date:** 2026-07-25
**Revised:** 2026-07-25 (r3 — record LLP 0143 exact-blob acceptance;
integration-input admission, implementation, and host evidence remain; this
Decision remains Draft and no system-UI architecture is accepted)
**Related:** LLP 0008, LLP 0010, LLP 0014, LLP 0036, LLP 0069, LLP 0071, LLP 0138, LLP 0140, LLP 0141, LLP 0143; Exact repo: LLP 0297, LLP 0331, LLP 0332, LLP 0333, LLP 0334

> **Not operative while Draft.** The owner has made Exact the official,
> primary UI/app framework and has said Exact Native will be useful in
> building the operating system. That supports investigation, not automatic
> acceptance of the blanket shell, process-placement, recovery, or motion
> choices proposed here. LLP 0141 is the Active strategic authority. This
> Draft requires its own owner review and acceptance before it can mandate a
> production system-UI architecture.
>
> This document extracts the Exact Native shell and motion proposals from
> LLP 0141 revision 4. Those proposals benefited from the two-family reviews
> recorded under `llp/reviews/0141-*`, but this split and its exact bytes have
> not themselves completed an LLP 0001 review/acceptance cycle.

## Summary

This Draft proposes:

1. use Exact Native as the preferred no-JavaScript producer model for
   ordinary Expose system UI where it earns promotion;
2. keep a separate Exact Native process as the default containment boundary,
   allowing compositor embedding only as an evidence-backed per-surface
   exception;
3. keep the minimal recovery UI outside the Exact renderer/kernel failure
   domain;
4. map Exact's declarative motion model to LLP 0008's framework-neutral
   compositor motion contract for promoted no-JS surfaces; and
5. require per-surface functional, security, resource, accessibility,
   recovery, and lifecycle evidence rather than treating “Exact Native” as a
   blanket maturity claim.

This is not a decision that every Rust service is “Exact Native.” Exact Native
means a UI/application producer rendering through the Exact kernel. Direct
Rust daemons, hardware services, and capability providers remain ordinary
Rust services governed by their service contracts.

## Proposed surface classes

The following are candidates for Exact Native system UI, not pre-approved
placements:

- status bar;
- lock screen;
- notification shade and quick settings;
- task switcher;
- incoming-call and emergency UI;
- system keyboard;
- permission, biometric, secure-attention, share-sheet, volume, and power
  surfaces;
- launcher and setup wizard.

The Settings app proper remains an ordinary Exact app unless later evidence
shows that a particular broker-owned prompt belongs in system UI.

Each candidate needs a disposition record containing:

- producer/process boundary;
- privilege and capability set;
- boot, unlock, wake, and residency requirements;
- freeze/restart policy;
- crash and corruption containment;
- latency and resource budgets;
- accessibility/semantics authority;
- bootstrap and recovery substitute; and
- evidence class and promotion status.

No candidate becomes compositor-resident merely because it is latency
sensitive or implemented in Rust.

## Proposed containment model

The default is a **separate Exact Native process**: capability-scoped,
restartable, and unable to terminate the compositor through a Rust
`panic = "abort"` or another process-fatal failure.

Compositor embedding is a per-surface promotion. The system keyboard is the
only current candidate because LLP 0014 records a zero-IPC latency hypothesis;
that hypothesis still needs measurement. Promotion requires:

- a measured user-visible latency or correctness benefit that the bounded
  separate-process path cannot meet;
- a minimal audited in-compositor microhost;
- fault injection for malformed protocol, panic/abort, memory fault,
  exhaustion, and hang;
- tested bounded compositor restart and user-visible recovery for residual
  process-fatal faults; and
- an explicit owner decision on the imported failure domain.

Untrusted-content decoding and third-party native libraries never run in the
compositor process. CJK/IME engines, image/string decoders, notification
content, and call content remain isolated and restartable even if a narrow
presentation/input component is later embedded.

## Proposed recovery boundary

The minimal recovery UI—boot diagnostics, unlock/recovery prompts, evidence
export, and safe restart—should remain outside the Exact renderer and kernel
failure domain. It is a separate trusted computing base and does not count as
Exact Native promotion evidence.

This proposal needs reconciliation with the accepted boot/recovery and
fail-closed substrate LLPs before acceptance. A recovery implementation must
not depend on the same renderer, worker, module closure, storage path, or
failure domain it is expected to diagnose.

## Proposed no-JS motion contract

Exact's declarative motion context—transitions, recognizers, drivers,
bindings, and constraint fast paths—runs in Rust. Its custom-worklet escape
hatch uses Hermes and is unavailable to no-JS profiles. This Draft proposes
that promoted Exact Native surfaces use LLP 0008 compositor-owned motion for
the declarative case.

Acceptance would require a versioned Exact-Motion-to-LLP-0008 matrix that:

- separates declarative native features from genuinely worklet-only features;
- classifies each feature as supported, projected, degraded, or rejected;
- enumerates mandatory shell interactions, including home/task switching,
  shade/quick-settings drag, keyboard show/hide and animated hit testing,
  lock/incoming-call transitions, interruption, resize/rotation, producer
  stall, and Reduce Motion;
- supplies a native fallback or blocks promotion for every unsupported
  mandatory interaction; and
- proves matching compositor behavior for an Exact app and an Exact Native
  producer using the same descriptors.

An Expo/Fabric motion arm is required only for a release that separately
activates Expo compatibility and claims LLP 0008 motion support.

## Evidence and promotion gates

Every promoted surface must meet absolute behavioral and resource budgets.
Paired Hermes evidence is required only for a comparative Exact-versus-Hermes
claim; it is not a prerequisite for an unqualified Exact release.

The evidence ladder is:

1. a pinned real Exact producer through a supported renderer-host boundary;
2. deterministic scene, input, semantics, action-receipt, and teardown
   evidence on host;
3. no-Hermes packaging and artifact-closure proof;
4. mobile IME, accessibility, lifecycle, security, and resource evidence;
5. crash containment and tested handoff to the independent recovery
   mechanism; and
6. per-surface production promotion.

Recorded or synthetic protocol fixtures are useful rejection evidence but do
not replace a real pinned producer. A host counter does not promote a shell
surface or prove mobile behavior.

Accepted LLP 0143 defines the first bounded renderer-host vertical. Exact commit
`fc8775a9a5abed8cbcb9a64b2d4803f8cfe8ff4f` now provides the pin-local public
streaming session/action façade that its earlier revision lacked. That removes
the source/API precondition. Independent review, exact-blob owner acceptance,
and the operational grants are now recorded; exact-byte integration-input
admission, implementation, and real host evidence remain.

## Reset and release discipline

- This Draft creates no LLP 0138 workstream and authorizes no phone command.
- Core Expose/Exact releases do not wait for an Expo comparator.
- Exact Native system UI is promoted surface by surface; unsupported surfaces
  remain ordinary Exact apps, isolated producers, or existing bootstrap UI.
- Absence of evidence must narrow a claim, not be converted into a blanket
  “Exact Native shell complete” statement.

## Open questions

1. Which exact surface should be the first production candidate after the
   renderer-host boundary exists?
2. Can the separate-process keyboard path meet touch-to-character and
   show/hide budgets without compositor embedding?
3. What is the smallest in-compositor microhost that could be audited if the
   keyboard earns promotion?
4. Which accepted recovery LLP owns the independent minimal recovery UI and
   its failure-domain proof?
5. How do Exact Native semantics and witnesses commit atomically into
   Expose's authoritative semantic tree?
6. Which Exact Motion features are genuinely worklet-only, and what native
   fallback exists for each mandatory system interaction?
7. What per-surface absolute memory, startup, latency, binary-size, and energy
   budgets apply before any comparative claim is considered?

## Acceptance prerequisites

Before this Draft may move to `Accepted`:

- complete a fresh LLP 0001 review of this split document;
- reconcile the recovery proposal with the accepted boot/recovery substrate;
- retain the supported Exact streaming host-session pin needed by the first
  evidence plan (the source/API sub-prerequisite is satisfied at
  `fc8775a9a5abed8cbcb9a64b2d4803f8cfe8ff4f`; LLP 0143 host evidence remains
  pending);
- define the initial per-surface disposition schema and owner;
- define the motion mapping artifact and mandatory-interaction inventory; and
- obtain explicit owner acceptance of this document's exact reviewed bytes.
