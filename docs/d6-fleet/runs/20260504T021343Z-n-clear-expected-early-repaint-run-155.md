# 20260504T021343Z N-CLEAR Expected/Early Repaint Run 155

Lane: `N-CLEAR`
Status: completed; negative for D6 display proof; stock recovered
Serial: `00339362A001843`
Artifact: `bootimg-d6-clear-drm-rm69260-mode120-expected-early-repaint-acm-155`
Capsule: `docs/d6-fleet/runs/20260504T021225Z-n-clear-expected-early-repaint-run-capsule.md`

## Summary

Run `155` tested whether the one-frame signal from run `144` was caused by a
static foreground hold. It used the known RM69260 first-frame 120 Hz AB24 tuple
with stock-shaped expected-present and DisplayEarlyWakeUp, then added real
atomic FB_ID repaint flips while the foreground DRM fd stayed alive.

The candidate improved telemetry but did not prove built-in display text or a
sustained scanout path. The repaint loop accepted cleanly through the live
hold, and a live FPS sample reached `fps: 1.9 duration:1000000 frame_count:2`.
`num_bl_frames` still stayed `0`, userspace `VSYNC` stayed `0`, command-DMA
frame fields stayed `0000`, and post-close DRM/RM state released back to
inactive.

## Evidence

- Orchestrator:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260504T021343Z-d6-clear-drm-rm69260-mode120-expected-early-repaint-acm-155-nowrap-orchestrator`
- Post-Android durable pull:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260504T022227Z-post-d6-clear-drm-rm69260-mode120-expected-early-repaint-acm-155-nowrap`
- Bootloader recovery capture:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260504T022113Z-post-d6-clear-drm-rm69260-mode120-expected-early-repaint-acm-155-nowrap-fastboot`
- Boot image:
  `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-drm-rm69260-mode120-expected-early-repaint-acm-155/boot.img`
- Boot image SHA-256:
  `7bd2d07d5b928295fac6dc881d2b90c5fa6db7107313eddb6b56605dce7f84fb`

## Run Result

The wrapper reached the fastboot handoff and host ACM serial capture, but the
automatic boot runner timed out waiting for a final Android or fastboot state:

```text
boot_runner_status=3
saw_fastboot_handoff=yes
result=unknown
result_detail=timed_out_waiting_for_android_or_fastboot
```

Clear was then found in bootloader fastboot, captured with serial pin
`00339362A001843`, and rebooted back to stock Android:

```text
product=FroggerPro
serialno=00339362A001843
unlocked=yes
current_slot=a
sys_boot_completed=1
build_fingerprint=Nothing/FroggerPro/FroggerPro:16/BQ2A.250913.001-BP2A.250605.031.A3/2601281407:user/release-keys
```

## Display Findings

The target commit and stock-shaped side effects were accepted:

```text
result=ok
target_option=stock-mode120-firstframe-expected-present-early-wakeup-atomic-repaint-real-compact
display_early_wakeup=1
expected_present_set=1 expected_present_offset_ms=80 expected_present_frame_interval_ns=8333333
connector=62 encoder=61 crtc=164 plane=86 fb=71 repaint_fb=258
mode=1260x2800 mode_name=1260x2800x120vid
```

The repaint pump accepted real nonblocking FB_ID flips with no failures:

```text
payload_drm_atomic_repaint_tick phase=target-foreground-hold tick=190 fb=71 test=0/0 commit=0/0 ok=160 failed=0
payload_drm_atomic_repaint_done phase=target-foreground-hold seconds=80 tick=191 ok=160 failed=0 errno=0
```

The strongest positive signal was live frame accounting during the foreground
hold:

```text
target-foreground-hold-t120_c0-fps: fps: 1.9 duration:1000000 frame_count:2
hold-c0-fps: fps: 0.9 duration:1000000 frame_count:1
hold-rm-state: CTRL_ENGINE = ON / VIDEO_ENGINE = ON / COMMAND_ENGINE = OFF
hold-cmd-dma: Command triggered at line: 0763 frame:0000; successful at line:0b40 frame:0000
```

The negative evidence stayed decisive:

```text
hold-num-bl-frames: 0
hold-c0-vsync: VSYNC=0 AVR_STATUS=-61
c0-fps-p5: fps: 0.0 duration:1000000 frame_count:0
num-bl-frames-p5: 0
rm-state-p5: CTRL_ENGINE = OFF / VIDEO_ENGINE = OFF / COMMAND_ENGINE = OFF
```

## Classification

Run `155` closes generic expected-present plus early-wakeup plus real atomic
repaint as sufficient causes for D6 visible text. It is a useful liveness clue:
accepted FB_ID flips can move Clear beyond the run-144 one-frame signal while
the foreground fd is live. It is not a display proof because the effect does
not sustain panel frame accounting, does not advance `num_bl_frames`, and did
not produce visual observation or built-in text evidence.

Next unattended work should be source review below this repaint layer: map a
different stock SDM/DAL side effect to a live DSPP/panel-feature property, or
explain why frame accounting drops back after the foreground fd closes. Do not
spend another Clear phone run on repaint, expected-present, or early-wakeup
without a new source-backed variable and capsule.
