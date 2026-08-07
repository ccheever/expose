# N-SILVER RT6010 stock-RTP zero-input windows

**Run:** 2026-08-07T13:07:34Z

**Device:** N-SILVER, serial `00339362A000940`

**Image:** `bootimg-exactphone-n-silver-rt6010-stock-rtp-from-acm163-185`

**Image SHA-256:**
`17c5c9410e67e8b5ffea165c7a5bcefcf5906b123f5630908c8f63d837cdf816`

**Lineage:** known-good `acm-163`, never the initramfs-failing rung-1 image

**Evidence directory:**
`ccheever@100.126.225.7:/home/ccheever/n-silver-rt6010-stock-rtp-185/runs/20260807T130734Z`

## Outcome

The corrected image proved the complete arm path but did not receive a touch.
Exact rendered Count 0 with Exposure Sans, discovered `fts_ts` at
`/dev/input/event1`, and waited for the full 300-second attended window. It
then reported `reason=node-silent`, `records=0`, `input_bytes=0`, and
`pointer_downs=0`. The authenticated Exact counter therefore remained at zero
and the host correctly issued no RTP waveform.

The owner reported feeling haptics near this run, but the zero-input machine
record means that sensation cannot be attributed to this Exact execution. It
is consistent with the immediately preceding felt stock-Android control. This
run is intentionally classified as nonphysical/no-input, not as proof for or
against the candidate waveform.

## Decisive evidence

- `text=rasterizer-selected mode=exposure-sans`
- `haptic=armed mode=rt6010-stock-rtp ... gain=127 ... rtp_ioctl=0x5209`
- `session=interactive-ready wait_seconds=300 scale=3`
- `touch=timeout reason=node-silent ... input_bytes=0 pointer_downs=0`
- projected haptic state: `pulse_count=0`
- runner review: `accepted_exact_taps=0` and
  `haptic_software_pulse=no-terminal-marker`

The earlier synthetic pointer activation is not part of this host. More
importantly, an armed backend is not an input event and is not a haptic pulse.
Acceptance still requires a genuine FocalTech ABS_MT action, an authenticated
Exact counter increment, the bounded RTP start/stop markers, and the owner's
matching physical sensation.

## Recovery and next action

The image was temporarily booted and never flashed. The runner returned the
phone to stock Android and observed stock ADB at 2026-08-07T13:13:55Z. A
post-run check verified state `device`, incremental `2601281407`,
`sys.boot_completed=1`, and slot `_a`.

Retry image 185 with the owner looking specifically for Count 0 before tapping.
Do not change the waveform based on this no-input window.

The immediate retry at `20260807T131419Z` had the same classification. The
runner explicitly announced when Count 0 was live, but the full window again
ended with `records=0`, `input_bytes=0`, `pointer_downs=0`, `pulse_count=0`,
and `accepted_exact_taps=0`. Its evidence is at:

`ccheever@100.126.225.7:/home/ccheever/n-silver-rt6010-stock-rtp-185/runs/20260807T131419Z`

Stock ADB returned at 2026-08-07T13:20:38Z; state, build, boot-complete, and
slot were again `device`, `2601281407`, `1`, and `_a`. The two no-input windows
do not weaken the candidate and do not complete rung 1b.

A later attended reuse at `20260807T190921Z` supplied the missing genuine
input and completed rung 1b with 14 felt, machine-confirmed pulses. See
`docs/exact-drm-pixel-runs/20260807T190921Z-n-silver-rt6010-stock-rtp-attended.md`.
