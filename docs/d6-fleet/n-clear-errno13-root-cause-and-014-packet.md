# N-CLEAR `errno=13` Root Cause and Attended-Session Packet (015)

<!-- @ref LLP 0138#workstream-a-close-or-pivot-d6 — display experiment packet for the first reset-window attended session -->

**Date:** 2026-07-21 · **Revised:** 2026-07-23 · **Author:** Claude
(host-side static analysis; no phone run) · **Status:** display experiment
ready, blocked behind LLP 0137 item-12 qualification

## Root cause of `setplane_commit errno=13` (runs 007/010/011/013)

The D6 shell wrapper's display failure is a **DRM master-ownership race with
the SGM primer's lingering child**, not a framebuffer-format or
brightness-request problem.

Mechanism, with code evidence (file/line refs against
`src/phase0/nothing-builtin-init/payload/expose-tool.c`, sha256
`bbce6904ac6abe37590dec3d103f10ba0617efb73cfc3dd8e4082f09f289e930`):

1. The recipe (`expose-drm-rm69260-foreground-keyboard-shell-d6-clear-sgm-metadata-rootfs-target.rc`,
   sha256 `d31ecb413d2467dc53314fcd5dfb52668711fc36573f734ddd0c67f7ffa37feb`,
   matching the built 014 capsule's `payload_rc_sha256`) runs the SGM primer
   `drm-target-smoke … brightness-16383-postmin` (recipe line 49) and then the
   shell wrapper `drm-keyboard-shell-session-nothing-ssusb-loop` (recipe line
   61) sequentially in one interpreter process.
2. The primer's `target-atomic-child-nonblock` path (expose-tool.c:18817)
   forks a child that performs the real commit **on the inherited DRM fd**,
   reports through a pipe, then **stays alive holding that fd for
   `hold_seconds`** (6 s in this recipe) — `sleep(hold_seconds)` then
   `close(fd)`/`_exit` at expose-tool.c:19094–19105. Holding the fd is what
   keeps the frame latched (the visible "EXPOSE D3, then black" the operator
   reported in 010/011: black = child exit releasing the state).
3. The primer *parent* reaps the child only with `waitpid(..., WNOHANG)`
   (three sites, expose-tool.c:19141–19152) and **returns while the child is
   still alive** (`child_pending` is even a summary field). The recipe
   advances within milliseconds.
4. The shell wrapper then opens its **own second fd** on `/dev/dri/card0`
   (expose-tool.c:19759). Because the primer child's file still holds DRM
   master, the shell fd is created non-master — and the codebase never calls
   `DRM_IOCTL_SET_MASTER`/`DROP_MASTER` anywhere (zero grep hits), so the
   shell fd **remains non-master forever**, even after the child exits.
5. Every master-required modeset ioctl on that fd therefore returns `EACCES`:
   atomic test (`atomic_test errno=13`, run 007), atomic plane-only, and
   legacy `SETPLANE` (`setplane_commit errno=13`, runs 010/011/013), after
   which the wrapper falls back to `shell_only` (keyboard positive, display
   dark) — exactly the recorded outcomes.

`EACCES` (13) is the DRM "not master" errno; a malformed request on a master
fd would return `EINVAL`, which is what the closed video-kickoff branches in
`docs/nothing-phone-4a-pro-display-path-decision.md` produced. The two
failure families are distinct.

## Why 014 as-built does not fix it

Ladder `014` (capsule
`docs/d6-fleet/runs/20260504T104950Z-n-clear-sgm-metadata-rootfs-brightness-shell-014.md`)
only changes the shell's display *request* — full connector/CRTC/plane atomic
with the primer's `brightness=16383` (expose-tool.c:19715–19717). The request
still goes out on the same **non-master** fd, so it will fail
`atomic_test errno=13` identically, and its recorded disproof ("closes the
nearest difference between primer and shell") would be a **false negative**:
the commit never reaches request validation. Do not run 014 unchanged; the
lane doc's "run staged 014" next-step predates this analysis.

## Minimal fix (both sides; either alone suffices, do both)

1. **Shell wrapper takes master:** in
   `cmd_drm_keyboard_shell_host_action_loop`, after the open loop
   (expose-tool.c:19757–19767), add a bounded `set_master` step: retry
   `ioctl(fd, DRM_IOCTL_SET_MASTER, 0)` at 1 s intervals up to the existing
   `wait_seconds` budget, writing a checkpoint (`before_set_master` /
   `after_set_master` / `set_master_failed_shell_fallback`) with `waited` and
   `errno`. It succeeds as soon as the primer child exits (≤ `hold_seconds`).
2. **Primer restores sequential contract:** in the `target-atomic-child-*`
   parent path, replace the final `WNOHANG` poll with a bounded blocking reap
   (up to `hold_seconds + 15` s) so `drm-target-smoke` does not return while
   its child still holds the master file; log `child_reaped=1/0`.

Both changes are ~20 lines in `expose-tool.c`; the recipe needs no change
except a new label. Rebuild is mandatory anyway: current `expose-tool.c`
(`bbce6904…`) differs from 014's recorded `source_tool_sha256` (`761ddce7…`).

## As-staged (2026-07-21)

- The shell-wrapper `set_master` fix (option 1) is **landed** in `main`
  (`expose-tool.c`, commit `e6637ce`; the primer-parent reap change of option 2
  was intentionally NOT taken — see the implementation note at the end of this
  doc). Either side alone suffices per the analysis.
- The modified `expose-tool.c` was **compiled on `expose-builder-nothing`**
  with the canonical build recipe (`aarch64-linux-gnu-gcc -static -Os -s -Wall
  -Wextra -DEXPOSE_ENABLE_PMSG_EVIDENCE=1`): produces a valid static ARM
  aarch64 binary, no new warnings (`DRM_IOCTL_SET_MASTER` resolves). The one
  `-Wformat-truncation` note is pre-existing code at line 7134, unrelated to
  this fix, and non-fatal (`-Werror` is not set).
- `expose-builder-nothing:/home/ccheever/projects/expose-clean-main` is
  fast-forwarded to accepted `main` (`4a32952`, `repo_dirty=no`) with both the
  set_master fix and the Workstream B safety gate present. The Workstream B
  items 1–11 gate is met, so the `015` build precondition is satisfied.
- **Remaining before `015`:** complete and review the Nothing-specific
  stock-KMI admission package described in
  `stock-kmi-item-12-host-preflight.md`, then pass its attended
  hardening-qualification run. The host loader and audit compiler do not by
  themselves make the current 170-module closure audited. Only after that
  gate passes may the session build the `015` image from clean-main (label
  `brightness-shell-setmaster-015`, recipe otherwise unchanged) and run it on
  N-CLEAR. The builder mechanically rejects a write-capable/D6 payload unless
  the supplied manifest is creditable.

## Experiment packet: `brightness-shell-setmaster-015`

Per LLP 0138 §Experiment budget this consumes **display slot 1 of 3**.

- **Current evidence:** N-CLEAR has N0/E1/S1/D4 proven (run 011, marker
  `CLEARD6`); shell display blocked only by the EACCES chain above; primer
  path transiently lights the panel in the same boot (010/011).
- **Hypothesis:** with the shell fd holding DRM master, the 014-style full
  atomic + `brightness=16383` request from the shell wrapper either (a)
  lights the shell surface (D6 display path open), or (b) fails with a real
  driver errno (`EINVAL` family) that finally discriminates the shell request
  from the primer request on equal footing.
- **One meaningful factor varied:** DRM master ownership of the shell fd
  (request shape already matched by 014's brightness bridge).
- **Artifacts:** after item 12 passes, rebuild
  `bootimg-d6-clear-rm69260-keyboard-shell-sgm-metadata-rootfs-brightness-shell-setmaster-015`
  from clean `main` on the Nothing builder using the reviewed creditable
  manifest (record `boot_img_sha256`,
  `payload_tool_sha256`, `payload_rc_sha256`, `source_tool_sha256`,
  `repo_commit`, `repo_dirty=no`); recipe unchanged except label; kernel
  unchanged (`replacement_kernel_sha256`
  `c9d82355583afc47a58ec457cc63763a3df7f144b695f1d67e121a484f5f9fff`).
- **Proof signals:** `after_set_master` checkpoint with `errno=0`; then
  either `display_open*` result with operator-visible `EXPOSE D6 SHELL` and
  echoed keys (upgrade toward D6 integrated revalidation), or a non-EACCES
  commit errno recorded at `atomic_test` (root-cause discrimination
  achieved).
- **Disproof signals:** `set_master` still failing `EACCES/EPERM` after the
  full wait budget (something other than the primer child holds master —
  enumerate open fds next), or `atomic_test errno=13` recurring after
  `after_set_master errno=0` (master model wrong; escalate to
  fd-inheritance audit).
- **Operator/device:** N-CLEAR serial `00339362A001843` only (LLP 0126
  serial pinning); Mac + powered-hub keyboard topology from run 011; claims
  per LLP 0134 (`operator`, `this-mac-usb`, `powered-hub-keyboard`,
  `metadata-destructive-write`, `nothing-destructive-write`).
- **Recovery:** identical envelope to 011/013 — temporary boot, no slot
  flash; on failure fastboot reboot to stock slot `_a`; stock fingerprint
  reference in the lane doc; EDL path per LLP 0113 remains the deep fallback.
- **Evidence:** standard capsule + `shell-display.txt` checkpoints (now
  including the `set_master` steps), `kmsg`, pmsg markers, HID marker stream,
  post-run readback; file under `docs/d6-fleet/runs/`.
- **Session ordering:** per the acceptance record's owner sequencing note,
  the session first runs the Workstream B item-12 hardening-qualification
  validation; 015 proceeds in the same session only after that gate passes.
  Workstream B items 1–11 are implemented and tested; item 12 is now the
  remaining module-admission gate. Qualification evidence must cover the
  exact kernel, slot, boot chain, firmware, parameters, autoload seal,
  taint, reset/safe-halt behavior, and both independent pre-UFS sinks.
- **Decision changed:** proof (a) converts the reset's Workstream A to
  integrated D6 revalidation + reproduction planning; proof (b)/disproof
  routes the remaining budget (slots 2–3) at the true video-kickoff
  discriminator with master held, or toward the LLP 0137 stockcert-oracle
  evidence run; two burned slots without discrimination triggers the
  pivot-preparation default (host-only product path).

## Implementation note (2026-07-21, as-landed)

The wrapper-side fix is implemented in `expose-tool.c` (`step = "set_master"`:
bounded 30x1s `DRM_IOCTL_SET_MASTER` retry after open, with
`after_set_master` / `set_master_failed_continue` checkpoints, and
continue-on-failure so the downstream errno discriminator is preserved). The
primer-parent bounded-reap variant discussed in the analysis was deliberately
NOT applied: historical recipes rely on the parent returning during the
child's hold window for during-hold parent-side sampling, and changing reap
semantics would silently alter their evidence timing. The 30-attempt budget
outlasts the recipe's primer hold instead; if attempts exhaust with
persistent failures, the fd-holder enumeration branch in the disproof table
applies unchanged.
