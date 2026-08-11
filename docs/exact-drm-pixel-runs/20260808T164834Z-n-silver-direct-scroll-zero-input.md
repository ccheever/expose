# N-SILVER DirectScroll zero-input validation (rung 5 prep)

**Run:** 2026-08-08T16:48:34Z

**Device:** N-SILVER, serial `00339362A000940`

**Image:** `bootimg-exactphone-n-silver-scroll-from-acm163-188`

**Image SHA-256:**
`6507b0e8ea8d409f31f2a2fdce04b5b6bbb2665b8c287e57fa091581c7aadbc4`
(exactly 100,663,296 bytes; empty kernel source diff; built on
`expose-builder-nothing` under `LC_ALL=C` from clean checkout `c2cbd0d`)

**Lineage:** known-good `acm-163`; Exact pin
`24c65ab5b6775602ecf82e17f579dc6d31ba0be5` on the `fc8775a9` streaming
lineage (direct-scroll producer `7cabccac5f`, closed-schema drag admission
`4c9752cd67`, external-worker RootKind arm `6a9c56ac13`→amended)

**Evidence directory:**
`ccheever@100.126.225.7:/home/ccheever/n-silver-scroll-188/runs/20260808T164834Z`
(staged during the run under the runner's earlier default
`~/bootimg-exactphone-n-silver-scroll-from-acm163-188/`, relocated unchanged
to the standard lineage path after the session)

## Outcome

The rung-5 DirectScroll target is armed and validated on hardware without
input. The Exact external worker mounted the `exact.native.direct-scroll`
root through the new `RustNativeDirectScroll` external-root kind, the host
accepted the initial authenticated projection through the fail-closed
`ScrollAdapter`, the 8-item list rendered through the strict DRM contract at
3x scale with the host-owned DONE control, and the touch stream waited on
genuine `fts_ts` input for the five-minute window. Zero input arrived, zero
events were accepted, and the session exited orderly to stock.

This validates the machinery only. Rung 5 completes only when the owner
holds a finger on the list and observes it follow — that attended session
uses this same staged artifact via
`/home/ccheever/n-silver-scroll-188/run-attended.sh --execute`.

## Decisive evidence

- `payload_exact_touch_begin ... run_target=direct-scroll` admitted by the
  stage0 whitelist (image-184 lesson honored; haptic and Glyph modes forced
  off for a single unambiguous success condition)
- `scroll=armed items=8 offset=48.000 region=0.000,0.000,320.000,240.000`
- `session=interactive-ready target=direct-scroll wait_seconds=300 scale=3`
- `accepted_scroll_events=0`, `missed_scroll_downs=0` — zero-input means
  zero input
- `direct_scroll_transaction_passed=yes`,
  `execution=stage0-noncredit result=passed target=direct-scroll`
- `payload_done ... failures=0`, `stage0_payload_exit ... status=0`
- clean fastboot return and stock ADB (`fastboot-reboot.txt`,
  post-run preflight)

## Latency telemetry caveat

`scroll=latency-summary frames=1 min_ms=157.311 ... measured_hz=6.357`
covers only the single initial mount-and-arm frame; `measured_hz` over one
frame is meaningless. The per-action cadence measurement that rung 5's
acceptance cares about can only accumulate during a genuine drag, so the
attended run's summary is the one that counts. The subsequent attended
attempt measured 157 ms for its one committed interaction frame (157–159 ms
per commit across this lineage) — recorded as the rung-8 starting baseline,
not a rung-5 blocker.

## Claim boundary

Stage0 noncredit. Module archive is the reviewed
`2603231635-plus-exact-2601281407-touch` closure (touch only — no haptic or
Glyph modules in this target) against installed build `2601281407`,
mismatch acknowledged. No LLP 0137 item 12, LLP 0147, or LLP 0151 credit.

## Rebase note for successor images

`main` has since reconciled the stage0 argv layout (`argv[6]=run_target`,
`argv[7]=marker_mode`) alongside the `24c65ab5b6` Exact pin. Image 188 was
built before that reconciliation and is internally consistent as built
(its expose-tool and rc travel in the same image). Any successor image in
this lineage must rebuild expose-tool, the rc, and the pinned hashes from
the reconciled layout rather than reusing this image's staged inputs.
