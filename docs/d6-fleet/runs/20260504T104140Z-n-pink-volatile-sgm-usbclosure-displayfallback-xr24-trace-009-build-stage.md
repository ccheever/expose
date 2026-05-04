# 20260504T104140Z N-PINK Volatile SGM USB Closure Display Fallback XR24 Trace 009 Build Stage

Lane: `N-PINK`
Attention: unattended build/stage only
Status: passed build/stage; phone not run

## Summary

Built and staged a Pink volatile keyboard-shell successor to `007`. It keeps
the same volatile SGM shell RC, USB/display module closure, HID gadget setup,
13 second payload delay, four module-load passes, and Windows installed-boot
restore path. The useful delta is the newer XR24/trace payload tool from the
current N-CLEAR work: it writes `shell-host-current.txt` and
`shell-host-trace.txt`, displays the latest command result, uses the active DRM
mode when available, tries plane-only and `setplane` display fallbacks, and
writes more DRM shell checkpoints.

No phone command, ADB, fastboot, reboot, flash, or metadata write was run.

```text
artifact_label=bootimg-d6-pink-current-rm69260-keyboard-shell-volatile-sgm-usbclosure-displayfallback-xr24-trace-009
windows_label=n-pink-current-keyboard-shell-volatile-sgm-usbclosure-displayfallback-xr24-trace-009
builder_output_dir=/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-pink-current-rm69260-keyboard-shell-volatile-sgm-usbclosure-displayfallback-xr24-trace-009
local_output_dir=/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-pink-current-rm69260-keyboard-shell-volatile-sgm-usbclosure-displayfallback-xr24-trace-009
windows_boot_img=C:\Users\cchee\projects\expose\roms-etc\nothing-probe-inbox\bootimg-d6-pink-current-rm69260-keyboard-shell-volatile-sgm-usbclosure-displayfallback-xr24-trace-009\boot.img
boot_img_sha256=a9851a748bae472ad160c5ef4c0598bd8bb4647efca919aa12cab46f3c33df6d
```

## Build Facts

```text
repo_commit=d1ede7a1538c7ea7f1fdba43b2cc345e0878b609
repo_dirty=yes
build_timestamp_utc=20260504T104140Z
stock_input_sha256=ff00a9bb6341ecfc4705e8a942e2b57d0b8077400262c174e6c8eb2e8e1adf87
replacement_kernel_sha256=c8fd5e5cb59f7813ef674538cb32afb8a366b9ecee854df089b261b99d75ad88
replacement_kernel_marker=KBUILD_BUILD_HOST=expose-d6-pink-xr24t009
manifest_sha256=47aa234ecb6c71b22a5070d7b20c94db32ce8edee97349a788d615abce50403a
builtin_initramfs_manifest_sha256=8f85e980ed0dd4128572b3c8c97835e3be0823d1a69c7d0301f89c35577bb18a
stage0_payload_manifest_sha256=933f74849419d76408116562d441a75546e034a83757add77e827f1b0bd88bc2
vendor_module_load_expanded_sha256=1eb80754f19ac6bbb0d247f0af53ad6ebc00f2a4f81742d684f146a0ffb5af98
native_init_sha256=55a30fed273d1aacde579fa78066c07aa14f93392506cac9bf2595a3ae1f3b5b
payload_tool_source_sha256=473f879c7bedcc2955d021e7efb8b57f9134066273120cc9a7d6f29cd32a4057
payload_tool_sha256=5bee43b3064e15e4a0c5de9c4ed4b7702436f9887d978d23789bed4475717f48
payload_rc_sha256=81bd6cc83f655864d206fc6403429165d005a1e1d96f3dbcf61cb1afae4e3aa8
boot_cmdline_append=rdinit=/expose-init init=/expose-init expose.probe=d6-pink-current-rm69260-keyboard-shell-volatile-sgm-usbclosure-displayfallback-xr24-trace-009 panic=30
```

The payload RC is unchanged from `007`:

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
windows_sha256=a9851a748bae472ad160c5ef4c0598bd8bb4647efca919aa12cab46f3c33df6d
windows_size_bytes=100663296
status_file=/Users/ccheever/expose-build/firmware/nothing-4a-pro/n-pink-status/n-pink-status-20260504T105542Z.txt
windows_volatile_exists=yes
windows_volatile_sha256=a9851a748bae472ad160c5ef4c0598bd8bb4647efca919aa12cab46f3c33df6d
windows_poller_count=0
windows_volatile_drill_count=0
windows_volatile_zip_count=0
d6_audit_result=FAIL_D6_INCOMPLETE
d6_audit_gap_count=29
lane_status=BLOCKED_OPERATOR_ATTENDED_KEYBOARD
```

## Gate

`009` supersedes `007` for the next Pink volatile attempt because it carries
the newer host-current/host-trace and display fallback instrumentation. It is
not approved to run while the operator is asleep or while another lane owns
`operator` or `powered-hub-keyboard`.

Run it only after fresh N-PINK board claims and filesystem locks exist for
`operator`, `windows-bench-usb`, `sacrificial-installed-boot`, and
`powered-hub-keyboard`.

N-CLEAR `013` proved that even the XR24 path can still fail display at
`setplane_commit errno=13`, so a Pink positive is not assumed. The value of
`009` is to test installed-mode Pink with the same richer display fallbacks and
to retain better host/current trace evidence if the screen remains black.
