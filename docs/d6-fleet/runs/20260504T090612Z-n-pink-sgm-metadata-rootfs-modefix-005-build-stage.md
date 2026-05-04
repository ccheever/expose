# 20260504T090612Z N-PINK SGM Metadata Rootfs Modefix 005 Build Stage

Lane: `N-PINK`
Attention: unattended build/stage only
Status: passed build-only; not staged to Windows; blocked for phone

## Summary

Built a Pink-specific SGM-primed metadata-rootfs keyboard-shell candidate:

```text
artifact_label=bootimg-d6-pink-current-rm69260-keyboard-shell-sgm-metadata-rootfs-modefix-005
probe_tag=d6-pink-current-rm69260-keyboard-shell-sgm-metadata-rootfs-modefix-005
builder_output_dir=/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-pink-current-rm69260-keyboard-shell-sgm-metadata-rootfs-modefix-005
local_output_dir=/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-pink-current-rm69260-keyboard-shell-sgm-metadata-rootfs-modefix-005
boot_img_sha256=033abab0591bde6d3e0e88985364eca10317c0c236f6af0b3a3636125a8cd784
```

This is not approved for a phone run. It writes `/expose-metadata/d6` if run,
so it remains blocked until the volatile `sgm-modefix-004` keyboard shell
passes and the board records the destructive-write claims.

## Build Facts

```text
repo_commit=d1ede7a1538c7ea7f1fdba43b2cc345e0878b609
repo_dirty=yes
stock_input_sha256=ff00a9bb6341ecfc4705e8a942e2b57d0b8077400262c174e6c8eb2e8e1adf87
replacement_kernel_sha256=0d10bcf5526606648b14a91cfa14a73331d75e69f6f8f07bfe33da51d5294af9
manifest_sha256=7c5c55f205a7c7680cba3213e80898013aee0f92b404314639f357876f83f92c
builtin_initramfs_manifest_sha256=9b5109ee36c318acfcea258350936d2de2de49e42d142c264db0029e6123c3f5
stage0_payload_manifest_sha256=404d952b367f468600b9fe5f7e9f96dc12172f65582ddd2afea7149ee15477a9
d6_rootfs_manifest_sha256=87ab4c9537a97978086cd0c9c5ed6221ef586657e143d362e801d19afabfde58
payload_tool_sha256=f4b77b2873b66e2d15e5b368eae4ee03c5b8aae10c42123d5b21bf6eeb36d572
payload_rc_sha256=896159a27c7418546eab5683a416423af6e269f1c9aded84a634ff940a3033a1
boot_cmdline_append=rdinit=/expose-init init=/expose-init expose.probe=d6-pink-current-rm69260-keyboard-shell-sgm-metadata-rootfs-modefix-005 panic=30
```

The payload RC is
`src/phase0/nothing-builtin-init/payload/expose-drm-rm69260-foreground-keyboard-shell-d6-pink-sgm-metadata-rootfs-target.rc`.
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

The SGM helper was copied into `/lib/modules` and appears in the ordered module
load list before the RM69260 `msm_drm` selector:

```text
expose_sgm_force_regulators.ko rails=SGM_L4M:SGM_L7M:SGM_L2M:SGM_L3M:SGM_L1M retry_count=50 retry_ms=200 set_voltage=0
msm_drm.ko dsi_display0=qcom,mdss_dsi_rm69260_120hz_fhd_plus_dsc_vid_boe:
```

## Gate

Do not stage or run this image until:

- `n-pink-current-keyboard-shell-volatile-sgm-modefix-004` proves visible
  `EXPOSE D6 SHELL` plus physical keyboard input;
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
