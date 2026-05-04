# 20260504T200701Z N-SILVER Keyboard Shell Wrapper Static Closure

Lane: N-SILVER
Attention: unattended
Status: source/static plus cross-lane review
Classification: display blocker refinement; no phone run

## Purpose

Classify the D6 DRM keyboard-shell wrapper before treating Pink `010` or the
wrapper command name as a fresh Silver display-start candidate. This pass used
only local source and retained documentation. It did not claim board resources,
run `adb`, run `fastboot`, touch Silver, reboot a phone, or use `say`.

## Inputs

- Source:
  `src/phase0/nothing-builtin-init/payload/expose-tool.c`
- D6 shell RCs:
  - `src/phase0/nothing-builtin-init/payload/expose-drm-rm69260-foreground-keyboard-shell-d6-clear-sgm-metadata-rootfs-target.rc`
  - `src/phase0/nothing-builtin-init/payload/expose-drm-rm69260-foreground-keyboard-shell-session-volatile-sgm-target.rc`
- Cross-lane evidence:
  - `docs/d6-fleet/runs/20260504T070911Z-n-clear-sgm-metadata-rootfs-keyboard-shell-checkpoint-004.md`
  - `docs/d6-fleet/runs/20260504T102629Z-n-clear-sgm-metadata-rootfs-usbclosure-displayfallback-xr24-fix-013.md`
  - `docs/d6-fleet/runs/20260504T104950Z-n-clear-sgm-metadata-rootfs-brightness-shell-014.md`
  - `docs/d6-fleet/runs/20260504T200111Z-n-pink-010-display-regression-note.md`
- Prior Silver closures:
  - `docs/d6-fleet/runs/20260504T032700Z-n-silver-repaint-refresh-crosslane-closure.md`
  - `docs/d6-fleet/runs/20260504T093630Z-n-silver-kms-mode-format-crosslane-closure.md`
  - `docs/d6-fleet/runs/20260504T030212Z-n-silver-displayconfig-backlight-static.md`

## Static Findings

`drm-keyboard-shell-session-nothing-ssusb-loop` is a wrapper around the already
known RM69260 display tuple and the generic keyboard shell loop:

- it opens `/dev/dri/card0`, reads resources, sets atomic/universal-plane
  client caps, then prefers the active CRTC mode before falling back to
  connector mode lookup;
- it selects XR24 unless the plane lacks XR24 and only AB24 is available;
- it creates and maps a dumb framebuffer, draws the static shell banner
  (`EXPOSE D6 SHELL`) and line-editor state into that buffer, and `msync()`s the
  mapped pixels;
- its first target atomic uses connector `62`, CRTC `164`, plane `86`, mode
  `1260x2800`, and the primer-matched connector brightness value `16383`;
- if the display opens, later line-editor redraws use only the same mapped
  buffer plus a nonblocking plane-only repaint of `FB_ID`, `CRTC_ID`,
  `SRC_*`, and `CRTC_*`;
- the host side repeatedly calls `input_force_nothing_ssusb_host()`, captures
  USB/input snapshots, polls evdev, and executes the line-editor commands
  `STATUS`, `HELP`, `ECHO`, `MARK`, `READMARK`, and `DONE`.

Those steps are useful D6 plumbing, but they do not name a new selected-RM
payload below the already-bounded KMS tuple, brightness, repaint/fd-hold,
USB-host, and input paths. The wrapper is a composition of those surfaces.

## Cross-Lane Evidence

Clear `004` localized the older wrapper boundary to `checkpoint=before_mode`
before the generic line editor opened. The later source added active-mode
preference to avoid that connector-mode lookup dependency.

Clear `013` then reached the D6 line editor with the corrected XR24 default and
again proved downstream USB/HID keyboard input, but the display path stayed
negative with:

```text
result=display_failed step=setplane_commit errno=13 connector=62 crtc=164 plane=86 target_mode=1260x2800 fb_format=XR24 draw_count=1 draw_failed=0 command_ret=0
```

Clear `014` is build-only and changes only the shell wrapper target atomic to
reuse the primer's `brightness=16383` request before fallback. It has not run,
so it does not add Silver evidence.

Pink `010` restored stock and the operator reported no visible `EXPOSE D6 SHELL`,
but retained evidence did not include the same-boot volatile
`/tmp/expose-control` display checkpoint files and pmsg did not recover the
payload lines. That evidence rules out visible shell success for Pink `010`,
but it does not distinguish primer visibility from shell-wrapper failure.

## Decision

Close the D6 keyboard-shell wrapper name as an immediate N-SILVER phone-run
source. Do not queue Silver probes for:

- `drm-keyboard-shell-session-nothing-ssusb-loop` by itself;
- a static `EXPOSE D6 SHELL` banner using the same RM69260 tuple;
- repeated line-editor redraw, `msync()`, or plane-only repaint;
- the Nothing SSUSB host-forcing loop or evdev polling as a display-start
  variable.

This closure is Silver-specific. It does not block sacrificial Pink or
integration Clear from running a static display discriminator, because those
lanes can still use operator-visible display results to separate primer,
wrapper, and keyboard phases. It only says that Silver should not spend
controlled-evidence transport on the wrapper name without a new lower payload
or retained same-boot failure signature.

## Reopen Criteria

Reopen only if future source or retained same-boot evidence names a concrete
new payload tied to connector `62`, CRTC `164`, plane `86`, selected RM69260
DSI commands, panel brightness, command-DMA line/frame progress, sustained
lower-level FPS or `num_bl_frames`, or visible text. A library/command name,
static banner text, redraw count, or USB-host/input loop by itself is not
enough.

## Next

N-SILVER remains blocked/source-only with no current display run queued. Keep
using Pink/Clear for sacrificial or integration display discriminators; Silver
should continue source review until a genuinely new lower side effect appears.
