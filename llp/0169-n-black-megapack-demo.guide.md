# LLP 0169: The N-BLACK Megapack Demo

**Type:** Guide
**Status:** Active
**Systems:** Product, Demo, Exact Native, Boot, Display, Input, Audio, Wi-Fi, Haptics, Glyph
**Author:** Charlie Cheever / Claude
**Date:** 2026-10-06
**Revised:** 2026-10-06 (all three phones validated; flash kit; root causes)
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

## What the phones have shown (2026-10-06)

Final cable-free images (`final-<phone>-cold-diag`: same composition as the
flashed images plus the stage0 console and a 120 s self-return) on each phone,
unattended, 06:57–07:05 PT:

| Capability | N-BLACK (12 GB, 2603231635) | N-BLACK-CASE (8 GB, EEA 2604241447) | N-SILVER (12 GB, 2601281407) |
| --- | --- | --- | --- |
| Launcher, present mode A + pipeline | yes | yes | yes |
| Haptic + Glyph armed | yes (`0x21`) | yes (`0x21`) | yes (`0x20`) |
| Sound Ready | yes | yes | yes |
| Wi-Fi from baked credentials (N-CLEAR hotspot) | yes | yes | yes |
| Native T-Mobile LTE + SNTP + HTTPS fetch | yes | registering at cap | yes |

The owner's hands-on with those images found "Wi-Fi didn't work, cellular
didn't work": bring-up took 1–1.5 min and only started on a tile tap. Two
fix rounds followed (NET, then NET2, source `881acf73`):

- Wi-Fi and LTE now connect at boot, a tap queues behind bring-up, the Wi-Fi
  tile fetches automatically, and the launcher shows a connectivity line.
- Exit asks "Restart Expose?" first. On a flashed phone Exit only reboots,
  and the phone comes back into Expose.
- LTE fetches retry DNS. The first query over a fresh rmnet link returned
  `EAGAIN` ("DNS response failed: Resource temporarily unavailable").
- Audio starts before networking. Before this, sound sat at "Starting
  audio…". Each network stage waits up to 20 s on `/run/expose-lab/audio-ready`.

`final3-*-cold-diag` results, unattended, at 10:35–10:45 PT, with no taps:

| | N-BLACK-CASE | N-SILVER |
| --- | --- | --- |
| Sound Ready | yes | yes |
| Wi-Fi auto-fetch | 1367 ms | 1945 ms |
| LTE (T-Mobile) HTTPS fetch | 1619 ms | 3989 ms |

`final3-*-cold` (no stage0 console, no self-return) went to `boot_a` on
N-BLACK-CASE and N-SILVER at 10:43 PT.

Then the extras. The owner tried the extras test image on N-BLACK. Brightness
(25/50/75/100 %) worked perfectly. Flashlight reported "unavailable": the
tile looks for a torch LED sysfs node, but in this boot the camera stage
reaches the flash only through the `cam-flash-dev` V4L subdevices. Final5 is
final3 with the extras host, minus the Flashlight tile (host `lab-final5`
`2da18239`, sha `90af7e6a…`). Its unattended `final5-nblack-cold-diag` run on
N-BLACK (11:20 PT) passed: Wi-Fi 1961 ms, LTE 4007 ms, sound Ready, haptic
and Glyph armed. `final5-*-cold` was flashed to `boot_a` on all three phones by 11:26 PT,
but **none of the cable-free images boots**. See
`issues/20261006-megapack-cable-free-mode-boot-failure.md`. Stock `boot_a`
was restored on all three. The demo runs as a temporary boot of uncapped
images: the tethered `final5-nblack`, and uncapped copies of the cold-diag
images (`final5-nblackcase-backup`, `final5-nsilver-backup`). After the
launcher appears they keep running with the cable unplugged. N-BLACK-CASE and N-SILVER were already in the bootloader, so they
were reflashed with `scripts/megapack/flash-from-fastboot.sh`.

The UI is drawn on the CPU at 420×933 and scaled 3× by the display
controller, so it looks softer than Android at the native 1260×2800. Rung 15
(LLP 0157) proved Turnip composition on the Adreno 722, but there is no
native-resolution GPU raster or zero-copy scanout path yet.

Earlier hands-on and unattended evidence on N-BLACK: haptics and Glyph felt
and seen by the owner; chime audible; Wi-Fi fetch over HTTPS after NTP; a
20-minute autopilot soak with 5,956 taps and zero reconcile mismatches;
camera bring-up reaches Ready (photo capture still to be confirmed by hand).

Present path, measured by the autopilot on N-BLACK (120 s each): legacy
CPU-scaled 1260×2800 copy into a write-combined dumb buffer p50/p95/max
82.7/88.3/97.3 ms; display-controller 3× scaling (mode A) 16.7/23.8/25.6 ms;
mode A + pipelined commits 15.4/16.9/19.1 ms. Cached DMA-heap scanout (mode B)
failed at startup (CreateDumb) and is unused.

Root causes worth remembering:

- **ramoops on the 8 GB phone.** The `ramoops.mem_address=0xaffbff000`
  reservation is valid on the 12 GB units and kills N-BLACK-CASE (8 GB) before
  init; bisection (a, b1–b4) isolated it. No megapack image carries it.
- **Wi-Fi on phone hotspots.** The rung-13 WPA2-PSK-only supplicant config
  cannot join WPA2/WPA3 transition hotspots reliably; the V3 credential frame
  carries the passphrase for SAE and falls back to the proven WPA2 config if
  the SAE config will not start. Stage helpers must reopen `/dev/ttyGS0`: the
  USB ACM gadget re-enumerates ~10 s into every session, so inherited console
  descriptors go dead.
- **Clock.** Natively booted Expose starts near the epoch; TLS needs SNTP over
  Wi-Fi or LTE before the first fetch.
- **Rendered recipes.** An empty template placeholder shifted arguments, and an
  explicit autopilot value of `0` was rejected; the renderer now refuses empty
  placeholders and `0` means off.

## Flashing and restoring

`~/megapack/flashkit/` on Bones (N-BLACK, N-BLACK-CASE) and the Minisforum
(N-SILVER) holds `flash-boot-a.sh`, the final images and the exact stock
`boot_a` images (N-BLACK `119191c2…`, N-BLACK-CASE `9fd6503e…`, N-SILVER
`b15be857…`). The runner writes only `boot_a`, pins every image by SHA-256,
and checks product, build, slot and unlock state in Android and fastboot.
`--restore` writes the stock image back and waits for Android.

`run-phone.sh <phone>` wraps it with each phone's serial, build and stock pin.
It reads the candidate from `images/final-nblack-cold.img`,
`final-nblack-case-cold.img` or `final-nsilver-cold.img`, and the pin from a
`.sha256` file next to it. That file must hold the producer's hash, copied
from the builder's READY file; never re-hash the staged copy to make it.

`--flash` leaves the phone in the bootloader. The image has only been proven
cable-free through a physical cold start: choose Power off, unplug USB, then
press Power.

A backup tethered kit for any Mac lives in `~/expose-demo-kit/` on the
owner's laptop (`./run-demo.sh 003383658003733`); the runner skips the Bones
USB-port pin there.

## Follow-ups

- Bring the megapack branches from the builders into `main` (the builder-local
  branches on Builder 2/3 are the source of truth until then).
- 120 Hz: mode A + pipeline still lands at ~60 Hz (p50 ≈ 15.4 ms).
- Native-resolution rendering: draw at 1260×2800 on the GPU and scan out
  without a copy, instead of the CPU drawing at 420×933 and the display
  controller scaling 3×.
- Flashlight: drive the torch through the camera's flash device
  (`cam-flash-dev`), or load the LED class driver that exposes a torch node.
- Native SMS on T-Mobile (SMS-over-IMS), calls with audio, receive paths.
- LLP 0166 §Summary says the phones have no Expose boot path or display of
  their own; that predates LLP 0157 rungs 1–17 and should be corrected.
