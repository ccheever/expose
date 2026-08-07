# Rung 1 Boot Failure — Investigation Record

**Date:** 2026-08-06
**Revised:** 2026-08-07
**Lane:** N-SILVER
**Status:** superseded as a live investigation. The construction path it
diagnoses is retired; see the 2026-08-07 session at the end and
`issues/20260807-rung4-initramfs-regression.md`. The image still does not boot
on the phone, and the golden D3 image still does — but the framing below is
wrong in one important respect, corrected there.

Records the 2026-08-06 attended-run failure, a methodology defect that
invalidated several hours of diagnosis, and where the evidence actually points.

## Trustworthy results

All three from one session, strictly serial, identical 70 s settle, control
measured minutes before the candidates:

| Boot | ACM bytes | Verdict |
| --- | ---: | --- |
| Golden `exactphone163.img` | 40,006 | boots, stage0 runs, SGM rails enumerate |
| Our `db773e10…` image, normal path | 0 | no boot |
| Our `db773e10…` image, `noncredit_init` bypassed via `fastboot --cmdline` | 0 | no boot |

`fastboot boot` returned `2 OKAY` in every case, so the bootloader accepted
each image. The failure is after handoff and before any userspace evidence.

**Correction (same day):** the "bypassed" row above is wrong. The Nothing
bootloader **ignores `fastboot --cmdline`**. Proven by booting the golden image
with an override setting `expose.probe=CMDLINE-OVERRIDE-PROBE`: it booted
normally (39,955 bytes) and reported its own embedded tag,
`exactphone-n-silver-rust-drm-sgm-force`. The override never took effect, so
both zero-byte rows are the same test run twice and `noncredit_init` was never
bypassed. It remains a live suspect — now the leading one.

## Failure localized: the bootloader initrd overlay does not complete

`adb bugreport` on stock Android includes `/data/misc/recovery/last_kmsg*`,
which the shell cannot read directly but `dumpstate` collects privileged. That
is the diagnostic channel missing all day, and it is available without root.

The most recent log is from our image — banner `kleaf@expose-rung1-noncredit` —
and it **ends** at:

```
[    0.251884][   T84] Trying to unpack rootfs image as initramfs...
```

Nothing follows. Not an "unpacking failed" message, not a panic trace.

### The banner is the second pass

This line does **not** introduce the compiled-in initramfs. In Linux
`init/initramfs.c`, `do_populate_rootfs()` first calls `unpack_to_rootfs()` on
`__initramfs_start` and panics on any returned error. Only after that call has
completed does it print `Trying to unpack rootfs image as initramfs...` and call
`unpack_to_rootfs()` on `initrd_start`. On this Android boot-header-v4 lane,
`boot.img` has `ramdisk_size=0`; `initrd_start` is the bootloader-supplied
installed `init_boot` generic ramdisk.

Therefore the log proves that our compiled-in gzip/newc archive already passed
the target kernel's parser. The non-returning operation is the second unpack,
which overlays the installed generic ramdisk onto the rootfs state created by
the built-in archive. The remaining fork is between a content-dependent overlay
interaction and a kernel-build difference exposed during that second pass.

**Userspace never runs.** Therefore:

- `noncredit_init` was never the fault. Four rounds of fixes — multi-pass
  loading, gadget ordering, the short read, the evidence channel — were applied
  to a component that never executed. Those were real defects and remain worth
  having fixed, but none of them was this.
- The gate-less diagnostic failed for the same reason, not because of what it
  removed.
- The ~15 s bootloader return is a kernel-stage failure, consistent with
  `panic=30` or a watchdog, not a userspace refusal.

For contrast, `last_kmsg.1/.2/.3` are older Expose boots that reached 180–250
seconds. Historical images boot; ours dies before init.

### What is ruled out

| Candidate | Status |
| --- | --- |
| Kernel configuration | Identical to golden but for four benign settings |
| `noncredit_init` | Never executed |
| Initramfs compression | Both `gzip` |
| Bulk size | 45.7 MB vs golden 45.3 MB |
| Built-in archive parseability | The target kernel returned successfully from its compiled-in `unpack_to_rootfs()` call before printing the surviving banner |

The archive is not merely well-formed enough for our tooling; it was accepted
by the running target kernel. GNU `cpio` versus kernel-parser differences,
filename rejection, raw size-field parsing, and the `0444` modes cannot explain
a stall in that already-completed first pass. Content can still matter by
changing the rootfs state onto which the installed generic ramdisk is unpacked.

## The methodology defect, and what it invalidated

Between roughly 08:00 and 09:20 every device result was unreliable. Two
compounding causes:

1. **Boot sequencing.** The golden image holds its control window for 180 s.
   Follow-up boots were attempted after a 70 s settle, so the unit was still
   inside the previous payload and never reached fastboot. The next
   `fastboot boot` silently did not happen, and the resulting empty capture
   read as "the image failed."

2. **Capture contamination.** The ACM reader `cat`s `/dev/ttyACM0` whenever it
   exists. When a previous boot's stage0 was still streaming, a new capture
   picked up **that** stream. A 6,949-byte log showing
   `EXACTPHONE … result=passed` was attributed to a bypass boot that had not
   produced it.

That second artifact caused the worst error of the day: it appeared to prove
the image booted correctly when `noncredit_init` was bypassed, which redirected
roughly three rounds of work into that component. The multi-pass module loading
and ACM gadget-ordering defects found during those rounds are **real code
defects, now fixed** — but they were not this failure.

A control that passed 45 minutes earlier was treated as still valid. It was
not, and re-measuring it is what exposed the whole problem.

## Method now used

`tools/`-side scripts should follow the shape of the paired runner used here:

- strictly serial phases, never overlapping boots;
- capture started before each boot and **killed after**, so no reader survives
  into the next phase;
- a fixed settle identical across phases, so results are comparable;
- wait for a known device state between phases, with patience exceeding the
  previous image's hold window (110 × 3 s here, against a 180 s hold);
- the control re-measured **in the same session** immediately around the
  candidate, never reused from earlier;
- one verdict file written by the script itself, so the result does not depend
  on when an operator polls.

## The kernel configuration is exonerated

Both kernels carry `CONFIG_IKCONFIG`, so their configurations were extracted
and diffed directly, with no device involved. They are 7,751 lines each and
differ in exactly four settings:

| Setting | Golden | Ours | Assessment |
| --- | --- | --- | --- |
| `CONFIG_PAHOLE_VERSION` | 125 | 130 | build tool version, harmless |
| `CONFIG_INITRAMFS_SOURCE` | acm-163 staging path | our staging path | expected |
| `CONFIG_INITRAMFS_ROOT_UID` | 0 | 1000 | different inputs, same result |
| `CONFIG_INITRAMFS_ROOT_GID` | 0 | 1000 | as above |

The ownership pair is not a defect: the golden's staging directory was
root-owned so `0` was already correct for it, while ours is built by an
unprivileged user so `1000` is the value that maps our files to root. The
structural comparison confirms our image's entries land at uid 0.

**The `acm-151` config substitution is therefore sound.** This exonerates the
configuration substitution, not every other build-generated kernel difference;
the latter remains one side of the content-versus-build experiment.

## Superseded: where the evidence appeared to point

The reasoning below was written before the config diff and the
cmdline-override test. It is retained because the retraction is the useful
part. The largest difference between the images was believed to be the kernel: `acm-163`'s reviewed build tuple does
not survive anywhere in the fleet, so ours was built from the **`acm-151`
config substitution** (see
[the build record](./nothing-rung1-noncredit-image-build-record.md)).

That substitution is well-founded on identity — same kernel commit, same clang
build `11368308`, and an identical `kernel.release` string — but identical
`kernel.release` does not imply identical configuration. `acm-151` was a
different probe image, and a config difference that does not change the release
string could still prevent boot.

This possibility was raised early and then set aside when the bypass appeared
to exonerate the kernel. That exoneration was the contaminated result.

## Next

Run the cheaper discriminator first: preserve our ordinary staged content and
`noncredit_init`, but enable `CONFIG_INITRAMFS_FORCE=y`. That makes
`do_populate_rootfs()` skip the bootloader-supplied installed `init_boot`
ramdisk whose entry banner is the last surviving line. It is selected only
with:

```sh
tools/run-nothing-rung1-unattended-build.sh \
  --DANGEROUSLY-BUILD-BUILTIN-ONLY-NO-INSTALLED-INITBOOT-OVERLAY-DIAGNOSTIC-ONLY
```

The artifact name and filename loudly say
`builtin-only-no-installed-initboot-overlay-diagnostic-only`; its evidence must
record `builtin_initramfs_force=true`, `bootloader_initrd_overlay=false`, and
`noncredit_init_interposed=true`. It remains noncredit and cannot claim item-12
qualification or pixel credit.

- If it boots, our kernel build and built-in content can reach userspace when
  the installed generic ramdisk is skipped. The fault is in the second-pass
  overlay or its interaction with pre-existing built-in paths; compare the two
  path sets and instrument that pass before bisecting unrelated payload code.
- If it does not boot, recover `last_kmsg` again. The absence of the second-pass
  banner is expected in this mode; the new terminal line distinguishes a later
  init-selection/runtime failure from a kernel failure.

The owner's golden-content experiment remains the decisive next fork if the
second pass itself must stay enabled: build our kernel with the golden's
extracted initramfs tree as `CONFIG_INITRAMFS_SOURCE`, changing nothing else.
If that boots, the content-created rootfs state discriminates; if it does not,
the kernel build or generation path discriminates. The force diagnostic is
cheaper because the current log already identifies the second pass as the
operation that does not return.

The checked-in ordinary, gate-less, and built-in-only comparison policies
remain separate. None may be broadened on the build machine to make a
comparison pass.

## `noncredit_init` observations from the gate-less build work

The shim has a large intentional blind interval that makes a zero-byte ACM
capture compatible with several early failures:

- it validates the marker and loads the complete module list before it creates
  or binds the ACM gadget;
- a marker or module refusal therefore depends on framed pmsg, but pmsg setup
  itself occurs during the best-effort mount/device setup and its own failures
  can only reach kmsg/stderr at that point; and
- after module loading, inability to bind ACM is itself fatal and prevents the
  ordinary runtime from running, even though that runtime has its own proven
  UDC polling/adoption behavior.

There is also a brittle short-read assumption in marker validation: one
`read(2)` must return the marker's entire `st_size`, or the marker is rejected
with `EIO`. A short read from a regular built-in-initramfs file is unusual, but
POSIX permits it. None of these observations proves the fault; all are
consistent with a silent early return through the gate and are cleanly removed
from the diagnostic boot path by installing the ordinary runtime as PID 1.

## Standing caution

Three of the four independent reviews on 2026-08-05 found defects of the form
"every document agreed with every other document, and none agreed with the
artifact." This investigation is the same failure in measurement rather than in
documents: every reading agreed with every other reading, and none of them
measured what it claimed to. Re-measure the control in-session before trusting
any device result.


## Session close, 2026-08-06

### `CONFIG_INITRAMFS_FORCE` did not fix it

A diagnostic build with `CONFIG_INITRAMFS_FORCE=y`, which makes the kernel
ignore the bootloader-supplied vendor_boot ramdisk and use only the compiled-in
archive, still produced **0 ACM bytes** against a control at 39,962 in the same
session. The installed-overlay interaction is **not confirmed** as the cause.

The FORCE boot's own `last_kmsg` was not recovered — ramoops rotation pushed it
out before the bugreport was taken — so the intended discriminator (absence of
the second-pass banner) was not read. Take the bugreport immediately after the
candidate boot next time, before any further reboot.

### Correction: the unpack banner is normal

`Trying to unpack rootfs image as initramfs...` appears in **every** boot,
including stock Android boots that run for 61–3996 seconds. Its presence is not
the failure. What distinguishes our image is that the log *stops* there while
working boots continue past it.

That weakens, but does not eliminate, the second-pass reading: the message is
emitted in the normal path, so its position in our log tells us only where
output ceased, not necessarily which pass was executing.

### Where this stands

Confirmed: our image halts at or shortly after initramfs unpacking, before any
userspace marker, on a kernel whose configuration is identical to the golden's
but for four benign settings, with an archive that is valid gzip, valid `newc`
cpio, correctly ordered, correctly moded, and smaller than the golden's.

Eliminated: kernel configuration, `noncredit_init` (never executes),
compression, cpio validity, entry ordering, executable modes, the init binary,
bulk size, and — as of this session — the installed-ramdisk overlay.

Still open: what in our built-in archive or kernel build halts the kernel where
the golden's does not.

### Suggested next steps

1. Take the bugreport **immediately** after a failed candidate boot, before any
   other reboot, so the failing kernel's `last_kmsg` is `last_kmsg` and not
   rotated away.
2. Bisect the archive content. The `/tmp/gx` golden extraction and `/tmp/ox`
   ours are the inputs; build with the golden's content under our kernel to
   separate "what we put in" from "how we build it".
3. Consider `initcall_debug` or an earlier `earlycon` in a diagnostic build, so
   the kernel says more before it stops.

*(Steps 2 and 3 were overtaken by the 2026-08-07 session below. Do not spend
attended device time on them.)*

## Session close, 2026-08-07 — the title of this document is wrong

Worked entirely off-device on the Hetzner fleet. Full record in
`issues/20260807-rung4-initramfs-regression.md`; the pinned replacement path is
`nothing-acm163-reproducible-build.runbook.md`.

### The image does not fail at initramfs unpack

Both kernels were booted under `qemu-system-aarch64 -M virt`. **Our kernel
boots.** It unpacks its compiled-in cpio, execs `/expose-init` as PID 1 at
2.96 s, and successfully `finit_module`s real vendor `.ko` files out of the
initramfs. It only stops later, at its own terminal refusal, because QEMU's
`virt` machine has no USB device controller. 2 GB behaved the same as 8 GB.

Consequently:

- The archive is fully unpackable and executable, not merely well-formed.
- `noncredit_init` runs correctly when given a working platform. "Never
  executed" was true of the phone boots, not of the code.
- Memory exhaustion during unpack is dead. Independently: the **booting**
  image-185 archive carries 46.7 MB of content against this archive's 30.9 MB.
  The image that works unpacks 51% more.

### The second pass completes for both kernels

Re-booted with the stock `init_boot` ramdisk supplied as `-initrd`, so the
second pass actually runs, both kernels print `Trying to unpack rootfs image as
initramfs...` → `Freeing initrd memory: 2432K` → `Run /expose-init as init
process` and continue. Ours at 2.464/2.681/2.957 s, the golden's at
2.991/3.212/3.321 s. No failure, no hang, no difference; 2 GB matched 8 GB.

The overlay demonstrably landed: the "unable to open an initial console"
warning present without `-initrd` disappears with it, for both kernels.

Caveats: the ramdisk came from the `2603231635` archive while the phone runs
`2601281407`, and QEMU's memory map, device tree, load addresses and handoff are
not the Nothing bootloader's. But the overlay hypothesis has no support left
off-device.

### The localization above rests on an assumption that does not hold

`unpack_to_rootfs` runs on an **async kernel thread** while T1 continues
initialising concurrently — T11 in the QEMU logs, and the phone's terminal line
is `[0.251884][ T84]`, likewise not T1.

So "the log ends at the unpack banner" does not mean the unpack is where the
kernel stopped. It means output ceased while that thread was the last to print.
Whatever kills the phone at ~0.25 s may sit entirely on the concurrent T1 path:
early driver probe, device-tree handling, memory-map or console setup. Read the
next `last_kmsg` for what T1 was doing, not for where the unpack thread got to.

### The banner retraction was itself wrong

Above, the second-pass reading was retracted on the grounds that `Trying to
unpack rootfs image as initramfs...` "appears in every boot". With no external
initrd it appears in **neither** QEMU log. It appears in every *phone* boot
because every phone boot has the bootloader-supplied `init_boot` ramdisk. Both
observations were correct: it is the second-pass banner *and* it is normal. The
original reading stands.

### The boot header is not the difference either

Both boot images unpack under the project-pinned `unpack_bootimg` to header
version 4, `ramdisk size: 0`, signature size 0, `kernel_size` equal to the
`Image` size. The Minisforum's unpinned Ubuntu `/usr/bin/mkbootimg` did not lay
the image out differently.

### What is left

Exactly two variables reach the phone differently, and the kernel image is now
QEMU-exonerated as internally sound:

1. the kernel image (different host, `pahole` v1.30 vs v1.25, `acm-151` vs
   `acm-163` config lineage, unpinned host boot-image tools);
2. **the kernel command line — 727 characters against the known-good
   lineage's 288.** Untested. The Nothing bootloader is independently known to
   have opinions here; it ignores `fastboot --cmdline` outright.

Everything the phone does not uniquely supply — the archive, the second-pass
overlay, memory pressure, the boot header — now has an off-device negative.

### Disposition

This construction path is retired rather than fixed. The acm-163-derived path
was reproduced byte-for-byte on a second builder and is documented in the
runbook. The discriminating experiment — rebuild the rung-1 payload through
that pinned path with the short command line — is the retirement work itself.
