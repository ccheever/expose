# N-SILVER RT6010 native haptic attended result

**Run:** 2026-08-07T10:43:20Z

**Device:** N-SILVER, serial `00339362A000940`

**Image:** `bootimg-exactphone-n-silver-rt6010-stock-config-from-acm163-182`

**Image SHA-256:**
`30ae8cbc9b6ef69ed69a639e3582215a15a2ed7023a24a7f91be0989c05baa15`

**Lineage:** known-good `acm-163`, never the initramfs-failing rung-1 image

**Evidence directory:**
`ccheever@100.126.225.7:/home/ccheever/n-silver-rt6010-stock-config-182/runs/20260807T104320Z`

## Outcome

Real touch and Exact counting passed; physical haptics did not. Ten genuine
`fts_ts` taps committed through Exact and advanced the visible counter from 0
through 10. Each accepted action ran the image-182 RT6010 index/write/20
ms/STOP sequence and ended with `play_readback=0`. The owner reported, “no
haptics, but otherwise seemed ok.” Four other pointer downs missed the Exact
button, and the owner ended the session with DONE.

This is a physical negative for the implemented stock-config/index-1 command
sequence. It is not evidence that the RT6010 actuator is absent or defective.
Rung 1b and `issues/closed/20260807-nothing-rt6010-first-haptic.md` remained
open at this point in the investigation.

## Decisive evidence

- `text=rasterizer-selected mode=exposure-sans`
- `haptic=armed mode=rt6010-stock-config ... calibrated_f0=1726`
- `session=interactive-ready wait_seconds=300 scale=3`
- ten `touch=accepted count=N` markers for `N=1..10`
- ten `haptic=pulse-complete ... pulse_index=N ... play_readback=0` markers
- `session=done-button accepted_taps=10 missed_taps=4`
- `execution=stage0-noncredit result=passed`

The word `pulse` in the current marker overstates what the machine evidence
proves. The host writes `index=1`, waits 20 ms, issues STOP ioctl `0x5212`, and
then reads idle `play=0`; it never observes a nonzero `play` state. These
markers prove a completed userspace control sequence and final idle state, not
physical playback. The owner's direct observation is the actuator oracle.

## Recovery and next action

The image was temporarily booted, never flashed. The runner restored stock
Android and verified ADB state `device`, incremental `2601281407`,
`sys.boot_completed=1`, and a free serial-pinned phone lock.

Do not retry image 182 unchanged, lengthen the command, or guess waveform
bytes. The exact-build handler inspection performed after this run corrected
the initial interpretation: `index_store` synchronously installs the six-byte
stock playlist entry, selects play mode 1, and invokes GO; image 182's kernel
log contains `play go enter` after every accepted tap. `play_store` is a no-op,
while `play_show` calls the hardware-backed play-status operation.

Image 182 therefore did use the driver's start operation. What it did not do
was sample active status or preserve the exact DT default gain: it selected
gain 32 while the exact boot configuration reports `gain = 0x0080` (128). The
reviewed successor keeps stock index 1 and the 20 ms explicit STOP, uses gain
128 through sysfs with shadow readback, and fails closed unless `play_show`
reports nonzero immediately after GO and zero after STOP. This is a bounded
stock-configuration discriminator, not an arbitrary increase.
