# Expose — Current State

<!-- @ref LLP 0138#workstream-e-restore-a-trustworthy-source-of-project-state — sole mutable program-state entry point -->

**Updated:** 2026-07-30 · **Owner:** Charlie Cheever · Update this page when
program state changes; do not duplicate volatile status in the README or LLPs.

## Product thesis and public posture

Expose is a new mobile OS whose official, primary UI foundation is Exact:
Rust core, no JVM, iOS-grade interaction quality, actually open source.
Exact Native is the preferred no-JavaScript system-UI substrate to
investigate under Draft LLP 0144;
Expo/React Native is an optional secondary compatibility tier, supported only
when a release activates and proves that claim. Interim public posture
(binding per LLP 0138 Workstream F): **research and developer OS program**,
Community/developer artifacts only. Not a supported consumer phone; D6 does
not change that. A product-channel Decision is still owed, with no date
(LLP 0154 retired the dated gates).

## Governing decisions

- **LLP 0137** (Accepted 2026-07-21): mainline is the destination, not a
  bootstrap prerequisite; GKI + pinned stock-KMI vendor modules authorized for
  the Nothing 4a Pro lane under the Tier 3 fail-closed contract; one bounded
  display-island spike admissible behind gates. Its dated pivot gate was
  retired by LLP 0154; the gates themselves stand.
- **LLP 0138** (Accepted 2026-07-21): convergence reset, no longer dated.
  Two schedule-driving workstreams only. Acceptance record:
  `llp/acceptance-records/2026-07-21-llp-0137-0138-acceptance.md`.
- **LLP 0141** (Active 2026-07-25): Exact is the official, primary UI
  framework and Expo/React Native is an optional secondary compatibility
  tier. Core Expose/Exact releases do not wait on Expo conformance. Draft LLP
  0144 separately proposes the Exact Native system-UI architecture; it is not
  yet accepted.
- **LLP 0143** (Accepted 2026-07-25; terminal Outcome 2 on 2026-07-26):
  bounded Exact renderer-host counter vertical. Exact commit
  `fc8775a9a5abed8cbcb9a64b2d4803f8cfe8ff4f` now supplies the public
  streaming session/action API. Charlie accepted reviewed Plan blob
  `c0417a5ddb810bebbb71c2f82393273fde3f7535`, then approved the exact V5
  generated input bytes. The credited fail-closed runner admitted those
  sources and closures but stopped before Cargo because they contain no
  approved bootstrap-covering read/execute admission launcher. The WIP slot is
  closed; no real-producer or pixel credit was earned.
- **LLP 0147** (Accepted 2026-07-26; terminal Outcome 2 on 2026-07-26):
  separate Ubuntu-first developer-pixel tranche using the historical approved
  V5 inputs. Its offline build and real Exact Session A began successfully,
  then failed closed because Expose admitted a synthetic 29-operation
  reconnect shape while Exact's initial Ready mount batch contains exactly 30
  operations. Teardown and evidence validation passed; presenter installation
  and the attended run never began. This is a reproducible blocker, not a
  successful `DeveloperPixelProof` or LLP 0143 credit.
- **LLP 0148** (Accepted 2026-07-26; terminal Outcome 2 on 2026-07-26):
  Ready-only successor stopped before commit or remote execution when an
  independent frozen review found its accepted operation-29 literal
  (`393 x 852`) disagreed with the fixed Expose caller and candidate
  (`320 x 240`). No build, package mutation, presenter, or attended process
  began. The integrity-valid static packet is
  `docs/exact-developer-pixel-runs/20260726T183853Z-ubuntu-24.04/`.
- **LLP 0149** (Accepted 2026-07-26; terminal Outcome 2 on 2026-07-26):
  the frozen implementation review passed, the pinned integration built
  offline, and all 27 self-checks passed. Real Session A then stopped on the
  first property-order mismatch: operation 12 was Rust `contract-native`'s
  `testId="rust-counter-increment"`, while Expose's synthetic allowlist used
  the separate TypeScript encoder order and expected
  `accessibilityLabel="Increment"`. Teardown and evidence validation passed;
  presenter installation, Session B, the attended window, and device work
  never began. The terminal packet is
  `docs/exact-developer-pixel-runs/20260726T202050Z-ubuntu-24.04/`.
- Older spine: LLP 0005 (Rust), LLP 0104 (reference-phone exit criteria),
  LLP 0120 (D6 definition, pinned at acceptance), LLP 0126/0134 (bench and
  safety rules; routing owned by LLP 0138 during the reset).

## Active milestone

**D6 on-device shell** (LLP 0120) on **N-CLEAR**, terminal outcome owed but
no longer dated (LLP 0154). Passed gates on N-CLEAR: N0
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
  artifacts are wrong-build fixtures only. **The vendor route is closed as of
  2026-07-31:** Nothing told the owner it does not provide the exact
  `2601281407` service/full package to anyone, so the availability inquiry in
  increment (1) below is moot and the explicit owner choice between a complete
  `2603231635` A/B rebaseline and the host/native path is now live. See
  `docs/d6-fleet/runs/20260731T090211Z-n-clear-2601281407-exact-package-unavailable-owner-report.md`.
  A device-sourced route to the same inputs is scoped in
  `issues/20260731-device-sourced-2601281407-acquisition-probe.md`. Note that
  "no exact `2601281407` set exists locally" above holds for *complete* and for
  *N-CLEAR-sourced* but not for *exists*: a 2026-04-14 Firehose readback from
  N-SILVER, which runs the same build, covers slot-A `boot_a`, `vendor_boot_a`,
  `dtbo_a`, the `vbmeta` trio, `xbl_a`, `misc`, and metadata, missing only
  `init_boot_a` and `super`. It sits under gitignored `roms-etc/`, which is why
  it does not appear in repository searches.
- **Other blockers:** Gate A-0 remains unsigned; no N-CLEAR physical range is
  proven safe for the second sink; retained-memory persistence, no-module
  recovery-reader image/transport and serial-pinned boot transcript,
  ramoops retrieval, and genuine sink independence remain bench proofs. The
  pinned-kernel `NOMAP`/arm64 mapping path compiles, but cache/controller
  durability and bootloader non-overwrite remain unproved. The owner/operator
  was present on 2026-07-24, but no phone command was issued because these
  preconditions failed; see
  `docs/d6-fleet/runs/20260724T104053Z-n-clear-stock-kmi-item12-bench-no-go.md`.
- **Next increments:** (1) ~~optionally make a bounded availability-only inquiry
  for the exact `2601281407` full/service inputs~~ — moot; the vendor answered
  unavailable on 2026-07-31, and no adjacent build may be substituted;
  (2) complete and owner-sign Gate A-0 for the selected
  exact-build acquisition path or for a separately proposed complete
  `2603231635` A/B rebaseline; (3) only after that authorization, obtain the
  scoped inputs and complete the exact multi-root necessity audit plus sink
  provisioning/recovery proof; (4) run attended item-12 qualification; (5)
  only after owner acceptance, build and run `015` as display slot 1 of 3.
  Rebaseline is persistent, has unproven rollback, and requires its own
  capsule; adjacent-build evidence cannot carry forward.
- Pivot to a host-only product path if no qualifying D6 remains a live
  option, but is no longer triggered by a date (LLP 0154). It now needs a
  decision on the merits.

## Workstream 2: Host Rust product slice

- **Current state:** Cargo workspace landed (`product/`: scene, input,
  semantics, backend-headless, backend-drm, backend-drm-linux, backend-window, metrics,
  expose-host); the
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
- **Current Linux graphics seam:** `product/backend-drm` now consumes the
  shared product `Frame`, converts RGBA8 deterministically to XR24, bounds its
  staging allocation at 64 MiB, distinguishes tight source stride from the
  kernel-returned framebuffer pitch, provides checked copying that zeroes
  padded linear buffers, holds DRM master across multiple frames, and poisons
  the presenter after a transport failure. A dev-only integration test carries
  the Exact-adapter `Count: 0` and authenticated `Count: 1` fixtures through
  the shared renderer and this presentation seam. This is host/static evidence
  only.
- **Current injected Linux DRM core:** `product/backend-drm-linux` is an
  unsafe-free, dependency-minimal session core below that seam. It validates
  exact 68-byte mode input and immutable route/property/XR24-linear pins,
  admits two kernel-sized mapped buffers, preflights both framebuffer-specific
  full core requests, rotates the inactive buffer `0,1,0`, emits exactly one
  full real request per frame, advances state only after a matching bounded
  symbolic out-fence completion, and terminally zeroes/cleans/closes on every
  failure. Its kernel owner is injected, so the fixtures exercise request
  construction, pitch/size handling, poisoning, and lifetime without opening
  a node or issuing an ioctl. Static provenance now directly supports the
  N-CLEAR object/property IDs and out-fence and reconstructs the semantic
  `1260x2800x120vid` mode from the pinned stock DTBO; the 68-byte value remains
  derived rather than captured, and the reduced standard-property request is
  still only a proposed host profile. See
  `docs/d6-fleet/runs/20260731T075907Z-n-clear-drm-profile-static-reconstruction.md`.
  No raw fd/ioctl/mmap adapter, production N-CLEAR profile, item-12 credit, or
  physical-phone pixel claim is implemented by this slice.
- **Current host gate:** attended Ubuntu 24.04 Xfce/X11/TigerVNC run
  `20260725T051642Z` passed its exact clean static gate, frame-receiving Screen
  Sharing transport, readable `EXPOSE`/green `OK`, bidirectional movement,
  blue, yellow `ACK`, zero Escape exit, and complete teardown. This closes the
  named supported-Linux visible-backend requirement. See
  `docs/host-window-runs/20260725T051642Z-ubuntu-24.04/`.
- **Current Exact gate:** V5 successfully froze the dedicated lock, canonical
  graph, 17,847-file Cargo closure, and both native closures; Charlie approved
  those exact bytes. The pristine credited admission run then reached LLP
  0143 Outcome 2 at `SANDBOX_CAPABILITY_UNAPPROVED`: the approved lock has no
  `credited_admission` binding and both host manifests have zero admitted
  launcher roles. The durable receipt is
  `docs/exact-native-host-runs/20260726T025650Z-credited-admission-outcome2/receipt.v1.json`.
  It stopped before Cargo and does not claim a real Exact producer, new
  goldens, `WindowBackendParity`, or attended Ubuntu Exact pixels.
- **Current LLP 0147 developer-pixel gate:** the authorized transaction
  started at `2026-07-26T12:00:50.213112Z` from Expose commit `b6876a2` and
  pinned Exact commit `fc8775a9`, built offline, passed its synthetic
  self-checks, and then stopped at the earliest real Session A boundary:
  `SESSION_A_FAILED`. Static inspection proves that Exact's initial mount batch
  is a 30-operation sequence with an intentional second root `CreateView`;
  Expose's 29-operation fixture instead modeled the distinct reconnect
  snapshot. The canonical packet is
  `docs/exact-developer-pixel-runs/20260726T120228Z-ubuntu-24.04/`.
  All mutable roots, controls, units, cgroups, and processes are gone;
  `dpkg --audit` is clean and all 159 presenter packages remain uninstalled.
- **Current LLP 0148 successor gate:** its implementation stayed local and
  uncommitted. A frozen exact-hash review found the accepted Ready table used
  Exact's selection-path reference viewport `393 x 852`, while this external
  M2 transaction explicitly supplies `320 x 240`. Changing shared dimensions
  would have widened the accepted delta into Interactive, adapter, renderer,
  window, and hit testing, so execution failed closed before transfer. The
  packet above records zero remote/process/package/device activity and the
  closed 1.51-person-hour ledger.
- **Current LLP 0150 Exact gate:** the corrected Rust-order transaction passed
  all 33 self-checks and fresh Session A, including real `Count: 0` to
  authenticated `Count: 1` and clean teardown. The exact 159-package presenter
  simulation passed, but installation failed before mutation because `apt`
  could not enter UID 42 under the NNP unit. Its receipt finalizer then exposed
  a separate hardcoded-unit-user defect. The integrity-valid emergency packet
  is
  `docs/exact-developer-pixel-runs/20260727T000021Z-ubuntu-24.04/`; package
  pre/poststate, all 17,354 declared paths, `dpkg --audit`, processes, units,
  display, and port are clean. No presenter or attended pixels began.
- **Next Exact action:** implement the narrow raw Linux owner below the injected
  core around a caller-supplied `OwnedFd`, with no node opening, discovery,
  substitution, legacy fallback, or submit retry. Its conformance fixtures
  must prove exact UAPI layout, adapter-owned `OUT_FENCE_PTR` storage, fd and
  CLOEXEC validation, pending-fence uniqueness, monotonic bounded polling,
  error/timeout closure, mmap lifetime, and terminal owner closure. Cross-check
  it for ARM64 Linux without contacting a phone. A production N-CLEAR binding
  must separately admit the exact full property union and stock
  build/kernel/DTBO/slot/module/firmware identity rather than promoting the
  current reconstructed host profile. It cannot earn phone credit until LLP
  0137 item 12 and the attended physical-device boundary pass. Exact's public
  `ExternalRootSession`/action-receipt seam remains the application boundary;
  Expose must not copy Exact's private authenticated wire protocol.
- **Deferred Expo compatibility gate:** the bounded Hermes/Fabric gate in
  `docs/hermes-fabric-host-gate.md` closed under LLP 0138's permitted Outcome
  2 at 1.44 person-days. Its frozen-input verifier, read-only builder
  preflight, strict synthetic adapter/protocol, causality, synchronized
  scene/semantics, and teardown fixtures remain as a reproducible checkpoint;
  the real pinned C++ Fantom/HBC round trip is deferred. The historical
  preflight and stop record does not assert the current executor or capacity
  state of `expo-build-1000`: OCI provisioning stopped before any remote
  mutation. This gate constrains future Expo/React Native compatibility
  claims only; it does not gate core Expose, Exact, or Exact Native releases.
  Host pixels are product-slice evidence, not N-CLEAR D3/D6 or an item-12
  bypass.

## Support gates (may block either workstream)

- Stage0 runner safety gate (LLP 0138 Workstream B items 1–11): due day 3
  (≤ 2026-07-23). Write-capable payloads frozen until it passes.
- Tier 3 stock-KMI fail-closed deliverable (item 12): host transaction,
  negative-test/audit framework, runtime identity hardening, and independent
  sink candidate complete; exact-build acquisition, Gate A-0, necessity audit,
  sink provisioning, and bench qualification remain. The 2026-08-05 cutoff
  was retired by LLP 0154; the work is not late and does not convert.
- Immediate product outcome (LLP 0151): Exact/Expose pixels on the physical
  Nothing Phone through Expose-controlled Linux userspace and DRM/KMS, with no
  Android userspace in the credited pixel path. Telephony is deferred.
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
