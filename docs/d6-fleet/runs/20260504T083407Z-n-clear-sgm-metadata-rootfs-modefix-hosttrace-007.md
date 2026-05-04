# 20260504T083407Z N-CLEAR SGM Metadata Rootfs Modefix Hosttrace 007

Lane: `N-CLEAR`
Attention: attended / destructive
Status: complete / partial evidence / D6 not achieved

## Capsule

- `lane_id`: `N-CLEAR`
- `attention_class`: attended, destructive metadata write
- `host`: this Mac for USB orchestration; Builder 2 `expose-builder-pixel` / `expose-builder-nothing-primary` for the boot image build
- `device`: Clear Nothing Phone (4a) Pro, serial `00339362A001843`
- `artifact_label`: `bootimg-d6-clear-rm69260-keyboard-shell-sgm-metadata-rootfs-modefix-hosttrace-007`
- `probe_label`: `d6-clear-rm69260-keyboard-shell-sgm-metadata-rootfs-modefix-hosttrace-007`
- `payload_rc`: `src/phase0/nothing-builtin-init/payload/expose-drm-rm69260-foreground-keyboard-shell-d6-clear-sgm-metadata-rootfs-target.rc`
- `rootfs_bundle`: `/home/ccheever/expose-build/firmware/nothing-4a-pro/d6-rootfs-bundles/20260504T043059Z-n-clear-d6-metadata-rootfs-approved-001`
- `local_rootfs_bundle`: `/Users/ccheever/expose-build/firmware/nothing-4a-pro/d6-rootfs-bundles/20260504T043059Z-n-clear-d6-metadata-rootfs-approved-001`
- `phone_persistent_write`: mounts `/dev/block/by-name/metadata` read-write and refreshes `/expose-metadata/d6`
- `operator_keyboard_commands`: `STATUS`, `MARK CLEARD6`, `READMARK`, `DONE`

## Delta From 006

Shell-only hosttrace `006` is still staged as a fallback, but source review
found a more direct explanation for checkpoint `004`: the foreground DRM shell
wrapper called `drm_find_target_mode(..., 0, 0)`, while that helper
unconditionally dereferenced the optional mode-index and encoder output
pointers after selecting a mode. That can stop immediately after
`checkpoint=before_mode`, before the generic line editor starts.

This image keeps the foreground DRM keyboard shell and the durable per-second
host trace added for `006`, but changes the payload so:

- `drm_find_target_mode()` tolerates null optional output pointers.
- The DRM keyboard shell first uses the already-active CRTC mode from
  `DRM_IOCTL_MODE_GETCRTC`, then falls back to connector mode lookup only if the
  active CRTC mode is unavailable.
- The existing durable checkpoints now distinguish `before_active_mode`,
  `after_active_mode`, `active_mode_failed_connector_lookup`, `before_mode`,
  and `after_mode`.

## Build Result

Passed on Builder 2 from isolated checkout
`/home/ccheever/projects/expose-clean-nclear-d6-sgm-metadata-d1ede7a` with the
local DRM modefix plus host-trace patch applied.

```text
repo_commit=d1ede7a1538c7ea7f1fdba43b2cc345e0878b609
repo_dirty=yes
builder_output_dir=/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-rm69260-keyboard-shell-sgm-metadata-rootfs-modefix-hosttrace-007
local_output_dir=/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-rm69260-keyboard-shell-sgm-metadata-rootfs-modefix-hosttrace-007
boot_img_sha256=45816444376c74824f786f6a856092219f3f6fcbafb14f051cef0b2971e581a4
builtin_initramfs_manifest_sha256=9a5fabbc3903771730f15df89bdc639be2cfc9dab08e0b8d3680c40d5b10fe26
replacement_kernel_sha256=5f16e85da906c51417eb65b7a11199f95705dda927bf08d0b828583369a4cbc2
boot_cmdline_append=rdinit=/expose-init init=/expose-init expose.probe=d6-clear-rm69260-keyboard-shell-sgm-metadata-rootfs-modefix-hosttrace-007 panic=30
```

Local AArch64 static compile of `expose-tool.c` passed on the builder before
the full image build. The only payload warning was the pre-existing
`keyboard_shell_read_marker_value()` truncation warning.

Use the already-staged hosttrace readback artifact after the phone run:

```text
readback_artifact_label=bootimg-d6-clear-metadata-rootfs-checkpoint-readback-durable-hosttrace-002
readback_local_output_dir=/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-metadata-rootfs-checkpoint-readback-durable-hosttrace-002
readback_boot_img_sha256=fa2fbb71aeab9d0dd7c589dbf036c7ecd821763b2884820484246a7955f3c8bd
readback_builtin_initramfs_manifest_sha256=2569a064d8806a1a32a08b3c06b0e557e23d0552e972d47e7ab280c664a4cff9
readback_replacement_kernel_sha256=20f8c7addda8dd9d063618a4e79e4a6a22215949ba4f28c4d3b2444075550ef9
```

## Expected Flow

1. Do not run while `N-PINK` holds `operator` or `powered-hub-keyboard`.
2. Claim `operator`, `this-mac-usb`, `powered-hub-keyboard`,
   `metadata-destructive-write`, and `nothing-destructive-write`; create
   matching filesystem locks under `~/.expose/d6-fleet/locks/`.
3. Use serial-pinned `fastboot boot` only; do not flash `boot_a`,
   `init_boot`, `vendor_boot`, `metadata`, or `userdata`.
4. Stage0 refreshes `/metadata/d6`, runs the SGM/RM69260 primer, writes
   `phase=enter_shell`, then starts the foreground DRM keyboard shell.
5. The operator watches the display from the start. This run uses macOS `say`
   only to announce when to observe, when to switch Clear to the powered
   keyboard hub, and what to type.
6. After the hub switch, operator types `STATUS`, `MARK CLEARD6`, `READMARK`,
   and `DONE`, pressing Enter after each command, even if the screen is black.
7. Stage0 exits to fastboot; Clear is rebooted to stock Android.
8. Run durable readback using
   `bootimg-d6-clear-metadata-rootfs-checkpoint-readback-durable-hosttrace-002`
   and review `shell-display.txt`, `shell-host-current.txt`,
   `shell-host-trace.txt`, shell transcript/result/summary, marker, and
   post-shell files.

## Proof Target

Positive D6 evidence requires:

- visible `EXPOSE D6 SHELL` text on the built-in display;
- echoed physical keyboard commands from the powered hub;
- durable transcript/result files showing `STATUS`, `MARK CLEARD6`,
  `READMARK`, and `DONE`;
- marker update to `CLEARD6`;
- rootfs files and host-trace files surviving under `/metadata/d6`;
- Clear returning to stock Android, or serial-pinned fastboot recovery returning
  it.

Useful partial evidence is still valuable if it localizes the remaining joint:
`shell-display.txt` should show whether the foreground wrapper reached
`after_active_mode`, `after_atomic_commit`, or `before_line_editor_loop`, and
`shell-host-trace.txt` should show whether the hub switch produced downstream
USB, HID, input event nodes, and key events.

## Run Execution

Primary temporary boot:

```text
primary_runner_evidence=/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260504T083828Z-d6-clear-rm69260-keyboard-shell-sgm-metadata-rootfs-modefix-hosttrace-007
pre_bootloader_bundle=/Users/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260504T083828Z-pre-d6-clear-rm69260-keyboard-shell-sgm-metadata-rootfs-modefix-hosttrace-007-fastboot
saw_fastboot_handoff=yes
primary_result=unknown
primary_result_detail=timed_out_waiting_for_android_or_fastboot
operator_observation=black screen; powered keyboard lights did not change
```

Clear was recovered by returning it to this Mac and using serial-pinned fastboot.
The durable readback image then returned to fastboot normally:

```text
readback_runner_evidence=/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260504T085903Z-d6-clear-metadata-rootfs-checkpoint-readback-durable-hosttrace-002-after-modefix-hosttrace-007
readback_pre_bootloader_bundle=/Users/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260504T085903Z-pre-d6-clear-metadata-rootfs-checkpoint-readback-durable-hosttrace-002-after-modefix-hosttrace-007-fastboot
readback_post_bootloader_bundle=/Users/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260504T090100Z-post-d6-clear-metadata-rootfs-checkpoint-readback-durable-hosttrace-002-after-modefix-hosttrace-007-fastboot
readback_result=fastboot
post_android_evidence=/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260504T090156Z-d6-clear-modefix-hosttrace-007-post-readback
post_android_boot_completed=1
post_android_slot=_a
post_android_fingerprint=Nothing/FroggerPro/FroggerPro:16/BQ2A.250913.001-BP2A.250605.031.A3/2601281407:user/release-keys
```

## Outcome

The modefix did its main job: the foreground wrapper progressed past mode
selection and entered the generic keyboard shell. The recovered phase marker is
`version=1,label=d6-clear-sgm-metadata-rootfs,phase=after_shell`.

The remaining display failure is later and more specific than `004`:

```text
shell_display=result=display_failed step=atomic_test errno=13 connector=62 crtc=164 plane=86 target_mode=1260x2800 fb=256 fb_format=AB24 command_ret=0 command_errno=0 post_resources_ok=1 draw_count=1 draw_failed=0
```

This means the shell drew one framebuffer but the foreground display path's
full atomic test failed with `EACCES`. The SGM primer still showed the target
plane path working in the same boot:

```text
primer_target=compact=r=ok,st=atomic_child,m=target-atomic-child-nonblock,t=62:164:86:1260x2800:XR24:71:e0
primer_cmd_dma=Command triggered at frame: 0000; Command successful at frame: 0000
```

The line editor ran for the full hold window, but no typed commands arrived:

```text
shell_summary=result=ok hold=360 delay=10 command_count=0 command_successes=0 done_requested=0 key_events=0 sys_events=1 input_sys_entries=1 input_dev_entries=1 open_devices=1 role_writes=0 host_write_seq=351 host_write_counts=1/0 host_write_errno=2 native_roles=-/-/-/- typec=-/-/-/- usb_counts=0/0/0 hidraw_entries=0
shell_transcript=phase=entered_loop; no key lines
marker=version=1,label=d6-clear-sgm-metadata-rootfs,phase=seed,operator_command=MARK_CLEARD6_expected
```

The copied host trace is 65,535 bytes and truncated at `t=283`, but every
complete sample has the same negative shape:

```text
trace_line_count=284
usb_nonzero=0
hid_nonzero=0
keys_nonzero=0
cmd_nonzero=0
open_gt1=0
input_dev_gt1=0
```

At `t=10` the shell began attempting host-role writes (`host_write=1/1/0
err=2`) and by the final copied sample it had reached `host_write=274/1/0`.
Across the trace, `xhci=1`, `usb=0/0/0`, `hid=0`, `input=1/1`, and `open=1`.
That matches the operator's report that the keyboard lights did not change:
Clear had xHCI present but no Type-C role files, no downstream USB device, no
HID, and no key events after the Mac-to-powered-hub handoff.

## Next Interpretation

Do not repeat `007` unchanged. The next Clear work should either:

- change the foreground shell display path to reuse the proven active-CRTC
  plane-only/atomic-child style instead of the full connector atomic commit
  that failed with `errno=13`; or
- add USB-host evidence/control around the absent Type-C/SSUSB role files and
  downstream enumeration, because the hub never appeared to the stage0 shell.
