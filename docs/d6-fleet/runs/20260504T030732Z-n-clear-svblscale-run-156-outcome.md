# 20260504T030732Z N-CLEAR SV BL Scale Run 156 Outcome

Lane: `N-CLEAR`
Attention: unattended
Status: negative / stock recovered
Classification: one-variable display probe result; no D6 gate advanced

## Purpose

Run the staged Clear `sv_bl_scale=65535` capsule `156` from
`docs/d6-fleet/runs/20260504T025011Z-n-clear-svblscale-artifact-capsule.md`
while Clear was attached to this Mac under the `this-mac-usb` claim.

## Command Envelope

```text
probe_label=d6-clear-drm-rm69260-mode120-svblscale-acm-156-nowrap
fastboot_serial=00339362A001843
boot_image=/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-drm-rm69260-mode120-svblscale-acm-156/boot.img
boot_img_sha256=9d91f442d25e359719385ec1b01c7fe2f74db07cb560c19061cd262c12b3f97c
channel=acm
metadata_aconfig_patterns=expose-clear-d3-svblscale-*
```

Evidence directories:

```text
orchestrator=/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260504T025852Z-d6-clear-drm-rm69260-mode120-svblscale-acm-156-nowrap-orchestrator
runner=/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260504T025855Z-d6-clear-drm-rm69260-mode120-svblscale-acm-156-nowrap
pre_fastboot=/Users/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260504T025855Z-pre-d6-clear-drm-rm69260-mode120-svblscale-acm-156-nowrap-fastboot
post_fastboot=/Users/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260504T030510Z-post-d6-clear-drm-rm69260-mode120-svblscale-acm-156-nowrap-fastboot
post_android_metadata=/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260504T030819Z-d6-clear-drm-rm69260-mode120-svblscale-acm-156-post-android-metadata
```

## Result

The probe image booted and the runner saw the expected temporary fastboot
handoff:

```text
saw_fastboot_handoff=yes
result=fastboot
post_bootloader_bundle_summary=/Users/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260504T030510Z-post-d6-clear-drm-rm69260-mode120-svblscale-acm-156-nowrap-fastboot/summary.txt
```

The Mac host monitor observed ACM enumeration, but the serial control path did
not produce payload evidence:

```text
device_path=/dev/cu.usbmodem2101
serial_read_bytes=0
first_write=status
write_result=failed
write_error=Device not configured
```

The post-run fastboot capture showed the expected Clear serial, product, and
slot:

```text
fastboot_serial=00339362A001843
product=FroggerPro
unlocked=yes
current_slot=a
```

The run left Clear in fastboot for review. After the post-run fastboot state was
captured, recovery used only the capsule-approved serial-pinned command:

```text
fastboot -s 00339362A001843 reboot
```

Clear returned to stock Android:

```text
adb_state=device
sys.boot_completed=1
slot_suffix=_a
build_fingerprint=Nothing/FroggerPro/FroggerPro:16/BQ2A.250913.001-BP2A.250605.031.A3/2601281407:user/release-keys
```

The stock-Android metadata pull captured all selected
`expose-clear-d3-svblscale-*` files. That evidence shows the payload reached the
intended atomic path:

```text
payload_drm_atomic_sv_bl_scale_prop id=57 value=65535
sv_bl_scale_set=1
sv_bl_scale=65535
result=ok
method=target-atomic-foreground-nonblock
connector=62
crtc=164
plane=86
mode=1260x2800x120vid
```

The same metadata keeps the result negative for display bring-up:

```text
fps: 0.0 duration:1000000 frame_count:0
num_bl_frames=0
VSYNC=0
hold_rm_state=CTRL_ENGINE = ON, VIDEO_ENGINE = ON, COMMAND_ENGINE = OFF
post_rm_state=CTRL_ENGINE = OFF, VIDEO_ENGINE = OFF, COMMAND_ENGINE = OFF
```

## Interpretation

This is negative for the `sv_bl_scale=65535` candidate. The artifact hash and
transport were correct, and retained metadata confirms the intended one-property
atomic path executed. It still produced no ACM text, no visible text, and no
display-start improvement over run `155`.

Do not keep `156` in the proposed-run queue. The next Clear display attempt
needs a different source-backed variable or new telemetry from source/static
analysis; keyboard/rootfs work remains blocked until display text is repeatable.
