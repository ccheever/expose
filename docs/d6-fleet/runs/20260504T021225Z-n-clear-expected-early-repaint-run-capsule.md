# 20260504T021225Z N-CLEAR Expected/Early Repaint Run Capsule

Lane: `N-CLEAR`
Attention: unattended
Status: completed; frame-count improved; automatic recovery timed out; stock recovered
Classification: display candidate; no persistent partition write intended

## Candidate

Run the run-144 first-frame tuple again, but add real atomic FB_ID repaint
flips during the foreground hold:

- Expected-present hint: offset `80 ms`, frame interval `8333333 ns`
- DisplayEarlyWakeUp ioctl: enabled
- Mode: RM69260 `1260x2800x120vid`
- Target: connector `62`, CRTC `164`, plane `86`
- Format: `AB24`
- Hold: `95 s`
- Payload option:
  `stock-mode120-firstframe-expected-present-early-wakeup-atomic-repaint-real-compact`

This is not an AIQE write candidate. AIQE remains live-negative on Clear after
run `154`; this run tests whether the one-frame signal from run `144` was lost
because the foreground hold was static rather than issuing real framebuffer
flips.

## Artifact

- Local boot image:
  `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-drm-rm69260-mode120-expected-early-repaint-acm-155/boot.img`
- Builder artifact:
  `/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-drm-rm69260-mode120-expected-early-repaint-acm-155/boot.img`
- Boot image SHA-256:
  `7bd2d07d5b928295fac6dc881d2b90c5fa6db7107313eddb6b56605dce7f84fb`
- Source commit:
  built from pre-rebase commit `e656af0d675056e07f2c838c859d07668d73a13e`;
  equivalent source patch published on `main` as `3f9745f`
- Source cleanliness:
  `repo_dirty=no` on Builder 2 clean checkout
- Replacement kernel SHA-256:
  `a22183e6c7f6eec44fa684e9436d667cdee8fd1663a75e1318b49b7f52f8d253`
- Payload RC:
  `src/phase0/nothing-builtin-init/payload/expose-drm-rm69260-mode120-expected-early-repaint-target.rc`
- RM module selector confirmed in expanded load list:
  `msm_drm.ko dsi_display0=qcom,mdss_dsi_rm69260_120hz_fhd_plus_dsc_vid_boe:`

## Run Envelope

- Host: this Mac
- Serial pin: `00339362A001843`
- Channel: `acm`
- First host command: `status`
- Final host command: empty; allow runner to classify fastboot, then recover
  with serial-pinned fastboot/ADB if needed
- Metadata capture pattern:
  `expose-clear-d3-expected-early-repaint-*`
- Local resource lock:
  `~/.expose/d6-fleet/locks/this-mac-usb.lock`

## Evidence

- Orchestrator:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260504T021343Z-d6-clear-drm-rm69260-mode120-expected-early-repaint-acm-155-nowrap-orchestrator`
- Boot runner:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260504T021346Z-d6-clear-drm-rm69260-mode120-expected-early-repaint-acm-155-nowrap`
- Host serial capture:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260504T021343Z-d6-clear-drm-rm69260-mode120-expected-early-repaint-acm-155-nowrap-orchestrator/host-serial-console/serial-read.txt`

## Result

The payload completed and the target atomic commit succeeded, but the runner did
not recover Android or fastboot before its wait window expired:

```text
saw_fastboot_handoff=yes
result=unknown
result_detail=timed_out_waiting_for_android_or_fastboot
```

Post-run recovery resolved the timeout state: Clear was captured in bootloader
fastboot and rebooted back to stock Android on slot `_a` with
`sys_boot_completed=1`.

The repaint pump was clean and produced the strongest Clear frame-accounting
signal so far:

```text
target-foreground-post_c0-fps: fps: 0.1 duration:1000000 frame_count:1
target-foreground-post3_c0-fps: fps: 0.9 duration:1000000 frame_count:1
target-foreground-post15_c0-fps: fps: 0.9 duration:1000000 frame_count:1
target-foreground-hold-t120_c0-fps: fps: 1.9 duration:1000000 frame_count:2
payload_drm_atomic_repaint_done phase=target-foreground-hold seconds=80 tick=191 ok=160 failed=0 errno=0
payload_drm_target_done line=38 label=d3-drm-rm69260-expected-early-repaint result=ok
payload_done script=/expose-rc lines=117 failures=1
```

The improvement did not become a D6 display proof. Post-target samples fell back
to inactive DRM/RM state with `num_bl_frames=0`, and there is still no built-in
text proof. Treat run `155` as useful evidence that real repaint flips can move
frame accounting beyond the single-frame run-144 signal, not as a complete
display path.

## Proof / Disproof

Proof would be any repeatable built-in display text or stronger frame-accounting
evidence than run `144`: sustained `num_bl_frames`, nonzero measured FPS or
frame count beyond one transient sample, repeated retire/vsync events, or
command-DMA frame fields moving while the foreground fd is live.

Disproof is a clean target commit with repaint kmsg present but no sustained
`num_bl_frames`, no FPS/frame-count movement, no useful retire/vsync change,
and stock Android recovery. A boot failure is bounded by temporary `fastboot
boot`; no persistent partitions are written by the payload.
