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

**The fault is not `noncredit_init`.** The image fails with and without it.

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

## Where the evidence points

The golden image boots; ours does not, with or without our init. The largest
difference between them is the kernel: `acm-163`'s reviewed build tuple does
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

Build an image that reproduces the golden as closely as this pipeline allows —
ordinary `expose-init`, D3-shaped payload, our kernel — and boot it under the
method above.

- If it boots, the pipeline and kernel are sound and the delta is in our
  specific contents.
- If it does not, the `acm-151` config substitution is the fault, which is a
  larger problem than anything worked on 2026-08-05.

A cheaper first check, if the golden kernel carries `CONFIG_IKCONFIG`: extract
and diff its configuration against ours directly, with no device involved.

## Standing caution

Three of the four independent reviews on 2026-08-05 found defects of the form
"every document agreed with every other document, and none agreed with the
artifact." This investigation is the same failure in measurement rather than in
documents: every reading agreed with every other reading, and none of them
measured what it claimed to. Re-measure the control in-session before trusting
any device result.
