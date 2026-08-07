# N-SILVER felt RT6010 stock-RTP Exact taps

**Run:** 2026-08-07T19:09:21Z

**Device:** N-SILVER, serial `00339362A000940`

**Image:** `bootimg-exactphone-n-silver-rt6010-stock-rtp-from-acm163-185`

**Image SHA-256:**
`17c5c9410e67e8b5ffea165c7a5bcefcf5906b123f5630908c8f63d837cdf816`

**Lineage:** known-good `acm-163`, never the initramfs-failing rung-1 image

**Evidence directory:**
`ccheever@100.126.225.7:/home/ccheever/n-silver-rt6010-stock-rtp-185/runs/20260807T190921Z`

## Outcome

Rung 1b is complete. Fourteen genuine `fts_ts` finger taps committed through
Exact, advanced the visible counter from Count 0 through Count 14, and each
issued one bounded RT6010 RTP pulse. The owner reported, “i felt the haptics.”
One pointer down missed the Exact button; the owner then ended the session with
the separate host-owned DONE control.

This was the requested end-to-end chain, not the earlier synthetic pointer
activation and not a nearby stock-Android control. Every accepted input came
from the live `/dev/input/event1` device resolved by sysfs name `fts_ts`.
Each action used the fixed 100-byte waveform produced by the installed stock
AAC library, gain 127, RTP ioctl `0x5209`, and a 20 ms ceiling followed by
explicit STOP ioctl `0x5212`.

## Decisive evidence

- `touch=discovered device_name=fts_ts evdev=/dev/input/event1`
- 14 `touch=down ... source=live` activations inside the Exact button
- 14 accepted strict DRM projections, Count 1 through Count 14
- 14 `touch=accepted count=N host_sequence=N` markers
- 14 `haptic=playback-started ... play_readback=1` markers
- 14 `haptic=pulse-complete ... pulse_index=N ... play_start_readback=1
  play_stop_readback=0` markers
- waveform SHA-256
  `e24178616a35f1a849b52fb513fca01f3e071cf56f5fde0185ed1bdc673deb0b`
- `session=done-button accepted_taps=14 missed_taps=1`
- `execution=stage0-noncredit result=passed`
- runner review:
  `haptic_software_pulse=rt6010-rtp-playback-confirmed-stopped`
- owner physical report: “i felt the haptics”

The driver-side post-run scan corroborates the userspace markers with RTP
ioctls, play mode `0x02`, GO, 100-byte stream writes, IRQ state `0x08`, STOP,
and `play_stop` activity. The host markers remain the authoritative per-action
count.

## Claim boundary and recovery

This is a successful N-SILVER developer integration result, but the artifact
continues to label itself stage0 noncredit. Its module archive is the reviewed
`2603231635-plus-exact-2601281407-touch-haptics-config` closure against
installed build `2601281407`, with the mismatch explicitly acknowledged. It
does not claim LLP 0137 item 12, LLP 0147 developer-pixel, or LLP 0151 credit.

The image was temporarily booted and never flashed. DONE returned the phone to
fastboot, the runner requested stock boot, and stock ADB returned at
2026-08-07T19:10:50Z. Post-run checks verified state `device`, incremental
`2601281407`, `sys.boot_completed=1`, and slot `_a`.

The first-buzz issue is resolved. Tuning the feel, reconstructing the stock
effect library, or building a general Richtap compatibility layer remain
outside its acceptance scope.
