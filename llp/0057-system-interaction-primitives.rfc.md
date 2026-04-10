# LLP 0057: System Interaction Primitives

**Type:** RFC
**Status:** Draft
**Systems:** SDK, UX, Compositor, Performance
**Author:** Charlie Cheever / Codex
**Date:** 2026-04-08
**Revised:** 2026-04-10
**Related:** LLP 0004, LLP 0008, LLP 0010, LLP 0014, LLP 0033, LLP 0034, LLP 0046, LLP 0051, LLP 0052, LLP 0053

## Summary

This RFC proposes a public library of tuned system interaction primitives for Expose. Instead of leaving every app to rebuild common interaction machinery from scratch, the platform should ship standard high-quality primitives for things like:

- switches
- segmented controls
- sheets and detents
- pull to refresh
- context menus
- selection handles
- pickers
- common list and card interactions
- feed/list surfaces
- text-entry surfaces

The goal is to make good feel the default rather than a first-party privilege.

## Motivation

iOS feels coherent partly because so many interactions are not reinvented per app. The system ships controls and behaviors whose motion, haptics, thresholds, and accessibility behavior already feel right.

Expose already plans to own low-level motion, gestures, scroll physics, and keyboard behavior. The next step is to package those capabilities into public primitives that ordinary apps can use directly.

## Design

### Product goals

1. Common interactions should feel consistent across first-party and third-party apps.
2. The default path for app developers should already be good.
3. These primitives should sit on top of the same public APIs third parties receive.
4. The highest-value hot paths should become public primitives before they become first-party-only optimizations.

### Primitive catalog

Initial candidates:

- `Switch`
- `SegmentedControl`
- `Sheet`
- `NavigationStack`
- `PullToRefresh`
- `ContextMenu`
- `SelectionHandle`
- `SnapPicker`
- `NavigationTransition`
- `Feed`
- `VirtualList`
- `TextField`
- `MessageComposer`

The exact first set matters less than the principle that these are system-owned interaction contracts, not just visual components.

### Hot-path priority

The highest-value primitives are the ones that dominate perceived speed:

- feed and list surfaces that coordinate with LLP 0051's velocity-aware image and upload policy
- text-entry and composer surfaces that coordinate with LLP 0052's editor fast path
- sheets and navigation transitions that shape the feel of nearly every app switch and route change

Expose should prioritize these ahead of lower-leverage novelty controls. If a third-party app cannot get excellent feed scroll or excellent text entry through the public platform, the platform is missing the point.

### What the primitive owns

Each primitive should define:

- gesture behavior
- motion and interruption behavior
- haptic hooks where appropriate
- accessibility semantics
- timing and threshold defaults

Apps should customize content and style within bounds, but the interaction contract should stay legible and consistent.

### Relationship to lower-level primitives

These higher-level primitives should be built on:

- compositor-owned motion from LLP 0008
- gesture system from LLP 0033
- scroll policy from LLP 0034
- feed/image budget policy from LLP 0051 where relevant
- text-editing fast path from LLP 0052 where relevant
- haptic and synchronization services from LLP 0046 and LLP 0053

### Public-platform discipline

First-party software should use these same primitives unless a specific product need forces a temporary gap. If Expose's own apps need private interaction hooks to feel good, the platform is not ready yet.

### Measurement

The benchmark suite should eventually include a small set of primitive-level fixtures so regressions in controls are visible and owned.

## Alternatives considered

### Leave interaction quality entirely to apps

Rejected. That produces inconsistency and wastes the stack-control advantage Expose is trying to exploit.

### Private first-party interaction components only

Rejected. That would undercut the platform thesis.

### Ship primitives as a standalone library without compositor integration

Rejected. The value of these primitives comes from deep integration with gesture arbitration (LLP 0033), haptic feedback (LLP 0046), cross-modal synchronization (LLP 0053), and compositor-owned motion (LLP 0008). A standalone library without those hooks would be just another component kit — well-styled but not fundamentally better-feeling than what React Native or Flutter already provide.

## Implementation plan

### Phase 1

- Define a candidate primitive set and ownership boundaries.
- Build a few flagship primitives on top of existing motion and gesture work, prioritizing sheets/navigation plus one feed/list primitive and one text-entry primitive.

### Phase 2

- Dogfood them in first-party apps.
- Add haptic and accessibility integration.

### Phase 3

- Stabilize the public SDK surface.
- Expand the primitive set based on benchmark value and real app usage.

## Open questions

1. Which primitives most strongly influence users' perception of platform quality?
2. How much visual customization should be allowed before the interaction contract stops feeling system-like?
3. Which primitives should be fully cross-platform for Expo, and which should be Expose-specific enhancements?
