# 20260504T193440Z N-PINK Volatile XR24 Trace Brightness 010 Host-Passed Visual-Pending Result

Lane: `N-PINK`
Attention: attended
Status: host review passed; operator visual result pending
Classification: installed `boot_a` volatile keyboard-shell attempt; no metadata write

## Summary

Ran the staged Pink volatile `010` image through the Windows installed-boot
handoff wrapper. The host side passed: the wrapper flashed the expected probe
to `boot_a`, observed the expected fastboot return, restored stock `boot_a`,
and confirmed stock Android returned on serial `003163628001520`.

This does not prove the N-PINK keyboard-shell gate yet. The retained host
evidence is complete, but the operator visual classification is still pending:
I still need whether Pink showed `EXPOSE D6 SHELL` and accepted
`STATUS`, `MARK PINKD6`, `READMARK`, and `DONE`.

## Artifact

```text
label=n-pink-current-keyboard-shell-volatile-sgm-usbclosure-displayfallback-xr24-trace-brightness-010
probe_sha256=4a2cecd4472487fa89370c01b7c8f3cd0f8429d70f860c679b4a7791ca0d31c8
payload_tool_sha256=631b3fa4c7df32f2d66992480b2073a7229bc370345a198f17270d1b59b8bb60
windows_output_dir=C:\Users\cchee\projects\expose\roms-etc\nothing-persistent-boot-drills\20260504T192624Z-n-pink-current-keyboard-shell-volatile-sgm-usbclosure-displayfallback-xr24-trace-brightness-010-windows
runner_root=/Users/ccheever/expose-build/firmware/nothing-4a-pro/n-pink-volatile-xr24-trace-brightness-010-attended/20260504T192613Z
```

## Host Result

```text
windows_drill_exit_code=0
probe_fastboot_ok=True
restore_boot_ok=True
status=passed
result=persistent boot_a no-handoff bootloader-exit drill completed
post_restore_kernel=Linux version 6.6.92-android15-8-g3637f4904cf5-ab13944661-4k (kleaf@build-host)
```

The drill restored stock `boot_a` from:

```text
C:\Users\cchee\projects\expose\roms-etc\NothingPhoneUnbrickFiles\ReadBackFiles-pink-20260428-0024-fresh-bootchain-readback\ReadBack_COM3_0x43cb8c00_boot_a_boot.img
stock_boot_a_sha256=ff00a9bb6341ecfc4705e8a942e2b57d0b8077400262c174e6c8eb2e8e1adf87
```

## Evidence

```text
collector_summary=/Users/ccheever/expose-build/firmware/nothing-4a-pro/n-pink-volatile-evidence/20260504T193433Z/summary.txt
local_zip=/Users/ccheever/expose-build/firmware/nothing-4a-pro/n-pink-volatile-evidence/20260504T193433Z/20260504T193436Z-n-pink-current-keyboard-shell-volatile-sgm-usbclosure-displayfallback-xr24-trace-brightness-010.zip
local_zip_sha256=8781ffecfefa05984d495bbd91c84b77b5f8f04be7d1709f0d631203bcc80873
review_dir=/Users/ccheever/expose-build/firmware/nothing-4a-pro/pink-windows-bench-review/20260504T193440Z
review_summary=/Users/ccheever/expose-build/firmware/nothing-4a-pro/pink-windows-bench-review/20260504T193440Z/summary.txt
review_status=passed
review_gap_count=0
intake_dir=/Users/ccheever/expose-build/firmware/nothing-4a-pro/n-pink-volatile-intake/20260504T193446Z
operator_result=unknown
intake_result=HOST_REVIEW_PASSED_OPERATOR_VISUAL_REQUIRED
d6_claim_allowed=no
```

## Operator Result Needed

The run remains visually unclassified until the operator reports one of:

```text
d6-shell-keyboard-pass
d6-shell-no-keyboard
d3-drm
no-expose
restore-failure
```

If the operator result is `d6-shell-keyboard-pass`, rerun intake with:

```bash
scripts/intake-n-pink-volatile-keyboard-result.sh --operator-result d6-shell-keyboard-pass
```

If the operator result is negative, rerun intake with the matching negative
classification and keep the metadata-rootfs `011` path blocked.

## Current Gate

Do not promote `011` to a destructive metadata/rootfs run from this host result
alone. The volatile visual keyboard gate is still pending operator
classification, and D6 would still require rootfs readback, reboot/power-cycle
persistence, and non-operator reproduction.
