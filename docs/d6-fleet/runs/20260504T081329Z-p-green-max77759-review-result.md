# P-GREEN MAX77759 Handoff Review Result

Time: 2026-05-04T08:13:29Z
Lane: P-GREEN
Attention: review-only
Classification: negative

## Summary

The attended P-GREEN MAX77759 USB data-switch handoff ran at
`20260504T042931Z` and restored stock Android. A review-tool fix was needed
before classification: the retained bundle stores selected files under
`metadata-aconfig/`, while the comparator only normalized `aconfig/`, and the
inner run summary left postrestore Android fields blank even though the
postrestore evidence summary recorded them.

After correcting those read-only review gaps, the result is a clean negative
for the tested variable:

- wrapper gates passed and the run completed;
- Green serial/product/image hashes matched;
- stock `init_boot_b` was restored and postrestore Android evidence passed;
- USB comparison returned the same verdict as P-MUSTANG 017:
  `SPLIT_ROOT_HUBS_CANDIDATE_MAX77759_USBSW`;
- no downstream `1-1`/`2-1`, HID, input, or positive `usb_comm_true` signal
  appeared.

This result must not reopen P-MUSTANG replication and does not advance D4/D6
keyboard proof.

## Evidence

- Wrapper summary:
  `/home/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-max77759-handoff-runs/20260504T042931Z/summary.txt`
- Inner run summary:
  `/home/ccheever/expose-build/images/p-green-max77759-usbsw-rootdiag-001-attended-wait-run-20260504T042931Z.summary.txt`
- Postrestore evidence:
  `/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260504T043545Z`
- Comparison log:
  `/home/ccheever/expose-build/images/p-green-max77759-usbsw-rootdiag-001-attended-wait-run-20260504T042931Z.max77759-usb-comparison.txt`

## Review Output

```text
pass_count=34
gap_count=0
baseline_verdict=SPLIT_ROOT_HUBS_CANDIDATE_MAX77759_USBSW
candidate_verdict=SPLIT_ROOT_HUBS_CANDIDATE_MAX77759_USBSW
candidate_downstream=no
candidate_hid=no
candidate_input=no
candidate_usb_comm_true=no
result=FAIL_MATCHES_BASELINE_SPLIT
```

## Next

P-GREEN should release the completed MAX77759 handoff claims. The next useful
work is source/static analysis for a different Pixel USB variable or a clearer
instrumented proof of why the MAX77759 force path did not produce
`usb_comm=true` or downstream enumeration. Do not combine the staged
metadata-rootfs shell wrapper with destructive Pixel storage until keyboard
proof, target sign-off, destructive-write claims, and a fresh pre-write
snapshot exist.
