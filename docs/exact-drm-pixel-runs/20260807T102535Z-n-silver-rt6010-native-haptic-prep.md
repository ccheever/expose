# N-SILVER RT6010 native haptic preparation

**Run:** 2026-08-07T10:25:35Z

**Device:** N-SILVER, serial `00339362A000940`

**Image:** `bootimg-exactphone-n-silver-rt6010-stock-config-from-acm163-182`

**Image SHA-256:**
`30ae8cbc9b6ef69ed69a639e3582215a15a2ed7023a24a7f91be0989c05baa15`

**Lineage:** known-good `acm-163`, never the initramfs-failing rung-1 image

**Evidence directories:**

- preparation:
  `ccheever@100.126.225.7:/home/ccheever/n-silver-rt6010-stock-config-182/runs/20260807T102535Z`
- attended reuse:
  `ccheever@100.126.225.7:/home/ccheever/n-silver-rt6010-stock-config-182/runs/20260807T104320Z`

## Outcome

The preparation run reached the native ICSense RT6010 backend's fail-closed
armed state and completed the corrected five-minute supervisor window. It had
no finger input and therefore no actuation command.

The attended reuse supplied real input. Ten genuine `fts_ts` taps committed
through Exact, advanced Count from 0 through 10, and invoked ten bounded
RT6010 command sequences. Every sequence reported `haptic=pulse-complete` with
`play_readback=0`. Four additional pointer downs missed the Exact button, then
the owner pressed DONE. The owner reported, “no haptics, but otherwise seemed
ok.”

Rung 1b therefore remains incomplete. The negative is specifically against
the implemented stock-config/index-1 sequence, not against the existence of
the RT6010 hardware. `haptic=armed` proves identity, firmware, idle-state, and
control-ABI checks. The current `pulse-complete` marker proves that userspace
completed its index write, 20 ms wait, STOP ioctl, and final idle readback; it
does not prove that the device ever entered playback.

## Exact stock config acquisition

Image 176 mounted the installed build's `vendor_a` range from physical
`super` through a read-only, autoclearing loop device. It used the LP metadata
captured from the same `2601281407` unit: byte offset `4,216,324,096`, bounded
length `3,394,011,136`. The EROFS mount supplied
`/vendor/firmware/haptic_config.bin` without writing the phone or tracking the
vendor binary in Git.

The acquired config is exactly 357 bytes with SHA-256
`3e36b3f455f0d67135e94312533c4f70685d68d881e89406194b6c82540d815d`.
Acquisition image 176 has SHA-256
`8228f8f1588fbeece08ad6a1f263ee5f0cea93b3dded548ed8c4a2a9bf934eff`;
its evidence is retained at
`/home/ccheever/n-silver-rt6010-stock-config-acquisition-176/runs/20260807T083843Z`
on the Minisforum.

## Native backend

The Exact host now arms only after all of these checks pass:

- `/sys/bus/i2c/devices/2-005f` exists and is bound to driver `haptic_rt` from
  module `hapticdrv`;
- `/sys/class/leds/vibrator_nt` resolves to that exact I2C device;
- the stock config has the exact size and digest above;
- sysfs `play` reads idle zero;
- `/dev/aw86927_haptic` is the exact misc node derived from
  `/sys/class/misc/aw86927_haptic/dev`;
- pointer-valued ioctl `0x5203` returns hardware info 7; and
- pointer-valued ioctl `0x5211` returns a calibrated F0 inside the reviewed
  device range 1600 through 1800.

After, and only after, an authenticated real tap commits through Exact, the
backend sets conservative scalar gain 32 with ioctl `0x5205`, writes stock RAM
playlist index 1, waits 20 ms, issues explicit STOP ioctl `0x5212`, and
requires `play=0`. An RAII guard also attempts STOP if an error unwinds after
the index write. The attended result below shows that this sequence must not be
described as a confirmed start until the driver's store semantics are proven.
Missing or mismatched identity, config, ABI, or idle state fails closed before
a control write.

The stage0 tool exposes no arbitrary `mknod`. Its fixed
`create-rt6010-richtap-node` command reads the kernel's registered major/minor
and may create only `/dev/aw86927_haptic`, validating an existing node's type
and device number before reuse.

## Bring-up sequence

All images below derive from the same known-good `acm-163` kernel/root lineage
and retain its 171-row module closure.

| Image | SHA-256 | Evidence | Result |
| --- | --- | --- | --- |
| 177 | `f24d1c9a80fff4ef046cf7623a31f4ada0876634bc1300833305adc3c2952407` | `20260807T090127Z` | Config loaded and 63 real taps committed, but the absent `/dev` misc node made haptics unavailable; no RT6010 write. |
| 178 | `12e19f8fee5865f171c2240daa322215c8b90b93e69b4360145c9920c13f6084` | `20260807T091840Z` | Fixed node creation; scalar use of pointer ioctl `0x5203` failed with `EFAULT`; no pulse. |
| 179 | `9242749c3defbc5d56d3ee1bd4cfe0cfe1d4d51d903f76455e7e44110e593930` | `20260807T093619Z` | Correct pointer ABI exposed `0x5211 = 1725`; it was initially misclassified as a chip ID; no pulse. |
| 180 | `90eecd0228820fe616ce33bef31f9150dfd1c3520ed58d16ad9c4cffe0ebc959` | `20260807T094743Z` | A brittle exact-F0 check rejected boot-calibrated 1723; no pulse. |
| 181 | `067646b892f7804d3a13f0d572ba15b7bbf7a05996a0c7f87c5348bbf0a6bfb9` | `20260807T095751Z` | Armed at F0 1723, but the inherited 180-second outer supervisor killed the still-waiting 300-second UI; zero taps and no pulse. |
| 182 | `30ae8cbc9b6ef69ed69a639e3582215a15a2ed7023a24a7f91be0989c05baa15` | `20260807T102535Z` | Armed at F0 1726; complete 300-second window; zero input bytes, zero taps, and no pulse; orderly exit. |
| 182 attended reuse | same image | `20260807T104320Z` | Ten real taps reached Count 10 and ran ten index/write/STOP sequences; all ended at `play=0`, but the owner felt no click or buzz. |
| 183 | `794315c3f6c8795d696c7509e055ebb0a86bfdb5429b69ae093dd0564186da2c` | prepared `20260807T112055Z` | Restores exact DT gain 128 and fails closed unless hardware-backed play status is nonzero after GO and zero after STOP; attended result pending. |

Images 177 through 181 are useful ABI evidence, not haptic negatives: every
one failed before the image-182 RT6010 command sequence.

## ACM-163 and timeout boundary

The historical stage0 source used by ACM-163 is commit
`c2b5bcecdefbbb0b215599554605aefeca97a93d`, source SHA-256
`12edc66f693204c854ae46133544c3a83a6553c8808eed4aa6cfae234b3be871`.
Recompiling it with the recorded ACM-163 flags reproduced the original init
binary byte-for-byte as
`f8311a6e9005f18534cbf2f76a5eb6de2cae8f4ffb49834890bc90c4172d762a`.

Image 182 changes only that init's artifact tag, payload ceiling from 180 to
420 seconds, and post-payload dwell from 180 to 10 seconds. The integrated init
is `077f2298babbc220fd2a841952a174b69dc298cf2f4738abe4b3dd03c30eef99`.
The kernel commit remains `3637f4904cf55eb3e7eccb9d747d754a4e199740`.

The decisive timing evidence is:

- `session=interactive-ready wait_seconds=300`;
- `touch=timeout reason=node-silent elapsed_seconds=300.025 ... input_bytes=0`;
- `stage0_payload_exit ... timed_out=0 status=0 elapsed=310`; and
- the bounded no-handoff countdown reached tick 10 before returning to
  fastboot.

## Attended evidence, recovery, and next action

The decisive attended markers were:

- `text=rasterizer-selected mode=exposure-sans`;
- `haptic=armed mode=rt6010-stock-config ... calibrated_f0=1726`;
- ten pairs of `touch=accepted count=N` and
  `haptic=pulse-complete ... pulse_index=N ... play_readback=0` for `N=1..10`;
- `session=done-button accepted_taps=10 missed_taps=4`; and
- `execution=stage0-noncredit result=passed`.

Those markers establish real touch, Exact state changes, and a completed
userspace control sequence. They do not override the owner's physical “no
haptics” result.

The image was temporarily booted, never flashed. The runner returned N-SILVER
to stock Android and verified ADB state `device`, incremental `2601281407`,
`sys.boot_completed=1`, and a free serial-pinned phone lock.

Do not retry image 182 unchanged, lengthen its command, or guess waveform
bytes. Subsequent exact-build disassembly established that `index_store`
already installs the six-byte stock playlist entry, selects play mode 1, and
invokes GO; the image-182 kernel log independently records `play go enter` for
all ten accepted taps. `play_store` is a no-op, and `play_show` calls the
hardware-backed status operation.

The remaining bounded discriminator is the mismatch between image 182's gain
32 and the exact driver's DT-provided boot gain `0x0080` (128), together with
the missing active-state sample. The prepared successor uses sysfs gain 128
with shadow readback, retains stock index 1 and the 20 ms explicit STOP, and
requires nonzero `play_show` immediately after GO followed by zero after STOP.
It fails closed if either status boundary is absent.
