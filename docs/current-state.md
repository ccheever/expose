# Expose — Current State

<!-- @ref LLP 0138#workstream-e-restore-a-trustworthy-source-of-project-state — sole mutable program-state entry point -->

**Updated:** 2026-07-25 · **Owner:** Charlie Cheever · Update this page when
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
  admission package, then run item-12 hardening qualification. The host
  fail-closed loader, multi-root audit compiler, runtime bootconfig/vbmeta
  checks, proof-bound reserved-memory sink framework, strict retained-record
  matcher, and same-fd recovery-reader fragment are implemented. Host tests
  and the exact ARM64 driver-object compile pass. The existing 170-module
  closure has **not** been relabelled audited.
- **Exact-build blocker:** N-CLEAR's last recorded installed system fingerprint is
  `Nothing/FroggerPro/FroggerPro:16/BQ2A.250913.001-BP2A.250605.031.A3/2601281407:user/release-keys`
  with bootimage fingerprint
  `Nothing/FroggerPro/FroggerPro:15/AQ3A.250924.001/2601281407:user/release-keys`.
  No complete exact `2601281407` OTA/boot-chain set or module-bearing roots
  exist locally or on Builders 2/3. Available `2602042215` and `2603231635`
  artifacts are wrong-build fixtures only.
- **Other blockers:** Gate A-0 remains unsigned; no N-CLEAR physical range is
  proven safe for the second sink; retained-memory persistence, no-module
  recovery-reader image/transport and serial-pinned boot transcript,
  ramoops retrieval, and genuine sink independence remain bench proofs. The
  pinned-kernel `NOMAP`/arm64 mapping path compiles, but cache/controller
  durability and bootloader non-overwrite remain unproved. The owner/operator
  was present on 2026-07-24, but no phone command was issued because these
  preconditions failed; see
  `docs/d6-fleet/runs/20260724T104053Z-n-clear-stock-kmi-item12-bench-no-go.md`.
- **Next increments:** (1) optionally make a bounded availability-only inquiry
  for the exact `2601281407` full/service inputs, with no receipt, download,
  storage, or analysis; (2) complete and owner-sign Gate A-0 for the selected
  exact-build acquisition path or for a separately proposed complete
  `2603231635` A/B rebaseline; (3) only after that authorization, obtain the
  scoped inputs and complete the exact multi-root necessity audit plus sink
  provisioning/recovery proof; (4) run attended item-12 qualification; (5)
  only after owner acceptance, build and run `015` as display slot 1 of 3.
  Rebaseline is persistent, has unproven rollback, and requires its own
  capsule; adjacent-build evidence cannot carry forward.
- Pivot date: 2026-08-19 → host-only product path if no qualifying D6.

## Workstream 2: Host Rust product slice

- **Current state:** Cargo workspace landed (`product/`: scene, input,
  semantics, backend-headless, backend-window, metrics, expose-host); the
  headless scene/input/semantics slice renders deterministically with golden
  SHA-256 hashes under `./dev check` on the hosted `ubuntu-24.04` CI runner
  (floating stable Rust; toolchain pinning tracked under Workstream D). A real
  CPU-framebuffer host window now presents the same scene and routes native
  keyboard/pointer input through the shared boundary. Local M5 macOS window
  creation and the attended keyboard/pointer observation passed at
  `2026-07-25T02:56:20Z` on scenario v1. Scenario v2 adds deterministic
  readable 5×7 glyphs and synchronized visual/semantic `OK`→`ACK` state; its
  host/static tests and attended M5 readability/input observation passed at
  `2026-07-25T03:37:58Z`. See `docs/host-window.md`.
- **Current host gate:** attended Ubuntu 24.04 Xfce/X11/TigerVNC run
  `20260725T051642Z` passed its exact clean static gate, frame-receiving Screen
  Sharing transport, readable `EXPOSE`/green `OK`, bidirectional movement,
  blue, yellow `ACK`, zero Escape exit, and complete teardown. This closes the
  named supported-Linux visible-backend requirement. See
  `docs/host-window-runs/20260725T051642Z-ubuntu-24.04/`.
- **Next gate:** the bounded Hermes/Fabric host proof in
  `docs/hermes-fabric-host-gate.md`.
  The frozen-input verifier, read-only Ubuntu builder preflight, strict
  synthetic Fabric adapter/protocol, router-issued event causality,
  synchronized scene/semantics path, and ordered teardown fixtures are
  implemented under `./dev check`. The only runtime evidence class is
  explicitly `SyntheticNonCredit`. The five-person-day ledger conservatively
  charges 1.44 days. Dependency acquisition and builds have not started:
  `expo-build-1000` has no usable OCI executor and the mandatory derived image
  cannot be built until package-install authorization is explicit. Four
  artifact identities remain `UNSET`, and a separate code fence prevents
  build-ready activation until the exact-image toolchain producer,
  source-derived dependency allowlists, and end-to-end fixture land. The real
  pinned C++ Fantom/HBC runner, descriptor freeze, Yoga mount extraction, and
  process-bound handshake remain.
  Host pixels are product-slice evidence, not N-CLEAR D3/D6 or an item-12
  bypass.

## Support gates (may block either workstream)

- Stage0 runner safety gate (LLP 0138 Workstream B items 1–11): due day 3
  (≤ 2026-07-23). Write-capable payloads frozen until it passes.
- Tier 3 stock-KMI fail-closed deliverable (item 12): host transaction,
  negative-test/audit framework, runtime identity hardening, and independent
  sink candidate complete; exact-build acquisition, Gate A-0, necessity audit,
  sink provisioning, and bench qualification remain; hard cutoff 2026-08-05.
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
