# Stage0 DONE control obscures the compact text keyboard

- Status: Open
- Date: 2026-08-24
- System: Stage0 Exact text-input presentation and input
- Feedback: N-BLACK rung-12 attended evaluation

## Problem

The host-owned orange DONE control overlaps the focused text-input keyboard in
the current `320x240` logical Stage0 viewport. The owner completed the required
`A D A`, DEL, A transaction, but reported: “The DONE obscures the keyboard.”
The overlap makes the already-dense keyboard harder to read and risks an
accidental completion tap while aiming for a key.

## Resolution required

- Reserve non-overlapping geometry for the host completion control whenever a
  privileged keyboard surface is visible.
- Keep DONE visually and semantically distinct from Exact-owned field and key
  actions.
- Add render and hit-test assertions proving no intersection between DONE and
  every visible keyboard key at all supported Stage0 viewport sizes.
- Re-evaluate the control as part of the full-screen Stage0 surface tracked in
  `issues/20260823-stage0-fullscreen-feel-surface.md`.

Evidence:
`/Users/ccheever/n-black-rung12-001/runs/20260824T052613Z` on Bones.

@ref LLP 0157#12-on-screen-keyboard
