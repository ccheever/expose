# N-SILVER RT6010 stock-RTP stage0 rejection

**Run:** 2026-08-07T12:52:28Z

**Device:** N-SILVER, serial `00339362A000940`

**Image:** `bootimg-exactphone-n-silver-rt6010-stock-rtp-from-acm163-184`

**Image SHA-256:**
`a95959f11e65d11fca1f0c652eaa9d44221909e013d87b9b72ae17f398d41512`

**Lineage:** known-good `acm-163`, never the initramfs-failing rung-1 image

**Evidence directory:**
`ccheever@100.126.225.7:/home/ccheever/n-silver-rt6010-stock-rtp-184/runs/20260807T125228Z`

## Outcome

Image 184 did not launch Exact and is neither a haptic-positive nor a
haptic-negative result. Stage0 rejected the new `rt6010-stock-rtp` mode at the
fixed-command whitelist boundary. The payload recorded
`payload_command_failed line=65`, then exited nonzero. There was no
`payload_exact_touch_begin`, no Exact frame, no genuine `fts_ts` action, and no
RT6010 command.

This is an infrastructure failure analogous in classification, though not in
cause, to the earlier rung-1 regression: code that never executed cannot answer
a touch or haptic question. The rung-1 image itself remains prohibited because
its kernel dies at about 0.25 seconds while trying to unpack the initramfs.

## Correction and recovery

Commit `2321564` added only the named mode to `expose-tool`'s fixed whitelist.
The corrected static tool was packaged as image 185; its SHA-256 is
`17c5c9410e67e8b5ffea165c7a5bcefcf5906b123f5630908c8f63d837cdf816`.
Both images retain the ACM-163 kernel lineage and have empty kernel source
diffs.

Image 184 was temporarily booted, never flashed. The runner returned the phone
to stock Android and observed stock ADB at 2026-08-07T12:53:47Z.
