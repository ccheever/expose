# 20260504T112339Z N-PINK SGM Metadata Rootfs Brightness 011 Build Stage

Lane: `N-PINK`
Attention: unattended build-only
Status: passed build-only; not staged to Windows; blocked for phone

## Summary

Built a Pink-specific metadata-rootfs successor to blocked candidate `008`.
It keeps the Pink D6 metadata-rootfs RC and the previously reviewed
`/expose-d6-rootfs` bundle, but rebuilds with the same brightness-capable
payload tool used by volatile candidate `010`.

No phone command, ADB, fastboot, reboot, flash, Windows staging, or metadata
write was run.

```text
artifact_label=bootimg-d6-pink-current-rm69260-keyboard-shell-sgm-metadata-rootfs-brightness-011
probe_tag=d6-pink-sgm-metadata-rootfs-brightness-011
builder_output_dir=/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-pink-current-rm69260-keyboard-shell-sgm-metadata-rootfs-brightness-011
local_output_dir=/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-pink-current-rm69260-keyboard-shell-sgm-metadata-rootfs-brightness-011
boot_img_sha256=ba15ce3dd3ecce45663b8942a98f8f6b5e435f4d7f920758fbb24a807f03dbc1
boot_img_size_bytes=100663296
```

This is not approved for a phone run. It writes `/expose-metadata/d6` if run,
so it remains blocked until a volatile Pink shell path proves visible
`EXPOSE D6 SHELL` plus physical keyboard input and the board records the
destructive-write claims.

## Build Facts

```text
repo_commit=d1ede7a1538c7ea7f1fdba43b2cc345e0878b609
repo_dirty=yes
build_timestamp_utc=20260504T112339Z
stock_input_image_path=/home/ccheever/expose-build/firmware/nothing-4a-pro/windows-readbacks/20260428-0024-fresh-bootchain-readback/ReadBack_COM3_0x43cb8c00_boot_a_boot.img
stock_input_sha256=ff00a9bb6341ecfc4705e8a942e2b57d0b8077400262c174e6c8eb2e8e1adf87
replacement_kernel_sha256=ed77ce8631e23cd1b4a5d0d817e18675385986940fcd5201b93d5794da0baa4e
replacement_kernel_marker=KBUILD_BUILD_HOST=expose-d6-pink-mbr011
manifest_sha256=5ab98ca413b47a4326fcf6c05f828ed2f7946e5fe3bbf714289aa461ae847b86
builtin_initramfs_manifest_sha256=11e57377a758ade9d1cd9de9272fc27ee1ab6bf14ac00468ced7bb47b2e1f514
stage0_payload_manifest_sha256=d2fa883775019955e47fe392a0fa876a3a130b668686e9efdac65611d0a92ddb
d6_rootfs_manifest_sha256=87ab4c9537a97978086cd0c9c5ed6221ef586657e143d362e801d19afabfde58
payload_tool_source_sha256=761ddce78d2aada1939e67e888f43ab40317e41cc6f75931bb540eba60439e40
payload_tool_sha256=631b3fa4c7df32f2d66992480b2073a7229bc370345a198f17270d1b59b8bb60
payload_rc_sha256=896159a27c7418546eab5683a416423af6e269f1c9aded84a634ff940a3033a1
native_init_sha256=f7ff2c7b803443ecbdd28bd3c6b4ef18815310c141699e78a65964db72fc4536
boot_cmdline_append=rdinit=/expose-init init=/expose-init expose.probe=d6-pink-sgm-metadata-rootfs-brightness-011 panic=30
```

The payload RC is unchanged from `008`:

```text
src/phase0/nothing-builtin-init/payload/expose-drm-rm69260-foreground-keyboard-shell-d6-pink-sgm-metadata-rootfs-target.rc
```

It uses Pink labels, seeds the marker as `MARK_PINKD6_expected`, runs the SGM
primer, writes `/expose-metadata/d6`, then launches:

```text
drm-keyboard-shell-session-nothing-ssusb-loop d6-pink-sgm-metadata-rootfs-shell ...
```

The embedded D6 rootfs payload is the same Pink bundle used by `008`:

```text
d6_rootfs_bundle_dir=/home/ccheever/expose-build/firmware/nothing-4a-pro/d6-rootfs-bundles/20260504T012450Z-n-pink-d6-metadata-rootfs-001
initramfs_file 755 78d159f088f53d38f4c6bc0963b2b3afcb666a25dcb60b116414e537c6faa2c9 /expose-d6-rootfs/bin/busybox
initramfs_file 755 847aecff50fe9697e350c116352577d48dbd1a1814c4e8431cf90b589121ee9f /expose-d6-rootfs/init
initramfs_file 664 2172658d1c56e7123c1e5bc0b15233cd4584c42a5522bfd4464f87736c14e76d /expose-d6-rootfs/marker.txt
```

I did not rerun the local rootfs bundle reviewer during this build-stage pass
because the local bundle directory was absent. The embedded manifest hash
matches the previously reviewed Pink rootfs bundle used by `008`.

The requested and expanded module lists include the SGM primer, USB role/PHY,
xHCI sideband, PMIC glink, UCSI, and RM69260 DRM closure used by the current
volatile path:

```text
expose_sgm_force_regulators.ko rails=SGM_L4M:SGM_L7M:SGM_L2M:SGM_L3M:SGM_L1M retry_count=50 retry_ms=200 set_voltage=0
msm_drm.ko dsi_display0=qcom,mdss_dsi_rm69260_120hz_fhd_plus_dsc_vid_boe:
```

## Validation

After updating the N-PINK helper to treat `011` as the latest blocked
metadata-rootfs candidate:

```text
bash_n_check=scripts/check-n-pink-lane-status.sh passed
status_file=/Users/ccheever/expose-build/firmware/nothing-4a-pro/n-pink-status/n-pink-status-20260504T113220Z.txt
volatile_sha256_expected=4a2cecd4472487fa89370c01b7c8f3cd0f8429d70f860c679b4a7791ca0d31c8
metadata_sha256_expected=ba15ce3dd3ecce45663b8942a98f8f6b5e435f4d7f920758fbb24a807f03dbc1
windows_volatile_exists=yes
windows_volatile_sha256=4a2cecd4472487fa89370c01b7c8f3cd0f8429d70f860c679b4a7791ca0d31c8
windows_poller_count=0
windows_volatile_drill_count=0
windows_volatile_zip_count=0
d6_audit_result=FAIL_D6_INCOMPLETE
d6_audit_gap_count=29
lane_status=BLOCKED_OPERATOR_ATTENDED_KEYBOARD
```

The existing 010 evidence watcher remains detached and host-only:

```text
88153.npink-n-pink-current-keyboard-shell-volatile-sgm-usbclosure-displayfallback-xr24-trace-watch-20260504T111634Z
```

## Gate

Do not stage or run this image until:

- `n-pink-current-keyboard-shell-volatile-sgm-usbclosure-displayfallback-xr24-trace-brightness-010`
  or a successor proves visible `EXPOSE D6 SHELL` plus physical keyboard input;
- the board records current `operator`, `windows-bench-usb`,
  `sacrificial-installed-boot`, `powered-hub-keyboard`,
  `metadata-destructive-write`, and `nothing-destructive-write` claims;
- the destructive capsule is refreshed to name this SHA and its recovery path.

If those gates pass, the operator command sequence remains:

```text
STATUS
MARK PINKD6
READMARK
DONE
```
