# 20260504T094343Z N-PINK Volatile SGM USB Closure Display Fallback 006 Build Stage

Lane: `N-PINK`
Attention: unattended build/stage only
Status: passed build/stage; phone not run

## Summary

Built and staged a distinct Pink volatile keyboard-shell candidate:

```text
artifact_label=bootimg-d6-pink-current-rm69260-keyboard-shell-volatile-sgm-usbclosure-displayfallback-006
windows_label=n-pink-current-keyboard-shell-volatile-sgm-usbclosure-displayfallback-006
builder_output_dir=/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-pink-current-rm69260-keyboard-shell-volatile-sgm-usbclosure-displayfallback-006
local_output_dir=/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-pink-current-rm69260-keyboard-shell-volatile-sgm-usbclosure-displayfallback-006
windows_boot_img=C:\Users\cchee\projects\expose\roms-etc\nothing-probe-inbox\bootimg-d6-pink-current-rm69260-keyboard-shell-volatile-sgm-usbclosure-displayfallback-006\boot.img
boot_img_sha256=5209c3c7079bdff2c745e8c1530e3818211c1bbbfa0b18be882966cf717a6074
```

This is not a repeat of closed `-sgm-003` or `sgm-modefix-004`. It keeps the
same volatile Pink SGM shell RC and still writes only `/tmp/expose-control`,
but it adopts the Clear `009` USB/display closure:

- foreground DRM display fallback support from the current dirty `expose-tool.c`;
- stage0 USB control, USB bind, and HID gadget setup;
- a 13 second payload dispatch delay;
- four module-load passes;
- the expanded USB/PMIC/PHY/repeater/xHCI module closure plus extra firmware.

No phone command, ADB, fastboot, reboot, flash, or metadata write was run.

## Build Facts

```text
repo_commit=d1ede7a1538c7ea7f1fdba43b2cc345e0878b609
repo_dirty=yes
stock_input_sha256=ff00a9bb6341ecfc4705e8a942e2b57d0b8077400262c174e6c8eb2e8e1adf87
replacement_kernel_sha256=fc59bf72cd0775c04323a9ded39fd5d660bb9aba845fff1ea59c00f00e498664
replacement_kernel_marker=KBUILD_BUILD_HOST=expose-d6-pink-usbdf006
manifest_sha256=38710ddff457db2fc57fa7ad55990abc8672aa3bac712f65ac9ebb9801089920
builtin_initramfs_manifest_sha256=a3da816cf6df2309a2fb0bfed41f709b630bd50769e4c69eb7b249464183168c
stage0_payload_manifest_sha256=3b8e3d5748928770f8140b109fae22a2d135ac5db607177f7465aebe48ab7ca6
native_init_sha256=0da608bbebd49af464accca06206638fbcb0ae4af1280487d61d0d6c2735b988
payload_tool_sha256=3330ae6121a1560eb94e90d488a28a343c5607ab99f3c766c689b0c9f255b05c
payload_rc_sha256=81bd6cc83f655864d206fc6403429165d005a1e1d96f3dbcf61cb1afae4e3aa8
boot_cmdline_append=rdinit=/expose-init init=/expose-init expose.probe=d6-pink-current-rm69260-keyboard-shell-volatile-sgm-usbclosure-displayfallback-006 panic=30
```

The payload RC is the volatile Pink SGM shell:

```text
src/phase0/nothing-builtin-init/payload/expose-drm-rm69260-foreground-keyboard-shell-session-volatile-sgm-target.rc
```

Its source hash is unchanged from `sgm-modefix-004`; the distinction is the
stage0/kernel/tool closure around it.

## Build Shape

```text
native_init_stage0_poll_no_handoff=1
native_init_stage0_exit_bootloader=1
native_init_stage0_durable_evidence=1
native_init_stage0_pmsg_evidence=1
native_init_stage0_explicit_dev=1
native_init_stage0_load_vendor_modules=1
native_init_stage0_storage_probe=1
native_init_stage0_control_plane=1
native_init_stage0_usb_control=1
native_init_stage0_usb_control_bind=1
native_init_stage0_usb_gadget_hid=1
native_init_stage0_usb_role_force=0
native_init_stage0_pre_keyboard_status=1
native_init_stage0_payload=1
vendor_module_expand_deps=1
vendor_module_load_entries=186
extra_module_load_entries=8
extra_firmware_entries=76
stage0_module_load_passes=4
stage0_control_seconds=330
stage0_payload_dispatch_delay_seconds=13
stage0_dwell_seconds=320
```

The expanded module list includes the Clear `009` USB closure and keeps the SGM
helper immediately before the RM69260 selector:

```text
smp2p.ko
smp2p_sleepstate.ko
qti_battery_debug.ko
qti_battery_charger.ko
charger-ulog-glink.ko
qti-glink-adc.ko
pmic-glink-debug.ko
eud.ko
repeater.ko
phy-msm-m31-eusb2.ko
phy-msm-snps-eusb2.ko
phy-msm-ssusb-qmp.ko
repeater-qti-pmic-eusb2.ko
xhci-sideband.ko
usb_f_gsi.ko
usb_f_cdev.ko
usb_f_qdss.ko
expose_sgm_force_regulators.ko rails=SGM_L4M:SGM_L7M:SGM_L2M:SGM_L3M:SGM_L1M retry_count=50 retry_ms=200 set_voltage=0
msm_drm.ko dsi_display0=qcom,mdss_dsi_rm69260_120hz_fhd_plus_dsc_vid_boe:
```

## Windows Staging

The local copy matched Builder 2, then `boot.img` was staged to the Windows
probe inbox and verified:

```text
windows_sha256=5209c3c7079bdff2c745e8c1530e3818211c1bbbfa0b18be882966cf717a6074
windows_size_bytes=100663296
status_file=/Users/ccheever/expose-build/firmware/nothing-4a-pro/n-pink-status/n-pink-status-20260504T094343Z.txt
windows_volatile_exists=yes
windows_volatile_sha256=5209c3c7079bdff2c745e8c1530e3818211c1bbbfa0b18be882966cf717a6074
windows_poller_count=0
windows_volatile_drill_count=0
windows_volatile_zip_count=0
d6_audit_result=FAIL_D6_INCOMPLETE
d6_audit_gap_count=29
lane_status=BLOCKED_OPERATOR_ATTENDED_KEYBOARD
```

## Helper Defaults

After staging, the N-PINK host helpers were advanced to this label/hash so the
next watcher, collector, intake, and status-checker invocation track `006`
without ad hoc environment overrides:

```text
scripts/check-n-pink-lane-status.sh
scripts/launch-n-pink-volatile-evidence-watch.sh
scripts/collect-n-pink-volatile-keyboard-evidence.sh
scripts/intake-n-pink-volatile-keyboard-result.sh
default_label=n-pink-current-keyboard-shell-volatile-sgm-usbclosure-displayfallback-006
default_sha256=5209c3c7079bdff2c745e8c1530e3818211c1bbbfa0b18be882966cf717a6074
default_windows_path=C:\Users\cchee\projects\expose\roms-etc\nothing-probe-inbox\bootimg-d6-pink-current-rm69260-keyboard-shell-volatile-sgm-usbclosure-displayfallback-006\boot.img
syntax_check=passed
dry_run_watch_launch=passed
status_check=passed_host_readiness
```

## Gate

This image is eligible only as the next distinct volatile Pink shell attempt.
Do not run it while another lane holds `operator` or `powered-hub-keyboard`, and
do not run it without fresh `operator`, `windows-bench-usb`,
`powered-hub-keyboard`, and `sacrificial-installed-boot` claims and matching
filesystem locks.

Because the no-handoff dwell is 320 seconds plus a 13 second dispatch delay,
the Windows drill must not reuse the old `-FastbootWaitSeconds 300` timeout.
Use a longer wait, for example:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File C:\Users\cchee\projects\expose\scripts\run-nothing-phone-persistent-boot-a-handoff-drill.ps1 `
  -Serial 003163628001520 `
  -Label n-pink-current-keyboard-shell-volatile-sgm-usbclosure-displayfallback-006 `
  -ProbeImage C:\Users\cchee\projects\expose\roms-etc\nothing-probe-inbox\bootimg-d6-pink-current-rm69260-keyboard-shell-volatile-sgm-usbclosure-displayfallback-006\boot.img `
  -ExpectedProbeSha256 5209c3c7079bdff2c745e8c1530e3818211c1bbbfa0b18be882966cf717a6074 `
  -ExpectedProbeResult Fastboot `
  -FastbootWaitSeconds 600 `
  -AdbWaitSeconds 300
```

Positive evidence is visible `EXPOSE D6 SHELL` plus typed `STATUS`,
`MARK PINKD6`, `READMARK`, and `DONE`. A successful volatile run still does not
complete D6 by itself; rootfs write/readback, reboot/power-cycle persistence,
and non-operator reproduction remain missing.

The selected RC intentionally primes the display with a short D3 DRM smoke
commit before entering the D6 shell loop. A brief `EXPOSE D3 DRM` frame during
the 006 run is expected; the failure case is staying on D3/black and never
advancing to `EXPOSE D6 SHELL`.
