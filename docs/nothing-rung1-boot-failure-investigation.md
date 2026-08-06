# Rung 1 Boot Failure — Investigation Record

**Date:** 2026-08-06
**Lane:** N-SILVER
**Status:** open. Our built image does not boot; the golden D3 image does.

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

## ROOT CAUSE LOCATED: the kernel dies unpacking the initramfs

`adb bugreport` on stock Android includes `/data/misc/recovery/last_kmsg*`,
which the shell cannot read directly but `dumpstate` collects privileged. That
is the diagnostic channel missing all day, and it is available without root.

The most recent log is from our image — banner `kleaf@expose-rung1-noncredit` —
and it **ends** at:

```
[    0.251884][   T84] Trying to unpack rootfs image as initramfs...
```

Nothing follows. Not an "unpacking failed" message, not a panic trace. The
kernel hangs or dies mid-unpack at 0.25 s.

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
| Archive parseability | Our own inspector decodes it, 195 entries vs 189 |

The archive is well-formed enough for our tooling and unusable by the kernel.
That gap is where the cause lives.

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

## The kernel is exonerated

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

**The `acm-151` config substitution is therefore sound**, and the kernel is not
the cause. That was the leading hypothesis and the expensive one.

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

Build the diagnostic-only gate-less variant and boot it under the method
above. It is selected only with:

```sh
tools/run-nothing-rung1-unattended-build.sh \
  --DANGEROUSLY-BUILD-GATELESS-NONCREDIT-INIT-DIAGNOSTIC-ONLY
```

That build installs the ordinary stage0 runtime directly at `/expose-init`;
`noncredit_init` and the `/expose-init-runtime` handoff path are absent. Its
artifact name/marker says `gateless-noncredit-init-diagnostic-only`, its final
filename ends in `.GATELESS-NONCREDIT-INIT-DIAGNOSTIC-ONLY.boot.img`, and its
evidence records `noncredit_init_interposed=false`. It remains noncredit and
cannot claim item-12 qualification or pixel credit.

- If it boots, `noncredit_init` is the discriminating fault.
- If it remains silent, the fault is in the initramfs/runtime contents or boot
  shape shared by both images, not in the already-exonerated kernel and not
  specifically in the interposed gate.

The checked-in ordinary and gate-less comparison policies remain separate.
Neither may be broadened on the build machine to make a comparison pass.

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
