# 20260504T103213Z N-PINK SGM Metadata Rootfs USB Closure Display Fallback XR24 008 Build Stage

Lane: `N-PINK`
Attention: unattended build-only
Status: passed build-only; not staged to Windows; blocked for phone

## Summary

Built a Pink-specific metadata-rootfs successor to the blocked `005` image. It
keeps the Pink D6 metadata-rootfs RC and reviewed `/expose-d6-rootfs` bundle,
but refreshes the wrapper/tool to the N-CLEAR XR24 keyboard-shell payload and
uses the broader USB/display closure from the `007` volatile path.

No phone command, ADB, fastboot, reboot, flash, Windows staging, or metadata
write was run.

```text
artifact_label=bootimg-d6-pink-current-rm69260-keyboard-shell-sgm-metadata-rootfs-usbclosure-displayfallback-xr24-008
probe_tag=d6-pink-sgm-metadata-rootfs-usbclosure-displayfallback-xr24-008
builder_output_dir=/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-pink-current-rm69260-keyboard-shell-sgm-metadata-rootfs-usbclosure-displayfallback-xr24-008
local_output_dir=/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-pink-current-rm69260-keyboard-shell-sgm-metadata-rootfs-usbclosure-displayfallback-xr24-008
boot_img_sha256=e4c583c63865a15a9f2dc17dada1e7e84a697703f5aa7280883c98791ece29ba
```

This is not approved for a phone run. It writes `/expose-metadata/d6` if run,
so it remains blocked until a volatile Pink shell path proves visible
`EXPOSE D6 SHELL` plus physical keyboard input and the board records the
destructive-write claims.

## Build Facts

```text
repo_commit=d1ede7a1538c7ea7f1fdba43b2cc345e0878b609
repo_dirty=yes
build_timestamp_utc=20260504T103213Z
stock_input_sha256=ff00a9bb6341ecfc4705e8a942e2b57d0b8077400262c174e6c8eb2e8e1adf87
replacement_kernel_sha256=d40d2af2f129d291df51ce2f4f1efc065e9b83bb2e7a6da54c7575875cff3a4a
replacement_kernel_marker=KBUILD_BUILD_HOST=expose-d6-pink-mxr24008
manifest_sha256=fa9b9ad826b3597401685aaea216f261ce81693ba9813551c9f12104fe36ed62
builtin_initramfs_manifest_sha256=4f07dc5fd5bc843662629400161d0f8841e0479e0822e22ae5b483d5cca2d28e
stage0_payload_manifest_sha256=ccc7902ddab8bda765dae156a93bff3723fd31911505fcc02f8393f3cc4feb11
d6_rootfs_manifest_sha256=87ab4c9537a97978086cd0c9c5ed6221ef586657e143d362e801d19afabfde58
payload_tool_source_sha256=473f879c7bedcc2955d021e7efb8b57f9134066273120cc9a7d6f29cd32a4057
payload_tool_sha256=5bee43b3064e15e4a0c5de9c4ed4b7702436f9887d978d23789bed4475717f48
payload_rc_sha256=896159a27c7418546eab5683a416423af6e269f1c9aded84a634ff940a3033a1
native_init_sha256=f61b105fd7d5c6bda19a2cb45ccdf04a90d5d6f2890dc57afac734cb3ba0412c
boot_cmdline_append=rdinit=/expose-init init=/expose-init expose.probe=d6-pink-sgm-metadata-rootfs-usbclosure-displayfallback-xr24-008 panic=30
```

The payload RC is unchanged from `005`:

```text
src/phase0/nothing-builtin-init/payload/expose-drm-rm69260-foreground-keyboard-shell-d6-pink-sgm-metadata-rootfs-target.rc
```

It uses Pink labels, seeds the marker as `MARK_PINKD6_expected`, runs the SGM
primer, then launches:

```text
drm-keyboard-shell-session-nothing-ssusb-loop d6-pink-sgm-metadata-rootfs-shell ...
```

The embedded D6 rootfs payload is the previously reviewed Pink bundle:

```text
d6_rootfs_bundle_dir=/home/ccheever/expose-build/firmware/nothing-4a-pro/d6-rootfs-bundles/20260504T012450Z-n-pink-d6-metadata-rootfs-001
initramfs_file 755 78d159f088f53d38f4c6bc0963b2b3afcb666a25dcb60b116414e537c6faa2c9 /expose-d6-rootfs/bin/busybox
initramfs_file 755 847aecff50fe9697e350c116352577d48dbd1a1814c4e8431cf90b589121ee9f /expose-d6-rootfs/init
```

The requested and expanded module lists include the SGM primer, USB role/PHY,
xHCI sideband, PMIC glink, UCSI, and RM69260 DRM closure used by the current
volatile candidate:

```text
expose_sgm_force_regulators.ko rails=SGM_L4M:SGM_L7M:SGM_L2M:SGM_L3M:SGM_L1M retry_count=50 retry_ms=200 set_voltage=0
msm_drm.ko dsi_display0=qcom,mdss_dsi_rm69260_120hz_fhd_plus_dsc_vid_boe:
```

## Gate

Do not stage or run this image until:

- `n-pink-current-keyboard-shell-volatile-sgm-usbclosure-displayfallback-xr24-007`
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
