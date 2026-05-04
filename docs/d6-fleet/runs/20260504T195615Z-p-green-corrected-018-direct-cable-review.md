# P-GREEN Corrected 018 Direct-Cable Review

Time: 2026-05-04T19:56:15Z
Lane: P-GREEN
Attention: attended recovery, direct build-machine cable
Classification: corrected 018 ran and stock restore was verified, but this was not powered-hub keyboard proof

## Summary

The corrected 018 image with `google-cpm.ko` was executed on P-GREEN as run
`20260504T194807Z`. The operator had not moved Green to the powered hub for
this attempt, so the observation is a build-machine direct-cable discriminator,
not a powered-hub or keyboard proof.

The run did complete its recovery path. Green returned to fastboot,
`init_boot_b` was restored from the stock CP1A.260405.005 factory image, and
postrestore Android evidence was captured with `sys.boot_completed=1`.

## Evidence

Wrapper summary:
`/home/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-module-bind-audit-018-runs/20260504T194807Z/summary.txt`

Inner run summary:
`/home/ccheever/expose-build/images/p-green-module-bind-audit-018-readonly-run-20260504T194807Z.summary.txt`

Review:
`/home/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-module-bind-audit-018-runs/20260504T194807Z/review.txt`

Postrestore evidence:
`/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260504T195615Z`

Key restore fields:

```text
probe_init_boot_image_sha256=45fb85ce18312f71698f6ed270f80d42f49da08575038f0cd05a530366ee10a4
stock_init_boot_image_sha256=65d428ae0f32fe69b43ef52263af5923c9d2dc651fa4b0defc6f878bde342ef7
no_handoff_fastboot_return=1
restore_stock_init_boot_begin=1
postrestore_adb_state=device
postrestore_boot_completed=1
postrestore_build_fingerprint=google/mustang/mustang:16/CP1A.260405.005/15001963:user/release-keys
result=done
```

Key review fields:

```text
marker_done=yes
google_charger_module=yes
max777_module=yes
gcpm_present=yes
tcpm_present=yes
max77759_bind_present=yes
typec_present=yes
xhci_present=yes
downstream=no
hid=no
input=no
tcpm_debug_log_present=no
usb_comm_true=no
tcpc_regmap_present=yes
deferred_probe_listed=yes
dp_altmode_active=yes
verdict=BIND_AUDIT_MISSING_TCPM_DEBUGFS_REVIEW
pass_count=75
gap_count=0
result=PASS_018_BIND_AUDIT_CLASSIFIED
```

## Interpretation

Adding `google-cpm.ko` fixed the original invalid 018 omission:
`gcpm_present=yes` and `tcpm_present=yes` are now observed together. The
remaining split is still negative for downstream USB, HID/input, and true
runtime `usb_comm=true`.

Because this attempt stayed on the build-machine direct cable, it does not
answer the powered-hub keyboard question. It only proves that the corrected
018 image reaches the GCPM/TCPCI chain and still does not produce downstream
USB on the direct cable.
