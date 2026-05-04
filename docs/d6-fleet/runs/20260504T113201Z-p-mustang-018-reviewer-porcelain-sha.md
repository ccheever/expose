# 20260504T113201Z P-MUSTANG 018 Reviewer Porcelain SHA

Lane: `P-MUSTANG`
Attention: unattended / reviewer fixture only
Phone commands: none
`adb`/`fastboot`: none
`say`: none

## Change

Fixed `scripts/review-p-mustang-module-bind-audit-018.sh` so it passes the
Porcelain-specific 018 supplier-refresh `init_boot.img` SHA into the shared
mustang 018 reviewer:

```text
308cfe6072debbbed585b8dede0e3b1dbd2a95f8ac270d9d17a12ed4b5d6e231
```

Before this, the wrapper only overrode `EXPECTED_SERIAL`; a valid future
P-MUSTANG 018 run would be reviewed against P-GREEN's 018 image SHA unless the
caller manually supplied an environment override.

## Verification

Created a temporary synthetic retained-evidence fixture:

```text
fixture_dir=/tmp/p-mustang-review-018.gZrZZE
```

The fixture included:

- run summary with Porcelain serial `58160DLCQ001ZL`;
- P-MUSTANG 018 supplier-refresh `probe_init_boot_image_sha256`;
- stock mustang boot/restore hashes;
- postrestore stock summary fields;
- retained `expose-pixel-d4-018-*` files with a positive downstream/HID/input
  and `usb_comm=true` signal.

Both invocation paths passed:

```text
run_review_rc=0
wrapper_review_rc=0
PASS  probe_init_boot_image_sha256 - 308cfe6072debbbed585b8dede0e3b1dbd2a95f8ac270d9d17a12ed4b5d6e231
marker_done=yes
downstream=yes
hid=yes
input=yes
usb_comm_true=yes
verdict=PROOF_D4_KEYBOARD_CANDIDATE_REVIEW
gap_count=0
result=PASS_018_POSITIVE_USB_DELTA_REVIEW_REQUIRED
```

This is not D6 evidence; it only verifies that a future Porcelain 018 result can
be reviewed against the correct Porcelain artifact instead of Green's artifact.
