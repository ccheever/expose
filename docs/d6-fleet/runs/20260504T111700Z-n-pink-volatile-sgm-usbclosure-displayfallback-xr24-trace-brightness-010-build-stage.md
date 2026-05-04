# 20260504T111700Z N-PINK Volatile SGM USB Closure Display Fallback XR24 Trace Brightness 010 Build Stage

Lane: `N-PINK`
Attention: unattended build/stage only
Status: passed build/stage; phone not run

## Summary

Built and staged a Pink volatile keyboard-shell successor to `009`. It keeps
the same volatile SGM shell RC, USB/display module closure, HID gadget setup,
13 second payload delay, four module-load passes, and Windows installed-boot
restore path.

The useful delta is the current Clear `014` keyboard-shell display attempt:
before falling back to plane-only or legacy `setplane`, the D6 shell now submits
the same RM69260 connector brightness value used by the visible D3 primer
(`brightness=16383`) with the connector/CRTC/plane atomic request. The tool
still writes `shell-host-current.txt`, `shell-host-trace.txt`, the display
checkpoint summary, and the line-editor transcript when host input arrives.

No phone command, ADB, fastboot, reboot, flash, or metadata write was run.

```text
artifact_label=bootimg-d6-pink-current-rm69260-keyboard-shell-volatile-sgm-usbclosure-displayfallback-xr24-trace-brightness-010
windows_label=n-pink-current-keyboard-shell-volatile-sgm-usbclosure-displayfallback-xr24-trace-brightness-010
builder_output_dir=/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-pink-current-rm69260-keyboard-shell-volatile-sgm-usbclosure-displayfallback-xr24-trace-brightness-010
local_output_dir=/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-pink-current-rm69260-keyboard-shell-volatile-sgm-usbclosure-displayfallback-xr24-trace-brightness-010
windows_boot_img=C:\Users\cchee\projects\expose\roms-etc\nothing-probe-inbox\bootimg-d6-pink-current-rm69260-keyboard-shell-volatile-sgm-usbclosure-displayfallback-xr24-trace-brightness-010\boot.img
boot_img_sha256=4a2cecd4472487fa89370c01b7c8f3cd0f8429d70f860c679b4a7791ca0d31c8
```

## Build Facts

```text
repo_commit=d1ede7a1538c7ea7f1fdba43b2cc345e0878b609
repo_dirty=yes
build_timestamp_utc=20260504T110321Z
stock_input_sha256=ff00a9bb6341ecfc4705e8a942e2b57d0b8077400262c174e6c8eb2e8e1adf87
replacement_kernel_sha256=15cbe2248851b23954bf5caa6090df7c06e66a4645979efdfc0ce628dcf71c9f
replacement_kernel_marker=KBUILD_BUILD_HOST=expose-d6-pink-xr24b010
manifest_sha256=fa692d0fa8373d5ca2cf87f424353d21e62f2e42737e961bd9bc184d9c03321f
builtin_initramfs_manifest_sha256=cba42361b889727344c226ae4fb6f411acbbe12a6c524c977f7ed0df62f4ff88
stage0_payload_manifest_sha256=4cfb3692eb6d249aa3a0fcbf5a7a06aa150ece4e60df2dcf72c97a15389fc0a7
vendor_module_load_expanded_sha256=1eb80754f19ac6bbb0d247f0af53ad6ebc00f2a4f81742d684f146a0ffb5af98
native_init_sha256=f0ba46f971502b5cf6c88eaeae94c2efb3fa7526f43e87110b90e1f9ea2a6e0f
payload_tool_source_sha256=761ddce78d2aada1939e67e888f43ab40317e41cc6f75931bb540eba60439e40
payload_tool_sha256=631b3fa4c7df32f2d66992480b2073a7229bc370345a198f17270d1b59b8bb60
payload_rc_sha256=81bd6cc83f655864d206fc6403429165d005a1e1d96f3dbcf61cb1afae4e3aa8
boot_cmdline_append=rdinit=/expose-init init=/expose-init expose.probe=d6-pink-current-rm69260-keyboard-shell-volatile-sgm-usbclosure-displayfallback-xr24-trace-brightness-010 panic=30
```

The payload RC is unchanged from `009`:

```text
src/phase0/nothing-builtin-init/payload/expose-drm-rm69260-foreground-keyboard-shell-session-volatile-sgm-target.rc
```

This is still a volatile run: phone-side writes are limited to
`/tmp/expose-control` and retained boot/probe evidence. It does not mount or
write `/metadata/d6`.

## Windows Staging

The local copy matched Builder 2, then `boot.img` was staged to the Windows
probe inbox and verified:

```text
windows_sha256=4a2cecd4472487fa89370c01b7c8f3cd0f8429d70f860c679b4a7791ca0d31c8
windows_size_bytes=100663296
status_file=/Users/ccheever/expose-build/firmware/nothing-4a-pro/n-pink-status/n-pink-status-20260504T111725Z.txt
windows_volatile_exists=yes
windows_volatile_sha256=4a2cecd4472487fa89370c01b7c8f3cd0f8429d70f860c679b4a7791ca0d31c8
windows_poller_count=0
windows_volatile_drill_count=0
windows_volatile_zip_count=0
d6_audit_result=FAIL_D6_INCOMPLETE
d6_audit_gap_count=29
lane_status=BLOCKED_OPERATOR_ATTENDED_KEYBOARD
```

## Gate

`010` supersedes `009` for the next Pink volatile attempt because it adds the
RM69260 connector brightness property to the D6 shell atomic request while
retaining the XR24/trace evidence path. It is not approved to run while the
operator is asleep or while another lane owns `operator` or
`powered-hub-keyboard`.

Run it only after fresh N-PINK board claims and filesystem locks exist for
`operator`, `windows-bench-usb`, `sacrificial-installed-boot`, and
`powered-hub-keyboard`.

N-CLEAR `013` still failed display at `setplane_commit errno=13`; N-CLEAR
`014` is only a build-stage brightness retry so far. A Pink positive is not
assumed. The value of `010` is to test installed-mode Pink with the same
brightness-bearing D6 shell request and to retain better host/current trace
evidence if the screen remains black.
