# N-SILVER RT6010 stock-gain discriminator preparation

**Prepared:** 2026-08-07T11:20:55Z

**Device:** N-SILVER, serial `00339362A000940`

**Image:** `bootimg-exactphone-n-silver-rt6010-stock-gain-from-acm163-183`

**Image SHA-256:**
`794315c3f6c8795d696c7509e055ebb0a86bfdb5429b69ae093dd0564186da2c`

**Lineage:** known-good `acm-163`, never the initramfs-failing rung-1 image

## Purpose and boundary

Image 182 proved that ten genuine Exact taps reached the exact-build RT6010
driver and invoked its GO path, but its gain-32 command was physically negative
and the host sampled only the final stopped state. Exact-build handler
inspection established that `index_store` already installs the six-byte stock
playlist record, selects play mode 1, and invokes GO. It also established that
`play_show` is hardware-backed and the exact boot configuration sets gain
`0x0080` (128).

Image 183 therefore keeps stock playlist index 1, the 20 ms ceiling, explicit
STOP ioctl `0x5212`, the unwind stop guard, genuine-touch gating, Exact action
authentication, five-minute window, 3× UI, and DONE control. Its only haptic
changes are:

- set gain 128 through the driver's sysfs attribute and require shadow
  readback 128;
- require hardware-backed `play_show != 0` immediately after GO;
- emit `haptic=playback-started` only after that active readback; and
- require `play_show == 0` after explicit STOP.

If active or stopped readback fails, the host fails closed and the run cannot
represent the command as confirmed playback. Machine status still cannot
substitute for the owner's felt click/buzz observation.

## Build and verification

The clean builder worktree used Expose commit
`f6d464688dcb4d902bc8895e00f96eb055116be7`. The static AArch64 musl host is
SHA-256
`6dd86c5bc8e22b95a54cb72cde90db4e1972708adc0da0b80e7b361fc81e6df6`.
Its generated Exact integration workspace pins Exact commit
`fc8775a9a5abed8cbcb9a64b2d4803f8cfe8ff4f`; the native integration test run
passed all three tests.

The builder reproduced and checked every recorded ACM-163 input, including
base boot SHA `0331cc6c...`, the root manifest, the 171-row module closure,
historical init source/binary, kernel commit
`3637f4904cf55eb3e7eccb9d747d754a4e199740`, exact-build touch/haptic modules,
and installed-build `haptic_config.bin`. `repo_dirty=no`, the kernel source diff
is empty, all integration-input hashes pass `sha256sum -c`, and the final AVB-
footer-restored image is exactly 100,663,296 bytes.

## Staging and pending attended boundary

The verified image and serial-pinned runner are staged on the Minisforum at
`/home/ccheever/n-silver-rt6010-stock-gain-183`. The staged image digest was
rechecked. Preflight found N-SILVER on stock incremental `2601281407`, boot
complete, and `/home/ccheever/n-silver-phone.lock` free.

The attended discriminator subsequently ran at `20260807T112308Z`. A machine-
positive tap was required to show
both `haptic=playback-started ... gain=128 play_readback=N` for nonzero `N`
and `haptic=pulse-complete ... play_start_readback=N play_stop_readback=0`.
All 50 accepted taps showed `N=1` followed by stopped zero, but the owner felt
no haptics. Rung 1b remains open. See
`docs/exact-drm-pixel-runs/20260807T112308Z-n-silver-rt6010-stock-gain-attended.md`.
