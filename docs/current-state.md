# Expose — Current State

<!-- @ref LLP 0138#workstream-e-restore-a-trustworthy-source-of-project-state — sole mutable program-state entry point -->

**Updated:** 2026-07-23 · **Owner:** Charlie Cheever · Update this page when
program state changes; do not duplicate volatile status in the README or LLPs.

## Product thesis and public posture

Expose is a new mobile OS built around Expo technologies: Rust core, no JVM,
iOS-grade interaction quality, actually open source. Interim public posture
(binding per LLP 0138 Workstream F): **research and developer OS program**,
Community/developer artifacts only. Not a supported consumer phone; D6 does
not change that. A product-channel Decision is due by 2026-08-19.

## Governing decisions

- **LLP 0137** (Accepted 2026-07-21): mainline is the destination, not a
  bootstrap prerequisite; GKI + pinned stock-KMI vendor modules authorized for
  the Nothing 4a Pro lane under the Tier 3 fail-closed contract; one bounded
  display-island spike admissible behind gates; 2026-08-19 pivot gate.
- **LLP 0138** (Accepted 2026-07-21): convergence reset through 2026-08-19.
  Two schedule-driving workstreams only. Acceptance record:
  `llp/acceptance-records/2026-07-21-llp-0137-0138-acceptance.md`.
- Older spine: LLP 0005 (Rust), LLP 0104 (reference-phone exit criteria),
  LLP 0120 (D6 definition, pinned at acceptance), LLP 0126/0134 (bench and
  safety rules; routing owned by LLP 0138 during the reset).

## Active milestone

**D6 on-device shell** (LLP 0120) on **N-CLEAR**, terminal outcome due
2026-08-19 (reproduction tail to 2026-08-26). Passed gates on N-CLEAR: N0
(PID-1 stage0), E1 (same-boot ACM+HID control), S1 (rootfs persisted through
stock recovery), D4 (USB keyboard + all four shell commands, run `011`,
2026-05-04). Missing: **D3 visible display on the integrated shell path**.

## Workstream 1: N-CLEAR D6 closure or pivot

- **Current blocker:** RM69260 video-kickoff — KMS commits accept and latch
  (connector 62 / CRTC 164 / plane 86) but `num_bl_frames=0`, no VSYNC, RM
  engines off (`docs/nothing-phone-4a-pro-display-path-decision.md`). The D6
  shell wrapper's `errno=13` is **root-caused and fixed in code**
  (2026-07-21): the wrapper's second DRM fd was never master; a bounded
  `DRM_IOCTL_SET_MASTER` retry now lands master before commits. Ladder `014`
  is superseded (it would have false-negatived); the session runs
  **`brightness-shell-setmaster-015`** — packet:
  `docs/d6-fleet/n-clear-errno13-root-cause-and-014-packet.md`.
- **Next gate:** complete and review the Nothing-specific Tier 3 stock-KMI
  admission package, then run item-12 hardening qualification in the first
  attended bench session. The host fail-closed loader and multi-root audit
  framework are implemented, but the existing 170-module closure has **not**
  been relabelled audited. A creditable manifest still requires the exact
  boot-chain inventory, empirical necessity evidence, and proof of two
  independent pre-UFS evidence sinks. See
  `docs/d6-fleet/stock-kmi-item-12-host-preflight.md`.
- **Blocked on:** the creditable item-12 inputs above, followed by operator
  availability + N-CLEAR attached to its pinned Mac (LLP 0126). The builder
  refuses a write-capable/D6 payload with a qualification-only manifest.
- **Next increments:** (1) curate and review the exact stock-KMI package;
  (2) attended item-12 qualification; (3) only after that gate passes, build
  and run `015` as display slot 1 of 3.
- Pivot date: 2026-08-19 → host-only product path if no qualifying D6.

## Workstream 2: Host Rust product slice

- **Current state:** Cargo workspace landed (`product/`: scene, input,
  semantics, backend-headless, backend-window (stub), metrics, expose-host);
  the headless scene/input/semantics slice renders deterministically with
  golden SHA-256 hashes under `./dev check` on the hosted `ubuntu-24.04`
  CI runner (floating stable Rust; toolchain pinning tracked under
  Workstream D).
- **Next gate:** the bounded 5-person-day Hermes/Fabric gate; then a real
  host window in `backend-window`.

## Support gates (may block either workstream)

- Stage0 runner safety gate (LLP 0138 Workstream B items 1–11): due day 3
  (≤ 2026-07-23). Write-capable payloads frozen until it passes.
- Tier 3 stock-KMI fail-closed deliverable (item 12): host implementation and
  negative-test framework complete; Nothing-specific audit and bench
  qualification remain; hard cutoff 2026-08-05.
- CI + `./dev check` (Workstream D): first mandatory gate on `main`.

## Evidence and recovery

- Display evidence: `docs/nothing-phone-4a-pro-display-path-decision.md`
- Fleet/lane evidence: `docs/d6-fleet/` (board frozen 2026-05-11; being
  replaced by a structured manifest per LLP 0138)
- D6 demo/reproduction contract: `docs/d6-on-device-shell-demo.md`
- Recovery: LLP 0113 (Pink field guide), LLP 0103; per-lane recovery notes in
  `docs/d6-fleet/lanes/`
- Machines/bench: LLP 0126 (private operator detail:
  `docs/build-infrastructure.md` — do not publish)
