# 20260504T102207Z N-PINK Volatile SGM USB Closure Display Fallback XR24 007 Build Stage

Lane: `N-PINK`
Attention: unattended build/stage only
Status: passed build/stage; phone not run

## Summary

Built and staged a Pink volatile keyboard-shell refresh after N-CLEAR showed
that the D6 shell/input path can receive commands while the shell display stays
black when the wrapper defaults to AB24. This `007` image keeps the Pink `006`
volatile SGM shell RC, Clear `009` USB/display closure, HID gadget setup,
13 second payload delay, four module-load passes, and expanded
USB/PMIC/PHY/xHCI module coverage, but refreshes `/expose-tool` to the
XR24-default keyboard-shell implementation.

No phone command, ADB, fastboot, reboot, flash, or metadata write was run.

```text
artifact_label=bootimg-d6-pink-current-rm69260-keyboard-shell-volatile-sgm-usbclosure-displayfallback-xr24-007
windows_label=n-pink-current-keyboard-shell-volatile-sgm-usbclosure-displayfallback-xr24-007
builder_output_dir=/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-pink-current-rm69260-keyboard-shell-volatile-sgm-usbclosure-displayfallback-xr24-007
local_output_dir=/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-pink-current-rm69260-keyboard-shell-volatile-sgm-usbclosure-displayfallback-xr24-007
windows_boot_img=C:\Users\cchee\projects\expose\roms-etc\nothing-probe-inbox\bootimg-d6-pink-current-rm69260-keyboard-shell-volatile-sgm-usbclosure-displayfallback-xr24-007\boot.img
boot_img_sha256=f22a9e5d0c43fedec194888527892a53ce1545d7d5e6128a045fd61509f2e1cc
```

## Build Facts

```text
repo_commit=d1ede7a1538c7ea7f1fdba43b2cc345e0878b609
repo_dirty=yes
stock_input_sha256=ff00a9bb6341ecfc4705e8a942e2b57d0b8077400262c174e6c8eb2e8e1adf87
replacement_kernel_sha256=76f506cf573cc0cb69c7da61dc08d889828968df17c28eee5ab837c0d313bf7b
replacement_kernel_marker=KBUILD_BUILD_HOST=expose-d6-pink-xr24007
manifest_sha256=0e9901c51ea868302c4ef916da64f855db9b0ad424c5f33fe440141c54e98734
builtin_initramfs_manifest_sha256=88dc8aa515b648949f19f3d11c7d0b5d0d2febd02e9423571f1352d993b27865
stage0_payload_manifest_sha256=00a0be7bfbc797ef67192c80e739d8a8f22f2123bf6db8a62f947b9ee91e8635
native_init_sha256=5e2cd888356b35d3b95b13d5536a9f42a9a363c0017c96f2bc6752308a8c1c3e
payload_tool_source_sha256=384b1eacb48cd0c6fbae4f1fbc59fdf0f8400f9643a4ba889c9b79f36ada6d7c
payload_tool_sha256=599d9871bc85815f9f18c28ec1e200d4d2a6319b890a96c94e0016f8fa7f75a4
payload_rc_sha256=81bd6cc83f655864d206fc6403429165d005a1e1d96f3dbcf61cb1afae4e3aa8
boot_cmdline_append=rdinit=/expose-init init=/expose-init expose.probe=d6-pink-current-rm69260-keyboard-shell-volatile-sgm-usbclosure-displayfallback-xr24-007 panic=30
```

The payload RC is unchanged from `006`:

```text
src/phase0/nothing-builtin-init/payload/expose-drm-rm69260-foreground-keyboard-shell-session-volatile-sgm-target.rc
```

The meaningful delta is the tool refresh. The source includes the RM69260 D6
shell change that prefers XR24 because the visible D3 primer path uses XR24 on
the same plane, falling back only if the plane lacks XR24.

## Windows Staging

The local copy matched Builder 2, then `boot.img` was staged to Windows with a
legacy `scp -O` transfer after the first SFTP-mode transfer stalled at a
partial file. The partial file was removed before the successful copy.

```text
windows_size_bytes=100663296
windows_sha256=f22a9e5d0c43fedec194888527892a53ce1545d7d5e6128a045fd61509f2e1cc
status_file=/Users/ccheever/expose-build/firmware/nothing-4a-pro/n-pink-status/n-pink-status-20260504T102207Z.txt
windows_volatile_exists=yes
windows_volatile_sha256=f22a9e5d0c43fedec194888527892a53ce1545d7d5e6128a045fd61509f2e1cc
windows_poller_count=0
windows_volatile_drill_count=0
windows_volatile_zip_count=0
d6_audit_result=FAIL_D6_INCOMPLETE
d6_audit_gap_count=29
lane_status=BLOCKED_OPERATOR_ATTENDED_KEYBOARD
```

## Gate

`007` supersedes the staged non-XR24 `006`. Do not run `006` unchanged. Run
`007` only after N-CLEAR releases `operator` and `powered-hub-keyboard`, the
N-PINK board claims and filesystem locks are fresh, and the Windows staged hash
still matches.

Positive volatile evidence remains visible `EXPOSE D6 SHELL` plus typed
`STATUS`, `MARK PINKD6`, `READMARK`, and `DONE`. A successful volatile run
still does not complete D6 by itself; rootfs write/readback, reboot/power-cycle
persistence, and non-operator reproduction remain missing.
