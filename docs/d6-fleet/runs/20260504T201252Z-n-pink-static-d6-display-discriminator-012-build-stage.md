# 20260504T201252Z N-PINK Static D6 Display Discriminator 012 Build Stage

Lane: `N-PINK`
Attention: unattended build/stage only
Status: passed build/stage; phone not run

## Summary

Built and staged a Pink installed-`boot_a` static display discriminator after
the visual-negative `010` run. This artifact is not a keyboard-shell attempt:
it does not enter the SSUSB host loop, does not start the keyboard line editor,
and has native USB gadget/status plumbing disabled. Its payload holds a static
`EXPOSE D6 SHELL` / `PINK DISPLAY` banner for operator/camera observation,
using the same Pink RM69260 connector `62`, CRTC `164`, plane `86`, `1260x2800`,
XR24 display path, and connector brightness behavior added to the D6 shell
wrapper.

No phone command, ADB, fastboot, reboot, flash, or metadata write was run.

```text
artifact_label=bootimg-d6-pink-current-rm69260-static-d6-display-discriminator-012
windows_label=n-pink-static-d6-display-discriminator-012
builder_output_dir=/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-pink-current-rm69260-static-d6-display-discriminator-012
local_output_dir=/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-pink-current-rm69260-static-d6-display-discriminator-012
windows_boot_img=C:\Users\cchee\projects\expose\roms-etc\nothing-probe-inbox\bootimg-d6-pink-current-rm69260-static-d6-display-discriminator-012\boot.img
boot_img_sha256=415983f222fb5c4da75a3266f914d336d2203bfdd2a2060be8ce6c5a9224e5b8
```

## Build Facts

```text
repo_commit=f7c705ca270e94164f138cc00fc3c3a7d8f6cf49
repo_dirty=no
build_timestamp_utc=20260504T201252Z
stock_input_sha256=ff00a9bb6341ecfc4705e8a942e2b57d0b8077400262c174e6c8eb2e8e1adf87
replacement_kernel_sha256=de9305f24081115e462db09fb9e3ec9123b0cbf1fb1c9f5c67131756b24cb1af
replacement_kernel_marker=KBUILD_BUILD_HOST=expose-d6-pink-d6static012
manifest_sha256=84a3c2b777ce08b9e44d697aaeaf86754040de5127c76fb1eeaccfc321bd0b86
builtin_initramfs_manifest_sha256=eb96810788c94a54743373cc1d457a30804f9b96a51af7e957407c9b4ad8a61e
stage0_payload_manifest_sha256=41656fd3cfc120f5aef43858f530579f6cf972bc209cbdbfb33c6a794dc8ff04
vendor_module_load_expanded_sha256=1eb80754f19ac6bbb0d247f0af53ad6ebc00f2a4f81742d684f146a0ffb5af98
native_init_sha256=7fc0285ce06302b8b325aff13538796a3c9442b220bca0c72ff899c377bac874
payload_tool_sha256=69049285747633fabcf37b2232e12dc588a0078675a32716c187d80cbc2949ec
payload_rc_sha256=5e54ccb9a579cd0ebb72babbe9e744b54a8b63203e9f0656519a1921e0da4ef7
boot_cmdline_append=rdinit=/expose-init init=/expose-init expose.probe=d6-pink-current-rm69260-static-d6-display-discriminator-012 panic=30
```

Payload RC:

```text
src/phase0/nothing-builtin-init/payload/expose-drm-rm69260-keyboard-shell-static-display-pink-volatile-target.rc
```

The static discriminator keeps the `010` display/module closure and SGM force
module, but narrows runtime behavior:

```text
native_init_stage0_usb_control=0
native_init_stage0_usb_control_bind=0
native_init_stage0_pre_keyboard_status=0
stage0_control_seconds=330
stage0_payload_dispatch_delay_seconds=13
stage0_dwell_seconds=320
```

## Windows Staging

The local copy matched Builder 2, then `boot.img` was staged to the Windows
probe inbox and verified:

```text
windows_sha256=415983f222fb5c4da75a3266f914d336d2203bfdd2a2060be8ce6c5a9224e5b8
windows_size_bytes=100663296
```

## Gate

`012` is ready for an attended static-display run only. It must not be treated
as a D6 keyboard/input proof, and it must not unblock metadata/rootfs `011` by
itself.

Run it only after fresh N-PINK board claims and filesystem locks exist for:

```text
operator
windows-bench-usb
sacrificial-installed-boot
```

Do not claim `powered-hub-keyboard` for this discriminator. Pink should stay on
the Windows cable; the proof signal is operator/camera observation of
`EXPOSE D6 SHELL` / `PINK DISPLAY`, followed by expected fastboot return and
stock `boot_a` restore. If the static banner is visible, the next successor can
reintroduce SSUSB host and the keyboard shell loop. If it is not visible, Pink's
current D6 display wrapper is still blocked before input.
