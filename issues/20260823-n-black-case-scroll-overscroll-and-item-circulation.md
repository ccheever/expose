# N-BLACK-CASE scroll moves the surface and circulates items oddly

- Status: Open
- Date: 2026-08-23
- System: Exact direct-scroll presentation and input
- Feedback: N-BLACK-CASE rung-7b attended validation

## Problem

Candidate 012 no longer exits when a real first contact lands, and its list
does visibly respond to real drags. The owner nevertheless reported asymmetric
and surprising behavior: upward drag “kinda scrolls ok,” while downward drag
makes “the whole scrollview kinda move,” and list items “circulate in an odd
way.” The interaction approximately works, but it does not yet read as a
stable list following a held finger.

The attended trace is on Bones at
`~/expose-build/firmware/nothing-4a-pro/n-black-case-7b/bundles/20260823T234301Z-temporary-boot/`.
Its ACM log records 367 accepted scroll events, 348 accepted `moved` events,
and 396 accepted atomic DRM submissions with no explicit failure. Offsets
move through a wide negative range, so the bug is above the DRM-submit
success boundary.

## Resolution required

- Reproduce upward and downward single-contact drags with a short trace that
  correlates physical direction, logical coordinates, list offset, and any
  presentation translation.
- Keep the viewport fixed; only list content should move during ordinary
  scrolling. If elasticity is retained, bound it and spring it back without
  moving unrelated surface chrome.
- Preserve stable item order and identity at both ends of the content range;
  do not wrap or recycle visibly unless an infinite list is an explicit scene
  decision.
- Retain lossless contact capture and the candidate-012 protection against a
  first touch being consumed as DONE.
- Repeat an owner feel check on a physical phone.

@ref LLP 0157#5-direct-manipulation-scroll
