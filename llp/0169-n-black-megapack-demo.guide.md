# LLP 0169: The N-BLACK Megapack Demo

**Type:** Guide
**Status:** Active
**Systems:** Product, Demo, Exact Native, Boot, Display, Input, Audio, Wi-Fi, Haptics, Glyph
**Author:** Charlie Cheever / Claude
**Date:** 2026-10-06
**Related:** LLP 0126, LLP 0157, LLP 0162, LLP 0163, LLP 0166, `scripts/megapack/`

## Summary

Every native capability in the LLP 0157 ladder was proven in its own
diagnostic image, usually on a different phone. The megapack is one
temporarily booted Expose image for one phone, **N-BLACK**
(`003383658003733`, installed build `2603231635`, Bones USB `2-1.2`), with an
on-screen launcher ("Expose") that a visitor can tap through: Tap & Feel
(haptic + Glyph on every accepted tap), Scroll (direct-manipulation list with
fling), Type (on-screen keyboard), Sound (speaker chime), Wi-Fi (live HTTPS
fetch), plus Camera and Cellular tiles that are present but not yet wired.

It was assembled on 2026-10-05/06 for a visiting Nothing executive. No
partition is written: the runner `fastboot boot`s the image and returns the
phone to stock Android when the session ends.

## Why N-BLACK

Its installed build, module archive, boot donor and the AGM audio userspace
all come from the same `2603231635` release, so no mixed-build compromise is
needed, and the newest native UI work (rung 6 fling, rung 12 keyboard) was
already proven on it. Native cellular data and SMS are proven only on N-CLEAR
over Verizon (LLP 0157 §17, §17c); porting them to T-Mobile on N-BLACK is the
open follow-up, which is why the Cellular tile is not wired.

## Using it

On Bones, with N-BLACK on stock Android:

```sh
cd ~/megapack-runner
BOOT_IMAGE=$HOME/n-black-megapack/images/<n>/boot.img \
EXPECTED_IMAGE_SHA256=<sha256> \
WIFI_CREDENTIALS=$HOME/.expose-wifi/apt.cred \
  ./run-n-black-megapack.sh --execute
```

- The launcher appears ~30–40 s after the command starts. Audio reports
  Ready ~75 s after boot; Wi-Fi connects ~20–30 s after the launcher.
- **Exit** on the launcher ends the session; the bridge then sends `reboot`
  over the stage0 console and the phone is back on stock Android within
  seconds. Capped test images end themselves (`LAB_MAX_SECONDS`).
- The phone stays on its USB cable: the temporary boot, the console and the
  Wi-Fi credential handoff all use it.
- Wi-Fi credentials are a mode-0600 two-line file (SSID, passphrase) under
  `~/.expose-wifi/` on Bones, derived from `~/Dropbox/APIKeys/wifi.md`. Only
  the derived PMK crosses the cable; nothing secret is logged.
- Evidence lands in `~/n-black-megapack/runs/<UTC stamp>/` (`acm.log` is the
  whole console; `summary.txt` counts taps, Glyph pulses and flings).

The Android-hosted Expose apps from LLP 0166 (Expose List Bench, Expose Heavy
List, the Daily mail app) are installed on the same phone and make the
120 fps list-scrolling point in stock Android; they are a different claim (our
renderer, Android's OS) and should be presented as such.

## How it is built

The pipeline is the ACM-163 knob pipeline (LLP 0157 rung 4/5) extended on the
builder-local branch `megapack/n-black` → `megapack/integration` (Builder 3,
`~/projects/expose-megapack-int`):

- `scripts/build-nothing-phone-nblack-megapack-from-acm163.sh` takes
  `HOST_BINARY`, `RUN_TARGET`, `EXTRA_STAGE_DIRS` (stage = `SHA256SUMS`,
  `root/`, `modules.load`, `payload.rc`) and `LAB_MAX_SECONDS`.
- Capability bring-up (audio, Wi-Fi) runs in background fragments started
  once the host reports `session=interactive-ready target=lab`
  (`spawn-rc-background`), so the first frame never waits for a DSP.
- Sidecars talk to the host through files under `/run/expose-lab`
  (`requests/<seq>-<action>`, `status/<action>`); the protocol is documented
  next to the host source as `LAB_SIDECAR_PROTOCOL.md`.
- The lab host (`EXPOSE_RUN_TARGET=lab`, `EXPOSE_LAB_SURFACE=portrait`) lives
  in `~/megapack/host-001` on Builder 2 (branches `portrait-fast` →
  `lab-scroll-fix` → `lab-review-fixes` → `lab-feel`).

Decisions that are not obvious from the code:

- **Portrait 420×933 at 3×**, CPU-scaled and swizzled straight into the
  1260×2800 XR24 scanout, with a retained raster for the list. The proven KMS
  commit path is unchanged. The legacy 320×240 surface remains the default for
  other targets.
- **Scroll uses the LLP 0163 cadence** (predicted present first, worker proof
  every 30th interior move and at gesture boundaries). In the lab a
  reconciliation mismatch re-renders authoritatively and continues instead of
  ending the session; non-lab targets still fail closed.
- **Fling is capped at 1.2 s and never blocks input**; a new touch cancels it,
  the settled offset is committed to the worker, and only the list layer moves.
- **Haptic and Glyph feedback run off the input thread** (single-slot worker,
  identical ioctls/values), which took per-key Type latency from ~440 ms to
  ~19 ms in the harness.
- **Audio readiness is signalled by the recipe**, not by the bring-up process
  exiting: the bring-up keeps its daemons as children and never exits.
- **The payload ceiling is separate from the lab cap**: stage0's
  `EXPOSE_STAGE0_CONTROL_SECONDS` also bounds the payload, so the demo image
  raises it and relies on Exit plus the bridge's `reboot`.

## What the phone has shown (2026-10-06)

| Capability | Result on N-BLACK |
| --- | --- |
| Boot to launcher, return to stock | yes, every run |
| Haptic on each tap | felt by the owner (F0 1732–1737, in range) |
| Glyph on each tap | seen by the owner (controller `0x21` on this unit) |
| Full-screen portrait launcher | yes (images 030, 050) |
| Wi-Fi association + DHCP | yes (images 030, 050) |
| Scroll | crashed and was sluggish in 011; fixed in the v2–v4 hosts, awaiting hands-on confirmation |
| Sound | bring-up completes and readiness fires (050); audible chime awaiting hands-on confirmation |
| HTTPS fetch on tap | awaiting hands-on confirmation |
| Camera, Cellular | not wired |

Update this table as runs confirm or refute each row.

## Follow-ups

- Wire Camera (LLP 0157 §16; needs an image view in the lab host) and
  Cellular/SMS on T-Mobile (§17c/§17e; CLAT for IPv4, SMS-over-IMS).
- Bring the megapack branches from the builders into `main` (the builder-local
  branches are the source of truth until then).
- LLP 0166 §Summary says the phones have no Expose boot path or display of
  their own; that predates LLP 0157 rungs 1–17 and should be corrected.
- A cold-boot (7b-style `boot_a`) megapack would remove the cable, but needs
  explicit owner authorization for N-BLACK (LLP 0162 authorizes N-BLACK-CASE
  only).
