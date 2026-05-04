# 20260504T035005Z N-CLEAR Dimming Enable Run 157 Outcome

Lane: `N-CLEAR`
Status: negative for display; stock recovered
Artifact: `bootimg-d6-clear-drm-rm69260-mode120-dimming-enable-acm-157`
Capsule: `docs/d6-fleet/runs/20260504T033716Z-n-clear-dimming-enable-artifact-capsule.md`

## Summary

Run `157` booted the source-backed stock `SetDimmingEnable(1)` candidate and
returned to bootloader fastboot. Serial-pinned `fastboot reboot` then returned
Clear to stock Android on slot `_a`.

The payload path itself worked: ACM enumerated as `/dev/cu.usbmodem2101`, the
host read `101566` bytes, the first `status` write succeeded, `/dev/dri/card0`
was present immediately, the target atomic commit returned `ok`, and retained
metadata shows `dimming_dyn_ctrl_set=1`, `dimming_dyn_ctrl=1`, property id
`65`, and `value=1`.

The display result is negative. During the foreground hold, RM and Cesta state
were live, but `num_bl_frames=0`, userspace `VSYNC=0`, measured
`fps: 0.0 frame_count:0`, and command-DMA frame fields stayed `0000`. Post-hold
cleanup released the RM/video engine, and post-run counters remained dark.

## Evidence

```text
boot_image=/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-drm-rm69260-mode120-dimming-enable-acm-157/boot.img
boot_img_sha256=6eb8b95e14d68e4756758a736495c8d6950a65922cd407f321f5432116d4c87b
orchestrator=/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260504T034344Z-d6-clear-drm-rm69260-mode120-dimming-enable-acm-157-nowrap-orchestrator
pre_fastboot=/Users/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260504T034348Z-pre-d6-clear-drm-rm69260-mode120-dimming-enable-acm-157-nowrap-fastboot
post_fastboot=/Users/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260504T035003Z-post-d6-clear-drm-rm69260-mode120-dimming-enable-acm-157-nowrap-fastboot
post_android_metadata=/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260504T035118Z-d6-clear-drm-rm69260-mode120-dimming-enable-acm-157-post-android-metadata
```

## Recovery

The boot runner left Clear in bootloader fastboot and captured:

```text
product=FroggerPro
serialno=00339362A001843
current_slot=a
is_userspace=no
```

Recovery command:

```sh
fastboot -s 00339362A001843 reboot
```

Post-reboot Android capture:

```text
sys.boot_completed=1
slot_suffix=_a
product=FroggerPro
model=A069P
fingerprint=Nothing/FroggerPro/FroggerPro:16/BQ2A.250913.001-BP2A.250605.031.A3/2601281407:user/release-keys
```

## Result Details

Retained target summary:

```text
result=ok
method=target-atomic-foreground-nonblock
connector=62
crtc=164
plane=86
mode=1260x2800
target_option=stock-mode120-firstframe-dimming-enable-real-compact
dimming_dyn_ctrl_set=1
dimming_dyn_ctrl=1
brightness_set=1
brightness=16383
lp_set=1
lp=0
```

Retained kmsg:

```text
event=payload_drm_target_dimming_dyn_ctrl_enabled ... value=1
event=payload_drm_atomic_dimming_dyn_ctrl_prop id=65 value=1
event=payload_drm_target_done ... result=ok ... errno=0
```

Foreground hold display telemetry:

```text
rm_state=CTRL_ENGINE = ON, VIDEO_ENGINE = ON, COMMAND_ENGINE = OFF
cesta=dsi0 en:1 vote_state:1 aoss_cp_level:4
num_bl_frames=0
VSYNC=0
fps: 0.0 duration:1000000 frame_count:0
cmd_dma_frame=0000
```

Post-hold telemetry:

```text
rm_state=CTRL_ENGINE = OFF, VIDEO_ENGINE = OFF, COMMAND_ENGINE = OFF
cesta=dsi0 en:0 vote_state:2
num_bl_frames=0
VSYNC=0
fps: 0.0 duration:1000000 frame_count:0
cmd_dma_frame=0000
```

## Conclusion

`dimming_dyn_ctrl=1` is closed negative as a single-property display-start
candidate on Clear. The source-backed `SetDimmingMinBl()` path remains a
separate static candidate, but this run gives no evidence that dimming enable
alone advances toward built-in display text.
