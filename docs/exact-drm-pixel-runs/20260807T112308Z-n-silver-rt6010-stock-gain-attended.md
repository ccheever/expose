# N-SILVER RT6010 stock-gain attended result

**Run:** 2026-08-07T11:23:08Z

**Device:** N-SILVER, serial `00339362A000940`

**Image:** `bootimg-exactphone-n-silver-rt6010-stock-gain-from-acm163-183`

**Image SHA-256:**
`794315c3f6c8795d696c7509e055ebb0a86bfdb5429b69ae093dd0564186da2c`

**Lineage:** known-good `acm-163`, never the initramfs-failing rung-1 image

**Evidence directory:**
`ccheever@100.126.225.7:/home/ccheever/n-silver-rt6010-stock-gain-183/runs/20260807T112308Z`

## Outcome

The machine-positive RT6010 discriminator was physically negative. Fifty
genuine `fts_ts` taps committed through Exact and advanced the visible counter
to 50. Every accepted tap used exact DT gain 128, reported hardware-backed
`play=1` immediately after GO, ran for the bounded 20 ms interval, accepted
explicit STOP ioctl `0x5212`, and reported `play=0` afterward. The owner
reported, “no haptics.” Twenty-five other pointer downs missed the Exact
button, and the owner ended the session with DONE.

This is stronger than image 182's gain-32 negative because it closes both
identified machine-evidence gaps: the command used the driver's exact boot
gain and the host observed active then stopped state for every action. It does
not prove mechanical actuator motion; the driver's play-status bit can only
establish its own hardware/control state. Rung 1b and
`issues/closed/20260807-nothing-rt6010-first-haptic.md` remained open at this
point in the investigation.

## Decisive evidence

- `haptic=armed ... calibrated_f0=1726 ... gain=128
  gain_basis=exact-dt-default`
- `session=interactive-ready wait_seconds=300 scale=3`
- 50 `touch=accepted count=N` markers for `N=1..50`
- 50 `haptic=playback-started ... gain=128 play_readback=1` markers
- 50 `haptic=pulse-complete ... play_start_readback=1
  play_stop_readback=0` markers
- `session=done-button accepted_taps=50 missed_taps=25`
- `execution=stage0-noncredit result=passed`
- runner review: `haptic_software_pulse=rt6010-playback-confirmed-stopped`

The captured post-run kernel scan found 160 `ics_haptic` records and includes
the driver GO/STOP path, but the host's per-action markers are the complete
50-action count. No machine marker is treated as an owner sensation.

## Recovery and next action

The image was temporarily booted and never flashed. The runner returned the
phone to fastboot, requested stock boot, and observed stock ADB at
2026-08-07T11:24:44Z. A post-run check verified state `device`, incremental
`2601281407`, `sys.boot_completed=1`, and a free serial-pinned phone lock.

Do not retry image 183 unchanged, raise gain, lengthen the command, or guess
waveform bytes. The next useful discriminator is a same-unit stock Android
haptic-positive control, followed by comparison of the stock command/effect
path with this driver-started index-1 path. If stock Android also produces no
felt haptic, investigate device/settings/hardware state before Expose. If the
stock control is perceptible, acquire the bounded stock effect identity and
driver transition it uses rather than escalating this arbitrary first preset.

A stock-framework follow-up at `20260807T112705Z` cannot close that boundary:
the owner was not at the phone. Three CLICK primitives were machine-rejected as
unsupported; three bounded 50 ms one-shots were reported `finished`, but had no
physical observer. See
`docs/exact-drm-pixel-runs/20260807T112705Z-n-silver-stock-haptic-control-unattended.md`.

The attended retry at `20260807T113852Z` is physically positive: Android
reported three repeated 50 ms one-shots finished, and the owner felt them.
That localizes the remaining problem to Expose's playlist/GO path rather than
the phone's actuator. See
`docs/exact-drm-pixel-runs/20260807T113852Z-n-silver-stock-haptic-control-attended.md`.
