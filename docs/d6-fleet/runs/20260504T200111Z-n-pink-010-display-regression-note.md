# 20260504T200111Z N-PINK 010 Display Regression Note

Lane: `N-PINK`
Attention: unattended analysis; no phone command
Status: successor prep after visual-negative 010

## Inputs

```text
run_result=docs/d6-fleet/runs/20260504T193440Z-n-pink-volatile-xr24-trace-brightness-010-host-pass-visual-pending.md
final_intake=/Users/ccheever/expose-build/firmware/nothing-4a-pro/n-pink-volatile-intake/20260504T195327Z/summary.txt
review_dir=/Users/ccheever/expose-build/firmware/nothing-4a-pro/pink-windows-bench-review/20260504T193440Z
local_zip_sha256=8781ffecfefa05984d495bbd91c84b77b5f8f04be7d1709f0d631203bcc80873
boot_img_sha256=4a2cecd4472487fa89370c01b7c8f3cd0f8429d70f860c679b4a7791ca0d31c8
payload_rc=src/phase0/nothing-builtin-init/payload/expose-drm-rm69260-foreground-keyboard-shell-session-volatile-sgm-target.rc
```

## Findings

- `010` is recovery-positive only. The Windows drill flashed the expected
  probe, observed fastboot return, restored stock `boot_a`, and verified stock
  Android, but the operator reported no visible `EXPOSE D6 SHELL`.
- The evidence zip is not a same-boot display transcript. It contains Windows
  flash/fastboot/restore evidence and stock Android pre/post captures, but it
  does not retain `/tmp/expose-control` files such as
  `shell-display.txt`, `shell-host-current.txt`, `shell-host-trace.txt`,
  `shell-summary.txt`, or `shell-transcript.txt` from the probe boot.
- The artifact had both stage0 and payload pmsg evidence enabled
  (`native_init_stage0_pmsg_evidence=1`,
  `payload_cflags=-DEXPOSE_ENABLE_PMSG_EVIDENCE=1`), but the post-restore
  marker filter did not recover `EXPOSE-STAGE0-PAYLOAD` lines. This matches
  the known LLP 0120 weakness: Pink/Windows pmsg/logcat retention is not
  reliable enough to explain a failed fastboot-return display attempt.
- The RC places a D3-style SGM primer before the D6 shell wrapper:
  `drm-target-smoke ... brightness-16383-postmin`, then
  `drm-keyboard-shell-session-nothing-ssusb-loop ...`. The operator report
  only rules out a visible D6 shell; without retained probe checkpoints, it
  cannot distinguish "primer visible then shell failed" from "no useful display
  during the probe."

## Successor Shape

Do not rerun `010` unchanged, and do not promote metadata/rootfs `011`.

The next Pink artifact should be a display discriminator before it is a D6
attempt:

- keep the installed `boot_a`/Windows restore shape and expected fastboot return;
- do not enter the USB-host line editor or force SSUSB host in the first
  discriminator;
- render a long-held static `EXPOSE D6 SHELL` / `PINK DISPLAY` banner using the
  same connector `62`, CRTC `164`, plane `86`, `1260x2800`, `XR24`, and
  `brightness=16383` path;
- make the operator/camera result the proof signal, because current retained
  host evidence cannot recover the volatile display checkpoint files;
- only after that static D6 banner is visible should a successor reintroduce
  the USB-host keyboard shell.

If a future Pink run still needs same-boot internals after a fastboot-return
probe, it must first add a proven retained channel for display checkpoints.
Pmsg alone is not enough unless the collector proves those lines are visible
after stock restore.

## Gate

N-PINK remains blocked at the visible keyboard-shell gate. The prepared
metadata/rootfs `011` artifact remains build-only and must not be staged or run
until a distinct volatile visible shell path passes.
